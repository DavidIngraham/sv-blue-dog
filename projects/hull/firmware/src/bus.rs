//! Socket-free S1 diagnostic exchange for the VC1 bench only. A proposal
//! carries a *requested angle*, never permission, phase current or PWM. The
//! receiver can only report independent shaft measurements and local trips.
use crate::state::Identity;
use blue_s1::{Frame, Loop};
use blue_wind::wire::checksum;

pub const SIZE: usize = 48;
pub type Wire = [u8; SIZE];
pub const NO_SHAFT: u8 = 1;
pub const ELECTRICAL: u8 = 2;
pub const STALL: u8 = 4;
pub const THERMAL: u8 = 8;
pub const PROFILE: u8 = 16;
pub const INTERLOCK: u8 = 32;
pub const SAMPLE: u8 = 64;
const VALID_FLAGS: u8 = 127;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[repr(u8)]
pub enum Axis {
    Wing = 1,
    Helm = 2,
}
pub const AXES: [Axis; 2] = [Axis::Wing, Axis::Helm];

impl Axis {
    fn valid(self, a: f32) -> bool {
        a.is_finite()
            && a.abs()
                <= match self {
                    Self::Wing => 3.15,
                    Self::Helm => 1.0,
                }
    }
}

/// One transaction. 'boot' changes on every VC1 restart. Every transaction,
/// including a read-only probe, has a strictly increasing positive sequence.
#[derive(Clone, Copy, Debug)]
pub struct Ticket {
    pub identity: Identity,
    pub boot: u32,
    pub sequence: u32,
    pub issued_ms: u64,
    pub expires_ms: u64,
}

impl Ticket {
    fn header(self, axis: Axis) -> Wire {
        let mut b = [0; SIZE];
        b[..4].copy_from_slice(b"S1D0");
        b[4] = axis as u8;
        for (word, n) in b[8..24].as_chunks_mut::<4>().0.iter_mut().zip([
            self.identity.vessel,
            self.identity.fit,
            self.boot,
            self.sequence,
        ]) {
            *word = n.to_le_bytes()
        }
        b[24..32].copy_from_slice(&self.issued_ms.to_le_bytes());
        b[32..40].copy_from_slice(&self.expires_ms.to_le_bytes());
        b
    }
    pub fn request(self, axis: Axis, angle: Option<f32>) -> Option<Wire> {
        if self.boot == 0
            || self.sequence == 0
            || self.identity.vessel == 0
            || self.identity.fit == 0
            || self.expires_ms <= self.issued_ms
            || self.expires_ms - self.issued_ms > 150
        {
            return None;
        }
        let mut b = self.header(axis);
        if let Some(a) = angle {
            if !axis.valid(a) {
                return None;
            }
            b[5] = 1;
            b[40..44].copy_from_slice(&a.to_le_bytes());
        }
        Some(seal(b))
    }
    pub fn feedback(self, axis: Axis, b: &Wire, now: u64) -> Option<Reading> {
        let header = self.header(axis);
        let at = u64::from_le_bytes(b[24..32].try_into().ok()?);
        if !verified(b)
            || b[0..5] != header[0..5]
            || b[5] != 2
            || b[6] & !VALID_FLAGS != 0
            || b[7] != 0
            || b[8..24] != header[8..24]
            || b[32..40] != header[32..40]
            || at < self.issued_ms
            || at > now
            || now >= self.expires_ms
        {
            return None;
        }
        let angle = angle(b);
        let measured = if b[6] & NO_SHAFT != 0 {
            if angle.to_bits() != 0 {
                return None;
            }
            None
        } else {
            if !axis.valid(angle) {
                return None;
            }
            Some(angle)
        };
        Some(Reading {
            at_ms: at,
            shaft_rad: measured,
            flags: b[6],
        })
    }
}

fn seal(mut b: Wire) -> Wire {
    let crc = checksum(&b[..44]);
    b[44..].copy_from_slice(&crc.to_le_bytes());
    b
}
fn verified(b: &Wire) -> bool {
    seal(*b) == *b
}
fn angle(b: &Wire) -> f32 {
    f32::from_le_bytes(b[40..44].try_into().unwrap())
}

#[derive(Clone, Copy, Debug)]
pub struct Reading {
    pub at_ms: u64,
    pub shaft_rad: Option<f32>,
    pub flags: u8,
}

/// Independent stamps from the ADC and angle producers in one synthetic
/// S1 timer domain. This dry bus requires exact carrier coherence. Actual
/// clock transfer, jitter, angle latency and aperture remain unqualified.
#[derive(Clone, Copy, Debug)]
pub struct Apex {
    pub at_us: u64,
    pub adc_cycle: u32,
    pub encoder_cycle: u32,
}
impl Apex {
    fn synchronized(self, ms: u64, cycle: u32, previous: Option<Self>) -> bool {
        if self.at_us / 1000 != ms || self.adc_cycle != cycle || self.encoder_cycle != cycle {
            return false;
        }
        previous.is_none_or(|prior| {
            let cycles = cycle.wrapping_sub(prior.adc_cycle);
            (1..=i32::MAX as u32).contains(&cycles)
                && self
                    .at_us
                    .checked_sub(prior.at_us)
                    .and_then(|dt| dt.checked_mul(u64::from(blue_s1::profile::HZ)))
                    == Some(u64::from(cycles) * 1_000_000)
        })
    }
}

/// Sensor inputs to one inhibited S1. Positive shaft angles use the V2
/// STATUS contract, independently measured at the output. In particular the
/// FIT1034 motor angle alone cannot establish the wing gear's signed angle.
#[derive(Clone, Copy, Default)]
pub struct Sample {
    pub at_ms: u64,
    pub shaft_rad: Option<f32>,
    pub motor: Option<Frame>,
    pub apex: Option<Apex>,
    pub fit1034_profile_verified: bool,
    pub independent_inhibit: bool,
    pub shunts_valid: bool,
    pub jammed: bool,
}

/// Test receiver for one physical assignment. Successful parsing means only
/// that an isolated telemetry response is possible. Never return PWM.
pub struct Monitor {
    identity: Identity,
    boot: u32,
    axis: Axis,
    last: u32,
    apex: Option<Apex>,
    flags: u8,
    control: Loop,
}
impl Monitor {
    pub fn new(identity: Identity, boot: u32, axis: Axis) -> Self {
        Self {
            identity,
            boot,
            axis,
            last: 0,
            apex: None,
            flags: 0,
            control: Loop::default(),
        }
    }

    pub fn respond(&mut self, b: &Wire, reading: Sample) -> Option<Wire> {
        let seq = u32::from_le_bytes(b[20..24].try_into().ok()?);
        let ticket = Ticket {
            identity: self.identity,
            boot: self.boot,
            sequence: seq,
            issued_ms: u64::from_le_bytes(b[24..32].try_into().ok()?),
            expires_ms: u64::from_le_bytes(b[32..40].try_into().ok()?),
        };
        if seq <= self.last
            || reading.at_ms < ticket.issued_ms
            || reading.at_ms >= ticket.expires_ms
            || ticket.request(self.axis, (b[5] == 1).then(|| angle(b)))? != *b
        {
            return None;
        }
        self.last = seq;
        if !reading.fit1034_profile_verified {
            self.flags |= PROFILE
        }
        if !reading.independent_inhibit {
            self.flags |= INTERLOCK
        }
        if !reading.shunts_valid {
            self.flags |= SAMPLE
        }
        if reading.jammed {
            self.flags |= STALL
        }
        if let Some(f) = reading.motor {
            if f.permit || f.enabled || f.arm || f.request_a != 0.0 {
                self.flags |= INTERLOCK
            }
            if !reading
                .apex
                .is_some_and(|a| a.synchronized(reading.at_ms, f.cycle, self.apex))
            {
                self.flags |= SAMPLE;
            } else {
                self.apex = reading.apex;
            }
            if let Some(fault) = f.sample_fault() {
                self.flags |= if fault == blue_s1::Fault::Thermal {
                    THERMAL
                } else {
                    ELECTRICAL
                };
                self.control.trip(fault);
            }
            // The only branch into the actual S1 loop forces all enables and
            // the torque reference off, including for hostile input frames.
            let safe = Frame {
                arm: false,
                permit: false,
                enabled: false,
                request_a: 0.,
                ..f
            };
            if !matches!(self.control.step(Some(safe)), Ok(None)) {
                self.flags |= INTERLOCK
            }
        } else {
            self.flags |= SAMPLE;
            let _ = self.control.step(None);
        }
        let mut reply = ticket.header(self.axis);
        reply[5] = 2;
        reply[6] = self.flags;
        reply[24..32].copy_from_slice(&reading.at_ms.to_le_bytes());
        if let Some(a) = reading.shaft_rad.filter(|&v| self.axis.valid(v)) {
            reply[40..44].copy_from_slice(&a.to_le_bytes());
        } else {
            reply[6] |= NO_SHAFT;
        }
        Some(seal(reply))
    }
}
