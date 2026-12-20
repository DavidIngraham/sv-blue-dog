//! Immutable acquisition records. Acceptance and public release are independent decisions.
use super::*;
use blue_edge::Event;

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Batch {
    pub events: Vec<Event>,
}

fn validate(e: &Event) -> Result<()> {
    for name in [
        &e.vessel_id,
        &e.source_id,
        &e.config_id,
        &e.clock_id,
        &e.kind,
        &e.schema,
    ] {
        id(name)?;
    }
    if !e.payload.is_object()
        || e.epoch > i64::MAX as u64
        || e.seq == 0
        || e.seq > i64::MAX as u64
        || e.utc_s == 0
        || e.utc_s > i64::MAX as u64
    {
        return Err(bad("invalid acquisition envelope"));
    }
    e.validate().map_err(bad)
}
pub fn ingest(r: &Request, events: &[Event], vessel: &str, source: &str) -> Result<Value> {
    let first = events.first().ok_or_else(|| bad("events required"))?;
    if events.len() > 100 {
        return Err(bad("batch too large"));
    }
    let epoch = first.epoch as i64;
    let mut inserted = 0usize;
    for e in events {
        validate(e)?;
        if e.vessel_id != vessel || e.source_id != source {
            return Err(denied());
        }
        if e.epoch != first.epoch {
            return Err(bad("split by acquisition epoch"));
        }
        let data = serde_json::to_string(e).map_err(|_| bad("invalid event"))?;
        let seq = e.seq as i64;
        let visible = blue_station::public::automatic(e);
        let count=r.db.execute("INSERT INTO events(vessel,source,epoch,seq,kind,schema_id,utc,data,received,track_published) VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(vessel,source,epoch,seq) DO NOTHING",params![vessel,source,epoch,seq,e.kind,e.schema,e.utc_s as i64,data,r.now,visible])?;
        if count == 1 && visible {
            let n = r.db.last_insert_rowid();
            fleet::record(r, n, true)?;
            r.audit("station", "automatic_track", &n.to_string())?;
        }
        if count == 0
            && !r.db.prepare(
                "SELECT 1 FROM events WHERE vessel=? AND source=? AND epoch=? AND seq=? AND data=?")?.exists(
                params![vessel, source, epoch, seq, data],
            )?
        {
            return Err(conflict("different event at this sequence"));
        }
        inserted += count;
    }
    let mut ack =
        r.db.query_row(
            "SELECT ack FROM checkpoints WHERE vessel=? AND source=? AND epoch=?",
            params![vessel, source, epoch],
            |row| row.get::<_, i64>(0),
        )
        .optional()?
        .unwrap_or(0);
    {
        let mut scan = r.db.prepare(
            "SELECT seq FROM events WHERE vessel=? AND source=? AND epoch=? AND seq>? ORDER BY seq",
        )?;
        let mut rows = scan.query(params![vessel, source, epoch, ack])?;
        while let Some(row) = rows.next()? {
            let seq: i64 = row.get(0)?;
            if seq != ack + 1 {
                break;
            }
            ack = seq;
        }
    }
    r.db.execute("INSERT INTO checkpoints VALUES(?,?,?,?) ON CONFLICT(vessel,source,epoch) DO UPDATE SET ack=excluded.ack",params![vessel,source,epoch,ack])?;
    Ok(json!({"ack_seq":ack,"inserted":inserted,"duplicates":events.len()-inserted}))
}

fn project(event: &Value, n: i64) -> Result<Value> {
    let e: Event = serde_json::from_value(event.clone()).map_err(|_| internal())?;
    blue_station::public::science(n as u64, &e).map_err(bad)
}

pub fn review(r: &Request, h: &auth::Human, n: i64, action: &str) -> Result<Response> {
    h.require_admin()?;
    let q: Value = parse(r.body)?;
    let (raw,credited,published)=r.db.query_row("SELECT e.data,c.event IS NOT NULL,e.published FROM events e LEFT JOIN credits c ON e.id=c.event WHERE e.id=? AND e.kind='science'",[n],|row|Ok((row.get::<_,String>(0)?,row.get::<_,bool>(1)?,row.get::<_,bool>(2)?))).optional()?.ok_or_else(missing)?;
    let k = if action == "credit" {
        "credited"
    } else {
        "published"
    };
    let on = q[k]
        .as_bool()
        .ok_or_else(|| bad("boolean decision required"))?;
    let e = value(&raw)?;
    let previous =
        r.db.prepare("SELECT 1 FROM public_changes WHERE event=?")?
            .exists([n])?
            || r.db
                .prepare("SELECT 1 FROM audit WHERE action='publication_false' AND target=?")?
                .exists([n.to_string()])?;
    let source = serde_json::from_value(e.clone()).map_err(|_| internal())?;
    let (_, next) = blue_station::public::decide(
        &source, action, on, credited, published, previous,
    )
    .map_err(|s| {
        if on && action == "publication" && !credited {
            conflict("credit required before publication")
        } else {
            bad(s)
        }
    })?;
    if action == "credit" {
        if on && !credited {
            let p = &e["payload"];
            r.db.execute(
                "INSERT INTO credits VALUES(?,?,?,?)",
                params![
                    n,
                    e["vessel_id"].as_str(),
                    p["product_id"].as_str(),
                    p["window_id"].as_str()
                ],
            )?;
        } else if !on {
            r.db.execute("DELETE FROM credits WHERE event=?", [n])?;
        }
    }
    if next != published {
        r.db.execute("UPDATE events SET published=? WHERE id=?", params![next, n])?;
        fleet::record(r, n, next)?;
    }
    r.audit(&h.name, &format!("{action}_{on}"), &n.to_string())?;
    ok(json!({"id":n,k:on,"published":next}))
}

pub fn list(r: &Request, h: Option<&auth::Human>) -> Result<Response> {
    let (mut cursor, limit) = r.page()?;
    let vessel = r.param("vessel_id");
    if let Some(who) = h
        && !vessel.is_empty()
    {
        who.vessel(r, vessel)?
    }
    let public = h.is_none();
    let source = if public { "" } else { r.param("source_id") };
    let kind = if public { "science" } else { r.param("kind") };
    let mut stmt = r.db.prepare(
        "SELECT e.id,e.data,e.published,c.event IS NOT NULL,e.track_published FROM events e
        LEFT JOIN credits c ON e.id=c.event WHERE e.id>?1
        AND (?2='' OR e.vessel=?2) AND (?3='' OR e.schema_id=?3)
        AND (?4='' OR e.source=?4) AND (?5='' OR e.kind=?5)
        AND (?6 IS NULL OR e.vessel IN (SELECT vessel FROM access WHERE username=?6))
        AND (NOT ?7 OR (e.published=1 AND c.event IS NOT NULL))
        ORDER BY e.id LIMIT ?8",
    )?;
    let mut rows = stmt.query(params![
        cursor,
        vessel,
        r.param("schema"),
        source,
        kind,
        h.and_then(auth::Human::access),
        public,
        limit
    ])?;
    let mut size = 0;
    let mut events = Vec::new();
    while let Some(row) = rows.next()? {
        let raw: String = row.get(1)?;
        size += raw.len();
        if size > 8 * 1024 * 1024 {
            break;
        }
        cursor = row.get(0)?;
        let mut e = value(&raw)?;
        if public {
            e = project(&e, cursor)?
        } else {
            e["id"] = json!(cursor);
            e["published"] = json!(row.get::<_, bool>(2)?);
            e["credited"] = json!(row.get::<_, bool>(3)?);
            e["track_published"] = json!(row.get::<_, bool>(4)?);
        }
        events.push(e);
    }
    if !public && r.param("format") == "ndjson" {
        let mut lines = String::new();
        for e in &events {
            lines.push_str(&e.to_string());
            lines.push('\n');
        }
        return Ok((
            [
                ("content-type", "application/x-ndjson"),
                ("x-next-cursor", &cursor.to_string()),
            ],
            lines,
        )
            .into_response());
    }
    ok(json!({"events":events,"next":cursor,"demo":r.app.demo}))
}
