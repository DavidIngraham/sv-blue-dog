//! Sensored, averaged surface-PMSM and reversible or worm reduction. Electrical and
//! mechanical states are shared by duty replay, dyno, native and WASM.
//! All angular units are radians. Motor currents are phase peak d/q.
//! This is a host plant, not an inverter implementation.
use blue_sailing::{HealthReason, DRIVE_ENCODER_BITS};
use serde::{Deserialize, Serialize};
#[cfg(not(target_arch = "wasm32"))]
use serde_json::{json, Value};

const ENCODER_RAD: f64 = std::f64::consts::TAU / ((1u32 << DRIVE_ENCODER_BITS) as f64);
const MAX_INNER_MS: f64 = 2.;

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Profile {
    rail_v: f64,
    ratio: f64,
    torque_nm_per_a: f64,
    resistance_ohm: f64,
    inductance_h: f64,
    pole_pairs: u32,
    current_limit_a: f64,
    motor_inertia_kg_m2: f64,
    wing_inertia_kg_m2: f64,
    lead_rad: f64,
    friction_coefficient: f64,
    static_friction_coefficient: f64,
    pregear_efficiency: f64,
    pub friction_nm: f64,
    /// Optional additional rotary seal drag, separate from W105's base bearing.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    seal_nm: Option<f64>,
    motor_drag_nm: f64,
    motor_viscous_nm_per_rad_s: f64,
    backlash_rad: f64,
    sleep_ms: u32,
    wake_ms: u32,
    wake_j: f64,
    standby_w: f64,
    active_w: f64,
    inverter_efficiency: f64,
    thermal_k_w: f64,
    heat_capacity_j_k: f64,
    ambient_c: f64,
    max_c: f64,
    pub loaded_rate_rad_s: f64,
    pub rating_nm: f64,
    position_tau_s: f64,
    speed_tau_s: f64,
    current_tau_s: f64,
    hold_band_rad: f64,
    wake_band_rad: f64,
    stall_ms: u32,
    dyno_ms: u32,
    dyno_rise_ms: u32,
    inner_ms: f64,
    dyno_margin: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    planetary: Option<Planetary>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    v2: Option<Assembly>,
}

/// Whole-train running efficiency is pregear_efficiency in both directions.
/// A spring-applied output brake consumes bus power only for release.
#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Planetary {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    correction_tau_s: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    short_fraction: Option<f64>,
    start_factor: f64,
    brake_nm: f64,
    release_w: f64,
}

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
struct Assembly {
    monitor_ms: u32,
    breakaway_ms: u32,
    monitor_j: f64,
    mosfet_ohm: f64,
    shunt_ohm: f64,
    switch_hz: f64,
    edge_s: f64,
    dead_s: f64,
    diode_v: f64,
    gate_charge_c: f64,
    gate_v: f64,
    gate_efficiency: f64,
    parasitic_f: f64,
    choke_h: f64,
    choke_ohm: f64,
    ripple_fraction: f64,
}
impl Assembly {
    fn path(&self) -> f64 {
        self.mosfet_ohm + self.shunt_ohm + self.choke_ohm
    }
    fn valid(&self, p: &Profile) -> bool {
        (2..=1000).contains(&self.monitor_ms)
            && (1..p.stall_ms).contains(&self.breakaway_ms)
            && (0.0..=1.).contains(&self.monitor_j)
            && [self.shunt_ohm, self.mosfet_ohm, self.choke_ohm]
                .iter()
                .all(|&x| (0.0..=2.).contains(&x))
            && (0.0..=0.01).contains(&self.choke_h)
            && (1e3..=1e6).contains(&self.switch_hz)
            && [self.edge_s, self.dead_s]
                .iter()
                .all(|&x| x >= 0. && x * self.switch_hz < 0.25)
            && (0.0..=3.).contains(&self.diode_v)
            && (0.0..=1e-5).contains(&self.gate_charge_c)
            && (1.0..=30.).contains(&self.gate_v)
            && (0.05..=1.).contains(&self.gate_efficiency)
            && (0.0..=1e-6).contains(&self.parasitic_f)
            && (0.0..=1.).contains(&self.ripple_fraction)
            && p.inverter_efficiency == 1.
    }
}
impl Profile {
    /// Static drive settings only. No motor state crosses into the pilot.
    pub(super) fn timing(self) -> blue_sailing::stability::Timing {
        blue_sailing::stability::Timing {
            position_s: self.position_tau_s as f32,
            speed_s: (self.speed_tau_s + self.current_tau_s) as f32,
            backlash: self.backlash_rad as f32,
            hold: self.hold_band_rad as f32,
            rate: self.loaded_rate_rad_s as f32,
        }
    }

    fn total_drag_nm(&self) -> f64 {
        self.friction_nm + self.seal_nm.unwrap_or(0.)
    }

    /// V2 final approach. A first-order speed loop coasts about v*tau
    /// when the setpoint goes to zero. Reserve one encoder count and
    /// allow for current response and one worst-case sampling interval.
    /// Refining the integration step must not retune the controller.
    fn request_speed(&self, error: f64) -> f64 {
        let mut speed = error / self.position_tau_s;
        // Raise the small-correction gain continuously. The extra speed
        // tapers to zero by twice the recapture band, leaving tacks alone.
        if let Some(tau) = self.planetary.and_then(|g| g.correction_tau_s) {
            let weight = (2. - error.abs() / self.wake_band_rad).clamp(0., 1.);
            speed += weight * (error / tau - speed);
        }
        if self.has_health() {
            if error.abs() <= self.hold_band_rad {
                return 0.;
            }
            let floor = (self.hold_band_rad - ENCODER_RAD).max(0.)
                / (self.speed_tau_s + self.current_tau_s + MAX_INNER_MS * 0.001);
            speed = error.signum() * speed.abs().max(floor);
        }
        speed.clamp(-self.loaded_rate_rad_s, self.loaded_rate_rad_s)
    }
    pub fn has_health(&self) -> bool {
        self.v2.is_some()
    }
    pub(super) fn matches(&self, ratio: f64, phase: f64) -> bool {
        self.ratio == ratio && self.current_limit_a == phase && self.v2.is_some()
    }
    fn resistance(&self) -> f64 {
        self.resistance_ohm + self.v2.map_or(0., |a| a.path())
    }
    fn inductance(&self) -> f64 {
        self.inductance_h + self.v2.map_or(0., |a| a.choke_h)
    }
    fn ripple(&self) -> f64 {
        self.v2.map_or(0., |a| {
            a.ripple_fraction * self.rail_v / (4. * self.inductance() * a.switch_hz)
        })
    }
    fn allowance(&self) -> f64 {
        (self.current_limit_a - 0.5 * self.ripple()).max(0.)
    }
    pub fn valid(&self) -> bool {
        let p = self;
        (2.0..=100.).contains(&p.rail_v)
            && (1.0..=3000.).contains(&p.ratio)
            && (1..=64).contains(&p.pole_pairs)
            && (1e-4..=1.).contains(&p.torque_nm_per_a)
            && (1e-3..=100.).contains(&p.resistance_ohm)
            && (1e-7..=0.1).contains(&p.inductance_h)
            && (0.01..=100.).contains(&p.current_limit_a)
            && (1e-9..=0.1).contains(&p.motor_inertia_kg_m2)
            && (1e-4..=10.).contains(&p.wing_inertia_kg_m2)
            && (0.005..=0.75).contains(&p.lead_rad)
            && (0.001..=0.5).contains(&p.friction_coefficient)
            && (p.friction_coefficient..=0.8).contains(&p.static_friction_coefficient)
            && [p.pregear_efficiency, p.inverter_efficiency]
                .into_iter()
                .all(|x| (0.05..=1.).contains(&x))
            && [
                p.friction_nm,
                p.seal_nm.unwrap_or(0.),
                p.motor_drag_nm,
                p.motor_viscous_nm_per_rad_s,
                p.wake_j,
                p.standby_w,
                p.active_w,
            ]
            .into_iter()
            .all(|x| (0.0..=100.).contains(&x))
            && p.active_w >= p.standby_w
            && (0.0..=0.2).contains(&p.backlash_rad)
            && p.sleep_ms <= 10000
            && p.wake_ms <= 1000
            && (0.01..=1e4).contains(&p.thermal_k_w)
            && (0.01..=1e6).contains(&p.heat_capacity_j_k)
            && (-60.0..=120.).contains(&p.ambient_c)
            && p.max_c > p.ambient_c
            && p.max_c <= 300.
            && (0.05..=20.).contains(&p.loaded_rate_rad_s)
            && (0.05..=50.).contains(&p.rating_nm)
            && (0.02..=2.).contains(&p.position_tau_s)
            && (0.002..=1.).contains(&p.speed_tau_s)
            && (1e-6..=0.1).contains(&p.current_tau_s)
            && (0.0..=0.1).contains(&p.hold_band_rad)
            && p.wake_band_rad > p.hold_band_rad
            && p.wake_band_rad <= 0.2
            && (1..=30000).contains(&p.stall_ms)
            && (100..=60000).contains(&p.dyno_ms)
            && (1..=p.dyno_ms).contains(&p.dyno_rise_ms)
            && (0.05..=MAX_INNER_MS).contains(&p.inner_ms)
            && (0.1..1.0).contains(&p.dyno_margin)
            && p.planetary.is_none_or(|g| {
                p.has_health()
                    && g.correction_tau_s.is_none_or(|t| {
                        g.short_fraction.is_some() && (0.02..=p.position_tau_s).contains(&t)
                    })
                    && g.short_fraction
                        .is_none_or(|f| g.brake_nm == 0. && f > 0. && f < 1.)
                    && (0.1..=1.).contains(&g.start_factor)
                    && ((g.brake_nm == 0. && g.release_w == 0.)
                        || (g.brake_nm > 0. && g.release_w > 0. && p.wake_ms > 0))
            })
            && p.v2.is_none_or(|a| a.valid(p) && p.allowance() > 0.)
    }
}

#[derive(Default, Clone, Copy, Serialize)]
#[serde(rename_all = "camelCase")]
struct Breakdown {
    conduction_wh: f64,
    switching_wh: f64,
    gate_wh: f64,
    capacitive_wh: f64,
    monitor_wh: f64,
    ripple_copper_wh: f64,
    ripple_pp_a: f64,
    polls: u64,
    end_angle_rad: f64,
    end_rate_rad_s: f64,
}

#[derive(Default, Clone, Copy, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Summary {
    #[serde(skip_serializing_if = "Option::is_none")]
    trip_sample: Option<Sample>,
    pub elapsed_s: f64,
    pub bus_wh: f64,
    mean_w: f64,
    pub peak_w: f64,
    standby_w: f64,
    sleep_s: f64,
    active_s: f64,
    waking_s: f64,
    disabled_s: f64,
    wakes: u64,
    peak_a: f64,
    peak_c: f64,
    current_limited_s: f64,
    voltage_limited_s: f64,
    stall_s: f64,
    tripped: bool,
    locked: bool,
    efficiency: f64,
    reverse_efficiency: f64,
    breakaway_efficiency: f64,
    breakaway_reverse: f64,
    hold_slip_rad: f64,
    release_wh: f64,
    short_s: f64,
    short_entries: u64,
    short_heat_wh: f64,
    short_peak_a: f64,
    in_band_wh: f64,
    in_band_s: f64,
    backdrive_rad: f64,
    travel_rad: f64,
    peak_rate_rad_s: f64,
    peak_torque_nm: f64,
    peak_demand_nm: f64,
    peak_load_nm: f64,
    torque_limited_s: f64,
    rate_limited_s: f64,
    rms_error_rad: f64,
    peak_error_rad: f64,
    copper_wh: f64,
    mechanical_wh: f64,
    gear_loss_wh: f64,
    driver_wh: f64,
    inverter_wh: f64,
    wake_wh: f64,
    magnetic_wh: f64,
    brake_wh: f64,
    peak_voltage_v: f64,
    motor_drag_wh: f64,
    shaft_friction_wh: f64,
    opposing_load_wh: f64,
    assisting_load_wh: f64,
    #[serde(flatten)]
    breakdown: Option<Breakdown>,
}

#[derive(Default, Clone, Copy, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Sample {
    // Diagnostic only. Positive load opposes the requested direction.
    opposing_nm: f64,
    breakaway_nm: f64,
    no_progress_ms: f64,
    requested_rad: f64,
    angle_rad: f64,
    speed_rad_s: f64,
    motor_rad_s: f64,
    speed_request_rad_s: f64,
    command_nm: f64,
    achieved_nm: f64,
    id_a: f64,
    iq_a: f64,
    iq_request_a: f64,
    vd_v: f64,
    vq_v: f64,
    bus_w: f64,
    temp_c: f64,
    sleeping: bool,
    shorted: bool,
    waking: bool,
    pub(super) enabled: bool,
    tripped: bool,
    current_limited: bool,
    voltage_limited: bool,
}

/// Aggregates within a single hull step. All electrical powers are
/// time means. The inner-step peaks remain in the worm summary.
#[derive(Clone, Copy, Default)]
pub struct Interval {
    pub bus: f64,
    pub copper: f64,
    pub mechanical: f64,
    pub gear: f64,
    pub electronics: f64,
    pub conversion: f64,
    pub peak_a: f64,
    pub request_a: f64,
    pub effort: f64,
    pub emf: f64,
    pub stall: bool,
    pub limited: bool,
}

#[derive(Clone, Copy)]
pub struct Drive {
    #[cfg(not(target_arch = "wasm32"))]
    coast: Option<super::feather::Mode>,
    #[cfg(not(target_arch = "wasm32"))]
    pub(super) impact_rad_s: f64,
    travel_limit: f64,
    p: Profile,
    summary: Summary,
    pub sample: Sample,
    pub angle: f64,
    motor: f64, // motor speed divided by total ratio
    wing: f64,  // actual output speed
    gap: f64,   // motor position / ratio - wing position
    jm: f64,    // reflected rotor inertia
    integral: f64,
    id: f64,
    iq: f64,
    temp: f64,
    quiet: f64,
    waking: f64,
    jam: f64,
    awake: bool,
    squares: f64,
    pub trip_ms: Option<u64>,
    pub reason: HealthReason,
    pub first_demand_ms: Option<u64>,
    observed: f64,
    next_poll: f64,
    last_request: f64,
    static_time: f64,
    progress_from: Option<f64>,
}

fn drag(v: f64, dv: f64) -> f64 {
    v.signum() * (v.abs() - dv).max(0.)
}

impl Drive {
    #[cfg(not(target_arch = "wasm32"))]
    pub(super) fn coast_fixture(&mut self, mode: super::feather::Mode) {
        self.coast = Some(mode);
        self.impact_rad_s = 0.;
    }
    /// Reduce running q current only while moving. Retain the full static
    /// breakaway allowance and the independent encoder progress monitor.
    pub(super) fn moving_limit(&mut self, amps: f64) {
        if amps > 0. && self.motor.abs() > 0.35 && self.wing.abs() > 0.35 {
            self.p.current_limit_a = self.p.current_limit_a.min(amps + 0.5 * self.p.ripple());
        }
    }
    /// Average command and instantaneous phase limits are separate constraints.
    pub(super) fn supply(
        &mut self,
        volts: f64,
        command: f64,
        phase: f64,
        derate: f64,
        stop: f64,
        previous: f64,
    ) -> f64 {
        if self.quiet == 0. && self.temp == self.p.ambient_c && previous > self.temp {
            self.temp = previous;
        }
        self.p.rail_v = volts;
        let factor = ((stop - self.temp) / (stop - derate)).clamp(0., 1.);
        self.p.current_limit_a = phase.min(command * factor + 0.5 * self.p.ripple());
        self.temp
    }
    pub fn rudder(p: &Profile, angle: f64) -> Self {
        Self {
            travel_limit: 0.52,
            ..Self::new(p, angle)
        }
    }

    pub fn new(p: &Profile, angle: f64) -> Self {
        let phi = p.friction_coefficient.atan();
        let lead = p.lead_rad;
        let forward = p.pregear_efficiency * lead.tan() / (lead + phi).tan();
        let reverse = (p.pregear_efficiency * (lead - phi).tan() / lead.tan()).max(0.);
        let static_phi = p.static_friction_coefficient.atan();
        let mut summary = Summary {
            standby_w: p.standby_w
                + p.v2
                    .map_or(0., |a| 1000. * a.monitor_j / a.monitor_ms as f64),
            breakdown: p.v2.map(|_| Breakdown {
                ripple_pp_a: p.ripple(),
                ..Breakdown::default()
            }),
            peak_c: p.ambient_c,
            locked: lead.tan() <= p.static_friction_coefficient,
            breakaway_efficiency: p.pregear_efficiency * lead.tan() / (lead + static_phi).tan(),
            breakaway_reverse: (p.pregear_efficiency * (lead - static_phi).tan() / lead.tan())
                .max(0.),
            efficiency: forward,
            reverse_efficiency: reverse,
            ..Summary::default()
        };
        if let Some(g) = p.planetary {
            summary.locked = false;
            summary.efficiency = p.pregear_efficiency;
            summary.reverse_efficiency = p.pregear_efficiency;
            summary.breakaway_efficiency = p.pregear_efficiency * g.start_factor;
            summary.breakaway_reverse = summary.breakaway_efficiency;
        }
        Self {
            p: *p,
            #[cfg(not(target_arch = "wasm32"))]
            coast: None,
            #[cfg(not(target_arch = "wasm32"))]
            impact_rad_s: 0.,
            summary,
            angle,
            motor: 0.,
            wing: 0.,
            gap: 0.,
            jm: p.motor_inertia_kg_m2 * p.ratio * p.ratio,
            integral: 0.,
            id: 0.,
            iq: 0.,
            temp: p.ambient_c,
            quiet: 0.,
            waking: 0.,
            jam: 0.,
            awake: false,
            squares: 0.,
            reason: HealthReason::None,
            trip_ms: None,
            first_demand_ms: None,
            observed: angle,
            travel_limit: 1.57,
            next_poll: 0.,
            last_request: angle,
            static_time: 0.,
            progress_from: None,
            sample: Sample {
                angle_rad: angle,
                temp_c: p.ambient_c,
                ..Sample::default()
            },
        }
    }
    pub fn report(&self) -> Summary {
        let mut m = self.summary;
        if let Some(b) = m.breakdown.as_mut() {
            b.end_angle_rad = self.angle;
            b.end_rate_rad_s = self.wing;
        }
        if m.elapsed_s > 0. {
            m.mean_w = m.bus_wh * 3600. / m.elapsed_s;
            m.rms_error_rad = (self.squares / m.elapsed_s).sqrt();
        }
        m
    }
    /// Sensor-side velocity PI and model-based discrete dq regulation.
    /// No external load, fault type or future target enters this function.
    fn regulate(&mut self, active: bool, request: f64, bench: bool, dt: f64) -> (Sample, f64) {
        let p = self.p;
        let k = p.torque_nm_per_a;
        let om = self.motor * p.ratio;
        let mut x = Sample {
            requested_rad: request,
            ..Sample::default()
        };
        let eta = if self.motor.abs() < 1e-7 {
            self.summary.breakaway_efficiency
        } else {
            self.summary.efficiency
        };
        let mut demand = 0.;
        let mut current = 0.;
        if active {
            let error = request - self.observed;
            let ref_v = if bench {
                p.rail_v * 0.8660254037844386 / (k * p.ratio) * 1.25
            } else {
                p.request_speed(error)
            };
            x.speed_request_rad_s = ref_v;
            // Nominal inertia compensation, integration clamped at saturation.
            // Fixed W105 nominal inertia and transmission gain in V2.
            // Changing friction or wing inertia never retunes the outer loop.
            let reflected = if p.has_health() {
                0.01547 / 0.45
            } else {
                self.p.wing_inertia_kg_m2 / self.summary.efficiency
            };
            let prop = (self.jm + reflected) / (k * p.ratio * p.speed_tau_s) * (ref_v - self.motor);
            let kt_out = k * p.ratio * eta;
            // Ideal independent gross-output governor. Its hard constraint
            // is a model assumption, not a measured efficiency fed to PI.
            let torque_bound = if bench {
                f64::INFINITY
            } else {
                p.rating_nm / kt_out
            };
            let limit = torque_bound.min(p.allowance());
            let mut raw = prop + self.integral;
            if let Some(a) = p.v2 {
                if (ref_v == 0. && p.planetary.is_none())
                    || (ref_v * self.integral < 0. && self.motor.abs() < 0.005)
                {
                    self.integral = 0.;
                    raw = prop;
                }
                // Ramp effort only while stopped and still requesting motion.
                // On motion, release the ramp and return to the speed PI.
                if ref_v != 0. && self.motor.abs() < 0.005 {
                    self.static_time += dt;
                    let ramp = (self.static_time * 1000. / a.breakaway_ms as f64).min(1.);
                    raw = ref_v.signum() * (raw * ref_v.signum()).max(ramp * p.allowance());
                } else {
                    // Reduce the drop in effort on breakaway. Carry a
                    // fraction of the measured q current back into PI only
                    // after sustained standstill and motion in demand direction.
                    if self.static_time >= 0.01
                        && ref_v * self.motor > 0.
                        && self.iq * ref_v > 0.
                        && self.iq.abs() > prop.abs()
                    {
                        self.integral = (0.75 * self.iq).clamp(-limit, limit);
                        raw = prop + self.integral;
                    }
                    self.static_time = 0.;
                }
            }
            demand = raw * kt_out;
            current = raw.clamp(-limit, limit);
            x.command_nm = current * kt_out;
            x.current_limited = raw.abs() > p.allowance();
            if raw.abs() > torque_bound {
                self.summary.torque_limited_s += dt;
            }
            if raw.abs() <= limit || raw * prop < 0. {
                self.integral =
                    (self.integral + prop * dt / (3. * p.speed_tau_s)).clamp(-limit, limit);
            }
            // Desired closed-loop pole, zero d-axis current. Invert a
            // backward-Euler PMSM step including cross terms and back EMF.
            let a = dt / (dt + p.current_tau_s);
            let target_d = (1. - a) * self.id;
            let target_q = self.iq + a * (current - self.iq);
            let l = p.inductance() / dt;
            let z = l + p.resistance();
            let cross = om * p.pole_pairs as f64 * p.inductance();
            let back = om * k / 1.5;
            x.vd_v = z * target_d - cross * target_q - l * self.id;
            x.vq_v = z * target_q + cross * target_d - l * self.iq + back;
            let limit_v = p.rail_v * 0.5773502691896258;
            let norm = x.vd_v * x.vd_v + x.vq_v * x.vq_v;
            if norm > limit_v * limit_v {
                x.voltage_limited = true;
                let scale = limit_v / norm.sqrt();
                x.vd_v *= scale;
                x.vq_v *= scale;
            }
            let vd = x.vd_v + l * self.id;
            let vq = x.vq_v - back + l * self.iq;
            let den = z * z + cross * cross;
            self.id = (vd * z + vq * cross) / den;
            self.iq = (vq * z - vd * cross) / den;
            let mag = self.id * self.id + self.iq * self.iq;
            if mag > limit * limit {
                x.current_limited = true;
                let clip = limit / mag.sqrt();
                self.id *= clip;
                self.iq *= clip;
            }
            self.summary.peak_voltage_v = self.summary.peak_voltage_v.max(norm.sqrt().min(limit_v));
        } else {
            self.static_time = 0.;
            self.integral = 0.;
            self.id = 0.;
            self.iq = 0.;
        }
        x.id_a = self.id;
        x.iq_a = self.iq;
        x.iq_request_a = current;
        x.achieved_nm = k * self.iq * p.ratio * eta;
        (x, demand)
    }

    /// All three low sides on. Solve the zero-voltage dq step without a
    /// current clamp. The skew cross term cannot increase current magnitude,
    /// so bound both entering current and |EMF|/R before selecting this mode.
    fn short_step(&mut self, request: f64, error: f64, dt: f64) -> Option<Sample> {
        let p = self.p;
        let fraction = p.planetary?.short_fraction?;
        if error >= p.wake_band_rad || (!self.sample.shorted && error > p.hold_band_rad) {
            return None;
        }
        let omega = self.motor * p.ratio;
        let emf = omega * p.torque_nm_per_a / 1.5;
        let gain = p.torque_nm_per_a * p.ratio * self.summary.efficiency;
        let bound = fraction * p.allowance().min(p.rating_nm / gain);
        if bound <= 0.
            || emf.abs() > bound * p.resistance()
            || self.id * self.id + self.iq * self.iq > bound * bound
        {
            return None;
        }
        let l = p.inductance() / dt;
        let z = l + p.resistance();
        let cross = omega * p.pole_pairs as f64 * p.inductance();
        let den = z * z + cross * cross;
        let vd = l * self.id;
        let vq = l * self.iq - emf;
        self.id = (vd * z + vq * cross) / den;
        self.iq = (vq * z - vd * cross) / den;
        self.integral = 0.;
        self.static_time = 0.;
        Some(Sample {
            requested_rad: request,
            shorted: true,
            id_a: self.id,
            iq_a: self.iq,
            achieved_nm: gain * self.iq,
            ..Sample::default()
        })
    }

    /// Integrate free inertias until contact. At a flank enforce equal
    /// velocity by dissipative impact with the appropriate power direction.
    /// A motor driving the wheel sees 1/eta times the wheel's reaction.
    /// A backdriven motor sees only the reverse fraction. A stuck flank
    /// can balance any torque between the sliding solutions at zero speed.
    fn mechanical(&mut self, load: f64, jam: bool, bench: Option<bool>, dt: f64) -> f64 {
        let p = self.p;
        #[cfg(not(target_arch = "wasm32"))]
        let jam = jam || matches!(self.coast, Some(super::feather::Mode::Held));
        if jam {
            self.motor = 0.;
            self.wing = 0.;
            return 0.;
        }
        let jw = p.wing_inertia_kg_m2;
        let torque = p.torque_nm_per_a * self.iq * p.ratio;
        let um = drag(
            self.motor + dt * torque / self.jm,
            dt * p.motor_drag_nm * p.ratio / self.jm,
        ) / (1. + dt * p.motor_viscous_nm_per_rad_s / p.motor_inertia_kg_m2);
        let brake = p.planetary.map_or(0., |g| g.brake_nm);
        let friction = p.total_drag_nm()
            + if self.awake && self.waking <= 1e-12 {
                0.
            } else {
                brake
            };
        let uw = drag(self.wing + dt * load / jw, dt * friction / jw);
        let half = p.backlash_rad * 0.5;
        let delta = (um - uw) * dt;
        let gap = self.gap + delta;
        let mut loss = 0.;
        let mut motor = um;
        let mut wheel = uw;
        let mut free = 1.;
        // An ideal clutch leaves the output inertia, shaft friction and
        // stops intact but removes contact with the motor and gear teeth.
        #[cfg(not(target_arch = "wasm32"))]
        let disconnected = matches!(self.coast, Some(super::feather::Mode::Free));
        #[cfg(target_arch = "wasm32")]
        let disconnected = false;
        if !disconnected && gap.abs() > half {
            let side = gap.signum();
            let pickup = (side * half - self.gap).abs() > 1e-10 && self.wing * side <= 1e-7;
            let start = pickup || (self.motor.abs() < 1e-7 && self.wing.abs() < 1e-7);
            free = ((side * half - self.gap) / delta).clamp(0., 1.);
            self.gap = side * half;
            let forward = 1.
                / if start {
                    self.summary.breakaway_efficiency
                } else {
                    self.summary.efficiency
                };
            let reverse = if start {
                self.summary.breakaway_reverse
            } else {
                self.summary.reverse_efficiency
            };
            let join = |c: f64| (self.jm * um + c * jw * uw) / (self.jm + c * jw);
            let v = join(forward);
            let r = join(reverse);
            // Treat pickup energy as dissipated if the stationary flank
            // cannot break away. The decision uses torque, independent of
            // how many numerical free-flight steps crossed the gap.
            let breakaway = (side * torque - p.motor_drag_nm * p.ratio)
                * self.summary.breakaway_efficiency
                + side * load
                - p.total_drag_nm();
            let (shared, c) =
                if start && self.summary.locked && breakaway <= 0. && side * torque >= 0. {
                    (0., 0.)
                } else if v * side > 0. {
                    (v, forward)
                } else if r * side < 0. {
                    (r, reverse)
                } else {
                    (0., 0.)
                };
            loss = ((c - 1.) * (shared - uw) * jw * shared / dt).max(0.);
            motor = shared;
            wheel = shared;
        } else {
            self.gap = gap;
        }
        // Only a separate capability fixture bypasses the sailing speed
        // and torque governors. An unpowered unlocked drive may backdrive.
        if bench != Some(true) && self.awake && motor.abs() > p.loaded_rate_rad_s {
            self.summary.rate_limited_s += dt;
            motor = motor.clamp(-p.loaded_rate_rad_s, p.loaded_rate_rad_s);
            if free < 1. {
                wheel = motor;
            }
        }
        self.motor = motor;
        self.wing = wheel;
        self.angle += dt * (free * uw + (1. - free) * wheel);
        if bench.is_none() && self.angle.abs() > self.travel_limit {
            #[cfg(not(target_arch = "wasm32"))]
            {
                self.impact_rad_s = self.impact_rad_s.max(self.wing.abs());
            }
            self.angle = self.angle.clamp(-self.travel_limit, self.travel_limit);
            self.wing = 0.;
            self.motor = 0.;
        }
        loss
    }

    /// A stationary output with +/- one count of reading error can span
    /// two counts. Require three counts toward the demand from one fixed
    /// anchor. A direction change on its own never resets this timer.
    fn check_progress(&mut self, demand: bool, error: f64, stopped: bool, dt: f64) -> bool {
        let waiting = if self.p.has_health() {
            if !demand {
                self.progress_from = None;
                false
            } else {
                let start = self.progress_from.get_or_insert(self.observed);
                let counts = ((self.observed - *start) / ENCODER_RAD).round();
                if counts * error.signum() >= 3. {
                    *start = self.observed;
                    false
                } else {
                    true
                }
            }
        } else {
            stopped
        };
        if waiting {
            self.jam += dt;
        } else {
            self.jam = 0.;
        }
        self.jam + 1e-12 >= self.p.stall_ms as f64 * 0.001
    }

    /// The position loop consumes only angular errors and rotor velocity.
    /// Jam observation is based on failed motion, never on fault truth.
    fn tick(&mut self, cmd: [f64; 4], dt: f64, bench: Option<bool>) -> Interval {
        let [request, load, permit, jam] = cmd;
        let p = self.p;
        let enabled = permit == 1. && !self.summary.tripped;
        let mut monitor = 0.;
        let before = self.observed;
        if let Some(a) = p.v2 {
            // The low-power monitor polls at its own cadence. A changed
            // request can wake from the last retained measurement.
            let poll = self.summary.elapsed_s + 1e-10 >= self.next_poll;
            if poll {
                self.next_poll += a.monitor_ms as f64 * 0.001;
                if !self.awake {
                    monitor = a.monitor_j / dt;
                    self.summary.breakdown.as_mut().unwrap().polls += 1;
                }
            }
            if self.awake || poll {
                self.observed = (self.angle / ENCODER_RAD).round() * ENCODER_RAD;
            }
            if (request - self.observed) * (self.last_request - self.observed) < 0. {
                self.static_time = 0.;
                self.integral = 0.;
            }
            self.last_request = request;
        } else {
            self.observed = self.angle;
        }
        let error = (request - self.observed).abs();
        let mut wake = 0.;
        let powered_hold = p.planetary.is_some_and(|g| g.brake_nm == 0.);
        if !enabled {
            self.awake = false;
            self.quiet = 0.;
            self.waking = 0.;
        } else if !self.awake && (powered_hold || error >= p.wake_band_rad || bench.is_some()) {
            self.awake = true;
            self.waking = p.wake_ms as f64 * 0.001;
            self.summary.wakes += 1;
            wake = p.wake_j / dt;
        } else if self.awake && self.waking <= 0. && bench.is_none() && !powered_hold {
            let settled = if p.has_health() {
                self.observed == before
            } else {
                self.wing.abs() < 0.015
            };
            if error <= p.hold_band_rad && self.motor.abs() < 0.015 && settled {
                self.quiet += dt;
                if self.quiet + 1e-12 >= p.sleep_ms as f64 * 0.001 {
                    self.awake = false;
                    self.quiet = 0.;
                }
            } else {
                self.quiet = 0.;
            }
        }
        let waking = self.waking > 1e-12;
        let active = self.awake && !waking;
        let old_mag = self.id * self.id + self.iq * self.iq;
        let short = if active && bench.is_none() {
            self.short_step(request, error, dt)
        } else {
            None
        };
        let (mut x, demand) = match short {
            Some(s) => (s, 0.),
            None => self.regulate(active, request, bench == Some(true), dt),
        };
        let angle = self.angle;
        let omega = self.motor * p.ratio;
        let gear = self.mechanical(load, jam == 1., bench, dt);
        if waking {
            self.waking = (self.waking - dt).max(0.);
        }
        let travel = (angle - self.angle).abs();
        let shaft_v = (self.angle - angle) / dt;
        // Wake and hold are intentionally different. Once awake, even a
        // small unfinished adjustment must spend the same stall budget.
        let demand_motion = active
            && !x.shorted
            && (bench.is_some()
                || error
                    > if p.has_health() {
                        p.hold_band_rad
                    } else {
                        p.wake_band_rad
                    });
        let stalled = demand_motion
            && if p.has_health() {
                // No credit for movement inside backlash or for issuing q
                // current without observed output motion.
                self.observed == before
            } else {
                shaft_v.abs() < 0.005 && self.motor.abs() < 0.005 && self.iq.abs() > 0.005
            };
        // Scoring only, never used by the inner regulator or health channel.
        if demand_motion && jam == 1. {
            self.first_demand_ms
                .get_or_insert((self.summary.elapsed_s * 1000.).round() as u64);
        }
        // stallS measures intervals with no observed movement. The trip
        // timer separately rejects dither and motion away from demand.
        let no_progress = self.check_progress(demand_motion, request - self.observed, stalled, dt);
        let mag = self.id * self.id + self.iq * self.iq;
        let dmag = 0.75 * p.inductance() * (mag - old_mag) / dt;
        let pwm = active && !x.shorted;
        let ripple = if pwm { p.ripple() } else { 0. };
        let ripple_square = 0.25 * ripple * ripple;
        let copper = 1.5 * p.resistance_ohm * mag + p.resistance_ohm * ripple_square;
        let speed = (omega + self.motor * p.ratio) * 0.5;
        let rotor = p.torque_nm_per_a * self.iq * speed;
        let drag_loss =
            (p.motor_drag_nm + p.motor_viscous_nm_per_rad_s * speed.abs()) * speed.abs();
        // No regenerative credit. Charge positive magnetic storage changes
        // explicitly and dump braking work and field collapse locally.
        // While shorted the rotor and field supply winding and path losses.
        // Keep them out of the pack ledger and count local heat only once.
        let short_heat = if x.shorted {
            1.5 * p.resistance() * mag
        } else {
            0.
        };
        let winding_heat = copper;
        let (shaft, copper, dmag) = if x.shorted {
            (0., 0., 0.)
        } else {
            (rotor.max(0.), copper, dmag)
        };
        let gear = gear.min(shaft);
        let release = if self.awake {
            p.planetary.map_or(0., |g| g.release_w)
        } else {
            0.
        };
        let driver = (if self.awake { p.active_w } else { p.standby_w }) + monitor + release;
        let electrical = shaft + copper + dmag.max(0.);
        let inverter = if let (Some(a), Some(b)) = (p.v2, self.summary.breakdown.as_mut()) {
            let f = if pwm { a.switch_hz } else { 0. };
            let conduction = if x.shorted {
                0.
            } else {
                (1.5 * mag + ripple_square) * a.path()
            };
            let switching = 3.
                * std::f64::consts::FRAC_2_PI
                * mag.sqrt()
                * f
                * (p.rail_v * a.edge_s * 0.5 + 2. * a.dead_s * a.diode_v);
            let gate = 6. * a.gate_charge_c * a.gate_v * f / a.gate_efficiency;
            let capacitive = 3. * a.parasitic_f * p.rail_v * p.rail_v * f;
            let dh = dt / 3600.;
            b.conduction_wh += conduction * dh;
            b.switching_wh += switching * dh;
            b.gate_wh += gate * dh;
            b.capacitive_wh += capacitive * dh;
            b.monitor_wh += monitor * dh;
            b.ripple_copper_wh += ripple_square * p.resistance_ohm * dh;
            conduction + switching + gate + capacitive
        } else {
            electrical * (1. / p.inverter_efficiency - 1.)
        };
        let bus = electrical + inverter + driver + wake;
        let dumped = if x.shorted {
            0.
        } else {
            (-rotor).max(0.) + (-dmag).max(0.)
        };
        self.temp += dt
            * (winding_heat + drag_loss + dumped - (self.temp - p.ambient_c) / p.thermal_k_w)
            / p.heat_capacity_j_k;
        let m = &mut self.summary;
        m.tripped |= self.temp >= p.max_c || no_progress;
        if m.tripped && self.trip_ms.is_none() {
            self.trip_ms = Some(((m.elapsed_s + dt) * 1000.).round() as u64);
            self.reason = if self.temp >= p.max_c {
                HealthReason::Thermal
            } else {
                HealthReason::Stall
            };
        }
        if !enabled {
            m.disabled_s += dt;
        } else if waking {
            m.waking_s += dt;
        } else if self.awake {
            m.active_s += dt;
        } else {
            m.sleep_s += dt;
        }
        if !self.awake {
            m.hold_slip_rad += travel;
        }
        if stalled {
            m.stall_s += dt;
        }
        m.peak_w = m.peak_w.max(bus);
        m.peak_a = m.peak_a.max(mag.sqrt() + 0.5 * ripple);
        m.peak_c = m.peak_c.max(self.temp);
        m.peak_load_nm = m.peak_load_nm.max(load.abs());
        m.peak_torque_nm = m.peak_torque_nm.max(x.achieved_nm.abs());
        m.peak_demand_nm = m.peak_demand_nm.max(demand.abs());
        m.peak_rate_rad_s = m.peak_rate_rad_s.max(shaft_v.abs());
        m.travel_rad += travel;
        m.elapsed_s += dt;
        if x.current_limited {
            m.current_limited_s += dt;
        }
        if x.voltage_limited {
            m.voltage_limited_s += dt;
        }
        let tracking_error = (request - angle).abs();
        self.squares += tracking_error * tracking_error * dt;
        m.peak_error_rad = m.peak_error_rad.max(tracking_error);
        let dh = dt / 3600.;
        m.bus_wh += bus * dh;
        m.release_wh += release * dh;
        if x.shorted {
            m.short_entries += u64::from(!self.sample.shorted);
            m.short_s += dt;
            m.short_heat_wh += short_heat * dh;
            m.short_peak_a = m.short_peak_a.max(mag.sqrt());
        }
        if enabled && error <= p.hold_band_rad {
            m.in_band_wh += bus * dh;
            m.in_band_s += dt;
        }
        if load * shaft_v > 0. && omega * self.iq <= 0. {
            m.backdrive_rad += travel;
        }
        m.copper_wh += copper * dh;
        m.mechanical_wh += (shaft - gear) * dh;
        m.gear_loss_wh += gear * dh;
        m.driver_wh += driver * dh;
        m.inverter_wh += inverter * dh;
        m.wake_wh += wake * dh;
        m.magnetic_wh += dmag.max(0.) * dh;
        m.brake_wh += dumped * dh;
        m.motor_drag_wh += drag_loss * dh;
        m.shaft_friction_wh += p.total_drag_nm() * shaft_v.abs() * dh;
        m.opposing_load_wh += (-load * shaft_v).max(0.) * dh;
        m.assisting_load_wh += (load * shaft_v).max(0.) * dh;
        x.bus_w = bus;
        x.temp_c = self.temp;
        x.enabled = enabled;
        x.sleeping = !self.awake && enabled;
        x.waking = waking;
        x.tripped = m.tripped;
        x.angle_rad = self.angle;
        x.speed_rad_s = shaft_v;
        x.motor_rad_s = self.motor * p.ratio;
        x.opposing_nm = -load * (request - self.observed).signum();
        let static_amps = p
            .allowance()
            .min(p.rail_v * 0.5773502691896258 / p.resistance());
        x.breakaway_nm = ((p.torque_nm_per_a * static_amps - p.motor_drag_nm)
            * p.ratio
            * m.breakaway_efficiency
            - p.total_drag_nm())
        .min(p.rating_nm - p.motor_drag_nm * p.ratio * m.breakaway_efficiency - p.total_drag_nm());
        x.no_progress_ms = 1000. * self.jam;
        if m.tripped && m.trip_sample.is_none() {
            m.trip_sample = Some(x);
        }
        self.sample = x;
        Interval {
            bus,
            copper,
            mechanical: shaft - gear,
            gear,
            electronics: driver + wake,
            conversion: inverter + dmag.max(0.),
            peak_a: mag.sqrt() + 0.5 * ripple,
            request_a: x.iq_request_a.abs(),
            effort: x.achieved_nm.abs(),
            emf: (omega * p.torque_nm_per_a / 1.5).abs(),
            stall: stalled,
            limited: x.current_limited || x.voltage_limited,
        }
    }

    pub fn advance(&mut self, cmd: [f64; 4], seconds: f64) -> Interval {
        let n = (seconds * 1000. / self.p.inner_ms - 1e-12).ceil().max(1.) as usize;
        let mut sum = Interval::default();
        for _ in 0..n {
            let i = self.tick(cmd, seconds / n as f64, None);
            sum.bus += i.bus;
            sum.copper += i.copper;
            sum.mechanical += i.mechanical;
            sum.gear += i.gear;
            sum.electronics += i.electronics;
            sum.conversion += i.conversion;
            sum.peak_a = sum.peak_a.max(i.peak_a);
            sum.request_a = sum.request_a.max(i.request_a);
            sum.effort = sum.effort.max(i.effort);
            sum.emf = sum.emf.max(i.emf);
            sum.stall |= i.stall;
            sum.limited |= i.limited;
        }
        for mean in [
            &mut sum.bus,
            &mut sum.copper,
            &mut sum.mechanical,
            &mut sum.gear,
            &mut sum.electronics,
            &mut sum.conversion,
        ] {
            *mean /= n as f64;
        }
        sum
    }
}

#[derive(Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Duty {
    pub step_ms: u64,
    pub initial_rad: f64,
    pub samples: Vec<[f64; 4]>,
}

#[derive(Default, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Tracking {
    rms_error_rad: f64,
    over_s: f64,
    max_over_s: f64,
    enabled_s: f64,
    within_band_s: f64,
    squared_error_rad2_s: f64,
    #[serde(skip)]
    consecutive: f64,
}
impl Tracking {
    pub fn observe(&mut self, cmd: [f64; 4], angle: f64, dt: f64) {
        let e = (cmd[0] - angle).abs();
        if cmd[2] == 1. {
            self.enabled_s += dt;
            self.squared_error_rad2_s += e * e * dt;
            self.rms_error_rad = (self.squared_error_rad2_s / self.enabled_s).sqrt();
            if e < 0.01 {
                self.within_band_s += dt;
            }
        }
        if cmd[2] == 1. && e > 0.22 {
            self.over_s += dt;
            self.consecutive += dt;
            self.max_over_s = self.max_over_s.max(self.consecutive);
        } else {
            self.consecutive = 0.;
        }
    }
}

#[cfg(not(target_arch = "wasm32"))]
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Sweep {
    schema: u32,
    workers: usize,
    profiles: Vec<Profile>,
    duties: Vec<Duty>,
    #[serde(default)]
    compact: bool,
}

#[cfg(not(target_arch = "wasm32"))]
fn spin(p: &Profile, load: f64, free: bool) -> (Summary, f64, Option<f64>, bool, bool) {
    let mut drive = Drive::new(p, 0.);
    let n = (p.dyno_ms as f64 / p.inner_ms).ceil() as usize;
    let dt = p.dyno_ms as f64 * 0.001 / n as f64;
    let mut rise = None;
    let mut last = 0.;
    let mut voltage = false;
    let mut current = false;
    let at = n * 3 / 4;
    for i in 0..n {
        if i == at {
            last = drive.angle;
        }
        drive.tick([drive.angle + 1., -load, 1., 0.], dt, Some(free));
        if rise.is_none() && drive.wing >= 0.95 * p.loaded_rate_rad_s {
            rise = Some((i + 1) as f64 * dt * 1000.);
        }
        if i >= at {
            voltage |= drive.sample.voltage_limited;
            current |= drive.sample.current_limited;
        }
    }
    let speed = (drive.angle - last) / (dt * (n - at) as f64);
    (drive.report(), speed, rise, voltage, current)
}

#[cfg(not(target_arch = "wasm32"))]
fn dyno(p: &Profile, compact: bool) -> Value {
    let (m, speed, rise, voltage, current) = spin(p, p.rating_nm, true);
    let governed = spin(p, p.rating_nm, false);
    let margin = spin(p, p.rating_nm * p.dyno_margin, false);
    let mut hold = Drive::new(p, 0.);
    hold.advance([0., -p.rating_nm, 0., 0.], p.dyno_ms as f64 * 0.001);
    // Analytic q-axis current headroom at the requested loaded rate,
    // including the d voltage needed for cross-coupling cancellation.
    let w = p.loaded_rate_rad_s * p.ratio;
    let back = w * p.torque_nm_per_a / 1.5;
    let a = p.resistance().powi(2) + (w * p.pole_pairs as f64 * p.inductance()).powi(2);
    let b = 2. * p.resistance() * back;
    let c = back * back - p.rail_v * p.rail_v / 3.;
    let iq = ((-b + (b * b - 4. * a * c).max(0.).sqrt()) / (2. * a)).clamp(0., p.allowance());
    let available = ((p.torque_nm_per_a * iq - p.motor_drag_nm - p.motor_viscous_nm_per_rad_s * w)
        * m.efficiency
        * p.ratio
        - p.total_drag_nm())
    .max(0.);
    let static_kt = p.torque_nm_per_a * p.ratio * m.breakaway_efficiency;
    let start_a = p
        .allowance()
        .min(p.rail_v * 0.5773502691896258 / p.resistance());
    let losses = p.motor_drag_nm * p.ratio * m.breakaway_efficiency + p.total_drag_nm();
    let mut result = json!({"speedRadS":speed,"riseMs":rise,"riseOK":rise.is_some_and(|t|t<=p.dyno_rise_ms as f64),
        "peakA":m.peak_a,"peakW":m.peak_w,"standbyW":hold.report().mean_w,"locked":m.locked,
        "efficiency":m.efficiency,"reverseEfficiency":m.reverse_efficiency,
        "breakawayEfficiency":m.breakaway_efficiency,
        "breakawayNm":(start_a*static_kt-losses).max(0.),
        "governedBreakawayNm":((start_a*static_kt).min(p.rating_nm)-losses).max(0.),
        "holdSlipRad":hold.summary.hold_slip_rad,"governedSpeedRadS":governed.1,
        "governedTripped":governed.0.tripped,"marginSpeedRadS":margin.1,
        "marginTripped":margin.0.tripped,"tripped":m.tripped,"peakC":m.peak_c,
        "sustainedVoltageLimit":voltage,"sustainedCurrentLimit":current,
        "availableNmAtTarget":available});
    if !compact {
        let mut envelope = Vec::new();
        for f in [0., 0.5, p.dyno_margin, 1.] {
            let load = f * p.rating_nm;
            let (u, v, _, _, _) = spin(p, load, true);
            let (_, g, _, _, _) = spin(p, load, false);
            envelope.push(json!({"loadNm":load,"speedRadS":v,"governedSpeedRadS":g,
                  "peakW":u.peak_w,"peakA":u.peak_a}));
        }
        result["envelope"] = Value::Array(envelope);
    }
    result
}

/// A single native process owns the duty arrays. Workers borrow these
/// immutable arrays and return results in input profile order.
#[cfg(not(target_arch = "wasm32"))]
pub fn sweep() {
    use std::{
        io,
        sync::{
            atomic::{AtomicUsize, Ordering},
            OnceLock,
        },
    };
    let b: Sweep = serde_json::from_reader(io::stdin().lock()).expect("invalid worm study");
    assert!(
        b.schema == 1
            && (1..=32).contains(&b.workers)
            && !b.profiles.is_empty()
            && b.profiles.iter().all(Profile::valid)
    );
    for d in &b.duties {
        assert!(
            (1..=20).contains(&d.step_ms)
                && !d.samples.is_empty()
                && d.initial_rad.abs() <= 1.571
                && d.samples.iter().all(|x| x[0].abs() <= 1.571
                    && x[1].abs() <= 1e3
                    && (x[2] == 0. || x[2] == 1.)
                    && (x[3] == 0. || x[3] == 1.))
        );
    }
    let next = AtomicUsize::new(0);
    let rows: Vec<_> = (0..b.profiles.len()).map(|_| OnceLock::new()).collect();
    std::thread::scope(|scope| {
        for _ in 0..b.workers.min(rows.len()) {
            scope.spawn(|| loop {
                let i = next.fetch_add(1, Ordering::Relaxed);
                let Some(p) = b.profiles.get(i) else {
                    break;
                };
                let runs: Vec<_> = b
                    .duties
                    .iter()
                    .map(|d| {
                        let mut s = Drive::new(p, d.initial_rad);
                        let dt = d.step_ms as f64 * 0.001;
                        for &cmd in &d.samples {
                            s.advance(cmd, dt);
                        }
                        s.report()
                    })
                    .collect();
                rows[i]
                    .set(json!({"dyno":dyno(p,b.compact),"runs":runs}))
                    .unwrap();
            });
        }
    });
    let result: Vec<_> = rows.into_iter().map(|r| r.into_inner().unwrap()).collect();
    serde_json::to_writer(io::stdout().lock(), &result).unwrap();
}

#[cfg(all(test, not(target_arch = "wasm32")))]
mod tests {
    use super::*;

    // Rounded 2250S012BX4-like test fixture. Studies resolve motor choices
    // and installation from BlueDogWormDrive, not these test values.
    #[test]
    fn seal_is_additive_and_keeps_the_nominal_mount() {
        let base = v2();
        let sealed = Profile {
            seal_nm: Some(0.05),
            ..base
        };
        assert_eq!(sealed.friction_nm, base.friction_nm);
        assert!((sealed.total_drag_nm() - base.total_drag_nm() - 0.05).abs() < 1e-12);
        assert!(json!(base).get("sealNm").is_none());
        assert_eq!(json!(sealed)["sealNm"], 0.05);
    }

    fn trial() -> Profile {
        Profile {
            rail_v: 12.,
            ratio: 200.,
            torque_nm_per_a: 0.01722,
            resistance_ohm: 0.775,
            inductance_h: 31.4e-6,
            pole_pairs: 2,
            current_limit_a: 1.83,
            motor_inertia_kg_m2: 1e-6,
            wing_inertia_kg_m2: 0.01547,
            lead_rad: 0.07130746478529,
            friction_coefficient: 0.07,
            static_friction_coefficient: 0.10,
            pregear_efficiency: 0.90,
            friction_nm: 0.02,
            seal_nm: None,
            motor_drag_nm: 0.0008,
            motor_viscous_nm_per_rad_s: 2.48e-6,
            backlash_rad: 0.003,
            sleep_ms: 20,
            wake_ms: 5,
            wake_j: 0.0005,
            standby_w: 0.0036,
            active_w: 0.16,
            inverter_efficiency: 0.90,
            thermal_k_w: 18.5,
            heat_capacity_j_k: 3.43,
            ambient_c: 25.,
            max_c: 125.,
            loaded_rate_rad_s: 1.45,
            rating_nm: 2.25,
            position_tau_s: 0.18,
            speed_tau_s: 0.025,
            current_tau_s: 0.0005,
            hold_band_rad: 0.003,
            wake_band_rad: 0.007,
            stall_ms: 500,
            dyno_ms: 2000,
            dyno_rise_ms: 500,
            inner_ms: 1.,
            dyno_margin: 0.9,
            v2: None,
            planetary: None,
        }
    }

    fn v2() -> Profile {
        Profile {
            standby_w: 0.0023,
            active_w: 0.07737,
            inverter_efficiency: 1.,
            v2: Some(Assembly {
                monitor_ms: 20,
                breakaway_ms: 100,
                monitor_j: 16e-6,
                mosfet_ohm: 0.032,
                shunt_ohm: 0.01,
                switch_hz: 40000.,
                edge_s: 50e-9,
                dead_s: 200e-9,
                diode_v: 0.85,
                gate_charge_c: 3e-9,
                gate_v: 6.,
                gate_efficiency: 0.85,
                parasitic_f: 500e-12,
                choke_h: 0.00015,
                choke_ohm: 0.06,
                ripple_fraction: 0.25,
            }),
            ..trial()
        }
    }

    #[test]
    fn intermittent_hold_recaptures_and_opens_on_trip_or_permission_loss() {
        let mut p = v2();
        p.planetary = Some(Planetary {
            short_fraction: Some(0.8),
            correction_tau_s: None,
            start_factor: 0.94,
            brake_nm: 0.,
            release_w: 0.,
        });
        assert!(p.valid());
        let mut d = Drive::new(&p, 0.);
        d.advance([0., 0., 1., 0.], 0.1);
        assert!(d.sample.shorted);
        for sign in [-1., 1.] {
            d.motor = sign * 0.01;
            let x = d.short_step(0., 0., 0.001).unwrap();
            assert!(sign * x.iq_a < 0.);
            assert!(d.short_step(0., p.wake_band_rad, 0.001).is_none());
            d.motor = sign * 100.;
            assert!(d.short_step(0., 0., 0.001).is_none());
        }
        let mut d = Drive::new(&p, 0.);
        d.advance([0., 0., 1., 0.], 0.1);
        d.advance([0., 0.75, 1., 0.], 1.);
        assert!(d.summary.short_heat_wh > 0. && d.summary.short_peak_a <= p.allowance() * 0.8);
        assert!(d.summary.short_s < 1.);
        d.advance([0., 0., 0., 0.], 0.01);
        assert!(!d.sample.shorted && d.iq == 0.);
        d.advance([1., 0., 1., 1.], 0.7);
        assert!(d.summary.tripped && !d.sample.shorted);
        assert!((d.summary.trip_sample.unwrap().no_progress_ms - 500.).abs() < 1e-6);
        d.advance([d.angle, 0., 1., 0.], 0.01);
        assert!(!d.sample.enabled && !d.sample.shorted);
        p.planetary.as_mut().unwrap().short_fraction = Some(1.);
        assert!(!p.valid());
    }

    #[test]
    fn spring_brake_has_finite_capacity_and_costs_power_on_release() {
        let mut p = v2();
        p.planetary = Some(Planetary {
            short_fraction: None,
            correction_tau_s: None,
            start_factor: 0.94,
            brake_nm: 2.5,
            release_w: 1.5,
        });
        assert!(p.valid());
        let mut d = Drive::new(&p, 0.);
        d.advance([0., -1., 0., 0.], 1.);
        assert_eq!(d.angle, 0.);
        assert_eq!(d.summary.release_wh, 0.);
        d.advance([0.5, 0., 1., 1.], 0.7);
        assert!(d.summary.tripped && d.summary.release_wh > 0.);
        let cost = d.summary.release_wh;
        d.advance([0.5, 1., 1., 0.], 1.);
        assert_eq!(cost, d.summary.release_wh);
        assert_eq!(d.angle, 0.);
        d.advance([0., 5., 0., 0.], 1.);
        assert!(d.angle > 0.1);
        p.planetary.as_mut().unwrap().release_w = 0.;
        assert!(!p.valid());
        p.planetary.as_mut().unwrap().brake_nm = 0.;
        let mut free = Drive::new(&p, 0.);
        free.advance([0., 0., 1., 0.], 1.);
        assert!(free.awake && free.summary.in_band_wh > 0.);
        free.advance([0., 1., 0., 0.], 1.);
        assert!(free.angle > 0.1);
    }

    #[test]
    fn approach_respects_hold_resolution_and_installed_limit() {
        let p = v2();
        for dir in [-1., 1.] {
            let e = dir * (p.hold_band_rad + 1e-8);
            assert_eq!(p.request_speed(dir * p.hold_band_rad), 0.);
            let v = p.request_speed(e);
            assert!((0.09..0.1).contains(&(v * dir)));
            assert_eq!(p.request_speed(dir * 1.5), dir * p.loaded_rate_rad_s);
            assert_eq!(Profile { inner_ms: 0.5, ..p }.request_speed(e), v);
            assert_eq!(trial().request_speed(e), e / p.position_tau_s);
            assert_eq!(
                Profile {
                    hold_band_rad: 0.5 * ENCODER_RAD,
                    ..p
                }
                .request_speed(e),
                e / p.position_tau_s
            );
        }
    }

    #[test]
    fn reversal_settles_on_both_sides_without_repeated_wake() {
        for ms in [1., 0.5] {
            let p = Profile {
                inner_ms: ms,
                position_tau_s: 0.30,
                ..v2()
            };
            let mut peak = 0f64;
            let mut max_active = 0f64;
            for load in [-0.15, 0., 0.15] {
                for sign in [-1., 1.] {
                    let mut d = Drive::new(&p, 0.);
                    for dir in [sign, -sign, sign] {
                        let target = dir * 0.012;
                        let at = d.summary.active_s;
                        let n = d.summary.wakes;
                        for step in 0..1200 {
                            d.advance([target, load, 1., 0.], 0.001);
                            peak = peak.max((d.angle - target) * dir);
                            assert!(!d.summary.tripped);
                            if step >= 1000 {
                                assert!(d.sample.sleeping);
                            }
                        }
                        max_active = max_active.max(d.summary.active_s - at);
                        assert_eq!(d.summary.wakes, n + 1);
                        assert!((target - d.angle).abs() <= p.hold_band_rad + ENCODER_RAD);
                    }
                }
            }
            eprintln!("V2 approach {ms} ms peak overshoot {peak} rad active {max_active} s");
            assert!(peak <= p.hold_band_rad + ENCODER_RAD);
        }
    }

    #[test]
    fn charged_monitor_samples_sleeping_encoder_only_on_schedule() {
        let p = v2();
        assert!(p.valid());
        let wire = json!(p);
        assert_eq!(wire["v2"]["monitorMs"], 20);
        assert_eq!(wire["v2"]["gateChargeC"], 3e-9);
        assert_eq!(wire["v2"]["switchHz"], 40000.);
        assert!(json!(trial()).get("v2").is_none());
        assert!(json!(Drive::new(&trial(), 0.).report())
            .get("monitorWh")
            .is_none());
        let mut bad = p;
        bad.inverter_efficiency = 0.85;
        assert!(!bad.valid());
        let mut d = Drive::new(&p, 0.);
        d.advance([0., 0., 1., 0.], 0.005);
        // A shaft displacement while asleep cannot wake the local servo
        // until the monitor sees it. No fresh command in this interval.
        d.angle = 0.012;
        d.advance([0., 0., 1., 0.], 0.015);
        assert_eq!(d.summary.wakes, 0);
        d.advance([0., 0., 1., 0.], 0.001);
        assert_eq!(d.summary.wakes, 1);
        assert_eq!(d.summary.breakdown.unwrap().polls, 2);
        let mut hold = Drive::new(&p, 0.);
        hold.advance([0., 0., 0., 0.], 1.);
        let m = hold.report();
        assert_eq!(m.breakdown.unwrap().polls, 50);
        assert!(json!(m)["ripplePpA"].is_number());
        assert!(json!(m)["endRateRadS"].is_number());
        assert!((m.mean_w - 0.0031).abs() < 1e-12 && (m.standby_w - m.mean_w).abs() < 1e-12);
        assert_eq!(m.inverter_wh, 0.);
    }

    #[test]
    fn stationary_encoder_dither_and_reversals_cannot_hide_a_jam() {
        for sign in [-1., 1.] {
            for reverse in [false, true] {
                let mut d = Drive::new(&v2(), 0.);
                for k in 0..500 {
                    d.observed = sign * ENCODER_RAD * if k % 2 == 0 { -1. } else { 1. };
                    let target = if reverse && k / 50 % 2 == 1 {
                        -sign
                    } else {
                        sign
                    };
                    assert_eq!(
                        d.check_progress(true, target - d.observed, false, 0.001),
                        k == 499
                    );
                }
            }
            let mut d = Drive::new(&v2(), 0.);
            for k in 0..11 {
                d.advance([if k % 2 == 0 { sign } else { -sign }, 0., 1., 1.], 0.05);
            }
            assert_eq!(d.reason, HealthReason::Stall);
            assert_eq!(d.trip_ms, Some(505));
        }
    }

    #[test]
    fn slow_measured_travel_accumulates_only_in_the_requested_direction() {
        for sign in [-1., 1.] {
            for toward in [false, true] {
                let mut d = Drive::new(&v2(), 0.);
                // A count every 150 ms gives three counts in 450 ms.
                for k in 0..1500 {
                    d.observed = (k / 150) as f64 * ENCODER_RAD * if toward { sign } else { -sign };
                    let alarm = d.check_progress(true, sign - d.observed, k % 150 != 0, 0.001);
                    assert_eq!(alarm, !toward && k >= 499);
                }
            }
        }
    }

    #[test]
    fn awake_small_stall_latches_but_dormant_jam_remains_unobservable() {
        let p = v2();
        let mut d = Drive::new(&p, 0.);
        let small = [0.005, 0., 1., 1.];
        d.advance(small, 1.);
        assert_eq!(d.first_demand_ms, None);
        assert_eq!(d.reason, HealthReason::None);
        d.advance([0.1, 0., 1., 1.], 0.1);
        d.advance(small, 0.3);
        assert_eq!(d.first_demand_ms, Some(1005));
        assert_eq!(d.reason, HealthReason::None);
        d.advance(small, 0.12);
        assert_eq!(d.reason, HealthReason::Stall);
        assert_eq!(d.trip_ms, Some(1505));
        d.advance([0., 0., 0., 0.], 0.1);
        d.advance([1., 0., 1., 0.], 0.5);
        assert!(d.sample.tripped && !d.sample.enabled && d.angle == 0.);
        let mut t = Drive::new(&Profile { max_c: 25.001, ..p }, 0.);
        t.advance([1., 0., 1., 1.], 0.5);
        assert_eq!(t.reason, HealthReason::Thermal);
    }

    #[test]
    fn interrupted_demand_cools_and_reverses_without_false_trip() {
        let mut d = Drive::new(&v2(), 0.);
        d.advance([0.1, 0., 1., 1.], 0.4);
        d.advance([0., 0., 0., 1.], 0.01);
        d.advance([-0.1, 0., 1., 1.], 0.3);
        assert_eq!(d.reason, HealthReason::None);
        d.advance([-0.1, 0., 1., 0.], 1.);
        assert_eq!(d.reason, HealthReason::None);
        assert!((d.angle + 0.1).abs() < 0.01);
    }

    #[test]
    fn small_step_breaks_static_load_in_both_directions() {
        for dir in [-1., 1.] {
            let mut old = Drive::new(&trial(), 0.);
            let mut revised = Drive::new(&v2(), 0.);
            // Establish contact against a torque before enabling.
            for d in [&mut old, &mut revised] {
                d.advance([0., -0.8 * dir, 0., 0.], 0.1);
                d.advance([0.008 * dir, -0.8 * dir, 1., 0.], 1.);
                eprintln!(
                    "small correction: angle {} stall {} s trip {:?}",
                    d.angle, d.summary.stall_s, d.trip_ms
                );
            }
            assert!(old.summary.tripped);
            assert!(!revised.summary.tripped && revised.angle * dir > 0.003);
        }
    }

    #[test]
    fn v2_inverter_and_monitor_balance_under_reversals() {
        let mut values = vec![];
        for ms in [1., 0.5] {
            let p = Profile {
                inner_ms: ms,
                ..v2()
            };
            let mut d = Drive::new(&p, 0.);
            for x in [0., 0.35, -0.35, 0.1, 0.] {
                for _ in 0..180 {
                    d.advance([x, -0.15, 1., 0.], 0.01);
                }
            }
            let m = d.report();
            let b = m.breakdown.unwrap();
            assert!(!m.tripped);
            assert!(
                (m.inverter_wh - b.conduction_wh - b.switching_wh - b.gate_wh - b.capacitive_wh)
                    .abs()
                    < 1e-11
            );
            assert!(
                b.ripple_copper_wh > 0.
                    && b.ripple_copper_wh < m.copper_wh
                    && b.monitor_wh > 0.
                    && b.monitor_wh < m.driver_wh
            );
            assert!(
                (m.bus_wh
                    - m.copper_wh
                    - m.gear_loss_wh
                    - m.mechanical_wh
                    - m.inverter_wh
                    - m.driver_wh
                    - m.wake_wh
                    - m.magnetic_wh)
                    .abs()
                    < 1e-11
            );
            assert!(
                m.peak_a <= p.current_limit_a + 1e-10 && m.peak_torque_nm <= p.rating_nm + 1e-10
            );
            let dyno = dyno(&p, true);
            eprintln!(
                "V2 inner {ms} ms: mean {} W travel {} rad endpoint {} dyno {dyno}",
                m.mean_w, m.travel_rad, d.angle
            );
            values.push(m);
        }
        assert!((values[0].mean_w / values[1].mean_w - 1.).abs() < 0.1);
        assert!((values[0].travel_rad / values[1].travel_rad - 1.).abs() < 0.02);
    }

    #[test]
    fn power_cut_under_signed_load_exposes_backdrive() {
        for dir in [1., -1.] {
            for locked in [true, false] {
                let mut p = v2();
                if locked {
                    p.friction_coefficient = 0.10;
                    p.static_friction_coefficient = 0.14;
                } else {
                    p.friction_coefficient = 0.03;
                    p.static_friction_coefficient = 0.035;
                }
                let mut d = Drive::new(&p, 0.);
                d.advance([dir, -0.1 * dir, 1., 0.], 0.25);
                assert!(d.wing * dir > 0.1);
                d.advance([dir, 2.25 * dir, 0., 0.], 1.5);
                let m = d.report();
                assert!(if locked {
                    m.hold_slip_rad < 0.2
                } else {
                    m.hold_slip_rad > 0.5
                });
                assert_eq!(d.sample.iq_a, 0.);
            }
        }
    }

    #[test]
    fn scopes_fields_and_rejects_nonphysical_inputs() {
        let p = trial();
        assert!(p.valid());
        let mut v = json!(p);
        for k in [
            "thermalKW",
            "heatCapacityJK",
            "motorViscousNmPerRadS",
            "wingInertiaKgM2",
            "ratio",
            "loadedRateRadS",
            "currentTauS",
            "leadRad",
        ] {
            assert!(v[k].is_number(), "{k}");
        }
        assert!(json!(Tracking::default())["squaredErrorRad2S"].is_number());
        v["secretLoad"] = json!(0.);
        assert!(serde_json::from_value::<Profile>(v).is_err());
        for p in [
            Profile { ratio: 0., ..p },
            Profile {
                seal_nm: Some(-0.01),
                ..p
            },
            Profile { inner_ms: 0., ..p },
            Profile {
                friction_coefficient: 0.2,
                ..p
            },
            Profile {
                wing_inertia_kg_m2: -0.1,
                ..p
            },
            Profile {
                wake_band_rad: p.hold_band_rad,
                ..p
            },
            Profile { max_c: 24., ..p },
        ] {
            assert!(!p.valid());
        }
    }

    #[test]
    fn disabled_holds_only_across_the_lock_boundary() {
        let p = trial();
        for (profile, locked) in [
            (p, true),
            (
                Profile {
                    static_friction_coefficient: 0.035,
                    friction_coefficient: 0.03,
                    ..p
                },
                false,
            ),
        ] {
            let mut d = Drive::new(&profile, 0.);
            d.advance([0.3, -1., 0., 0.], 0.35);
            let m = d.report();
            assert_eq!(m.locked, locked);
            assert_eq!(m.wakes, 0);
            assert_eq!(m.peak_a, 0.);
            assert!((m.mean_w - p.standby_w).abs() < 1e-11);
            if locked {
                assert!((m.hold_slip_rad - 0.5 * p.backlash_rad).abs() < 1e-9);
            } else {
                assert!(m.hold_slip_rad > 0.1);
            }
        }
    }

    #[test]
    fn wake_regulation_and_loss_of_permission_do_not_consume_load_truth() {
        let p = trial();
        let mut a = Drive::new(&p, 0.);
        a.advance([0., 0., 1., 0.], 0.1);
        assert_eq!(a.summary.wakes, 0);
        a.advance([0.4, 0., 1., 0.], 0.005);
        assert!(a.sample.waking);
        assert_eq!(a.sample.iq_a, 0.);
        let mut b = a;
        a.advance([0.4, -1., 1., 0.], 0.001);
        b.advance([0.4, 1., 1., 0.], 0.001);
        assert_eq!(a.sample.iq_a, b.sample.iq_a);
        assert!(a.sample.iq_a > 0. && a.sample.iq_a < a.sample.iq_request_a);
        a.advance([0.4, -1., 1., 0.], 0.2);
        b.advance([0.4, 1., 1., 0.], 0.2);
        assert!((a.angle - b.angle).abs() > 1e-5);
        a.advance([0.4, -1., 0., 0.], 0.01);
        assert!(!a.sample.enabled && a.sample.iq_a == 0.);
        assert!((a.sample.bus_w - p.standby_w).abs() < 1e-12);
    }

    #[test]
    fn latched_stall_and_heat_disable_until_reinitialization() {
        let p = trial();
        for profile in [
            p,
            Profile {
                max_c: p.ambient_c + 0.001,
                ..p
            },
        ] {
            let mut d = Drive::new(&profile, 0.);
            d.advance([0.9, 0., 1., 1.], 0.6);
            assert!(d.summary.tripped);
            if profile.max_c > 100. {
                assert!(d.summary.stall_s >= 0.4999);
            } else {
                assert!(d.summary.stall_s < 0.1);
            }
            d.advance([0.9, 0., 1., 0.], 0.2);
            assert_eq!(d.angle, 0.);
            assert!(d.summary.tripped && !d.sample.enabled);
            d.advance([0., 0., 0., 0.], 0.02);
            d.advance([0.9, 0., 1., 0.], 0.05);
            assert!(d.summary.tripped && !d.sample.enabled);
        }
    }

    #[test]
    fn static_breakaway_differs_from_sustaining_an_existing_spin() {
        for step in [1., 0.5] {
            let p = Profile {
                static_friction_coefficient: 0.14,
                inner_ms: step,
                ..trial()
            };
            let (m, v, _, _, _) = spin(&p, 2.25, true);
            assert!(m.tripped && v.abs() < 1e-8);
            let mut d = Drive::new(&p, 0.);
            let dt = step * 0.001;
            for i in 0..(1.0 / dt) as usize {
                d.tick(
                    [d.angle + 1., if i < 100 { 0. } else { -2.25 }, 1., 0.],
                    dt,
                    Some(true),
                );
            }
            assert!(!d.summary.tripped && d.wing > 1.45);
        }
    }

    #[test]
    fn dynamometer_distinguishes_governor_and_available_voltage() {
        let p = trial();
        let d = dyno(&p, false);
        eprintln!("worm reference dyno {d}");
        assert!(d["speedRadS"].as_f64().unwrap() > p.loaded_rate_rad_s);
        assert!(d["governedSpeedRadS"].as_f64().unwrap().abs() < 1e-8);
        assert!(d["marginSpeedRadS"].as_f64().unwrap() > 1.3);
        let refined = dyno(&Profile { inner_ms: 0.5, ..p }, true);
        eprintln!("worm refined dyno {refined}");
        for key in ["speedRadS", "marginSpeedRadS", "governedSpeedRadS"] {
            assert!((d[key].as_f64().unwrap() - refined[key].as_f64().unwrap()).abs() < 0.02);
        }
        let off = dyno(&Profile { rail_v: 4., ..p }, true);
        assert!(off["speedRadS"].as_f64().unwrap() < p.loaded_rate_rad_s);
        assert!(off["availableNmAtTarget"].as_f64().unwrap() < p.rating_nm);
    }

    #[test]
    fn repeated_reversals_conserve_accounting_and_refine() {
        let mut outcomes = vec![];
        for ms in [1., 0.5, 0.25] {
            let p = Profile {
                inner_ms: ms,
                ..trial()
            };
            let mut d = Drive::new(&p, 0.);
            let mut wh = 0.;
            for x in [0., 0.35, -0.35, 0.1, 0.] {
                for _ in 0..180 {
                    let r = d.advance([x, -0.15, 1., 0.], 0.01);
                    assert!(
                        (r.bus - r.copper - r.mechanical - r.gear - r.electronics - r.conversion)
                            .abs()
                            < 1e-9
                    );
                    wh += r.bus * 0.01 / 3600.;
                    assert!(d.gap.abs() <= p.backlash_rad * 0.5 + 1e-10);
                }
            }
            let m = d.report();
            assert!(!m.tripped && m.wakes >= 2 && m.sleep_s > 1.);
            assert!((wh - m.bus_wh).abs() < 1e-10);
            assert!(
                (m.elapsed_s - m.sleep_s - m.waking_s - m.active_s - m.disabled_s).abs() < 1e-9
            );
            assert!(
                (m.bus_wh
                    - m.copper_wh
                    - m.gear_loss_wh
                    - m.mechanical_wh
                    - m.inverter_wh
                    - m.driver_wh
                    - m.wake_wh
                    - m.magnetic_wh)
                    .abs()
                    < 1e-11
            );
            assert!(
                m.peak_torque_nm <= p.rating_nm + 1e-10 && m.peak_a <= p.current_limit_a + 1e-10
            );
            assert!(m.peak_voltage_v <= p.rail_v / 3f64.sqrt() + 1e-9);
            eprintln!(
                "inner {ms} ms: mean {} W travel {} rad endpoint {}",
                m.mean_w, m.travel_rad, d.angle
            );
            outcomes.push(m);
        }
        assert!((outcomes[0].mean_w / outcomes[2].mean_w - 1.).abs() < 0.1);
        assert!((outcomes[0].travel_rad / outcomes[2].travel_rad - 1.).abs() < 0.02);
    }
}
