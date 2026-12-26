//! One synthetic, half-duplex gateway. The station still imposes the
//! separate per-vessel window and serializes actual modeled radio airtime.
//! An available byte is not a permit, message or completeness guarantee.
use crate::{Event, Link, Result, require};
use serde::{Deserialize, Serialize};
use std::collections::VecDeque;

#[derive(Clone, Serialize, Deserialize)]
struct Waiter {
    vessel: String,
    seen: u64,
    #[serde(default)]
    priority: Priority,
}

/// Priority at the common half-duplex gateway. Replayed history cannot
/// replace the latest confirmed status, even if the acquisition UTC moved.
#[derive(Default, Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Priority {
    #[default]
    Idle,
    History,
    Current,
    Due,
    /// Comparative scheduler. Earlier confirmed UTC wins behind urgent
    /// traffic. Never rank a command by an observation or by clock age.
    ByAge(std::cmp::Reverse<u64>),
    Urgent,
    /// Live stop orders precede previews, telemetry and background work.
    Hold,
    Abort,
}

/// The normal challenge promotes every new status, including at 7.5 s.
/// At half of the E-120 30 s interval it takes precedence over ordinary
/// updates. This scheduling margin is an experiment, not a field bound.
pub fn compact_first<'a>(
    now: u64,
    latest: Option<&'a Event>,
    oldest: &'a Event,
    confirmed: Option<&Event>,
) -> (Priority, &'a Event) {
    candidate(now, latest, oldest, confirmed, false)
}

/// A separate pacing control promotes routine telemetry at 15 s while
/// retaining every original event. Safety and boot changes bypass pacing.
pub fn candidate<'a>(
    now: u64,
    latest: Option<&'a Event>,
    oldest: &'a Event,
    confirmed: Option<&Event>,
    paced: bool,
) -> (Priority, &'a Event) {
    use super::{acquisition, urgent};
    let Some(cur) = latest else {
        return (Priority::History, oldest);
    };
    let Some(prior) = confirmed else {
        return (
            if urgent(cur) {
                Priority::Urgent
            } else {
                Priority::Due
            },
            cur,
        );
    };
    if acquisition(cur) <= acquisition(prior) {
        return (Priority::History, oldest);
    }
    if cur.epoch != prior.epoch
        || cur.source_id != prior.source_id
        || [
            "emergency",
            "recovery",
            "helm_fault",
            "faults",
            "boot_epoch",
            "task_id",
            "low_energy",
            "trial_ended",
        ]
        .iter()
        .any(|k| cur.payload[*k] != prior.payload[*k])
    {
        return (Priority::Urgent, cur);
    }
    // A held-frame contact is useful but cannot inherit the deadline of
    // a stale sensor sample. Compare only within one boot and after all
    // safety transitions. The original event UTC is never rewritten.
    if cur.utc_s == prior.utc_s
        && let Some(hb) = cur.payload["heartbeat_utc"].as_u64()
    {
        let last = prior.payload["heartbeat_utc"]
            .as_u64()
            .unwrap_or(prior.utc_s);
        return if hb > last && hb <= now {
            (Priority::Current, cur)
        } else {
            (Priority::History, oldest)
        };
    }
    if now.checked_sub(prior.utc_s).is_none_or(|s| s >= 15) || cur.utc_s < prior.utc_s {
        return (Priority::Due, cur);
    }
    if !paced {
        return (Priority::Current, cur);
    }
    if oldest.kind == "status" && acquisition(oldest) > acquisition(prior) {
        (Priority::Idle, oldest)
    } else {
        (Priority::History, oldest)
    }
}

/// One station's persistent arbitration state. Offers are serialized by
/// the same host transaction as the vessel exchange. A roll-back cannot
/// buy another turn. Waiting demand expires after one silent link window
/// so a disconnected hull cannot block progress indefinitely.
#[derive(Default, Clone, Serialize, Deserialize)]
pub struct Gateway {
    start: u64,
    last: u64,
    used: usize,
    pub total: u64,
    queue: VecDeque<Waiter>,
    #[serde(skip)]
    grant: Option<(u64, String, usize)>,
}
impl Gateway {
    pub fn used(&self) -> usize {
        self.used
    }
    pub fn remaining(&self) -> usize {
        Link::LoRa.allowance().0.saturating_sub(self.used)
    }
    pub fn retry_utc(&self) -> u64 {
        self.start.saturating_add(Link::LoRa.allowance().1)
    }

    /// Return the maximum *wire* bytes this vessel can use now. Time in
    /// station UTC seconds. Urgent commands and changed safety reports
    /// have precedence. Within a priority class the longest waiter wins.
    /// Limit each telemetry turn to one whole record while sharing a link.
    pub fn offer(&mut self, now: u64, vessel: &str, pending: bool, urgent: bool) -> usize {
        self.request(
            now,
            vessel,
            if urgent {
                Priority::Urgent
            } else if pending {
                Priority::Current
            } else {
                Priority::Idle
            },
        )
    }

    /// Resolve a single station poll. Never allocate transferable capacity,
    /// credit for a failed frame, or more than the remaining shared bytes.
    pub fn request(&mut self, now: u64, vessel: &str, priority: Priority) -> usize {
        self.grant = None;
        if now == 0 || now < self.last || vessel.is_empty() || vessel.len() > 128 {
            return 0;
        }
        if self.last == 0 || now >= self.retry_utc() {
            self.start = now;
            self.used = 0;
        }
        self.last = now;
        let wait = Link::LoRa.allowance().1;
        self.queue
            .retain(|w| now.saturating_sub(w.seen) < wait || w.vessel == vessel);
        if priority == Priority::Idle {
            self.queue.retain(|w| w.vessel != vessel);
            return 0;
        }
        if let Some(w) = self.queue.iter_mut().find(|w| w.vessel == vessel) {
            w.seen = now;
            w.priority = priority;
        } else {
            // The challenge covers up to twelve registered vessels.
            if self.queue.len() >= 12 {
                return 0;
            }
            self.queue.push_back(Waiter {
                vessel: vessel.into(),
                seen: now,
                priority,
            });
        }
        // Reverse iteration + max (last tie) selects the oldest equal turn.
        let winner = self.queue.iter().rev().max_by_key(|w| w.priority);
        if winner.is_none_or(|w| w.vessel != vessel) {
            return 0;
        }
        let room = self.remaining();
        self.grant = Some((now, vessel.into(), room));
        room
    }

    /// Finish the same poll. Count all headers and both directions, even
    /// for an attempted transfer for which no acknowledgement arrives.
    /// Zero means deferred. It never silently consumes the waiting turn.
    pub fn spend(&mut self, now: u64, vessel: &str, wire: usize) -> Result<()> {
        let grant = self.grant.take();
        if wire == 0 {
            return Ok(());
        }
        require(
            grant.is_some_and(|(stamp, v, room)| stamp == now && v == vessel && wire <= room)
                && wire <= self.remaining(),
            "no current shared radio turn",
        )?;
        self.total = self
            .total
            .checked_add(wire as u64)
            .ok_or("radio accounting overflow")?;
        self.used += wire;
        self.queue.retain(|w| w.vessel != vessel);
        Ok(())
    }
}
