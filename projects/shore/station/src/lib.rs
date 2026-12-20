//! Shared station policy. The host supplies a verified principal and clock,
//! commits the returned commands atomically and never trusts a UI grant.
use blue_edge::{Event, Task};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::collections::{BTreeMap, BTreeSet};
mod application;
mod library;
mod preflight;
pub mod public;
pub use application::counts::Summary;
pub use application::{Context, Station, Vessel, check_stop, window};
pub mod demo;
#[cfg(target_arch = "wasm32")]
mod wasm;

pub type Result<T> = std::result::Result<T, String>;

/// Simulation-only duplex airtime accounting at the current station UTC.
/// This describes the aggregate challenge. It never grants motion authority.
pub fn gateway_status(g: &blue_edge::radio::Gateway) -> Value {
    let (budget, seconds) = blue_edge::Link::LoRa.allowance();
    json!({
        "budget_bytes":budget, "window_s":seconds, "used_bytes":g.used(),
        "remaining_bytes":g.remaining(),"retry_utc":g.retry_utc(),"total_bytes":g.total,
    })
}
fn require(ok: bool, why: &str) -> Result<()> {
    if ok { Ok(()) } else { Err(why.into()) }
}
fn read<T: serde::de::DeserializeOwned>(v: &Value) -> Result<T> {
    serde_json::from_value(v.clone()).map_err(|e| format!("invalid fleet request: {e}"))
}
pub fn valid_id(s: &str) -> bool {
    !s.is_empty()
        && s.len() <= 128
        && s.bytes()
            .all(|c| c.is_ascii_alphanumeric() || b".-_:/".contains(&c))
}
