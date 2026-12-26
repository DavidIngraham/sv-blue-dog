//! Static demo adapter. Browser-only identities, disposable signing domain,
//! simulated duplex radio and a checkpointable in-memory observation journal.
//! The native endpoint never accepts these snapshots or grants.
use super::*;
use blue_edge::radio::{self, Gateway};
use blue_edge::{Link, Permit, SMALL, public_key, sha256};

/// A simulator returns the outcome of its last guidance check. This message
/// is a synthetic veto, never an operator credential or a boot grant.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Preview {
    id: u64,
    challenge: String,
    ready: bool,
    #[serde(default)]
    reason: String,
}

/// Bind retries to this signed task, simulation session and local boot.
/// The worker sees only an opaque correlation ID. A browser can simulate
/// sensor or controller behavior, and cannot attest field measurements.
pub fn challenge(task: &Task, epoch: u64, session: &str) -> Value {
    let token = sha256(
        json!(["demo-guidance-v1", session, epoch, task.id, task.signature])
            .to_string()
            .as_bytes(),
    );
    json!({"id":task.id,"metadata":task.metadata,"expires_utc":task.expires_utc,"challenge":token})
}
impl Preview {
    pub fn matches(&self, offer: &Value) -> bool {
        self.id == offer["id"] && self.challenge == offer["challenge"]
    }
}

/// Only the two isolated hosts call this function. Both then run the same
/// signed command, ownership, epoch, sequence and latch checks as the edge.
/// Startup models a powered, installed vessel with its own controller.
/// Stops need no position or guidance. Movement also needs verified scope,
/// usable local status and the correlated response to a guidance request.
/// No command path can attest safe interruption for a firmware update.
pub fn local_permit(
    task: &Task,
    epoch: u64,
    now: u64,
    local: Option<&Event>,
    reply: Option<&Preview>,
) -> Result<Permit> {
    require(
        task.kind == "command" && epoch > 0 && task.metadata["authority_epoch"] == epoch,
        "wrong command boot",
    )?;
    let owner = Permit {
        authority_epoch: epoch,
        sole_owner: true,
        ..Default::default()
    };
    if task.is_stop() {
        return Ok(owner);
    }
    let local = local.ok_or("no local status")?;
    task.verify_status_binding(local, now)?;
    let reply = reply.ok_or("local guidance required")?;
    if !reply.ready {
        let message: String = reply
            .reason
            .chars()
            .filter(|c| c.is_ascii_graphic() || *c == ' ')
            .take(90)
            .collect();
        return Err(if message.trim().is_empty() {
            "guidance rejected".to_string()
        } else {
            message
        });
    }
    Ok(Permit {
        motion_ready: true,
        inventory_complete: true,
        compatible: true,
        power_qualified: true,
        reserve_protected: true,
        local_recovery_ready: true,
        dependencies_available: true,
        ..owner
    })
}

/// A signed command remains an opaque string through JavaScript. In particular
/// a JSON number round trip must never change signed floating point metadata.
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Inbound {
    pub signed: String,
    pub preview: Option<Preview>,
}

pub fn downlink(task: &Task, epoch: u64, session: &str) -> Value {
    let token = challenge(task, epoch, session);
    json!({"signed":serde_json::to_string(task).unwrap(), "challenge":token["challenge"]})
}

impl Inbound {
    pub fn matches(&self, task: &Task, epoch: u64, session: &str) -> bool {
        self.signed == serde_json::to_string(task).unwrap()
            && if task.is_stop() {
                self.preview.is_none()
            } else {
                self.preview
                    .as_ref()
                    .is_some_and(|p| p.matches(&challenge(task, epoch, session)))
            }
    }
}

struct Origin<'a> {
    session: &'a str,
    signer: &'a [u8; 32],
}

#[derive(Default, Serialize, Deserialize)]
struct Window {
    start: u64,
    used: usize,
    total: u64,
}
#[derive(Clone, Serialize, Deserialize)]
struct Delivered {
    event: Event,
    received: u64,
    id: u64,
}
#[derive(Clone, Serialize, Deserialize)]
struct Assigned {
    task: Task,
    previewed: bool,
    // Device journal. Never expose this as a station receipt until returned.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    device_ack: Option<(u64, u64, blue_edge::Receipt)>,
    receipt: Option<(u64, String, String)>,
    /// Station decision (UTC, replacing task). Never a simulated receipt.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    superseded: Option<(u64, u64)>,
}
impl Assigned {
    fn view(&self, at: u64) -> Value {
        let reason;
        let (state, detail) = match self.receipt.as_ref().filter(|x| x.0 <= at) {
            Some((_, s, d)) => (s.as_str(), d.as_str()),
            None if self.superseded.is_some_and(|(when, _)| when <= at) => {
                reason = format!("superseded by stop #{}", self.superseded.unwrap().1);
                ("superseded", reason.as_str())
            }
            None if at >= self.task.expires_utc => ("expired", "no receipt"),
            None => ("queued", ""),
        };
        let t = &self.task;
        json!({"id":t.id,"kind":"command","vessel_id":t.vessel_id,"metadata":t.metadata,"issued_utc":t.issued_utc,"expires_utc":t.expires_utc,"state":state,"detail":detail})
    }
}
#[derive(Default, Serialize, Deserialize)]
struct Boat {
    label: String,
    config: String,
    epoch: u64,
    helm_fault: bool,
    aborted: bool,
    previous: u64,
    current: Option<Task>,
    assignments: Vec<Assigned>,
    channels: BTreeMap<String, Window>,
    pending: Vec<Event>,
    delivered: Vec<Delivered>,
    #[serde(default)]
    last_batch: Option<usize>,
    seen: BTreeMap<String, String>,
    ack: BTreeMap<String, u64>,
}
fn stream(e: &Event) -> String {
    format!("{}|{}", e.source_id, e.epoch)
}
fn key(e: &Event) -> String {
    format!("{}|{}", stream(e), e.seq)
}
fn bytes(v: &impl Serialize) -> usize {
    serde_json::to_vec(v).unwrap().len()
}

impl Boat {
    /// Check the cached setpoint against the original, applied task. A
    /// damaged local copy or old unbound motion must not turn into a new
    /// operator action on reload. Keep the history and all safety latches.
    /// This is a consistency check inside the user's own simulator only.
    fn restore_current(&mut self, id: &str, keys: &blue_edge::Keys, now: u64) {
        let Some(t) = self.current.as_ref() else {
            return;
        };
        let valid = t.kind == "command"
            && t.vessel_id == id
            && t.metadata["config_id"] == self.config
            && t.metadata["authority_epoch"] == self.epoch
            && t.metadata["seq"] == self.previous
            && t.verify(keys).is_ok()
            && (t.is_stop()
                || (t.metadata["status_binding_sha256"].is_string()
                    && !self.aborted
                    && !self.helm_fault))
            && (!matches!(t.metadata["command"].as_str(), Some("steer" | "heading"))
                || now < t.expires_utc)
            && self.assignments.iter().any(|a| {
                a.task == *t && a.superseded.is_none() && {
                    // The device may have committed while its return link
                    // was down. The station's later receipt time is separate.
                    let applied = |at: u64, state: &str| {
                        state == "applied" && at >= t.issued_utc && at < t.expires_utc && at <= now
                    };
                    if let Some((epoch, at, ack)) = &a.device_ack {
                        *epoch == self.epoch && applied(*at, &ack.state)
                    } else {
                        a.receipt
                            .as_ref()
                            .is_some_and(|(at, state, _)| applied(*at, state))
                    }
                }
            });
        if !valid {
            self.current = None;
        }
    }

    fn cut(&self, id: &str, at: u64, limit: usize, summary: bool) -> Vessel {
        let mut history: Vec<_> = self
            .delivered
            .iter()
            .filter(|r| {
                r.received <= at
                    && r.event.utc_s <= at
                    && r.event.kind == "status"
                    && r.event.schema == "blue.status.v1"
            })
            .map(|r| &r.event)
            .collect();
        history.sort_by_key(|e| (e.utc_s, e.epoch, e.seq));
        let start = history.len().saturating_sub(limit);
        let tasks = self
            .assignments
            .iter()
            .filter(|r| r.task.issued_utc <= at)
            .rev()
            .take(if summary { usize::MAX } else { 128 })
            .map(|r| r.view(at))
            .collect();
        let ambiguous = blue_edge::admission::newest(history.iter().copied()).is_err();
        let common_stop = ambiguous
            && history.last().is_some_and(|last| {
                history
                    .iter()
                    .rev()
                    .take_while(|e| e.utc_s == last.utc_s)
                    .all(|e| blue_edge::admission::same_stop_identity(id, last, e))
            });
        Vessel {
            label: self.label.clone(),
            ambiguous,
            common_stop,
            history: history[start..].iter().map(|&x| x.clone()).collect(),
            sequence: self
                .assignments
                .iter()
                .filter(|r| r.task.issued_utc <= at)
                .filter_map(|r| r.task.metadata["seq"].as_u64())
                .max()
                .unwrap_or(0),
            tasks,
        }
    }
    fn exchange(
        &mut self,
        now: u64,
        req: &Value,
        origin: Origin<'_>,
        next: &mut u64,
        gateway: &mut Gateway,
    ) -> Result<Value> {
        require(
            req.as_object().is_some_and(|r| {
                r.keys().all(|k| {
                    matches!(
                        k.as_str(),
                        "op" | "link"
                            | "automatic"
                            | "events"
                            | "vessel_id"
                            | "config_id"
                            | "epoch"
                            | "condition_reset"
                            | "shared_gateway"
                            | "preview"
                            | "uplink_lost"
                            | "inbound"
                            | "ack"
                    )
                })
            }),
            "invalid simulated link step",
        )?;
        require(
            req["epoch"].is_null() || req["epoch"] == self.epoch,
            "wrong local boot",
        )?;
        let station = req["op"] == "radio";
        let device = req["op"] == "device";
        let lost = req["uplink_lost"] == true;
        require(
            req["uplink_lost"].is_null() || (station && req["uplink_lost"].is_boolean()),
            "invalid radio loss indication",
        )?;
        let inbound: Option<Inbound> = read(&req["inbound"])?;
        require(
            device == inbound.is_some()
                && (station || req["ack"].is_null())
                && (!device || (req["events"].is_null() && req["condition_reset"].is_null()))
                && (!(station || device) || req["preview"].is_null()),
            "wrong endpoint payload",
        )?;
        let reply: Option<Preview> = read(&req["preview"])?;
        let route: Link = read(&req["link"])?;
        require(!device || route != Link::Offline, "offline command")?;
        let link = if device { Link::Offline } else { route };
        if !req["automatic"].is_null() {
            require(
                read::<blue_edge::LinkHealth>(&req["automatic"])?.resolve()? == link,
                "selected link disagrees with the simulator health probes",
            )?;
        }
        let events = if req.get("events").is_some() {
            read::<Vec<Event>>(&req["events"])?
        } else {
            vec![]
        };
        require(events.len() <= 100, "batch too large")?;
        let config = req["config_id"].as_str().unwrap_or("SC-01-PV2-960");
        require(
            valid_id(config) && (self.config.is_empty() || self.config == config),
            "edge identity mismatch",
        )?;
        let mut fresh = BTreeMap::new();
        for e in events {
            require(
                e.vessel_id == req["vessel_id"]
                    && e.config_id == config
                    && e.epoch > 0
                    && e.seq > 0
                    && e.utc_s > 0
                    && e.payload.is_object()
                    && [&e.source_id, &e.clock_id, &e.kind, &e.schema]
                        .into_iter()
                        .all(|s| valid_id(s)),
                "invalid observation identity",
            )?;
            e.validate()?;
            let raw = serde_json::to_vec(&e).unwrap();
            require(raw.len() <= 256 * 1024, "oversized observation")?;
            let k = key(&e);
            let digest = sha256(&raw);
            if let Some(prior) = self.seen.get(&k) {
                require(*prior == digest, "observation identity conflict")?;
            } else if let Some((prev, _)) = fresh.get(&k) {
                require(*prev == digest, "observation identity conflict")?;
            } else {
                fresh.insert(k, (digest, e));
            }
        }
        self.config = config.to_owned();
        let duplicates = req["events"].as_array().map_or(0, Vec::len) - fresh.len();
        for (k, (digest, e)) in fresh {
            if e.kind == "status"
                && e.schema == "blue.status.v1"
                && e.payload["boot_epoch"].as_u64() == Some(self.epoch)
                && e.payload["helm_fault"] == true
            {
                self.helm_fault = true;
                self.current = None;
            }
            self.seen.insert(k, digest);
            self.pending.push(e);
        }
        if req["condition_reset"] == true {
            self.epoch = self.epoch.checked_add(1).ok_or("boot exhausted")?;
            self.current = None;
            self.previous = 0;
        }
        let (budget, seconds) = link.allowance();
        let window = self.channels.entry(format!("{link:?}")).or_default();
        if now >= window.start + seconds {
            window.start = now;
            window.used = 0;
        }
        let mut remaining = budget.saturating_sub(window.used);
        let shared = link == Link::LoRa && req["shared_gateway"] == true;
        let outstanding = |a: &Assigned| {
            a.receipt.is_none()
                && a.superseded.is_none()
                && a.task.issued_utc <= now
                && a.task.expires_utc > now
        };
        // The gateway demand and the selected message must agree on
        // acquisition identity, even after a checkpoint or a late retry.
        let shared_first = if shared {
            let pending = self.pending.iter().filter(|e| bytes(*e) <= SMALL);
            let order = |a: &&Event, b: &&Event| radio::acquisition(a).cmp(&radio::acquisition(b));
            let first = pending.clone().min_by(order).map(|oldest| {
                let latest = pending.filter(|e| e.kind == "status").max_by(order);
                let confirmed = self
                    .delivered
                    .iter()
                    .map(|r| &r.event)
                    .filter(|e| e.kind == "status")
                    .max_by(order);
                radio::compact_first(now, latest, oldest, confirmed)
            });
            let demand = self
                .assignments
                .iter()
                .filter(|a| outstanding(a))
                .map(|a| a.task.command_priority())
                .max()
                .unwrap_or_default()
                .max(first.map_or(radio::Priority::Idle, |(p, _)| p));
            remaining = remaining.min(gateway.request(
                now,
                req["vessel_id"].as_str().unwrap_or_default(),
                demand,
            ));
            first.map(|(_, e)| e)
        } else {
            None
        };
        let before = remaining;
        let mut airtime = 0;
        let mut send = |size: usize, reserve: usize, remaining: &mut usize| -> bool {
            let charge = link.charge(size);
            if charge > remaining.saturating_sub(link.charge(reserve)) {
                return false;
            }
            *remaining -= charge;
            airtime += link.airtime_ms(size);
            true
        };
        let mut frame = Value::Null;
        let mut preview = Value::Null;
        let mut receipts = vec![];
        let mut deferred = vec![];
        let keys = command_keys(origin.signer);
        let local = blue_edge::admission::newest(
            self.pending
                .iter()
                .chain(self.delivered.iter().map(|d| &d.event)),
        );
        let mut commands: Vec<_> = self
            .assignments
            .iter_mut()
            .filter(|a| outstanding(a))
            .collect();
        commands.sort_by_key(|a| std::cmp::Reverse(a.task.command_priority()));
        for a in commands
            .into_iter()
            .take(if shared { 1 } else { usize::MAX })
        {
            let t = &a.task;
            let stop = t.is_stop();
            let offer = challenge(t, self.epoch, origin.session);
            if station {
                if let Some((_, _, ack)) = a
                    .device_ack
                    .as_ref()
                    .filter(|(epoch, _, _)| *epoch == self.epoch)
                {
                    let expected = json!({"id":t.id,"receipt":ack});
                    if !lost && req["ack"] == expected && send(bytes(&expected), 0, &mut remaining)
                    {
                        a.receipt = Some((now, ack.state.clone(), ack.detail.clone()));
                        receipts.push(a.view(now));
                        continue;
                    }
                }
                if send(bytes(t), 0, &mut remaining) {
                    a.previewed = true;
                    frame = downlink(t, self.epoch, origin.session);
                }
                break;
            }
            if let Some(rx) = &inbound {
                if !a.previewed || !rx.matches(t, self.epoch, origin.session) {
                    break;
                }
                if let Some((_, _, ack)) = a
                    .device_ack
                    .as_ref()
                    .filter(|(epoch, _, _)| *epoch == self.epoch)
                {
                    frame = json!({"id":t.id,"receipt":ack});
                    break;
                }
            }
            let matched = inbound.as_ref().and_then(|i| i.preview.as_ref()).or(reply
                .as_ref()
                .filter(|p| !stop && a.previewed && p.matches(&offer)));
            let cached = matched.is_some();
            if !device && !cached && !send(bytes(t), if stop { 176 } else { 0 }, &mut remaining) {
                deferred.push(json!({"id":t.id,"reason":"command awaiting link budget"}));
                continue;
            }
            if !stop && t.metadata["authority_epoch"] == self.epoch && !cached {
                if preview.is_null() {
                    a.previewed = true;
                    preview = offer;
                }
                deferred.push(json!({"id":t.id,"reason":"awaiting local guidance check"}));
                continue;
            }
            let decision = (|| {
                t.verify(&keys)?;
                require(
                    t.vessel_id == req["vessel_id"] && t.metadata["config_id"] == self.config,
                    "wrong vessel or configuration",
                )?;
                let permit = local_permit(
                    t,
                    self.epoch,
                    now,
                    if stop { None } else { local.clone()? },
                    matched,
                )?;
                blue_edge::authorize_command(
                    t,
                    permit,
                    self.epoch,
                    self.previous,
                    self.helm_fault || self.aborted,
                )
            })();
            let (state, detail) = match &decision {
                Ok(_) => ("applied", "command recorded, actuator response unconfirmed"),
                Err(reason) => ("rejected", reason.as_str()),
            };
            let ack = blue_edge::Receipt {
                state: state.into(),
                detail: detail.into(),
                next_byte: 0,
            };
            if !device && !send(bytes(&ack), 0, &mut remaining) {
                deferred.push(json!({"id":t.id,"reason":"awaiting return link"}));
                continue;
            }
            if decision.is_ok() {
                self.previous = t.metadata["seq"].as_u64().unwrap();
                self.aborted |= t.metadata["command"] == "abort";
                self.current = Some(t.clone());
            }
            if device {
                frame = json!({"id":t.id,"receipt":ack});
                a.device_ack = Some((self.epoch, now, ack));
                break;
            }
            a.receipt = Some((now, state.into(), detail.into()));
            receipts.push(a.view(now));
        }
        // The edge journal and static host select the same first record,
        // then use the remaining room to close gaps in that stream in order.
        let room_now = radio::payload_budget(link, remaining.saturating_sub(link.charge(32)));
        // Pick history versus newest status using the *original* envelope.
        // A small remainder cannot leapfrog a larger pending observation.
        let max_bytes = if lost {
            0
        } else if shared {
            SMALL
        } else {
            room_now
        };
        let mut batch = Vec::new();
        let mut ack = 0;
        let ready = self
            .pending
            .iter()
            .filter(|e| max_bytes > 0 && bytes(*e) <= max_bytes);
        let order = |a: &&Event, b: &&Event| {
            blue_edge::radio::acquisition(a).cmp(&blue_edge::radio::acquisition(b))
        };
        if let Some(oldest) = ready.clone().min_by(order) {
            let last = self
                .last_batch
                .and_then(|i| self.delivered.get(i))
                .map(|r| &r.event);
            let latest = ready.filter(|e| e.kind == "status").max_by(order);
            let confirmed = latest.and_then(|candidate| {
                self.delivered
                    .iter()
                    .map(|r| &r.event)
                    .filter(|e| e.kind == "status" && e.source_id == candidate.source_id)
                    .map(|e| (e.epoch, e.seq))
                    .max()
            });
            let first =
                shared_first.unwrap_or_else(|| radio::first(last, latest, oldest, confirmed));
            let group = stream(first);
            // A live status may preempt a prior boot, retained history may not.
            let limit = if !shared && group == stream(oldest) {
                100
            } else {
                1
            };
            let seq = first.seq;
            self.pending.sort_by_key(|e| (e.seq != seq, e.seq));
            let mut room = room_now;
            self.pending.retain(|e| {
                if room == 0 || batch.len() >= limit || stream(e) != group {
                    return true;
                }
                let original = bytes(e);
                if original > max_bytes {
                    return true;
                }
                let n = if shared {
                    radio::payload_len(e, link)
                } else {
                    original
                };
                if n > room || !send(n, 32, &mut remaining) {
                    room = 0;
                    return true;
                }
                room = room.saturating_sub(n + 1);
                batch.push(e.clone());
                false
            });
            if !batch.is_empty() {
                self.last_batch = Some(self.delivered.len());
                let prior = self.ack.entry(group.clone()).or_default();
                let has_gap = |seq: u64| {
                    self.pending
                        .iter()
                        .any(|e| stream(e) == group && e.seq == seq)
                };
                while self.seen.contains_key(&format!("{group}|{}", *prior + 1))
                    && !has_gap(*prior + 1)
                {
                    *prior += 1;
                }
                ack = *prior;
                require(
                    send(bytes(&json!({"ack_seq":ack})), 0, &mut remaining),
                    "receipt exceeds reserved space",
                )?;
            }
        }
        let inserted = batch.len();
        for mut event in batch {
            if link == Link::LoRa {
                let payload = if shared {
                    radio::encoded(&event, link)?
                } else {
                    serde_json::to_vec(&event).unwrap()
                };
                debug_assert!(payload.len() <= SMALL);
                radio::transfer(&payload)?;
                if shared {
                    event = radio::observed(&payload, link)?;
                }
            }
            self.delivered.push(Delivered {
                event,
                received: now,
                id: *next,
            });
            *next += 1;
        }
        let sent = before - remaining;
        window.total += sent as u64;
        window.used += sent;
        let mut radio = json!({"enabled":true,"budget_bytes":budget,"remaining_bytes":budget.saturating_sub(window.used),"sent_bytes":sent,"total_bytes":window.total,"airtime_ms":airtime,"window_s":seconds,"retry_utc":window.start+seconds});
        if shared {
            gateway.spend(now, req["vessel_id"].as_str().unwrap_or_default(), sent)?;
            radio["gateway"] = gateway_status(gateway);
        }
        if self.current.as_ref().is_some_and(|t| {
            matches!(t.metadata["command"].as_str(), Some("steer" | "heading"))
                && now >= t.expires_utc
        }) {
            self.current = None;
        }
        let mut meta = self
            .current
            .as_ref()
            .map(|t| t.metadata.clone())
            .unwrap_or(Value::Null);
        if let Some(t) = &self.current {
            meta["task_id"] = json!(t.id);
        }
        let mode = match meta["command"].as_str() {
            Some("mode") => meta["args"]["mode"].as_str().unwrap_or("hold"),
            Some("objective") => "objective",
            Some("loiter") => "loiter",
            Some("steer" | "heading") => "manual",
            _ => "hold",
        };
        let status = json!({"vessel_id":req["vessel_id"],"config_id":config,"boot_epoch":self.epoch,"queued":self.pending.len(),"retained":self.seen.len(),
   "aborted":self.aborted,"helm_fault":self.helm_fault,"mode":mode,"last_command":meta,
   "last_command_utc":self.current.as_ref().map(|t|t.issued_utc),"command_expires_utc":self.current.as_ref().map(|t|t.expires_utc),
   "motion_permitted":false,"gauge_qualified":false});
        Ok(
            json!({"station_utc":now,"frame":frame,"receipts":receipts,"deferred":deferred,"preview":preview,"link":link,
   "radio":radio,"inserted":inserted,"duplicates":duplicates,"ack_seq":ack,"status":status}),
        )
    }
}

#[derive(Default, Serialize, Deserialize)]
struct Journal {
    station: Station,
    #[serde(default)]
    gateway: Gateway,
    boats: BTreeMap<String, Boat>,
    next: u64,
    next_event: u64,
    last_time: u64,
    identity: String,
    #[serde(default)]
    decisions: BTreeMap<u64, (bool, bool)>,
}

/// One instance per browser worker. Never initialized by an HTTP request.
#[derive(Default)]
pub struct Demo {
    data: Journal,
    session: String,
}

// This synthetic session identity is intentionally reproducible locally.
// No field key, update credential or hosted signing service is available.
fn signer(session: &str) -> [u8; 32] {
    let seed = sha256(format!("static-demo-only/{session}").as_bytes());
    seed.as_bytes()[..32].try_into().unwrap()
}
fn command_keys(signer: &[u8; 32]) -> blue_edge::Keys {
    blue_edge::Keys {
        command: public_key(signer),
        release: [0; 32],
        activation: [0; 32],
    }
}

impl Demo {
    /// Serialize directly into the worker output buffer so every stored sample
    /// need not become an intermediate JSON tree on every IndexedDB commit.
    #[cfg(target_arch = "wasm32")]
    pub(crate) fn checkpoint(&self, buffer: &mut Vec<u8>) -> Result<()> {
        require(!self.session.is_empty(), "initialization required")?;
        #[derive(Serialize)]
        struct Snapshot<'a> {
            ok: bool,
            value: &'a Journal,
        }
        buffer.clear();
        serde_json::to_writer(
            buffer,
            &Snapshot {
                ok: true,
                value: &self.data,
            },
        )
        .map_err(|e| e.to_string())
    }
    pub fn call(&mut self, now: u64, req: Value) -> Result<Value> {
        require(now > 0 && now <= 4102444800, "invalid station UTC")?;
        let op = req["op"].as_str().ok_or("missing operation")?;
        if op == "init" {
            let session = req["session"]
                .as_str()
                .filter(|s| valid_id(s))
                .ok_or("isolated session required")?;
            let identity = sha256(session.as_bytes());
            if self.session == session && req["seed"].is_null() {
                return self.call(now, json!({"op":"snapshot"}));
            }
            let mut data = if req["seed"].is_null() {
                Journal {
                    identity: identity.clone(),
                    next: 1,
                    next_event: 1,
                    ..Default::default()
                }
            } else {
                read::<Journal>(&req["seed"])?
            };
            require(data.identity == identity, "foreign session checkpoint")?;
            let vessels = req["vessels"].as_array().ok_or("roster required")?;
            require((1..=12).contains(&vessels.len()), "invalid demo roster")?;
            for v in vessels {
                let id = v["id"]
                    .as_str()
                    .filter(|s| valid_id(s))
                    .ok_or("vessel id required")?;
                let label = v["label"]
                    .as_str()
                    .filter(|s| !s.trim().is_empty() && s.len() <= 128)
                    .ok_or("vessel label required")?;
                data.boats.entry(id.to_owned()).or_insert_with(|| Boat {
                    label: label.into(),
                    epoch: 1,
                    ..Default::default()
                });
            }
            require(
                data.boats.len() <= 12 && now >= data.last_time,
                "demo fleet full or clock rollback",
            )?;
            if !req["seed"].is_null() {
                let keys = command_keys(&signer(session));
                for (id, boat) in &mut data.boats {
                    boat.restore_current(id, &keys, now);
                }
            }
            self.session = session.to_owned();
            self.data = data;
        }
        require(!self.session.is_empty(), "initialization required")?;
        if op == "export" {
            return Ok(json!(self.data));
        }
        require(now >= self.data.last_time, "clock rollback")?;
        let signer = &signer(&self.session);
        self.data.last_time = now;
        if matches!(op, "step" | "radio" | "device") {
            let id = req["vessel_id"].as_str().ok_or("vessel id required")?;
            let boat = self.data.boats.get_mut(id).ok_or("not assigned")?;
            return boat.exchange(
                now,
                &req,
                Origin {
                    session: &self.data.identity,
                    signer,
                },
                &mut self.data.next_event,
                &mut self.data.gateway,
            );
        }
        if op == "events" {
            let id = req["vessel_id"].as_str().ok_or("vessel id required")?;
            let boat = self.data.boats.get(id).ok_or("not assigned")?;
            let kind = req["kind"].as_str().unwrap_or("science");
            let mut events = vec![];
            for row in boat
                .delivered
                .iter()
                .rev()
                .filter(|r| r.event.kind == kind)
                .take(500)
            {
                let (credit, visible) = self
                    .data
                    .decisions
                    .get(&row.id)
                    .copied()
                    .unwrap_or_else(|| (false, public::automatic(&row.event)));
                let mut e = json!(row.event);
                e["id"] = json!(row.id);
                e["credited"] = json!(credit);
                e["published"] = json!(visible);
                events.push(e);
            }
            events.reverse();
            return Ok(json!({"events":events}));
        }
        if matches!(op, "credit" | "track" | "publication") {
            // The visitor owns the synthetic records in this one journal.
            // This has no bearing on fleet or hosted publication privileges.
            require(
                !self.data.station.replaying(&self.data.identity),
                "return to live and review again",
            )?;
            let id = req["id"].as_u64().ok_or("event id required")?;
            let row = self
                .data
                .boats
                .values()
                .flat_map(|b| &b.delivered)
                .find(|r| r.id == id)
                .ok_or("missing record")?;
            let previous = self.data.decisions.get(&id);
            let (credited, published) = previous
                .copied()
                .unwrap_or_else(|| (false, public::automatic(&row.event)));
            let on = req[if op == "credit" {
                "credited"
            } else {
                "published"
            }]
            .as_bool()
            .ok_or("boolean decision required")?;
            let next = public::decide(&row.event, op, on, credited, published, previous.is_some())?;
            if next.0 && !credited {
                let p = &row.event.payload;
                let duplicate = self.data.boats[&row.event.vessel_id]
                    .delivered
                    .iter()
                    .any(|r| {
                        self.data.decisions.get(&r.id).is_some_and(|x| x.0)
                            && r.event.payload["product_id"] == p["product_id"]
                            && r.event.payload["window_id"] == p["window_id"]
                    });
                require(!duplicate, "collection already credited")?;
            }
            if next != (credited, published) {
                self.data.decisions.insert(id, next);
            }
            return Ok(json!({"id":id,"credited":next.0,"published":next.1}));
        }
        if op == "public" {
            let mut tracks = vec![];
            let mut science = vec![];
            for b in self.data.boats.values() {
                for r in &b.delivered {
                    let (credited, visible) = self
                        .data
                        .decisions
                        .get(&r.id)
                        .copied()
                        .unwrap_or_else(|| (false, public::automatic(&r.event)));
                    if visible && r.event.kind == "status" {
                        tracks.push(public::track(r.id, &r.event)?);
                    }
                    if visible && credited {
                        science.push(public::science(r.id, &r.event)?);
                    }
                }
            }
            tracks.sort_by_key(|v| v["id"].as_u64());
            science.sort_by_key(|v| v["id"].as_u64());
            return Ok(json!({"now":now,"demo":true,"tracks":tracks,"science":science}));
        }
        let query = if op == "init" {
            json!({"op":"snapshot"})
        } else {
            req
        };
        let (at, limit) = window(&query, now)?;
        let ctx = Context {
            actor: "visitor".into(),
            session: self.data.identity.clone(),
            admin: false,
            now,
            vessels: self
                .data
                .boats
                .iter()
                .map(|(id, b)| (id.clone(), b.cut(id, at, limit, query["op"] == "summary")))
                .collect(),
            next_id: self.data.next,
        };
        if query["op"] == "summary" {
            let mut view = self.data.station.summary(&ctx, &query)?;
            for r in self.data.boats.values().flat_map(|v| &v.delivered) {
                if r.received <= now {
                    view.observe(
                        &r.event,
                        self.data.decisions.get(&r.id).is_some_and(|x| x.0),
                    );
                }
            }
            return Ok(view.view());
        }
        let (answer, tasks) = self.data.station.execute(&ctx, &query)?;
        for mut task in tasks {
            blue_edge::sign(&mut task, signer)?;
            self.data.next += 1;
            let assignments = &mut self
                .data
                .boats
                .get_mut(&task.vessel_id)
                .unwrap()
                .assignments;
            if task.is_stop() {
                for prior in assignments.iter_mut() {
                    if prior.receipt.is_none()
                        && prior.superseded.is_none()
                        && now < prior.task.expires_utc
                        && task.supersedes(&prior.task)
                    {
                        prior.superseded = Some((now, task.id));
                    }
                }
            }
            assignments.push(Assigned {
                task,
                previewed: false,
                device_ack: None,
                receipt: None,
                superseded: None,
            });
        }
        Ok(answer)
    }
}
