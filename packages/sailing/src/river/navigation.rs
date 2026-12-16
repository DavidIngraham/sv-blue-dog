//! Simulator-only evaluation at two distinct times. Compare each new EKF
//! state at its IMU capture. Independently compare the state delivered to
//! guidance at every control grant, for both the legacy receiver and EKF.
use super::{plant::State, sensors::IMU_PERIOD_MS, world::World};
use blue_sailing::{Belief, IMU, MAX_AGE};
use glam::{DQuat, DVec3 as V, EulerRot};
use serde::Serialize;
use serde_json::{json, Value};

const HISTORY: usize = (MAX_AGE[IMU] / IMU_PERIOD_MS + 1) as usize;

#[derive(Default)]
pub struct GuidanceError {
    last: Option<u64>,
    comparisons: u64,
    unavailable: u64,
    position_sq: f64,
    velocity_sq: f64,
    yaw_sq: f64,
}

impl GuidanceError {
    /// Grant-time error includes extrapolation, sample age and held states.
    /// Count every available navigation solution, independent of the mode
    /// selected by the supervisor or whether the boat reached its goal.
    pub fn observe(&mut self, now: u64, b: &Belief, valid: bool, truth: &State, world: &World) {
        let ground = truth.ground(world);
        let dx = f64::from(b.x) - truth.p.x;
        let dy = f64::from(b.y) - truth.p.y;
        let du = f64::from(b.vx) - ground.x;
        let dv = f64::from(b.vy) - ground.y;
        let angle = f64::from(b.yaw) - truth.angles().0;
        if !valid || ![dx, dy, du, dv, angle].into_iter().all(f64::is_finite) {
            self.unavailable += 1;
            return;
        }
        self.comparisons += 1;
        self.last = Some(now);
        self.position_sq += dx * dx + dy * dy;
        self.velocity_sq += du * du + dv * dv;
        self.yaw_sq += angle.sin().atan2(angle.cos()).powi(2);
    }

    pub fn scored(&self, now: u64) -> bool {
        self.last == Some(now)
    }

    pub fn metrics(&self) -> Value {
        let rms = |sq: f64| (self.comparisons > 0).then(|| (sq / self.comparisons as f64).sqrt());
        json!({
            "grants":self.comparisons + self.unavailable,
            "comparisons":self.comparisons,"unavailable":self.unavailable,
            "horizontal_rmse_m":rms(self.position_sq),
            "horizontal_velocity_rmse_mps":rms(self.velocity_sq),
            "yaw_rmse_rad":rms(self.yaw_sq)
        })
    }
}

#[derive(Clone, Copy, Serialize)]
struct Pose {
    position_m: V,
    velocity_mps: V,
    yaw_pitch_roll_rad: V,
}
impl Pose {
    fn finite(self) -> bool {
        self.position_m.is_finite()
            && self.velocity_mps.is_finite()
            && self.yaw_pitch_roll_rad.is_finite()
    }
    fn rotation(self) -> DQuat {
        let [y, p, r] = self.yaw_pitch_roll_rad.to_array();
        DQuat::from_euler(EulerRot::ZYX, y, p, r)
    }
}

#[derive(Serialize)]
pub struct Match {
    grant_ms: u64,
    capture_ms: u64,
    truth: Pose,
    estimate: Pose,
}

#[derive(Default)]
pub struct Score {
    history: [Option<(u64, Pose)>; HISTORY],
    last_capture: Option<u64>,
    pair: Option<Match>,
    position_sq: V,
    velocity_sq: V,
    angles_sq: V,
    rotation_sq: f64,
    first_valid_ms: Option<u64>,
    max_age_ms: Option<u64>,
    comparisons: u64,
    unavailable: u64,
    duplicates: u64,
    unmatched: u64,
}

impl Score {
    fn slot(ms: u64) -> usize {
        ((ms / IMU_PERIOD_MS) % HISTORY as u64) as usize
    }

    pub fn capture(&mut self, now: u64, b: &State, w: &World) {
        let (yaw, pitch, roll) = b.angles();
        self.history[Self::slot(now)] = Some((
            now,
            Pose {
                position_m: b.p,
                velocity_mps: b.ground(w),
                yaw_pitch_roll_rad: V::new(yaw, pitch, roll),
            },
        ));
    }

    pub fn observe(&mut self, now: u64, b: &Belief, valid: bool) {
        self.pair = None;
        let at = b.nav_at_ms;
        let estimate = Pose {
            position_m: V::new(b.x as f64, b.y as f64, b.z as f64),
            velocity_mps: V::new(b.vx as f64, b.vy as f64, b.vz as f64),
            yaw_pitch_roll_rad: V::new(b.yaw as f64, b.pitch as f64, b.roll as f64),
        };
        if !valid || !b.nav_valid || !estimate.finite() || at > now {
            self.unavailable += 1;
            return;
        }
        if self.last_capture.is_some_and(|last| at <= last) {
            self.duplicates += 1;
            return;
        }
        let Some((_, truth)) =
            self.history[Self::slot(at)].filter(|(stamp, pose)| *stamp == at && pose.finite())
        else {
            self.unmatched += 1;
            return;
        };
        let dr = estimate.position_m - truth.position_m;
        let dv = estimate.velocity_mps - truth.velocity_mps;
        // Shortest signed component residuals across the wrap at ±π.
        let da = (estimate.yaw_pitch_roll_rad - truth.yaw_pitch_roll_rad)
            .map(|a| a.sin().atan2(a.cos()));
        let dot = estimate.rotation().dot(truth.rotation()).abs().min(1.);
        self.rotation_sq += (2. * dot.acos()).powi(2);
        self.position_sq += dr * dr;
        self.velocity_sq += dv * dv;
        self.angles_sq += da * da;
        self.comparisons += 1;
        self.max_age_ms = self.max_age_ms.max(Some(now - at));
        self.first_valid_ms.get_or_insert(now);
        self.last_capture = Some(at);
        self.pair = Some(Match {
            grant_ms: now,
            capture_ms: at,
            truth,
            estimate,
        });
    }

    pub fn at_grant(&self, now: u64) -> Option<&Match> {
        self.pair.as_ref().filter(|pair| pair.grant_ms == now)
    }

    pub fn metrics(&self) -> Value {
        let rms = |sq: f64| (self.comparisons > 0).then(|| (sq / self.comparisons as f64).sqrt());
        json!({
            "version":2,
            "grants": self.comparisons + self.unavailable + self.unmatched + self.duplicates,
            "comparisons":self.comparisons,"unavailable":self.unavailable,
            "duplicates":self.duplicates,"unmatched":self.unmatched,
            "first_valid_ms":self.first_valid_ms,"max_age_ms":self.max_age_ms,
            "position_rmse_m": rms(self.position_sq.element_sum()),
            "horizontal_rmse_m": rms(self.position_sq.x+self.position_sq.y),
            "velocity_rmse_mps": rms(self.velocity_sq.element_sum()),
            "horizontal_velocity_rmse_mps": rms(self.velocity_sq.x+self.velocity_sq.y),
            "yaw_rmse_rad":rms(self.angles_sq.x),"pitch_rmse_rad":rms(self.angles_sq.y),
            "roll_rmse_rad":rms(self.angles_sq.z),"attitude_rmse_rad":rms(self.rotation_sq)
        })
    }
}

#[test]
fn check_timestamp_and_shortest_yaw_error() {
    let mut score = Score::default();
    score.history[1] = Some((
        50,
        Pose {
            position_m: V::Z,
            velocity_mps: V::X,
            yaw_pitch_roll_rad: V::X * 3.13,
        },
    ));
    let b = Belief {
        nav_valid: true,
        nav_at_ms: 50,
        z: 1.,
        vx: 1.,
        yaw: -3.13,
        ..Belief::default()
    };
    score.observe(100, &b, true);
    score.observe(200, &b, true);
    score.observe(300, &b, false);
    score.observe(
        400,
        &Belief {
            nav_at_ms: 350,
            ..b
        },
        true,
    );
    assert_eq!(
        (
            score.comparisons,
            score.duplicates,
            score.unavailable,
            score.unmatched
        ),
        (1, 1, 1, 1)
    );
    assert!(score.angles_sq.x.sqrt() < 0.024);
    assert!(score.rotation_sq.sqrt() < 0.024);
    assert_eq!(score.position_sq, V::ZERO);
    assert_eq!(score.velocity_sq, V::ZERO);
    assert!(score.at_grant(400).is_none());
}
