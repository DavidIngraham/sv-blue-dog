//! Truth-only alignment for the heave estimate exported at each control grant.
//! No path from this history to the sensor transport or the controller.
use super::{
    mems::Sensors,
    sensors::{IMU_DELAY_MS, IMU_PERIOD_MS, PACKET_VERSION},
};
use blue_sailing::{
    Belief, HEAVE_MAX_AGE_MS, HEAVE_MAX_GAP_MS, HEAVE_POLE_RAD_S, HEAVE_WARMUP_MS, IMU, MAX_AGE,
    MAX_PITCH_RAD, MAX_ROLL_RAD,
};
use serde_json::{json, Value};

// Match the simulated IMU capture clock. Keep the entire transport window,
// including both endpoints, even when the user disables trace collection.
const HISTORY: usize = (MAX_AGE[IMU] / IMU_PERIOD_MS + 1) as usize;
const SCORE_VERSION: u8 = 2;

/// Report actual compiled constants alongside traced data for comparison
/// with BlueDogHeaveEstimation::Inputs. This profile never commands the boat.
pub fn profile(control_ms: u64, sensors: Option<&Sensors>) -> Value {
    json!({
        "packetVersion": if sensors.is_some(){2}else{PACKET_VERSION}, "scoreVersion": SCORE_VERSION,
        "capturePeriodMs": IMU_PERIOD_MS, "deliveryDelayMs": sensors.map_or(IMU_DELAY_MS, |s|s.imu_delay_ms),
        "grantPeriodMs": control_ms, "envelopeAgeMs": MAX_AGE[IMU],
        "warmupMs": HEAVE_WARMUP_MS, "maxGapMs": HEAVE_MAX_GAP_MS,
        "maxAgeMs": HEAVE_MAX_AGE_MS, "maxRollRad": MAX_ROLL_RAD,
        "maxPitchRad": MAX_PITCH_RAD, "poleRadPerS": HEAVE_POLE_RAD_S,
    })
}

#[derive(Default)]
pub struct HeaveScore {
    history: [Option<(u64, f64)>; HISTORY],
    last_capture: Option<u64>,
    comparison: Option<(u64, f64)>,
    square_error: f64,
    max_age_ms: Option<u64>,
    comparisons: u64,
    unavailable: u64,
    duplicates: u64,
    unmatched: u64,
}

impl HeaveScore {
    /// Positive up from the installed CG at rest, in metres. Record the pose
    /// at capture, even though the packet arrives on a later grant.
    pub fn capture(&mut self, now: u64, displacement: f64) {
        self.history[Self::slot(now)] = Some((now, displacement));
    }

    fn slot(ms: u64) -> usize {
        ((ms / IMU_PERIOD_MS) % HISTORY as u64) as usize
    }

    /// Classify one grant exactly once. Never substitute grant-time truth,
    /// zero displacement or a different sample occupying the same ring slot.
    pub fn observe(&mut self, now: u64, belief: Belief) {
        self.comparison = None;
        let at = belief.heave_at_ms;
        let Some(estimate) = belief.heave_m(now) else {
            self.unavailable += 1;
            return;
        };
        if self.last_capture.is_some_and(|last| at <= last) {
            self.duplicates += 1;
            return;
        }
        let Some((_, truth)) = self.history[Self::slot(at)]
            .filter(|(stamp, value)| *stamp == at && at <= now && value.is_finite())
        else {
            self.unmatched += 1;
            return;
        };
        self.last_capture = Some(at);
        self.comparison = Some((now, truth));
        self.comparisons += 1;
        self.square_error += (f64::from(estimate) - truth).powi(2);
        self.max_age_ms = self.max_age_ms.max(Some(now - at));
    }

    /// Export only the exact grant included in the score. Arbitrary browser
    /// snapshots between grants must not create extra comparison points.
    pub fn truth_at_grant(&self, now: u64) -> Option<f64> {
        self.comparison
            .filter(|(grant, _)| *grant == now)
            .map(|(_, z)| z)
    }

    pub fn rmse_m(&self) -> Option<f64> {
        (self.comparisons > 0).then(|| (self.square_error / self.comparisons as f64).sqrt())
    }

    pub fn metrics(&self) -> Value {
        json!({
            "version": SCORE_VERSION,
            "grants": self.comparisons + self.unavailable + self.unmatched + self.duplicates,
            "comparisons": self.comparisons,
            "unavailable": self.unavailable,
            "unmatched": self.unmatched,
            "duplicates": self.duplicates,
            "max_age_ms": self.max_age_ms,
            "rmse_m": self.rmse_m(),
        })
    }
}

#[test]
fn compare_capture_not_grant_time_and_skip_reused_estimates() {
    let mut score = HeaveScore::default();
    score.observe(0, Belief::default());
    assert_eq!(score.rmse_m(), None);
    assert_eq!(score.truth_at_grant(0), None);
    let belief = Belief {
        heave_valid: true,
        heave_at_ms: 50,
        heave: 0.125,
        ..Belief::default()
    };
    score.capture(50, 0.125);
    score.capture(100, -0.25);
    score.observe(100, belief);
    assert_eq!(score.rmse_m(), Some(0.0));
    assert_eq!(score.truth_at_grant(100), Some(0.125));
    assert_eq!(score.truth_at_grant(110), None);
    score.observe(200, belief);
    assert_eq!(score.truth_at_grant(200), None);
    score.observe(
        300,
        Belief {
            heave_at_ms: 250,
            ..belief
        },
    );
    score.capture(350, 0.0);
    score.observe(
        400,
        Belief {
            heave_at_ms: 350,
            ..belief
        },
    );
    assert_eq!(score.rmse_m(), Some((0.125_f64.powi(2) / 2.).sqrt()));
    assert_eq!(
        (
            score.comparisons,
            score.duplicates,
            score.unavailable,
            score.unmatched
        ),
        (2, 1, 1, 1)
    );
    assert_eq!(score.max_age_ms, Some(50));
}
