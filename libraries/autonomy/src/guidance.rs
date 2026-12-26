//! Receding two-leg search and conventional line tracking. All angles from east,
//! positive towards north. Policies may propose headings, never actuator authority.
use crate::{angle, unit, Belief, Packet};
use libm::{atan2f, cosf, hypotf, sinf};
pub const CLOSE: f32 = 0.98;
pub const UPWIND_CLOSE: f32 = 0.77;
#[derive(Copy, Clone)]
pub struct Intent {
    pub end: f32,
    pub corridor: f32,
    pub limit: f32,
    pub reserve: f32,
}
pub type Planner = fn(&Belief, &Intent, f32) -> Option<f32>;

/// A short release interval for route computation only. The shared
/// supervisor, contact updates and inner loop still run at every grant.
#[derive(Default)]
pub(crate) struct CourseMemory {
    last: Option<(u64, f32, f32)>,
}
impl CourseMemory {
    pub(crate) fn record(&mut self, b: &Belief, now: u64, valid: bool) {
        self.last = valid.then_some((now, b.wind_from, b.y));
    }
    pub(crate) fn reusable(&self, b: &Belief, g: &Intent, target: f32, now: u64) -> bool {
        use crate::energy::*;
        let Some((t, wind, y)) = self.last else {
            return false;
        };
        now.checked_sub(t)
            .is_some_and(|age| age > 0 && age < PLAN_MS)
            && g.end - b.x > PLAN_LOOKAHEAD
            && g.corridor - b.y.abs() > PLAN_MARGIN
            && (b.y - y).abs() < PLAN_LATERAL
            && separation(b.wind_from, wind) < PLAN_WIND
            && separation(target, b.wind_from) > CLOSE + PLAN_WIND
            && b.wind_from.abs() > 1.15 + PLAN_WIND
            && settled(b, target)
    }
}

#[test]
fn route_reuse_requires_bounded_age_motion_and_wind() {
    let mut memory = CourseMemory::default();
    let b = Belief {
        wind_from: 1.6,
        apparent: 1.6,
        apparent_speed_mps: 3.,
        ..Belief::default()
    };
    let g = Intent {
        corridor: 5.,
        end: 55.,
        limit: 6.,
        reserve: 1.,
    };
    memory.record(&b, 200, true);
    assert!(memory.reusable(&b, &g, 0., 600));
    assert!(crate::energy::separation(3.14, -3.14) < 0.004);
    assert!(crate::energy::separation(f32::NAN, 0.).is_nan());
    for now in [199, 200, 700] {
        assert!(!memory.reusable(&b, &g, 0., now));
    }
    for changed in [
        Belief { y: 0.18, ..b },
        Belief {
            wind_from: 1.65,
            ..b
        },
        Belief { x: 39., ..b },
        Belief {
            apparent_speed_mps: 0.49,
            ..b
        },
        Belief { rate: 0.22, ..b },
    ] {
        assert!(!memory.reusable(&changed, &g, 0., 300));
    }
    memory.record(&b, 300, false);
    assert!(!memory.reusable(&b, &g, 0., 400));
}

pub fn line(b: &Belief, g: &Intent, side: f32) -> Option<f32> {
    let aim = atan2f(-b.y, (g.end - b.x).clamp(2., 16.));
    if angle(aim - b.wind_from).abs() >= CLOSE {
        return Some(aim);
    }
    let tack = if b.y.abs() > g.corridor || b.y.abs() > 0.8 * (g.end - b.x).max(3.) {
        -b.y.signum()
    } else {
        side
    };
    Some(angle(b.wind_from + CLOSE * tack))
}

/// Point higher and leave a margin for the distance the boat carries
/// sideways during the turn. Keep the approach inside the science strip.
pub fn upwind(b: &Belief, g: &Intent, side: f32) -> Option<f32> {
    beat(b, g, side, UPWIND_CLOSE)
}
/// Approach the recovery point from either side of its perpendicular.
/// Trade a little pointing angle for steerage before the last turn.
pub(crate) fn home(b: &Belief, g: &Intent, side: f32) -> Option<f32> {
    if b.wind_from.abs() > 1.15 {
        return line(b, g, side);
    }
    let dx = g.end - b.x;
    let aim = atan2f(-b.y, dx);
    if angle(aim - b.wind_from).abs() >= UPWIND_CLOSE {
        return Some(aim);
    }
    let limit = (g.corridor - 3.).min((0.5 * dx).max(3.));
    let leg = if b.y.abs() > limit {
        -b.y.signum()
    } else {
        side
    };
    Some(angle(b.wind_from + 0.86 * leg))
}
/// The regional leg remains fixed after a missed approach. Preserve the
/// signed along-track distance so that crossing the endpoint perpendicular
/// can produce a reciprocal rather than another up-track command.
pub(crate) fn recover(b: &Belief, g: &Intent, side: f32) -> Option<f32> {
    let dx = g.end - b.x;
    let aim = atan2f(-b.y, dx);
    if angle(aim - b.wind_from).abs() >= UPWIND_CLOSE {
        Some(aim)
    } else if b.wind_from.abs() <= 1.15 {
        home(b, g, side)
    } else {
        // An overshoot downwind can make the target itself upwind. Select
        // the sailable side nearest the signed bearing without pointing in irons.
        let z = angle(aim - b.wind_from);
        let tack = if z.abs() > 0.14 { z.signum() } else { side };
        Some(angle(b.wind_from + 0.86 * tack))
    }
}

/// The estimator consumes the displaced fix. Bound its projected lever for
/// any roll, pitch or heading. Do not also subtract a rotated lever.
pub(crate) fn home_allowance([x, y, z]: [f32; 3], datum_m: f32) -> f32 {
    if ![x, y, z, datum_m].iter().all(|v| v.is_finite()) || datum_m < 0. {
        return f32::NAN;
    }
    hypotf(hypotf(x, y), z) + datum_m
}

#[test]
fn arrival_surveys_and_heading_changes() {
    let r = home_allowance([0.18, -0.04, 0.2], 0.);
    for a in [[-0.18, 0.04, 0.2], [0.04, 0.18, 0.2], [0.2, -0.04, -0.18]] {
        assert!((home_allowance(a, 0.) - r).abs() < 1e-6);
    }
    let mut b = Belief {
        x: 2.7,
        y: 0.,
        nav_valid: true,
        nav_variance: [0.005; 15],
        ..Default::default()
    };
    assert!(confirmed_home(&b, 0, 3.));
    assert!(!confirmed_home(&b, 0, 3. - r));
    b.x = 2.45;
    assert!(confirmed_home(&b, 0, 3. - r));
    assert!(!confirmed_home(
        &b,
        0,
        3. - home_allowance([0.18, -0.04, 0.2], 0.2)
    ));
    for bad in [
        home_allowance([f32::INFINITY, 0., 0.], 0.),
        home_allowance([0.; 3], -0.1),
    ] {
        assert!(!confirmed_home(&b, 0, 3. - bad));
    }
}

/// Horizontal RMS radius with a conservative sum for unknown position and
/// velocity correlation during extrapolation. Two radii are a design screen,
/// not a calibrated GNSS integrity bound. Missing covariance cannot certify
/// the final home circle. Position estimates have already been time-aligned.
pub(crate) fn confirmed_home(b: &Belief, now: u64, radius: f32) -> bool {
    let v = b.nav_variance;
    if !b.nav_valid
        || now < b.nav_at_ms
        || ![v[0], v[1], v[3], v[4]]
            .iter()
            .all(|x| x.is_finite() && *x > 0.)
    {
        return false;
    }
    let age = (now - b.nav_at_ms) as f32 / 1000.;
    let rms = libm::sqrtf(v[0] + v[1]) + age * libm::sqrtf(v[3] + v[4]);
    hypotf(b.x, b.y) + 2. * rms <= radius
}

#[test]
fn regional_recovery_uses_signed_range_and_covariance() {
    let g = Intent {
        end: 20.,
        corridor: 15.,
        limit: 150.,
        reserve: 70.,
    };
    let mut b = Belief {
        x: 24.,
        y: 1.,
        nav_valid: true,
        ..Default::default()
    };
    for wind in [0., 1.8, -2.9] {
        b.wind_from = wind;
        let h = recover(&b, &g, 1.).unwrap();
        assert!(cosf(h) < 0.);
        assert!(angle(h - wind).abs() >= UPWIND_CLOSE);
    }
    b.x = 2.;
    b.y = 0.;
    assert!(!confirmed_home(&b, 0, 3.));
    b.nav_variance = [0.04; 15];
    assert!(confirmed_home(&b, 50, 3.));
    b.x = 2.7;
    assert!(!confirmed_home(&b, 50, 3.));
    b.x = 1.;
    b.nav_variance[4] = f32::NAN;
    assert!(!confirmed_home(&b, 0, 3.));
}

/// After a diversion build a small speed margin for further tacks. Point
/// higher again as steerage falls. Only the upwind approach changes.
pub(crate) fn returning(b: &Belief, g: &Intent, side: f32) -> Option<f32> {
    let close = UPWIND_CLOSE + ((hypotf(b.vx, b.vy) - 0.45) * 0.8).clamp(0., 0.10);
    beat(b, g, side, close)
}
fn beat(b: &Belief, g: &Intent, side: f32, close: f32) -> Option<f32> {
    // Preserve the existing approach for reaches and running downwind.
    if b.wind_from.abs() > 1.15 {
        return line(b, g, side);
    }
    let dx = g.end - b.x;
    let aim = atan2f(-b.y, dx.clamp(2., 16.));
    if angle(aim - b.wind_from).abs() >= close && !(2.0..=14.).contains(&dx) {
        return Some(aim);
    }
    let limit = (g.corridor - 0.8).max(2.).min((1.7 * dx).max(6.));
    let leg = if b.y.abs() > limit {
        -b.y.signum()
    } else {
        side
    };
    Some(angle(b.wind_from + close * leg))
}

/// Enumerate sail-able heading pairs under three persistent wind errors.
/// Seconds, metres. Nominal speed proxy and switching loss are study hypotheses.
/// No solve loop or allocation. A rejected plan hands control back to line().
pub fn ensemble(b: &Belief, g: &Intent, side: f32) -> Option<f32> {
    let base = line(b, g, side)?;
    let choices = [
        base,
        b.wind_from + CLOSE,
        b.wind_from - CLOSE,
        b.wind_from + 1.24,
        b.wind_from - 1.24,
    ];
    let mut best = None;
    let mut cost = f32::INFINITY;
    for h in choices {
        for next in choices {
            let mut total = 0.;
            let mut worst = 0f32;
            let mut feasible = true;
            for e in [-0.22f32, 0., 0.22] {
                let (mut x, mut y, mut prev) = (b.x, b.y, b.yaw);
                for cmd in [h, next] {
                    let w = angle(cmd - b.wind_from - e).abs();
                    let speed = (1.25 * (w - 0.5)).clamp(0.05, 0.83);
                    let loss = if angle(cmd - prev).abs() > 1.45 {
                        5.
                    } else {
                        0.
                    };
                    let (dx, dy) = unit(cmd);
                    x += dx * speed * (14. - loss);
                    y += dy * speed * (14. - loss);
                    if y.abs() > 1.6 * g.corridor {
                        feasible = false;
                    }
                    prev = cmd;
                }
                let d = hypotf(g.end - x, y) + 0.14 * y.abs();
                total += d;
                worst = worst.max(d);
            }
            let score = total / 3. + 0.35 * worst + 0.55 * angle(h - b.yaw).abs();
            if feasible && score < cost {
                best = Some(angle(h));
                cost = score;
            }
        }
    }
    best
}

/// Closest approach of observed relative motion, including transport age.
/// Pass behind crossing traffic. An ambiguous head-on encounter turns starboard.
/// Outputs a temporary course, never accepts a simulator collision label.
pub fn avoid(scan: Packet, now: u64, b: &Belief) -> Option<f32> {
    let dt = (now - scan.capture) as f32 * 0.001;
    let mut answer = None;
    let mut first = f32::INFINITY;
    for v in scan.data.chunks_exact(4).take(scan.count as usize) {
        let (dx, dy) = unit(v[1]);
        let (x, y) = (dx * v[0] + dt * v[2], dy * v[0] + dt * v[3]);
        let closing = -(x * v[2] + y * v[3]);
        let t = (closing / (v[2] * v[2] + v[3] * v[3]).max(0.001)).clamp(0., 28.);
        let d = hypotf(x + t * v[2], y + t * v[3]);
        if d < 8. && (closing > 0. || hypotf(x, y) < 5.) && t < first {
            first = t;
            let cross = (v[3] + b.vy) * cosf(b.yaw) - (v[2] + b.vx) * sinf(b.yaw);
            let sign = if cross < -0.1 { 1. } else { -1. };
            answer = Some(angle(b.yaw + 0.86 * sign));
        }
    }
    answer
}

/// Candidate headings on the eastbound NR-01 reach, after the common
/// collision trigger. One observed report only. Keep the ordinary hold,
/// projected boundary, maneuver and actuator guards outside the experiment.
#[cfg(all(feature = "encounter-trial", feature = "host"))]
pub(crate) fn passing_trial(scan: Packet, now: u64, b: &Belief, h: f32) -> f32 {
    if b.wind_from.abs() <= 1.15 {
        // If already bearing away, turn farther onto a broad reach to
        // reduce sustained cross-stream speed without changing tack.
        let side = angle(h - b.yaw).signum();
        let entry = angle(b.yaw - b.wind_from) * side;
        let requested = angle(h - b.wind_from) * side;
        if entry > 0.45 && requested > entry && requested < 2.42 {
            return angle(b.wind_from + 2.42 * side);
        }
    } else if b.yaw.abs() < 0.55 {
        // Avoid reversing back through a slow contact as the line follower
        // resumes. Propagate its reported range and bearing through latency.
        let [r, a, u, v, ..] = scan.data;
        let dt = (now - scan.capture) as f32 * 0.001;
        let x = r * cosf(a) + dt * u;
        let y = r * sinf(a) + dt * v;
        if x > 0. && hypotf(u + b.vx, v + b.vy) < 0.45 && y.abs() > 4.5 {
            return -0.35 * y.signum();
        }
    }
    h
}

#[cfg(all(test, feature = "encounter-trial", feature = "host"))]
#[test]
fn passing_headings_follow_estimates_on_both_sides() {
    for s in [-1., 1.] {
        let mut b = Belief {
            yaw: s,
            ..Belief::default()
        };
        let mut scan = Packet {
            count: 1,
            ..Packet::default()
        };
        assert_eq!(passing_trial(scan, 500, &b, s * 1.86), s * 2.42);
        assert_eq!(passing_trial(scan, 500, &b, 0.14 * s), 0.14 * s);
        b.yaw = 0.;
        b.wind_from = 1.6;
        b.vx = 0.8;
        scan.data[..4].copy_from_slice(&[10., 0.8 * s, -0.8, 0.]);
        assert_eq!(passing_trial(scan, 500, &b, s), -0.35 * s);
        scan.data[3] = -s;
        assert_eq!(passing_trial(scan, 500, &b, s), s);
        // Drift through the abeam plane during observation transport.
        scan.data[..4].copy_from_slice(&[6., 1.55 * s, -0.8, 0.]);
        assert_eq!(passing_trial(scan, 500, &b, s), s);
    }
}

#[derive(Default)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Tactics {
    pub settle_tack: bool,
    pub target: f32,
    pub side: f32,
    pub started: Option<u64>,
    pub jibe: bool,
    pub tacks: u32,
    pub jibes: u32,
    pub fallback: u32,
}
pub(crate) const TURN_MS: u64 = 18_000;
impl Tactics {
    pub fn guide(
        &mut self,
        b: &Belief,
        g: &Intent,
        planner: impl FnOnce(&Belief, &Intent, f32) -> Option<f32>,
        now: u64,
    ) -> bool {
        self.guide_with_limit(b, g, planner, now, TURN_MS)
    }

    pub(crate) fn guide_with_limit(
        &mut self,
        b: &Belief,
        g: &Intent,
        planner: impl FnOnce(&Belief, &Intent, f32) -> Option<f32>,
        now: u64,
        limit_ms: u64,
    ) -> bool {
        if self.side == 0. {
            self.side = angle(b.yaw - b.wind_from).signum();
        }
        if let Some(t) = self.started {
            if now.checked_sub(t).is_none_or(|age| age > limit_ms) {
                return false;
            }
            // Crossing the requested heading while sliding backwards
            // cannot complete an upwind turn, including during extra time.
            let forward = b.vx * cosf(b.yaw) + b.vy * sinf(b.yaw);
            if angle(self.target - b.yaw).abs() < 0.23
                && (!self.settle_tack || self.jibe || (b.rate.abs() < 0.36 && forward > 0.15))
            {
                self.started = None;
                if self.jibe {
                    self.jibes += 1;
                } else {
                    self.tacks += 1;
                }
            }
            return true;
        }
        let Some(h) = planner(b, g, self.side)
            .filter(|h| h.is_finite() && h.abs() <= 3.15)
            .or_else(|| {
                self.fallback += 1;
                line(b, g, self.side)
            })
        else {
            return false;
        };
        let a = angle(b.yaw - b.wind_from);
        let z = angle(h - b.wind_from);
        if a * z < 0. && angle(h - b.yaw).abs() > 0.45 {
            if hypotf(b.vx, b.vy) < 0.24 && self.target != 0. {
                return true;
            }
            self.jibe = (a.abs() + z.abs()) > core::f32::consts::PI;
            self.started = Some(now);
        }
        self.target = h;
        self.side = z.signum();
        true
    }
}

/// Reversible crescent on a shaft indexed athwartships. The measured angle
/// and command are encoder radians about that neutral, not hull headings.
/// A decision uses only the observed apparent FROM direction, yaw rate, encoder and roll.
#[derive(Default)]
pub struct Crescent {
    bearing: Option<f32>,
    side: f32,
}
impl Crescent {
    pub fn trim(&mut self, b: &Belief) -> f32 {
        self.schedule(b, 0.45)
    }
    /// Bounded additional yaw lead for a slower loaded shaft. A full
    /// open-loop sweep at the start of a tack stalls the boat too early.
    pub fn timed(&mut self, b: &Belief, rate: f32) -> f32 {
        self.schedule(b, 0.48 + (0.55 / rate - 0.65).clamp(0., 0.35) * 0.22)
    }
    fn schedule(&mut self, b: &Belief, lead: f32) -> f32 {
        use core::f32::consts::{FRAC_PI_2, PI};
        // A circular low pass must not treat the stern wrap as a tack.
        let a = self.bearing.map_or(b.apparent, |last| {
            angle(last + 0.45 * angle(b.apparent - last))
        });
        self.bearing = Some(a);
        // Lead the filter, transport and servo lag using the measured yaw
        // rate. During a bow crossing feed the shaft continuously through
        // neutral instead of commanding the old stop until the wind flips.
        let a = angle(a - lead * b.rate.clamp(-1.2, 1.2));
        // Hold the previous end in bow noise. At startup choose the closer
        // physical stop in the dead band. Do not consult the planned tack.
        if a.abs() > 0.15 {
            self.side = a.signum();
        } else if self.side == 0. {
            self.side = if b.sail > 0. { -1. } else { 1. };
        }
        let unloading = (-b.rate * self.side - 0.12).clamp(0., 0.25) * 0.7;
        let incidence = if b.roll.abs() > 0.38 {
            0.0
        } else {
            0.115 - unloading
        };
        let from_side = (a * self.side).max(0.);
        // Physical angles are a-alpha and pi+a+alpha on opposite tacks.
        // Near dead downwind ease to the same broadside attitude on both
        // sides so the stern transition never calls for a full stop sweep.
        let ease = ((PI - from_side) / (PI - 2.1)).clamp(0., 1.);
        let demand = self.side * ((from_side - incidence).max(0.) - FRAC_PI_2) * ease;
        if b.rate.abs() > 0.18 && a.abs() < 0.75 {
            (-3.4 * a).clamp(-demand.abs(), demand.abs())
        } else {
            demand
        }
    }
}

/// Positive rudder demand gives positive yaw under forward flow. Use a
/// bounded chord, retaining the current broadside side during a jibe.
pub fn track(b: &Belief, h: f32, turn: bool, jibe: bool) -> (f32, f32) {
    let a = angle(b.apparent);
    let attack: f32 = if b.roll.abs() > 0.38 || turn && jibe {
        0.05
    } else {
        0.25
    };
    let desired = if a.abs() > 2.4 {
        b.sail.signum() * 1.57
    } else {
        a - a.signum() * attack.min(a.abs())
    };
    let sail = desired;
    let k = if turn { 1.4 } else { 0.95 };
    let rudder = k * angle(h - b.yaw) - 0.63 * b.rate;
    (sail.clamp(-1.57, 1.57), rudder.clamp(-0.52, 0.52))
}

/// Higher yaw damping arrests a tack while the wing slews. The small
/// apparent-wind term offsets steady helm. Both trim arms use this law.
/// The transverse installation replaces the longitudinal sail proposal.
pub fn crescent_track(b: &Belief, h: f32, turn: bool, jibe: bool) -> (f32, f32) {
    let sail = track(b, h, turn, jibe).0;
    let rudder = 1.1 * angle(h - b.yaw) - 1.13 * b.rate + 0.07 * sinf(b.apparent);
    (sail, rudder)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn missed_goal_and_missed_tack() {
        let g = Intent {
            end: 55.,
            corridor: 12.,
            limit: 78.,
            reserve: 1.,
        };
        let b = Belief {
            x: 61.,
            y: 1.,
            vx: 0.5,
            ..Default::default()
        };
        assert!(cosf(home(&b, &g, 1.).unwrap()) < 0.);
        let mut t = Tactics {
            started: Some(100),
            target: 0.9,
            settle_tack: true,
            ..Default::default()
        };
        assert!(t.guide(&b, &g, home, 18100));
        assert!(!t.guide(&b, &g, home, 18200));
    }
    use core::f32::consts::FRAC_PI_2;

    #[test]
    fn mirrored_bearings_exchange_edges_and_hold_incidence() {
        for a in [0.76f32, 1.2, 1.92] {
            let mut commands = [0.; 2];
            for (i, bearing) in [a, -a].into_iter().enumerate() {
                let b = Belief {
                    apparent: bearing,
                    ..Belief::default()
                };
                let u = Crescent::default().trim(&b);
                commands[i] = u;
                let delta = bearing - (FRAC_PI_2 + u);
                assert_eq!(cosf(delta) > 0., i == 0);
                assert!((atan2f(sinf(delta), cosf(delta).abs()) - 0.115).abs() < 1e-5);
            }
            assert!((commands[0] + commands[1]).abs() < 1e-6);
        }
    }
    #[test]
    fn measured_turn_starts_exchange_before_bow_crossing() {
        for sign in [-1., 1.] {
            let mut wing = Crescent::default();
            let mut b = Belief {
                apparent: sign * 0.32,
                ..Belief::default()
            };
            let steady = wing.trim(&b);
            b.rate = sign * 0.6;
            let turning = wing.trim(&b);
            assert!(turning.abs() < steady.abs() / 2.);
            assert!(crescent_track(&b, b.yaw, true, false).1 * sign < 0.);
            b.apparent = -0.6 * sign;
            for _ in 0..10 {
                wing.trim(&b);
            }
            assert!(wing.trim(&b) * steady < 0.);
        }
    }
    #[test]
    fn bow_hysteresis_and_stern_wrap() {
        let mut wing = Crescent::default();
        let mut b = Belief {
            apparent: 0.5,
            ..Belief::default()
        };
        assert!(wing.trim(&b) < 0.);
        for a in [-0.05, 0.03, -0.08, 0.0, -0.14] {
            b.apparent = a;
            assert!(wing.trim(&b) < 0.);
        }
        b.apparent = -0.7;
        for _ in 0..10 {
            wing.trim(&b);
        }
        assert!(wing.trim(&b) > 0.);
        let mut wing = Crescent::default();
        for a in [3.12, -3.12, 3.10, -3.10] {
            b.apparent = a;
            assert!(wing.trim(&b).abs() < 0.08);
        }
    }
}
