//! The only guest-readable movement fields are explicit WGS84 location samples.
use super::*;

fn project(n: i64, event: &Value) -> Result<Value> {
    let e: blue_edge::Event = serde_json::from_value(event.clone()).map_err(|_| internal())?;
    blue_station::public::track(n as u64, &e).map_err(bad)
}

fn publish(r: &Request, h: &auth::Human, n: i64, on: bool) -> Result<()> {
    let (raw, previous) =
        r.db.query_row(
            "SELECT data,track_published FROM events WHERE id=? AND kind='status'",
            [n],
            |row| Ok((row.get::<_, String>(0)?, row.get::<_, bool>(1)?)),
        )
        .optional()?
        .ok_or_else(missing)?;
    let source = serde_json::from_str(&raw).map_err(|_| internal())?;
    blue_station::public::decide(&source, "track", on, false, previous, false).map_err(bad)?;
    if on != previous {
        r.db.execute(
            "UPDATE events SET track_published=? WHERE id=?",
            params![on, n],
        )?;
        fleet::record(r, n, on)?;
    }
    r.audit(
        &h.name,
        if on {
            "track_published"
        } else {
            "track_withdrawn"
        },
        &n.to_string(),
    )
}

pub fn publish_decision(r: &Request, h: &auth::Human, n: i64, on: bool) -> Result<Response> {
    h.require_admin()?;
    publish(r, h, n, on)?;
    ok(json!({"id":n,"track_published":on,"published":on}))
}
pub fn review(r: &Request, h: &auth::Human, n: i64) -> Result<Response> {
    h.require_admin()?;
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Decision {
        published: bool,
    }
    let q: Decision = parse(r.body)?;
    publish(r, h, n, q.published)?;
    ok(json!({"id":n,"track_published":q.published}))
}

/// Demo-only shortcut for an explicitly authorized finite exchange. Do not
/// automatically republish a withdrawn position if telemetry is retransmitted.
pub fn authorize_batch(r: &Request, h: &auth::Human, events: &[blue_edge::Event]) -> Result<()> {
    h.require_admin()?;
    if !r.app.demo {
        return Err(denied());
    }
    for e in events
        .iter()
        .filter(|e| e.kind == "status" && e.payload["heartbeat_utc"].is_null())
    {
        let n = r.db.query_row(
            "SELECT id FROM events WHERE vessel=? AND source=? AND epoch=? AND seq=?",
            params![e.vessel_id, e.source_id, e.epoch as i64, e.seq as i64],
            |row| row.get::<_, i64>(0),
        )?;
        if !r.db.prepare("SELECT 1 FROM audit WHERE action IN ('track_published','track_withdrawn') AND target=?")?.exists([n.to_string()])?{
            publish(r,h,n,true)?;
        }
    }
    Ok(())
}

pub fn list(r: &Request) -> Result<Response> {
    let (mut next, limit) = r.page()?;
    let vessel = r.param("vessel_id");
    let mut stmt=r.db.prepare("SELECT id,data FROM events WHERE track_published=1 AND kind='status' AND id>?1 AND (?2='' OR vessel=?2) ORDER BY id LIMIT ?3")?;
    let mut rows = stmt.query(params![next, vessel, limit])?;
    let mut tracks = vec![];
    while let Some(row) = rows.next()? {
        next = row.get(0)?;
        let e = value(&row.get::<_, String>(1)?)?;
        tracks.push(project(next, &e)?)
    }
    ok(json!({"tracks":tracks,"next":next,"demo":r.app.demo,"station_utc":r.now}))
}
