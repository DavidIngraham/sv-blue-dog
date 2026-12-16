//! Causal CG motion from V2 vertical acceleration and intermittent GNSS
//! vertical velocity. The state and readouts describe vessel response.
//! There is no access to incident waves, future motion or a water surface.
use crate::{Belief, HEAVE_MAX_GAP_MS, HEAVE_WARMUP_MS};
use libm::{cosf, expf, sinf, sqrtf};

const PERIOD_S: [f32; 3] = [5.5, 2.5, 1.1];
const DAMPING: [f32; 3] = [0.18, 0.24, 0.35];
const RMS_M: [f32; 3] = [0.04, 0.05, 0.02];
const FORCE_RATIO: f32 = 2.;
const ACCEL_STD: f32 = 0.055;
const VELOCITY_STD: f32 = 0.08;
const BIAS_STD: f32 = 0.08;
const BIAS_WALK: f32 = 0.003;
const VELOCITY_PERIOD_MS: u64 = 500;
const HORIZON_MS: u64 = 500;

/// Trace the actual compiled trial against BlueDogWaveEstimation::Inputs.
#[cfg(feature = "host")]
pub fn wave_profile() -> serde_json::Value {
    serde_json::json!({
        "packetVersion":2,"periodS":PERIOD_S,"damping":DAMPING,
        "displacementSigmaM":RMS_M,"forceRatio":FORCE_RATIO,
        "accelSigmaMps2":ACCEL_STD,"velocitySigmaMps":VELOCITY_STD,
        "biasSigmaMps2":BIAS_STD,"biasWalk":BIAS_WALK,
        "velocityPeriodMs":VELOCITY_PERIOD_MS,"horizonMs":HORIZON_MS,
        "warmupMs":HEAVE_WARMUP_MS,"maxGapMs":HEAVE_MAX_GAP_MS,
        "maxAgeMs":crate::HEAVE_MAX_AGE_MS
    })
}

/// Prediction of upward displacement at through_ms in this boot epoch,
/// conditional on observations through at_ms. sigma_m is a model deviation.
/// period_s identifies the largest component of this bank only.
#[derive(Clone, Copy, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Encounter {
    pub at_ms: u64,
    pub through_ms: u64,
    pub displacement_m: f32,
    pub sigma_m: f32,
    pub period_s: f32,
}

const N: usize = 11;
const BIAS: usize = 9;
const SAVED: usize = 10;
type Row = [f32; N];
type Mat = [[f32; 3]; 3];

// Each mode has displacement, velocity and a correlated forcing term.
// dz=v dt, dv=(-k z-d v+f)dt, df=-g f dt + white process increment.
struct Mode {
    omega: f32,
    k: f32,
    d: f32,
    g: f32,
}
impl Mode {
    fn new(i: usize) -> Self {
        let omega = core::f32::consts::TAU / PERIOD_S[i];
        Self {
            omega,
            k: omega * omega,
            d: 2. * DAMPING[i] * omega,
            g: FORCE_RATIO * omega,
        }
    }
    // Stationary solution of A P + P A' + Q = 0 with prescribed var(z).
    fn stationary(&self, z: f32) -> Mat {
        let j = self.k * z * self.d / (self.g + self.d);
        let q = self.g * j;
        [
            [z, 0., j],
            [0., q / self.d, q],
            [j, q, self.k * j + (self.d + self.g) * q],
        ]
    }
    // Exact damped response and exponentially decaying particular solution.
    fn transition(&self, t: f32) -> Mat {
        let a = 0.5 * self.d;
        let w = sqrtf(self.k - a * a);
        let e = expf(-a * t);
        let s = e * sinf(w * t) / w;
        let c = e * cosf(w * t);
        let f00 = c + a * s;
        let f11 = c - a * s;
        let f10 = -self.k * s;
        let decay = expf(-self.g * t);
        let r = 1. / (self.k - self.d * self.g + self.g * self.g);
        [
            [f00, s, r * (decay - f00 + self.g * s)],
            [f10, f11, r * (-self.g * decay - f10 + self.g * f11)],
            [0., 0., decay],
        ]
    }
}
fn dot(a: [f32; 3], b: [f32; 3]) -> f32 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}
fn triple(a: &Row, k: usize) -> [f32; 3] {
    [a[k], a[k + 1], a[k + 2]]
}
fn apply(m: Mat, x: [f32; 3]) -> [f32; 3] {
    m.map(|r| dot(r, x))
}

/// Nine modal states, one common acceleration bias and a single delayed
/// measurement clone. All cross terms are retained even between modes.
#[derive(Default)]
pub(crate) struct Observer {
    x: Row,
    p: [Row; N],
    started: Option<u64>,
    velocity_at: Option<u64>,
}
impl Observer {
    pub(crate) fn clear(&mut self, b: &mut Belief) {
        self.started = None;
        self.velocity_at = None;
        b.heave_valid = false;
        b.heave_at_ms = 0;
        b.heave = 0.;
        b.heave_sigma_m = 0.;
        b.encounter = None;
    }
    fn start(&mut self, t: u64) {
        self.started = Some(t);
        self.x = [0.; N];
        self.p = [[0.; N]; N];
        self.p[BIAS][BIAS] = BIAS_STD * BIAS_STD;
        for (i, s) in RMS_M.into_iter().enumerate() {
            let k = 3 * i;
            for (j, r) in Mode::new(i).stationary(s * s).into_iter().enumerate() {
                self.p[k + j][k..k + 3].copy_from_slice(&r);
            }
        }
    }
    fn advance(&mut self, dt: f32) {
        // Block transition F P F' and exact process noise P_inf-F P_inf F'.
        // Multiplying one block at a time leaves the rest of the matrix in place.
        for (i, s) in RMS_M.into_iter().enumerate() {
            let k = i * 3;
            let m = Mode::new(i);
            let f = m.transition(dt);
            let stationary = m.stationary(s * s);
            let next = apply(f, triple(&self.x, k));
            self.x[k..k + 3].copy_from_slice(&next);
            for j in 0..N {
                let col = apply(f, [self.p[k][j], self.p[k + 1][j], self.p[k + 2][j]]);
                for a in 0..3 {
                    self.p[k + a][j] = col[a];
                }
            }
            for row in &mut self.p {
                let r = apply(f, triple(row, k));
                row[k..k + 3].copy_from_slice(&r);
            }
            for a in 0..3 {
                let r = apply(stationary, f[a]);
                for j in 0..3 {
                    self.p[k + a][k + j] += stationary[a][j] - dot(r, f[j]);
                }
            }
        }
        self.p[BIAS][BIAS] += dt * BIAS_WALK * BIAS_WALK;
    }
    fn correct(&mut self, h: Row, value: f32, sigma: f32) -> bool {
        let product = |a: &Row| a.iter().zip(h).map(|(x, y)| x * y).sum::<f32>();
        let innovation = value - product(&self.x);
        let ph: Row = core::array::from_fn(|i| product(&self.p[i]));
        let variance = product(&ph) + sigma * sigma;
        if !(variance > 0. && variance.is_finite() && innovation.is_finite()) {
            return false;
        }
        let gain = ph.map(|a| a / variance);
        for i in 0..N {
            self.x[i] += gain[i] * innovation;
            for j in 0..=i {
                let v =
                    self.p[i][j] - gain[i] * ph[j] - ph[i] * gain[j] + gain[i] * gain[j] * variance;
                self.p[i][j] = v;
                self.p[j][i] = v;
            }
        }
        true
    }
    // Clone the instantaneous vertical velocity, including all covariance,
    // at the nominal GNSS capture. Later IMU updates condition the clone
    // jointly until the corresponding GNSS packet arrives or is superseded.
    fn save_velocity(&mut self, t: u64) {
        self.x[SAVED] = self.x[1] + self.x[4] + self.x[7];
        for i in 0..SAVED {
            let r = self.p[i][1] + self.p[i][4] + self.p[i][7];
            self.p[i][SAVED] = r;
            self.p[SAVED][i] = r;
        }
        self.p[SAVED][SAVED] = self.p[SAVED][1] + self.p[SAVED][4] + self.p[SAVED][7];
        self.velocity_at = Some(t);
    }
    pub(crate) fn velocity(&mut self, t: u64, value: f32) {
        if self.velocity_at == Some(t) {
            let mut h = [0.; N];
            h[SAVED] = 1.;
            self.correct(h, value, VELOCITY_STD);
            self.velocity_at = None;
        }
    }
    fn readout(&self, t: u64) -> Option<(f32, f32, Encounter)> {
        let mut estimate = 0.;
        let mut forecast = 0.;
        let mut variance = 0.;
        let mut future_var = 0.;
        let mut largest = -1.;
        let mut strongest = 0.;
        let mut h = [0.; N];
        for (i, s) in RMS_M.into_iter().enumerate() {
            let k = 3 * i;
            let m = Mode::new(i);
            let row = m.transition(HORIZON_MS as f32 * 0.001)[0];
            h[k..k + 3].copy_from_slice(&row);
            estimate += self.x[k];
            forecast += dot(row, triple(&self.x, k));
            let energy =
                self.x[k] * self.x[k] + self.x[k + 1] * self.x[k + 1] / (m.omega * m.omega);
            if energy > largest {
                largest = energy;
                strongest = PERIOD_S[i];
            }
            future_var += s * s - dot(row, apply(m.stationary(s * s), row));
            variance += self.p[k][0] + self.p[k][3] + self.p[k][6];
        }
        for i in 0..BIAS {
            for j in 0..BIAS {
                future_var += h[i] * self.p[i][j] * h[j];
            }
        }
        if ![estimate, forecast, variance, future_var]
            .into_iter()
            .all(f32::is_finite)
            || variance <= 0.
            || future_var <= 0.
        {
            return None;
        }
        Some((
            estimate,
            sqrtf(variance),
            Encounter {
                at_ms: t,
                through_ms: t.checked_add(HORIZON_MS)?,
                displacement_m: forecast,
                sigma_m: sqrtf(future_var),
                period_s: strongest,
            },
        ))
    }
    pub(crate) fn observe(&mut self, b: &mut Belief, t: u64, a: f32) {
        let dt = t.saturating_sub(b.heave_at_ms);
        if self.started.is_none() || !(1..=HEAVE_MAX_GAP_MS).contains(&dt) {
            self.clear(b);
            self.start(t);
        } else {
            self.advance(dt as f32 * 0.001);
        }
        let mut h = [0.; N];
        for i in 0..3 {
            let m = Mode::new(i);
            h[i * 3..i * 3 + 3].copy_from_slice(&[-m.k, -m.d, 1.]);
        }
        h[BIAS] = 1.;
        if !self.correct(h, a, ACCEL_STD) {
            self.clear(b);
            return;
        }
        if t % VELOCITY_PERIOD_MS == 0 {
            self.save_velocity(t);
        }
        b.heave_at_ms = t;
        if self
            .started
            .is_some_and(|start| t - start >= HEAVE_WARMUP_MS)
        {
            if let Some((z, sigma, forecast)) = self.readout(t) {
                b.heave_valid = true;
                b.heave = z;
                b.heave_sigma_m = sigma;
                b.encounter = Some(forecast);
            } else {
                self.clear(b);
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn velocity_update_requires_an_unconsumed_capture() {
        let mut w = Observer::default();
        let mut b = Belief::default();
        for t in (0..=6150).step_by(50) {
            w.observe(&mut b, t, 0.);
        }
        let old = w.x;
        let variance = w.p[SAVED][SAVED];
        w.velocity(5500, 0.1);
        w.velocity(6050, 0.1);
        assert_eq!(w.x, old);
        w.velocity(6000, 0.1);
        assert_ne!(w.x, old);
        assert!(w.p[SAVED][SAVED] < variance);
        let after = w.x;
        w.velocity(6000, -0.3);
        assert_eq!(w.x, after);
        assert_eq!(b.heave_at_ms, 6150);
        w.observe(&mut b, 6250, 0.);
        assert!(b.heave_valid && b.encounter.is_some());
        w.observe(&mut b, 6351, 0.);
        assert!(!b.heave_valid && b.encounter.is_none());
        w.observe(&mut b, 6401, f32::NAN);
        assert!(w.started.is_none() && w.velocity_at.is_none());
    }
}
