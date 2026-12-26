//! Optional private status observation. Validate without rewriting the signed
//! axes or capture times, so transport retries preserve the original record.
use crate::{Event, Result, exact, num, require};
use blue_sailing::{HEAVE_MAX_AGE_MS, HEAVE_WARMUP_MS, IMU, MAX_AGE};
use serde_json::Value;

fn signed_or_missing(value: &Value, limit: u64) -> bool {
    value.is_null() || value.as_i64().is_some_and(|n| n.unsigned_abs() <= limit)
}

impl Event {
    /// Check the optional blue.status.v1 pose at acquisition, independently
    /// of shore delivery age. Unrelated schemas and legacy reports are opaque.
    pub fn validate_pose(&self) -> Result<()> {
        let p = &self.payload;
        let Some(q) = p.get("pose") else {
            return Ok(());
        };
        if self.kind != "status" || self.schema != "blue.status.v1" {
            return Ok(());
        }
        // Missing light feedback means unknown. No untyped extras (e.g.
        // position truth, arbitrary 3D state, or command targets) in this DTO.
        if let Some(light) = q.get("l") {
            exact(q, "v ms nav hms h p w r l")?;
            require(light.is_boolean() || light.is_null(), "invalid light state")?;
        } else {
            exact(q, "v ms nav hms h p w r")?;
        }
        let ms = num(q, "ms")?;
        let nav = num(q, "nav")?;
        let heave = num(q, "hms")?;
        let valid = p["position_valid"]
            .as_bool()
            .ok_or("pose needs navigation validity")?;
        require(
            num(q, "v")? == 1 && ms < (1 << 53) && nav <= ms && heave <= ms,
            "invalid pose version or capture time",
        )?;
        if valid {
            require(
                ms - nav <= MAX_AGE[IMU]
                    && p["heading_deg"]
                        .as_f64()
                        .is_some_and(|a| (0.0..360.).contains(&a))
                    && p["heel_deg"].as_f64().is_some_and(|a| a.abs() <= 180.),
                "invalid estimated attitude",
            )?;
        } else {
            require(
                q["p"].is_null() && q["h"].is_null(),
                "unavailable navigation",
            )?;
        }
        // Pitch is bow-up. Both surface rotations are CCW from above, in
        // mrad. Bounds follow the STATUS decoder and Euler pitch range.
        require(
            signed_or_missing(&q["p"], 1571)
                && signed_or_missing(&q["w"], 3150)
                && signed_or_missing(&q["r"], 1000),
            "invalid pose angle",
        )?;
        if !q["h"].is_null() {
            require(
                heave >= HEAVE_WARMUP_MS
                    && ms - heave <= HEAVE_MAX_AGE_MS
                    && q["h"].as_i64().is_some_and(|h| i32::try_from(h).is_ok()),
                "invalid heave millimetres or sample age",
            )?;
        }
        Ok(())
    }
}
