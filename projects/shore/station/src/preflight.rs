//! Read-only transport screen. There is no signer, staged package, device
//! credential, map mutation or activation permit in this code path.
use super::*;
use blue_edge::{Link, level_observation, next_chart, same_base, transfer_size};

fn number(v: &Value, key: &str) -> Result<u64> {
    v[key]
        .as_u64()
        .ok_or_else(|| format!("missing or invalid {key}"))
}
fn check(c: &Context, q: &Value) -> Result<(&'static str, &'static str)> {
    let id = q["vessel_id"].as_str().ok_or("vessel required")?;
    let link: Link = read(&q["link"])?;
    let kind = q["kind"].as_str().ok_or("kind required")?;
    let vessel = c.vessels.get(id).ok_or("not assigned")?;
    require(!vessel.ambiguous, "ambiguous control status")?;
    let e = vessel.history.last().ok_or("no delivered status")?;
    application::fresh(e, c.now)?;
    require(q["config_id"] == e.config_id, "configuration mismatch")?;
    require(
        matches!(kind, "ota" | "map" | "level"),
        "unsupported transfer type",
    )?;
    transfer_size(kind, number(q, "bytes")?)?;
    let p = &e.payload;
    if kind == "map" || kind == "level" {
        let installed = number(p, "chart_revision")?;
        require(installed > 0, "no active chart")?;
        for (from, to) in [("reach_id", "reach_id"), ("datum", "chart_datum")] {
            if !q[from].is_null() {
                require(
                    q[from].as_u64().is_some_and(|n| n > 0) && q[from] == p[to],
                    "reach or datum mismatch",
                )?;
            }
        }
        if kind == "map" {
            require(
                next_chart(number(q, "revision")?, installed),
                "chart revision must advance",
            )?;
        } else {
            require(
                same_base(
                    q["base_sha256"].as_str().unwrap_or_default(),
                    p["chart_sha256"].as_str().unwrap_or_default(),
                ),
                "active chart digest missing or mismatched",
            )?;
            let observed = number(q, "observed_utc")?;
            require(
                level_observation(observed, c.now),
                "level observation invalid or in future",
            )?;
            require(
                p["level_utc"].as_u64().is_none_or(|last| observed > last),
                "stale level observation",
            )?;
        }
    }
    Ok(if link.carries(kind) {
        (
            "eligible",
            "transport only, independent review still required",
        )
    } else if link == Link::Offline {
        ("deferred", "link unavailable")
    } else {
        ("deferred", "complete package requires Cat-M or dock")
    })
}

pub(super) fn assess(c: &Context, q: &Value) -> Value {
    let (state, detail) = match check(c, q) {
        Ok((state, why)) => (state, why.to_string()),
        Err(reason) => ("rejected", reason),
    };
    json!({"state":state,"detail":detail,"requires_approval":true,"staged":false,"motion_permitted":false})
}
