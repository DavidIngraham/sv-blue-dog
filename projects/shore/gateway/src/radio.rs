//! Local link simulation. One logical record at a time. A fragment body is
//! 92 bytes or less. Header fields are digest[32], total bytes u16 LE,
//! zero-based index and fragment count. Header integrity is not authority.
//! Reassemble, then verify the signed task or deliver the original event to
//! the station with its own scope credential. Physical airtime is unqualified.

use super::{Event, Link, Result, SMALL, require};
use sha2::{Digest, Sha256};
mod compact;
mod gateway;
pub use compact::{encoded, observed, payload_len};
pub use gateway::{Gateway, Priority, candidate, compact_first};

/// A local safety report can request a radio turn, never a motion permit.
pub fn urgent(e: &Event) -> bool {
    e.kind == "status"
        && e.schema == "blue.status.v1"
        && (e.payload["emergency"] == true
            || e.payload["recovery"] == true
            || e.payload["helm_fault"] == true
            || e.payload["faults"]
                .as_array()
                .is_some_and(|v| !v.is_empty()))
}
/// Compare only safety state with the last received status. A historical
/// retry or an already reported persistent fault cannot seize every turn.
pub fn urgent_change(e: &Event, last: Option<&Event>) -> bool {
    urgent(e)
        && last.is_none_or(|prior| {
            acquisition(e) > acquisition(prior)
                && [
                    "emergency",
                    "recovery",
                    "helm_fault",
                    "faults",
                    "boot_epoch",
                ]
                .iter()
                .any(|k| e.payload[*k] != prior.payload[*k])
        })
}

const HEADER: usize = 36;
const PAYLOAD: usize = 92;
pub const FRAME: usize = HEADER + PAYLOAD;

/// Maximum whole observation after reserving receipt space on this path.
pub fn payload_budget(link: Link, wire: usize) -> usize {
    if link == Link::Offline {
        return 0;
    }
    if link != Link::LoRa {
        return wire.min(1024 * 1024 - 1024);
    }
    let (mut low, mut high) = (0, SMALL);
    while low < high {
        let mid = (low + high).div_ceil(2);
        if link.charge(mid) <= wire {
            low = mid;
        } else {
            high = mid - 1;
        }
    }
    low
}

/// The acquisition sequence orders a source within each monotone boot.
/// UTC can step backwards on a GNSS correction. It cannot reorder gaps.
pub fn acquisition(e: &Event) -> (u64, u64, &str) {
    (e.epoch, e.seq, &e.source_id)
}

/// Serve the latest status first. Once that status has been acknowledged,
/// give one missed observation a turn even if another status now fits.
/// New control outcomes and safety indications retain priority. A lost
/// acknowledgement cannot consume this turn. The two journals store their
/// own last confirmed head and use this same policy to select the next one.
pub fn first<'a>(
    last: Option<&Event>,
    latest: Option<&'a Event>,
    oldest: &'a Event,
    confirmed: Option<(u64, u64)>,
) -> &'a Event {
    let Some(current) = latest.filter(|e| confirmed.is_none_or(|prior| (e.epoch, e.seq) > prior))
    else {
        return oldest;
    };
    let Some(sent) = last.filter(|e| e.kind == "status") else {
        return current;
    };
    if acquisition(oldest) > acquisition(sent) {
        return current;
    }
    let urgent = acquisition(current) >= acquisition(sent)
        && ["faults", "emergency", "recovery", "task_id", "boot_epoch"]
            .iter()
            .any(|k| current.payload[*k] != sent.payload[*k]);
    if urgent { current } else { oldest }
}

pub(crate) fn wire_len(payload: usize) -> usize {
    payload + HEADER * payload.div_ceil(PAYLOAD)
}

/// Semtech SX1276 section 4.1.1.7. Hypothetical SF7, 125 kHz, coding 4/5,
/// explicit length, CRC, eight-symbol preamble, no low-rate optimization.
/// Symbol time is 1024 us. Round up after summing all fragments.
pub(crate) fn airtime_ms(bytes: usize) -> u64 {
    if bytes > SMALL {
        return u64::MAX;
    }
    let mut us = 0;
    for offset in (0..bytes).step_by(PAYLOAD) {
        let length = (bytes - offset).min(PAYLOAD) + HEADER;
        let symbols = 8 + (8 * length + 16).div_ceil(28) * 5;
        us += 256 * (4 * symbols + 49);
    }
    (us as u64).div_ceil(1000)
}

/// Split only after checking the original record size and class at the edge.
pub fn split(data: &[u8]) -> Result<Vec<Vec<u8>>> {
    require(
        (1..=SMALL).contains(&data.len()),
        "invalid local record length",
    )?;
    let digest = Sha256::digest(data);
    let mut packets = Vec::new();
    for (i, body) in data.chunks(PAYLOAD).enumerate() {
        let mut f = digest.to_vec();
        f.extend((data.len() as u16).to_le_bytes());
        f.push(i as u8);
        f.push(data.len().div_ceil(PAYLOAD) as u8);
        f.extend(body);
        packets.push(f);
    }
    Ok(packets)
}

/// One bounded reception, valid in any order. Missing frames withhold the
/// record. Conflicting frames terminate this attempt. A session restart can
/// retry the original record from the durable journal.
#[derive(Default)]
pub struct Assembly {
    tag: Option<([u8; 32], usize)>,
    parts: Vec<Option<Vec<u8>>>,
    stopped: bool,
}

impl Assembly {
    pub fn push(&mut self, frame: &[u8]) -> Result<Option<Vec<u8>>> {
        require(!self.stopped, "reassembly is closed")?;
        self.stopped = true;
        require(
            (HEADER + 1..=FRAME).contains(&frame.len()),
            "malformed link frame",
        )?;
        let digest: [u8; 32] = frame[..32].try_into().unwrap();
        let n = u16::from_le_bytes([frame[32], frame[33]]) as usize;
        let i = frame[34] as usize;
        let count = frame[35] as usize;
        require(
            (1..=SMALL).contains(&n)
                && count == n.div_ceil(PAYLOAD)
                && i < count
                && frame.len() - HEADER == (n - i * PAYLOAD).min(PAYLOAD),
            "bad frame shape",
        )?;
        if self.tag.is_none() {
            self.tag = Some((digest, n));
            self.parts.resize(count, None)
        }
        require(self.tag == Some((digest, n)), "mixed records")?;
        let got = self.parts[i].get_or_insert_with(|| frame[HEADER..].to_vec());
        require(*got == frame[HEADER..], "conflicting frame retry")?;
        if self.parts.iter().any(Option::is_none) {
            self.stopped = false;
            return Ok(None);
        }
        let data: Vec<u8> = self.parts.iter().flatten().flatten().copied().collect();
        require(
            <[u8; 32]>::from(Sha256::digest(&data)) == digest,
            "record integrity failed",
        )?;
        Ok(Some(data))
    }
}

pub fn transfer(data: &[u8]) -> Result<()> {
    let mut rx = Assembly::default();
    let mut message = None;
    for frame in split(data)? {
        message = rx.push(&frame)?;
    }
    require(message.as_deref() == Some(data), "missing frame")
}
