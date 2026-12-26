//! W1F/G upward-facing ultrasonic head. Samples are dual 12-bit ADC words
//! packed ADC2:ADC1 in A,C,B,D shot order. Keep calibration per installed head.
//! A discontinuity in the acquisition engine requires invalidating the reference.
#![no_std]
mod dsp;
pub mod wire;
pub const SAMPLES: usize = 1024;
pub const SHOTS: usize = 4;
pub const PATHS: usize = 8;
pub type Capture = [[u32; SAMPLES]; SHOTS];
pub const BAD_FRAME: u32 = 1;
pub const CLIPPED: u32 = 2;
pub const WEAK: u32 = 4;
pub const SHAPE: u32 = 8;
pub const AMBIGUOUS: u32 = 16;
pub const DISAGREE: u32 = 32;
pub const RANGE: u32 = 64;
pub const DIAGNOSTIC: u32 = 128;

#[derive(Clone, Copy, Debug, Default)]
#[repr(C)]
pub struct Observation {
    pub x: f32,
    pub y: f32,
    pub delay: [f32; PATHS],
    pub min_match: f32,
    pub mismatch: f32,
    pub status: u32,
}
impl Observation {
    fn blank() -> Self {
        Self {
            min_match: 1.0,
            ..Self::default()
        }
    }
    pub fn reject(&mut self, reason: u32) {
        self.status |= reason;
        self.x = 0.;
        self.y = 0.;
    }
}
/// Monotonic capture token. A duplicate or incomplete transfer poisons the token.
pub struct Sequence {
    epoch: u32,
    swap: bool,
    next: usize,
}
impl Sequence {
    pub fn new(epoch: u32, swap: bool) -> Self {
        Self {
            epoch,
            swap,
            next: 0,
        }
    }
    pub fn complete(&mut self, epoch: u32, shot: usize, count: usize, error: bool) -> bool {
        if error || count != SAMPLES || self.epoch != epoch || self.next != shot || shot >= SHOTS {
            self.next = SHOTS + 1;
            return false;
        }
        self.next += 1;
        true
    }
    pub fn ready(&self) -> bool {
        self.next == SHOTS
    }
}
pub fn receiver(tx: usize, lane: usize, swap: bool) -> usize {
    tx ^ if lane ^ usize::from(swap) == 0 { 1 } else { 3 }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Operation {
    Blank,
    Still(u16),
    Measure,
    Step,
}
impl Operation {
    pub fn decode(op: u8, swap: bool) -> Option<Self> {
        Some(match op {
            0 => Self::Blank,
            1 => Self::Still(343),
            2 => Self::Measure,
            3 => Self::Step,
            128..=255 if (op & 1 != 0) == swap => Self::Still(315 + u16::from(op - 128) / 2),
            _ => return None,
        })
    }
}

#[derive(Default)]
pub struct Reference {
    blank: [dsp::Trace; PATHS],
    still: [dsp::Trace; PATHS],
    stage: u8,
    swap: bool,
    still_us: f32,
}
impl Reference {
    pub fn invalidate(&mut self) {
        self.stage = 0
    }
    pub fn calibrated(&self, swap: bool) -> bool {
        self.stage == 2 && self.swap == swap
    }
    /// Same host replay operation encoding as the C reference. Recalibration
    /// failures discard the affected stage even if no measurement is returned.
    pub fn evaluate(&mut self, raw: &Capture, s: &Sequence, op: u8) -> Observation {
        let mut out = Observation::blank();
        if op == 0 {
            self.invalidate()
        }
        if op == 1 || op >= 128 {
            self.stage = self.stage.min(1)
        }
        let Some(op) = Operation::decode(op, s.swap) else {
            out.reject(BAD_FRAME);
            return out;
        };
        if !s.ready()
            || match op {
                Operation::Blank => false,
                Operation::Still(_) => self.stage < 1 || s.swap != self.swap,
                _ => !self.calibrated(s.swap),
            }
        {
            out.reject(BAD_FRAME);
            return out;
        }
        for row in raw {
            out.status |= dsp::rails(row)
        }
        if out.status != 0 {
            return out;
        }
        let mut projected = [dsp::Trace::default(); PATHS];
        for (p, v) in projected.iter_mut().enumerate() {
            *v = dsp::project(&raw[p / 2], p & 1);
            out.status |= dsp::estimate(self, p, v, op, &mut out);
        }
        if out.status != 0 {
            return out;
        }
        match op {
            Operation::Blank => {
                self.stage = 1;
                self.swap = s.swap;
                out.status = DIAGNOSTIC
            }
            Operation::Still(sound) => {
                self.still_us =
                    libm::sqrtf(0.03 * 0.03 / 2. + 0.058 * 0.058) * 1e6 / f32::from(sound);
                self.stage = 2;
                self.swap = s.swap;
                out.status = DIAGNOSTIC
            }
            Operation::Step => out.status = DIAGNOSTIC,
            Operation::Measure => dsp::measure(self, &projected, &mut out),
        }
        out
    }
    /// Proposed W1G diagnostic. No rejected or stale reference may supply a
    /// valid WIND packet. Capture time/boot identity must be mapped by VC1.
    pub fn edges(&self, out: &Observation, swap: bool) -> Option<[f32; 6]> {
        if !self.calibrated(swap) || out.status != 0 {
            return None;
        }
        let e = dsp::paths(self, &out.delay);
        if e[..4].iter().any(|x| !x.is_finite() || x.abs() > 32.)
            || !(0.0..=0.28).contains(&e[4])
            || !(0.0..=11.).contains(&e[5])
        {
            return None;
        }
        Some(e)
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn failed_capture_requires_new_token() {
        for (epoch, shot, n, bad) in [
            (2, 0, 1024, false),
            (1, 1, 1024, false),
            (1, 0, 1023, false),
            (1, 0, 1024, true),
        ] {
            let mut s = Sequence::new(1, false);
            assert!(!s.complete(epoch, shot, n, bad));
            assert!(!s.complete(1, 0, 1024, false));
            assert!(!s.ready())
        }
    }
    #[test]
    fn bad_recalibration_drops_reference() {
        let mut r = Reference::default();
        let mut s = Sequence::new(1, false);
        let mut raw = [[0x0800_0800; SAMPLES]; SHOTS];
        for t in 0..SHOTS {
            assert!(s.complete(1, t, SAMPLES, false))
        }
        assert_eq!(r.evaluate(&raw, &s, 2).status, BAD_FRAME);
        assert_eq!(r.evaluate(&raw, &s, 0).status, DIAGNOSTIC);
        assert_eq!(r.evaluate(&raw, &s, 1).status, WEAK);
        raw[3][1023] = 0x0ffb_0800;
        assert_eq!(r.evaluate(&raw, &s, 0).status, CLIPPED);
        raw[3][1023] = 0x0800_1000;
        assert_eq!(r.evaluate(&raw, &s, 0).status, BAD_FRAME);
        assert!(!r.calibrated(false));
        assert!(r.edges(&Observation::default(), false).is_none());
    }
}
