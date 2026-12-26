//! Private observations of time to service. A missing observation is not
//! elapsed service, a completed science window or a qualified deployment.
//! Retain the exact input and acquisition clock across link retries.
use crate::{Event, Result, require};
use serde::Deserialize;
use serde_json::Value;

#[derive(Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
enum Profile {
    Platform,
    Science,
}

#[derive(Deserialize)]
#[serde(rename_all = "lowercase")]
enum Cause {
    Energy,
    Recovery,
    Coverage,
    Calibration,
    Consumables,
    Fouling,
    Equipment,
    Planned,
    Unknown,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Observation {
    v: u8,
    profile: Profile,
    qualified: bool,
    commissioned_utc: Option<u64>,
    observed_utc: Option<u64>,
    elapsed_s: Option<u64>,
    due_utc: Option<u64>,
    cause: Option<Cause>,
    scheduled: Option<u64>,
    accepted: Option<u64>,
    longest_miss: Option<u64>,
    remote_s: Option<u64>,
    onsite_s: Option<u64>,
    unscheduled: Option<u64>,
    visit_s: Option<u64>,
    cost_minor: Option<u64>,
    currency: Option<String>,
    censored: Option<bool>,
}

fn parse(payload: &Value, utc: u64) -> Result<Option<Observation>> {
    let Some(service) = payload.get("service").filter(|x| !x.is_null()) else {
        return Ok(None);
    };
    let q: Observation =
        serde_json::from_value(service.clone()).map_err(|_| "malformed service observation")?;
    require(q.v == 1 && !q.qualified, "unqualified service v1 only")?;
    // Both Rust deployments exchange these numbers with JavaScript. Do not
    // silently round two identities/counters into the same browser value.
    for n in [
        q.commissioned_utc,
        q.observed_utc,
        q.elapsed_s,
        q.due_utc,
        q.scheduled,
        q.accepted,
        q.longest_miss,
        q.remote_s,
        q.onsite_s,
        q.unscheduled,
        q.visit_s,
        q.cost_minor,
    ]
    .into_iter()
    .flatten()
    {
        require(n < 1 << 53, "service integer outside safe range")?;
    }
    let end = q.observed_utc.unwrap_or(utc);
    require(
        end > 0
            && end <= utc
            && q.commissioned_utc
                .is_none_or(|start| start > 0 && start <= end),
        "invalid service chronology",
    )?;
    if let Some(elapsed) = q.elapsed_s {
        require(
            q.commissioned_utc
                .zip(q.observed_utc)
                .is_some_and(|(a, b)| b.checked_sub(a) == Some(elapsed)),
            "invalid elapsed service",
        )?;
    }
    if let Some(due) = q.due_utc {
        require(
            due > 0
                && q.commissioned_utc.is_none_or(|start| due >= start)
                && q.observed_utc.is_none_or(|when| due >= when),
            "invalid service due date",
        )?;
    }
    let counts = [q.scheduled, q.accepted, q.longest_miss];
    if q.profile == Profile::Platform {
        require(
            q.due_utc.is_none() && counts.into_iter().flatten().all(|n| n == 0),
            "platform trial has no science service credit",
        )?;
    }
    if let Some(n) = q.scheduled {
        let accepted = q.accepted.unwrap_or(0);
        require(
            accepted <= n && q.longest_miss.unwrap_or(0) <= n - accepted,
            "impossible service coverage",
        )?;
        // A complete triple must describe an attainable window sequence.
        // With k accepted records there are at most k+1 runs of misses.
        // A missing count is unknown, never evidence of zero acceptances.
        if let (Some(k), Some(run)) = (q.accepted, q.longest_miss) {
            require(
                run >= (n - k).div_ceil(k + 1),
                "impossible uninterrupted service coverage",
            )?;
        }
    }
    require(
        q.currency
            .as_ref()
            .is_none_or(|s| s.len() == 3 && s.bytes().all(|b| b.is_ascii_uppercase())),
        "invalid service currency",
    )?;
    // A reason and censoring are observations. Neither grants a deployment
    // success. Their meaning stays with the commissioned campaign.
    let _ = (&q.cause, q.censored);
    Ok(Some(q))
}

/// Check the optional service member in a private status payload at capture
/// time. This validates units and internal consistency only.
pub fn validate(payload: &Value, utc: u64) -> Result<()> {
    parse(payload, utc).map(|_| ())
}

impl Event {
    /// Apply the same optional status contracts at acquisition and ingestion.
    /// Vendor science schemas cannot be used to carry private service data.
    pub fn validate(&self) -> Result<()> {
        self.validate_pose()?;
        if let Some(service) = parse(&self.payload, self.utc_s)? {
            require(
                self.kind == "status" && self.schema == "blue.status.v1",
                "private service requires status v1",
            )?;
            require(
                self.config_id != "SC-01-PV2-960-BLANK" || service.profile == Profile::Platform,
                "blank configuration cannot claim science",
            )?;
        }
        Ok(())
    }
}
