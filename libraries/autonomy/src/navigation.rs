//! Local ENU, right-multiplicative inertial error-state filter. The operating
//! area is one short transect with constant gravity. Earth rate, curvature
//! and transport rate are neglected. See Solà, arXiv:1711.02508, sections 5–6.
//! This module consumes only observations. Prediction and replay are bounded.
use crate::{Belief, Packet, GNSS, IMU, MAG};
use libm::{asinf, atan2f, cosf, sinf, sqrtf};

type V = [f32; 3];
type M = [[f32; 3]; 3];
const N: usize = 15;
type Row = [f32; N];
type Cov = [Row; N];
const Z: V = [0.; 3];
pub const GRAVITY: f32 = 9.80665;
/// IMU position relative to CG, body forward, left, up in metres.
pub const IMU_ARM: V = [0.08, 0., 0.04];
/// Provisional calibrated local field, east, north and up in microtesla.
pub const FIELD_ENU: V = [5., 18., -48.];
pub const NAV_HISTORY: usize = 8;
/// Tolerate one missed nominal inertial sample. Longer gaps break strapdown
/// attitude propagation and require alignment independently of heave policy.
pub const NAV_MAX_IMU_GAP_MS: u64 = 100;
pub const GNSS_GATE: f32 = 22.46;
pub const MAG_GATE: f32 = 16.27;
pub const MAG_NORM_TOLERANCE: f32 = 0.15;
pub const GNSS_SIGMA: [f32; 6] = [0.25, 0.25, 0.5, 0.05, 0.05, 0.1];
pub const MAG_SIGMA: f32 = 0.5;
// Effective sampled process noise includes discretization and alignment
// allowance. Bias random walks are specified per square-root second.
pub const GYRO_SIGMA: f32 = 0.01;
pub const ACCEL_SIGMA: f32 = 0.35;
pub const GYRO_WALK: f32 = 0.00015;
pub const ACCEL_WALK: f32 = 0.002;

/// Runtime assumptions for traceability to BlueDogMemsNavigation::Filter.
/// GNSS deviations use the filter's ENU position followed by ENU velocity.
#[cfg(feature = "host")]
pub fn filter_profile() -> serde_json::Value {
    serde_json::json!({
        "packetVersion":2, "historySamples":NAV_HISTORY, "gnssGate":GNSS_GATE,
        "magGate":MAG_GATE,"magNormFraction":MAG_NORM_TOLERANCE,
        "gnssSigma":GNSS_SIGMA,"magSigma":MAG_SIGMA,"gyroSigma":GYRO_SIGMA,
        "accelSigma":ACCEL_SIGMA,"gyroWalkSigma":GYRO_WALK,"accelWalkSigma":ACCEL_WALK,
        "leverM":IMU_ARM,"gravity":GRAVITY,"magFieldUT":FIELD_ENU
    })
}

fn add(a: V, b: V) -> V {
    core::array::from_fn(|i| a[i] + b[i])
}
fn sub(a: V, b: V) -> V {
    core::array::from_fn(|i| a[i] - b[i])
}
fn scale(a: V, k: f32) -> V {
    a.map(|x| x * k)
}
fn dot(a: V, b: V) -> f32 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}
fn norm(a: V) -> f32 {
    sqrtf(dot(a, a))
}
fn skew([x, y, z]: V) -> M {
    [[0., -z, y], [z, 0., -x], [-y, x, 0.]]
}
fn product(a: M, b: V) -> V {
    a.map(|row| dot(row, b))
}
fn cross(a: V, b: V) -> V {
    product(skew(a), b)
}
fn transpose(m: M) -> M {
    core::array::from_fn(|i| m.map(|r| r[i]))
}
fn vector(x: &[f32], k: usize) -> V {
    [x[k], x[k + 1], x[k + 2]]
}

/// Unit quaternion rotating body FLU vectors to ENU.
#[derive(Clone, Copy)]
struct Q(f32, V);
impl Q {
    fn exp(v: V) -> Self {
        let a = norm(v);
        let k = if a < 1e-6 { 0.5 } else { sinf(0.5 * a) / a };
        Self(cosf(0.5 * a), scale(v, k))
    }
    fn compose(self, b: Self) -> Self {
        let w = self.0 * b.0 - dot(self.1, b.1);
        let v = add(
            add(scale(self.1, b.0), scale(b.1, self.0)),
            cross(self.1, b.1),
        );
        let k = 1. / sqrtf(w * w + dot(v, v));
        Self(w * k, scale(v, k))
    }
    fn matrix(self) -> M {
        let Self(w, [x, y, z]) = self;
        [
            [
                1. - 2. * (y * y + z * z),
                2. * (x * y - w * z),
                2. * (x * z + w * y),
            ],
            [
                2. * (x * y + w * z),
                1. - 2. * (x * x + z * z),
                2. * (y * z - w * x),
            ],
            [
                2. * (x * z - w * y),
                2. * (y * z + w * x),
                1. - 2. * (x * x + y * y),
            ],
        ]
    }
    // TRIAD with measured specific force as the primary up direction and
    // the horizontal projection of the local magnetic field as the second.
    fn align(force: V, field: V) -> Option<Self> {
        if !(0.5 * GRAVITY..=1.5 * GRAVITY).contains(&norm(force)) || !field_ok(field) {
            return None;
        }
        let [x, y, z] = force;
        let roll = atan2f(y, z);
        let pitch = atan2f(-x, sqrtf(y * y + z * z));
        let tilt = Self::exp([0., pitch, 0.]).compose(Self::exp([roll, 0., 0.]));
        let [e, n, _] = product(tilt.matrix(), field);
        if e * e + n * n < 25. {
            return None;
        }
        let yaw = atan2f(FIELD_ENU[1], FIELD_ENU[0]) - atan2f(n, e);
        Some(Self::exp([0., 0., yaw]).compose(tilt))
    }
}
fn field_ok(m: V) -> bool {
    (norm(m) - norm(FIELD_ENU)).abs() <= MAG_NORM_TOLERANCE * norm(FIELD_ENU)
}

#[derive(Clone, Copy, Default)]
struct Sample {
    at: u64,
    omega: V,
    force: V,
    fix: Option<[f32; 6]>,
    field: Option<V>,
}

/// Error order: ENU position, ENU velocity, FLU local angle, gyro bias,
/// accelerometer bias. Covariance uses the same order on both axes.
#[derive(Clone, Copy)]
struct State {
    p: V,
    v: V,
    q: Q,
    bg: V,
    ba: V,
    cov: Cov,
    last_fix: u64,
    last_field: u64,
}
impl State {
    fn seed(x: Sample, arm: V) -> Option<Self> {
        let fix = x.fix?;
        // A spinning receiver sees centripetal acceleration even with a
        // stationary CG. Remove the known IMU-arm term before TRIAD.
        // At initial alignment neither bias nor angular acceleration is known.
        let force = if arm == Z {
            x.force
        } else {
            sub(x.force, cross(x.omega, cross(x.omega, IMU_ARM)))
        };
        let q = Q::align(force, x.field?)?;
        let mut cov = [[0.; N]; N];
        for (i, s) in GNSS_SIGMA
            .into_iter()
            .chain([0.20, 0.20, 0.50, 0.005, 0.005, 0.005, 0.05, 0.05, 0.05])
            .enumerate()
        {
            cov[i][i] = s * s;
        }
        let mut state = Self {
            p: vector(&fix, 0),
            v: vector(&fix, 3),
            q,
            bg: Z,
            ba: Z,
            cov,
            last_fix: x.at,
            last_field: x.at,
        };
        if arm != Z {
            // The alignment fix belongs to the antenna. Propagate attitude
            // and gyro-bias uncertainty into the inferred CG state too.
            let mut f = identity();
            let mut fix = fix;
            let mut h = [[0.; N]; 6];
            state.antenna(x.omega, arm, &mut fix, &mut h);
            state.p = vector(&fix, 0);
            state.v = vector(&fix, 3);
            for i in 0..6 {
                for j in 6..12 {
                    f[i][j] = -h[i][j];
                }
            }
            transform(&mut state.cov, &f);
        }
        Some(state)
    }
    /// Remove the antenna displacement and tangential velocity from the
    /// observation. Linearize the predicted antenna measurement for a right
    /// attitude perturbation and additive gyro bias, all at fix capture.
    fn antenna(&self, gyro: V, arm: V, residual: &mut [f32; 6], h: &mut [Row; 6]) {
        let rotation = self.q.matrix();
        let tangential = cross(sub(gyro, self.bg), arm);
        for (i, r) in rotation.into_iter().enumerate() {
            residual[i] -= dot(r, arm);
            residual[i + 3] -= dot(r, tangential);
            let lever = cross(arm, r);
            h[i][6..9].copy_from_slice(&lever);
            h[i + 3][6..9].copy_from_slice(&cross(tangential, r));
            h[i + 3][9..12].copy_from_slice(&scale(lever, -1.));
        }
    }
    fn healthy(&self) -> bool {
        self.q.0.is_finite()
            && norm(self.bg) < 0.3
            && norm(self.ba) < 3.
            && self.p.iter().chain(self.v.iter()).all(|v| v.is_finite())
            && self
                .cov
                .iter()
                .enumerate()
                .all(|(i, r)| r[i] > 0. && r[i] < 10000. && r.iter().all(|v| v.is_finite()))
    }
    fn specific(&self, x: Sample, alpha: V) -> V {
        let w = sub(x.omega, self.bg);
        sub(
            sub(x.force, self.ba),
            add(cross(alpha, IMU_ARM), cross(w, cross(w, IMU_ARM))),
        )
    }
    fn propagate(&mut self, prev: Sample, x: Sample) {
        let dt = (x.at - prev.at) as f32 * 0.001;
        let alpha = scale(sub(x.omega, prev.omega), 1. / dt);
        let w = sub(scale(add(prev.omega, x.omega), 0.5), self.bg);
        let rotation = Q::exp(scale(w, dt));
        let before = self.q.matrix();
        self.q = self.q.compose(rotation);
        let after = self.q.matrix();
        let old = self.specific(prev, alpha);
        let new = self.specific(x, alpha);
        let mut a = scale(add(product(before, old), product(after, new)), 0.5);
        a[2] -= GRAVITY;
        self.p = add(self.p, scale(add(self.v, scale(a, 0.5 * dt)), dt));
        self.v = add(self.v, scale(a, dt));
        // Local-error transition. Retain p/v coupling through acceleration,
        // rotate attitude errors and propagate both bias cross-covariances.
        let mut f = identity();
        let s = skew(scale(add(old, new), 0.5));
        let rot = transpose(rotation.matrix());
        for i in 0..3 {
            f[i][3 + i] = dt;
            f[6 + i][9 + i] = -dt;
            for j in 0..3 {
                let r = scale(add(before[i], after[i]), 0.5);
                f[3 + i][6 + j] = -dt * dot(r, transpose(s)[j]);
                f[3 + i][12 + j] = -dt * r[j];
                f[i][6 + j] = 0.5 * dt * f[3 + i][6 + j];
                f[i][12 + j] = 0.5 * dt * f[3 + i][12 + j];
                f[6 + i][6 + j] = rot[i][j];
            }
        }
        transform(&mut self.cov, &f);
        for i in 0..3 {
            let dv = dt * dt * ACCEL_SIGMA * ACCEL_SIGMA;
            self.cov[i][i] += 0.25 * dt * dt * dv;
            self.cov[i][i + 3] += 0.5 * dt * dv;
            self.cov[i + 3][i] += 0.5 * dt * dv;
            self.cov[i + 3][i + 3] += dv;
            self.cov[i + 6][i + 6] += dt * dt * GYRO_SIGMA * GYRO_SIGMA;
            self.cov[i + 9][i + 9] += dt * GYRO_WALK * GYRO_WALK;
            self.cov[i + 12][i + 12] += dt * ACCEL_WALK * ACCEL_WALK;
        }
    }
    // Conditional scalar updates are equivalent to a batch update for
    // diagonal measurement noise. Accumulate the joint normalized innovation
    // squared against a frozen linearization. Reject the entire vector at once.
    fn update<const D: usize>(
        &mut self,
        h: [Row; D],
        residual: [f32; D],
        sigma: [f32; D],
        gate: f32,
    ) -> bool {
        let mut p = self.cov;
        let mut dx = [0.; N];
        let mut nis = 0.;
        for k in 0..D {
            let mut ph = [0.; N];
            let mut innovation = residual[k];
            for (j, &a) in h[k].iter().enumerate() {
                if a == 0. {
                    continue;
                }
                innovation -= a * dx[j];
                for i in 0..N {
                    ph[i] += p[i][j] * a;
                }
            }
            let variance =
                sigma[k] * sigma[k] + h[k].iter().zip(ph).map(|(a, b)| a * b).sum::<f32>();
            if !variance.is_finite() || variance <= 0. {
                return false;
            }
            nis += innovation * innovation / variance;
            if !nis.is_finite() || nis > gate {
                return false;
            }
            let gain = ph.map(|a| a / variance);
            for i in 0..N {
                dx[i] += gain[i] * innovation;
                for j in 0..=i {
                    // Scalar Joseph update, explicitly mirrored to preserve symmetry.
                    p[i][j] =
                        p[i][j] - gain[i] * ph[j] - ph[i] * gain[j] + gain[i] * variance * gain[j];
                    p[j][i] = p[i][j];
                }
            }
        }
        let theta = vector(&dx, 6);
        self.p = add(self.p, vector(&dx, 0));
        self.v = add(self.v, vector(&dx, 3));
        self.q = self.q.compose(Q::exp(theta));
        self.bg = add(self.bg, vector(&dx, 9));
        self.ba = add(self.ba, vector(&dx, 12));
        let mut reset = identity();
        for (i, row) in skew(theta).iter().enumerate() {
            for j in 0..3 {
                reset[6 + i][6 + j] -= 0.5 * row[j];
            }
        }
        transform(&mut p, &reset);
        self.cov = p;
        true
    }
    fn correct(&mut self, x: Sample, arm: V) {
        if let Some(fix) = x.fix {
            let mut h = [[0.; N]; 6];
            let mut residual = fix;
            for i in 0..6 {
                h[i][i] = 1.;
                residual[i] -= if i < 3 { self.p[i] } else { self.v[i - 3] };
            }
            if arm != Z {
                self.antenna(x.omega, arm, &mut residual, &mut h);
            }
            if self.update(h, residual, GNSS_SIGMA, GNSS_GATE) {
                self.last_fix = x.at;
            }
        }
        if let Some(m) = x.field {
            let predicted = product(transpose(self.q.matrix()), FIELD_ENU);
            let mut h = [[0.; N]; 3];
            for (i, row) in skew(predicted).iter().enumerate() {
                h[i][6..9].copy_from_slice(row);
            }
            if field_ok(m) && self.update(h, sub(m, predicted), [MAG_SIGMA; 3], MAG_GATE) {
                self.last_field = x.at;
            }
        }
    }
}

fn identity() -> Cov {
    let mut f = [[0.; N]; N];
    for (i, row) in f.iter_mut().enumerate() {
        row[i] = 1.;
    }
    f
}
// Sparse congruence P <- F P F^T, keeping all 15-by-15 cross terms.
fn transform(p: &mut Cov, f: &Cov) {
    let mut temp = [[0.; N]; N];
    for i in 0..N {
        for (k, &v) in f[i].iter().enumerate() {
            if v != 0. {
                for j in 0..N {
                    temp[i][j] += v * p[k][j];
                }
            }
        }
    }
    for i in 0..N {
        p[i][..=i].fill(0.);
        for (k, &v) in f[i].iter().enumerate() {
            if v != 0. {
                for j in 0..=i {
                    p[i][j] += temp[j][k] * v;
                }
            }
        }
        for j in 0..i {
            p[j][i] = p[i][j];
        }
    }
}

/// One posterior per IMU capture. An aid is usable only at its exact sample
/// in this profile. A late observation rewinds that sample, then propagates
/// to the newest IMU capture including the other accepted aids. Rejected
/// observations are discarded and can never refresh authority on replay.
#[derive(Clone, Copy, Default)]
struct Frame {
    sample: Sample,
    posterior: Option<State>,
}

/// Own-ship navigation at a capture time. Position in ENU metres, ground
/// velocity in m/s, yaw from east in radians. Variance summaries use the
/// larger horizontal axis in m² and (m/s)² respectively.
#[derive(Clone, Copy, Default, Debug)]
pub struct OwnMotion {
    pub at_ms: u64,
    pub x: f32,
    pub y: f32,
    pub vx: f32,
    pub vy: f32,
    pub yaw: f32,
    pub variance: f32,
    pub velocity_variance: f32,
}
impl Frame {
    fn motion(&self) -> Option<OwnMotion> {
        let s = self.posterior.as_ref()?;
        if self.sample.at.checked_sub(s.last_fix)? > crate::MAX_AGE[GNSS]
            || self.sample.at.checked_sub(s.last_field)? > crate::MAX_AGE[MAG]
        {
            return None;
        }
        let r = s.q.matrix();
        Some(OwnMotion {
            at_ms: self.sample.at,
            x: s.p[0],
            y: s.p[1],
            vx: s.v[0],
            vy: s.v[1],
            yaw: atan2f(r[1][0], r[0][0]),
            variance: s.cov[0][0].max(s.cov[1][1]),
            velocity_variance: s.cov[3][3].max(s.cov[4][4]),
        })
    }
}

// Retain compact samples only after they leave the correction window.
// 32 timestamps at the nominal 20 Hz span the full 1.5 s scan age.
#[derive(Default)]
pub(crate) struct Navigation {
    #[cfg(feature = "host")]
    pub(crate) replayed_propagations: u16,
    /// Installed forward/left/up metres from CG. Retained across alignment loss.
    pub(crate) fix_arm: V,
    history: [Frame; NAV_HISTORY],
    head: usize,
    len: usize,
    past: [OwnMotion; 32],
    past_head: usize,
    past_len: usize,
}
impl Navigation {
    pub(crate) fn motion_at(&self, at_ms: u64) -> Option<OwnMotion> {
        if self.stamp(IMU)?.checked_sub(at_ms)? > crate::MAX_AGE[crate::SCAN] {
            return None;
        }
        let current = (0..self.len)
            .rev()
            .filter_map(|i| self.history[self.slot(i)].motion());
        let older = (0..self.past_len).map(|i| self.past[(self.past_head + 31 - i) % 32]);
        let mut newer: Option<OwnMotion> = None;
        for a in current.chain(older) {
            if a.at_ms == at_ms {
                return Some(a);
            }
            if a.at_ms < at_ms {
                let b = newer?;
                let gap = b.at_ms - a.at_ms;
                if gap > NAV_MAX_IMU_GAP_MS {
                    return None;
                }
                let k = (at_ms - a.at_ms) as f32 / gap as f32;
                let blend = |x: f32, y: f32| x + k * (y - x);
                return Some(OwnMotion {
                    at_ms,
                    x: blend(a.x, b.x),
                    y: blend(a.y, b.y),
                    vx: blend(a.vx, b.vx),
                    vy: blend(a.vy, b.vy),
                    yaw: crate::angle(a.yaw + crate::angle(b.yaw - a.yaw) * k),
                    variance: a.variance.max(b.variance),
                    velocity_variance: a.velocity_variance.max(b.velocity_variance),
                });
            }
            newer = Some(a);
        }
        None
    }
    fn slot(&self, i: usize) -> usize {
        (self.head + i) % NAV_HISTORY
    }
    fn last(&self) -> Option<&State> {
        self.history[self.slot(self.len.checked_sub(1)?)]
            .posterior
            .as_ref()
    }
    pub(crate) fn stamp(&self, channel: usize) -> Option<u64> {
        let s = self.last()?;
        match channel {
            GNSS => Some(s.last_fix),
            MAG => Some(s.last_field),
            IMU => Some(self.history[self.slot(self.len - 1)].sample.at),
            _ => None,
        }
    }
    pub(crate) fn clear(&mut self, b: &mut Belief) {
        self.head = 0;
        self.len = 0;
        self.past_len = 0;
        self.past_head = 0;
        b.nav_valid = false;
        b.nav_at_ms = 0;
    }
    fn seed(&self, i: usize) -> Option<State> {
        let mut x = self.history[self.slot(i)].sample;
        x.fix?;
        // At launch or after a dropout, magnetic and GNSS cadence need not
        // coincide. Rotate an earlier body-field sample to the GNSS capture
        // using only observed rates. Retain the original magnetic timestamp.
        let k = (0..=i)
            .rev()
            .find(|&j| self.history[self.slot(j)].sample.field.is_some())?;
        let initial = self.history[self.slot(k)].sample;
        let mut m = initial.field?;
        for j in k + 1..=i {
            let a = self.history[self.slot(j - 1)].sample;
            let b = self.history[self.slot(j)].sample;
            let dt = (b.at - a.at) as f32 * 0.001;
            m = product(Q::exp(scale(add(a.omega, b.omega), -0.5 * dt)).matrix(), m);
        }
        x.field = Some(m);
        let mut state = State::seed(x, self.fix_arm)?;
        state.last_field = initial.at;
        Some(state)
    }
    fn replay(&mut self, first: usize, b: &mut Belief, _aid: bool) {
        for i in first..self.len {
            let k = self.slot(i);
            let x = self.history[k].sample;
            let prev = if i == 0 {
                None
            } else {
                Some(&self.history[self.slot(i - 1)])
            };
            let state =
                if let Some((mut s, old)) = prev.and_then(|p| p.posterior.map(|s| (s, p.sample))) {
                    #[cfg(feature = "host")]
                    if _aid {
                        self.replayed_propagations = self.replayed_propagations.saturating_add(1);
                    }
                    s.propagate(old, x);
                    s.correct(x, self.fix_arm);
                    if x.fix.is_some() && s.last_fix != x.at {
                        self.history[k].sample.fix = None;
                        b.gnss_rejected = b.gnss_rejected.saturating_add(1);
                    }
                    if x.field.is_some() && s.last_field != x.at {
                        self.history[k].sample.field = None;
                        b.mag_rejected = b.mag_rejected.saturating_add(1);
                    }
                    Some(s)
                } else {
                    self.seed(i)
                };
            if state.is_some_and(|s| !s.healthy()) {
                self.clear(b);
                return;
            }
            self.history[k].posterior = state;
        }
    }
    /// The returned acceleration is CG vertical, only for a new inertial
    /// sample. GNSS and magnetic replay cannot advance heave time twice.
    pub(crate) fn receive(&mut self, p: Packet, b: &mut Belief) -> Option<f32> {
        let channel = p.channel as usize;
        let t = p.capture;
        let first = if channel == IMU {
            if self.len > 0
                && t - self.history[self.slot(self.len - 1)].sample.at > NAV_MAX_IMU_GAP_MS
            {
                self.clear(b);
            }
            if self.len == NAV_HISTORY {
                if let Some(m) = self.history[self.head].motion() {
                    self.past[self.past_head] = m;
                    self.past_head = (self.past_head + 1) % self.past.len();
                    self.past_len = (self.past_len + 1).min(self.past.len());
                }
                self.head = self.slot(1);
                self.len -= 1;
            }
            let k = self.slot(self.len);
            self.history[k] = Frame {
                sample: Sample {
                    at: t,
                    omega: vector(&p.data, 0),
                    force: vector(&p.data, 3),
                    ..Sample::default()
                },
                posterior: None,
            };
            self.len += 1;
            self.len - 1
        } else {
            // Keep the oldest posterior as a replay anchor after wraparound.
            let index = (0..self.len).find(|&i| self.history[self.slot(i)].sample.at == t);
            let Some(i) =
                index.filter(|&i| i > 0 || self.history[self.slot(i)].posterior.is_none())
            else {
                let n = if channel == MAG {
                    &mut b.mag_rejected
                } else {
                    &mut b.gnss_rejected
                };
                *n = n.saturating_add(1);
                return None;
            };
            let k = self.slot(i);
            let z = p.data;
            if channel == GNSS {
                self.history[k].sample.fix = Some([z[0], z[1], z[4], z[2], z[3], z[5]]);
            } else {
                let field = vector(&z, 0);
                if !field_ok(field) {
                    b.mag_rejected = b.mag_rejected.saturating_add(1);
                    return None;
                }
                self.history[k].sample.field = Some(field);
            }
            i
        };
        self.replay(first, b, channel != IMU);
        let s = self.last()?;
        let x = self.history[self.slot(self.len - 1)].sample;
        b.nav_at_ms = x.at;
        b.nav_valid = true;
        [b.x, b.y, b.z] = s.p;
        [b.vx, b.vy, b.vz] = s.v;
        b.gyro_bias = s.bg;
        b.accel_bias = s.ba;
        b.q_body_to_enu = [s.q.0, s.q.1[0], s.q.1[1], s.q.1[2]];
        b.body_rate = sub(x.omega, s.bg);
        b.nav_variance = core::array::from_fn(|i| s.cov[i][i]);
        b.variance = s.cov[0][0].max(s.cov[1][1]);
        let m = s.q.matrix();
        b.roll = atan2f(m[2][1], m[2][2]);
        b.pitch = asinf((-m[2][0]).clamp(-1., 1.));
        b.yaw = atan2f(m[1][0], m[0][0]);
        // ZYX Euler heading rate. The attitude guard inhibits well before
        // the pitch singularity. Avoid an unbounded diagnostic there too.
        let [_, q, r] = b.body_rate;
        b.rate = (sinf(b.roll) * q + cosf(b.roll) * r) / cosf(b.pitch).max(0.1);
        if channel != IMU || self.len < 2 {
            return None;
        }
        let prev = self.history[self.slot(self.len - 2)].sample;
        let alpha = scale(sub(x.omega, prev.omega), 1000. / (x.at - prev.at) as f32);
        Some(dot(m[2], s.specific(x, alpha)) - GRAVITY)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Full factorization is an independent numerical regression check. The
    // MCU uses covariance symmetry, finite state and variance bounds instead.
    fn positive(p: &Cov) {
        let mut lower = [[0f64; N]; N];
        for i in 0..N {
            for j in 0..=i {
                assert_eq!(p[i][j], p[j][i]);
                let mut residual = f64::from(p[i][j]);
                for k in 0..j {
                    residual -= lower[i][k] * lower[j][k];
                }
                if i == j {
                    assert!(residual > 0. && residual.is_finite());
                    lower[i][j] = libm::sqrt(residual);
                } else {
                    lower[i][j] = residual / lower[j][j];
                }
            }
        }
    }

    #[test]
    fn covariance_stays_positive_and_cross_terms_survive_repeated_updates() {
        let mut x = Sample {
            force: [0., 0., GRAVITY],
            field: Some(FIELD_ENU),
            fix: Some([0.; 6]),
            ..Sample::default()
        };
        let mut s = State::seed(x, Z).unwrap();
        for i in 1..=1200 {
            let previous = x;
            x.at = i * 50;
            x.fix = (i % 10 == 0).then_some([0.; 6]);
            x.field = (i % 4 == 0).then_some(FIELD_ENU);
            s.propagate(previous, x);
            s.correct(x, Z);
            assert!(s.healthy());
            positive(&s.cov);
        }
        assert_ne!(s.cov[0][3], 0.);
        assert_ne!(s.cov[3][7], 0.);
        assert_ne!(s.cov[8][11], 0.);
        assert_ne!(s.cov[5][14], 0.);
        assert!(s.cov[8][8] < 0.25);
        assert!(s.cov[14][14] < 0.0025);
    }

    #[test]
    fn nonfinite_posterior_forces_realignment() {
        let mut nav = Navigation::default();
        let mut b = Belief::default();
        let mut p = Packet {
            version: 2,
            channel: IMU as u8,
            valid: 1,
            ..Packet::default()
        };
        p.data[5] = GRAVITY;
        nav.receive(p, &mut b);
        let mut mag = Packet {
            channel: MAG as u8,
            ..Packet::default()
        };
        mag.data[..3].copy_from_slice(&FIELD_ENU);
        nav.receive(mag, &mut b);
        nav.receive(
            Packet {
                channel: GNSS as u8,
                ..Packet::default()
            },
            &mut b,
        );
        assert!(b.nav_valid);
        nav.history[0].posterior.as_mut().unwrap().cov[0][0] = f32::NAN;
        nav.receive(Packet { capture: 50, ..p }, &mut b);
        assert!(!b.nav_valid);
        assert!(nav.stamp(GNSS).is_none() && nav.stamp(MAG).is_none());
    }
}
