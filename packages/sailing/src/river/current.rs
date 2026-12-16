//! Capture-time scoring isolated from the current and leeway estimator.
use super::{plant::State, sensors::IMU_PERIOD_MS, world::World};
use blue_sailing::{Belief, Drift, IMU, MAX_AGE, MIN_CURRENT_SPEED};
use serde::Serialize;
use serde_json::{json, Value};

const HISTORY: usize = (MAX_AGE[IMU] / IMU_PERIOD_MS + 1) as usize;

#[derive(Clone, Copy, Serialize)]
struct Truth {
    east_mps: f64,
    north_mps: f64,
    leeway_rad: Option<f64>,
}

#[derive(Serialize)]
pub struct Match {
    grant_ms: u64,
    capture_ms: u64,
    estimate: Drift,
    truth: Truth,
}

#[derive(Default)]
pub struct Score {
    ring: [Option<(u64, Truth)>; HISTORY],
    pair: Option<Match>,
    last: Option<u64>,
    comparisons: u64,
    unavailable: u64,
    duplicates: u64,
    unmatched: u64,
    first_valid_ms: Option<u64>,
    max_age_ms: Option<u64>,
    max_fit_age_ms: Option<u64>,
    oldest_age_ms: Option<u64>,
    square: f64,
    within: u64,
    leeway_count: u64,
    leeway_square: f64,
    leeway_within: u64,
    leeway_unscored: u64,
}
impl Score {
    fn slot(at: u64) -> usize {
        ((at / IMU_PERIOD_MS) % HISTORY as u64) as usize
    }
    pub fn capture(&mut self, now: u64, b: &State, w: &World) {
        let current = w.scenario.current;
        let v = b.ground(w) - current;
        let (s, c) = b.angles().0.sin_cos();
        let forward = v.x * c + v.y * s;
        let port = v.y * c - v.x * s;
        self.ring[Self::slot(now)] = Some((
            now,
            Truth {
                east_mps: current.x,
                north_mps: current.y,
                leeway_rad: (forward >= f64::from(MIN_CURRENT_SPEED)).then(|| port.atan2(forward)),
            },
        ));
    }
    pub fn observe(&mut self, now: u64, b: &Belief) {
        self.pair = None;
        let Some(d) = b.current.filter(|d| {
            d.oldest_ms <= d.fit_at_ms
                && d.fit_at_ms <= d.at_ms
                && d.at_ms <= now
                && now <= d.through_ms
        }) else {
            self.unavailable += 1;
            return;
        };
        if self.last.is_some_and(|last| d.at_ms <= last) {
            self.duplicates += 1;
            return;
        }
        let Some((_, truth)) = self.ring[Self::slot(d.at_ms)].filter(|(t, _)| *t == d.at_ms) else {
            self.unmatched += 1;
            return;
        };
        self.first_valid_ms.get_or_insert(now);
        self.last = Some(d.at_ms);
        self.max_age_ms = self.max_age_ms.max(Some(now - d.at_ms));
        self.max_fit_age_ms = self.max_fit_age_ms.max(Some(now - d.fit_at_ms));
        self.oldest_age_ms = self.oldest_age_ms.max(Some(now - d.oldest_ms));
        let e = (f64::from(d.east_mps) - truth.east_mps)
            .hypot(f64::from(d.north_mps) - truth.north_mps);
        self.comparisons += 1;
        self.square += e * e;
        self.within += u64::from(e <= 2. * f64::from(d.sigma_mps));
        if let (Some(estimate), Some(sigma)) = (d.leeway_rad, d.leeway_sigma_rad) {
            if let Some(target) = truth.leeway_rad {
                let residual = f64::from(estimate) - target;
                let error = residual.sin().atan2(residual.cos());
                self.leeway_square += error * error;
                self.leeway_count += 1;
                self.leeway_within += u64::from(error.abs() <= 2. * f64::from(sigma));
            } else {
                self.leeway_unscored += 1;
            }
        }
        self.pair = Some(Match {
            grant_ms: now,
            capture_ms: d.at_ms,
            estimate: d,
            truth,
        });
    }

    pub fn at_grant(&self, now: u64) -> Option<&Match> {
        self.pair.as_ref().filter(|p| p.grant_ms == now)
    }

    pub fn metrics(&self) -> Value {
        let rms = |n: u64, sq: f64| (n > 0).then(|| (sq / n as f64).sqrt());
        json!({
            "grants":self.comparisons+self.unavailable+self.unmatched+self.duplicates,
            "comparisons":self.comparisons,"unavailable":self.unavailable,"duplicates":self.duplicates,"unmatched":self.unmatched,
            "first_valid_ms":self.first_valid_ms,"max_age_ms":self.max_age_ms,
            "max_fit_age_ms":self.max_fit_age_ms,"oldest_age_ms":self.oldest_age_ms,
            "current_rmse_mps":rms(self.comparisons,self.square),"within_2sigma":self.within,
            "leeway_comparisons":self.leeway_count,
            "leeway_unscored":self.leeway_unscored,
            "leeway_rmse_rad":rms(self.leeway_count,self.leeway_square),
            "leeway_within_2sigma":self.leeway_within
        })
    }
}

#[test]
fn stale_duplicate_missing_and_capture_time_current() {
    let mut score = Score::default();
    score.ring[1] = Some((
        50,
        Truth {
            east_mps: 0.1,
            north_mps: 0.2,
            leeway_rad: Some(-0.1),
        },
    ));
    let estimate = Drift {
        at_ms: 50,
        through_ms: 200,
        fit_at_ms: 50,
        oldest_ms: 0,
        samples: 12,
        east_mps: 0.1,
        north_mps: 0.2,
        sigma_mps: 0.12,
        residual_mps: 0.01,
        leeway_rad: Some(-0.1),
        leeway_sigma_rad: Some(0.1),
    };
    let mut b = Belief {
        current: Some(estimate),
        ..Belief::default()
    };
    score.observe(100, &b);
    assert!(score.at_grant(100).is_some());
    assert!(score.square < 1e-12 && score.leeway_square < 1e-12);
    score.observe(200, &b);
    score.observe(300, &b);
    b.current = Some(Drift {
        at_ms: 350,
        through_ms: 500,
        ..estimate
    });
    score.observe(400, &b);
    assert!(score.at_grant(400).is_none());
    assert_eq!(
        (
            score.comparisons,
            score.leeway_count,
            score.duplicates,
            score.unavailable,
            score.unmatched
        ),
        (1, 1, 1, 1, 1)
    );
}
