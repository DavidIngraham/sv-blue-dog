//! The local demonstration uses the same durable journal, signed offers and receipts.
use super::*;
use blue_edge::{Edge, Event, Link, Permit, Receipt};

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
    bench: Option<bool>,
    epoch: Option<u64>,
    restart: Option<bool>,
    helm_fault: Option<bool>,
    publish_track: Option<bool>,
    radio: Option<bool>,
    shared_gateway: Option<bool>,
    require_preview: Option<bool>,
    preview: Option<Decision>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Decision {
    id: u64,
    ready: bool,
    #[serde(default)]
    reason: String,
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
        ["events"] => {
            let batch: data::Batch = parse(r.body)?;
            let e = batch.events.first().ok_or_else(|| bad("empty batch"))?;
            h.vessel(r, &e.vessel_id)?;
            ok(data::ingest(r, &batch.events, &e.vessel_id, &e.source_id)?)
        }
        ["receipt", n] => {
            let entry = delivery::get(r, number(n)?)?;
            h.vessel(r, &entry.task.vessel_id)?;
            ok(delivery::receipt(
                r,
                &h.name,
                &entry.task.vessel_id,
                number(n)?,
                &parse(r.body)?,
            )?)
        }
        ["step"] => step(r, h, parse(r.body)?),
        _ => Err(missing()),
    }
}

pub fn fleet_step(r: &Request, h: &auth::Human, mut request: Value) -> Result<Response> {
    request
        .as_object_mut()
        .ok_or_else(|| bad("expected step"))?
        .remove("op");
    let mut q: Step =
        serde_json::from_value(request).map_err(|_| bad("invalid simulated link step"))?;
    q.radio = Some(true);
    q.require_preview = Some(true);
    step(r, h, q)
}
fn step(r: &Request, h: &auth::Human, q: Step) -> Result<Response> {
    let vessel = &q.vessel_id;
    if q.publish_track == Some(true) {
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
    let mut receipts = vec![];
    let mut deferred = vec![];
    let pending_trial:Option<i64>=r.db.query_row("SELECT id FROM tasks WHERE kind='activate' AND state='received' AND vessel=? ORDER BY id DESC LIMIT 1",[vessel],|row|row.get(0)).optional()?;
    let shared = q.shared_gateway == Some(true) && q.link == Link::LoRa;
    for e in &q.events {
        edge.record(e).map_err(bad)?;
    }
    let mut tasks = delivery::pending(r, vessel, 0, 100)?;
    let demand = if shared {
        use blue_edge::radio::Priority;
        let mut demand = edge.demand(now).map_err(bad)?;
        if tasks.iter().any(|x| x.task.kind == "command") {
            demand = Priority::Urgent;
        } else if pending_trial.is_some() || tasks.iter().any(|x| x.task.kind == "level") {
            demand = demand.max(Priority::History);
        }
        tasks.sort_by_key(|x| x.task.metadata["command"] != "abort");
        Some(demand)
    } else {
        None
    };
    let mut channel =
        airtime::Window::open(r, vessel, q.link, q.radio == Some(true) || shared, demand)?;
    let before = edge.status_at(now).map_err(bad)?;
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
    } else if q.restart == Some(true) {
        edge.restart(now).map_err(bad)?;
    }
    if q.helm_fault == Some(true) {
        edge.helm_fault().map_err(bad)?;
    }
    let epoch = q
        .epoch
        .unwrap_or_else(|| before["boot_epoch"].as_u64().unwrap_or(1));
    let permit = if q.bench == Some(true) {
        Permit::bench(epoch)
    } else {
        Permit::default()
    };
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
        let stop = t.metadata["command"] == "abort"
            || (t.metadata["command"] == "mode" && t.metadata["args"]["mode"] == "hold");
        let previewed =
            r.db.prepare("SELECT 1 FROM previews WHERE task=? AND epoch=? AND until_utc>?")?
                .exists(params![t.id as i64, epoch as i64, r.now])?;
        let must_check = !stop && (q.require_preview == Some(true) || previewed);
        let reply = q.preview.as_ref().filter(|p| previewed && p.id == t.id);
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
                preview = json!({"id":t.id,"metadata":t.metadata,"expires_utc":t.expires_utc});
            }
            deferred.push(json!({"id":t.id,"reason":"awaiting local guidance check"}));
            continue;
        }
        if channel.remaining() < q.link.charge(176) {
            deferred.push(json!({"id":t.id,"reason":"awaiting return link"}));
            continue;
        }
        let veto = reply.filter(|p| !p.ready);
        let decision = if veto.is_some() {
            Permit::default()
        } else {
            permit
        };
        let response = edge
            .offer(t, q.link, now, decision)
            .unwrap_or_else(|detail| {
                let reason = veto
                    .map(|p| p.reason.as_str())
                    .filter(|s| !s.is_empty())
                    .unwrap_or(&detail);
                let reason = reason
                    .chars()
                    .filter(|c| c.is_ascii_graphic() || *c == ' ')
                    .take(90)
                    .collect::<String>();
                Receipt {
                    state: "rejected".into(),
                    next_byte: 0,
                    detail: reason,
                }
            });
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
    let batch = if shared {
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
