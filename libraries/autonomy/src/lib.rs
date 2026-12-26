#![no_std]
//! Platform-neutral vessel control.
pub mod columbia;
mod current;
#[cfg(any(feature = "host", feature = "drive-health"))]
mod drive_health;
mod energy;
mod estimators;
pub mod geography;
pub mod guidance;
mod head_table;
mod navigation;
mod observation;
mod predictive;
pub mod region;
pub mod roll;
pub mod sonic;
#[cfg(feature = "host")]
pub mod stability;
mod survey;
pub use survey::{Beat, SurveySettings};
mod tracker;
mod wave;
pub use current::*;
#[cfg(any(feature = "host", feature = "drive-health"))]
pub use drive_health::*;
#[cfg(feature = "host")]
pub use energy::low_power_profile;
pub use energy::LowPowerControl;
pub use estimators::*;
use guidance::{Intent, Planner, Tactics};
use libm::{atan2f, cosf, hypotf, sinf};
pub use navigation::*;
pub use observation::*;
#[cfg(feature = "host")]
pub use tracker::{confidence_profile, contact_profile};
pub use tracker::{ContactEstimate, ContactTelemetry, TRACKS};
pub use wave::*;
pub fn angle(x: f32) -> f32 {
    atan2f(sinf(x), cosf(x))
}
fn unit(x: f32) -> (f32, f32) {
    (cosf(x), sinf(x))
}

#[repr(u8)]
#[derive(Copy, Clone, Default, PartialEq, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub enum Mode {
    #[default]
    Waiting,
    Sail,
    Tack,
    Jibe,
    Avoid,
    Drift,
    Finish,
    Retrieve,
    Boundary,
}
#[repr(u8)]
#[derive(Copy, Clone, Default, PartialEq, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub enum Fault {
    #[default]
    None,
    Reserve,
    Safety,
    Stale,
    Servo,
    Turn,
    Deadline,
    Domain,
    #[cfg(feature = "host")]
    Ingress,
    #[cfg(feature = "host")]
    Detector,
}

/// Local simulation only. Angles in radians, heading counterclockwise from east.
#[cfg(feature = "host")]
#[derive(Clone, Copy, Default, serde::Serialize, serde::Deserialize)]
#[serde(tag = "mode", deny_unknown_fields)]
pub enum Helm {
    #[default]
    Route,
    /// Internal state after a local stop. Never accept it in a trial schedule.
    #[serde(skip_deserializing)]
    Hold,
    Heading {
        yaw: f32,
    },
    Manual {
        rudder: f32,
        sail: f32,
    },
}

/// The only retained application state. Restart requires an explicit record.
#[derive(Default, Copy, Clone)]
pub struct Record {
    pub abort: Fault,
    pub lost: bool,
    pub finished: bool,
}
#[derive(Default, Copy, Clone, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Output {
    pub issued: u64,
    pub expires: u64,
    pub epoch: u32,
    pub mode: Mode,
    pub fault: Fault,
    pub sail: f32,
    pub rudder: f32,
    pub heading: f32,
}
impl Output {
    pub fn enabled(&self, now: u64, epoch: u32) -> bool {
        self.epoch == epoch
            && now >= self.issued
            && now < self.expires
            && matches!(
                self.mode,
                Mode::Sail | Mode::Tack | Mode::Jibe | Mode::Avoid | Mode::Boundary
            )
    }
}

/// Maximum command lifetime, also the passive tilt look-ahead.
pub(crate) const LEASE_MS: u64 = 150;

pub struct Controller {
    #[cfg(feature = "host")]
    pub stability: Option<stability::Pilot>,
    pub inputs: Receiver,
    pub record: Record,
    pub epoch: u32,
    pub tactics: Tactics,
    #[cfg(feature = "host")]
    pub helm: Helm,
    pub goal: Intent,
    pub planner: Planner,
    /// Horizontal support of an uncorrected fix, plus home datum uncertainty.
    /// A missing commissioning entry cannot establish a regional arrival.
    home_allowance_m: f32,
    /// Version 1 feedback proposal, restricted to the same belief as guidance.
    pub feedback: fn(&Belief, f32, bool, bool) -> (f32, f32),
    crescent: Option<guidance::Crescent>,
    loaded_rate: Option<f32>,
    wing_lag: Option<(u64, f32)>,
    armed: bool,
    previous: Output,
    arrival_ends_mission: bool,
    leg_valid_until_ms: Option<u64>,
    servo_since: Option<u64>,
    avoiding: Option<(u64, f32)>,
    prediction: Option<predictive::Passing>,
    economy: Option<energy::Economy>,
    low_power: Option<LowPowerControl>,
    survey: Option<(SurveySettings, survey::Survey)>,
    maneuver: survey::Maneuver,
    pub tack_assists: u32,
    last_assist: Option<u64>,
    plan: guidance::CourseMemory,
    #[cfg(feature = "host")]
    activity: Activity,
    estimators: Estimators,
    #[cfg(feature = "host")]
    effects: Effects,
    drift: CurrentEstimator,
    lone_alert: Option<(u64, u64)>,
    empty_scans: u8,
    last: Option<u64>,
}
impl Controller {
    pub fn new(epoch: u32, record: Option<Record>, goal: Intent, planner: Planner) -> Self {
        Self {
            #[cfg(feature = "host")]
            stability: None,
            inputs: Receiver::default(),
            record: record.unwrap_or(Record {
                abort: Fault::Safety,
                lost: true,
                finished: false,
            }),
            epoch,
            tactics: Tactics::default(),
            #[cfg(feature = "host")]
            helm: Helm::Route,
            goal,
            planner,
            home_allowance_m: f32::NAN,
            feedback: guidance::track,
            crescent: None,
            loaded_rate: None,
            wing_lag: None,
            armed: false,
            previous: Output::default(),
            arrival_ends_mission: true,
            leg_valid_until_ms: None,
            servo_since: None,
            avoiding: None,
            prediction: None,
            economy: None,
            low_power: None,
            survey: None,
            maneuver: survey::Maneuver::default(),
            tack_assists: 0,
            last_assist: None,
            plan: guidance::CourseMemory::default(),
            #[cfg(feature = "host")]
            activity: Activity::default(),
            estimators: Estimators::default(),
            #[cfg(feature = "host")]
            effects: Effects::default(),
            drift: CurrentEstimator::default(),
            lone_alert: None,
            empty_scans: 0,
            last: None,
        }
    }
    /// Bind the uncorrected receiver arm from CG in forward/left/up metres.
    /// Supply the horizontal uncertainty of the surveyed home in the same
    /// coordinates. A home derived from an earlier receiver fix would also
    /// require that fix's own offset and uncertainty. Invalid inputs fail shut.
    pub fn with_home_reference(mut self, arm: [f32; 3], home_error_m: f32) -> Self {
        self.home_allowance_m = guidance::home_allowance(arm, home_error_m);
        self
    }
    /// Apply the same reference and navigation uncertainty at both ends of
    /// a regional mission. The center must use the commissioned chart frame.
    pub fn inside_disk(&self, belief: &Belief, now: u64, center: [f32; 2], radius_m: f32) -> bool {
        let mut b = *belief;
        b.x -= center[0];
        b.y -= center[1];
        radius_m.is_finite() && guidance::confirmed_home(&b, now, radius_m - self.home_allowance_m)
    }
    /// Select the transverse installation before the first control cycle.
    pub fn with_crescent(mut self) -> Self {
        self.feedback = guidance::crescent_track;
        self.crescent = Some(guidance::Crescent::default());
        self
    }
    /// Select solved V1 attitude for an explicit comparison at construction.
    /// A V2 flight never downgrades itself on receiving an old packet.
    pub fn with_legacy_navigation(mut self) -> Self {
        self.inputs = Receiver::legacy();
        self.estimators = Estimators::default();
        self
    }
    /// Opt into the V2 observer comparison at construction. The estimator
    /// family does not grant authority or select a different sailing policy.
    pub fn with_estimation_trial(self) -> Self {
        self.with_estimators(Estimators::trial())
    }
    /// Select independent V2 alternatives before the first packet. A V1
    /// comparison remains V1. A tracker cannot enable a predictive policy.
    pub fn with_estimators(mut self, selection: Estimators) -> Self {
        if self.inputs.select_wave(selection.wave) {
            self.estimators = selection;
        }
        self
    }
    #[cfg(feature = "host")]
    pub fn effects(&self) -> Effects {
        self.effects
    }
    /// Fixed-capacity diagnostic view of the predictive tracker's own state.
    pub fn contacts(&self, now: u64) -> ContactTelemetry {
        self.prediction
            .as_ref()
            .map(|p| p.telemetry(now))
            .unwrap_or_default()
    }
    /// Configure a measured loaded shaft rate in rad/s before arming.
    pub fn with_upwind(mut self, rate: f32) -> Self {
        if !rate.is_finite() || rate <= 0. {
            self.inhibit(Fault::Safety);
            return self;
        }
        self.loaded_rate = Some(rate);
        self.tactics.settle_tack = true;
        self.planner = guidance::upwind;
        self.with_crescent()
    }
    /// Opt-in bounded contact prediction on the timed transverse installation.
    pub fn with_predictive(mut self, rate: f32) -> Self {
        self = self.with_upwind(rate);
        self.prediction = Some(predictive::Passing::default());
        self
    }
    /// Enable steady-sailing command shaping on the predictive controller.
    pub fn with_economy(mut self, rate: f32) -> Self {
        self = self.with_predictive(rate);
        self.economy = Some(energy::Economy::default());
        self
    }
    /// Require a separate local report on the W105 health trial.
    #[cfg(any(feature = "host", feature = "drive-health"))]
    pub fn with_drive_health(mut self) -> Self {
        self.inputs
            .drive_health
            .get_or_insert_with(DriveHealth::default);
        self
    }
    /// Trial selector on V2 economy jobs. Selection never enables the
    /// economy controller by itself or alters arming conditions.
    pub fn with_low_power_control(mut self, policy: LowPowerControl) -> Self {
        self.low_power = Some(policy);
        self
    }
    /// Apply the optional H1 study only on a timed economy installation.
    pub fn with_survey(mut self, p: SurveySettings) -> Self {
        if !p.valid() || self.economy.is_none() {
            self.inhibit(Fault::Safety);
        } else {
            self.survey = Some((p, survey::Survey::default()));
        }
        self
    }
    /// Work of the most recent platform grant, for host power analysis.
    #[cfg(feature = "host")]
    pub fn activity(&self) -> Activity {
        self.activity
    }

    /// Admit a preplanned leg using its own device-clock expiry.
    #[cfg(feature = "host")]
    pub fn with_leg_expiry(mut self, expiry_ms: u64) -> Self {
        self.leg_valid_until_ms = Some(expiry_ms);
        self
    }

    /// Invalidate only route-local guidance after an admitted objective
    /// change. Safety latches, maneuver timers and history survive.
    #[cfg(feature = "host")]
    pub fn redirect(&mut self, end: f32) {
        self.goal.end = end;
        self.plan = guidance::CourseMemory::default();
        if let Some((_, state)) = &mut self.survey {
            *state = survey::Survey::default();
        }
    }
    /// Withdraw the current grant and forget maneuver intent. Keep the
    /// estimator, energy, watch, first fault and retained safety record live.
    #[cfg(feature = "host")]
    pub fn hold(&mut self, now: u64) -> Output {
        self.helm = Helm::Hold;
        self.redirect(0.);
        self.tactics.started = None;
        self.tactics.target = 0.;
        self.tactics.side = 0.;
        self.tactics.jibe = false;
        self.maneuver = survey::Maneuver::default();
        self.previous = Output {
            mode: if self.record.lost || self.record.abort != Fault::None {
                Mode::Retrieve
            } else {
                Mode::Drift
            },
            fault: self.record.abort,
            epoch: self.epoch,
            issued: now,
            expires: now,
            ..Output::default()
        };
        self.previous
    }
    fn route(
        &mut self,
        b: &Belief,
        scan: &Packet,
        now: u64,
        goal: &Intent,
        home: bool,
        #[cfg(feature = "host")] charted: bool,
    ) -> bool {
        let may_reuse = !home
            && self.low_power == Some(LowPowerControl::Adaptive)
            && self.economy.is_some()
            && self.previous.mode == Mode::Sail
            && self.tactics.started.is_none()
            && scan.count == 0
            && timely_scan(scan, now)
            && b.nav_valid
            && b.heave_m(now).is_some();
        if may_reuse && self.plan.reusable(b, goal, self.tactics.target, now) {
            return true;
        }
        let planning = self.tactics.started.is_none();
        #[cfg(feature = "host")]
        {
            self.activity.planning = planning;
        }
        let planner = if home {
            guidance::recover
        } else if self.survey.as_ref().is_some_and(|(p, _)| p.home) {
            guidance::home
        } else {
            self.planner
        };
        #[cfg(feature = "host")]
        let offset = self
            .stability
            .as_ref()
            .and_then(|p| p.trial.reach)
            .filter(|_| {
                !home
                    && self.survey.as_ref().is_none_or(|(p, _)| !p.home)
                    && scan.count == 0
                    && timely_scan(scan, now)
                    && self.inputs.wind_anchor(now)
                    && self.inputs.fresh(WIND, now)
            })
            .map_or(0., |p| p.offset_deg.to_radians());
        #[cfg(feature = "host")]
        let planner = |b: &Belief, g: &Intent, side: f32| {
            planner(b, g, side).map(|h| stability::reach_heading(b, g, side, h, offset))
        };
        // A longer turn must still pass the live chart's drift and commanded
        // sweeps, return energy check and actuator grant below on every tick.
        #[cfg(feature = "host")]
        let limit = self
            .stability
            .as_mut()
            .and_then(|pilot| {
                let p = pilot.trial.progress?;
                let clear = charted
                    && !home
                    && self
                        .survey
                        .as_ref()
                        .is_none_or(|(settings, _)| !settings.home)
                    && b.nav_valid
                    && self.inputs.wind_anchor(now)
                    && self.inputs.fresh(WIND, now)
                    && scan.count == 0
                    && timely_scan(scan, now);
                Some(pilot.turn.limit(p, &self.tactics, now, b.yaw, clear))
            })
            .unwrap_or(guidance::TURN_MS);
        #[cfg(not(feature = "host"))]
        let limit = guidance::TURN_MS;
        let ok = self.tactics.guide_with_limit(b, goal, planner, now, limit);
        if self.low_power == Some(LowPowerControl::Adaptive) {
            self.plan
                .record(b, now, ok && planning && self.tactics.started.is_none());
        }
        ok
    }
    pub fn inhibit(&mut self, f: Fault) {
        if self.record.abort == Fault::None {
            self.record.abort = f;
        }
        self.record.lost = true;
        self.tactics.started = None;
        self.avoiding = None;
        if let Some(p) = &mut self.prediction {
            *p = predictive::Passing::default();
        }
    }
    pub fn step(&mut self, now: u64) -> Output {
        self.step_chart(now, None)
    }
    fn step_chart(
        &mut self,
        now: u64,
        geo: Option<(&mut geography::Navigator, &geography::Chart)>,
    ) -> Output {
        #[cfg(feature = "host")]
        if let Some(watch) = self.inputs.water_watch {
            if watch.confirmed {
                self.inhibit(Fault::Ingress);
            } else if watch.last != Some(now) {
                self.inhibit(Fault::Detector);
            }
        }
        let mut b = self.inputs.at(now);
        if self.estimators.current == CurrentMode::Trial {
            b.current = self.drift.observe(&b, now, self.inputs.fresh(WIND, now));
            self.inputs.estimate.current = b.current;
        }
        // The monitor's wave forecast is for diagnostics only. Neither
        // adaptive route reuse nor the actuator filter can consume it.
        self.inputs.trim_observation(&mut b, now);
        #[cfg(feature = "host")]
        let mut protection = self.goal.reserve;
        #[cfg(feature = "host")]
        let mut assist_route = false;
        let mut unload = 0.;
        let mut out = Output {
            epoch: self.epoch,
            issued: now,
            expires: now.saturating_add(LEASE_MS),
            ..Output::default()
        };
        if self
            .last
            .is_some_and(|last| now <= last || now - last > LEASE_MS)
        {
            self.inhibit(Fault::Deadline);
        }
        self.last = Some(now);
        if self.leg_valid_until_ms.is_some_and(|expiry| now >= expiry) {
            self.inhibit(Fault::Deadline);
        }
        if self.inputs.denied
            || !self.goal.reserve.is_finite()
            || self.goal.reserve <= 0.
            || !self.goal.limit.is_finite()
            || self.goal.limit <= 0.
            || !self.goal.end.is_finite()
        {
            self.inhibit(Fault::Safety);
        }
        if self
            .inputs
            .minimum_wh
            .is_some_and(|wh| wh <= self.goal.reserve)
        {
            self.inhibit(Fault::Reserve);
        }
        if self.armed
            && (!self.inputs.fresh(STATUS, now)
                || !self.inputs.fresh(SCAN, now)
                || !self.inputs.attitude_fresh(now))
        {
            self.inhibit(Fault::Safety);
        }
        if self.inputs.fresh(IMU, now) && b.outside_tilt() {
            self.inhibit(Fault::Domain);
        }
        // A lost fix removes sailing authority. An escape from the study domain
        // without a fix cannot be excluded, so active runs request team retrieval.
        if self.armed && !self.inputs.fresh(GNSS, now) {
            self.inhibit(Fault::Stale);
        }
        #[cfg(any(feature = "host", feature = "drive-health"))]
        if self
            .inputs
            .drive_health
            .as_mut()
            .is_some_and(|h| h.expired_or_faulted(now, self.armed))
        {
            self.inhibit(Fault::Servo);
        }
        #[cfg(feature = "host")]
        let holding = matches!(self.helm, Helm::Hold);
        #[cfg(not(feature = "host"))]
        let holding = false;
        let coasting = self.inputs.sonic.load.is_some_and(|p| p.coasting);
        let load_inputs = self.inputs.wind_anchor(now)
            && self.inputs.fresh(STATUS, now)
            && self.record.abort == Fault::None
            && !self.record.lost
            && !self.record.finished;
        self.inputs.sonic.assess(now, &b, load_inputs);
        // Correct the local feedback copy during a loaded excursion. Keep
        // the observation and its stamp intact for health and reporting.
        if self.inputs.fresh(WIND, now) {
            if let Some(load) = self.inputs.sonic.load.filter(|p| p.high) {
                b.apparent = load.rig_from_rad;
                b.apparent_speed_mps = load.rig_speed_mps;
            }
        }
        if !holding && self.inputs.all(now) && self.record.abort == Fault::None && !self.record.lost
        {
            self.armed = true;
            let active = self.previous.enabled(now, self.epoch);
            let error = self.previous.sail - b.sail;
            // A healthy rate-limited shaft can lag a step longer than 3.5 s.
            // Require measured progress in the requested direction. Never let
            // sail progress reset an independent rudder tracking fault.
            if let Some(rate) = self.loaded_rate {
                if active && error.abs() > 0.22 {
                    let (t, start) = *self.wing_lag.get_or_insert((now, b.sail));
                    if (b.sail - start) * error.signum() > (rate * 0.5).clamp(0.05, 0.18) {
                        self.wing_lag = Some((now, b.sail));
                    } else if now - t >= 3500 {
                        self.inhibit(Fault::Servo);
                    }
                } else {
                    self.wing_lag = None;
                }
            }
            if active
                && ((self.loaded_rate.is_none() && error.abs() > 0.22)
                    || (b.rudder - self.previous.rudder).abs() > 0.24)
            {
                if now - *self.servo_since.get_or_insert(now) >= 3500 {
                    self.inhibit(Fault::Servo);
                }
            } else {
                self.servo_since = None;
            }
            if self.record.abort == Fault::None {
                let scan = self.inputs.scan().unwrap();
                if let Some(p) = &mut self.prediction {
                    self.avoiding = p
                        .update(
                            scan,
                            now,
                            &b,
                            &self.goal,
                            (self.estimators.tracking != TrackingMode::Baseline)
                                .then_some(&self.inputs),
                            self.estimators.tracking == TrackingMode::Guarded,
                        )
                        .map(|h| (now, h));
                    if self.avoiding.is_some() {
                        self.planner = guidance::returning;
                    }
                } else {
                    if let Some(h) = guidance::avoid(scan, now, &b) {
                        if self.avoiding.is_none_or(|(until, _)| now > until) {
                            // Finish an evasive turn on a sailable course, in
                            // the requested direction. A target in irons can
                            // take away the steerage needed to pass astern.
                            let h = if self.loaded_rate.is_some()
                                && b.wind_from.abs() <= 1.15
                                && angle(h - b.wind_from).abs() < 0.65
                            {
                                angle(
                                    b.wind_from
                                        + guidance::UPWIND_CLOSE * angle(h - b.yaw).signum(),
                                )
                            } else {
                                h
                            };
                            // Host experiment. Change only the initial proposal.
                            #[cfg(all(feature = "encounter-trial", feature = "host"))]
                            let h = if self.loaded_rate.is_some() && scan.count == 1 {
                                guidance::passing_trial(scan, now, &b, h)
                            } else {
                                h
                            };
                            self.avoiding = Some((now + 11500, h));
                            self.lone_alert = if self.loaded_rate.is_some()
                                && b.wind_from.abs() <= 1.15
                                && scan.count == 1
                                && now - scan.capture < 500
                            {
                                Some((scan.capture, scan.capture))
                            } else {
                                None
                            };
                            self.empty_scans = 0;
                        } else if let Some((until, old)) = self.avoiding {
                            self.avoiding = Some((until.max(now + 3500), old));
                        }
                    }
                    // Respond immediately. Only a solitary report can clear
                    // early, following six distinct, healthy empty scans over
                    // at least three seconds. A gap or a whole scan of latency
                    // retains the ordinary hold, as does any corroboration.
                    if let Some((first, last)) = self.lone_alert {
                        if scan.capture > last {
                            if scan.count > 0
                                || scan.capture - last > 500
                                || now - scan.capture >= 500
                            {
                                self.lone_alert = None;
                            } else {
                                self.lone_alert = Some((first, scan.capture));
                                self.empty_scans = self.empty_scans.saturating_add(1);
                                if self.empty_scans >= 6 && scan.capture - first >= 3000 {
                                    self.avoiding = None;
                                    self.lone_alert = None;
                                }
                            }
                        }
                    }
                }
                let mut local_goal = self.goal;
                // Tactics see the active track as +X. Estimation, collision,
                // manual helm, the guard and feedback all remain in ENU.
                let mut track = b;
                let mut course = 0.;
                let mut finish = [self.goal.end, 0.];
                let mut home = false;
                if let Some((nav, map)) = geo.as_ref() {
                    if let Some((a, d, target)) = map.leg(&b) {
                        finish = target;
                        // Only the final regional leg to the launch point is
                        // a recovery approach. Keep intermediate chart legs.
                        home = target == [0., 0.] && d == target;
                        course = atan2f(d[1] - a[1], d[0] - a[0]);
                        local_goal.end = hypotf(d[1] - a[1], d[0] - a[0]);
                        let (c, s) = unit(course);
                        track.x = (b.x - a[0]) * c + (b.y - a[1]) * s;
                        track.y = -(b.x - a[0]) * s + (b.y - a[1]) * c;
                        track.vx = b.vx * c + b.vy * s;
                        track.vy = -b.vx * s + b.vy * c;
                        track.yaw = angle(b.yaw - course);
                        track.wind_from = angle(b.wind_from - course);
                    }
                    local_goal.corridor =
                        map.tack_corridor(&track, self.goal.corridor, nav.log.stage_m);
                }
                let projected = track.y + 60. * track.vy;
                let emergency = self.avoiding.filter(|(until, _)| now <= *until);
                if (home && !self.home_allowance_m.is_finite())
                    || track.y.abs() >= self.goal.limit
                    || (projected.abs() >= self.goal.limit
                        && emergency.is_some_and(|(_, h)| sinf(h - course) * projected >= 0.))
                {
                    self.inhibit(Fault::Domain);
                } else if let Some((_, h)) = emergency {
                    self.tactics.started = None;
                    if self.loaded_rate.is_some() && b.wind_from.abs() <= 1.15 {
                        self.tactics.side = angle(h - b.wind_from).signum();
                        self.tactics.target = h;
                    }
                    out.heading = h;
                    out.mode = Mode::Avoid;
                } else if projected.abs() >= self.goal.limit {
                    self.tactics.started = None;
                    out.heading = angle(course - projected.signum() * 0.8);
                    out.mode = Mode::Boundary;
                } else if self.helm_target(b.yaw).is_none()
                    && hypotf(finish[0] - b.x, finish[1] - b.y) <= 3.0
                    && (!home || self.inside_disk(&b, now, [0.; 2], 3.0))
                {
                    self.record.finished = self.arrival_ends_mission;
                    out.mode = Mode::Finish;
                } else if let Some(target) = self.helm_target(b.yaw) {
                    self.tactics.started = None;
                    self.tactics.side = 0.;
                    self.tactics.target = target;
                    out.mode = Mode::Sail;
                    out.heading = target;
                } else if !{
                    if course != 0. {
                        self.tactics.target = angle(self.tactics.target - course);
                    }
                    #[cfg(feature = "host")]
                    {
                        assist_route = geo.is_some()
                            && !home
                            && self.survey.as_ref().is_none_or(|(p, _)| !p.home);
                    }
                    let valid = self.route(
                        &track,
                        &scan,
                        now,
                        &local_goal,
                        home,
                        #[cfg(feature = "host")]
                        geo.is_some(),
                    );
                    if course != 0. {
                        self.tactics.target = angle(self.tactics.target + course);
                    }
                    valid
                } {
                    self.inhibit(Fault::Turn);
                } else {
                    out.heading = self.tactics.target;
                    out.mode = if self.tactics.started.is_none() {
                        Mode::Sail
                    } else if self.tactics.jibe {
                        Mode::Jibe
                    } else {
                        Mode::Tack
                    };
                }
                #[cfg(feature = "host")]
                {
                    self.activity.control = true;
                }
                let steering = self.helm_target(b.yaw).is_some();
                if let Some((p, state)) = &mut self.survey {
                    if steering {
                        *state = survey::Survey::default();
                    } else {
                        if course != 0. {
                            out.heading = angle(out.heading - course);
                        }
                        state.guide(
                            *p,
                            &track,
                            &local_goal,
                            &mut out,
                            scan.count == 0 && timely_scan(&scan, now),
                        );
                        if course != 0. {
                            out.heading = angle(out.heading + course);
                        }
                        unload = out.sail;
                    }
                }
                if let Some((navigator, map)) = geo {
                    if let Err(fault) = navigator.guard(
                        map,
                        &b,
                        now,
                        self.goal.end,
                        self.goal.reserve,
                        steering,
                        &mut out,
                    ) {
                        self.inhibit(fault);
                    }
                    #[cfg(feature = "host")]
                    {
                        protection += navigator.log.return_wh + navigator.log.outward_wh;
                    }
                }
                let proposal = (self.feedback)(
                    &b,
                    out.heading,
                    self.tactics.started.is_some(),
                    self.tactics.jibe,
                );
                let (sail, rudder) = if proposal.0.is_finite() && proposal.1.is_finite() {
                    proposal
                } else {
                    self.tactics.fallback += 1;
                    guidance::track(
                        &b,
                        out.heading,
                        self.tactics.started.is_some(),
                        self.tactics.jibe,
                    )
                };
                let sail = match (&mut self.crescent, self.loaded_rate) {
                    (Some(trim), Some(rate)) if b.wind_from.abs() <= 1.15 => trim.timed(&b, rate),
                    (Some(trim), _) => trim.trim(&b),
                    _ => sail,
                };
                out.sail = sail.clamp(-1.57, 1.57);
                out.rudder = rudder.clamp(-0.52, 0.52);
            }
        } else if self.armed {
            self.tactics.started = None;
            out.mode = Mode::Drift;
            // Withdraw actuator authority on any sensing gap. The fleet
            // trial may monitor a short passive recovery after a gust.
            // Otherwise record the projection and latch retrieval.
            if let Some((nav, map)) = geo {
                if !self.record.finished && !self.inputs.all(now) && nav.log.reason == 0 {
                    let located = self.inputs.fresh(GNSS, now) && self.inputs.attitude_fresh(now);
                    // The virtual fleet can await a delayed gust observation
                    // passively. Never route, trim, count dwell or renew a
                    // grant in this branch. A lost anchor still latches.
                    #[cfg(feature = "host")]
                    let route = matches!(self.helm, Helm::Route);
                    #[cfg(not(feature = "host"))]
                    let route = false;
                    let wait = route
                        && located
                        && !self.inputs.fresh(WIND, now)
                        && self
                            .inputs
                            .sonic
                            .load
                            .is_some_and(|p| p.tilt_clear && (p.high || coasting))
                        && (coasting
                            || (matches!(self.previous.mode, Mode::Sail | Mode::Jibe)
                                && self.previous.enabled(now, self.epoch)))
                        && self.inputs.fresh(SCAN, now)
                        && self
                            .inputs
                            .scan()
                            .is_some_and(|p| p.count == 0 && timely_scan(&p, now))
                        && self.avoiding.is_none_or(|(until, _)| now > until)
                        && b.wh > self.goal.reserve + nav.log.return_wh + nav.log.outward_wh;
                    if wait {
                        let f = nav.drift_check(map, Some(&b), now);
                        if f == Fault::None {
                            if let Some(p) = &mut self.inputs.sonic.load {
                                p.coasting = true;
                            }
                        } else {
                            self.inhibit(f);
                        }
                    } else {
                        let f = nav.inhibited(map, located.then_some(&b), now);
                        self.inhibit(f);
                    }
                } else if holding && self.record.abort == Fault::None && !self.record.lost {
                    let fault = nav.drift_check(map, b.nav_valid.then_some(&b), now);
                    if fault != Fault::None {
                        self.inhibit(fault);
                    }
                }
            }
        }
        if self.record.finished {
            out.mode = Mode::Finish;
        }
        #[cfg(feature = "host")]
        if out.mode == Mode::Finish && !self.arrival_ends_mission {
            // A point arrival ends this grant, leaving the device available
            // for another order. Retained safety state is untouched.
            self.hold(now);
        }
        if self.record.lost || self.record.abort != Fault::None {
            out.mode = Mode::Retrieve;
            out.fault = self.record.abort;
        }
        if !out.enabled(now, self.epoch) {
            if let Some((_, state)) = &mut self.survey {
                *state = survey::Survey::default();
            }
            if let Some(trim) = self.crescent.as_mut() {
                *trim = guidance::Crescent::default();
            }
            out.rudder = 0.;
            out.sail = 0.;
        }
        let mut _decision = energy::Decision::Unfiltered;
        #[cfg(feature = "host")]
        let manual = out.mode == Mode::Sail && matches!(self.helm, Helm::Manual { .. });
        #[cfg(not(feature = "host"))]
        let manual = false;
        if let Some(filter) = &mut self.economy {
            // A delayed track leaves less time to correct a changed approach.
            // Restore the reference commands if delivery is a scan period
            // behind, or a capture is overdue. Packet health is checked above.
            if let Some(scan) = self
                .inputs
                .scan()
                .filter(|p| !manual && timely_scan(p, now) && out.enabled(now, self.epoch))
            {
                let confirmed = self.prediction.as_ref().is_some_and(|p| p.corroborated());
                filter.low_power = self.low_power.filter(|_| b.nav_valid && scan.count == 0);
                _decision = filter.apply(
                    &b,
                    &mut out,
                    self.loaded_rate.unwrap_or(0.),
                    self.goal.end,
                    confirmed,
                );
                #[cfg(feature = "host")]
                {
                    self.activity.damped = filter.damped;
                }
            } else {
                *filter = energy::Economy::default();
            }
        }
        if unload != 0. && out.mode == Mode::Sail && out.enabled(now, self.epoch) {
            out.sail = (out.sail + unload).clamp(-1.57, 1.57);
        }
        // Seek shaft neutral on the original side of the wind. The
        // tactic's deadline and retrieval latch continue uninterrupted.
        if out.mode == Mode::Tack
            && self
                .survey
                .as_ref()
                .is_some_and(|(p, _)| p.approach && !p.suppress_assist)
            && self
                .tactics
                .started
                .is_some_and(|t| (1500..9500).contains(&(now - t)))
            && b.nav_valid
            && b.heave_m(now).is_some()
            && self
                .inputs
                .scan()
                .is_some_and(|s| s.count == 0 && timely_scan(&s, now))
            && angle(b.yaw - b.wind_from) * self.tactics.side < 0.
            && b.rate * self.tactics.side < 0.22
        {
            if self.last_assist != self.tactics.started {
                self.tack_assists += 1;
                self.last_assist = self.tactics.started;
            }
            out.sail = 0.;
        }
        if let Some((p, _)) = &self.survey {
            if out.enabled(now, self.epoch) && self.helm_target(b.yaw).is_none() {
                self.maneuver.apply(
                    *p,
                    &b,
                    &mut out,
                    self.inputs.scan().as_ref(),
                    self.tactics.started,
                    &self.goal,
                );
            } else {
                self.maneuver = survey::Maneuver::default();
            }
        }
        #[cfg(feature = "host")]
        if out.mode == Mode::Sail && out.enabled(now, self.epoch) {
            if let Helm::Manual { rudder, sail } = self.helm {
                out.rudder = rudder.clamp(-0.52, 0.52);
                out.sail = sail.clamp(-1.57, 1.57);
            }
        }
        // A downwind turn does not remove the gust load on the rig.
        let gust_jibe = out.mode == Mode::Jibe
            && self
                .inputs
                .sonic
                .solution
                .zip(self.inputs.sonic.mount)
                .is_some_and(|(s, m)| m.motion && s.gust >= m.gust_mps);
        if !manual
            && (out.mode == Mode::Sail || gust_jibe)
            && out.enabled(now, self.epoch)
            && self.inputs.fresh(WIND, now)
        {
            if let Some(sail) = self.inputs.sonic.ease(now, &b, out.sail) {
                out.sail = sail;
            }
        }
        #[cfg(feature = "host")]
        if let Some(pilot) = &mut self.stability {
            let can_assist = assist_route
                && pilot.trial.assist.is_some()
                && b.heave_m(now).is_some()
                && self.inputs.wind_anchor(now);
            let eligible = !manual
                && (matches!(out.mode, Mode::Sail | Mode::Jibe)
                    || (can_assist && out.mode == Mode::Tack))
                && out.enabled(now, self.epoch)
                && self.inputs.all(now)
                && self.record.abort == Fault::None
                && !self.record.lost
                && self.avoiding.is_none_or(|(until, _)| now > until)
                && self
                    .inputs
                    .scan()
                    .is_some_and(|p| p.count == 0 && timely_scan(&p, now));
            pilot.step(
                now,
                &self.inputs,
                &b,
                &mut out,
                eligible,
                b.wh - protection,
                can_assist,
            );
            if pilot.reserve_stop {
                self.inhibit(Fault::Reserve);
                out.expires = now;
                out.sail = 0.;
                out.rudder = 0.;
                out.mode = Mode::Retrieve;
                out.fault = self.record.abort;
            }
        }
        #[cfg(feature = "host")]
        self.effects.observe(self.previous, out, _decision);
        self.previous = out;
        out
    }
    #[inline]
    fn helm_target(&self, _yaw: f32) -> Option<f32> {
        #[cfg(feature = "host")]
        return match self.helm {
            Helm::Heading { yaw } => Some(yaw),
            Helm::Manual { .. } => Some(_yaw),
            Helm::Route | Helm::Hold => None,
        };
        #[cfg(not(feature = "host"))]
        None
    }
}

/// Adapters deliver only due packets. A late completion suppresses dispatch.
pub trait Platform {
    fn now_ms(&self) -> u64;
    fn receive(&mut self) -> Option<Packet>;
    fn dispatch(&mut self, output: Output, record: Record);
    /// Independent physical motion-permission line (normally asserted).
    fn motion_permitted(&self) -> bool {
        true
    }
    /// Read an admitted local control order from the device mailbox.
    #[cfg(feature = "host")]
    fn take_local_order(&mut self) -> Option<LocalOrder> {
        None
    }
}

#[cfg(feature = "host")]
#[derive(Clone, Copy)]
pub struct LocalOrder {
    pub helm: Helm,
    /// Commands to a point leave the vessel available. A recovery arrival
    /// can end the mission.
    pub finish_mission: bool,
    /// Set only when the command has already passed route admission.
    pub route_distance_m: Option<f32>,
}

#[cfg(feature = "host")]
pub fn apply_local_order(c: &mut Controller, p: &mut impl Platform) {
    if let Some(order) = p.take_local_order() {
        c.arrival_ends_mission = order.finish_mission;
        if matches!(order.helm, Helm::Hold) {
            let output = c.hold(p.now_ms());
            p.dispatch(output, c.record);
        } else {
            if let Some(distance) = order.route_distance_m {
                c.redirect(distance);
            }
            c.helm = order.helm;
        }
    }
}
fn timely_scan(p: &Packet, now: u64) -> bool {
    p.received
        .checked_sub(p.capture)
        .is_some_and(|lag| lag < 500)
        && now.checked_sub(p.capture).is_some_and(|age| age < 1000)
}

/// Counts due envelopes (including invalid reports), extra inertial
/// propagations on aid replay and calls made in one platform grant.
#[cfg(feature = "host")]
#[derive(Clone, Copy, Default, Debug, serde::Serialize)]
pub struct Activity {
    pub damped: bool,
    pub control: bool,
    pub planning: bool,
    pub imu: u8,
    pub gnss: u8,
    pub mag: u8,
    pub wind: u8,
    pub status: u8,
    #[serde(skip_serializing_if = "is_zero_health")]
    pub health: u8,
    pub scans: u8,
    pub replay_imu: u16,
    pub wing_change: bool,
    pub helm_change: bool,
}
#[cfg(feature = "host")]
fn is_zero_health(n: &u8) -> bool {
    *n == 0
}
pub fn execute(c: &mut Controller, p: &mut impl Platform) -> Output {
    execute_chart(c, p, None)
}
/// Run the same guarded control cycle on a board, native host or WASM.
pub fn execute_chart(
    c: &mut Controller,
    p: &mut impl Platform,
    geo: Option<(&mut geography::Navigator, &geography::Chart)>,
) -> Output {
    let now = p.now_ms();
    #[cfg(feature = "host")]
    apply_local_order(c, p);
    if !p.motion_permitted() {
        c.inhibit(Fault::Safety);
    }
    #[cfg(feature = "host")]
    let previous = c.previous;
    #[cfg(feature = "host")]
    {
        c.activity = Activity::default();
    }
    for _ in 0..32 {
        let Some(packet) = p.receive() else {
            break;
        };
        #[cfg(feature = "host")]
        match packet.channel as usize {
            IMU => c.activity.imu += 1,
            GNSS => c.activity.gnss += 1,
            MAG => c.activity.mag += 1,
            WIND => c.activity.wind += 1,
            STATUS => c.activity.status += 1,
            DRIVE_HEALTH if c.inputs.drive_health.is_some() => c.activity.health += 1,
            SCAN => c.activity.scans += 1,
            _ => {}
        }
        c.inputs.receive(packet, now, c.epoch);
    }
    let mut out = c.step_chart(now, geo);
    if p.now_ms().saturating_sub(now) >= 100 {
        c.inhibit(Fault::Deadline);
        out = Output {
            mode: Mode::Retrieve,
            fault: c.record.abort,
            issued: now,
            expires: now,
            epoch: c.epoch,
            ..Output::default()
        };
    }
    #[cfg(feature = "host")]
    {
        c.activity.replay_imu = c.inputs.take_replayed();
        c.activity.wing_change = out.sail != previous.sail;
        c.activity.helm_change = out.rudder != previous.rudder;
    }
    p.dispatch(out, c.record);
    out
}
