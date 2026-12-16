//! Optional local-drive health channel. A clear report is a prerequisite,
//! never permission to move. Existing safety and shaft monitors remain live.
use crate::Packet;
pub const DRIVE_HEALTH: usize = 6;
pub const HEALTH_PERIOD_MS: u64 = 100;
pub const HEALTH_DELAY_MS: u64 = 50;
pub const HEALTH_MAX_AGE_MS: u64 = 250;
pub const DRIVE_ENCODER_BITS: u32 = 14;
const SCHEMA: u8 = 1;

#[cfg(feature = "host")]
pub fn worm_health_profile() -> serde_json::Value {
    serde_json::json!({"version":SCHEMA,"channel":DRIVE_HEALTH,"packetVersion":2,
        "periodMs":HEALTH_PERIOD_MS,"delayMs":HEALTH_DELAY_MS,"maxAgeMs":HEALTH_MAX_AGE_MS,
        "encoderBits":DRIVE_ENCODER_BITS})
}

#[derive(Default, Copy, Clone, Debug, PartialEq, Eq)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
#[cfg_attr(feature = "host", serde(rename_all = "lowercase"))]
pub enum HealthReason {
    #[default]
    None,
    Stall,
    Thermal,
    Stale,
    Corrupt,
    Missing,
}

// CRC-16/CCITT-FALSE over source fields in wire order, LE integers.
// Arrival time belongs to the receiver. This checks errors, not identity.
fn integrity(p: &Packet) -> u16 {
    let mut crc = 0xffff_u16;
    for b in p
        .capture
        .to_le_bytes()
        .into_iter()
        .chain(p.epoch.to_le_bytes())
        .chain(p.sequence.to_le_bytes())
        .chain([p.version, p.channel, p.valid, p.count])
        .chain(p.data[0].to_le_bytes())
        .chain(p.data[1].to_le_bytes())
    {
        crc ^= u16::from(b) << 8;
        for _ in 0..8 {
            crc = if crc & 0x8000 != 0 {
                (crc << 1) ^ 0x1021
            } else {
                crc << 1
            };
        }
    }
    crc
}

/// Simulated local publisher and packet-fixture constructor. Reason is the
/// latched drive diagnosis, not a test scenario flag.
pub fn drive_report(capture: u64, epoch: u32, sequence: u32, reason: HealthReason) -> Packet {
    let mut p = Packet {
        capture,
        epoch,
        sequence,
        received: capture.saturating_add(HEALTH_DELAY_MS),
        channel: DRIVE_HEALTH as u8,
        version: 2,
        valid: 1,
        ..Packet::default()
    };
    p.data[0] = SCHEMA as f32;
    p.data[1] = match reason {
        HealthReason::None => 0.,
        HealthReason::Stall => 1.,
        HealthReason::Thermal => 2.,
        _ => -1.,
    };
    p.data[2] = integrity(&p) as f32;
    p
}

#[derive(Clone, Copy, Default)]
pub struct DriveHealth {
    sequence: u32,
    pub first_ms: Option<u64>,
    pub last_ms: Option<u64>,
    pub report_ms: Option<u64>,
    pub reason: HealthReason,
    pub stale: bool,
    pub corrupt: bool,
}
impl DriveHealth {
    fn fault(&mut self, r: HealthReason) {
        if self.reason == HealthReason::None {
            self.reason = r;
        }
        self.stale |= r == HealthReason::Stale;
        self.corrupt |= r == HealthReason::Corrupt;
    }
    pub fn healthy(&self, now: u64) -> bool {
        self.reason == HealthReason::None
            && self
                .last_ms
                .is_some_and(|t| now >= t && now - t <= HEALTH_MAX_AGE_MS)
    }
    pub(crate) fn expired_or_faulted(&mut self, now: u64, armed: bool) -> bool {
        if armed
            && self
                .last_ms
                .is_none_or(|t| now < t || now - t > HEALTH_MAX_AGE_MS)
        {
            self.fault(if self.last_ms.is_none() {
                HealthReason::Missing
            } else {
                HealthReason::Stale
            });
        }
        self.reason != HealthReason::None
    }
    pub(crate) fn receive(&mut self, p: Packet, now: u64, epoch: u32) -> bool {
        if p.epoch != epoch {
            return false;
        }
        if p.version != 2
            || p.valid != 1
            || p.count != 0
            || p.sequence == 0
            || p.capture > p.received
            || p.received > now
            || p.data[0] != SCHEMA as f32
            || !matches!(p.data[1], 0. | 1. | 2.)
            || p.data[2] != integrity(&p) as f32
            || p.data[3..].iter().any(|&x| x != 0.)
        {
            self.fault(HealthReason::Corrupt);
            return false;
        }
        // A reordered adverse report is still evidence of an irreversible
        // local trip in this epoch. Never let it refresh clearance.
        if p.data[1] != 0. {
            self.report_ms.get_or_insert(now);
            self.fault(if p.data[1] == 1. {
                HealthReason::Stall
            } else {
                HealthReason::Thermal
            });
        }
        if self.sequence >= p.sequence || self.last_ms.is_some_and(|t| t >= p.capture) {
            return false;
        }
        if now - p.capture > HEALTH_MAX_AGE_MS
            || self
                .last_ms
                .is_some_and(|t| p.received - t > HEALTH_MAX_AGE_MS)
        {
            self.fault(HealthReason::Stale);
        }
        self.first_ms.get_or_insert(p.capture);
        self.last_ms = Some(p.capture);
        self.sequence = p.sequence;
        self.healthy(now)
    }
}
