//! Examine the actual installed external regional image before any dry run.
//! Read the full digest once outside the steering grant. Preserve a separate
//! mount check on every grant and never fall back to an uncharted corridor.
use blue_sailing::{
    geography::{Chart, Level, Navigator, Policy},
    region::{Approval, Error, Header, Passage, ReadAt, Search, Voyage},
};
use core::cell::RefCell;

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Binding {
    boot: u32,
    digest: [u8; 32],
    origin: [f32; 2],
    target: [f32; 2],
    start: u64,
}
impl Binding {
    pub(crate) fn matches(self, boot: u32, end: f32) -> bool {
        self.boot == boot && self.target == [end, 0.]
    }
}

/// A product of the approved package and active controller policy. A
/// dropped reader must be explicitly reopened and reviewed after reset.
pub struct Mounted<'a> {
    binding: Binding,
    input: &'a dyn ReadAt,
    passage: RefCell<Passage>,
    pub(crate) nav: Navigator,
    policy: Policy,
}
impl<'a> Mounted<'a> {
    pub fn prepare(
        input: &'a dyn ReadAt,
        pin: Approval,
        boot: u32,
        voyage: Voyage,
        policy: Policy,
        level: Option<Level>,
        search: &mut Search,
    ) -> Result<Self, Error> {
        let h = Header::open(input, pin)?;
        h.check_policy(policy)?;
        if boot == 0
            || voyage.revision != pin.revision
            || !voyage
                .origin
                .into_iter()
                .chain(voyage.target)
                .all(f32::is_finite)
        {
            return Err(Error::Policy);
        }
        let mut nav = Navigator::default();
        if level.is_some_and(|x| !nav.receive(policy, x, policy.start)) {
            return Err(Error::MissingLevel);
        }
        let mut passage = Passage::new(h, voyage);
        passage.plan(
            input,
            search,
            policy,
            nav.floor(policy, 0).ok_or(Error::MissingLevel)?,
        )?;
        Ok(Self {
            binding: Binding {
                boot,
                digest: pin.sha256,
                origin: voyage.origin,
                target: voyage.target,
                start: policy.start,
            },
            input,
            passage: RefCell::new(passage),
            nav,
            policy,
        })
    }
    pub fn binding(&self) -> Binding {
        self.binding
    }
    pub fn matches_image(&self, pin: Approval, boot: u64) -> bool {
        self.binding.digest == pin.sha256 && u64::from(self.binding.boot) == boot
    }
    pub fn observation(&mut self, level: Level, utc: u64) -> bool {
        self.nav.receive(self.policy, level, utc)
    }
    pub fn path_metres(&self) -> f32 {
        self.passage.borrow().metres
    }
    pub fn journal(&self) -> blue_sailing::geography::Journal {
        self.nav.log
    }

    /// Caller must also have a live reader from the same device. UTC here
    /// is a local clock observation in seconds, never an upload timestamp.
    pub(crate) fn grant(
        &mut self,
        expected: Binding,
        boot: u32,
        now: u64,
        utc: u64,
    ) -> Option<(&mut Navigator, Chart<'_>)> {
        if self.binding != expected
            || boot != self.binding.boot
            || self.policy.start.checked_add(now / 1000)? != utc
            || utc >= self.policy.valid_to
            || self.nav.floor(self.policy, now).is_none()
        {
            return None;
        }
        let map = Chart::regional(self.input, &self.passage, self.policy)?;
        Some((&mut self.nav, map))
    }
}
