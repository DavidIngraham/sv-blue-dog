//! Fixed-size power-loss record for the no-output transport bench.
//! A two-slot host/emulator store here models independent erase regions.
//! It is not a boot manifest, physical endurance result or trusted memory.
use crate::power::Attempts;
use blue_wind::wire::checksum;

pub const SIZE: usize = 48;
pub type Slot = [u8; SIZE];
pub const ERASED: Slot = [0xff; SIZE];

/// A failed read is distinct from a positively erased slot. Replacing one
/// slot must preserve the other. Callers get the commit only after readback.
pub trait Store {
    fn read(&self, index: usize) -> Option<Slot>;
    fn replace(&mut self, index: usize, data: &Slot) -> bool;
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Identity {
    pub vessel: u32,
    pub fit: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct State {
    pub identity: Identity,
    pub generation: u32,
    pub boot: u32,
    pub failed_starts: u8,
    pub faults: u32,
    pub first_loss_boot: u32,
    pub first_loss_ms: u64,
}

impl State {
    fn bytes(self) -> Slot {
        let mut b = [0; SIZE];
        b[..4].copy_from_slice(b"VCB1");
        for (word, n) in b[4..32].as_chunks_mut::<4>().0.iter_mut().zip([
            self.identity.vessel,
            self.identity.fit,
            self.generation,
            self.boot,
            self.failed_starts.into(),
            self.faults,
            self.first_loss_boot,
        ]) {
            *word = n.to_le_bytes();
        }
        b[32..40].copy_from_slice(&self.first_loss_ms.to_le_bytes());
        let crc = checksum(&b[..44]);
        b[44..].copy_from_slice(&crc.to_le_bytes());
        b
    }
    fn read(slot: Slot) -> Option<Self> {
        let word = |i: usize| u32::from_le_bytes(slot[i..i + 4].try_into().unwrap());
        let s = Self {
            identity: Identity {
                vessel: word(4),
                fit: word(8),
            },
            generation: word(12),
            boot: word(16),
            failed_starts: u8::try_from(word(20)).ok()?,
            faults: word(24),
            first_loss_boot: word(28),
            first_loss_ms: u64::from_le_bytes(slot[32..40].try_into().ok()?),
        };
        (s.generation > 0 && s.boot > 0 && s.first_loss_boot <= s.boot && s.bytes() == slot)
            .then_some(s)
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    Storage,
    Invalid,
    Identity,
    Counter,
    Commissioned,
}

pub struct Journal<S> {
    store: S,
    state: State,
    healthy: bool,
}
impl<S: Store> Journal<S> {
    /// Explicitly provision a new *test* identity on two verified blank
    /// regions. Never called as an automatic fallback from restart.
    pub fn provision(store: S, id: Identity) -> Result<Self, Error> {
        if id.vessel == 0 || id.fit == 0 {
            return Err(Error::Identity);
        }
        for i in 0..2 {
            if store.read(i).ok_or(Error::Storage)? != ERASED {
                return Err(Error::Commissioned);
            }
        }
        let state = State {
            identity: id,
            generation: 0,
            boot: 1,
            failed_starts: 0,
            faults: 0,
            first_loss_boot: 0,
            first_loss_ms: 0,
        };
        let mut j = Self {
            store,
            state,
            healthy: true,
        };
        j.commit(state)?;
        Ok(j)
    }
    /// Never infer permission from a reset, even if an earlier state was
    /// complete. Reject ambiguous, malformed, mixed or skipped generations.
    pub fn restart(store: S, id: Identity) -> Result<Self, Error> {
        let mut prior = None;
        for i in 0..2 {
            let b = store.read(i).ok_or(Error::Storage)?;
            if b == ERASED {
                continue;
            }
            let state = State::read(b).ok_or(Error::Invalid)?;
            if state.identity != id {
                return Err(Error::Identity);
            }
            if (state.generation as usize) & 1 != i {
                return Err(Error::Invalid);
            }
            prior = match prior {
                None => Some(state),
                Some(old) => {
                    let (older, newer) = if old.generation < state.generation {
                        (old, state)
                    } else {
                        (state, old)
                    };
                    if older.generation.checked_add(1) != Some(newer.generation)
                        || newer.boot < older.boot
                        || newer.failed_starts < older.failed_starts
                        || older.faults & !newer.faults != 0
                    {
                        return Err(Error::Invalid);
                    }
                    Some(newer)
                }
            }
        }
        let mut state = prior.ok_or(Error::Invalid)?;
        if state.identity.vessel == 0 || state.identity.fit == 0 {
            return Err(Error::Identity);
        }
        state.boot = state.boot.checked_add(1).ok_or(Error::Counter)?;
        let mut j = Self {
            store,
            state,
            healthy: true,
        };
        if state.faults == 0 {
            state.first_loss_boot = state.boot;
            state.first_loss_ms = 0
        }
        state.faults |= crate::RESET;
        j.commit(state)?;
        Ok(j)
    }
    pub fn state(&self) -> State {
        self.state
    }
    pub fn healthy(&self) -> bool {
        self.healthy
    }
    pub fn into_store(self) -> S {
        self.store
    }
    fn commit(&mut self, mut next: State) -> Result<(), Error> {
        if !self.healthy {
            return Err(Error::Storage);
        }
        self.healthy = false;
        next.generation = self.state.generation.checked_add(1).ok_or(Error::Counter)?;
        let i = (next.generation & 1) as usize;
        let data = next.bytes();
        if !self.store.replace(i, &data) || self.store.read(i) != Some(data) {
            return Err(Error::Storage);
        }
        self.state = next;
        self.healthy = true;
        Ok(())
    }
    /// Sticky causes are monotone. The first need for help is independent
    /// of later service labor or shore receipt and retains its boot clock.
    pub fn latch(&mut self, mask: u32, at_ms: u64) -> Result<(), Error> {
        if !self.healthy {
            return Err(Error::Storage);
        }
        let mut s = self.state;
        if mask & !s.faults == 0 {
            return Ok(());
        }
        if s.faults == 0 && mask != 0 {
            s.first_loss_boot = s.boot;
            s.first_loss_ms = at_ms
        }
        s.faults |= mask;
        self.commit(s)
    }
}
impl<S: Store> Attempts for Journal<S> {
    fn failed_starts(&self) -> Option<u8> {
        self.healthy.then_some(self.state.failed_starts)
    }
    fn increment(&mut self) -> Option<u8> {
        let mut s = self.state;
        s.failed_starts = s.failed_starts.checked_add(1)?;
        self.commit(s).ok()?;
        Some(s.failed_starts)
    }
}
