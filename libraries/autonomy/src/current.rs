//! Conditional current inference from navigation and wind alone.
//!
//! A single heading cannot separate current from boat velocity. Project
//! velocity over ground onto the port normal to eliminate unknown surge,
//! and fit a locally constant ENU current plus one uncertain lateral-slip
//! coefficient over several headings. No authority or truth inputs here.
use crate::{unit, Belief};
use libm::{atan2f, hypotf, sinf, sqrtf};

const CAPACITY: usize = 64;
const MIN_SAMPLES: usize = 12;
const PERIOD: u64 = 500;
const WINDOW: u64 = CAPACITY as u64 * PERIOD;
const AGE: u64 = 150;
const GAP: u64 = 250;
const SPREAD: f32 = 0.10;
pub const MIN_CURRENT_SPEED: f32 = 0.25;
const WIND_MIN: f32 = 0.5;
const TURN: f32 = 0.20;
const SLIP: f32 = 0.06;
const SLIP_SIGMA: f32 = 0.12;
const FLOOR: f32 = 0.12;
const RESIDUAL: f32 = 0.20;
const BREAK: f32 = 0.45;
const SIGMA: f32 = 0.35;
const LEEWAY_SIGMA: f32 = 0.40;

#[cfg(feature = "host")]
pub fn current_profile() -> serde_json::Value {
    serde_json::json!({
        "maximumSamples":CAPACITY,"minimumSamples":MIN_SAMPLES,"samplePeriodMs":PERIOD,"windowMs":WINDOW,
        "maxAgeMs":AGE,"maxGapMs":GAP,"minimumSpread":SPREAD,"minimumSpeedMps":MIN_CURRENT_SPEED,
        "minimumWindMps":WIND_MIN,"turnLimitRadS":TURN,"slipPriorMps":SLIP,"slipSigmaMps":SLIP_SIGMA,
        "residualFloorMps":FLOOR,"residualLimitMps":RESIDUAL,"innovationLimitMps":BREAK,
        "sigmaLimitMps":SIGMA,"leewaySigmaLimitRad":LEEWAY_SIGMA
    })
}

/// Diagnostic only. Ages use inertial capture times in this boot epoch.
/// Positive leeway is to port. Sigma is a conditional error scale, not a bound.
#[derive(Clone, Copy, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Drift {
    pub at_ms: u64,
    pub through_ms: u64,
    pub fit_at_ms: u64,
    pub oldest_ms: u64,
    pub samples: u16,
    pub east_mps: f32,
    pub north_mps: f32,
    pub sigma_mps: f32,
    pub residual_mps: f32,
    pub leeway_rad: Option<f32>,
    pub leeway_sigma_rad: Option<f32>,
}

#[derive(Clone, Copy, Default)]
struct Sample {
    at: u64,
    east: f32,
    north: f32,
    wind: f32,
    lateral: f32,
    weight: f32,
}
#[derive(Clone, Copy)]
struct Fit {
    east: f32,
    north: f32,
    slip: f32,
    residual: f32,
    sigma: f32,
    oldest: u64,
    count: u16,
    at: u64,
}
impl Fit {
    fn error(self, x: Sample) -> f32 {
        x.lateral - self.east * x.east - self.north * x.north - self.slip * x.wind
    }
}

pub struct CurrentEstimator {
    data: [Sample; CAPACITY],
    next: usize,
    used: usize,
    last: Option<u64>,
    fit: Option<Fit>,
}
impl Default for CurrentEstimator {
    fn default() -> Self {
        Self {
            data: [Sample::default(); CAPACITY],
            next: 0,
            used: 0,
            last: None,
            fit: None,
        }
    }
}

impl CurrentEstimator {
    fn reset(&mut self) {
        self.used = 0;
        self.next = 0;
        self.fit = None;
        self.last = None;
    }
    fn solve(&self, at: u64) -> Option<Fit> {
        // For each sample, n·v_ground = n·current + k*wind + error.
        // The signed wind term is positive for nominal portward leeway.
        // Only the nuisance slope k has a prior. Require heading excitation
        // before eliminating it by a Schur complement.
        let valid = || self.data[..self.used].iter().filter(|s| at - s.at < WINDOW);
        let (mut xx, mut xy, mut yy) = (0., 0., 0.);
        let (mut xw, mut yw, mut ww) = (0., 0., 1. / (SLIP_SIGMA * SLIP_SIGMA));
        let (mut xd, mut yd, mut wd) = (0., 0., SLIP * ww);
        let (mut count, mut oldest) = (0u16, at);
        for s in valid() {
            count += 1;
            oldest = oldest.min(s.at);
            let x = s.weight * s.east;
            let y = s.weight * s.north;
            let w = s.weight * s.wind;
            xx += x * s.east;
            xy += x * s.north;
            yy += y * s.north;
            xw += x * s.wind;
            yw += y * s.wind;
            ww += w * s.wind;
            xd += x * s.lateral;
            yd += y * s.lateral;
            wd += w * s.lateral;
        }
        let total = xx + yy;
        if count < MIN_SAMPLES as u16
            || total <= 0.
            || 0.5 * (total - hypotf(xx - yy, 2. * xy)) < SPREAD * total
        {
            return None;
        }
        xx -= xw * xw / ww;
        xy -= xw * yw / ww;
        yy -= yw * yw / ww;
        xd -= xw * wd / ww;
        yd -= yw * wd / ww;
        let det = xx * yy - xy * xy;
        if det <= 0. {
            return None;
        }
        let east = (yy * xd - xy * yd) / det;
        let north = (xx * yd - xy * xd) / det;
        let slip = (wd - xw * east - yw * north) / ww;
        let mut fit = Fit {
            east,
            north,
            slip,
            oldest,
            count,
            at,
            residual: 0.,
            sigma: 0.,
        };
        let mut sq = 0.;
        for s in valid() {
            let r = fit.error(*s);
            sq += s.weight * r * r;
        }
        fit.residual = sqrtf(sq / total);
        // Trace of the marginal 2D covariance, inflated for residuals and
        // retained correlation between fixes. No observed current reference.
        let variance = (xx + yy) / det * (sq / (count - 3) as f32).max(1.);
        fit.sigma = sqrtf(variance + FLOOR * FLOOR * 0.25);
        (fit.residual <= RESIDUAL && fit.sigma <= SIGMA && east.is_finite() && north.is_finite())
            .then_some(fit)
    }

    /// Once per control grant. Invalid segments lose their history. Rapid
    /// turns yield no estimates but may connect steady segments on two tacks.
    pub fn observe(&mut self, b: &Belief, now: u64, wind_fresh: bool) -> Option<Drift> {
        let at = b.nav_at_ms;
        let speed = hypotf(b.vx, b.vy);
        let variance = [b.nav_variance[3], b.nav_variance[4], b.nav_variance[8]];
        if !b.nav_valid
            || !wind_fresh
            || now < at
            || now - at > AGE
            || ![b.yaw, b.rate, b.apparent, b.apparent_speed_mps, speed]
                .iter()
                .all(|v| v.is_finite())
            || variance.iter().any(|v| !v.is_finite() || *v < 0.)
            || b.apparent_speed_mps < WIND_MIN
        {
            self.reset();
            return None;
        }
        if self.last.is_some_and(|prev| at <= prev) {
            return None;
        }
        if self.last.is_some_and(|prev| at - prev > GAP) {
            self.reset();
        }
        self.last = Some(at);
        if speed < MIN_CURRENT_SPEED || b.rate.abs() > TURN {
            return None;
        }
        let (cos, sin) = unit(b.yaw);
        let projected =
            sin * sin * variance[0] + cos * cos * variance[1] + speed * speed * variance[2];
        let row = Sample {
            // WIND supplies apparent FROM in body axes. Portward loading
            // corresponds to negative apparent FROM, on either heading.
            at,
            east: -sin,
            north: cos,
            wind: -sinf(b.apparent),
            lateral: b.vy * cos - b.vx * sin,
            weight: 1. / (FLOOR * FLOOR + projected),
        };
        if self.fit.is_some_and(|fit| fit.error(row).abs() > BREAK) {
            self.reset();
            return None;
        }
        if self.used == 0 || at - self.data[(self.next + CAPACITY - 1) % CAPACITY].at >= PERIOD {
            self.data[self.next] = row;
            self.next = (self.next + 1) % CAPACITY;
            self.used = (self.used + 1).min(CAPACITY);
            self.fit = self.solve(at);
        }
        let fit = self.fit?;
        if at - fit.at >= PERIOD || at - fit.oldest >= WINDOW {
            return None;
        }
        let (u, v) = (b.vx - fit.east, b.vy - fit.north);
        let forward = u * cos + v * sin;
        if forward < MIN_CURRENT_SPEED {
            return None;
        }
        let angle_sigma = sqrtf(projected + fit.sigma * fit.sigma) / hypotf(u, v);
        let slip = atan2f(v * cos - u * sin, forward);
        let leeway_ok = angle_sigma <= LEEWAY_SIGMA;
        Some(Drift {
            at_ms: at,
            through_ms: at.saturating_add(AGE),
            fit_at_ms: fit.at,
            oldest_ms: fit.oldest,
            samples: fit.count,
            east_mps: fit.east,
            north_mps: fit.north,
            sigma_mps: fit.sigma,
            residual_mps: fit.residual,
            leeway_rad: leeway_ok.then_some(slip),
            leeway_sigma_rad: leeway_ok.then_some(angle_sigma),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample(t: u64, heading: f32, east: f32, north: f32) -> Belief {
        let (x, y) = unit(heading);
        let speed = 0.85 + 0.25 * sinf(t as f32 * 0.001);
        let apparent = if y < 0. { 1.1 } else { -1.1 };
        let port = -SLIP * sinf(apparent);
        Belief {
            nav_valid: true,
            nav_at_ms: t,
            yaw: heading,
            apparent,
            apparent_speed_mps: 3.,
            vx: east + speed * x - port * y,
            vy: north + speed * y + port * x,
            ..Belief::default()
        }
    }
    fn feed(est: &mut CurrentEstimator, start: u64, east: f32, north: f32) -> Drift {
        let mut last = None;
        for i in 0..100 {
            let t = start + i * 100;
            let heading = if i < 50 { -0.7 } else { 0.7 };
            last = est.observe(&sample(t, heading, east, north), t + 50, true);
            if i < 55 {
                assert!(last.is_none());
            }
        }
        last.unwrap()
    }
    #[test]
    fn conditional_current_and_held_out_heading() {
        let mut est = CurrentEstimator::default();
        let d = feed(&mut est, 0, 0.15, -0.11);
        assert!((d.east_mps - 0.15).abs() < 0.001 && (d.north_mps + 0.11).abs() < 0.001);
        assert!(d.sigma_mps > 0. && d.leeway_rad.unwrap() > 0.);
        let b = sample(9_950, -0.4, 0.15, -0.11);
        let next = est.observe(&b, 10_000, true).unwrap();
        assert_eq!(d.fit_at_ms, next.fit_at_ms);
        assert!(next.leeway_rad.unwrap() < 0. && next.leeway_sigma_rad.is_some());
        assert!(est.observe(&b, 10_100, true).is_none());
        let step = sample(10_100, -0.4, 0.15, 0.55);
        assert!(est.observe(&step, 10_150, true).is_none());
        let d = feed(&mut est, 10_200, 0.15, 0.55);
        assert!((d.north_mps - 0.55).abs() < 0.001);
        for t in (20_200..53_000).step_by(100) {
            let _ = est.observe(&sample(t, 0.7, 0.15, 0.55), t + 50, true);
        }
        assert!(est.fit.is_none());
    }
    #[test]
    fn straight_parked_calm_and_fast_turns_do_not_create_current() {
        for mode in 0..5 {
            let mut est = CurrentEstimator::default();
            for t in (0..60_000).step_by(100) {
                let yaw = if t % 10_000 < 5000 { -0.7 } else { 0.7 };
                let mut b = sample(t, yaw, 0.15, -0.11);
                match mode {
                    0 => b = sample(t, 0.6, 0.15, -0.11),
                    1 => b = sample(t, yaw * 0.15, 0.15, -0.11),
                    2 => {
                        b.vx = 0.1;
                        b.vy = 0.05;
                    }
                    3 => b.apparent_speed_mps = 0.49,
                    _ => b.rate = 0.3,
                }
                assert!(est.observe(&b, t + 50, true).is_none());
            }
        }
    }
    #[test]
    fn invalid_segments_and_timing_require_reacquisition() {
        for mode in 0..7 {
            let mut est = CurrentEstimator::default();
            feed(&mut est, 0, 0., 0.);
            let t = if mode == 0 { 10_200 } else { 10_000 };
            let mut b = sample(t, 0.7, 0., 0.);
            let mut now = t + 50;
            match mode {
                1 => b.nav_valid = false,
                2 => now = t + 151,
                3 => now = t - 1,
                4 => b.nav_variance[8] = f32::NAN,
                5 => b.apparent_speed_mps = 0.,
                _ => {}
            }
            assert!(est.observe(&b, now, mode != 6).is_none());
            assert!(est
                .observe(&sample(t + 200, -0.7, 0., 0.), t + 250, true)
                .is_none());
        }
    }
}
