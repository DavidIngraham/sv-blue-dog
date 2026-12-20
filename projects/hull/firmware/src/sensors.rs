//! Bench adapters for actual W1F1 and N1 framing. A local mapping must be
//! supplied by an independent clock exchange. No estimator gets delivery
//! time in place of a missing acquisition time.
use blue_n1::link;
use blue_sailing::{MAX_AGE, Packet, SCAN, WIND};
use blue_wind::wire;

/// Paired timer sample and VC1 clock in this boot. Restrict the extrapolation
/// interval to one freshness window so a wrap cannot look arbitrarily recent.
/// Synchronization accuracy and oscillator drift still require bench evidence.
#[derive(Clone, Copy, Debug)]
pub struct ClockMap {
    pub vc_boot: u32,
    pub node_boot: u32,
    pub raw: u32,
    pub aligned_us: u64,
    pub valid: bool,
}
impl ClockMap {
    fn aligned(self, raw: u32, hz_k: u64, limit_ms: u64) -> Option<u64> {
        let ticks = u64::from(raw.wrapping_sub(self.raw));
        if !(self.valid && self.vc_boot != 0 && self.node_boot != 0 && ticks <= hz_k * limit_ms) {
            return None;
        }
        self.aligned_us.checked_add(1000 * ticks / hz_k)
    }
}

#[derive(Clone, Copy)]
pub struct Report<'a> {
    pub bytes: &'a [u8],
    pub clock: ClockMap,
    pub received_ms: u64,
}

#[derive(Clone, Copy)]
pub struct Wind<'a> {
    pub report: Report<'a>,
    pub requested: u8,
    pub serial: u32,
    pub calibrated: bool,
}

#[derive(Default)]
pub struct WindRx {
    last: Option<(u32, u32, u64)>,
}

impl WindRx {
    /// Commands 7/23 only, with both checksums, calibration, channel swap,
    /// sequence and clock validation. A W1 error header is never a vector.
    pub fn decode(&mut self, w: Wind<'_>, boot: u32, now: u64) -> Option<Packet> {
        let r = w.report;
        let d = wire::decode_edges(r.bytes)?;
        if !w.calibrated
            || !matches!(w.requested, 7 | 23)
            || d.swapped != (w.requested == 23)
            || d.serial == 0
            || d.serial != w.serial
            || r.clock.vc_boot != boot
            || r.received_ms > now
        {
            return None;
        }
        let start = r.clock.aligned(d.start_us, 1000, MAX_AGE[WIND])?;
        // Conservative first acoustic launch, rounded down to milliseconds.
        // V2 transports the four pairs to shot zero + 4.5 ms itself. For
        // admission the full reply must already fit by the receive tick.
        let capture = start.checked_add(u64::from(wire::FIRST_SLOT_US + wire::SETTLE_US))? / 1000;
        let earliest = start.checked_add(u64::from(wire::earliest_edge_us(d.dsp_cycles)?))?;
        if earliest > r.received_ms.checked_mul(1000)?
            || now.checked_sub(capture)? > MAX_AGE[WIND]
            || self.last.is_some_and(|(epoch, serial, t)| {
                epoch != r.clock.node_boot || serial >= d.serial || t >= capture
            })
        {
            return None;
        }
        self.last = Some((r.clock.node_boot, d.serial, capture));
        let mut p = Packet {
            capture,
            received: r.received_ms,
            epoch: boot,
            sequence: d.serial,
            version: 2,
            channel: WIND as u8,
            valid: 1,
            count: 4,
            ..Packet::default()
        };
        p.data[..6].copy_from_slice(&d.values);
        Some(p)
    }
}

#[derive(Default)]
pub struct AisRx {
    source: link::Link,
    cursor: Option<(u32, u32)>,
    heartbeat: Option<u64>,
    /// Last accepted sample remains a replay floor after wire failure.
    heartbeat_floor: Option<u64>,
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Loss {
    Wire,
    Clock,
    Epoch,
    Sequence,
    Radio,
    Position,
}

impl AisRx {
    pub fn live(&self, now: u64) -> bool {
        self.heartbeat
            .and_then(|t| now.checked_sub(t))
            .is_some_and(|d| d <= MAX_AGE[SCAN])
    }
    /// Return a position in the native AIS units only after a synchronized
    /// heartbeat. Neither a heartbeat nor an empty queue is a clear scan.
    pub fn receive(
        &mut self,
        r: Report<'_>,
        boot: u32,
        now: u64,
    ) -> Result<Option<link::Position>, Loss> {
        let result = self.decode(r, boot, now);
        if result.is_err() {
            self.heartbeat = None;
            self.source.invalidate();
            // Keep the last consumed sequence. A repeated old heartbeat
            // cannot establish a fresh synchronization after a wire fault.
            // Rebinding another node boot needs an explicit receiver reset.
        }
        result
    }
    fn decode(
        &mut self,
        r: Report<'_>,
        boot: u32,
        now: u64,
    ) -> Result<Option<link::Position>, Loss> {
        let mut reader = link::Reader::default();
        if !(2..=link::WIRE).contains(&r.bytes.len())
            || r.bytes[0] != 0x7e
            || r.bytes.last() != Some(&0x7e)
            || r.bytes[1..r.bytes.len() - 1].contains(&0x7e)
        {
            return Err(Loss::Wire);
        }
        for &b in &r.bytes[..r.bytes.len() - 1] {
            reader.push(b).map_err(|_| Loss::Wire)?;
        }
        let msg = reader
            .push(0x7e)
            .map_err(|_| Loss::Wire)?
            .ok_or(Loss::Wire)?;
        if msg.epoch != r.clock.node_boot || r.clock.vc_boot != boot {
            return Err(Loss::Epoch);
        }
        let captured = r
            .clock
            .aligned(msg.sample, 125, MAX_AGE[SCAN])
            .ok_or(Loss::Clock)?
            / 1000;
        if captured > r.received_ms || r.received_ms > now || now - captured > MAX_AGE[SCAN] {
            return Err(Loss::Clock);
        }
        if msg.faults != 0 {
            return Err(Loss::Radio);
        }
        if self.heartbeat.is_none() && msg.channel != link::HEALTH {
            return Err(Loss::Sequence);
        }
        if self
            .cursor
            .map_or(msg.channel != link::HEALTH, |(epoch, seq)| {
                epoch != msg.epoch || seq.wrapping_add(1) != msg.sequence
            })
        {
            return Err(Loss::Sequence);
        }
        self.cursor = Some((msg.epoch, msg.sequence));
        let position = self.source.accept(Some(msg), true, true);
        if msg.channel == link::HEALTH {
            if self.heartbeat_floor.is_some_and(|t| captured <= t)
                || self.heartbeat.is_some_and(|t| captured - t > MAX_AGE[SCAN])
            {
                return Err(Loss::Clock);
            }
            self.heartbeat = Some(captured);
            self.heartbeat_floor = Some(captured);
            return Ok(None);
        }
        if !self.live(now) {
            return Err(Loss::Clock);
        }
        position.map(Some).ok_or(Loss::Position)
    }
}
