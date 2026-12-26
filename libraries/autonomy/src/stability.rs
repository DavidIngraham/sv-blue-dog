//! Isolated SC-01 stability experiments. This host-only pilot can modify
//! requested angles within a grant and test bounded turn timing. It never writes observations,
//! mode, lease, chart decisions, power permissions or completion records.
mod moments;
use crate::{angle, sonic, unit, Belief, Output, Receiver, MAX_AGE, WIND};
use libm::{cosf, expf, hypotf, sinf};
pub use moments::{Appendages, MomentStudy, Prediction, Trace};
use serde::{Deserialize, Serialize};

#[derive(Default, Clone, Copy, Debug, Deserialize, Serialize, PartialEq)]
pub enum Source {
    #[default]
    Head,
    Reference,
    Diverse,
}
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Profile {
    pub step_ms: u64,
    pub horizon_ms: u64,
    pub release_limit_ms: u64,
    pub wind_noise_mps: f32,
    pub wind_bias_mps: f32,
    pub wind_loss: f32,
    pub load_noise_nm: f32,
    pub load_bias_nm: f32,
    pub auxiliary_w: f32,
    pub load_w: f32,
    pub roll_stiffness_nm: f32,
    pub roll_damping_nms: f32,
    pub uncertainty_mps2: f32,
}
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Trial {
    pub profile: Profile,
    pub source: Source,
    pub staged: bool,
    pub predictive: bool,
    pub balance: bool,
    /// Counterfactual interventions for paired simulator runs only.
    #[serde(default)]
    pub fully_wet: bool,
    #[serde(default)]
    pub instant: bool,
    #[serde(default)]
    pub power: Option<Budget>,
    #[serde(default)]
    pub reach: Option<Reach>,
    #[serde(default)]
    pub feather: Option<Feather>,
    #[serde(default)]
    pub yaw: Option<YawBudget>,
    #[serde(default)]
    pub antenna: bool,
    #[serde(default)]
    pub minimum_mps: Option<f32>,
    #[serde(default)]
    pub progress: Option<TurnPolicy>,
    #[serde(default)]
    pub assist: Option<Assist>,
}

/// Empirical helm response in rad/s² per radian at the reference speed.
/// Positive body Z is a turn to port, with forward-left-up body axes.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Assist {
    heading_rad: f32,
    steering_gain: f32,
    assist_weight: f32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    flow_lead_s: Option<f32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub moments: Option<MomentStudy>,
}

/// Forward acceleration measured along the latest heading, before accounting
/// for future rotation of that heading. Use successive navigation epochs only.
#[derive(Default)]
struct FlowHistory(Option<(u64, f32, f32)>);
impl FlowHistory {
    fn observe(&mut self, b: &Belief) -> Option<f32> {
        let sample = (b.nav_at_ms, b.vx, b.vy);
        if !b.nav_valid || !b.vx.is_finite() || !b.vy.is_finite() || !b.yaw.is_finite() {
            self.0 = None;
            return None;
        }
        if self.0.is_some_and(|(at, _, _)| b.nav_at_ms <= at) {
            self.0 = None;
            return None;
        }
        let (at, vx, vy) = self.0.replace(sample)?;
        let dt = b.nav_at_ms.checked_sub(at)?;
        if !(50..=150).contains(&dt) {
            return None;
        }
        let (c, s) = unit(b.yaw);
        Some(((b.vx - vx) * c + (b.vy - vy) * s) * 1000. / dt as f32)
    }
}

#[derive(Clone, Copy)]
struct FlowLead {
    decay_s: f32,
    residual: f32,
    forward: f32,
    lateral: f32,
    spread: f32,
}
impl FlowLead {
    /// Rotate the measured water velocity into the future heading, add only
    /// the decay integral of unmodelled deceleration. Surge already includes
    /// sail thrust and hull drag in both wind branches.
    fn speed(self, surge: f32, c: f32, s: f32, t: f32) -> f32 {
        let rotation = (c - 1.) * self.forward + s * self.lateral;
        let slowdown = self.decay_s * (1. - expf(-t / self.decay_s)) * self.residual;
        (surge + rotation + slowdown).clamp(-3., 4.)
    }
}

/// Worst shortfall in the unassisted command over both wind projections.
/// Moments are signed about the center of gravity, not absolute loads.
#[derive(Clone, Copy, Debug, Serialize)]
pub struct TurnDemand {
    pub time_s: f32,
    pub wet: f32,
    pub surge_mps: f32,
    pub required_nm: f32,
    pub rudder_nm: f32,
    pub gap_nm: f32,
    pub sail_nm: f32,
}

impl Assist {
    fn valid(self) -> bool {
        (0.1..=0.5).contains(&self.heading_rad)
            && (1.0..=10.).contains(&self.steering_gain)
            && (0.01..=5.).contains(&self.assist_weight)
            && self.moments.is_none_or(|m| {
                self.flow_lead_s.is_some()
                    && (m.apply || m.audit)
                    && (!m.turn_only || m.apply)
                    && (1.0..=8.).contains(&m.blade_slope)
            })
            && self.flow_lead_s.is_none_or(|t| (0.1..=1.).contains(&t))
    }

    /// Evaluate the deficit at a future shaft position. Use signed flow
    /// through zero so a backing helm can add to the requested wing moment.
    fn demand(
        self,
        rig: Rig,
        yaw: YawBudget,
        duration: f32,
        floor: f32,
        error: f32,
        rate: f32,
        rudder: f32,
        wet: f32,
        surge: f32,
        time_s: f32,
        local_nm: Option<f32>,
    ) -> Option<TurnDemand> {
        if error.abs() < self.heading_rad || rig.moment_ratio.abs() < 1e-4 {
            return None;
        }
        let effective = wet * Rig::steering(surge);
        let desired = (error / duration).clamp(-yaw.turn_rate_rad_s, yaw.turn_rate_rad_s);
        let required =
            rig.iz * (desired - rate).clamp(-yaw.turn_rate_rad_s, yaw.turn_rate_rad_s) / duration;
        let helm = local_nm.unwrap_or(rig.iz * self.steering_gain * effective * rudder);
        let gap = required - helm;
        // A full-speed helm may still be on the wrong flank at the end
        // of a reversal. Ignore short initial lag in good flow.
        if required * gap <= 0.
            || (effective >= Rig::steering(floor)
                && (self.flow_lead_s.is_some() || time_s < duration || helm * required > 0.))
        {
            return None;
        }
        Some(TurnDemand {
            time_s,
            wet,
            surge_mps: surge,
            required_nm: required,
            rudder_nm: helm,
            gap_nm: gap,
            sail_nm: 0.,
        })
    }

    /// Penalize missing signed yaw impulse in rate units. Saturation limits
    /// competition with roll protection. Excess assistance also costs.
    fn penalty(self, rig: Rig, duration: f32, gap: f32, sail: f32, rate_limit: f32) -> f32 {
        let miss = (gap - sail) * duration / rig.iz;
        self.assist_weight * miss.clamp(-2. * rate_limit, 2. * rate_limit).powi(2)
    }
}

/// Extra time is earned one observation window at a time, never by
/// restarting the maneuver. Only used in the matched fixed-wing experiment.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct TurnPolicy {
    normal_s: u64,
    limit_s: u64,
    window_s: u64,
    gain_rad: f32,
}
impl TurnPolicy {
    fn valid(self) -> bool {
        self.normal_s == crate::guidance::TURN_MS / 1000
            && self.limit_s > self.normal_s
            && self.limit_s <= 36
            && (1..=6).contains(&self.window_s)
            && (0.01..=1.).contains(&self.gain_rad)
    }
}

#[derive(Default)]
pub(crate) struct TurnProgress {
    start: Option<u64>,
    last: u64,
    reference: Option<f32>,
    until: u64,
}
impl TurnProgress {
    /// Report an inclusive limit relative to the original start. Losing the
    /// evidence chain in extra time cannot seed a new grace period.
    pub(crate) fn limit(
        &mut self,
        p: TurnPolicy,
        turn: &crate::guidance::Tactics,
        now: u64,
        yaw: f32,
        clear: bool,
    ) -> u64 {
        let normal = crate::guidance::TURN_MS;
        let Some(start) = turn.started else {
            *self = Self::default();
            return normal;
        };
        let error = angle(turn.target - yaw).abs();
        if !clear || !error.is_finite() || now < start {
            *self = Self::default();
            return normal;
        }
        if self.start != Some(start) || now.checked_sub(self.last) != Some(100) {
            *self = Self {
                start: Some(start),
                until: normal,
                ..Self::default()
            };
        }
        self.last = now;
        let age = now - start;
        let window = p.window_s * 1000;
        let cap = p.limit_s * 1000;
        // Compare equally spaced observations, first at 14.1 and 18.1 s
        // for a four-second window and the 100 ms SC-01 scheduler.
        if age == normal + 100 - window {
            self.reference = Some(error);
        }
        if age > self.until && age <= cap {
            if age != self.until + 100
                || !self.reference.is_some_and(|old| old - error >= p.gain_rad)
            {
                self.reference = None;
                return normal;
            }
            self.until = (self.until + window).min(cap);
            self.reference = Some(error);
        }
        self.until
    }
}

/// Positive work allowed from the sail about body Z over a held plan.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct YawBudget {
    pub work_limit_j: f32,
    pub turn_rate_rad_s: f32,
}
impl YawBudget {
    fn valid(self) -> bool {
        (0.001..=1.).contains(&self.work_limit_j) && (0.0..=1.).contains(&self.turn_rate_rad_s)
    }
    fn limit(self, iz: f32, error: f32, rate: f32, duration: f32) -> f32 {
        // Allow only the kinetic energy still needed to initiate a
        // commanded turn. An existing turn cannot earn repeated credit.
        let desired = (error.abs() / duration).min(self.turn_rate_rad_s);
        self.work_limit_j + 0.5 * iz * (desired * desired - rate * rate).max(0.)
    }
}

/// Output shaft parameters in seconds, radians and radians/second.
#[derive(Debug, Clone, Copy)]
pub struct Timing {
    pub position_s: f32,
    pub speed_s: f32,
    pub backlash: f32,
    pub hold: f32,
    pub rate: f32,
}

#[derive(Default, Clone, Copy)]
struct Encoders {
    last: Option<(u64, [f32; 2])>,
    velocity: [f32; 2],
}

impl Encoders {
    fn observe(&mut self, stamp: Option<u64>, angles: [f32; 2], timing: [Timing; 2]) {
        let Some(now) = stamp else {
            *self = Self::default();
            return;
        };
        if let Some((old, previous)) = self.last {
            if now == old {
                return;
            }
            self.velocity = match now.checked_sub(old) {
                Some(ms @ 30..=160) => core::array::from_fn(|i| {
                    let v = (angles[i] - previous[i]) * 1000. / ms as f32;
                    v.clamp(-timing[i].rate, timing[i].rate)
                }),
                _ => [0.; 2],
            };
        }
        self.last = Some((now, angles));
    }
}

#[derive(Clone, Copy)]
struct Shaft {
    angle: f32,
    speed: f32,
    gap: f32,
}
impl Shaft {
    fn new(angle: f32, speed: f32, goal: f32, p: Timing) -> Self {
        let reverse = speed * (goal - angle) < 0. && (goal - angle).abs() > p.hold;
        Self {
            angle,
            speed,
            gap: if reverse { p.backlash } else { 0. },
        }
    }
    /// Integrate the loaded speed response. Coast in the old direction
    /// before the new flank takes up the mechanical clearance.
    fn advance(&mut self, p: Timing, goal: f32, dt: f32, decay: f32) {
        let error = goal - self.angle;
        let request = if error.abs() <= p.hold {
            0.
        } else {
            (error / p.position_s).clamp(-p.rate, p.rate)
        };
        let initial = self.speed;
        self.speed = request + (initial - request) * decay;
        let mut travel = request * dt + (initial - self.speed) * p.speed_s;
        if travel * error > 0. && self.gap > 0. {
            let lost = travel.abs().min(self.gap);
            self.gap -= lost;
            travel -= travel.signum() * lost;
        }
        self.angle += travel;
    }
}

#[derive(Clone, Copy, Serialize)]
pub struct YawPlan {
    pub limit_j: f32,
    pub positive_j: f32,
    pub wing_reverse: bool,
    pub helm_reverse: bool,
    pub first_rad: [f32; 2],
    /// Worst deficit across both held trajectories, including the recovery ramp.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub deficit_mps: Option<f32>,
}
impl YawPlan {
    fn deficit(start: f32, target: f32, surge: f32, fraction: f32) -> f32 {
        // Already slow or backing: require improvement from the first
        // step, reaching the full steering floor by the horizon.
        let floor = target - (target - start).max(0.) * (1. - fraction);
        (floor - surge).max(0.)
    }
    fn rank(self) -> (f32, f32) {
        // Keep the yaw safeguard. Prefer any feasible speed path over
        // a shortfall. If none pass, compare recovery, roll and heading
        // together instead of trading the turn for arbitrarily small gains.
        (
            self.excess(),
            if self.deficit_mps.is_some_and(|v| v > 0.) {
                1.
            } else {
                0.
            },
        )
    }
    fn excess(self) -> f32 {
        (self.positive_j - self.limit_j).max(0.)
    }
    fn increment(moment: f32, rate: f32, next: f32, dt: f32) -> f32 {
        // Never cancel positive work against a later damping interval.
        0.5 * dt * ((moment * rate).max(0.) + (moment * next).max(0.))
    }
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Feather {
    pub pressure_speed_mps: f32,
    pub steerage_mps: f32,
}

impl Feather {
    fn valid(self) -> bool {
        (2.0..=15.).contains(&self.pressure_speed_mps) && (0.1..=1.5).contains(&self.steerage_mps)
    }

    /// Soft pressure limit, relaxed at low through-water speed. A symmetric
    /// pair seeds the search without prescribing the sign of side force.
    fn offset(self, speed: f32, surge: f32) -> f32 {
        let steerage = (surge / self.steerage_mps).clamp(0., 1.);
        steerage * libm::acosf((self.pressure_speed_mps / speed.max(0.1)).min(1.))
    }

    /// Penalize a side force that adds angular energy in either axis.
    /// Positive body Y at the mast rolls negative and yaws positive.
    /// The helm must share the correction when these demands conflict.
    fn opposing_cost(heel: f32, rig: Rig, roll: f32, p: f32, error: f32, rate: f32) -> f32 {
        let roll_work = heel * (p + 1.6 * roll) / rig.ix;
        let turn_work = -heel * rig.moment_ratio * (rate - 1.5 * error) / rig.iz;
        0.06 * roll_work.max(0.) + 0.35 * turn_work.max(0.)
    }
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Reach {
    pub lead_s: f32,
    pub offset_deg: f32,
}

/// Leg-relative approach. Keep the chosen side until projected cross-track
/// or the closing layline requires a jibe. Leave final capture to the planner.
pub fn reach_heading(b: &Belief, g: &crate::Intent, side: f32, nominal: f32, offset: f32) -> f32 {
    let left = g.end - b.x;
    let down = angle(b.wind_from + core::f32::consts::PI);
    if offset <= 0.
        || left < 12.
        || g.corridor < 5.
        || down.abs() > offset * 0.75
        || nominal.abs() > 0.65
        || b.y.abs() >= g.corridor
        || !b.nav_valid
    {
        return nominal;
    }
    let limit = (g.corridor * 0.55).min(0.22 * left).min(8.);
    let y = b.y + 2. * b.vy;
    let dir = if y.abs() > limit { -y.signum() } else { -side };
    angle(down + dir * offset)
}

impl Reach {
    fn valid(self) -> bool {
        (0.1..=0.8).contains(&self.lead_s) && (0.0..=40.).contains(&self.offset_deg)
    }
}

/// Incremental electrical planning envelope. Peak is the largest
/// step-average demand. Measured hardware protections remain independent.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Budget {
    pub peak_w: f32,
    pub mean_w: f32,
    pub floor_w: f32,
    pub wing_w: f32,
    pub helm_w: f32,
    pub hold_w: f32,
    pub hotel_w: f32,
    pub recovery_wh: f32,
}

#[derive(Clone, Copy, Serialize)]
pub struct Demand {
    pub peak_w: f32,
    pub mean_w: f32,
    pub clipped: bool,
}
impl Budget {
    fn valid(self) -> bool {
        [
            self.peak_w,
            self.mean_w,
            self.floor_w,
            self.wing_w,
            self.helm_w,
            self.hold_w,
            self.hotel_w,
            self.recovery_wh,
        ]
        .iter()
        .all(|x| x.is_finite() && *x > 0.)
            && self.mean_w <= self.peak_w
            && self.mean_w >= self.floor_w + self.hold_w
    }
    /// Both axes start together. Bound their first step and total
    /// travel time separately. No credit for future PV or regeneration.
    fn allocate(
        self,
        delta: [f32; 2],
        rig: Rig,
        dt: f32,
        duration: f32,
        available_wh: f32,
    ) -> Option<([f32; 2], Demand)> {
        let fixed = self.floor_w + self.hold_w;
        let limit = self
            .mean_w
            .min((available_wh - self.recovery_wh) * 3600. / duration - self.hotel_w);
        if !available_wh.is_finite() || limit < fixed {
            return None;
        }
        let seconds = [
            delta[0].abs() / rig.wing_rate,
            delta[1].abs() / rig.helm_rate,
        ];
        let watts = |t: f32| {
            self.wing_w * (seconds[0] / t).min(1.) + self.helm_w * (seconds[1] / t).min(1.)
        };
        let peak = watts(dt);
        let mean = watts(duration);
        if peak + fixed <= self.peak_w && mean + fixed <= limit {
            return Some((
                delta,
                Demand {
                    peak_w: fixed + peak,
                    mean_w: fixed + mean,
                    clipped: false,
                },
            ));
        }
        // Shorten travel, retaining relative movement. Scaling a saturated
        // duty fraction directly would underestimate the remaining on-time.
        let work = self.wing_w * seconds[0] + self.helm_w * seconds[1];
        let mut fraction = ((limit - fixed) * duration / work).min(1.);
        if peak + fixed > self.peak_w {
            fraction = fraction.min((self.peak_w - fixed) * dt / work);
        }
        let delta = delta.map(|x| x * fraction);
        let demand = |t: f32| {
            fixed
                + self.wing_w * (seconds[0] * fraction / t).min(1.)
                + self.helm_w * (seconds[1] * fraction / t).min(1.)
        };
        Some((
            delta,
            Demand {
                peak_w: demand(dt),
                mean_w: demand(duration),
                clipped: true,
            },
        ))
    }
}
impl Trial {
    pub fn valid(self) -> bool {
        let p = self.profile;
        self.assist.is_none_or(|a| {
            a.valid()
                && self.progress.is_some()
                && self.balance
                && a.flow_lead_s
                    .is_none_or(|t| self.reach.is_some_and(|r| t == r.lead_s))
        }) && self
            .progress
            .is_none_or(|p| p.valid() && self.antenna && self.minimum_mps.is_some() && self.staged)
            && (!self.antenna || self.yaw.is_some())
            && self.minimum_mps.is_none_or(|v| {
                self.yaw.is_some() && self.feather.is_some_and(|f| v == f.steerage_mps)
            })
            && self.yaw.is_none_or(|q| q.valid() && self.feather.is_some())
            && self
                .feather
                .is_none_or(|f| f.valid() && self.reach.is_some())
            && self.reach.is_none_or(|r| r.valid() && self.power.is_some())
            && self
                .power
                .is_none_or(|x| x.valid() && self.predictive && !self.instant && !self.fully_wet)
            && p.step_ms == 100
            && (300..=1000).contains(&p.horizon_ms)
            && p.horizon_ms % p.step_ms == 0
            && (300..=2000).contains(&p.release_limit_ms)
            && (0.0..=1.).contains(&p.wind_loss)
            && [
                p.wind_noise_mps,
                p.wind_bias_mps.abs(),
                p.load_noise_nm,
                p.load_bias_nm.abs(),
                p.auxiliary_w,
                p.load_w,
            ]
            .iter()
            .all(|x| (0.0..=10.).contains(x))
            && [p.roll_stiffness_nm, p.roll_damping_nms, p.uncertainty_mps2]
                .iter()
                .all(|x| x.is_finite() && *x > 0. && *x <= 50.)
    }
    pub fn aux_watts(self) -> f32 {
        (if self.source == Source::Diverse {
            self.profile.auxiliary_w
        } else {
            0.
        }) + (if self.balance {
            self.profile.load_w
        } else {
            0.
        })
    }
}

#[derive(Clone, Copy)]
pub struct Rig {
    pub timing: Option<[Timing; 2]>,
    pub flow: [f32; 2],
    pub surge_mass: f32,
    pub drag: f32,
    pub height: f32,
    pub profile_drag: f32,
    pub ix: f32,
    pub iz: f32,
    pub moment_ratio: f32,
    pub stern: f32,
    pub blade: f32,
    pub root: f32,
    pub cg_height: f32,
    pub trim: f32,
    pub turn_arm: f32,
    pub pressure: f32,
    pub wing_rate: f32,
    pub helm_rate: f32,
}
impl Rig {
    /// Signed pressure normal to the encoder-indexed wing, plus profile drag.
    /// Returns forward newtons and heeling newton-metres.
    fn loads(self, wing: f32, u: f32, v: f32) -> (f32, f32) {
        let (c, d) = unit(wing);
        let normal = c * u + d * v;
        let scale = self.pressure * hypotf(u, v);
        (
            scale * (normal * c + self.profile_drag * u) / self.height,
            -scale * (normal * d + self.profile_drag * v),
        )
    }
    fn steering(surge: f32) -> f32 {
        let speed = (surge / 0.85).clamp(-1.8, 1.8);
        speed * speed.abs()
    }
    fn immersed(self, pitch: f32, roll: f32, rise: f32) -> f32 {
        let projection = cosf(roll) * cosf(pitch);
        let root_depth = self.root * projection - self.stern * sinf(pitch) - self.cg_height - rise;
        (1. + root_depth / (self.blade * projection.max(0.1))).clamp(0., 1.)
    }
}
#[derive(Clone, Copy, Serialize)]
pub struct Forecast {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub turn_assist: Option<TurnDemand>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub yaw_plan: Option<YawPlan>,
    pub applied: bool,
    /// Lowest terminal surge across wind perturbations, metres per second.
    pub surge_mps: Option<f32>,
    pub unloading: bool,
    /// Static requested body-axis side load at the estimated current wind.
    /// Diagnostic only. Shaft travel, immersion and disturbances affect actual load.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub side_n: Option<f32>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub feather_rad: Option<f32>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub demand: Option<Demand>,
    pub capture_ms: Option<u64>,
    pub uncertainty_mps: Option<f32>,
    /// Peak with receding feedback, radians. The held-target peak below
    /// remains available separately and is used for comparing trajectories.
    pub peak_rad: f32,
    pub held_peak_rad: Option<f32>,
    pub end_rate_rad_s: f32,
    pub pitch_rad: f32,
    pub blade_fraction: f32,
    pub wing_rad: f32,
    pub helm_rad: f32,
    pub load_nm: Option<f32>,
    pub gust_mps: f32,
}

#[derive(Clone, Copy)]
struct Wind {
    capture: u64,
    mean: [f32; 2],
    gust: [f32; 2],
    error: f32,
}
impl Wind {
    fn update(previous: Option<Self>, s: sonic::Solution) -> Self {
        let (c, d) = unit(s.wind_from);
        let value = [s.speed * c, s.speed * d];
        let floor = 0.15 + 1.5 * (1. - s.confidence);
        let Some(old) = previous.filter(|x| {
            s.ms.checked_sub(x.capture)
                .is_some_and(|dt| dt <= MAX_AGE[WIND])
        }) else {
            return Self {
                capture: s.ms,
                mean: value,
                gust: [0.; 2],
                error: floor,
            };
        };
        if old.capture == s.ms {
            return old;
        }
        let dt = (s.ms - old.capture) as f32 * 0.001;
        let gain = 1. - expf(-dt / 1.5);
        let mean = core::array::from_fn(|k| old.mean[k] + gain * (value[k] - old.mean[k]));
        let gust = core::array::from_fn(|k| 0.7 * (value[k] - mean[k]) + 0.3 * old.gust[k]);
        let residual = hypotf(
            value[0] - old.mean[0] - old.gust[0],
            value[1] - old.mean[1] - old.gust[1],
        );
        Self {
            capture: s.ms,
            mean,
            gust,
            error: floor.max(0.65 * old.error + 0.35 * residual),
        }
    }
}

/// A fixed 600 ms command exaggerates small oscillatory corrections.
/// Blend its peak with a damped rate extrapolation near level. As turn
/// or roll builds, keep the full risk prediction. This diagnostic never
/// discounts the worst trajectory used to select actuator targets.
fn feedback_peak(held: f32, roll: f32, rate: f32, yaw_rate: f32) -> f32 {
    let local = (roll + 0.3 * rate).abs().max(roll.abs());
    let weight = (0.25 + roll.abs() + 0.45 * rate.abs() + 0.3 * yaw_rate.abs()).min(1.);
    held * weight + local * (1. - weight)
}

/// Bounded pattern search in radians. The evaluator returns the best
/// power-feasible pair so far, after simultaneous drive travel limits.
fn refine(mut center: [f32; 2], mut visit: impl FnMut(f32, f32) -> Option<[f32; 2]>) {
    for step in [0.16, 0.08, 0.04, 0.02, 0.01, 0.005] {
        let [wing, helm] = center;
        for (a, h) in [(step, 0.), (-step, 0.), (0., step), (0., -step)] {
            if let Some(pair) = visit((wing + a).clamp(-1.57, 1.57), (helm + h).clamp(-0.52, 0.52))
            {
                center = pair;
            }
        }
    }
}

pub struct Pilot {
    pub(crate) turn: TurnProgress,
    flow: FlowHistory,
    encoders: Encoders,
    pub trial: Trial,
    rig: Rig,
    wind: Option<Wind>,
    last: Option<(u64, f32, f32)>,
    yaw_acc: f32,
    pitch_mean: f32,
    slow: f32,
    fast: f32,
    pub forecast: Option<Forecast>,
    pub reserve_stop: bool,
    pub appendages: Option<Appendages>,
    pub comparison: Option<[Trace; 2]>,
}
impl Pilot {
    pub fn new(trial: Trial, rig: Rig) -> Self {
        Self {
            trial,
            rig,
            turn: TurnProgress::default(),
            flow: FlowHistory::default(),
            encoders: Encoders::default(),
            wind: None,
            last: None,
            yaw_acc: 0.,
            pitch_mean: rig.trim,
            slow: 0.,
            fast: 0.,
            forecast: None,
            reserve_stop: false,
            appendages: None,
            comparison: None,
        }
    }
    pub(crate) fn step(
        &mut self,
        now: u64,
        inputs: &Receiver,
        b: &Belief,
        out: &mut Output,
        eligible: bool,
        available_wh: f32,
        can_assist: bool,
    ) {
        self.forecast = None;
        self.comparison = None;
        self.reserve_stop = false;
        let flow_epoch = self.trial.assist.and_then(|a| a.flow_lead_s);
        if !eligible || !can_assist || flow_epoch.is_none() {
            self.flow = FlowHistory::default();
        }
        if let Some(timing) = self.rig.timing {
            self.encoders.observe(
                if eligible {
                    inputs.encoder_capture(now)
                } else {
                    None
                },
                [b.sail, b.rudder],
                timing,
            );
        }
        // Check funding even if wind is too light to forecast. Lost
        // authority is still handled by the existing supervisor first.
        if eligible
            && self.trial.power.is_some_and(|budget| {
                budget
                    .allocate(
                        [0., 0.],
                        self.rig,
                        0.1,
                        self.trial.profile.horizon_ms as f32 * 0.001,
                        available_wh,
                    )
                    .is_none()
            })
        {
            self.reserve_stop = true;
            return;
        }
        if !b.nav_valid
            || b.outside_tilt()
            || now.checked_sub(b.nav_at_ms).is_none_or(|dt| dt > 150)
        {
            self.last = None;
            self.flow = FlowHistory::default();
            self.wind = None;
            return;
        }
        let cfg = self.trial.profile;
        let p = b.body_rate[0];
        // Distinct IMU times only. Split the measured roll acceleration
        // into a slow response and a short-lived encounter disturbance.
        match self.last {
            Some((t, _, _)) if t == b.nav_at_ms => {}
            Some((t, v, yaw_rate))
                if b.nav_at_ms
                    .checked_sub(t)
                    .is_some_and(|dt| (50..=150).contains(&dt)) =>
            {
                let a = ((p - v) * 1000. / (b.nav_at_ms - t) as f32).clamp(-12., 12.);
                let ay = ((b.rate - yaw_rate) * 1000. / (b.nav_at_ms - t) as f32).clamp(-8., 8.);
                self.yaw_acc += 0.55 * (ay - self.yaw_acc);
                self.pitch_mean += 0.14 * (b.pitch - self.pitch_mean);
                self.fast += 0.6 * (a - self.fast);
                self.slow += 0.18 * (a - self.slow);
            }
            _ => {
                self.yaw_acc = 0.;
                self.pitch_mean = self.rig.trim;
                self.fast = 0.;
                self.slow = 0.;
            }
        }
        self.last = Some((b.nav_at_ms, p, b.rate));
        let load = inputs
            .balance
            .filter(|(t, _)| self.trial.balance && now.checked_sub(*t).is_some_and(|dt| dt <= 150))
            .map(|(_, v)| v);
        let rig = self.rig;
        // The hull follows some of the local slope and heave. Predict the
        // transient relative to slow running trim, not a level hull. No
        // access to the plant surface, true current or ventilation state.
        let mean = self.pitch_mean;
        let pitch_rate = b.body_rate[1] * cosf(b.roll) - b.body_rate[2] * sinf(b.roll);
        let pitch_at = |t: f32| {
            let w = core::f32::consts::TAU / 1.35;
            mean + ((b.pitch - mean) * cosf(w * t) + pitch_rate * sinf(w * t) / w) * expf(-1.8 * t)
        };
        let heave = b.heave_m(now).unwrap_or(0.).clamp(-0.16, 0.16);
        let immersion = |pitch: f32, roll: f32, t: f32| {
            // Approximated local surface follows half the dynamic pitch.
            let relative = pitch - 0.5 * (pitch - mean);
            rig.immersed(relative, roll, 0.25 * heave * expf(-3. * t))
        };
        let pitch = pitch_at(0.3);
        let blade_fraction = immersion(pitch, b.roll + 0.3 * p, 0.3);
        if !inputs.fresh(WIND, now) || !inputs.wind_anchor(now) {
            self.wind = None;
            // Restricted stabilization in shadow only. Use a recent bending
            // observation, no wind angle, no rudder action and no dispatch.
            if let Some(m) = load.filter(|m| m.abs() > cfg.load_noise_nm + cfg.load_bias_nm.abs()) {
                let wing = if m * (b.roll + 0.3 * p) > 0. {
                    0.
                } else {
                    b.sail
                };
                self.forecast = Some(Forecast {
                    turn_assist: None,
                    applied: false,
                    yaw_plan: None,
                    surge_mps: None,
                    unloading: false,
                    side_n: None,
                    feather_rad: None,
                    demand: None,
                    capture_ms: None,
                    uncertainty_mps: None,
                    peak_rad: (b.roll + 0.3 * p).abs(),
                    held_peak_rad: None,
                    end_rate_rad_s: p,
                    pitch_rad: pitch,
                    blade_fraction,
                    wing_rad: wing,
                    helm_rad: b.rudder,
                    load_nm: load,
                    gust_mps: 0.,
                })
            }
            return;
        }
        let (Some(s), Some(mount)) = (inputs.sonic.solution, inputs.sonic.mount) else {
            return;
        };
        let w = Wind::update(self.wind, s);
        self.wind = Some(w);
        if !eligible || !self.trial.predictive {
            return;
        }
        let age = (now - w.capture) as f32 * 0.001;
        let uncertainty = w.error + cfg.uncertainty_mps2 * age;
        let gust_gain = expf(-age / 0.6);
        let vx = w.mean[0] + gust_gain * w.gust[0];
        let vy = w.mean[1] + gust_gain * w.gust[1];
        let mut projected = s;
        projected.speed = hypotf(vx, vy);
        projected.wind_from = libm::atan2f(vy, vx);
        let [x, y, _] = sonic::Estimator::air(projected, b, mount.rig, 1.);
        let speed = hypotf(x, y);
        if speed < 0.5 || !speed.is_finite() {
            return;
        }
        let dt = cfg.step_ms as f32 * 0.001;
        let horizon = cfg.horizon_ms / cfg.step_ms;
        let aft = x > 0. && y.abs() < 0.85 * x;
        let risk = (b.roll.abs() + 0.35 * p.abs() + 0.15 * pitch.abs()).min(1.);
        let jibe = out.mode == crate::Mode::Jibe;
        if self.trial.power.is_none() && !jibe && !aft && risk < 0.18 && s.gust < mount.gust_mps {
            return;
        }
        // Signed transverse pressure is a reduced high-incidence model.
        // The measured bending residual is a decaying local correction,
        // not a wind speed inversion. Never include plant state here.
        let torque = |wing: f32, u: f32, v: f32| {
            let (c, d) = unit(wing);
            -rig.pressure * speed * (c * u + d * v) * d
        };
        let reach = self.trial.reach;
        let old = if reach.is_some() {
            rig.loads(b.sail, x, y).1
        } else {
            torque(b.sail, x, y)
        };
        let residual = load.map_or(0., |m| (m - old).clamp(-3., 3.) * 0.5);
        // Estimate the unmodelled wave moment from successive gyro samples.
        // The underwater reaction during a turn heels the hull outward.
        let speed_forward = (b.vx * cosf(b.yaw) + b.vy * sinf(b.yaw)).clamp(0., 2.5);
        let speed_forward = if reach.is_some() {
            ((b.vx - rig.flow[0]) * cosf(b.yaw) + (b.vy - rig.flow[1]) * sinf(b.yaw))
                .clamp(-2.5, 3.)
        } else {
            speed_forward
        };
        let turn_gain = 0.75 * rig.turn_arm * speed_forward;
        let restoring =
            |roll: f32, rate: f32| cfg.roll_stiffness_nm * sinf(roll) + cfg.roll_damping_nms * rate;
        let forcing = (self.fast
            + (restoring(b.roll, p) - old - residual - turn_gain * b.rate) / rig.ix)
            .clamp(-8., 8.);
        let error = angle(out.heading - b.yaw);
        let speed_factor = (speed_forward / 0.85).clamp(0.1, 1.8);
        let weather_helm = (1.35 * error - 0.92 * b.rate - 0.14 * self.yaw_acc).clamp(-0.52, 0.52);
        // At high apparent speed the wing moment per radian can
        // overwhelm roll stiffness. Avoid alternating saturated commands
        // faster than the drives can reverse. The proportional heading
        // loop still has full travel for a sustained course error.
        let leverage = rig.pressure * speed * speed / cfg.roll_stiffness_nm;
        let high = ((leverage - 1.7) / 0.65).clamp(0., 1.);
        let helm_lead = (1. - high) * (0.27 * b.rate + 0.14 * self.yaw_acc);
        let weather_helm = if high > 0. {
            ((1.35 - 0.15 * high) * error - 0.65 * b.rate - helm_lead).clamp(-0.52, 0.52)
        } else {
            weather_helm
        };
        // Start shedding side load while the shaft can still move. Compare
        // a feathered chord at the anticipated bearing with a neutral
        // shaft and the best forward pressure axis. Never force a dump.
        let lead = reach.map_or(0., |r| r.lead_s);
        let predicted_turn = lead * (b.rate + 0.5 * lead * self.yaw_acc);
        let bearing = angle(libm::atan2f(y, x) - predicted_turn);
        let feather = bearing - core::f32::consts::FRAC_PI_2 * bearing.signum();
        let unloading = reach.is_some()
            && ((b.roll + lead * p).abs() > 0.21
                || (angle(error - predicted_turn).abs() > 0.55 && predicted_turn.abs() > 0.12)
                || (bearing.abs() > 1.2 && x > 0.));
        let weather_helm = if reach.is_some() && speed_forward < -0.12 {
            -weather_helm
        } else {
            weather_helm
        };
        let pitch_path: [f32; 10] = core::array::from_fn(|i| pitch_at((i + 1) as f32 * dt));
        let continuous = self
            .trial
            .feather
            .filter(|f| aft && speed > 0.85 * f.pressure_speed_mps);
        // Minimize the worse of two wind perturbations. No changes to
        // the route planner, avoidance or boundary commands.
        let targets = [
            out.sail,
            0.,
            -0.08,
            0.08,
            -0.18,
            0.18,
            -0.34,
            0.34,
            (b.roll + 0.42 * p + 0.18 * b.rate).signum() * 0.64,
            0.5 * bearing,
            feather,
            b.sail,
        ];
        let count = if unloading {
            12
        } else if reach.is_some() {
            10
        } else {
            9
        };
        let helms = [
            out.rudder,
            (0.5 * out.rudder - 0.2 * (1. - high) * b.rate).clamp(-0.52, 0.52),
            weather_helm,
            (out.rudder - 0.52 * (1. - high) * b.rate - 0.08 * (1. - high) * self.yaw_acc)
                .clamp(-0.52, 0.52),
        ];
        let energy = self.trial.yaw.zip(rig.timing);
        // Reverse the helm only after established sternway. Preserve
        // the turn sense requested by guidance through zero speed.
        let requested_helm = if speed_forward < -0.15 {
            -out.rudder
        } else {
            out.rudder
        };
        let decay = rig
            .timing
            .map(|axes| axes.map(|axis| expf(-dt / axis.speed_s)));
        let spread = (0.5 * heave.abs() + 0.1 * pitch_rate.abs() * rig.stern).min(0.10);
        let lead_flow = flow_epoch.filter(|_| can_assist).map(|decay_s| {
            let nominal = (rig.loads(b.sail, x, y).0
                - rig.drag * speed_forward * speed_forward.abs())
                / rig.surge_mass;
            let residual = self.flow.observe(b).map_or(0., |measured| {
                (measured - nominal).clamp(-cfg.uncertainty_mps2, 0.)
            });
            let (c, s) = unit(b.yaw);
            FlowLead {
                decay_s,
                residual,
                forward: speed_forward,
                lateral: (b.vy - rig.flow[1]) * c - (b.vx - rig.flow[0]) * s,
                spread,
            }
        });
        let assistance = self
            .trial
            .assist
            .filter(|_| can_assist)
            .zip(self.trial.yaw)
            .zip(self.trial.minimum_mps);
        let duration = horizon as f32 * dt;
        let study = self.trial.assist.and_then(|a| a.moments);
        let active = study.is_some_and(|m| m.apply) && can_assist;
        // A trace replays an already funded command on the central wind.
        // Only the ordinary two-branch evaluation participates in selection.
        let evaluate = |target: f32,
                        helm: f32,
                        probe: bool,
                        request: Option<TurnDemand>,
                        revised: bool,
                        mut trace: Option<&mut Trace>|
         -> Option<(f32, Forecast)> {
            let model = self.appendages.as_ref().filter(|_| revised);
            let (target, helm, demand) = if trace.is_some() {
                (target, helm, None)
            } else if let Some(budget) = self.trial.power {
                let Some(([wing, helm], d)) = budget.allocate(
                    [target - b.sail, helm - b.rudder],
                    rig,
                    dt,
                    horizon as f32 * dt,
                    available_wh,
                ) else {
                    // Reserve cannot sustain even a hold. Withdraw the
                    // existing grant. The caller latches the first fault.
                    return None;
                };
                (b.sail + wing, b.rudder + helm, Some(d))
            } else {
                (target, helm, None)
            };
            // Project the power-limited command once. Both wind scenarios
            // start at the same observed angles and shaft velocities.
            let mut path = [[0.; 2]; 10];
            let mut plan = energy.map(|(budget, axes)| {
                let mut wing = Shaft::new(b.sail, self.encoders.velocity[0], target, axes[0]);
                let mut helm_axis = Shaft::new(b.rudder, self.encoders.velocity[1], helm, axes[1]);
                let wing_reverse = wing.gap > 0.;
                let helm_reverse = helm_axis.gap > 0.;
                // Recompute the position loop as the shaft approaches the
                // setpoint. The previous predictor held its speed request
                // through the full outer tick, overshooting on reversals.
                let steps = if revised { 10 } else { 1 };
                let sub = dt / steps as f32;
                let [dw, dh] = if revised {
                    axes.map(|a| expf(-sub / a.speed_s))
                } else {
                    decay.unwrap()
                };
                for pair in &mut path[..horizon as usize] {
                    for _ in 0..steps {
                        wing.advance(axes[0], target, sub, dw);
                        helm_axis.advance(axes[1], helm, sub, dh);
                    }
                    *pair = [wing.angle, helm_axis.angle];
                }
                YawPlan {
                    limit_j: budget.limit(rig.iz, error, b.body_rate[2], horizon as f32 * dt),
                    positive_j: 0.,
                    wing_reverse,
                    helm_reverse,
                    first_rad: path[0],
                    deficit_mps: self.trial.minimum_mps.map(|_| 0.),
                }
            });
            let mut min_surge = f32::INFINITY;
            let mut worst = if continuous.is_some() {
                f32::NEG_INFINITY
            } else {
                0.
            };
            let mut peak = 0f32;
            let mut rate = 0.;
            let mut wet_mid = 1f32;
            let mut turning = request;
            let mut critical_miss = -1f32;
            let winds: &[f32] = if trace.is_some() { &[0.] } else { &[-1., 1.] };
            for &sign in winds {
                let (mut roll, mut omega, mut yaw, mut yaw_rate) = (b.roll, p, 0., b.rate);
                let (mut wing, mut rudder) = (b.sail, b.rudder);
                let mut surge = speed_forward;
                let mut work = 0.;
                let mut body_z = b.body_rate[2];
                let mut cost = 0.;
                let mut previous_wet = immersion(b.pitch, b.roll, 0.);
                let mut weak_wet = previous_wet;
                for k in 1..=horizon {
                    let t = k as f32 * dt;
                    if plan.is_some() {
                        [wing, rudder] = path[k as usize - 1];
                    } else {
                        wing += (target - wing).clamp(-rig.wing_rate * dt, rig.wing_rate * dt);
                        rudder += (helm - rudder).clamp(-rig.helm_rate * dt, rig.helm_rate * dt);
                    }
                    let (c, d) = unit(yaw);
                    let v = y * c - x * d + sign * uncertainty * 0.5 + (omega - p) * mount.rig[2];
                    let u = x * c + y * d;
                    let (drive, authority) = if reach.is_some() {
                        let (thrust, heel) = rig.loads(wing, u - (surge - speed_forward), v);
                        let acceleration =
                            (thrust - rig.drag * surge * surge.abs()) / rig.surge_mass;
                        surge = (surge + dt * acceleration).clamp(-3., 4.);
                        if let (Some(target), Some(p)) = (self.trial.minimum_mps, plan.as_mut()) {
                            let deficit = YawPlan::deficit(
                                speed_forward,
                                target,
                                surge,
                                k as f32 / horizon as f32,
                            );
                            p.deficit_mps = Some(p.deficit_mps.unwrap_or_default().max(deficit));
                        }
                        // Charge braking and a loss of steerage. Keep the
                        // incentive for extra drive small during unloading.
                        let braking = (-thrust / rig.surge_mass).max(0.);
                        cost += 2.5 * (0.45 - surge).max(0.).powi(2) + 1.5 * braking * braking
                            - if unloading { 0.08 } else { 0.4 } * (surge - speed_forward);
                        if let Some(f) = continuous {
                            let limited = (surge / f.steerage_mps).clamp(0., 1.);
                            let cap = rig.pressure * f.pressure_speed_mps.powi(2) / rig.height;
                            let excess = ((thrust / cap) - 1.).clamp(0., 2.);
                            // Keep the recovery path open even if the change
                            // in surge is tiny during the first forecast tick.
                            let shortfall =
                                (rig.drag * f.steerage_mps.powi(2) - thrust).max(0.) / cap;
                            let drive_fraction = (thrust / cap).clamp(-1., 1.);
                            cost += 3. * (f.steerage_mps - surge).max(0.).powi(2)
                                + 0.008 * limited * excess * excess
                                + 1.5 * shortfall.powi(2)
                                - 0.5 * (1. - limited) * drive_fraction
                                + Feather::opposing_cost(
                                    heel,
                                    rig,
                                    roll,
                                    omega,
                                    angle(error - yaw),
                                    yaw_rate,
                                );
                        } else if unloading {
                            cost += 0.15 * (heel / cfg.roll_stiffness_nm).powi(2);
                        }
                        (heel, Rig::steering(surge))
                    } else {
                        (torque(wing, u, v), speed_factor * speed_factor)
                    };
                    let drive = drive + residual * expf(-t / 0.25);
                    let wave = forcing * expf(-t / 0.38)
                        + (self.fast - self.slow) * sinf(t * 5.) * expf(-t / 0.22);
                    let pitch_now = pitch_path[k as usize - 1];
                    let wet = immersion(pitch_now, roll, t);
                    // A recently uncovered blade cannot immediately
                    // supply full steering as it submerges again.
                    previous_wet = wet.min(previous_wet + 0.2);
                    let steering = previous_wet * authority;
                    let mut sail_nm = -drive * rig.moment_ratio;
                    let mut helm_delta = 5.5 * steering * (rudder - b.rudder);
                    let mut initial_sail = -old * rig.moment_ratio;
                    if let Some(((assist, yaw_budget), floor)) = assistance {
                        // Keep the safety forecasts on their common basis.
                        // Compare the adverse stern phase for assist demand
                        // and candidate moment only, with the same rewet lag.
                        let (flow_speed, flow_wet) = if let Some(lead) = lead_flow {
                            let rise = 0.25 * heave * expf(-3. * t) + lead.spread;
                            let lower = rig.immersed(0.5 * (pitch_now + mean), roll, rise);
                            weak_wet = lower.min(weak_wet + 0.2);
                            (lead.speed(surge, c, d, t), weak_wet.min(previous_wet))
                        } else {
                            (surge, previous_wet)
                        };
                        let mut helm_nm = rig.iz
                            * assist.steering_gain
                            * (flow_wet * Rig::steering(flow_speed))
                            * rudder;
                        if let (Some(map), Some(lead)) = (model, lead_flow) {
                            // Resolve local flow at the immersed blade centroid.
                            // Lateral drift relaxes as the keel turns the water.
                            let sway =
                                (lead.lateral * c - lead.forward * d) * expf(-t / lead.decay_s);
                            let rates = [omega, pitch_rate * expf(-1.8 * t), body_z];
                            helm_nm =
                                map.rudder(rig, rudder, flow_wet, flow_speed, sway, rates, dt);
                            // Replace the empirical *increment* in the gyro
                            // forecast. The existing turn is already measured.
                            let base =
                                map.rudder(rig, b.rudder, flow_wet, flow_speed, sway, rates, dt);
                            helm_delta = (helm_nm - base) / rig.iz;
                            initial_sail = map.sail(rig, b.sail, x, y);
                            sail_nm = map.sail(
                                rig,
                                wing,
                                u - (surge - speed_forward),
                                v - (body_z - b.body_rate[2]) * mount.rig[0],
                            ) - residual * expf(-t / 0.25) * rig.moment_ratio;
                        }
                        if let Some(rows) = trace.as_deref_mut() {
                            if k == 1 || k == horizon {
                                rows[usize::from(k == horizon)] = Prediction {
                                    ms: k * cfg.step_ms,
                                    shaft: [wing, rudder],
                                    nm: [sail_nm, helm_nm],
                                };
                            }
                        }
                        if probe {
                            // Inspect the funded guidance command before searching
                            // for extra wing moment. Never use the plant's wetness.
                            if let Some(need) = assist.demand(
                                rig,
                                yaw_budget,
                                duration,
                                floor,
                                angle(error - yaw),
                                yaw_rate,
                                rudder,
                                flow_wet,
                                flow_speed,
                                t,
                                model.map(|_| helm_nm),
                            ) {
                                if turning.is_none_or(|old| old.gap_nm.abs() < need.gap_nm.abs()) {
                                    turning = Some(need);
                                }
                            }
                        } else if let Some(need) = request {
                            // The wing and rudder share power. Charge the actual
                            // projected helm after allocation, not its request.
                            let gap = need.required_nm - helm_nm;
                            if t == need.time_s {
                                let miss = (gap - sail_nm).abs();
                                if miss > critical_miss {
                                    critical_miss = miss;
                                    turning = Some(TurnDemand { sail_nm, ..need });
                                }
                            }
                            // Prioritize the forecast instant of lost authority.
                            // Fade as the turn closes or the helm regains control.
                            if gap * need.required_nm > 0. && (error - yaw) * error > 0. {
                                let proximity = 1. - (need.time_s - t).abs() / duration;
                                cost += proximity
                                    * assist.penalty(
                                        rig,
                                        duration,
                                        gap,
                                        sail_nm,
                                        yaw_budget.turn_rate_rad_s,
                                    );
                            }
                        }
                    }
                    let sail_delta = if revised {
                        sail_nm - initial_sail
                    } else {
                        -(drive - old) * rig.moment_ratio
                    };
                    let acceleration = self.yaw_acc * expf(-t / 0.32) + helm_delta
                        - 2. * (yaw_rate - b.rate)
                        + sail_delta / rig.iz;
                    yaw_rate = (yaw_rate + dt * acceleration).clamp(-3.5, 3.5);
                    yaw += dt * yaw_rate;
                    if plan.is_some() {
                        let pitch_dot = (pitch_now
                            - if k == 1 {
                                b.pitch
                            } else {
                                pitch_path[k as usize - 2]
                            })
                            / dt;
                        let next = cosf(roll) * cosf(pitch_now) * yaw_rate - sinf(roll) * pitch_dot;
                        work += YawPlan::increment(sail_nm, body_z, next, dt);
                        body_z = next;
                    }
                    let angular =
                        wave + (drive + turn_gain * yaw_rate - restoring(roll, omega)) / rig.ix;
                    let bank_rate = omega + 0.5 * dt * angular + sinf(pitch_now) * yaw_rate;
                    roll += dt * bank_rate;
                    if k == 3 {
                        // Expect some wave-to-hull phase error. Average
                        // over opposite phase offsets at the stern.
                        let rise = 0.25 * heave * expf(-3. * t);
                        let rel = 0.5 * (pitch_now + mean);
                        let fraction = 0.5
                            * (rig.immersed(rel, roll, rise + spread)
                                + rig.immersed(rel, roll, rise - spread));
                        wet_mid = wet_mid.min(fraction);
                    }
                    omega += dt * angular;
                    peak = peak.max(roll.abs());
                    cost += roll * roll
                        + 0.07 * omega * omega
                        + 6. * (roll.abs() - 0.35).max(0.).powi(2)
                        + 1.8 * angle(error - yaw).powi(2)
                        + 0.45 * yaw_rate * yaw_rate
                        + 0.15 * (1. - wet) * rudder * rudder;
                }
                if let Some(p) = &mut plan {
                    p.positive_j = p.positive_j.max(work);
                }
                min_surge = min_surge.min(surge);
                if cost >= worst {
                    rate = omega;
                    worst = cost
                }
            }
            let weight = if reach.is_some() || aft || jibe {
                0.09
            } else {
                1.5 * (1. - risk) + 0.15
            };
            let score = if energy.is_some() {
                // When infeasible retain the per-step surge cost and
                // charge the worst missed speed on the same scale.
                worst
                    + 3. * plan.and_then(|p| p.deficit_mps).unwrap_or_default().powi(2)
                    + 3. * (helm - requested_helm).powi(2)
                    + 0.5 * (target - b.sail).powi(2)
                    + 0.3 * target.powi(2)
            } else if continuous.is_some() {
                worst
                    + 0.12 * (target - b.sail).powi(2)
                    + 0.22 * (weather_helm - helm).powi(2)
                    + 1.5 * (helm - out.rudder).powi(2)
                    + 0.7 * (target - b.sail).powi(2)
            } else {
                worst
                    + high
                        * (2.5 * leverage * target.powi(2) + 6. * (helm - 0.7 * out.rudder).powi(2))
                    + weight * (out.sail - target).powi(2)
                    + 0.12 * (b.sail - target).powi(2)
                    + 0.22 * (weather_helm - helm).powi(2)
            };
            Some((
                score,
                Forecast {
                    turn_assist: turning,
                    yaw_plan: plan,
                    feather_rad: continuous.map(|f| f.offset(speed, speed_forward)),
                    side_n: self
                        .trial
                        .feather
                        .map(|_| -rig.loads(target, x, y).1 / rig.height),
                    applied: true,
                    surge_mps: reach.map(|_| min_surge),
                    unloading,
                    demand,
                    capture_ms: Some(w.capture),
                    peak_rad: feedback_peak(peak, b.roll, p, b.rate),
                    held_peak_rad: Some(peak),
                    end_rate_rad_s: rate,
                    uncertainty_mps: Some(uncertainty),
                    pitch_rad: pitch,
                    blade_fraction: wet_mid,
                    wing_rad: target,
                    helm_rad: helm,
                    load_nm: load,
                    gust_mps: hypotf(w.gust[0], w.gust[1]),
                },
            ))
        };
        let request = if assistance.is_some() {
            evaluate(out.sail, requested_helm, true, None, active, None)
                .and_then(|(_, f)| f.turn_assist)
        } else {
            None
        };
        // Leave the ordinary tack maneuver intact when it has authority.
        if out.mode == crate::Mode::Tack && request.is_none() {
            return;
        }
        // One comparison changes the model only on an actual request.
        // In all other updates retain the original forecast and work ranking.
        let active = active && (request.is_some() || !study.is_some_and(|m| m.turn_only));
        let mut least_excess = (f32::INFINITY, f32::INFINITY);
        let mut best = f32::INFINITY;
        let mut choice = None;
        let mut unfunded = false;
        let mut visit = |target: f32, helm: f32| {
            if let Some((score, f)) = evaluate(target, helm, false, request, active, None) {
                let excess = f.yaw_plan.map_or((0., 0.), YawPlan::rank);
                if score.is_finite()
                    && (excess < least_excess || (excess == least_excess && score < best))
                {
                    least_excess = excess;
                    best = score;
                    choice = Some(f);
                }
            } else {
                unfunded = true;
            }
            choice.map(|f| [f.wing_rad, f.helm_rad])
        };
        if energy.is_some() {
            // Preserve the requested turn. Optimizing the rudder purely
            // to reduce sail work could spend the whole horizon stalled.
            // Let slew and concurrent power limits act on both demands.
            let helm = requested_helm;
            let a = libm::atan2f(y, x);
            let lead = (a - dt * b.rate.clamp(-1.5, 1.5)).clamp(-1.57, 1.57);
            let theta = continuous.map_or(0., |f| f.offset(speed, speed_forward));
            // In recovery allow the shaft to approach the pressure
            // axis that produces forward thrust even in cross-flow.
            let stop = if aft {
                0.40
            } else {
                (0.5 * bearing.abs() + 0.15).clamp(0.58, 1.57)
            };
            let mut center = 0.;
            for goal in [
                0.,
                b.sail,
                out.sail,
                0.5 * bearing,
                lead + theta,
                lead - theta,
                feather,
                -0.3,
                -0.15,
                -0.075,
                0.075,
                0.15,
                0.3,
            ] {
                if let Some(pair) = visit(goal.clamp(-stop, stop), helm) {
                    center = pair[0];
                }
            }
            for step in [0.06, 0.03, 0.015, 0.0075] {
                let start = center;
                for direction in [-1., 1.] {
                    if let Some(pair) = visit((start + direction * step).clamp(-stop, stop), helm) {
                        center = pair[0];
                    }
                }
            }
        } else if let Some(f) = continuous {
            let a = libm::atan2f(y, x);
            let theta = f.offset(speed, speed_forward);
            // Leave half a control interval of angle authority on either
            // side of the wind-responsive bias. As steerage fades
            // both branches merge into the maximum-thrust axis.
            // Lead the apparent wind rotation by one command interval.
            let bias = (a - dt * b.rate.clamp(-1.5, 1.5))
                * (0.5 + 0.5 * (speed_forward / f.steerage_mps).clamp(0., 1.));
            let span = 0.5 * rig.wing_rate * dt;
            for sign in [-1., 1.] {
                let base = (bias + sign * theta).clamp(-1.57, 1.57);
                for helm in helms {
                    for delta in [-span, 0., span] {
                        visit((base + delta).clamp(-1.57, 1.57), helm);
                    }
                }
            }
            if let Some(center) = visit(
                (bias + theta * (b.sail - bias).signum()).clamp(-1.57, 1.57),
                out.rudder,
            ) {
                refine(center, |w, h| {
                    let base = bias + theta * (w - bias).signum();
                    visit(w.clamp(base - span, base + span).clamp(-1.57, 1.57), h)
                });
            }
        } else {
            for &target in &targets[..count] {
                for helm in helms {
                    visit(target, helm);
                }
            }
        }
        if unfunded {
            self.reserve_stop = true;
            return;
        }
        if let Some(f) = choice.filter(|_| request.is_some() && study.is_some_and(|m| m.audit)) {
            let mut rows = [Trace::default(); 2];
            for (index, trace) in rows.iter_mut().enumerate() {
                evaluate(
                    f.wing_rad.clamp(-1.57, 1.57),
                    f.helm_rad.clamp(-0.52, 0.52),
                    false,
                    None,
                    index == 1,
                    Some(trace),
                );
            }
            self.comparison = Some(rows);
        }
        self.forecast = choice;
        if let Some(f) = choice {
            out.sail = f.wing_rad.clamp(-1.57, 1.57);
            out.rudder = f.helm_rad.clamp(-0.52, 0.52);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn geometry() -> Rig {
        Rig {
            timing: None,
            flow: [0.; 2],
            surge_mass: 24.,
            drag: 2.7,
            height: 0.6,
            profile_drag: 0.02,
            stern: 0.45,
            blade: 0.2,
            root: 0.03,
            cg_height: -0.07,
            trim: 0.,
            turn_arm: 4.,
            ix: 2.,
            iz: 1.,
            moment_ratio: 0.3,
            pressure: 0.12,
            wing_rate: 1.4,
            helm_rate: 2.,
        }
    }

    fn sample_map() -> Appendages {
        Appendages {
            wing: [[0., 1., 0.1]; 180],
            water: 11.,
            lift_limit: 0.8,
            induced: 0.2,
            broadside: 1.1,
            slope: 4.4,
        }
    }

    #[test]
    fn stern_flow_controls_signed_rudder_response() {
        let model = sample_map();
        let rig = geometry();
        let helm =
            |angle, wet, x, y, rate, dt| model.rudder(rig, angle, wet, x, y, [0., 0., rate], dt);
        assert_eq!(helm(0.3, 0., 1., 0., 0., 0.1), 0.);
        assert_eq!(helm(0.3, 1., 0., 0., 0., 0.1), 0.);
        let forward = helm(0.1, 1., 1., 0., 0., 0.1);
        assert!(forward > 0. && forward < helm(0.1, 1., 1., 0., 0., 0.));
        assert_eq!(helm(-0.1, 1., 1., 0., 0., 0.1), -forward);
        assert_eq!(helm(0.1, 1., -1., 0., 0., 0.1), -forward);
        assert!(helm(0.1, 1., 1., 0., 1., 0.1) < 0.);
        assert_eq!(helm(0., 1., 1., rig.stern, 1., 0.1), 0.);
        assert!(helm(0.1, 0.5, 1., 0., 0., 0.1) < forward);
    }

    #[test]
    fn shaft_torque_and_transverse_force_are_distinct() {
        let mut model = sample_map();
        let rig = geometry();
        let full = model.sail(rig, 0., 1., 0.);
        assert!((full - rig.height * rig.moment_ratio - 0.1).abs() < 1e-5);
        assert_eq!(model.sail(rig, 0., 0., 0.), 0.);
        assert_eq!(model.sail(rig, 0., 2., 0.), 4. * full);
        model.wing[0] = [0., 0., -0.1];
        assert!((model.sail(rig, 0., -1., 1e-6) - model.sail(rig, 0., -1., -1e-6)).abs() < 0.0001);
    }

    fn assist() -> Assist {
        Assist {
            heading_rad: 0.23,
            steering_gain: 5.5,
            assist_weight: 1.5,
            flow_lead_s: None,
            moments: None,
        }
    }

    #[test]
    fn assist_requires_signed_shortfall_and_obeys_capture_and_immersion() {
        let rig = geometry();
        let a = assist();
        let yaw = YawBudget {
            work_limit_j: 0.035,
            turn_rate_rad_s: 0.5,
        };
        let ask = |error, rate, helm, wet, surge, t| {
            a.demand(rig, yaw, 0.6, 0.65, error, rate, helm, wet, surge, t, None)
        };
        // Same speed, same helm, only the exposed stern needs the wing.
        assert!(ask(1., 0., 0.4, 1., 0.9, 0.3).is_none());
        let weak = ask(1., 0., 0.4, 0.1, 0.9, 0.3).unwrap();
        assert!(weak.gap_nm > 0. && weak.rudder_nm > 0.);
        let mirror = ask(-1., 0., -0.4, 0.1, 0.9, 0.3).unwrap();
        assert_eq!(weak.gap_nm, -mirror.gap_nm);
        assert!(ask(0.22, 0., 0., 0., 0., 0.3).is_none());
        assert!(ask(1., 0.5, 0., 0., 0., 0.3).is_none());
        assert!(ask(1., 0.9, 0., 0., 0., 0.3).unwrap().gap_nm < 0.);
        assert_eq!(ask(1., 0., 0.4, 0., 1., 0.3).unwrap().rudder_nm, 0.);
        let backing = ask(1., 0., 0.4, 1., -0.5, 0.3).unwrap();
        assert!(backing.rudder_nm < 0. && backing.gap_nm > backing.required_nm);
        assert!(ask(1., 0., -0.4, 1., 1., 0.1).is_none());
        assert!(ask(1., 0., -0.4, 1., 1., 0.6).is_some());
    }

    #[test]
    fn assist_prefers_helpful_wing_moment_and_limits_competition_with_roll() {
        let rig = geometry();
        let a = assist();
        for gap in [-0.3, 0.3] {
            let cost = |sail| a.penalty(rig, 0.6, gap, sail, 0.5);
            assert!(cost(gap) < cost(0.) && cost(0.) < cost(-gap));
            assert!(cost(gap) < cost(2. * gap));
            assert!(cost(-100. * gap) <= a.assist_weight);
        }
    }

    #[test]
    fn slowdown_uses_distinct_navigation_epochs_and_rejects_gaps() {
        let mut history = FlowHistory::default();
        let mut b = Belief {
            nav_valid: true,
            nav_at_ms: 200,
            vx: 1.,
            ..Default::default()
        };
        assert_eq!(history.observe(&b), None);
        b.nav_at_ms += 100;
        b.vx = 0.9;
        assert!((history.observe(&b).unwrap() + 1.).abs() < 1e-5);
        assert_eq!(history.observe(&b), None);
        b.nav_at_ms += 200;
        assert_eq!(history.observe(&b), None);
        b.nav_at_ms -= 100;
        assert_eq!(history.observe(&b), None);
        b.nav_valid = false;
        assert_eq!(history.observe(&b), None);
        b.nav_valid = true;
        b.nav_at_ms += 100;
        assert_eq!(history.observe(&b), None);
        b.vx = f32::NAN;
        assert_eq!(history.observe(&b), None);
    }

    #[test]
    fn projected_water_flow_anticipates_loss_without_spending_a_reversal_at_speed() {
        let flow = FlowLead {
            decay_s: 0.45,
            residual: -1.,
            forward: 0.85,
            lateral: 0.2,
            spread: 0.05,
        };
        let a = Assist {
            flow_lead_s: Some(flow.decay_s),
            ..assist()
        };
        let rig = geometry();
        let yaw = YawBudget {
            work_limit_j: 0.035,
            turn_rate_rad_s: 0.5,
        };
        let speed = flow.speed(0.85, 1., 0., 0.6);
        assert!(speed < 0.65 && speed > 0.);
        assert!(a
            .demand(rig, yaw, 0.6, 0.65, 1., 0., 0.1, 1., speed, 0.6, None)
            .is_some());
        assert!(a
            .demand(rig, yaw, 0.6, 0.65, 1., 0., -0.1, 1., 0.85, 0.6, None)
            .is_none());
        let (c, s) = unit(0.3);
        assert!(flow.speed(0.85, c, s, 0.3) > flow.speed(0.85, c, -s, 0.3));
        assert_eq!(flow.speed(0.85, 1., 0., 0.), 0.85);
    }

    fn budget() -> Budget {
        Budget {
            peak_w: 5.,
            mean_w: 1.65,
            floor_w: 0.19,
            wing_w: 3.,
            helm_w: 2.25,
            hold_w: 0.35,
            hotel_w: 16.,
            recovery_wh: 12.,
        }
    }

    #[test]
    fn reserve_and_nonfinite_charge_cannot_fund_holding() {
        let b = budget();
        assert!(b.valid());
        for wh in [f32::NAN, f32::INFINITY, 12., 12.002] {
            assert!(b.allocate([0., 0.], geometry(), 0.1, 0.6, wh).is_none());
        }
        assert!(!Budget { mean_w: 0.53, ..b }.valid());
        assert!(!Budget {
            peak_w: f32::NAN,
            ..b
        }
        .valid());
        let (_, hold) = b.allocate([0., 0.], geometry(), 0.1, 0.6, 12.003).unwrap();
        assert!(!hold.clipped && (hold.mean_w - 0.54).abs() < 1e-6);
    }

    #[test]
    fn concurrent_travel_obeys_peak_and_integral_even_on_reversal() {
        let b = budget();
        for wing in [-3., -0.2, 0., 0.01, 0.14, 3.] {
            for helm in [-1., 0., 0.02, 0.2, 1.] {
                let (motion, d) = b.allocate([wing, helm], geometry(), 0.1, 0.6, 40.).unwrap();
                let [a, h] = motion;
                assert!(
                    a * wing >= 0.
                        && h * helm >= 0.
                        && a.abs() <= wing.abs()
                        && h.abs() <= helm.abs()
                );
                let mut joules = 0.;
                for k in 0..6 {
                    let on = |seconds: f32| (seconds * 10. - k as f32).clamp(0., 1.);
                    let w = 0.54 + 3. * on(a.abs() / 1.4) + 2.25 * on(h.abs() / 2.);
                    assert!(w <= b.peak_w + 1e-5);
                    joules += w * 0.1;
                }
                assert!((joules / 0.6 - d.mean_w).abs() < 1e-5 && d.mean_w <= b.mean_w + 1e-5);
            }
        }
        let (_, p) = b.allocate([0.14, 0.2], geometry(), 0.1, 0.6, 40.).unwrap();
        assert!(p.clipped && (p.peak_w - b.peak_w).abs() < 1e-5);
    }

    fn timing() -> Timing {
        Timing {
            position_s: 0.24,
            speed_s: 0.0355,
            backlash: 0.005,
            hold: 0.003,
            rate: 1.45,
        }
    }

    #[test]
    fn steerage_checks_each_step_and_prioritizes_joint_feasibility() {
        assert_eq!(YawPlan::deficit(1., 0.65, 0.65, 0.25), 0.);
        assert!(YawPlan::deficit(1., 0.65, 0.6, 0.25) > 0.);
        assert_eq!(YawPlan::deficit(-0.25, 0.65, 0.21, 0.5), 0.);
        assert!(YawPlan::deficit(-0.25, 0.65, 0.19, 0.5) > 0.);
        assert!(YawPlan::deficit(-0.25, 0.65, 0.64, 1.) > 0.);
        let plan = YawPlan {
            limit_j: 0.035,
            positive_j: 0.02,
            wing_reverse: false,
            helm_reverse: false,
            first_rad: [0.; 2],
            deficit_mps: Some(0.),
        };
        let slow = YawPlan {
            deficit_mps: Some(0.01),
            ..plan
        };
        assert!(plan.rank() < slow.rank());
        assert!(
            slow.rank()
                < YawPlan {
                    positive_j: 0.04,
                    ..plan
                }
                .rank()
        );
        assert_eq!(
            slow.rank(),
            YawPlan {
                deficit_mps: Some(0.03),
                ..slow
            }
            .rank()
        );
    }
    #[test]
    fn yaw_work_is_positive_only_and_turn_credit_expires() {
        let b = YawBudget {
            work_limit_j: 0.035,
            turn_rate_rad_s: 0.5,
        };
        assert!(b.valid());
        assert!(!YawBudget {
            work_limit_j: f32::NAN,
            ..b
        }
        .valid());
        assert!(!YawBudget {
            turn_rate_rad_s: -1.,
            ..b
        }
        .valid());
        assert_eq!(b.limit(2., 0., 0., 0.6), 0.035);
        assert_eq!(b.limit(2., 1., 0., 0.6), 0.285);
        assert_eq!(b.limit(2., -1., -0.6, 0.6), 0.035);
        for s in [-1., 1.] {
            assert_eq!(YawPlan::increment(s, -s, -s, 0.1), 0.);
            assert_eq!(YawPlan::increment(s, s, s, 0.1), 0.1);
            assert_eq!(YawPlan::increment(s, -s, s, 0.1), 0.05);
        }
    }

    #[test]
    fn reversal_coasts_then_takes_up_clearance_on_both_sides() {
        let p = timing();
        let dt = 0.01;
        for dir in [1., -1.] {
            let mut reverse = Shaft::new(0., dir, -dir, p);
            let mut tight = Shaft::new(0., dir, -dir, Timing { backlash: 0., ..p });
            let decay = expf(-dt / p.speed_s);
            for k in 0..10 {
                reverse.advance(p, -dir, dt, decay);
                tight.advance(p, -dir, dt, decay);
                if k == 0 {
                    assert!(reverse.angle * dir > 0. && reverse.gap == p.backlash);
                }
            }
            assert!(reverse.angle * dir < 0. && reverse.gap == 0.);
            assert!(((reverse.angle - tight.angle) * dir - p.backlash).abs() < 1e-5);
            assert_eq!(Shaft::new(0., dir, dir, p).gap, 0.);
            assert_eq!(Shaft::new(0., dir, -dir * p.hold, p).gap, 0.);
        }
    }

    #[test]
    fn shaft_history_uses_capture_time_and_drops_gaps() {
        let mut e = Encoders::default();
        let p = [timing(); 2];
        e.observe(Some(100), [0.; 2], p);
        e.observe(Some(200), [0.3, -0.3], p);
        assert_eq!(e.velocity, [p[0].rate, -p[1].rate]);
        e.observe(Some(200), [0.; 2], p);
        assert_eq!(e.velocity, [p[0].rate, -p[1].rate]);
        e.observe(Some(500), [0.; 2], p);
        assert_eq!(e.velocity, [0.; 2]);
        e.observe(None, [1.; 2], p);
        e.observe(Some(600), [1.; 2], p);
        assert_eq!(e.velocity, [0.; 2]);
    }

    #[test]
    fn pressure_limit_relaxes_for_lost_steerage() {
        let f = Feather {
            pressure_speed_mps: 6.5,
            steerage_mps: 0.65,
        };
        assert!(f.valid());
        assert_eq!(f.offset(4., 1.), 0.);
        assert_eq!(f.offset(10., -0.1), 0.);
        assert!(f.offset(10., 0.2) < f.offset(10., 0.65));
        assert!((f.offset(10., 1.).cos() - 0.65).abs() < 1e-5);
        assert!(!Feather {
            steerage_mps: f32::NAN,
            ..f
        }
        .valid());
        assert!(!Feather {
            pressure_speed_mps: 0.,
            ..f
        }
        .valid());
    }

    #[test]
    fn transverse_wing_can_damp_either_sign_and_exposes_conflicting_axes() {
        let rig = geometry();
        for dir in [-1., 1.] {
            let (_, heel) = rig.loads(0.3 * dir, 9., 0.);
            assert!(heel * dir < 0.);
            let cost = |p, rate| Feather::opposing_cost(heel, rig, 0., p, 0., rate);
            assert_eq!(cost(dir, -dir), 0.);
            assert!(cost(-dir, -dir) > 0.);
            assert!(cost(dir, dir) > 0.);
            assert!(cost(-dir, dir) > cost(dir, dir));
        }
    }

    #[test]
    fn continuous_search_refines_off_grid_and_respects_physical_stops() {
        for goal in [[0.123, -0.097], [-0.111, 0.079], [1.7, 0.65]] {
            let mut best = f32::INFINITY;
            let mut pair = [0.; 2];
            let start = if goal[0] > 1. { [1.53, 0.48] } else { [0., 0.] };
            refine(start, |w, h| {
                assert!(w.abs() <= 1.57 && h.abs() <= 0.52);
                let score = (w - goal[0]).powi(2) + (h - goal[1]).powi(2);
                if score < best {
                    best = score;
                    pair = [w, h];
                }
                Some(pair)
            });
            assert!((pair[0] - goal[0].clamp(-1.57, 1.57)).abs() < 0.025);
            assert!((pair[1] - goal[1].clamp(-0.52, 0.52)).abs() < 0.025);
        }
    }

    #[test]
    fn thrust_and_steering_follow_signed_flow() {
        let r = geometry();
        let straight = r.loads(0., 8., 0.);
        assert!(straight.0 > 0. && straight.1 == 0.);
        assert!(r.loads(0., -8., 0.).0 < 0.);
        assert!(r.loads(core::f32::consts::FRAC_PI_2, 8., 0.).0 < 0.05 * straight.0);
        let port = r.loads(0.25, 6., 1.);
        let starboard = r.loads(-0.25, 6., -1.);
        assert_eq!(port.0, starboard.0);
        assert_eq!(port.1, -starboard.1);
        assert_eq!(Rig::steering(0.), 0.);
        assert!(Rig::steering(-0.7) < 0.);
        assert_eq!(Rig::steering(-0.7), -Rig::steering(0.7));
    }

    #[test]
    fn reach_preserves_side_until_projected_turn_and_releases_final_capture() {
        let g = crate::Intent {
            end: 80.,
            corridor: 12.,
            limit: 18.,
            reserve: 2.,
        };
        let b = Belief {
            nav_valid: true,
            wind_from: core::f32::consts::PI,
            ..Default::default()
        };
        let h = |b: &Belief, side| reach_heading(b, &g, side, 0.01, 0.35);
        assert!((h(&b, -1.) - 0.35).abs() < 0.001);
        assert!((h(&b, 1.) + 0.35).abs() < 0.001);
        let before = Belief {
            y: 6.,
            vy: 0.5,
            ..b
        };
        assert!(h(&before, -1.) < 0.);
        assert!(h(&Belief { vy: -0.5, ..before }, 1.) < 0.);
        for changed in [
            Belief { x: 69., ..b },
            Belief { y: 12., ..b },
            Belief { wind_from: 0., ..b },
            Belief {
                nav_valid: false,
                ..b
            },
        ] {
            assert_eq!(h(&changed, -1.), 0.01);
        }
        assert_eq!(reach_heading(&b, &g, 1., 0.01, 0.), 0.01);
        assert!(!Reach {
            lead_s: f32::NAN,
            offset_deg: 20.
        }
        .valid());
        assert!(!Reach {
            lead_s: 0.4,
            offset_deg: 41.
        }
        .valid());
    }

    #[test]
    fn stern_rise_clips_the_projected_span() {
        let r = geometry();
        assert_eq!(r.immersed(0., 0., 0.), 1.);
        assert!((r.immersed(0., 0., 0.2) - 0.5).abs() < 1e-5);
        assert_eq!(r.immersed(0., 0., 0.35), 0.);
        assert!(r.immersed(0.4, 0., 0.) < r.immersed(-0.4, 0., 0.));
        assert!(r.immersed(0.4, 0.7, 0.) < r.immersed(0.4, 0., 0.));
        assert_eq!(r.immersed(0.4, 0.7, 0.), r.immersed(0.4, -0.7, 0.));
    }

    #[test]
    fn severe_roll_retains_the_held_target_peak() {
        assert_eq!(feedback_peak(1.2, 0.6, 0.7, 0.2), 1.2);
        assert_eq!(feedback_peak(1.2, -0.6, -0.7, -0.2), 1.2);
        assert!(feedback_peak(0.2, 0.01, 0., 0.) < 0.2);
    }
}

#[cfg(test)]
mod progress_tests {
    use super::*;
    use crate::guidance::{Tactics, TURN_MS};

    const POLICY: TurnPolicy = TurnPolicy {
        normal_s: 18,
        limit_s: 36,
        window_s: 4,
        gain_rad: 0.08,
    };

    fn turn(jibe: bool) -> Tactics {
        Tactics {
            started: Some(500),
            target: 3.1,
            jibe,
            ..Default::default()
        }
    }

    #[test]
    fn measured_progress_renews_but_cannot_reset_turn_age() {
        for jibe in [true, false] {
            let t = turn(jibe);
            let mut score = TurnProgress::default();
            for age in (100..=36_100).step_by(100) {
                // Wrapped heading crosses the +/- pi discontinuity.
                let yaw = angle(t.target + 1.8 - 0.00004 * age as f32);
                let limit = score.limit(POLICY, &t, age + 500, yaw, true);
                let expected = if age <= 18_000 {
                    18_000
                } else if age <= 22_000 {
                    22_000
                } else if age <= 26_000 {
                    26_000
                } else if age <= 30_000 {
                    30_000
                } else if age <= 34_000 {
                    34_000
                } else {
                    36_000
                };
                assert_eq!(limit, expected);
                assert_eq!(age <= limit, age <= 36_000);
            }
        }
    }

    #[test]
    fn turn_extension_requires_continuous_clearance_and_new_progress() {
        let t = turn(false);
        for (gap, gain, expected) in [
            (0, 0., TURN_MS),
            (0, -0.2, TURN_MS),
            (0, 0.07, TURN_MS),
            (0, 0.1, 22_000),
            (17_600, 0.1, TURN_MS),
        ] {
            let mut score = TurnProgress::default();
            for age in (14_100..=18_000).step_by(100) {
                score.limit(POLICY, &t, 500 + age, 2., age != gap);
            }
            assert_eq!(score.limit(POLICY, &t, 18_600, 2. + gain, true), expected);
            if expected > TURN_MS {
                for age in (18_200..=22_000).step_by(100) {
                    assert_eq!(
                        score.limit(POLICY, &t, 500 + age, 2. + gain, true),
                        expected
                    );
                }
                assert!(score.limit(POLICY, &t, 22_600, 2. + gain, true) < 22_100);
            }
        }
    }

    #[test]
    fn grant_never_survives_bad_sample_discontinuity_or_new_turn() {
        for (now, yaw, clear, start) in [
            (18_700, 2.3, false, 500),
            (18_700, f32::NAN, true, 500),
            (18_600, 2.3, true, 500),
            (18_500, 2.3, true, 500),
            (18_800, 2.3, true, 500),
            (18_700, 2.3, true, 18_700),
        ] {
            let mut score = TurnProgress::default();
            let mut t = turn(true);
            for age in (14_100..=18_000).step_by(100) {
                score.limit(POLICY, &t, 500 + age, 2., true);
            }
            assert_eq!(score.limit(POLICY, &t, 18_600, 2.2, true), 22_000);
            t.started = Some(start);
            assert_eq!(score.limit(POLICY, &t, now, yaw, clear), TURN_MS);
        }
    }
}
