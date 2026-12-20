#![no_std]
//! Reset-scoped, authenticated A/B maintenance. No allocation or mutable globals.
//! The caller supplies protected trust anchors, a monotonic boot epoch, isolated
//! flash, an independent watchdog and evidence gathered by the local supervisor.
//! Nothing on the UART can provision, confirm, refresh a watchdog or jump.
use ed25519_dalek::{Signature, VerifyingKey};
use sha2::{Digest, Sha256};

#[cfg(any(feature = "wl33", feature = "u575"))]
pub mod stm32;

pub const REQUEST: usize = 176;
pub const REPLY: usize = 48;
pub type Identity = [u8; 32];

/// Two equal image slots (0,1) followed by two independently erasable
/// selector pages (2,3). A failed erase or program can leave a torn prefix.
pub trait Storage {
    const UNIT: usize;
    const CAPACITY: usize;
    fn region(&self, index: usize) -> &[u8];
    fn erase(&mut self, index: usize) -> bool;
    fn program(&mut self, index: usize, offset: usize, data: &[u8]) -> bool;
}

/// Time is absolute in the same ticks as grant expiry. arm() must enforce
/// independent reset no later than deadline, even if the trial never returns.
pub trait Supervisor {
    fn now(&self) -> u64;
    fn maintenance(&self) -> bool;
    fn arm(&mut self, deadline: u64) -> bool;
    fn observe(&mut self, running: &Identity, epoch: u64) -> bool;
}

/// Provisioned out of band. Context hashes the physical installation and role.
/// The board must advance epoch durably on every reset before calling open().
#[derive(Clone, Copy)]
pub struct Config {
    pub context: Identity,
    pub release: Identity,
    pub authority: Identity,
    pub epoch: u64,
    pub trial_ticks: u64,
}

fn word(p: &[u8], index: usize) -> u32 {
    u32::from_le_bytes(p[index..index + 4].try_into().unwrap())
}

fn crc(data: &[u8]) -> u32 {
    let mut c = u32::MAX;
    for &x in data {
        c ^= u32::from(x);
        for _ in 0..8 {
            c = (c >> 1) ^ if c & 1 != 0 { 0xedb8_8320 } else { 0 }
        }
    }
    !c
}

#[derive(Copy, Clone, PartialEq, Eq)]
struct Image {
    slot: usize,
    version: u32,
    id: Identity,
}
impl Image {
    fn record(self) -> [u8; 64] {
        let mut r = [0; 64];
        r[..4].copy_from_slice(&self.version.to_le_bytes());
        r[4..8].copy_from_slice(&(self.slot as u32).to_le_bytes());
        r[8..40].copy_from_slice(&self.id);
        let c = crc(&r[..40]);
        r[40..44].copy_from_slice(&c.to_le_bytes());
        r
    }
    fn from_record(p: &[u8]) -> Option<Self> {
        let version = word(p, 0);
        let slot = word(p, 4) as usize;
        (version != 0 && slot < 2 && word(p, 40) == crc(&p[..40]) && p[48..64] == [0; 16]).then(
            || Self {
                slot,
                version,
                id: p[8..40].try_into().unwrap(),
            },
        )
    }
    fn commit(self, storage: &mut impl Storage, page: usize) -> bool {
        let record = self.record();
        // Readback separates any torn body write from the last, independent seal.
        storage.erase(page)
            && storage.program(page, 0, &record[..48])
            && storage.region(page)[..48] == record[..48]
            && storage.program(page, 48, &record[48..])
            && storage.region(page)[..64] == record
    }
}

impl Config {
    fn valid<S: Storage>(&self, storage: &S) -> bool {
        self.epoch != 0
            && self.trial_ticks != 0
            && self.release != self.authority
            && [self.release, self.authority]
                .iter()
                .all(|k| *k != [0; 32] && VerifyingKey::from_bytes(k).is_ok_and(|k| !k.is_weak()))
            && S::CAPACITY >= 208
            && S::CAPACITY <= u32::MAX as usize
            && S::CAPACITY.is_multiple_of(16)
            && S::UNIT != 0
            && 16usize.is_multiple_of(S::UNIT)
            && (0..4).all(|i| storage.region(i).len() >= if i < 2 { S::CAPACITY } else { 64 })
    }
    fn authenticate<S: Storage>(&self, storage: &S, slot: usize) -> Option<Image> {
        let p = &storage.region(slot)[..S::CAPACITY];
        let version = word(p, 8);
        let n = word(p, 12) as usize;
        if &p[..4] != b"BD01"
            || word(p, 4) as usize != slot
            || version == 0
            || n == 0
            || n > S::CAPACITY - 192
            || p[20..52] != self.context
        {
            return None;
        }
        let end = 128 + n.next_multiple_of(16);
        if p[84..116] != Sha256::digest(&p[128..128 + n])[..] {
            return None;
        }
        let signature = Signature::from_slice(&p[end..end + 64]).ok()?;
        VerifyingKey::from_bytes(&self.release)
            .ok()?
            .verify_strict(&p[..end], &signature)
            .ok()?;
        Some(Image {
            slot,
            version,
            id: Sha256::digest(&p[..end + 64]).into(),
        })
    }
    /// Local factory ceremony only. Both selector pages must be blank.
    pub fn factory(&self, storage: &mut impl Storage) -> bool {
        self.valid(storage)
            && (2..4).all(|page| storage.region(page)[..64] == [255; 64])
            && self
                .authenticate(storage, 0)
                .is_some_and(|image| image.commit(storage, 2))
    }
}

enum State {
    Idle,
    Receiving(usize),
    Arming,
    Pending(Image, u64),
    Failed,
}

/// Volatile authorization state for one reset. After a commit attempt or
/// uncertain flash mutation no command can recover this instance.
pub struct Service<'a, S: Storage, G: Supervisor> {
    storage: &'a mut S,
    supervisor: &'a mut G,
    cfg: Config,
    active: Image,
    page: usize,
    state: State,
    offered: Identity,
    next: usize,
}
impl<'a, S: Storage, G: Supervisor> Service<'a, S, G> {
    /// Reject missing, ambiguous, damaged or unauthenticated selectors. Never
    /// silently fall back from a valid, newer record with a bad image.
    pub fn open(storage: &'a mut S, supervisor: &'a mut G, cfg: Config) -> Option<Self> {
        if !cfg.valid(storage) {
            return None;
        }
        let mut best: Option<(usize, Image)> = None;
        for page in 2..4 {
            if let Some(candidate) = Image::from_record(storage.region(page)) {
                if let Some((_, existing)) = best {
                    if candidate.version == existing.version {
                        return None;
                    }
                    if candidate.version < existing.version {
                        continue;
                    }
                }
                best = Some((page, candidate));
            }
        }
        let (page, active) = best?;
        if cfg.authenticate(storage, active.slot)? != active {
            return None;
        }
        Some(Self {
            storage,
            supervisor,
            cfg,
            active,
            page,
            state: State::Idle,
            offered: [0; 32],
            next: 0,
        })
    }

    /// Reauthenticate immediately before local handoff. An unsuccessful arm
    /// attempt consumes the authorization until a fresh reset.
    pub fn verified_slot(&self) -> Option<usize> {
        let (expected, deadline) = match self.state {
            State::Failed | State::Arming => return None,
            State::Pending(image, t) => (image, Some(t)),
            _ => (self.active, None),
        };
        if self.cfg.authenticate(self.storage, expected.slot)? != expected
            || deadline.is_some_and(|t| self.supervisor.now() >= t)
        {
            return None;
        }
        Some(expected.slot)
    }

    /// The first call that reaches the selector write poisons this instance,
    /// including a failed or torn write. Independent reset must reselect.
    pub fn local_confirm(&mut self) -> bool {
        let State::Pending(image, deadline) = self.state else {
            return false;
        };
        if self.verified_slot() != Some(image.slot)
            || !self.supervisor.observe(&image.id, self.cfg.epoch)
            || self.supervisor.now() >= deadline
        {
            return false;
        }
        self.state = State::Failed;
        image.commit(self.storage, 5 - self.page)
    }

    fn trial(&mut self, grant: &[u8]) -> Option<usize> {
        let slot = 1 - self.active.slot;
        let candidate = self.cfg.authenticate(self.storage, slot)?;
        let p = self.storage.region(slot);
        if candidate.version <= self.active.version
            || candidate.id != self.offered
            || self.cfg.authenticate(self.storage, self.active.slot)? != self.active
            || self.active.id != p[52..84]
            || self.next != 192 + (word(p, 12) as usize).next_multiple_of(16)
        {
            return None;
        }
        let expiry = u64::from_le_bytes(grant[..8].try_into().unwrap());
        let mut msg = [0; 122];
        msg[..10].copy_from_slice(b"BD-GRANT-1");
        msg[10..42].copy_from_slice(&self.cfg.context);
        msg[42..74].copy_from_slice(&self.active.id);
        msg[74..106].copy_from_slice(&candidate.id);
        msg[106..114].copy_from_slice(&self.cfg.epoch.to_le_bytes());
        msg[114..].copy_from_slice(&expiry.to_le_bytes());
        let signature = Signature::from_slice(&grant[8..]).ok()?;
        VerifyingKey::from_bytes(&self.cfg.authority)
            .ok()?
            .verify_strict(&msg, &signature)
            .ok()?;
        if !self.supervisor.maintenance() {
            return None;
        }
        let now = self.supervisor.now();
        if now >= expiry {
            return None;
        }
        let deadline = expiry.min(now.saturating_add(self.cfg.trial_ticks));
        self.state = State::Arming;
        if !self.supervisor.arm(deadline) || self.supervisor.now() >= deadline {
            return None;
        }
        self.state = State::Pending(candidate, deadline);
        Some(slot)
    }

    fn process(&mut self, req: &[u8; REQUEST]) -> bool {
        let offset = word(req, 8) as usize;
        let n = req[5] as usize;
        if !matches!(self.state, State::Idle | State::Receiving(_))
            || &req[..4] != b"BDU1"
            || req[6..8] != [0, 0]
            || word(req, 172) != crc(&req[..172])
            || n > 128
            || !self.supervisor.maintenance()
        {
            return false;
        }
        let slot = 1 - self.active.slot;
        if req[4] == 1
            && n == 0
            && (208..=S::CAPACITY).contains(&offset)
            && offset.is_multiple_of(16)
        {
            self.state = State::Failed;
            if !self.storage.erase(slot) {
                return false;
            }
            self.next = 0;
            self.offered.copy_from_slice(&req[12..44]);
            self.state = State::Receiving(offset);
            return true;
        }
        let State::Receiving(length) = self.state else {
            return false;
        };
        if self.offered != req[12..44] {
            return false;
        }
        if req[4] == 3 && n == 72 && offset == length && self.next == length {
            return self.trial(&req[44..116]).is_some();
        }
        if req[4] != 2
            || n == 0
            || !n.is_multiple_of(16)
            || !offset.is_multiple_of(16)
            || offset > self.next
            || n > length - offset
        {
            return false;
        }
        let data = &req[44..44 + n];
        if offset < self.next {
            return offset + n <= self.next
                && self.storage.region(slot)[offset..offset + n] == *data;
        }
        if !self.storage.program(slot, offset, data)
            || self.storage.region(slot)[offset..offset + n] != *data
        {
            self.state = State::Failed;
            return false;
        }
        self.next += n;
        true
    }

    /// Process exactly one BDU1 request. The optional trial slot is for immediate
    /// local handoff regardless of whether the BDA1 reply reaches the host.
    pub fn request(&mut self, req: &[u8; REQUEST]) -> ([u8; REPLY], Option<usize>) {
        let ok = self.process(req);
        let mut reply = [0; REPLY];
        reply[..4].copy_from_slice(b"BDA1");
        reply[4] = req[4];
        reply[5] = u8::from(ok);
        if !matches!(self.state, State::Failed) {
            reply[6] = self.active.slot as u8;
            reply[8..12].copy_from_slice(&(self.next as u32).to_le_bytes());
            reply[12..44].copy_from_slice(&self.offered)
        }
        let c = crc(&reply[..44]);
        reply[44..].copy_from_slice(&c.to_le_bytes());
        (reply, (ok && req[4] == 3).then_some(1 - self.active.slot))
    }
}
