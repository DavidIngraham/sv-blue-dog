//! The local demonstration uses the same durable journal, signed offers and receipts.
use super::*;
use blue_edge::{Edge, Event, Link, Permit, Receipt};
use blue_station::demo::{Inbound, Preview, challenge, downlink, local_permit};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Step {
    vessel_id: String,
    config_id: Option<String>,
    link: Link,
    automatic: Option<blue_edge::LinkHealth>,
    #[serde(default)]
    events: Vec<Event>,
    healthy: Option<bool>,
    epoch: Option<u64>,
    restart: Option<bool>,
    condition_reset: Option<bool>,
    publish_track: Option<bool>,
    radio: Option<bool>,
    shared_gateway: Option<bool>,
    preview: Option<Preview>,
    #[serde(default)]
    ack: Value,
    #[serde(default)]
    uplink_lost: bool,
    inbound: Option<Inbound>,
    #[serde(skip)]
    station: bool,
}

/// Explicitly simulate a secured maintenance location. An initial hold
/// state, expired manual control or a safety stop is not an applied Hold.
/// The signed activation, staged image and independent trial remain required.
fn maintenance(status: &Value, link: Link, epoch: u64) -> Permit {
    let last = &status["last_command"];
    let secured = link == Link::Dock
        && status["mode"] == "hold"
        && last["command"] == "mode"
        && last["args"]["mode"] == "hold"
        && last["authority_epoch"] == epoch
        && last["task_id"].is_u64()
        && status["aborted"] == false
        && status["helm_fault"] == false
        && status["trial"].is_null();
    if !secured {
        return Permit::default();
    }
    Permit {
        authority_epoch: epoch,
        inventory_complete: true,
        compatible: true,
        sole_owner: true,
        safe_to_interrupt: true,
        power_qualified: true,
        reserve_protected: true,
        local_recovery_ready: true,
        dependencies_available: true,
        ..Permit::default()
    }
}
pub struct Confirmation {
    edge: Edge,
    first: Event,
    checkpoint: u64,
    now: u64,
    response: Value,
}
impl Confirmation {
    /// Only acknowledge on the vessel after the receiving station's transaction commits.
    pub fn confirm(mut self) -> Result<Response> {
        self.edge.ack(&self.first, self.checkpoint).map_err(bad)?;
        self.response["status"] = self.edge.status_at(self.now).map_err(bad)?;
        ok(self.response)
    }
}

pub fn simulate(r: &Request, h: &auth::Human, path: &[&str]) -> Result<Response> {
    match path {
        ["step"] => {
            h.require_admin()?;
            let q: Step = parse(r.body)?;
            if q.inbound.is_some() || !q.ack.is_null() || q.uplink_lost {
                return Err(bad("wrong endpoint payload"));
            }
            step(r, h, q)
        }
        _ => Err(missing()),
    }
}

pub fn fleet_step(r: &Request, h: &auth::Human, mut request: Value) -> Result<Response> {
    let device = request["op"] == "device";
    let station = request["op"] == "radio";
    request
        .as_object_mut()
        .ok_or_else(|| bad("expected step"))?
        .remove("op");
    let mut q: Step =
        serde_json::from_value(request).map_err(|_| bad("invalid simulated link step"))?;
    if device != q.inbound.is_some()
        || (!station && (!q.ack.is_null() || q.uplink_lost))
        || ((device || station) && q.preview.is_some())
        || (device
            && (!q.events.is_empty()
                || q.condition_reset.is_some()
                || q.restart.is_some()
                || q.healthy.is_some()
                || q.publish_track.is_some()
                || q.link == Link::Offline))
    {
        return Err(bad("wrong endpoint payload"));
    }
    q.station = station;
    q.radio = Some(true);
    step(r, h, q)
}
fn step(r: &Request, h: &auth::Human, q: Step) -> Result<Response> {
    let vessel = &q.vessel_id;
    if !r.app.demo {
        return Err(missing());
    }
    if q.publish_track == Some(true) || q.healthy.is_some() || q.restart == Some(true) {
        h.require_admin()?;
    }
    h.vessel(r, vessel)?;
    if let Some(auto) = &q.automatic
        && auto.resolve().map_err(bad)? != q.link
    {
        return Err(bad(
            "selected link disagrees with the simulator health probes",
        ));
    }
    let config = q.config_id.as_deref().unwrap_or("SC-01-PV2-960");
    id(config)?;
    let path = r
        .app
        .home
        .join(format!("edge-{}.sqlite3", sha256(vessel.as_bytes())));
    let mut edge = Edge::open(path, vessel, config, r.app.keys.public()).map_err(bad)?;
    let now = r.now as u64;
    let before = edge.status_at(now).map_err(bad)?;
    if q.epoch.is_some_and(|n| before["boot_epoch"] != n) {
        return Err(conflict("wrong local boot"));
    }
    let mut receipts = vec![];
    let mut deferred = vec![];
    let pending_trial:Option<i64>=r.db.query_row("SELECT id FROM tasks WHERE kind='activate' AND state='received' AND vessel=? ORDER BY id DESC LIMIT 1",[vessel],|row|row.get(0)).optional()?;
    if q.condition_reset == Some(true)
        && (q.restart == Some(true) || q.healthy.is_some() || pending_trial.is_some() || before["trial"].is_object()
            || r.db.prepare("SELECT 1 FROM tasks WHERE kind='activate' AND state='queued' AND expires>? AND vessel=?")?
                .exists(params![r.now, vessel])?) {
        return Err(conflict("firmware trial or activation pending"));
    }
    let shared = q.shared_gateway == Some(true) && q.link == Link::LoRa;
    for e in &q.events {
        let new = edge.record(e).map_err(bad)?;
        if new
            && e.kind == "status"
            && e.schema == "blue.status.v1"
            && e.payload["boot_epoch"] == before["boot_epoch"]
            && e.payload["helm_fault"] == true
        {
            edge.helm_fault().map_err(bad)?;
        }
    }
    let tasks = delivery::pending(r, vessel, 0, 100)?;
    // Device processing has no transport side effects. A retry can return
    // the same outcome even when the station has not yet heard it.
    if let Some(rx) = &q.inbound {
        let epoch = before["boot_epoch"].as_u64().ok_or_else(internal)?;
        let mut frame = Value::Null;
        if let Some(entry) = tasks.iter().find(|e| e.task.kind == "command") {
            let t = &entry.task;
            let offered =
                r.db.prepare(
                    "SELECT 1 FROM previews WHERE task=? AND epoch=? AND link=? AND until_utc>?",
                )?
                .exists(params![
                    t.id as i64,
                    epoch as i64,
                    format!("{:?}", q.link),
                    r.now
                ])?;
            if offered && rx.matches(t, epoch, h.session_id()) {
                let ack = if let Some(saved) = device_ack(r, t.id, epoch)? {
                    saved
                } else {
                    let ack = decide(&mut edge, t, epoch, now, q.link, rx.preview.as_ref());
                    r.db.execute(
                        "INSERT OR REPLACE INTO demo_outbox VALUES(?,?,?)",
                        params![
                            t.id as i64,
                            epoch as i64,
                            serde_json::to_string(&ack).map_err(|_| internal())?
                        ],
                    )?;
                    ack
                };
                frame = json!({"id":t.id,"receipt":ack});
            }
        }
        return ok(json!({"frame":frame,"status":edge.status_at(now).map_err(bad)?}));
    }
    let demand = if shared {
        use blue_edge::radio::Priority;
        let mut demand = edge.demand(now).map_err(bad)?;
        if let Some(command) = tasks.iter().find(|x| x.task.kind == "command") {
            demand = demand.max(command.task.command_priority());
        } else if pending_trial.is_some() || tasks.iter().any(|x| x.task.kind == "level") {
            demand = demand.max(Priority::History);
        }
        Some(demand)
    } else {
        None
    };
    let mut channel = airtime::Window::open(
        r,
        vessel,
        q.link,
        q.radio == Some(true) || shared || !tasks.is_empty(),
        demand,
    )?;
    let mut trial = before["trial"].is_object();
    if let Some(n) = pending_trial {
        let result = if !trial
            && matches!(
                before["last_outcome"]["state"].as_str(),
                Some("rollback" | "applied")
            ) {
            Some(serde_json::from_value(before["last_outcome"].clone()).map_err(|_| internal())?)
        } else if q.restart == Some(true) {
            edge.restart(now).map_err(bad)?
        } else if let Some(healthy) = q.healthy {
            Some(edge.confirm(now, healthy).map_err(bad)?)
        } else {
            None
        };
        if let Some(result) = result {
            if channel.send(airtime::bytes(&result)?, 0) {
                receipts.push(delivery::receipt(r, &h.name, vessel, n, &result)?);
            } else {
                deferred.push(json!({"id":n,"reason":"trial decision awaiting return link"}));
            }
            trial = false;
        }
    } else if q.restart == Some(true) || q.condition_reset == Some(true) {
        edge.restart(now).map_err(bad)?;
    }
    let epoch = edge.status_at(now).map_err(bad)?["boot_epoch"]
        .as_u64()
        .ok_or_else(internal)?;
    let mut frame = Value::Null;
    let mut preview = Value::Null;
    // A command crosses the simulated link before checking its target in the
    // local sailing model. Keep the station's pending state until the edge
    // acknowledges. A client cannot assert readiness for a different task.
    for entry in tasks
        .iter()
        .filter(|e| e.task.kind == "command")
        .take(if shared { 1 } else { usize::MAX })
    {
        let t = &entry.task;
        let stop = t.is_stop();
        if q.station {
            if let Some(ack) = device_ack(r, t.id, epoch)? {
                let expected = json!({"id":t.id,"receipt":ack});
                if !q.uplink_lost
                    && q.ack == expected
                    && channel.send(airtime::bytes(&expected)?, 0)
                {
                    receipts.push(delivery::receipt(r, &h.name, vessel, t.id as i64, &ack)?);
                    continue;
                }
            }
            if channel.send(airtime::bytes(t)?, 0) {
                r.db.execute(
                    "INSERT OR REPLACE INTO previews VALUES(?,?,?,?)",
                    params![
                        t.id as i64,
                        epoch as i64,
                        format!("{:?}", q.link),
                        t.expires_utc as i64
                    ],
                )?;
                frame = downlink(t, epoch, h.session_id());
            }
            break;
        }
        let offer = challenge(t, epoch, h.session_id());
        let previewed =
            r.db.prepare("SELECT 1 FROM previews WHERE task=? AND epoch=? AND until_utc>?")?
                .exists(params![t.id as i64, epoch as i64, r.now])?;
        let must_check = !stop && t.metadata["authority_epoch"] == epoch;
        let reply = q
            .preview
            .as_ref()
            .filter(|p| must_check && previewed && p.matches(&offer));
        if reply.is_none() && !channel.send(airtime::bytes(t)?, if must_check { 0 } else { 176 }) {
            deferred.push(json!({"id":t.id,"reason":"command awaiting link budget"}));
            continue;
        }
        if must_check && reply.is_none() {
            if preview.is_null() {
                r.db.execute(
                    "INSERT OR REPLACE INTO previews VALUES(?,?,?,?)",
                    params![
                        t.id as i64,
                        epoch as i64,
                        format!("{:?}", q.link),
                        t.expires_utc as i64
                    ],
                )?;
                preview = offer;
            }
            deferred.push(json!({"id":t.id,"reason":"awaiting local guidance check"}));
            continue;
        }
        if channel.remaining() < q.link.charge(176) {
            deferred.push(json!({"id":t.id,"reason":"awaiting return link"}));
            continue;
        }
        let response = decide(&mut edge, t, epoch, now, q.link, reply);
        if !channel.send(airtime::bytes(&response)?, 0) {
            return Err(conflict("receipt too large"));
        }
        receipts.push(delivery::receipt(
            r,
            &h.name,
            vessel,
            t.id as i64,
            &response,
        )?);
    }
    let batch = if q.uplink_lost {
        Ok(Vec::new())
    } else if shared {
        edge.batch_shared(now, channel.reserve(32))
    } else {
        edge.batch_limited(q.link, 100, channel.reserve(32))
    }
    .map_err(bad)?;
    for e in &batch {
        let size = if shared {
            blue_edge::radio::payload_len(e, q.link)
        } else {
            airtime::bytes(e)?
        };
        if !channel.send(size, 32) {
            return Err(internal());
        }
    }
    let counts = if let Some(e) = batch.first() {
        data::ingest(r, &batch, vessel, &e.source_id)?
    } else {
        json!({"inserted":0,"duplicates":0,"ack_seq":0})
    };
    if q.publish_track == Some(true) {
        tracks::authorize_batch(r, h, &batch)?;
    }
    if !batch.is_empty() && !channel.send(airtime::bytes(&json!({"ack_seq":counts["ack_seq"]}))?, 0)
    {
        return Err(internal());
    }
    let mut bulk_used = false;
    for row in tasks.iter().filter(|e| e.task.kind != "command") {
        let t = &row.task;
        let bulk = matches!(t.kind.as_str(), "map" | "ota");
        let wait = if q.link == Link::Offline {
            Some("offline")
        } else if q.link == Link::LoRa && !matches!(t.kind.as_str(), "level" | "command") {
            Some("dock or Cat-M required")
        } else if bulk && bulk_used {
            Some("bulk transfer in progress")
        } else if t.kind == "activate" && trial {
            Some("awaiting local trial")
        } else {
            None
        };
        if let Some(reason) = wait {
            deferred.push(json!({"id":t.id,"reason":reason}));
            continue;
        }
        if !channel.send(airtime::bytes(t)?, 160) {
            deferred.push(json!({"id":t.id,"reason":"link budget exhausted"}));
            continue;
        }
        let result = (|| -> std::result::Result<Receipt, String> {
            let permit = if t.kind == "activate" {
                maintenance(&edge.status_at(now)?, q.link, epoch)
            } else {
                Permit::default()
            };
            let mut a = edge.offer(t, q.link, now, permit)?;
            if bulk {
                bulk_used = true;
                // At most 256 KiB per tick. Commands and status preempt the next batch.
                for _ in 0..16 {
                    if a.state != "received" {
                        break;
                    }
                    let bytes =
                        delivery::chunk(r, t, a.next_byte).map_err(|_| "missing package")?;
                    if !channel.send(bytes.len() + 32, 160) {
                        break;
                    }
                    a = edge.chunk(t, q.link, now, a.next_byte, &bytes, &sha256(&bytes))?;
                }
            }
            Ok(a)
        })();
        let result = result.unwrap_or_else(|reason| Receipt {
            state: "rejected".into(),
            detail: reason,
            next_byte: row.offset,
        });
        if !channel.send(airtime::bytes(&result)?, 0) {
            return Err(conflict("receipt too large"));
        }
        receipts.push(delivery::receipt(r, &h.name, vessel, t.id as i64, &result)?);
    }
    let mut response = json!({"station_utc":r.now,"receipts":receipts,"inserted":counts["inserted"],"duplicates":counts["duplicates"],"ack_seq":counts["ack_seq"],"deferred":deferred,"link":q.link});
    response["radio"] = channel.record(r, vessel)?;
    response["frame"] = frame;
    response["preview"] = preview;
    if let Some(first) = batch.into_iter().next() {
        r.delayed.replace(Some(Confirmation {
            edge,
            first,
            checkpoint: counts["ack_seq"].as_u64().unwrap_or(0),
            response,
            now,
        }));
        Ok(StatusCode::NO_CONTENT.into_response())
    } else {
        response["status"] = edge.status_at(now).map_err(bad)?;
        ok(response)
    }
}

fn device_ack(r: &Request, task: u64, epoch: u64) -> Result<Option<Receipt>> {
    let stored: Option<String> =
        r.db.query_row(
            "SELECT receipt FROM demo_outbox WHERE task=? AND epoch=?",
            params![task as i64, epoch as i64],
            |row| row.get(0),
        )
        .optional()?;
    stored
        .map(|s| serde_json::from_str(&s).map_err(|_| internal()))
        .transpose()
}

fn decide(
    edge: &mut Edge,
    t: &blue_edge::Task,
    epoch: u64,
    now: u64,
    link: Link,
    reply: Option<&Preview>,
) -> Receipt {
    let stop = t.is_stop();
    let local = if stop { Ok(None) } else { edge.local_status() };
    local
        .and_then(|local| local_permit(t, epoch, now, local.as_ref(), reply))
        .and_then(|permit| edge.offer(t, link, now, permit))
        .unwrap_or_else(|detail| {
            let reason = detail
                .chars()
                .filter(|c| c.is_ascii_graphic() || *c == ' ')
                .take(90)
                .collect::<String>();
            Receipt {
                state: "rejected".into(),
                next_byte: 0,
                detail: reason,
            }
        })
}
