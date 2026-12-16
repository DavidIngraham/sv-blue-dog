//! Verify only forecasts already issued at a grant. Never expose future
//! hull truth, and never score an unmatched prediction as zero error.
use blue_sailing::Belief;
use serde::Serialize;
use serde_json::{json, Value};
use std::collections::VecDeque;

#[derive(Serialize)]
struct Prediction {
    grant_ms: u64,
    capture_ms: u64,
    target_ms: u64,
    forecast_m: f64,
    hold_m: f64,
    sigma_m: f64,
}
#[derive(Serialize)]
pub struct Match {
    prediction: Prediction,
    truth_m: f64,
}
#[derive(Default)]
pub struct Score {
    queue: VecDeque<Prediction>,
    matched: Vec<Match>,
    last: Option<u64>,
    grants: u64,
    unavailable: u64,
    duplicates: u64,
    comparisons: u64,
    within: u64,
    residual: f64,
    hold: f64,
}
impl Score {
    pub fn capture(&mut self, t: u64, z: f64) {
        while self.queue.front().is_some_and(|p| p.target_ms <= t) {
            let p = self.queue.pop_front().unwrap();
            if p.target_ms != t || !z.is_finite() {
                self.unavailable += 1;
                continue;
            }
            let e = p.forecast_m - z;
            self.comparisons += 1;
            self.residual += e * e;
            self.hold += (p.hold_m - z).powi(2);
            self.within += u64::from(e.abs() <= 2. * p.sigma_m);
            self.matched.push(Match {
                prediction: p,
                truth_m: z,
            });
        }
    }
    pub fn observe(&mut self, now: u64, b: &Belief) {
        self.grants += 1;
        let Some(p) = b.encounter.filter(|p| {
            b.heave_valid
                && p.at_ms == b.heave_at_ms
                && p.at_ms <= now
                && p.through_ms > now
                && p.through_ms.checked_sub(p.at_ms) == Some(500)
                && p.sigma_m > 0.
                && p.sigma_m.is_finite()
                && p.displacement_m.is_finite()
                && b.heave.is_finite()
        }) else {
            self.unavailable += 1;
            return;
        };
        if self.last.is_some_and(|t| p.at_ms <= t) {
            self.duplicates += 1;
            return;
        }
        self.last = Some(p.at_ms);
        self.queue.push_back(Prediction {
            grant_ms: now,
            capture_ms: p.at_ms,
            target_ms: p.through_ms,
            forecast_m: p.displacement_m.into(),
            sigma_m: p.sigma_m.into(),
            hold_m: b.heave.into(),
        });
    }
    pub fn matches(&self) -> &[Match] {
        &self.matched
    }
    pub fn clear_matches(&mut self) {
        self.matched.clear();
    }
    pub fn metrics(&self) -> Value {
        let rms = |sq: f64| (self.comparisons > 0).then(|| (sq / self.comparisons as f64).sqrt());
        json!({"grants":self.grants,"unavailable":self.unavailable,"duplicates":self.duplicates,"pending":self.queue.len(),
            "comparisons":self.comparisons,"within_2sigma":self.within,"rmse_m":rms(self.residual),"hold_rmse_m":rms(self.hold)})
    }
}
