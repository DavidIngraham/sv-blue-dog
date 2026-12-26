//! BS1 is a lossless status-only wire representation. No inter-frame
//! state, prior position, implied boolean, omitted field or precision loss.
//! Journal storage, application schema and authenticity checks are unchanged.
use super::{Event, Link, Result, SMALL, require};
use serde_json::{Map, Number, Value};

const MAGIC: &[u8] = b"BS1";
// Append-only wire indices. Unknown keys fall back to full JSON.
const KEYS: &[&str] = &[
    "lat_deg",
    "lon_deg",
    "datum",
    "boot_epoch",
    "position_valid",
    "recovery",
    "emergency",
    "low_energy",
    "trial_ended",
    "mode",
    "faults",
    "path",
    "link_mode",
    "link_reason",
    "heading_deg",
    "speed_mps",
    "heel_deg",
    "pose",
    "usable_wh",
    "reserve_wh",
    "return_wh",
    "chart_revision",
    "loiter_v1",
    "heading_v1",
    "leg_start",
    "leg_target",
    "wind_mps",
    "wind_from_deg",
    "wind_utc",
    "course_deg",
    "course_utc",
    "task_id",
    "goal_state",
    "terminal",
    "dwell_left_s",
    "service",
    "bench",
    "heartbeat_utc",
    "gauge_qualified",
    "chart_sha256",
    "reach_id",
    "chart_datum",
    "installed_revision",
    "installed_sha256",
    "installed_level_utc",
    "control",
    "trial_s",
    "solar_w",
    "goal",
    "v",
    "ms",
    "nav",
    "hms",
    "h",
    "p",
    "w",
    "r",
    "l",
    "output",
    "fault_mask",
    "first_loss",
    "s1_flags",
    "s1_ms",
    "wind_ms",
    "profile",
    "commissioned_utc",
    "observed_utc",
    "elapsed_s",
    "due_utc",
    "cause",
    "qualified",
    "scheduled",
    "accepted",
    "longest_miss",
    "remote_s",
    "onsite_s",
    "unscheduled",
    "visit_s",
    "cost_minor",
    "currency",
    "censored",
    "mission_deadline_v1",
    "helm_fault",
];
const TEXT: &[&str] = &[
    "SC-01-PV2-960",
    "SC-01-PV2-960-BLANK",
    "demo-utc",
    "WGS84",
    "LoRa",
    "Offline",
    "Auto",
    "Cat-M down",
    "Forced",
    "Sail",
    "Hold",
    "Drift",
    "Retrieve",
    "Finish",
    "Avoid",
    "Helm",
    "Safety",
    "Deadline",
    "Inhibit",
    "Abort",
    "Controller",
    "Stop",
    "sc01",
    "sc02",
    "sc03",
    "sc04",
    "sc05",
    "sc06",
    "sc07",
    "sc08",
    "sc09",
    "sc10",
    "sc11",
    "sc12",
    "transit",
    "loiter",
    "return",
    "assigned",
    "rejected",
    "complete",
    "expired",
    "heading",
    "active",
    "interrupted",
    "synthetic",
    "vc1-dry",
    "science",
    "platform",
];
const _: () = assert!(KEYS.len() <= 128 && TEXT.len() <= 96);

fn varint(out: &mut Vec<u8>, mut x: u64) {
    while x >= 128 {
        out.push(x as u8 | 128);
        x >>= 7;
    }
    out.push(x as u8);
}
fn string(out: &mut Vec<u8>, s: &str) -> Option<()> {
    if let Some(pos) = TEXT.iter().position(|k| *k == s) {
        out.push(32 + pos as u8);
    } else {
        out.push(3);
        out.push(s.len().try_into().ok()?);
        out.extend(s.as_bytes());
    }
    Some(())
}
fn value(out: &mut Vec<u8>, v: &Value, utc: u64, depth: u8) -> Option<()> {
    if depth > 4 {
        return None;
    }
    match v {
        Value::Null => out.push(0),
        Value::Bool(b) => out.push(if *b { 2 } else { 1 }),
        Value::String(s) => string(out, s)?,
        Value::Array(a) => {
            if a.len() > 32 {
                return None;
            }
            out.extend([4, a.len() as u8]);
            for child in a {
                value(out, child, utc, depth + 1)?
            }
        }
        Value::Object(o) => {
            let mut mask = 0u128;
            for key in o.keys() {
                mask |= 1u128 << KEYS.iter().position(|k| *k == key)?;
            }
            let n = (128 - mask.leading_zeros()).div_ceil(8) as usize;
            out.extend([5, n as u8]);
            out.extend(&mask.to_le_bytes()[..n]);
            while mask != 0 {
                let i = mask.trailing_zeros() as usize;
                mask &= mask - 1;
                value(out, o.get(KEYS[i])?, utc, depth + 1)?
            }
        }
        Value::Number(n) => {
            if let Some(x) = n.as_u64() {
                match x {
                    0..128 => out.push(128 + x as u8),
                    _ if x == utc => out.push(18),
                    _ if Some(x) == utc.checked_sub(1) => out.push(19),
                    _ => {
                        out.push(6);
                        varint(out, x)
                    }
                }
            } else if let Some(x) = n.as_i64() {
                out.push(7);
                varint(out, x.unsigned_abs());
            } else {
                let x = n.as_f64()?;
                for power in 0..=8 {
                    let scale = 10u32.pow(power) as f64;
                    let z = (x * scale).round() as i32;
                    // Transport a decimal only when this exact f64, including
                    // the sign of zero, is recovered by integer division.
                    if (f64::from(z) / scale).to_bits() == x.to_bits() {
                        out.push(9 + power as u8);
                        varint(out, u64::from(((z << 1) ^ (z >> 31)) as u32));
                        return Some(());
                    }
                }
                out.push(8);
                out.extend(x.to_le_bytes());
            }
        }
    }
    Some(())
}
fn pack(e: &Event) -> Option<Vec<u8>> {
    if e.kind != "status" || e.schema != "blue.status.v1" || !e.payload.is_object() {
        return None;
    }
    let mut out = Vec::with_capacity(192);
    out.extend(MAGIC);
    string(&mut out, &e.vessel_id)?;
    if e.source_id.strip_suffix("-wasm") == Some(&e.vessel_id) {
        out.push(20)
    } else {
        string(&mut out, &e.source_id)?
    }
    string(&mut out, &e.config_id)?;
    string(&mut out, &e.clock_id)?;
    for n in [e.epoch, e.seq, e.utc_s] {
        varint(&mut out, n);
    }
    value(&mut out, &e.payload, e.utc_s, 0)?;
    Some(out)
}

struct Input<'a> {
    raw: &'a [u8],
    utc: u64,
    nodes: u16,
}
impl<'a> Input<'a> {
    fn take(&mut self, n: usize) -> Option<&'a [u8]> {
        let (s, tail) = self.raw.split_at_checked(n)?;
        self.raw = tail;
        Some(s)
    }
    fn byte(&mut self) -> Option<u8> {
        Some(self.take(1)?[0])
    }
    fn number(&mut self) -> Option<u64> {
        let mut x = 0u64;
        for shift in (0..64).step_by(7) {
            let b = self.byte()?;
            if shift == 63 && b > 1 {
                return None;
            }
            x |= u64::from(b & 127) << shift;
            if b < 128 {
                return Some(x);
            }
        }
        None
    }
    fn text(&mut self, tag: u8) -> Option<String> {
        if tag == 3 {
            let len = self.byte()?;
            return String::from_utf8(self.take(len as usize)?.to_vec()).ok();
        }
        Some(TEXT.get(tag.checked_sub(32)? as usize)?.to_string())
    }
    fn field(&mut self) -> Option<String> {
        let tag = self.byte()?;
        self.text(tag)
    }
    fn value(&mut self, depth: u8) -> Option<Value> {
        if depth > 4 {
            return None;
        }
        self.nodes = self.nodes.checked_sub(1)?;
        let tag = self.byte()?;
        Some(match tag {
            0 => Value::Null,
            1 | 2 => Value::Bool(tag == 2),
            4 => {
                let n = self.byte()?;
                if n > 32 {
                    return None;
                }
                let mut a = Vec::new();
                for _ in 0..n {
                    a.push(self.value(depth + 1)?);
                }
                Value::Array(a)
            }
            5 => {
                let n = self.byte()? as usize;
                let mut raw = [0; 16];
                raw.get_mut(..n)?.copy_from_slice(self.take(n)?);
                let mut mask = u128::from_le_bytes(raw);
                let mut o = Map::new();
                while mask != 0 {
                    let key = KEYS.get(mask.trailing_zeros() as usize)?;
                    mask &= mask - 1;
                    o.insert(key.to_string(), self.value(depth + 1)?);
                }
                Value::Object(o)
            }
            6 => self.number()?.into(),
            7 => i64::try_from(-i128::from(self.number()?)).ok()?.into(),
            8 => Value::Number(Number::from_f64(f64::from_le_bytes(
                self.take(8)?.try_into().ok()?,
            ))?),
            9..=17 => {
                let x = u32::try_from(self.number()?).ok()?;
                let z = (x >> 1) as i32 ^ -(x as i32 & 1);
                Value::Number(Number::from_f64(
                    f64::from(z) / 10u32.pow((tag - 9).into()) as f64,
                )?)
            }
            18 => self.utc.into(),
            19 => self.utc.checked_sub(1)?.into(),
            128.. => u64::from(tag - 128).into(),
            _ => Value::String(self.text(tag)?),
        })
    }
}
fn unpack(raw: &[u8]) -> Option<Event> {
    let mut input = Input {
        raw: raw.strip_prefix(MAGIC)?,
        utc: 0,
        nodes: 256,
    };
    let vessel_id = input.field()?;
    let tag = input.byte()?;
    let source_id = if tag == 20 {
        format!("{vessel_id}-wasm")
    } else {
        input.text(tag)?
    };
    let config_id = input.field()?;
    let clock_id = input.field()?;
    let epoch = input.number()?;
    let seq = input.number()?;
    input.utc = input.number()?;
    let payload = input.value(0)?;
    if !input.raw.is_empty() {
        return None;
    }
    Some(Event {
        vessel_id,
        source_id,
        config_id,
        clock_id,
        epoch,
        seq,
        utc_s: input.utc,
        kind: "status".into(),
        schema: "blue.status.v1".into(),
        payload,
    })
}

/// Request a bounded representation for a particular link. Oversize JSON
/// stays ineligible on LoRa even if compactable. The full application
/// record is validated before encoding and after independent reassembly.
pub fn encoded(e: &Event, link: Link) -> Result<Vec<u8>> {
    e.validate()?;
    let raw = serde_json::to_vec(e).map_err(|_| "invalid observation")?;
    if link != Link::LoRa {
        return Ok(raw);
    }
    require(raw.len() <= SMALL, "oversize observation needs bulk path")?;
    if let Some(b) = pack(e).filter(|b| b.len() < raw.len())
        && unpack(&b).as_ref() == Some(e)
    {
        return Ok(b);
    }
    Ok(raw)
}

/// Whole payload bytes, exclusive of the existing fragment headers. A
/// malformed or ineligible message cannot be sent under any finite limit.
pub fn payload_len(e: &Event, link: Link) -> usize {
    encoded(e, link).map_or(usize::MAX, |v| v.len())
}

/// Decode one complete status or legacy JSON event. Authority and replay
/// checks remain the caller's responsibility. Never pass a partial frame.
pub fn observed(data: &[u8], link: Link) -> Result<Event> {
    if link == Link::LoRa {
        require(data.len() <= SMALL, "oversize local message")?;
    }
    let e: Event = if data.starts_with(MAGIC) {
        require(link == Link::LoRa, "compact status on non-local path")?;
        let e = unpack(data).ok_or("malformed local observation")?;
        require(encoded(&e, link)? == data, "noncanonical local observation")?;
        e
    } else {
        serde_json::from_slice(data).map_err(|_| "malformed JSON observation")?
    };
    e.validate()?;
    Ok(e)
}
