//! Status admission for a received operator review and a vessel's own
//! pre-execution checks. Always measure age since observation, never contact.
use super::{Event, Result, Value, require, unhex, valid_id};

/// Sequence orders samples only inside a single producer's boot and
/// clock. Equal acquisition UTC on different streams has no safe winner.
pub fn newest<'a>(events: impl Iterator<Item = &'a Event> + Clone) -> Result<Option<&'a Event>> {
    let status = events.filter(|e| e.kind == "status");
    let last = status.clone().max_by_key(|e| (e.utc_s, e.seq));
    if let Some(e) = last {
        require(
            !status.filter(|p| p.utc_s == e.utc_s).any(|p| {
                p.source_id != e.source_id || p.epoch != e.epoch || p.clock_id != e.clock_id
            }),
            "ambiguous control status",
        )?;
    }
    Ok(last)
}

/// Distinct simultaneous producers cannot choose the steering state. They
/// can agree on a stop recipient, but only if each observation identifies
/// its controller and all name the very same vessel, installation and boot.
pub fn same_stop_identity(id: &str, latest: &Event, other: &Event) -> bool {
    latest.utc_s == other.utc_s
        && latest.config_id == other.config_id
        && latest.payload["boot_epoch"] == other.payload["boot_epoch"]
        && check_status(latest.utc_s, id, latest, "hold").is_ok()
        && check_status(latest.utc_s, id, other, "hold").is_ok()
}

pub fn fix(p: &Value) -> bool {
    p["datum"] == "WGS84"
        && p["lat_deg"].as_f64().is_some_and(|x| x.abs() <= 90.)
        && p["lon_deg"].as_f64().is_some_and(|x| x.abs() <= 180.)
}

pub fn fresh(e: &Event, now: u64) -> Result<()> {
    let p = &e.payload;
    let allowance = match p["low_energy"].as_bool() {
        Some(true) if p["emergency"] == false && p["recovery"] == false => 600,
        Some(_) => 120,
        None => return Err("unknown energy state".into()),
    };
    require(e.utc_s <= now, "status in future")?;
    require(now - e.utc_s <= allowance, "status expired")
}

pub fn check_status(now: u64, id: &str, e: &Event, action: &str) -> Result<()> {
    let p = &e.payload;
    require(
        e.vessel_id == id
            && e.kind == "status"
            && e.schema == "blue.status.v1"
            && [&e.config_id, &e.source_id, &e.clock_id].iter().all(|s| {
                valid_id(s)
                    && s.bytes()
                        .all(|b| b.is_ascii_alphanumeric() || b".-_:/".contains(&b))
            })
            && e.epoch > 0
            && e.seq > 0
            && e.utc_s > 0
            && p["boot_epoch"]
                .as_u64()
                .is_some_and(|x| x > 0 && x <= i64::MAX as u64),
        "missing control identity",
    )?;
    if !matches!(action, "hold" | "abort") {
        fresh(e, now)?;
        for (field, active, missing) in [
            ("trial_ended", "trial ended", "trial state unavailable"),
            ("emergency", "emergency", "emergency state unavailable"),
            ("recovery", "recovery", "recovery state unavailable"),
        ] {
            require(!p[field].as_bool().ok_or(missing)?, active)?;
        }
        require(p["helm_fault"] != true, "steering fault")?;
        require(
            p["faults"]
                .as_array()
                .ok_or("fault status unavailable")?
                .is_empty(),
            "active fault",
        )?;
        require(
            action == "return" || p["low_energy"] == false,
            "protected energy reserve",
        )?;
        require(
            p["position_valid"] == true && fix(p),
            "no validated position",
        )?;
        require(
            p["chart_revision"].as_u64().is_some_and(|x| x > 0),
            "active chart unknown",
        )?;
        for digest in ["chart_sha256", "level_digest"] {
            if !p[digest].is_null() {
                require(
                    p[digest].as_str().is_some_and(|s| unhex::<32>(s).is_ok()),
                    "invalid chart or level digest",
                )?;
            }
        }
        if action == "loiter" {
            require(p["loiter_v1"] == true, "vessel lacks transit and dwell")?;
        }
        if action == "heading" {
            require(p["heading_v1"] == true, "vessel lacks heading control")?;
        }
    }
    Ok(())
}
/// A mission end is part of the authenticated navigation order. It has
/// independent semantics from the radio acceptance window.
pub fn check_mission_deadline(now: u64, e: &Event, args: &Value) -> Result<()> {
    if let Some(deadline) = args.get("mission_deadline_utc") {
        require(
            e.payload["mission_deadline_v1"] == true,
            "vessel lacks mission deadline support",
        )?;
        require(
            deadline.as_u64().is_some_and(|utc| utc > now),
            "mission deadline passed",
        )?;
    }
    Ok(())
}
