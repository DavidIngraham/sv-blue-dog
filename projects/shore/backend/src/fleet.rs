//! Native transport adapter for blue-station. All effects share the
//! surrounding immediate SQLite transaction, including the signing queue.
use super::*;
use blue_edge::Event;
use blue_station::{Context, Station, Vessel};
use std::collections::BTreeMap;

pub(crate) fn load(r: &Request) -> Result<Station> {
    let saved: Option<String> =
        r.db.query_row("SELECT state FROM fleet WHERE id=1", [], |row| row.get(0))
            .optional()?;
    saved
        .map(|s| serde_json::from_str(&s).map_err(|_| internal()))
        .unwrap_or_else(|| Ok(Station::default()))
}
pub fn live(r: &Request, h: &auth::Human) -> Result<()> {
    if load(r)?.replaying(h.session_id()) {
        return Err(conflict("return to live and review again"));
    }
    Ok(())
}
pub fn check_stop(r: &Request, h: &auth::Human, t: &blue_edge::Task) -> Result<()> {
    let ctx = context(r, h, &json!({"op":"stop"}))?;
    blue_station::check_stop(&ctx, t).map_err(|s| Failure(StatusCode::CONFLICT, s))
}
/// The short direct stop path retires the same pending reviews as /fleet.
pub fn interrupt(r: &Request, t: &blue_edge::Task) -> Result<()> {
    let mut state = load(r)?;
    state.interrupt(t);
    store(r, &state)
}
fn store(r: &Request, state: &Station) -> Result<()> {
    let raw = serde_json::to_string(state).map_err(|_| internal())?;
    r.db.execute(
        "INSERT INTO fleet VALUES(1,?) ON CONFLICT(id) DO UPDATE SET state=excluded.state",
        [raw],
    )?;
    Ok(())
}

fn context(r: &Request, h: &auth::Human, q: &Value) -> Result<Context> {
    let (at, limit) = blue_station::window(q, r.now as u64).map_err(bad)?;
    let replay = q.get("at").is_some();
    let mut stmt=r.db.prepare("SELECT id,label FROM vessels WHERE ?1 IS NULL OR id IN (SELECT vessel FROM access WHERE username=?1) ORDER BY id")?;
    let assigned = stmt.query_map([h.access()], |row| {
        Ok((row.get::<_, String>(0)?, row.get::<_, String>(1)?))
    })?;
    let mut vessels = BTreeMap::new();
    let mut reports=r.db.prepare("SELECT data FROM events WHERE vessel=? AND kind='status' AND schema_id='blue.status.v1'
    AND utc<=?2 AND (received<=?2 OR (NOT ?3 AND received IS NULL)) ORDER BY utc DESC,epoch DESC,seq DESC,id DESC LIMIT ?4")?;
    let mut tasks=r.db.prepare("SELECT * FROM tasks WHERE vessel=? AND issued<=? AND kind='command' ORDER BY id DESC LIMIT ?")?;
    // Check all streams at the latest acquired second even for a one-row
    // command view. A receipt-order tie cannot choose a control identity.
    let mut conflict = r.db.prepare(
        "SELECT 1 FROM events WHERE vessel=?1 AND kind='status' AND schema_id='blue.status.v1'
        AND utc=?2 AND (received<=?3 OR (NOT ?4 AND received IS NULL))
        AND (source<>?5 OR epoch<>?6 OR json_extract(data,'$.clock_id')<>?7) LIMIT 1",
    )?;
    let mut ties = r.db.prepare("SELECT data FROM events WHERE vessel=?1 AND kind='status'
        AND schema_id='blue.status.v1' AND utc=?2 AND (received<=?3 OR (NOT ?4 AND received IS NULL))")?;
    let mut past=r.db.prepare("SELECT state,detail,offset FROM task_changes WHERE task=? AND utc<=? ORDER BY utc DESC,id DESC LIMIT 1")?;
    for row in assigned {
        let (id, label) = row?;
        let mut history = vec![];
        for record in reports.query_map(params![id, at as i64, replay, limit as i64], |row| {
            row.get::<_, String>(0)
        })? {
            history.push(serde_json::from_str::<Event>(&record?).map_err(|_| internal())?);
        }
        history.reverse();
        let ambiguous = if let Some(last) = history.last() {
            conflict.exists(params![
                &id,
                last.utc_s as i64,
                at as i64,
                replay,
                &last.source_id,
                last.epoch as i64,
                &last.clock_id
            ])?
        } else {
            false
        };
        let mut common_stop = ambiguous;
        if ambiguous && let Some(last) = history.last() {
            // Do not truncate to the UI history limit. One conflicting
            // controller identity anywhere in this tied second denies stop.
            for row in ties
                .query_map(params![&id, last.utc_s as i64, at as i64, replay], |row| {
                    row.get::<_, String>(0)
                })?
            {
                let other = serde_json::from_str::<Event>(&row?).map_err(|_| internal())?;
                if !blue_edge::admission::same_stop_identity(&id, last, &other) {
                    common_stop = false;
                    break;
                }
            }
        }
        let mut records = vec![];
        if matches!(
            q["op"].as_str(),
            Some("snapshot" | "review" | "confirm" | "summary" | "stop")
        ) {
            let count = if q["op"] == "summary" { -1i64 } else { 128 };
            for task in tasks.query_map(params![id, at as i64, count], delivery::decode)? {
                let mut row = task?;
                if replay {
                    (row.state, row.detail, row.offset) = past
                        .query_row(params![row.task.id as i64, at as i64], |r| {
                            Ok((r.get(0)?, r.get(1)?, r.get::<_, i64>(2)? as u64))
                        })
                        .optional()?
                        .unwrap_or_else(|| ("unknown".into(), String::new(), 0));
                } else {
                    row.disposition(r)?;
                }
                records.push(row.view(at as i64));
            }
        }
        let sequence=r.db.query_row("SELECT coalesce(max(json_extract(metadata,'$.seq')),0) FROM tasks WHERE vessel=? AND kind='command' AND state<>'draft' AND issued<=?",params![&id,at as i64],|row|row.get::<_,i64>(0))? as u64;
        vessels.insert(
            id,
            Vessel {
                label,
                history,
                ambiguous,
                common_stop,
                tasks: records,
                sequence,
            },
        );
    }
    let next_id =
        r.db.query_row("SELECT coalesce(max(id),0)+1 FROM tasks", [], |row| {
            row.get::<_, i64>(0)
        })? as u64;
    Ok(Context {
        actor: h.name.clone(),
        session: h.session_id().to_owned(),
        admin: h.access().is_none(),
        now: r.now as u64,
        vessels,
        next_id,
    })
}

pub fn handle(r: &Request, h: &auth::Human) -> Result<Response> {
    let mut q: Value = parse(r.body)?;
    let op = q["op"]
        .as_str()
        .ok_or_else(|| bad("operation required"))?
        .to_owned();
    match op.as_str() {
        "step" | "radio" | "device" if r.app.demo => return simulation::fleet_step(r, h, q),
        "step" | "radio" | "device" | "init" if !r.app.demo => return Err(missing()),
        "init" => {
            h.require_admin()?;
            let rows = q["vessels"]
                .as_array()
                .filter(|a| (1..=12).contains(&a.len()))
                .ok_or_else(|| bad("invalid demo roster"))?;
            for row in rows {
                let name = row["id"]
                    .as_str()
                    .ok_or_else(|| bad("vessel id required"))?;
                id(name)?;
                let label = row["label"]
                    .as_str()
                    .filter(|s| {
                        !s.trim().is_empty() && s.len() <= 128 && !s.chars().any(char::is_control)
                    })
                    .ok_or_else(|| bad("invalid vessel label"))?;
                if r.db.execute(
                    "INSERT INTO vessels(id,label) VALUES(?,?) ON CONFLICT DO NOTHING",
                    params![name, label],
                )? > 0
                {
                    r.audit(&h.name, "demo_enrollment", name)?;
                }
            }
            q = json!({"op":"snapshot"});
        }
        "public" => return publications(r),
        "events" => {
            let id = q["vessel_id"]
                .as_str()
                .ok_or_else(|| bad("vessel id required"))?;
            h.vessel(r, id)?;
            let kind = q["kind"].as_str().unwrap_or("science");
            let mut stmt=r.db.prepare("SELECT e.id,e.data,e.published OR e.track_published,c.event IS NOT NULL FROM events e LEFT JOIN credits c ON c.event=e.id WHERE e.vessel=? AND e.kind=? ORDER BY e.id DESC LIMIT 500")?;
            let mut rows = stmt.query(params![id, kind])?;
            let mut events = vec![];
            while let Some(row) = rows.next()? {
                let mut e = value(&row.get::<_, String>(1)?)?;
                e["id"] = json!(row.get::<_, i64>(0)?);
                e["published"] = json!(row.get::<_, bool>(2)?);
                e["credited"] = json!(row.get::<_, bool>(3)?);
                events.push(e);
            }
            events.reverse();
            return ok(json!({"events":events}));
        }
        "credit" | "publication" | "track" => {
            live(r, h)?;
            let n = q["id"]
                .as_i64()
                .filter(|i| *i > 0)
                .ok_or_else(|| bad("event id required"))?;
            return if op == "track" {
                tracks::publish_decision(
                    r,
                    h,
                    n,
                    q["published"]
                        .as_bool()
                        .ok_or_else(|| bad("published required"))?,
                )
            } else {
                data::review(r, h, n, &op)
            };
        }
        "snapshot" | "save" | "review" | "confirm" | "preflight" | "summary" => {}
        _ => return Err(bad("unsupported operator action")),
    }
    let ctx = context(r, h, &q)?;
    let mut state = load(r)?;
    if op == "summary" {
        let mut view = state
            .summary(&ctx, &q)
            .map_err(|e| Failure(StatusCode::CONFLICT, e))?;
        let mut stmt = r.db.prepare(
            "SELECT e.data,c.event IS NOT NULL FROM events e
            LEFT JOIN credits c ON c.event=e.id WHERE e.kind='science' AND e.utc<=?2
            AND (e.received<=?2 OR e.received IS NULL)
            AND (?1 IS NULL OR e.vessel IN (SELECT vessel FROM access WHERE username=?1))",
        )?;
        let mut rows = stmt.query(params![h.access(), r.now])?;
        while let Some(row) = rows.next()? {
            let e =
                serde_json::from_str::<Event>(&row.get::<_, String>(0)?).map_err(|_| internal())?;
            view.observe(&e, row.get(1)?);
        }
        return ok(view.view());
    }
    let before = state.replaying(h.session_id());
    let (view, tasks) = state
        .execute(&ctx, &q)
        .map_err(|e| Failure(StatusCode::CONFLICT, e))?;
    for mut t in tasks {
        h.vessel(r, &t.vessel_id)?;
        blue_edge::sign(&mut t, &r.app.keys.command).map_err(bad)?;
        delivery::interrupt(r, &h.name, &t)?;
        r.db.execute("INSERT INTO tasks(id,vessel,kind,issued,expires,digest,metadata,signature,state) VALUES(?,?,'command',?,?,'',?,?,'queued')",
    params![t.id as i64,t.vessel_id,r.now,t.expires_utc as i64,t.metadata.to_string(),t.signature])?;
        r.db.execute(
            "INSERT INTO task_changes(task,utc,state,detail,offset) VALUES(?,?,'queued','',0)",
            params![t.id as i64, r.now],
        )?;
        r.audit(
            &h.name,
            "fleet_dispatch",
            &json!({"review":q["id"],"vessel":t.vessel_id,"task":t.id}).to_string(),
        )?;
    }
    if q["op"] != "preflight"
        && (q["op"] != "snapshot" || before != state.replaying(h.session_id()))
    {
        store(r, &state)?;
        r.audit(
            &h.name,
            &format!("fleet_{op}"),
            view["id"].as_str().unwrap_or("timeline"),
        )?;
    }
    ok(view)
}

/// Append a visibility change only on a transition. Replayed events cannot
/// republish a withdrawn sample, even after a restart.
pub fn record(r: &Request, n: i64, on: bool) -> Result<()> {
    r.db.execute(
        "INSERT INTO public_changes(event,utc,published) VALUES(?,?,?)",
        params![n, r.now, on],
    )?;
    Ok(())
}
fn projection(id: i64, raw: String) -> Result<Value> {
    let event: Event = serde_json::from_str(&raw).map_err(|_| internal())?;
    if event.kind == "status" {
        blue_station::public::track(id as u64, &event).map_err(bad)
    } else {
        blue_station::public::science(id as u64, &event).map_err(bad)
    }
}
fn publications(r: &Request) -> Result<Response> {
    let mut items=r.db.prepare("SELECT e.id,e.data,e.kind FROM events e LEFT JOIN credits c ON e.id=c.event WHERE (e.track_published=1 AND e.kind='status') OR (e.published=1 AND c.event IS NOT NULL) ORDER BY e.id DESC LIMIT 2000")?;
    let mut tracks = vec![];
    let mut science = vec![];
    let mut rows = items.query([])?;
    while let Some(row) = rows.next()? {
        let target = if row.get::<_, String>(2)? == "status" {
            &mut tracks
        } else {
            &mut science
        };
        target.push(projection(row.get(0)?, row.get(1)?)?);
    }
    tracks.reverse();
    science.reverse();
    ok(json!({"now":r.now,"demo":r.app.demo,"tracks":tracks,"science":science}))
}
pub fn changes(r: &Request) -> Result<Response> {
    let (mut next, limit) = r.page()?;
    let mut items=r.db.prepare("SELECT p.id,p.event,p.utc,p.published,e.data,e.kind,e.published OR e.track_published FROM public_changes p JOIN events e ON p.event=e.id WHERE p.id>? ORDER BY p.id LIMIT ?")?;
    let mut rows = items.query(params![next, limit])?;
    let mut changes = vec![];
    while let Some(row) = rows.next()? {
        next = row.get(0)?;
        let n: i64 = row.get(1)?;
        let visible = row.get::<_, bool>(3)? && row.get::<_, bool>(6)?;
        let record = if visible {
            projection(n, row.get(4)?)?
        } else {
            Value::Null
        };
        changes.push(json!({"revision":next,"utc_s":row.get::<_,i64>(2)?,"id":n,"kind":row.get::<_,String>(5)?,"record":record}));
    }
    ok(json!({"next":next,"changes":changes,"demo":r.app.demo}))
}
