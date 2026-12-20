//! A queue entry never substitutes for a device decision. Keep a distinct receipt ledger.
use super::*;
use blue_edge::{CHUNK, Receipt, Task};

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Draft {
    vessel_id: String,
    kind: String,
    expires_utc: u64,
    sha256: String,
    metadata: Value,
}

pub struct Record {
    pub task: Task,
    pub state: String,
    pub detail: String,
    pub offset: u64,
}
pub fn decode(row: &rusqlite::Row) -> rusqlite::Result<Record> {
    let raw: String = row.get(6)?;
    let metadata = serde_json::from_str(&raw).map_err(|_| rusqlite::Error::InvalidQuery)?;
    Ok(Record {
        task: Task {
            id: row.get::<_, i64>(0)? as u64,
            vessel_id: row.get(1)?,
            kind: row.get(2)?,
            issued_utc: row.get::<_, i64>(3)? as u64,
            expires_utc: row.get::<_, i64>(4)? as u64,
            sha256: row.get(5)?,
            metadata,
            signature: row.get(7)?,
        },
        state: row.get(8)?,
        detail: row.get(9)?,
        offset: row.get::<_, i64>(10)? as u64,
    })
}
impl Record {
    fn pending(&self) -> bool {
        matches!(self.state.as_str(), "queued" | "received")
    }

    /// The existing ledger also records decisions made by the station.
    /// Preserve the original signed task and the last device receipt, even
    /// when the station has since withdrawn the offer.
    pub fn disposition(&mut self, r: &Request) -> Result<()> {
        if self.pending()
            && self.task.kind == "command"
            && let Some(detail) =
                r.db.query_row(
                    "SELECT detail FROM task_changes WHERE task=? AND state='superseded'",
                    [self.task.id as i64],
                    |row| row.get::<_, String>(0),
                )
                .optional()?
        {
            self.state = "superseded".into();
            self.detail = detail;
        }
        Ok(())
    }
    pub fn view(&self, now: i64) -> Value {
        let t = &self.task;
        let state = if (self.pending() || self.state == "draft") && t.expires_utc <= now as u64 {
            "expired"
        } else {
            &self.state
        };
        let detail = if t.kind == "command" && state == "expired" {
            if self.state == "received" {
                "no application receipt"
            } else {
                "no receipt"
            }
        } else {
            &self.detail
        };
        json!({"id":t.id,"kind":t.kind,"vessel_id":t.vessel_id,"issued_utc":t.issued_utc,"expires_utc":t.expires_utc,"sha256":t.sha256,"metadata":t.metadata,"state":state,"command":t.metadata["command"],"detail":detail,"next_byte":self.offset})
    }
}

pub fn get(r: &Request, n: i64) -> Result<Record> {
    let mut row =
        r.db.query_row("SELECT * FROM tasks WHERE id=?", [n], decode)
            .optional()?
            .ok_or_else(missing)?;
    row.disposition(r)?;
    Ok(row)
}

/// In the same write transaction as issuing the stop, remove older active
/// offers from every queue. A delayed preview or receipt cannot revive one.
pub fn interrupt(r: &Request, actor: &str, stop: &Task) -> Result<()> {
    if !stop.is_stop() {
        return Ok(());
    }
    let mut stmt = r.db.prepare(
        "SELECT * FROM tasks WHERE vessel=? AND id<? AND kind='command'
        AND state IN ('queued','received') AND expires>?
        AND NOT EXISTS(SELECT 1 FROM task_changes WHERE task=tasks.id AND state='superseded')",
    )?;
    let rows = stmt
        .query_map(params![stop.vessel_id, stop.id as i64, r.now], decode)?
        .collect::<rusqlite::Result<Vec<_>>>()?;
    for prior in rows {
        if !stop.supersedes(&prior.task) {
            continue;
        }
        r.db.execute(
            "INSERT INTO task_changes(task,utc,state,detail,offset)
                      VALUES(?,?,'superseded',?,?)",
            params![
                prior.task.id as i64,
                r.now,
                format!("superseded by stop #{}", stop.id),
                prior.offset as i64
            ],
        )?;
        r.audit(
            actor,
            "task_superseded",
            &json!({"vessel":stop.vessel_id,"task":prior.task.id,
                                                "stop":stop.id})
            .to_string(),
        )?;
    }
    Ok(())
}

fn inspect_map(r: &Request, digest: &str, data: &[u8]) -> Result<Value> {
    if let Ok(m) = blue_edge::inspect_bd02(data) {
        return Ok(m);
    }
    let pin = std::fs::read(r.app.home.join("map-pins").join(format!("{digest}.json")))
        .map_err(|_| bad("unrecognized chart, independently reviewed map pin required"))?;
    blue_edge::inspect_candidate(data, &parse(&pin)?).map_err(bad)
}

fn upload(r: &Request, h: &auth::Human) -> Result<Response> {
    let kind = r.param("kind");
    if r.body.is_empty() || !matches!(kind, "map" | "ota") {
        return Err(bad("expected map or ota package"));
    }
    let digest = sha256(r.body);
    let meta = if kind == "map" {
        inspect_map(r, &digest, r.body)?
    } else {
        json!({"bytes":r.body.len()})
    };
    r.db.execute(
        "INSERT INTO artifacts VALUES(?,?,?,?) ON CONFLICT DO NOTHING",
        params![digest, kind, r.body, meta.to_string()],
    )?;
    r.audit(&h.name, "artifact_uploaded", &digest)?;
    ok(json!({"sha256":digest,"bytes":r.body.len(),"kind":kind,"metadata":meta}))
}

/// Recheck content and the external chart review pin at release as well as at upload.
fn check(r: &Request, t: &Task) -> Result<()> {
    t.validate().map_err(bad)?;
    if t.expires_utc <= r.now as u64 {
        return Err(conflict("task expired"));
    }
    match t.kind.as_str() {
        "ota" | "map" => {
            let data: Vec<u8> =
                r.db.query_row(
                    "SELECT data FROM artifacts WHERE sha=? AND kind=?",
                    params![t.sha256, t.kind],
                    |row| row.get(0),
                )
                .optional()?
                .ok_or_else(|| conflict("upload artifact first"))?;
            if t.metadata["bytes"] != data.len() || sha256(&data) != t.sha256 {
                return Err(conflict("artifact mismatch"));
            }
            if t.kind == "map" {
                let mut m = inspect_map(r, &t.sha256, &data)?;
                if let Some(obj) = m.as_object_mut() {
                    obj.remove("sha256");
                }
                m["config_id"] = t.metadata["config_id"].clone();
                if m != t.metadata {
                    return Err(conflict("chart metadata mismatch"));
                }
            }
        }
        "activate" => {
            let target = get(
                r,
                t.metadata["target_id"]
                    .as_i64()
                    .ok_or_else(|| bad("target required"))?,
            )?;
            let gate = &target.task;
            if gate.kind != "ota"
                || target.state != "staged"
                || gate.vessel_id != t.vessel_id
                || gate.sha256 != t.sha256
                || ["serial", "campaign", "config_id"]
                    .iter()
                    .any(|&k| gate.metadata[k] != t.metadata[k])
            {
                return Err(conflict("matching staged image required"));
            }
        }
        "level" => {
            let installed=r.db.query_row("SELECT * FROM tasks WHERE vessel=? AND kind='map' AND state='applied' ORDER BY id DESC LIMIT 1",[&t.vessel_id],decode).optional()?.ok_or_else(||conflict("installed map required"))?;
            if installed.task.sha256 != t.metadata["base_sha256"]
                || ["config_id", "datum", "reach_id"]
                    .iter()
                    .any(|&k| installed.task.metadata[k] != t.metadata[k])
            {
                return Err(conflict("map identity mismatch"));
            }
        }
        _ => {}
    }
    Ok(())
}
fn release(r: &Request, h: &auth::Human, n: i64) -> Result<Response> {
    let row = get(r, n)?;
    let mut t = row.task;
    h.vessel(r, &t.vessel_id)?;
    if t.kind != "command" {
        h.require_admin()?;
    }
    if row.state != "draft" {
        return Err(conflict("already released"));
    }
    check(r, &t)?;
    if t.kind == "command" {
        fleet::check_stop(r, h, &t)?;
    }
    let key = match t.kind.as_str() {
        "command" => &r.app.keys.command,
        "activate" => &r.app.keys.activation,
        _ => &r.app.keys.release,
    };
    blue_edge::sign(&mut t, key).map_err(bad)?;
    if t.is_stop() {
        fleet::interrupt(r, &t)?;
        interrupt(r, &h.name, &t)?;
    }
    r.db.execute(
        "UPDATE tasks SET state='queued',signature=? WHERE id=?",
        params![t.signature, n],
    )?;
    r.audit(&h.name, "release", &n.to_string())?;
    r.db.execute(
        "INSERT INTO task_changes(task,utc,state,detail,offset) VALUES(?,?,'queued','',0)",
        params![n, r.now],
    )?;
    ok(get(r, n)?.view(r.now))
}
pub fn manage(r: &Request, h: &auth::Human, path: &[&str]) -> Result<Response> {
    match (r.method, path) {
        ("POST", ["artifacts"]) => upload(r, h),
        ("POST", ["tasks"]) => {
            fleet::live(r, h)?;
            let q: Draft = parse(r.body)?;
            h.vessel(r, &q.vessel_id)?;
            if q.kind == "activate" {
                h.require_admin()?;
            }
            let expires = i64::try_from(q.expires_utc).map_err(|_| bad("invalid expiration"))?;
            if q.metadata.to_string().len() > 4096 {
                return Err(bad("metadata too large"));
            }
            r.db.execute(
                "INSERT INTO tasks(vessel,kind,issued,expires,digest,metadata) VALUES(?,?,?,?,?,?)",
                params![
                    q.vessel_id,
                    q.kind,
                    r.now,
                    expires,
                    q.sha256,
                    q.metadata.to_string()
                ],
            )?;
            let n = r.db.last_insert_rowid();
            r.audit(&h.name, "create_task", &n.to_string())?;
            if q.kind == "command" {
                return release(r, h, n);
            }
            let entry = get(r, n)?;
            check(r, &entry.task)?;
            ok(entry.view(r.now))
        }
        ("POST", ["tasks", n, "approve"]) => {
            fleet::live(r, h)?;
            h.require_admin()?;
            release(r, h, number(n)?)
        }
        ("GET", ["tasks"]) => {
            let (mut next, limit) = r.page()?;
            let vessel = r.param("vessel_id");
            if !vessel.is_empty() {
                h.vessel(r, vessel)?;
            }
            let mut tasks = vec![];
            let mut stmt=r.db.prepare("SELECT * FROM tasks WHERE id>?1 AND (?2='' OR vessel=?2) AND (?3='' OR kind=?3) AND (?4 IS NULL OR vessel IN (SELECT vessel FROM access WHERE username=?4)) ORDER BY id LIMIT ?5")?;
            let rows = stmt.query_map(
                params![next, vessel, r.param("kind"), h.access(), limit],
                decode,
            )?;
            for row in rows {
                let mut row = row?;
                row.disposition(r)?;
                next = row.task.id as i64;
                tasks.push(row.view(r.now));
            }
            ok(json!({"tasks":tasks,"next":next}))
        }
        _ => Err(missing()),
    }
}

pub fn pending(r: &Request, vessel: &str, after: i64, limit: i64) -> Result<Vec<Record>> {
    // Prioritize before LIMIT, including one-record field radio polls. The
    // immutable journal, not the age of a preview, decides if an offer lives.
    Ok(r.db
        .prepare(
            "SELECT * FROM tasks WHERE vessel=? AND id>? AND expires>? AND issued<=?
        AND state IN ('queued','received') AND signature<>''
        AND NOT EXISTS(SELECT 1 FROM task_changes WHERE task=tasks.id AND state='superseded')
        ORDER BY kind='command' DESC,
        COALESCE(json_extract(metadata,'$.command')='abort',0) DESC,
        COALESCE(json_extract(metadata,'$.args.mode')='hold',0) DESC,
        kind='activate' DESC,id LIMIT ?",
        )?
        .query_map(params![vessel, after, r.now, r.now, limit], decode)?
        .collect::<rusqlite::Result<_>>()?)
}
pub fn chunk(r: &Request, t: &Task, start: u64) -> Result<Vec<u8>> {
    let bytes = t.metadata["bytes"].as_u64().ok_or_else(missing)?;
    if !matches!(t.kind.as_str(), "map" | "ota")
        || start >= bytes
        || !start.is_multiple_of(CHUNK as u64)
    {
        return Err(bad("invalid package offset"));
    }
    Ok(r.db.query_row(
        "SELECT substr(data,?,?) FROM artifacts WHERE sha=? AND kind=?",
        params![start as i64 + 1, CHUNK as i64, t.sha256, t.kind],
        |row| row.get(0),
    )?)
}

pub fn receipt(r: &Request, actor: &str, vessel: &str, n: i64, ack: &Receipt) -> Result<Value> {
    let entry = get(r, n)?;
    let t = &entry.task;
    if t.vessel_id != vessel || t.signature.is_empty() {
        return Err(denied());
    }
    if entry.state == "superseded" {
        return Err(conflict("station superseded the task"));
    }
    if entry.state == ack.state && entry.detail == ack.detail && entry.offset == ack.next_byte {
        return Ok(entry.view(r.now));
    }
    if !entry.pending() {
        return Err(conflict("terminal decision already recorded"));
    }
    let size = t.metadata["bytes"].as_u64().unwrap_or(0);
    let valid = match ack.state.as_str() {
        "received" => {
            ack.next_byte < size && ack.next_byte.is_multiple_of(CHUNK as u64) || size == 0
        }
        "applied" => t.kind != "ota" && ack.next_byte == size,
        "staged" => t.kind == "ota" && ack.next_byte == size,
        "rollback" => t.kind == "activate",
        "rejected" => true,
        _ => false,
    };
    if !valid
        || ack.next_byte < entry.offset
        || ack.next_byte > size
        || ack.detail.len() > 512
        || ack.detail.chars().any(char::is_control)
    {
        return Err(conflict("invalid acknowledgement transition"));
    }
    if t.expires_utc <= r.now as u64
        && !matches!(ack.state.as_str(), "rejected" | "rollback")
        && !(t.kind == "activate" && entry.state == "received")
    {
        return Err(conflict("task expired"));
    }
    r.db.execute(
        "UPDATE tasks SET state=?,detail=?,next_byte=? WHERE id=?",
        params![ack.state, ack.detail, ack.next_byte as i64, n],
    )?;
    r.audit(actor, &format!("receipt_{}", ack.state), &n.to_string())?;
    r.db.execute(
        "INSERT INTO task_changes(task,utc,state,detail,offset) VALUES(?,?,?,?,?)",
        params![n, r.now, ack.state, ack.detail, ack.next_byte as i64],
    )?;
    Ok(get(r, n)?.view(r.now))
}

pub fn device(r: &Request, path: &[&str]) -> Result<Response> {
    let token = header_text(r.headers, "authorization")
        .strip_prefix("Bearer ")
        .ok_or_else(unauth)?;
    let (device, vessel, source, scope) =
        r.db.query_row(
            "SELECT id,vessel,source,scope FROM devices WHERE enabled=1 AND hash=?",
            [sha256(token.as_bytes())],
            |row| {
                Ok((
                    row.get::<_, i64>(0)?,
                    row.get::<_, String>(1)?,
                    row.get::<_, String>(2)?,
                    row.get::<_, String>(3)?,
                ))
            },
        )
        .optional()?
        .ok_or_else(unauth)?;
    if scope == "telemetry" {
        if r.method != "POST" || path != ["events"] {
            return Err(denied());
        }
        let batch: data::Batch = parse(r.body)?;
        return ok(data::ingest(r, &batch.events, &vessel, &source)?);
    }
    if scope != "control" {
        return Err(denied());
    }
    let link = header_text(r.headers, "x-transport");
    match (r.method, path) {
        ("GET", ["tasks"]) => {
            let (cursor, limit) = r.page()?;
            let mut rows = pending(r, &vessel, cursor, limit)?;
            if link == "LoRa" {
                rows.retain(|e| blue_edge::Link::LoRa.carries(&e.task.kind));
            }
            let next = rows
                .iter()
                .map(|e| e.task.id)
                .max()
                .unwrap_or(cursor as u64);
            let tasks = rows.into_iter().map(|e| e.task).collect::<Vec<_>>();
            ok(json!({"tasks":tasks,"next":next}))
        }
        ("GET", ["tasks", n, "content"]) => {
            if !matches!(link, "LTE" | "Dock") {
                return Err(denied());
            }
            let entry = get(r, number(n)?)?;
            if entry.task.vessel_id != vessel
                || !entry.pending()
                || entry.task.expires_utc <= r.now as u64
                || entry.task.issued_utc > r.now as u64
            {
                return Err(denied());
            }
            if r.count("limit", CHUNK as i64, CHUNK as i64)? != CHUNK as i64 {
                return Err(bad("fixed chunk size required"));
            }
            let bytes = chunk(r, &entry.task, r.count("offset", 0, i64::MAX)? as u64)?;
            let digest = sha256(&bytes);
            Ok((
                [
                    ("content-type", "application/octet-stream"),
                    ("x-chunk-sha256", &digest),
                ],
                bytes,
            )
                .into_response())
        }
        ("POST", ["tasks", n, "receipt"]) => ok(receipt(
            r,
            &format!("device:{device}"),
            &vessel,
            number(n)?,
            &parse(r.body)?,
        )?),
        _ => Err(denied()),
    }
}
