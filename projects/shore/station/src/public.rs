//! Positive field lists for River Watch. No raw payload or JSON merge is safe.
use super::*;

pub fn fix(p: &Value) -> bool {
    p["datum"] == "WGS84"
        && p["lat_deg"].as_f64().is_some_and(|x| x.abs() <= 90.)
        && p["lon_deg"].as_f64().is_some_and(|x| x.abs() <= 180.)
}

/// Only a newly accepted explicitly valid observation is auto-published.
/// An older status may still be reviewed by an authorized administrator.
pub fn automatic(e: &Event) -> bool {
    e.kind == "status"
        && e.schema == "blue.status.v1"
        && e.payload["position_valid"] == true
        && e.payload["heartbeat_utc"].is_null()
        && fix(&e.payload)
}
/// Return (credit, publication). An existing credit is idempotent. A prior
/// withdrawal requires an explicit publication review, even after recredit.
pub fn decide(
    e: &Event,
    op: &str,
    on: bool,
    credited: bool,
    visible: bool,
    previous: bool,
) -> Result<(bool, bool)> {
    match op {
        "track" if e.kind == "status" => {
            if on {
                require(e.payload["heartbeat_utc"].is_null(), "contact only")?;
                track(0, e)?;
            }
            Ok((false, on))
        }
        "credit" if e.kind == "science" => {
            if on {
                science(0, e)?;
            }
            Ok((on, on && (visible || (!credited && !previous))))
        }
        "publication" if e.kind == "science" => {
            require(!on || credited, "credit required before publication")?;
            if on {
                science(0, e)?;
            }
            Ok((credited, on))
        }
        _ => Err("incompatible record or decision".into()),
    }
}
pub fn track(n: u64, e: &Event) -> Result<Value> {
    let p = &e.payload;
    require(
        e.kind == "status" && fix(p) && p["position_valid"] != false,
        "valid WGS84 position required",
    )?;
    let heading = p["heading_deg"]
        .as_f64()
        .filter(|x| (0.0..360.0).contains(x));
    let speed = p["speed_mps"].as_f64().filter(|x| *x >= 0.);
    Ok(
        json!({"id":n,"vessel_id":e.vessel_id,"utc_s":e.utc_s,"lat_deg":p["lat_deg"],"lon_deg":p["lon_deg"],"heading_deg":heading,"speed_mps":speed}),
    )
}

/// Science credit remains a separate authenticated decision. This checks
/// the reported references and data shape; it cannot certify a calibration.
pub fn science(n: u64, e: &Event) -> Result<Value> {
    let p = &e.payload;
    require(
        e.kind == "science"
            && e.config_id != "SC-01-PV2-960-BLANK"
            && p["sample_valid"] == true
            && fix(p),
        "requires a valid geolocated science observation",
    )?;
    for k in [
        "product_id",
        "window_id",
        "sensor_id",
        "calibration_id",
        "commission_id",
    ] {
        require(p[k].as_str().is_some_and(valid_id), &format!("missing {k}"))?;
    }
    let series = p["measurements"]
        .as_array()
        .ok_or("measurements required")?;
    require(
        (1..=128).contains(&series.len()),
        "invalid measurement count",
    )?;
    let mut items = vec![];
    for m in series {
        require(
            m["name"].as_str().is_some_and(valid_id)
                && m["value"].is_number()
                && m["unit"].as_str().is_some_and(|s| {
                    !s.is_empty() && s.len() <= 48 && !s.chars().any(char::is_control)
                })
                && m["uncertainty"].as_f64().is_some_and(|x| x >= 0.),
            "invalid measurement",
        )?;
        items.push(json!({"name":m["name"],"value":m["value"],"unit":m["unit"],"uncertainty":m["uncertainty"]}));
    }
    let mut payload = json!({"lat_deg":p["lat_deg"],"lon_deg":p["lon_deg"],"datum":"WGS84","sample_valid":true,"product_id":p["product_id"],"measurements":items});
    if p["depth_m"].is_number() {
        payload["depth_m"] = p["depth_m"].clone();
    }
    Ok(
        json!({"id":n,"vessel_id":e.vessel_id,"utc_s":e.utc_s,"kind":"science","schema":e.schema,"payload":payload}),
    )
}
