//! Event-triggered actuator commands on the 10 Hz transverse-wing installation.
//! Angles in encoder radians, rates rad/s. Only estimates and the current
//! controller proposal enter this stage. No contact or plant truth.
use crate::{angle, Belief, Mode, Output};

/// Damped treats wave-driven chatter independently of the quiet-water
/// mode. Adaptive also changes steady steering and permits course reuse.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
#[cfg_attr(feature = "host", derive(serde::Serialize, serde::Deserialize))]
#[cfg_attr(feature = "host", serde(rename_all = "lowercase"))]
pub enum LowPowerControl {
    Damped,
    Adaptive,
}

const GRANT_MS: u64 = 100;
const ROUGH_GAIN: [f32; 2] = [0.40, 0.90];
const ROUGH_BAND: [f32; 2] = [0.040, 0.055];
const ROUGH_HELM_RATE_S: f32 = 0.50;
const RELEASE: [f32; 2] = [0.14, 0.17];
const STEADY_BAND: [f32; 2] = [0.045, 0.047];
const STEADY_GAIN: [f32; 2] = [0.24, 0.86];
const MAX_ROLL: f32 = 0.30;
const MAX_PITCH: f32 = 0.32;
const MAX_HEADING: f32 = 0.22;
const MAX_RATE: f32 = 0.22;
const WIND_MIN: f32 = 0.5;
const APPROACH: f32 = 10.;
pub(crate) const PLAN_MS: u64 = 500;
pub(crate) const PLAN_WIND: f32 = 0.04;
pub(crate) const PLAN_LATERAL: f32 = 0.18;
pub(crate) const PLAN_MARGIN: f32 = 2.;
pub(crate) const PLAN_LOOKAHEAD: f32 = 16.;

#[cfg(feature = "host")]
pub fn low_power_profile() -> serde_json::Value {
    serde_json::json!({
        "controlMs":GRANT_MS,"roughGain":ROUGH_GAIN,"roughBandRad":ROUGH_BAND,
        "roughReleaseRad":RELEASE,"roughHelmRateS":ROUGH_HELM_RATE_S,
        "steadyBandRad":STEADY_BAND,"steadyGain":STEADY_GAIN,
        "maxRollRad":MAX_ROLL,"maxPitchRad":MAX_PITCH,"maxHeadingRad":MAX_HEADING,
        "maxYawRateRadS":MAX_RATE,"minimumWindMps":WIND_MIN,"approachM":APPROACH,
        "maximumPlanMs":PLAN_MS,"planWindRad":PLAN_WIND,"planLateralM":PLAN_LATERAL,
        "planMarginM":PLAN_MARGIN,"planLookaheadM":PLAN_LOOKAHEAD,
    })
}

// All three directions come from accepted principal angles. Reject
// malformed inputs without trigonometric work on the route reuse path.
pub(crate) fn separation(a: f32, b: f32) -> f32 {
    let x = (a - b).abs();
    if !x.is_finite() || x > core::f32::consts::TAU {
        return f32::NAN;
    }
    x.min(core::f32::consts::TAU - x)
}

pub(crate) fn settled(b: &Belief, heading: f32) -> bool {
    b.roll.abs() < MAX_ROLL
        && b.pitch.abs() < MAX_PITCH
        && b.rate.abs() < MAX_RATE
        && separation(heading, b.yaw) < MAX_HEADING
        && b.apparent_speed_mps >= WIND_MIN
        && b.apparent.abs() > 0.45
}

/// Why this grant did or did not use command shaping. The host can count
/// decisions but never feeds their counts back into either controller.
#[cfg_attr(not(feature = "host"), allow(dead_code))]
pub(crate) enum Decision {
    Unfiltered,
    Unavailable,
    Disturbance,
    Settling,
    Bypass,
    Turn,
    Steady { wing_hold: bool, helm_hold: bool },
}

#[derive(Default)]
struct Axis {
    filtered: f32,
    target: f32,
    dwell: u8,
    held: bool,
}

impl Axis {
    /// Track sustained error across wind and yaw-rate updates. A large
    /// change in the requested position or encoder mismatch preempts
    /// smoothing and resets the axis, even within a hold.
    fn condition(&mut self, request: f32, actual: f32, axis: usize, rough: bool) -> f32 {
        let release = RELEASE[axis];
        if (request - self.target).abs() >= release || (actual - request).abs() >= release {
            self.reset(request);
            return request;
        }
        let (gain, band) = if rough {
            (ROUGH_GAIN[axis], ROUGH_BAND[axis])
        } else {
            (STEADY_GAIN[axis], STEADY_BAND[axis])
        };
        // A simple filtered setpoint leaves the motor drawing current
        // throughout its slow exponential tail. Retain one bounded pulse
        // followed by an estimate of the reached position.
        if axis == 0 {
            self.sample(request, band, gain, 2.35, 1.57)
        } else {
            self.sample(request, band, gain, 1.77, 0.52)
        }
    }
    fn sample(&mut self, demand: f32, band: f32, smoothing: f32, gain: f32, limit: f32) -> f32 {
        self.filtered += smoothing * (demand - self.filtered);
        let error = self.filtered - self.target;
        self.dwell = self.dwell.saturating_sub(1);
        // Accumulate small corrections for 1.2 s. An error of 0.1 rad
        // releases the hold immediately, independent of that timer.
        self.held = error.abs() < band || (self.dwell > 0 && error.abs() < 0.10);
        if self.held {
            return self.target;
        }
        self.dwell = 12;
        // One bounded 100 ms pulse, then the predicted settling position.
        // gain = 1/(1-exp(-0.1/tau)), for nominal tau=180/120 ms.
        // Compute the hold from the actual bounded pulse at travel limits.
        let step = (gain * error).clamp(-0.15, 0.15);
        let pulse = (self.target + step).clamp(-limit, limit);
        self.target += (pulse - self.target) / gain;
        pulse
    }
    fn reset(&mut self, value: f32) {
        self.dwell = 0;
        self.held = false;
        self.filtered = value;
        self.target = value;
    }
}

#[derive(Default)]
pub(crate) struct Economy {
    pub(crate) low_power: Option<LowPowerControl>,
    #[cfg(feature = "host")]
    pub(crate) damped: bool,
    wing: Axis,
    helm: Axis,
    previous: Option<u64>,
    calm_ticks: u16,
    heave: Option<(u64, f32)>,
    rough: bool,
    approach_side: f32,
    pinned: u8,
    avoid_ticks: u8,
    returning: bool,
}

impl Economy {
    fn follow(&mut self, out: &Output) {
        self.wing.reset(out.sail);
        self.helm.reset(out.rudder);
    }

    /// Shape bounded position setpoints only. Never issue, extend or
    /// authorize a command. A lost grant clears this whole stage upstream.
    pub(crate) fn apply(
        &mut self,
        b: &Belief,
        out: &mut Output,
        rate: f32,
        end: f32,
        confirmed: bool,
    ) -> Decision {
        #[cfg(feature = "host")]
        {
            self.damped = false;
        }
        let regular = self
            .previous
            .is_some_and(|t| out.issued.checked_sub(t) == Some(GRANT_MS));
        self.previous = Some(out.issued);
        // The guidance planner retains a return course after a diversion.
        // Use its higher-drive trim only after four seconds of evasive
        // commands with a corroborated track. A solitary report can still
        // trigger full avoidance. Clear with the other state on loss of authority.
        self.avoid_ticks = if regular && out.mode == Mode::Avoid {
            self.avoid_ticks.saturating_add(1)
        } else {
            0
        };
        self.returning |= self.avoid_ticks >= 40 && confirmed;
        // A held height cannot demonstrate calm water. Keep nominal control
        // and reacquire a fresh run of observations before shaping resumes.
        let Some(height) = b
            .heave_m(out.issued)
            .filter(|_| !self.heave.is_some_and(|(t, _)| b.heave_at_ms <= t))
        else {
            self.heave = None;
            self.calm_ticks = 0;
            self.pinned = 0;
            self.approach_side = 0.;
            self.follow(out);
            return Decision::Unavailable;
        };
        let previous = self.heave.replace((b.heave_at_ms, height));
        // Remain on reference steering during the initial acquisition
        // window (one 3.5 s track lifetime plus a scan). A heave transient
        // requires 32.3 s of quiet, or 8 s after a sustained pass where
        // the turn itself can excite vertical motion.
        if !regular || previous.is_none() {
            // The first absolute height isn't a change from sea level.
            self.calm_ticks = 1;
        } else if previous.is_some_and(|(_, z)| (height - z).abs() > 0.026) {
            self.calm_ticks = 0;
            self.rough = true;
        } else {
            self.calm_ticks = self.calm_ticks.saturating_add(1);
        }
        let ready = self.calm_ticks
            >= if !self.rough {
                40
            } else if self.returning {
                80
            } else {
                323
            };
        // After an interrupted tack a low-speed boat can stay pinned on
        // the old side even at full helm. Ease incidence briefly to shed
        // the bow moment. Never extend the maneuver deadline.
        let old_side = angle(b.yaw - b.wind_from) * angle(out.heading - b.wind_from) < 0.;
        if regular
            && out.mode == Mode::Tack
            && old_side
            && (self.pinned >= 15 || (b.rate.abs() < 0.10 && out.rudder.abs() > 0.48))
        {
            self.pinned = self.pinned.saturating_add(1);
        } else {
            self.pinned = 0;
        }
        let eligible = self.low_power.is_some()
            && regular
            && previous.is_some()
            && rate >= 0.85
            && out.mode == Mode::Sail
            && end - b.x > APPROACH
            && settled(b, out.heading);
        if !ready
            || !regular
            || rate < 0.85
            || b.roll.abs() > 0.32
            || !matches!(out.mode, Mode::Sail | Mode::Tack | Mode::Jibe)
        {
            self.approach_side = 0.;
            if eligible && self.rough {
                // A disturbed heave stays disturbed. This separate path
                // filters bounded corrections only, never the quiet-water
                // trim offsets or edge exchange through a turn.
                out.sail = self.wing.condition(out.sail, b.sail, 0, true);
                // Keep heading feedback but do not chase all of a fast
                // wave-induced yaw. This rate correction is limited by
                // eligibility. The full proposal returns on loss of eligibility.
                let reduced = (out.rudder + ROUGH_HELM_RATE_S * b.rate).clamp(-0.52, 0.52);
                out.rudder = self.helm.condition(reduced, b.rudder, 1, true);
                #[cfg(feature = "host")]
                {
                    self.damped = true;
                }
            } else {
                self.follow(out);
            }
            return if self.calm_ticks == 0 {
                Decision::Disturbance
            } else if !ready {
                Decision::Settling
            } else {
                Decision::Bypass
            };
        }
        if out.mode != Mode::Sail {
            // No dwell and no lead pulses through edge exchange. Keep
            // full travel and reject only small changes during the turn.
            if out.mode == Mode::Tack && b.wind_from.abs() < 1.15 {
                out.rudder = (1.4 * angle(out.heading - b.yaw) - 1.1 * b.rate
                    + 0.07 * libm::sinf(b.apparent))
                .clamp(-0.52, 0.52);
                if self.pinned >= 15 && b.apparent.abs() > 0.12 {
                    out.sail = (out.sail + 0.25 * b.apparent.signum()).clamp(-1.57, 1.57);
                }
            }
            if (self.helm.target - out.rudder).abs() < 0.03 {
                out.rudder = self.helm.target;
            }
            if (self.wing.target - out.sail).abs() < 0.024 {
                out.sail = self.wing.target;
            }
            self.follow(out);
            return Decision::Turn;
        }
        if angle(out.heading - b.yaw).abs() > 0.28 || b.rate.abs() > 0.25 {
            self.follow(out);
            return Decision::Bypass;
        }
        // A small windward correction on the steady close haul offsets
        // leeway. Leave the wind crossing itself to the timed trim.
        let rejoin = self.returning && b.wind_from.abs() < 0.65;
        if b.wind_from.abs() < 0.65 && b.apparent.abs() > 0.4 {
            // Build drive after an upwind diversion without commanding
            // steady incidence beyond the section's 8 degree upper limit.
            let ease = if rejoin { -0.015 } else { 0.005 };
            out.sail = (out.sail + ease * b.apparent.signum()).clamp(-1.57, 1.57);
            out.rudder =
                (out.rudder - 0.085 * angle(out.heading - b.wind_from).signum()).clamp(-0.52, 0.52);
        }
        // Ease drive on a fast final approach. This leaves more time for
        // the last scheduled reading without changing either acceptance rule.
        let remaining = end - b.x;

        if b.wind_from.abs() > 2.65 && b.apparent.abs() > 2.5 {
            // On a run the helm can alternate sides in response to small
            // yaw-rate fluctuations. Reduce derivative action near course.
            out.rudder = (out.rudder + 0.55 * b.rate).clamp(-0.52, 0.52);
            // Hold broadside on a run. Pick a single easing direction on
            // entry so noisy apparent wind cannot flip it at the stern.
            out.sail = if (0.0..10.).contains(&remaining) && b.vx > 0.5 {
                if self.approach_side == 0. {
                    self.approach_side = b.wind_from.signum();
                }
                self.approach_side * 0.82 * ((remaining - 5.8) / 1.5).clamp(0., 1.)
            } else {
                0.
            };
        } else if (0.0..9.).contains(&remaining)
            && b.wind_from.abs() > 1.15
            && b.apparent.abs() < 2.3
            && out.heading.abs() < 0.45
        {
            out.sail = (out.sail
                + 0.14 * b.apparent.signum() * ((b.vx - 0.40) / 0.35).clamp(0., 1.))
            .clamp(-1.57, 1.57);
        }
        if eligible && self.low_power == Some(LowPowerControl::Adaptive) && b.wind_from.abs() > 1.15
        {
            out.sail = self.wing.condition(out.sail, b.sail, 0, false);
            out.rudder = self.helm.condition(out.rudder, b.rudder, 1, false);
            return Decision::Steady {
                wing_hold: self.wing.held,
                helm_hold: self.helm.held,
            };
        }
        // Use rate-limited position control directly for a large step
        // or tracking error, independently for each axis.
        if (out.sail - b.sail).abs() > 0.19 || (self.wing.target - out.sail).abs() > 0.16 {
            self.wing.reset(out.sail);
        } else {
            out.sail = self.wing.sample(out.sail, 0.033, 0.265, 2.35, 1.57);
        }
        if (out.rudder - b.rudder).abs() > 0.20 || (self.helm.target - out.rudder).abs() > 0.17 {
            self.helm.reset(out.rudder);
        } else {
            let band = if rejoin { 0.065 } else { 0.046 };
            out.rudder = self.helm.sample(out.rudder, band, 0.66, 1.77, 0.52);
        }
        Decision::Steady {
            wing_hold: self.wing.held,
            helm_hold: self.helm.held,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn rough_water_is_not_calm_and_authority_preempts_damping() {
        for policy in [LowPowerControl::Damped, LowPowerControl::Adaptive] {
            let mut e = Economy {
                low_power: Some(policy),
                ..Economy::default()
            };
            let mut b = Belief {
                heave_valid: true,
                apparent: 1.2,
                apparent_speed_mps: 4.,
                ..Belief::default()
            };
            for i in 0..7 {
                let mut cmd = Output {
                    mode: Mode::Sail,
                    issued: i * 100,
                    sail: if i == 0 { 0. } else { 0.03 },
                    ..Output::default()
                };
                b.heave = if i % 2 == 0 { 0. } else { 0.03 };
                b.heave_at_ms = cmd.issued;
                match i {
                    2 => cmd.sail = 0.14,
                    3 => cmd.mode = Mode::Avoid,
                    4 => cmd.mode = Mode::Boundary,
                    5 => b.roll = MAX_ROLL,
                    6 => {
                        b.roll = 0.;
                        b.heave_at_ms -= 100;
                    }
                    _ => {}
                }
                let raw = cmd.sail;
                let decision = e.apply(&b, &mut cmd, 1.45, 55., false);
                if i == 1 {
                    assert_eq!(cmd.sail, 0.);
                    assert!(matches!(decision, Decision::Disturbance));
                    assert!(e.rough && e.calm_ticks == 0);
                } else {
                    assert_eq!(cmd.sail, raw);
                }
                if i == 6 {
                    assert!(matches!(decision, Decision::Unavailable));
                }
            }
        }
    }

    #[test]
    fn filtered_step_is_monotone_and_encoder_lag_releases_dwell() {
        for rough in [true, false] {
            for i in 0..2 {
                let mut a = Axis::default();
                let mut u = 0.;
                for _ in 0..30 {
                    let next = a.condition(0.11, u, i, rough);
                    assert!(a.target >= u && a.target <= 0.1101 && next <= u + 0.1501);
                    u = a.target;
                }
                assert!(u > 0.04);
                assert_eq!(a.condition(0.1, -0.20, i, rough), 0.1);
                assert_eq!(a.dwell, 0);
            }
        }
    }
    #[test]
    fn first_height_is_a_reference_and_pass_requires_continuous_commands() {
        let mut e = Economy::default();
        let mut b = Belief {
            heave: 0.06,
            heave_valid: true,
            ..Belief::default()
        };
        for tick in 0..=42 {
            let mut out = Output {
                mode: if tick == 2 { Mode::Sail } else { Mode::Avoid },
                issued: tick * 100,
                sail: 0.32,
                rudder: -0.25,
                ..Output::default()
            };
            b.heave_at_ms = out.issued;
            e.apply(&b, &mut out, 1.45, 55., true);
            assert_eq!((out.sail, out.rudder), (0.32, -0.25));
            assert_eq!(e.returning, tick == 42);
            assert!(!e.rough);
        }
        let mut next = Output {
            issued: 4300,
            mode: Mode::Sail,
            ..Output::default()
        };
        b.heave = 0.02;
        b.heave_at_ms = next.issued;
        e.apply(&b, &mut next, 1.45, 55., false);
        assert!(e.rough);
        assert_eq!(e.calm_ticks, 0);
        next.issued = 4500;
        b.heave_at_ms = next.issued;
        e.apply(&b, &mut next, 1.45, 55., false);
        assert_eq!(e.calm_ticks, 1);
    }

    #[test]
    fn correction_has_finite_lead_then_no_movement() {
        let mut axis = Axis::default();
        assert_eq!(axis.sample(0.01, 0.033, 1., 2.35, 1.57), 0.);
        let kick = axis.sample(0.05, 0.033, 1., 2.35, 1.57);
        assert!(kick > 0.05 && kick <= 0.15);
        for _ in 0..10 {
            assert!((axis.sample(0.09, 0.033, 1., 2.35, 1.57) - 0.05).abs() < 1e-6);
        }
        // A large request overrides the quiet interval. Respect the physical stop.
        assert!(axis.sample(-0.10, 0.033, 1., 2.35, 1.57) < 0.);
        axis.reset(1.52);
        assert_eq!(axis.sample(1.57, 0.033, 1., 2.35, 1.57), 1.57);
    }

    #[test]
    fn unconfirmed_avoidance_stays_at_full_authority_without_latching_return_trim() {
        let mut e = Economy::default();
        for i in 0..55 {
            let mut cmd = Output {
                issued: 100 * i,
                mode: Mode::Avoid,
                sail: -0.95,
                rudder: 0.52,
                ..Output::default()
            };
            e.apply(&Belief::default(), &mut cmd, 1.45, 55., false);
            assert_eq!((cmd.sail, cmd.rudder), (-0.95, 0.52));
            assert!(!e.returning);
        }
    }

    #[test]
    fn initial_acquisition_keeps_tracking_during_small_steps() {
        let mut e = Economy::default();
        for i in 0..40 {
            let mut cmd = Output {
                issued: 100 * i,
                mode: Mode::Sail,
                rudder: if i % 2 == 0 { 0.01 } else { 0.02 },
                ..Output::default()
            };
            let raw = cmd.rudder;
            let b = Belief {
                heave_valid: true,
                heave_at_ms: cmd.issued,
                ..Belief::default()
            };
            e.apply(&b, &mut cmd, 1.45, 55., false);
            if i < 39 {
                assert_eq!(cmd.rudder, raw);
            } else {
                assert_eq!(cmd.rudder, 0.01);
            }
        }
    }

    #[test]
    fn unavailable_heave_requires_new_quiet_samples_before_shaping() {
        for bad in [
            Belief::default(),
            Belief {
                heave_valid: true,
                heave_at_ms: 3900,
                ..Belief::default()
            },
            Belief {
                heave_valid: true,
                heave_at_ms: 3849,
                ..Belief::default()
            },
            Belief {
                heave_valid: true,
                heave_at_ms: 4001,
                ..Belief::default()
            },
        ] {
            let mut e = Economy::default();
            for i in 0..=80 {
                let mut cmd = Output {
                    issued: 100 * i,
                    mode: Mode::Sail,
                    rudder: if i % 2 == 0 { 0.02 } else { 0.01 },
                    ..Output::default()
                };
                let b = if i == 40 {
                    bad
                } else {
                    Belief {
                        heave_valid: true,
                        heave_at_ms: cmd.issued,
                        ..Belief::default()
                    }
                };
                let raw = cmd.rudder;
                e.apply(&b, &mut cmd, 1.45, 55., false);
                assert_eq!(e.calm_ticks, if i < 40 { i + 1 } else { i - 40 } as u16);
                if i == 39 || i == 80 {
                    assert_ne!(cmd.rudder, raw);
                } else {
                    assert_eq!(cmd.rudder, raw);
                }
            }
        }
    }

    #[test]
    fn overrides_are_immediate_and_discard_lead() {
        let mut e = Economy::default();
        let mut b = Belief {
            heave_valid: true,
            ..Belief::default()
        };
        for t in 0..40 {
            let mut out = Output {
                mode: Mode::Sail,
                issued: 100 * t,
                ..Output::default()
            };
            b.heave_at_ms = out.issued;
            e.apply(&b, &mut out, 1.45, 55., false);
        }
        let mut minor = Output {
            mode: Mode::Sail,
            issued: 4000,
            sail: 0.014,
            rudder: -0.013,
            ..Output::default()
        };
        b.heave_at_ms = minor.issued;
        e.apply(&b, &mut minor, 1.45, 55., false);
        assert_eq!((minor.sail, minor.rudder), (0., 0.));
        for (i, mode) in [Mode::Avoid, Mode::Boundary, Mode::Avoid]
            .iter()
            .enumerate()
        {
            let mut out = Output {
                mode: *mode,
                issued: 4100 + i as u64 * 100,
                sail: -0.72,
                rudder: 0.52,
                ..minor
            };
            b.heave_at_ms = out.issued;
            e.apply(&b, &mut out, 1.45, 55., false);
            assert_eq!((out.sail, out.rudder), (-0.72, 0.52));
            assert_eq!(e.wing.target, out.sail);
            assert_eq!(e.helm.target, out.rudder);
        }
        for (ms, z, rate) in [
            (4510, 0., 1.45),
            (4610, 0., 0.60),
            (4710, 0.12, 1.45),
            (4810, 0.12, 1.45),
        ] {
            let mut out = Output {
                issued: ms,
                sail: -0.71,
                rudder: 0.51,
                ..minor
            };
            e.apply(
                &Belief {
                    heave: z,
                    heave_at_ms: ms,
                    sail: -0.72,
                    rudder: 0.52,
                    ..b
                },
                &mut out,
                rate,
                55.,
                false,
            );
            assert_eq!((out.sail, out.rudder), (-0.71, 0.51));
        }
    }
}
