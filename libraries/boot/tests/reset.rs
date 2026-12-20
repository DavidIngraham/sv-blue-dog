//! Public software-only vectors from tools/peripherals/boot_fixture.py.
//! Exercise the signed service, including reset after a torn flash mutation.
use blue_boot::{Config, Identity, REQUEST, Service, Storage, Supervisor};
use std::cell::Cell;

fn vector<const N: usize>(name: &str) -> [u8; N] {
    let (_, hex) = include_str!("frames.txt")
        .lines()
        .filter_map(|s| s.split_once(' '))
        .find(|(k, _)| *k == name)
        .unwrap();
    assert_eq!(hex.len(), 2 * N);
    std::array::from_fn(|i| u8::from_str_radix(&hex[2 * i..2 * i + 2], 16).unwrap())
}
fn config() -> Config {
    Config {
        context: vector("context"),
        release: vector("release"),
        authority: vector("authority"),
        epoch: 13,
        trial_ticks: 10,
    }
}

#[derive(Clone)]
struct Flash<const UNIT: usize> {
    data: [[u8; 256]; 4],
    remaining: Option<usize>,
}
impl<const UNIT: usize> Flash<UNIT> {
    fn provision() -> Self {
        let mut f = Self {
            data: [[255; 256]; 4],
            remaining: None,
        };
        f.data[0][..208].copy_from_slice(&vector::<208>("factory"));
        assert!(config().factory(&mut f));
        assert_eq!(f.data[2][..64], vector::<64>("selector"));
        assert!(!config().factory(&mut f));
        f
    }
    fn apply(&mut self, page: usize, i: usize, data: &[u8]) -> bool {
        let n = self.remaining.unwrap_or(usize::MAX).min(data.len());
        self.data[page][i..i + n].copy_from_slice(&data[..n]);
        if let Some(ref mut left) = self.remaining {
            *left -= n;
            return *left != 0;
        }
        true
    }
}
impl<const UNIT: usize> Storage for Flash<UNIT> {
    const UNIT: usize = UNIT;
    const CAPACITY: usize = 256;
    fn region(&self, i: usize) -> &[u8] {
        &self.data[i][..if i < 2 { 256 } else { 64 }]
    }
    fn erase(&mut self, i: usize) -> bool {
        self.apply(i, 0, &[255; 256][..if i < 2 { 256 } else { 64 }])
    }
    fn program(&mut self, i: usize, offset: usize, data: &[u8]) -> bool {
        assert!(offset.is_multiple_of(UNIT) && data.len().is_multiple_of(UNIT));
        assert!(
            self.region(i)[offset..offset + data.len()]
                .iter()
                .zip(data)
                .all(|(a, b)| a & b == *b)
        );
        for (j, chunk) in data.chunks(UNIT).enumerate() {
            if !self.apply(i, offset + j * UNIT, chunk) {
                return false;
            }
        }
        true
    }
}
#[derive(Default)]
struct Guard {
    now: Cell<u64>,
    armed: Option<u64>,
    closed: bool,
    fail_arm: bool,
    observation_ticks: u64,
    unhealthy: bool,
}
impl Supervisor for Guard {
    fn now(&self) -> u64 {
        self.now.get()
    }
    fn maintenance(&self) -> bool {
        !self.closed
    }
    fn arm(&mut self, t: u64) -> bool {
        assert!(self.armed.replace(t).is_none());
        !self.fail_arm
    }
    fn observe(&mut self, id: &Identity, epoch: u64) -> bool {
        assert_eq!(id, &vector::<REQUEST>("trial")[12..44]);
        assert_eq!(epoch, 13);
        self.now.set(self.now.get() + self.observation_ticks);
        !self.unhealthy
    }
}
fn stage<S: Storage>(s: &mut Service<S, Guard>) {
    for name in ["begin", "first", "first", "second"] {
        let (reply, trial) = s.request(&vector(name));
        assert_eq!(reply, vector(&format!("{name}_reply")));
        assert_eq!(trial, None)
    }
}
#[test]
fn signed_vectors_and_local_confirmation() {
    let mut flash = Flash::<16>::provision();
    let mut g = Guard::default();
    g.now.set(145);
    let mut s = Service::open(&mut flash, &mut g, config()).unwrap();
    assert!(!s.local_confirm());
    let mut frame = vector::<REQUEST>("begin");
    frame[71] ^= 1;
    assert_eq!(s.request(&frame).0[5], 0);
    assert_eq!(s.request(&vector("begin")).0[5], 1);
    assert_eq!(s.request(&vector("second")).0[5], 0);
    assert_eq!(s.request(&vector("trial")).1, None);
    stage(&mut s);
    for name in ["conflict", "bad_grant"] {
        assert_eq!(s.request(&vector(name)).0[5], 0)
    }
    assert_eq!(s.verified_slot(), Some(0));
    assert_eq!(
        s.request(&vector("trial")),
        (vector("trial_reply"), Some(1))
    );
    assert_eq!(s.request(&vector("trial")).0[5], 0);
    assert_eq!(s.verified_slot(), Some(1));
    assert!(s.local_confirm());
    assert_eq!(s.verified_slot(), None);
    assert!(!s.local_confirm());
    assert_eq!(g.armed, Some(150));
    assert_eq!(flash.data[1][..208], vector::<208>("candidate"));
    let mut after = config();
    after.epoch += 1;
    assert_eq!(
        Service::open(&mut flash, &mut Guard::default(), after)
            .unwrap()
            .verified_slot(),
        Some(1)
    );
    flash.data[1][128] ^= 1;
    assert!(Service::open(&mut flash, &mut Guard::default(), after).is_none());
}
#[test]
fn invalid_layout_identity_and_guards() {
    let mut f = Flash::<4>::provision();
    let mut cfg = config();
    let mut g = Guard::default();
    cfg.release = cfg.authority;
    assert!(Service::open(&mut f, &mut g, cfg).is_none());
    cfg = config();
    cfg.context[0] ^= 1;
    assert!(Service::open(&mut f, &mut g, cfg).is_none());
    g.closed = true;
    assert_eq!(
        Service::open(&mut f, &mut g, config())
            .unwrap()
            .request(&vector("begin"))
            .0[5],
        0
    );
    f.data[3] = f.data[2];
    assert!(Service::open(&mut f, &mut g, config()).is_none())
}
#[test]
fn trial_expiry_failed_arm_and_stale_epochs() {
    for case in 0..5 {
        let mut f = Flash::<4>::provision();
        let mut cfg = config();
        let mut g = Guard::default();
        match case {
            0 => g.fail_arm = true,
            1 => g.now.set(150),
            2 => cfg.epoch += 1,
            3 => g.observation_ticks = 10,
            _ => g.unhealthy = true,
        }
        let mut s = Service::open(&mut f, &mut g, cfg).unwrap();
        stage(&mut s);
        let trial = s.request(&vector("trial")).1;
        assert_eq!(trial, (case >= 3).then_some(1));
        assert!(!s.local_confirm());
        if case == 0 || case == 3 {
            assert_eq!(s.verified_slot(), None)
        }
        assert_eq!(s.request(&vector("trial")).1, None);
        let mut next = config();
        next.epoch = 15;
        assert_eq!(
            Service::open(&mut f, &mut Guard::default(), next)
                .unwrap()
                .verified_slot(),
            Some(0)
        )
    }
}
fn cuts<const UNIT: usize>() {
    let mut orig = Flash::<UNIT>::provision();
    orig.data[1] = [0; 256];
    orig.data[3] = [0; 256];
    const ALL: usize = 256 + 208 + 64 + 64;
    for prefix in 0..=ALL {
        let mut flash = orig.clone();
        flash.remaining = Some(prefix);
        let mut g = Guard::default();
        let mut service = Service::open(&mut flash, &mut g, config()).unwrap();
        for op in ["begin", "first", "second", "trial"] {
            if service.request(&vector(op)).0[5] == 0 {
                break;
            }
        }
        assert!(!service.local_confirm());
        assert!(service.verified_slot().is_none());
        assert_eq!(service.request(&vector("begin")).0[5], 0);
        assert_eq!(flash.data[0], orig.data[0]);
        assert_eq!(flash.data[2], orig.data[2]);
        for epoch in [14, 15] {
            let mut cfg = config();
            cfg.epoch = epoch;
            let slot = Service::open(&mut flash, &mut Guard::default(), cfg)
                .unwrap()
                .verified_slot();
            assert_eq!(slot, Some(usize::from(prefix == ALL)), "cut {prefix}");
        }
    }
}
#[test]
fn durable_prefixes() {
    cuts::<4>();
    cuts::<8>();
    cuts::<16>();
}
