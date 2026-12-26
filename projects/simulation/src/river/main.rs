//! JSON batch adapter. One process, no graphics, no wall time in state updates.
#[cfg(not(target_arch = "wasm32"))]
mod bindings;
mod contacts;
mod current;
mod displacement;
mod dynamic;
#[cfg(not(target_arch = "wasm32"))]
mod feather;
mod forecast;
mod head_schedule;
mod heave;
mod ingress;
mod integrated;
mod loiter;
mod mems;
mod navigation;
mod plant;
mod power;
mod reach;
mod sea;
mod section;
mod sensors;
mod session;
#[cfg(not(target_arch = "wasm32"))]
mod sortie;
mod storm;
mod underbody;
mod wind_head;
mod world;
mod worm;
use blue_sailing::{guidance::*, *};
use glam::DVec3 as V;
use plant::*;
use sensors::{Sim, IMU_PERIOD_MS};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::BTreeSet;
#[cfg(not(target_arch = "wasm32"))]
use std::{io, time::Instant};
#[cfg(target_arch = "wasm32")]
mod browser;
use world::*;

#[derive(Deserialize, Serialize, Clone)]
#[serde(deny_unknown_fields)]
struct Leg {
    start_wh: f64,
    return_wh: f64,
    segment_wh: f64,
    permitted: bool,
    valid_ms: u64,
}
#[derive(Deserialize, Serialize, Clone)]
#[serde(deny_unknown_fields)]
struct Job {
    #[cfg(not(target_arch = "wasm32"))]
    #[serde(default, skip_serializing_if = "Option::is_none")]
    sortie: Option<sortie::Request>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    sea: Option<Box<sea::Trial>>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    reach: Option<Box<reach::Trial>>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    integrated: Option<Box<integrated::Installation>>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    ingress: Option<Box<ingress::Trial>>,
    #[serde(default, skip_serializing_if = "Vec::is_empty")]
    changes: Vec<session::Change>,
    #[serde(default, skip_serializing_if = "is_false")]
    bench_trace: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    leg: Option<Leg>,
    #[serde(default, skip_serializing_if = "is_false")]
    estimation_trial: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    estimators: Option<Estimators>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    traffic: Option<contacts::Traffic>,
    // A saved schema-1 job with no navigation key used the original transport.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    navigation: Option<mems::Navigation>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    sensor: Option<mems::Sensors>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    power: Option<power::Budget>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    dynamic_power: Option<dynamic::Profile>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    h1_steering: Option<dynamic::Steering>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    worm: Option<worm::Profile>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    helm_drive: Option<worm::Profile>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    span_strips: Option<usize>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    worm_health: Option<sensors::HealthScript>,
    #[serde(default, skip_serializing_if = "is_false")]
    worm_duty: bool,
    #[serde(default, skip_serializing_if = "is_false")]
    worm_tracking: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    low_power_control: Option<LowPowerControl>,
    scenario: Scenario,
    seed: u64,
    policy: String,
    step_ms: u64,
    bins: usize,
    lift: f64,
    drag: f64,
    trace: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    rig: Option<Rig>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    section: Option<section::Section>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    survey: Option<SurveySettings>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    settle_ms: Option<u64>,
}
impl Job {
    fn matching_tail(&self) -> bool {
        match &self.integrated {
            Some(p) => p.matched_lab(self),
            None => !self
                .sea
                .as_ref()
                .and_then(|s| s.installed.as_ref())
                .is_some_and(|l| l.identity == "SC-01-PV2-960-BLANK"),
        }
    }
    fn tracking(&self) -> bool {
        self.estimation_trial
            || self
                .estimators
                .is_some_and(|e| e.tracking != TrackingMode::Baseline)
    }
    fn wave(&self) -> bool {
        self.estimation_trial
            || self
                .estimators
                .is_some_and(|e| e.wave != WaveMode::Baseline)
    }
    fn current(&self) -> bool {
        self.estimation_trial
            || self
                .estimators
                .is_some_and(|e| e.current != CurrentMode::Baseline)
    }
    fn contacts(&self) -> bool {
        self.tracking() || self.traffic.is_some() || self.estimators.is_some()
    }
}
fn is_false(v: &bool) -> bool {
    !*v
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Batch {
    #[serde(default)]
    regional: Option<String>,
    schema: u32,
    config: Config,
    jobs: Vec<Job>,
    workers: usize,
}

fn swept(a: V, b: V, r: f64) -> f64 {
    let a = a.with_z(0.);
    let d = b.with_z(0.) - a;
    (a + d * (-a.dot(d) / d.length_squared().max(1e-18)).clamp(0., 1.)).length() - r
}

#[test]
fn substep_crossing_and_tangency() {
    assert_eq!(swept(-3. * V::X, 3. * V::X, 1.), -1.);
    assert_eq!(swept(V::Y - V::X, V::Y + V::X, 1.), 0.);
    assert_eq!(swept(V::Y, V::Y, 0.5), 0.5);
}

fn frame(b: &State, p: &Plant, ctrl: &Controller, io: &Sim) -> Value {
    let t = io.now as f64 * 0.001;
    let w = p.world;
    let (yaw, pitch, roll) = b.angles();
    let water = w.sample(b.p, t);
    json!({"ns":io.now*1_000_000,"p":b.p,"frd":[b.q*V::X,b.q*V::NEG_Y,b.q*V::NEG_Z],
 "yaw":yaw,"pitch":pitch,"roll":roll,"ground":b.ground(w),"body_rate_flu":b.w,"water_relative_flu":b.v,
 "wind":w.wind(b.p,t),"sail":b.chord_angle(p.c),"encoder":b.sail,"rudder":b.rudder,"energy_j":b.wh*3600.,"az":b.az,
 "eta":water.height,"water_cg":water,"apparent_flu_mps":b.apparent(p.c.rig(),w,t),
 "actor":w.scenario.actor.map(|a|a.pos(t)),
 "forces_flu":p.loads(b,t),"command":io.output,"estimate":ctrl.inputs.at(io.now)})
}

#[derive(Default)]
struct Stats {
    domain: sea::Domain,
    wind_score: sea::WindScore,
    bench: Vec<Value>,
    edges: EdgeChecks,
    samples: Vec<u64>,
    cells: BTreeSet<u32>,
    attempts: u32,
    steady_since: Option<u64>,
    settled_samples: u32,
    settled_cells: BTreeSet<u32>,
    valid_cells: BTreeSet<u32>,
    low_re: u64,
    high_heel: u64,
    off_angle: u64,
    table_weight: f64,
    // First failed condition in sampling order. One rejection per missed check.
    rejected: [u32; 6],
    last: u64,
    longest: u64,
    max_tilt: f64,
    error: f64,
    close: f64,
    shore: f64,
    abort: Option<u64>,
    requested_at: Option<V>,
    heave: heave::HeaveScore,
    navigation: navigation::Score,
    guidance_error: navigation::GuidanceError,
    current: current::Score,
    forecast: forecast::Score,
    contacts: contacts::Score,
    actor_clearance_m: [Option<f64>; 2],
    settled_error: f64,
    wet_ticks: u32,
    avoidance: Option<u64>,
    deck: bool,
    cmd_ns: u64,
    ticks: u64,
    peak_ns: u64,
    min_dist: f64,
    max_y: f64,
    armed: bool,
    hit: bool,
    grounded: bool,
    enabled_ticks: u64,
    rudder_high: u64,
    rudder_sq: f64,
    mast_peak: f64,
    torque_exceeded: u64,
    supported: u64,
    blended: u64,
    reversed: u64,
}

// Truth-only scorer. A run of 20 enabled 100 ms grants in a definite wind
// sector confirms the side. Compare the physical edge at each confirmation,
// including misses when a stationary wing cannot follow the wind.
#[derive(Default)]
struct EdgeChecks {
    sector: Option<bool>,
    consecutive: u32,
    previous: Option<(bool, bool)>,
    eligible: u64,
    correct: u64,
    changes: u64,
    exchanged: u64,
}
impl EdgeChecks {
    fn update(&mut self, wind: V, reverse: bool, enabled: bool) {
        let speed = wind.x.hypot(wind.y);
        if !enabled {
            self.previous = None;
        }
        if !enabled || speed < 1. || wind.y.abs() < 0.25 * speed {
            self.consecutive = 0;
            return;
        }
        let port = wind.y < 0.;
        self.eligible += 1;
        self.correct += u64::from(reverse == port);
        if self.sector != Some(port) {
            self.sector = Some(port);
            self.consecutive = 0;
        }
        self.consecutive += 1;
        if self.consecutive == 20 {
            if let Some((old, edge)) = self.previous {
                if old != port {
                    self.changes += 1;
                    self.exchanged += u64::from(edge == old && reverse == port);
                }
            }
            self.previous = Some((port, reverse));
        }
    }
}
fn make_plant<'a>(c: &'a Config, world: &'a World, j: &Job) -> Plant<'a> {
    Plant {
        c,
        world,
        lift_scale: j.lift,
        drag_scale: j.drag,
    }
}
struct Simulation {
    trip: Option<Box<reach::Trip>>,
    navigator: geography::Navigator,
    actual: reach::Actual,
    damage: Option<Box<ingress::StateLog>>,
    next_change: usize,
    scheduled_order: Option<LocalOrder>,
    meter: power::Meter,
    dynamic: dynamic::Meter,
    worm: Option<worm::Drive>,
    helm_drive: Option<worm::Drive>,
    duty: Option<worm::Duty>,
    tracking: worm::Tracking,
    c: Config,
    job: Job,
    world: World,
    ctrl: Controller,
    io: Sim,
    b: State,
    stats: Stats,
    elapsed: u64,
    terminal: Option<&'static str>,
    interactive: bool,
    arrived: bool,
}
impl Simulation {
    fn new(mut c: Config, j: Job) -> Result<Self, &'static str> {
        j.validate_changes(c.control_ms)?;
        if !j.matching_tail() {
            return Err("Inconsistent sealed tail or payload");
        }
        if let Some(p) = &j.integrated {
            if !p.validate(&c, &j) {
                return Err("Invalid SC-01 integrated profile or fingerprint");
            }
            c.hydro = Some(p.hydro());
        }
        // Admission belongs to the native mission supervisor. Bind the
        // released budget to the actual pack and lifetime of this leg.
        let mut protected = c.reserve;
        if let Some(plan) = &j.leg {
            if j.scenario.stress()
                || !plan.permitted
                || j.h1_steering.is_none()
                || plan.start_wh > c.initial
                || plan.return_wh < 0.
                || plan.segment_wh <= 0.
                || plan.start_wh <= c.reserve + plan.return_wh + plan.segment_wh
                || plan.valid_ms == 0
                || j.scenario.fault == FaultCase::Reserve
            {
                return Err("Invalid H1 mission release");
            }
            c.initial = plan.start_wh;
            protected += plan.return_wh;
        } else if j.survey.is_some_and(|p| p.beat_ease_rad > 0.) {
            return Err("Missing H1 mission release");
        }
        if let Some(n) = j.span_strips {
            let h = c.loft.as_ref().ok_or("Strip loads require H1")?;
            if !(2..=32).contains(&n)
                || j.h1_steering.is_none()
                || (h.keel_z + c.depth + c.span * 0.5).abs() > c.span / 6.
            {
                return Err("Invalid H1 strip geometry");
            }
            c.span_strips = n;
        }
        if c.loft.is_none() && j.helm_drive.is_some() {
            return Err("Paired drives require H1");
        }
        if c.loft.is_some() {
            if j.power.is_some()
                || j.worm.is_some() != j.helm_drive.is_some()
                || j.section.is_some() != j.rig.is_some()
            {
                return Err("H1 requires paired drives and unchanged loading");
            }
            if let Some(r) = j.rig {
                let h = j
                    .section
                    .as_ref()
                    .and_then(|s| s.installation)
                    .ok_or("Missing H1 mount")?;
                let p = j
                    .h1_steering
                    .as_ref()
                    .ok_or("Missing H1 electrical account")?;
                if r.mast != c.mast
                    || r.keel_x != c.keel_x
                    || r.arm != c.arm
                    || r.cg_x != c.cg.x
                    || h.mass != c.mass
                    || h.cg != c.cg
                    || r.pivot != p.pivot
                    || r.pressure_scale != p.pressure_scale
                    || j.section.as_ref().unwrap().neutral() == 0.
                {
                    return Err("Crescent must preserve H1 geometry, loading and transverse mount");
                }
            }
            if j.helm_drive.is_some_and(|h| {
                !h.valid() || !h.has_health() || h.loaded_rate_rad_s != c.rudder_rate
            }) {
                return Err("Invalid H1 helm profile");
            }
        }
        if let Some(rig) = j.rig {
            rig.apply(&mut c)?;
        }
        if let Some(profile) = &j.section {
            if !profile.valid(&c, j.rig.ok_or("Section requires rig")?) {
                return Err("Invalid wing section");
            }
            if let Some(h) = profile.installation {
                c.mass = h.mass;
                c.cg = h.cg;
                c.sail_rate = h.rate;
                if !c.valid() {
                    return Err("Invalid installed mass or rate");
                }
            }
            c.section = Some(profile.clone());
        }
        if !(1..=20).contains(&j.step_ms)
            || !(0.4..=1.6).contains(&j.lift)
            || !(0.5..=2.).contains(&j.drag)
        {
            return Err("Invalid job");
        }
        if j.power.as_ref().is_some_and(|p| !p.valid(&c)) {
            return Err("Invalid power budget");
        }
        let health = j.worm.as_ref().is_some_and(worm::Profile::has_health);
        if j.worm_health
            .is_some_and(|script| !health || !script.valid())
        {
            return Err("Invalid local health script or missing V2 assembly");
        }
        if j.worm.is_some() || j.worm_duty || j.worm_tracking {
            let h = c
                .section
                .as_ref()
                .and_then(|s| s.installation)
                .ok_or("Missing worm installation")?;
            if (j.dynamic_power.is_none() && j.h1_steering.is_none())
                || (j.helm_drive.is_some() && !health)
                || h.rating != 2.25
                || h.rate != 1.45
                || h.friction != 0.02
                || h.pivot != 0.5
                || j.worm_duty && IMU_PERIOD_MS % j.step_ms != 0
                || j.worm.is_some_and(|w| {
                    !w.valid()
                        || w.loaded_rate_rad_s != h.rate
                        || w.rating_nm != h.rating
                        || w.friction_nm != h.friction
                })
            {
                return Err(
                    "Worm study requires W105, dynamic power and matching mechanical limits",
                );
            }
        }
        if let Some(p) = &j.h1_steering {
            if !p.valid(&c)
                || j.sensor.is_none()
                || j.policy != "economy"
                || j.dynamic_power.is_some()
            {
                return Err("H1 steering requires a transverse H1 economy trial with MEMS");
            }
            if j.section.is_none() {
                c.transverse = Some((p.pivot, p.pressure_scale));
            }
        } else if (j.dynamic_power.is_some() || j.low_power_control.is_some())
            && (j.sensor.is_none()
                || j.policy != "economy"
                || j.power.is_none()
                || j.dynamic_power
                    .as_ref()
                    .is_some_and(|d| !d.valid(j.power.as_ref().unwrap())))
        {
            return Err("Power experiment requires V2 economy and a valid power profile");
        }
        match (j.navigation, &j.sensor) {
            (Some(mems::Navigation::Mems), Some(s)) if s.valid() => (),
            (None | Some(mems::Navigation::Legacy), None) => (),
            _ => return Err("Navigation and sensor profile disagree"),
        }
        let mut world = World::new(j.scenario.clone(), &c, j.seed, j.bins)?;
        if j.sea.is_some() {
            world.install(sea::Sea::install(&j, &mut c)?, c.gravity)?;
        } else if j.scenario.wake_passage {
            return Err("A crossing passage requires the SC-01 sea trial profile");
        }
        let s = &world.scenario;
        if (j.estimation_trial || j.estimators.is_some()) && j.sensor.is_none()
            || j.estimation_trial && j.estimators.is_some()
            || j.estimators
                .is_some_and(|e| e.tracking != TrackingMode::Baseline)
                && !matches!(j.policy.as_str(), "predictive" | "economy")
            || j.traffic
                .as_ref()
                .is_some_and(|t| j.sensor.is_none() || !t.valid(s))
        {
            return Err("Expected a valid MEMS estimation or traffic experiment");
        }
        let ctrl = Self::controller(&c, &j, s, protected, health, Record::default())?;
        let mut damage = None;
        if let Some(p) = &j.ingress {
            if j.h1_steering.is_none()
                || (j.leg.is_some() && j.integrated.is_none())
                || !p.valid(&c)
            {
                return Err("Invalid H1 ingress study");
            }
            damage = Some(Box::new(ingress::StateLog {
                main_m3: p.initial_m3,
                steering_m3: j.integrated.as_ref().map_or(0., |p| p.carry.steering_m3),
                ..Default::default()
            }));
        }
        let io = Sim {
            local_order: None,
            interlock_open: false,
            #[cfg(not(target_arch = "wasm32"))]
            wind_delay_ms: j.sortie.map(|r| r.delay()),
            equipment: j
                .integrated
                .clone()
                .map(|p| Box::new(integrated::Equipment::new(p, c.initial))),
            trace: j.trace,
            ..Sim::default()
        };

        let mut b = make_plant(&c, &world, &j).initial();
        if let Some(x) = &world.sea {
            x.launch(&c, &mut b, &world);
            if x.trial.stability.is_some_and(|trial| trial.staged) {
                // A level launch carriage moves along the nominal launch
                // heading. Hold the transverse shaft at its fixed datum.
                b.q = glam::DQuat::from_rotation_z(s.heading);
                b.v = V::X * s.launch_speed;
                b.sail = 0.;
            }
        }
        let stats = Stats {
            close: f64::INFINITY,
            shore: s.bank - c.length / 2.,
            min_dist: j
                .reach
                .as_deref()
                .and_then(|r| r.region)
                .map_or(s.end, |v| v.target[0].hypot(v.target[1]) as f64),
            ..Stats::default()
        };
        if let Some(r) = &j.reach {
            if j.leg.is_some()
                && (!r.enabled || r.policy.home_from.is_some() != j.survey.is_some_and(|p| p.home))
            {
                return Err("incompatible mission map");
            }
            r.validate(&c)?;
        }
        let mut sim = Self {
            trip: j.reach.as_deref().and_then(reach::Trial::prepare),
            navigator: geography::Navigator::default(),
            actual: reach::Actual::default(),
            damage,
            next_change: 0,
            scheduled_order: None,
            meter: power::Meter::default(),
            dynamic: dynamic::Meter::default(),
            helm_drive: j
                .helm_drive
                .as_ref()
                .map(|p| worm::Drive::rudder(p, b.rudder)),
            worm: j
                .worm
                .as_ref()
                .map(|profile| worm::Drive::new(profile, b.sail)),
            duty: j.worm_duty.then(|| worm::Duty {
                initial_rad: b.sail,
                step_ms: j.step_ms,
                samples: Vec::new(),
            }),
            tracking: worm::Tracking::default(),
            c,
            job: j,
            world,
            ctrl,
            io,
            b,
            stats,
            elapsed: 0,
            terminal: None,
            interactive: false,
            arrived: false,
        };
        sim.io.restrained = sim
            .job
            .sea
            .as_ref()
            .and_then(|x| x.stability)
            .is_some_and(|trial| trial.staged);
        sim.grant();
        Ok(sim)
    }
    fn controller(
        c: &Config,
        j: &Job,
        s: &Scenario,
        protected: f64,
        health: bool,
        record: Record,
    ) -> Result<Controller, &'static str> {
        let planner = match j.policy.as_str() {
            "line" => line,
            "ensemble" => ensemble,
            "economy" if c.transverse.is_some() => upwind,
            "upwind" | "predictive" | "economy"
                if c.section
                    .as_ref()
                    .is_some_and(|s| s.version == 2 && s.neutral() != 0.) =>
            {
                upwind
            }
            _ => return Err("unknown policy"),
        };
        let mut ctrl = Controller::new(
            1,
            Some(record),
            Intent {
                end: s.end as f32,
                corridor: 12.,
                limit: (s.permit - s.margin) as f32,
                reserve: protected as f32,
            },
            planner,
        );
        if let Some(leg) = &j.leg {
            ctrl = ctrl.with_leg_expiry(leg.valid_ms);
        }
        if j.sensor.is_none() {
            ctrl = ctrl.with_legacy_navigation();
        }
        // The map's launch is a fixed synthetic point, never latched from
        // a noisy first fix. Non-integrated receiver fixtures observe the CG.
        let arm = j.integrated.as_ref().map_or(V::ZERO, |p| p.fix_offset(c));
        let correct_fix = j
            .sea
            .as_ref()
            .and_then(|sea| sea.stability)
            .is_some_and(|t| t.antenna);
        if correct_fix {
            if j.integrated.is_none() || !ctrl.inputs.install_fix_arm(arm.as_vec3().to_array()) {
                return Err("Antenna correction requires installed V2 navigation");
            }
            // The corrected state is already at CG. Do not subtract the
            // static receiver arm a second time in the home disk test.
            ctrl = ctrl.with_home_reference([0.; 3], 0.);
        } else {
            ctrl = ctrl.with_home_reference(arm.as_vec3().to_array(), 0.);
        }
        if c.transverse.is_some() {
            ctrl = ctrl.with_economy(c.sail_rate as f32);
        } else if let Some(p) = c.section.as_ref().filter(|p| p.version == 2) {
            // Share the yaw law with the longitudinal trim comparison.
            ctrl.feedback = crescent_track;
            if p.neutral() != 0. {
                ctrl = if j.policy == "economy" {
                    ctrl.with_economy(c.sail_rate as f32)
                } else if j.policy == "predictive" {
                    ctrl.with_predictive(c.sail_rate as f32)
                } else if j.policy == "upwind" {
                    ctrl.with_upwind(c.sail_rate as f32)
                } else {
                    ctrl.with_crescent()
                };
            }
        }
        if j.estimation_trial {
            ctrl = ctrl.with_estimation_trial();
        } else if let Some(e) = j.estimators {
            ctrl = ctrl.with_estimators(e);
        }
        if let Some(selection) = j.low_power_control {
            ctrl = ctrl.with_low_power_control(selection);
        }
        if health {
            ctrl = ctrl.with_drive_health();
        }
        if j.settle_ms
            .is_some_and(|ms| j.h1_steering.is_none() || !(100..=10000).contains(&ms))
        {
            return Err("Invalid H1 dwell check");
        }
        if let Some(p) = j.survey {
            if !p.valid()
                || j.h1_steering.is_none()
                || j.helm_drive.is_none()
                || Some(p.settle_ms) != j.settle_ms
                || p.period_ms != 1000 * c.sample_period_s
                || p.cell_m != c.cell_m as f32
                || p.tilt_rad != c.tilt as f32
            {
                return Err("Survey control does not match the H1 sampling profile");
            }
            ctrl = ctrl.with_survey(p);
        }

        if j.ingress.is_some() {
            ctrl.inputs.water_watch = Some(WaterWatch::default());
        }
        if let Some(x) = j.sea.as_ref().filter(|s| s.sensor != sea::Sensor::Legacy) {
            #[cfg(not(target_arch = "wasm32"))]
            if let Some(r) = j.sortie {
                ctrl.inputs.sonic.preventive = r.trim();
            }
            let z = c.deck + (c.sail * c.aspect).sqrt() + 0.0765;
            if let (Some(fit), Some(cal)) = (&x.installed, x.roll_observer) {
                ctrl.inputs.roll.install(
                    cal,
                    (fit.mass_kg * fit.inertia_radii_m * fit.inertia_radii_m)
                        .as_vec3()
                        .to_array(),
                );
            }
            if let Some(t) = x.stability {
                let fit = x
                    .installed
                    .as_ref()
                    .ok_or("Missing stability installation")?;
                let keel = c.loft.as_ref().ok_or("Missing stability keel")?;
                ctrl.inputs.sonic.source = t.source;
                let mut pilot = stability::Pilot::new(
                    t,
                    stability::Rig {
                        timing: if t.yaw.is_some() {
                            Some([
                                j.worm.ok_or("Missing wing timing")?.timing(),
                                j.helm_drive.ok_or("Missing rudder timing")?.timing(),
                            ])
                        } else {
                            None
                        },
                        flow: j
                            .reach
                            .as_ref()
                            .ok_or("Missing surveyed current")?
                            .policy
                            .flow,
                        surge_mass: (c.mass * (1. + c.added.x)) as f32,
                        drag: c.drag.x as f32,
                        height: c.rig().z as f32,
                        profile_drag: (c.cd / c.broadside) as f32,
                        ix: (c.mass * c.inertia_radii.x.powi(2)) as f32,
                        iz: (c.mass * c.inertia_radii.z.powi(2)) as f32,
                        moment_ratio: (c.rig().x / c.rig().z) as f32,
                        stern: (c.arm + c.cg.x) as f32,
                        blade: c.rudder_span as f32,
                        root: (c.depth + c.cg.z) as f32,
                        cg_height: fit.cg_above_water() as f32,
                        trim: fit.pitch_deg.to_radians() as f32,
                        turn_arm: (c.mass * (keel.keel_z - c.cg.z).abs()) as f32,
                        pressure: (0.5 * c.air * c.sail * c.broadside * c.rig().z) as f32,
                        wing_rate: c.sail_rate as f32,
                        helm_rate: c.rudder_rate as f32,
                    },
                );
                if let Some(study) = t.assist.and_then(|a| a.moments) {
                    let speed = t
                        .feather
                        .ok_or("Missing pressure reference")?
                        .pressure_speed_mps;
                    pilot.appendages = Some(c.appendages(study.blade_slope, speed as f64)?);
                }
                ctrl.stability = Some(pilot);
            }
            ctrl.inputs.sonic.integrity = x.wind_integrity;
            ctrl.inputs.sonic.mount = Some(sonic::Mount {
                arm: (V::new(c.mast, 0., z) - c.cg).as_vec3().to_array(),
                rig: c.rig().as_vec3().to_array(),
                neutral: c.section.as_ref().unwrap().neutral() as f32,
                shear: (z / (c.rig().z + c.cg.z)).powf(j.integrated.as_ref().unwrap().wind_shear)
                    as f32,
                motion: x.sensor != sea::Sensor::Raw,
                calibrate: x.sensor == sea::Sensor::Corrected,
                gust_mps: x.gust_mps as f32,
                trim: x.gust_trim_rad as f32,
                depower: x.depower,
            });
        }
        Ok(ctrl)
    }
    fn trace_header(&self) -> Value {
        let mut header = json!({"schema":1, "world":self.world,
            "heave_profile":heave::profile(self.c.control_ms,self.job.sensor.as_ref())});
        if let Some(t) = &self.trip {
            header["world"]["regional"] = t.summary(true)
        }
        if self.job.sea.is_some() {
            header["world"]["loadedCg"] = json!(self.c.cg);
            if let Some(p) = self.job.sea.as_ref().and_then(|s| s.storm.as_ref()) {
                header["world"]["loadedBeam"] = json!(p.beam(&self.c));
                header["world"]["loadedMass"] = json!(self.c.mass);
            }
            if let Some(m) = self.ctrl.inputs.sonic.mount {
                let fixture = sonic::SPAN960;
                let difference = |a: [f32; 3], b: [f32; 3]| {
                    a.iter()
                        .zip(b)
                        .map(|(x, y)| (x - y).abs())
                        .fold(0_f32, f32::max)
                };
                header["world"]["matchesBench"] = json!(
                    difference(fixture.rig, m.rig) < 1e-5
                        && difference(fixture.arm, m.arm) < 1e-5
                        && (m.shear - fixture.shear).abs() < 1e-5
                        && m.neutral == fixture.neutral
                        && m.motion
                        && m.calibrate
                        && m.depower
                        && m.gust_mps == fixture.gust_mps
                        && m.trim == fixture.trim
                );
            }
        }
        if self.job.sensor.is_some() {
            header["filter_profile"] = blue_sailing::filter_profile();
        }
        if self.job.tracking() {
            header["contact_profile"] = blue_sailing::contact_profile();
        }
        if self
            .job
            .estimators
            .is_some_and(|e| e.tracking == TrackingMode::Guarded)
        {
            header["confidence_profile"] = blue_sailing::confidence_profile();
        }
        if self.job.wave() {
            header["wave_profile"] = blue_sailing::wave_profile();
        }
        if self.job.current() {
            header["current_profile"] = blue_sailing::current_profile();
        }
        if let Some(profile) = &self.job.dynamic_power {
            header["dynamic_power_profile"] = json!(profile);
        }
        if let Some(p) = &self.job.worm {
            header["worm_profile"] = json!(p);
            if p.has_health() {
                header["worm_health_profile"] = worm_health_profile();
            }
        }
        if self.job.low_power_control.is_some() {
            header["low_power_profile"] = blue_sailing::low_power_profile();
        }
        header
    }
    /// Offline comparison of local detection with delivery and response.
    /// The controller has access only to its received reports.
    fn health_summary(&self, drive: &worm::Drive, h: &DriveHealth) -> Value {
        json!({"firstMs":h.first_ms,"lastMs":h.last_ms,
            "ageMs":h.last_ms.and_then(|t|self.elapsed.checked_sub(t)),
            "firstDemandMs":drive.first_demand_ms,"tripMs":drive.trip_ms,
            "reportMs":h.report_ms,"retrievalMs":self.stats.abort,"reason":h.reason,
            "healthy":h.healthy(self.elapsed),"missed":self.io.missed_health,
            "corrupt":h.corrupt,"stale":h.stale})
    }
    /// Counterfactual sensor-free replay on copies. Freeze the issued targets,
    /// supply and weed contact over one horizon, advancing both loaded drives,
    /// body motion and sea carry. Never issue or extend a grant on the live boat.
    /// Alternate shaft positions change only the instantaneous load evaluation
    /// at the *same* end state, so their differences isolate shaft errors.
    fn held_moments(&self, estimates: [stability::Trace; 2]) -> Option<Value> {
        let mut wing = self.worm?;
        let mut helm = self.helm_drive?;
        let hinge = self.job.h1_steering.as_ref()?.hinge;
        let command = self.io.output;
        if !command.enabled(self.elapsed, 1)
            || self.io.restrained
            || self.io.equipment.as_ref().is_some_and(|x| !x.enabled)
        {
            return None;
        }
        let mut world = self.world.clone();
        let mut state = self.b;
        let mut elapsed = self.elapsed;
        let mut rows = Vec::new();
        for i in 0..2 {
            let end = self.elapsed + estimates[0][i].ms;
            while elapsed < end {
                let dt = self
                    .job
                    .step_ms
                    .min(IMU_PERIOD_MS - elapsed % IMU_PERIOD_MS)
                    .min(end - elapsed);
                let t = elapsed as f64 * 0.001;
                let seconds = dt as f64 * 0.001;
                let plant = make_plant(&self.c, &world, &self.job);
                if let Some(x) = &self.io.equipment {
                    x.fixed_supply(&mut wing, &mut helm);
                }
                let next = plant
                    .advance_worm(
                        state,
                        t,
                        seconds,
                        Some(command),
                        &mut wing,
                        Some((&mut helm, hinge)),
                    )
                    .0;
                let h = sea::exposure(&self.c, &state, &world, t);
                let sea = world.sea.as_mut()?;
                sea.shaft_rate = (next.sail - state.sail) / seconds;
                sea.update(&self.c, &state, h, self.actual.in_weeds, dt);
                state = next;
                elapsed += dt;
            }
            let plant = make_plant(&self.c, &world, &self.job);
            let load = |sail, rudder| {
                let mut sample = state;
                sample.sail = sail;
                sample.rudder = rudder;
                let f = plant.loads(&sample, elapsed as f64 * 0.001);
                [f.sail.moment.z, f.rudder.moment.z]
            };
            let pair = estimates.map(|row| row[i]);
            rows.push(json!({"predictions":pair,"ms":end-self.elapsed,
                "shaft":[state.sail,state.rudder],"held":load(state.sail,state.rudder),
                "target":load(command.sail as f64,command.rudder as f64),
                "at_prediction":pair.map(|p|load(p.shaft[0] as f64,p.shaft[1] as f64))}));
        }
        Some(json!(rows))
    }

    fn snapshot(&self) -> Value {
        let mut f = frame(
            &self.b,
            &make_plant(&self.c, &self.world, &self.job),
            &self.ctrl,
            &self.io,
        );
        if let Some(r) = &self.job.reach {
            f["geography"] = r.report(&self.navigator, &self.actual);
            if let Some(t) = &self.trip {
                f["geography"]["regional"] = t.summary(false)
            }
        }
        if let Some(x) = &self.world.sea {
            f["exposure"] = json!(x.carry);
            if x.trial.roll_observer.is_some() {
                f["roll_observer"] = json!(self.ctrl.inputs.roll_load(self.elapsed));
            }
            if let Some(p) = &self.ctrl.stability {
                if p.trial.yaw.is_some() {
                    f["fix_capture_ms"] = json!(self.ctrl.inputs.accepted_fix_ms());
                    // The batch terminal can lag a knockdown until the end
                    // of recording. Report its first plant tick to the scorer.
                    f["knockdown_ms"] = json!(self.stats.domain.knockdown_ms);
                }
                if let Some(predictions) = p.comparison {
                    f["held_moments"] = self.held_moments(predictions).unwrap_or(Value::Null);
                }
                f["stability"] = json!({"source":p.trial.source,"alternate_ms":self.ctrl.inputs.sonic.alternate_ms,"balance":self.ctrl.inputs.balance,"restrained":self.io.restrained,"forecast":p.forecast});
            }
            f["wind_solution"] = json!(self.ctrl.inputs.sonic.solution);
            f["wind_fresh"] = json!(self.ctrl.inputs.fresh(WIND, self.elapsed));
            f["wind_load"] = json!(self.ctrl.inputs.sonic.load);
            if x.trial.storm.is_some() {
                f["storm"] = json!(self.stats.domain.storm);
            }
        }
        f["operator"] = json!(self.ctrl.helm);
        if let Some(x) = &self.io.equipment {
            f["integrated"] = json!(x);
        }
        if let Some(x) = &self.damage {
            f["ingress"] = json!(x);
        }
        f["supervisor"] = json!({"enabled":self.io.output.enabled(self.elapsed,self.ctrl.epoch),
            "abort":self.ctrl.record.abort,"lost":self.ctrl.record.lost,
            "finished":self.ctrl.record.finished,"reserve_wh":self.ctrl.goal.reserve,
            "margin_wh":self.b.wh-self.ctrl.goal.reserve as f64});
        f["tactics"] = json!(self.ctrl.tactics);
        f["current"] = json!(self.world.scenario.current);
        f["sampling"] = json!({"eligible":self.stats.samples.len(),"cells":self.stats.cells.len(),
            "settled":self.stats.settled_samples,"steady_since_ms":self.stats.steady_since,
            "attempts":self.stats.attempts,"rejected":self.stats.rejected,
            "grounded":self.stats.grounded,"hit":self.stats.hit});
        if let Some(drive) = &self.helm_drive {
            f["helm_drive"] = json!(drive.sample);
        }
        if self.job.power.is_some() {
            f["power"] = json!(self.meter);
        }
        if self.job.dynamic_power.is_some() || self.job.h1_steering.is_some() {
            f["dynamic_power"] = json!(self.dynamic);
            if let Some(e) = &self.io.equipment {
                // Replace the legacy hotel allowance in the exported channels.
                f["dynamic_power"]["watts"] = json!({"battery":e.battery_w,"drives":e.drive_w,
                    "wing":f["dynamic_power"]["watts"]["wing"],"rudder":f["dynamic_power"]["watts"]["rudder"],
                    "retained":e.service_w+e.radio_w+e.lab_w,"solar":e.solar_w});
                f["dynamic_power"].as_object_mut().unwrap().remove("wh");
                f["dynamic_power"].as_object_mut().unwrap().remove("peak");
            }
            f["activity"] = json!(self.ctrl.activity());
        }
        if let Some(drive) = &self.worm {
            f["worm"] = json!(drive.sample);
            if let Some(h) = &self.ctrl.inputs.drive_health {
                f["worm_health"] = self.health_summary(drive, h);
            }
        }
        f["heave_truth_m"] = json!(self.stats.heave.truth_at_grant(self.elapsed));
        f["guidance_comparison"] = json!(self.stats.guidance_error.scored(self.elapsed));
        if self.job.sensor.is_some() {
            f["navigation_match"] = json!(self.stats.navigation.at_grant(self.elapsed));
        }
        if self.job.current() {
            f["current_match"] = json!(self.stats.current.at_grant(self.elapsed));
        }
        if self.job.wave() {
            f["forecast_matches"] = json!(self.stats.forecast.matches());
        }
        if self.job.contacts() {
            let telemetry = self.ctrl.contacts(self.elapsed);
            f["contacts"] = json!(telemetry);
            // Keyed labels belong exclusively to the post-dispatch trace.
            // The controller receives only the anonymous Packet tuples.
            f["contact_audit"] = json!(self
                .io
                .keys
                .iter()
                .find(|k| Some(k.at) == telemetry.scan_ms));
            f["second_actor"] = json!(self
                .job
                .traffic
                .as_ref()
                .and_then(|t| t.second)
                .map(|a| a.pos(self.elapsed as f64 * 0.001)));
        }
        f
    }
    /// All due captures precede dispatch. The initial grant occurs exactly once.
    fn grant(&mut self) {
        if let Some(x) = &mut self.io.equipment {
            x.return_margin_wh =
                f64::from(self.ctrl.inputs.at(self.elapsed).wh - self.ctrl.goal.reserve);
            if self.job.ingress.as_ref().is_some_and(|p| p.unpowered) {
                x.host = false;
                x.enabled = false;
                x.motion_latched = true;
            } else if self.elapsed % self.c.control_ms == 0 {
                x.interlock(self.elapsed);
            }
        }
        let mut powered = true;
        let mut restart_hold = false;
        if let (Some(p), Some(x)) = (&self.job.ingress, &mut self.damage) {
            x.update(p, &self.b, &mut self.c, &self.world, self.elapsed, 0.);
            powered = p.powered(self.elapsed) && self.io.equipment.as_ref().is_none_or(|e| e.host);
            if !powered {
                self.io.output = Output::default();
                self.io.queue.clear();
                x.since_ms = None;
                x.contact = false;
                if x.gap_ms.is_some() && self.elapsed % (self.c.sample_period_s * 1000) == 0 {
                    x.missed_slots += 1
                }
            } else if p.restart_ms == Some(self.elapsed)
                || self
                    .io
                    .equipment
                    .as_ref()
                    .is_some_and(|e| e.recovered && self.elapsed % self.c.control_ms == 0)
            {
                let holding = matches!(self.ctrl.helm, Helm::Hold);
                self.ctrl = Self::controller(
                    &self.c,
                    &self.job,
                    &self.world.scenario,
                    self.c.reserve + self.job.leg.as_ref().map_or(0., |leg| leg.return_wh),
                    self.job
                        .worm
                        .as_ref()
                        .is_some_and(worm::Profile::has_health),
                    self.io.record,
                )
                .expect("validated trial");
                restart_hold = holding;
                self.navigator.restart(self.io.record.lost);
                x.restarted = true;
            }
            x.powered = powered;
        }
        if restart_hold {
            self.stop_device();
        }
        if self.next_change < self.job.changes.len() {
            self.apply_changes();
        }
        let c = &self.c;
        let j = &self.job;
        let world = &self.world;
        let s = &world.scenario;
        let plant = make_plant(c, world, j);
        self.io.now = self.elapsed;
        let t = self.elapsed as f64 * 0.001;
        let (_, pitch, roll) = self.b.angles();
        let tilt = (pitch.cos() * roll.cos()).clamp(-1., 1.).acos();
        self.stats
            .domain
            .track(&plant, &self.b, tilt, self.elapsed, j);
        self.stats.max_tilt = self.stats.max_tilt.max(tilt);
        let (along, cross, dist, extent) = self.trip.as_deref().map_or(
            (
                self.b.p.x,
                self.b.p.y,
                (s.end - self.b.p.x).hypot(self.b.p.y),
                s.end,
            ),
            |t| t.measure(self.b.p),
        );
        self.stats.max_y = self.stats.max_y.max(cross.abs());
        self.stats.min_dist = self.stats.min_dist.min(dist);
        if powered && self.elapsed % IMU_PERIOD_MS == 0 {
            self.stats.heave.capture(self.elapsed, self.b.p.z - c.cg.z);
            if j.sensor.is_some() {
                self.stats.navigation.capture(self.elapsed, &self.b, world);
            }
            if j.current() {
                self.stats.current.capture(self.elapsed, &self.b, world);
            }
            if j.wave() {
                self.stats
                    .forecast
                    .capture(self.elapsed, self.b.p.z - c.cg.z);
            }
            self.io.fast_wind = self.ctrl.inputs.sonic.fast(self.elapsed)
                || j.sea.as_ref().is_some_and(|t| t.installed.is_some())
                    && self.ctrl.inputs.sonic.solution.is_none_or(|x| {
                        self.elapsed.saturating_sub(x.ms) >= head_schedule::TRIGGER_MS
                    });
            self.io.capture(
                &self.b,
                &plant,
                j.seed,
                j.sensor.as_ref(),
                j.traffic.as_ref(),
            );
            if self.ctrl.inputs.drive_health.is_some() {
                if let Some(d) = &self.worm {
                    self.io.capture_health(d.reason, j.worm_health);
                }
            }
        }
        if powered && self.elapsed % c.control_ms == 0 {
            if let (Some(p), Some(x)) = (&j.ingress, &mut self.damage) {
                x.sense(p, &mut self.io);
            }
            #[cfg(not(target_arch = "wasm32"))]
            let begin = Instant::now();
            let chart = j.reach.as_ref().filter(|r| r.enabled).map(|r| {
                if self.io.equipment.as_ref().is_none_or(|e| e.link) {
                    r.receive(&mut self.navigator, self.elapsed);
                }
                r.chart(self.trip.as_deref()).expect("validated reach")
            });
            let out = execute_chart(
                &mut self.ctrl,
                &mut self.io,
                chart.as_ref().map(|map| (&mut self.navigator, map)),
            );
            if self.io.restrained
                && out.enabled(self.elapsed, self.ctrl.epoch)
                && self.ctrl.inputs.all(self.elapsed)
            {
                self.io.restrained = false;
            }
            if out.mode == Mode::Finish && !self.ctrl.record.finished {
                self.arrived = true;
                if let Some(trip) = &mut self.trip {
                    trip.cancel();
                }
            }
            if let (Some(p), Some(x)) = (&j.ingress, &mut self.damage) {
                let mut contact = **p;
                contact.link_lost |= self.io.equipment.as_ref().is_some_and(|e| !e.link);
                x.record(
                    &contact,
                    self.elapsed,
                    out,
                    c.sample_period_s * 1000,
                    self.ctrl.inputs.water_watch.expect("ingress receiver"),
                );
            }
            #[cfg(not(target_arch = "wasm32"))]
            let cost = begin.elapsed().as_nanos() as u64;
            #[cfg(target_arch = "wasm32")]
            let cost = 0;
            self.stats.peak_ns = self.stats.peak_ns.max(cost);
            self.stats.cmd_ns += cost;
            self.stats.ticks += 1;
            if let Some(rig) = j.rig {
                let loads = plant.loads(&self.b, t);
                if let Some(a) = loads.section {
                    // Same pre-step forces and achieved angles as the meter.
                    // Remove the mast offset to obtain torque at the shaft.
                    if j.bench_trace {
                        let sail = &loads.sail;
                        let r = c.rig();
                        self.stats.bench.push(json!({
                            "ms":self.elapsed, "mode":out.mode, "position_m":self.b.p,
                            "air_flu_mps":self.b.apparent(r,world,t),
                            "chord_rad":self.b.chord_angle(c),"heel_rad":roll,
                            "yaw_rad":self.b.angles().0,"yaw_rate_rad_s":self.b.w.z,
                            "force_flu_n":sail.force,"shaft_nm":(sail.moment-r.cross(sail.force)).z,
                            "incidence_deg":a.incidence_deg,"in_range":a.supported,
                            "reverse":a.reverse,"encoder_rad":self.b.sail,"requested_rad":out.sail,
                            "assists":self.ctrl.tack_assists,"completed":self.ctrl.tactics.tacks,
                            "pack_wh":self.b.wh
                        }));
                    }
                    if let Some(section) = &j.section {
                        let (low, heel, angle) = section.outside(&a, roll);
                        self.stats.low_re += u64::from(low);
                        self.stats.high_heel += u64::from(heel);
                        self.stats.off_angle += u64::from(angle);
                        self.stats.table_weight += a.weight;
                    }
                    self.stats.supported += u64::from(a.supported);
                    self.stats.blended += u64::from(!a.supported && a.weight > 0.);
                    self.stats.reversed += u64::from(a.reverse);
                    self.stats.edges.update(
                        self.b.apparent(c.rig(), world, t),
                        a.reverse,
                        out.enabled(self.elapsed, 1),
                    );
                }
                let sail = loads.sail;
                let torque = (sail.moment - c.rig().cross(sail.force)).z.abs();
                self.stats.mast_peak = self.stats.mast_peak.max(torque);
                self.stats.torque_exceeded += u64::from(torque > rig.torque_nm);
                if out.enabled(self.elapsed, 1) {
                    self.stats.enabled_ticks += 1;
                    self.stats.rudder_high += u64::from(self.b.rudder.abs() >= rig.high_rudder_rad);
                    self.stats.rudder_sq += self.b.rudder.powi(2);
                }
            }
            if out.mode == Mode::Avoid {
                self.stats.avoidance.get_or_insert(self.elapsed);
            }
            if out.mode == Mode::Retrieve {
                self.stats.abort.get_or_insert(self.elapsed);
                self.stats.requested_at.get_or_insert(self.b.p);
            }
            if let (Some(x), Some(p)) = (&self.io.equipment, &j.sea) {
                self.stats.wind_score.measure(x, &self.ctrl.inputs, p);
            }
            let estimate = self.ctrl.inputs.at(self.elapsed);
            let valid = if j.sensor.is_some() {
                estimate.nav_valid
            } else {
                self.ctrl.inputs.fresh(GNSS, self.elapsed)
                    && self.ctrl.inputs.fresh(IMU, self.elapsed)
            };
            self.stats
                .guidance_error
                .observe(self.elapsed, &estimate, valid, &self.b, world);
            self.stats.heave.observe(self.elapsed, estimate);
            if j.current() {
                self.stats.current.observe(self.elapsed, &estimate);
            }
            if j.wave() {
                self.stats.forecast.observe(self.elapsed, &estimate);
            }
            if matches!(j.policy.as_str(), "predictive" | "economy") && j.contacts() {
                self.stats.contacts.observe(
                    self.elapsed,
                    &self.ctrl.contacts(self.elapsed),
                    &self.io,
                    [s.actor, j.traffic.as_ref().and_then(|x| x.second)],
                    self.b.p,
                    s.range,
                );
            }
            if j.sensor.is_some() {
                self.stats.navigation.observe(
                    self.elapsed,
                    &self.ctrl.inputs.estimate,
                    estimate.nav_valid,
                );
            }
            if self.elapsed >= 5000 && self.ctrl.inputs.fresh(IMU, self.elapsed) {
                if out.mode == Mode::Sail {
                    self.stats.settled_error = self
                        .stats
                        .settled_error
                        .max(angle(self.b.angles().0 as f32 - out.heading).abs() as f64);
                }
            }
            self.stats.armed |= out.enabled(self.elapsed, 1);
            if !self.stats.hit
                && !self.stats.grounded
                && !j.integrated.as_ref().is_some_and(|p| p.blank())
                && !j.survey.is_some_and(|p| p.home)
                && self.elapsed % (c.sample_period_s * 1000) == 0
            {
                self.stats.attempts += 1;
                let gates = [
                    out.enabled(self.elapsed, 1),
                    tilt <= c.tilt,
                    self.b.az.abs() <= c.vertical,
                    cross.abs() <= c.sample_width_m,
                    (0.0..=extent).contains(&along),
                ];
                if let Some(i) = gates.iter().position(|pass| !pass) {
                    self.stats.rejected[i] += 1;
                } else if plant.loads(&self.b, t).immersed_deck {
                    self.stats.rejected[5] += 1;
                } else {
                    self.stats.samples.push(self.elapsed);
                    if let Some(x) = &mut self.io.equipment {
                        let before = x.valid;
                        x.observe(
                            self.elapsed,
                            j.settle_ms.is_none_or(|ms| {
                                self.stats
                                    .steady_since
                                    .is_some_and(|a| self.elapsed - a >= ms)
                            }),
                        );
                        if x.valid > before {
                            self.stats.valid_cells.insert(
                                ((along / c.cell_m).floor() as u32)
                                    .min((extent / c.cell_m).ceil() as u32 - 1),
                            );
                        }
                    }
                    if let Some(x) = &mut self.damage {
                        if x.gap_ms.is_some() {
                            x.post_gap_samples += 1;
                        }
                    }
                    if j.settle_ms.is_some_and(|ms| {
                        self.stats
                            .steady_since
                            .is_some_and(|t| self.elapsed - t >= ms)
                    }) {
                        self.stats.settled_samples += 1;
                        self.stats.settled_cells.insert(
                            ((along / c.cell_m).floor() as u32)
                                .min((extent / c.cell_m).ceil() as u32 - 1),
                        );
                    }
                    self.stats.cells.insert(
                        ((along / c.cell_m).floor() as u32)
                            .min((extent / c.cell_m).ceil() as u32 - 1),
                    );
                    self.stats.longest = self.stats.longest.max(self.elapsed - self.stats.last);
                    self.stats.last = self.elapsed;
                }
            }
        }
        // Continuous dwell is evaluated on every physics step, independently
        // of the pilot's estimate. Any failed gate breaks the interval.
        if j.settle_ms.is_some() {
            if self.io.output.enabled(self.elapsed, 1)
                && tilt <= c.tilt
                && self.b.az.abs() <= c.vertical
                && cross.abs() <= c.sample_width_m
                && (0.0..=extent).contains(&along)
                && !self.stats.hit
                && !self.stats.grounded
                && !plant.loads(&self.b, t).immersed_deck
            {
                self.stats.steady_since.get_or_insert(self.elapsed);
            } else {
                self.stats.steady_since = None;
            }
        }
        self.terminal = if self.stats.hit {
            Some("collision")
        } else if self.stats.grounded {
            Some("shore")
        } else if self.stats.domain.stop.is_some() {
            Some("outside_model")
        } else if self.io.equipment.as_ref().is_some_and(|e| e.locked_out()) {
            Some("supply_lockout")
        } else if self.b.wh <= 0. {
            Some("empty")
        } else if self.io.restrained
            && j.sea
                .as_ref()
                .and_then(|s| s.stability)
                .is_some_and(|t| self.elapsed >= t.profile.release_limit_ms)
        {
            Some("launch_inhibited")
        } else if j.sea.is_some() && self.stats.domain.knockdown_ms.is_some() {
            (self.interactive || self.elapsed >= s.seconds * 1000).then_some("knockdown")
        } else if self.ctrl.record.finished && self.io.output.mode == Mode::Finish {
            Some(reach::score_finish(
                self.trip.as_ref().is_some_and(|t| t.home()),
                dist,
            ))
        } else if (self.damage.is_none()
            || j.integrated.is_some()
                && self
                    .damage
                    .as_ref()
                    .is_some_and(|x| x.requested_ms.is_none()))
            && self.stats.abort.is_some_and(|a| self.elapsed >= a + 15000)
            && j.sea.as_ref().is_none_or(|s| s.storm.is_none())
        {
            Some("await_team")
        } else if !self.interactive && self.elapsed >= s.seconds * 1000 {
            Some(if j.ingress.as_ref().is_some_and(|p| p.unpowered) {
                "unpowered_trial"
            } else if self.stats.abort.is_some() {
                "await_team"
            } else if self.stats.armed {
                "timeout"
            } else {
                "no_start"
            })
        } else {
            None
        };
    }
    fn advance(&mut self) {
        if self.terminal.is_some() {
            return;
        }
        let c = &self.c;
        let j = &self.job;
        let world = &self.world;
        let s = &world.scenario;
        let plant = make_plant(c, world, j);
        let t = self.elapsed as f64 * 0.001;
        // Split at all capture boundaries. Transport is processed at a control grant.
        let dt = j.step_ms.min(IMU_PERIOD_MS - self.elapsed % IMU_PERIOD_MS);
        let cmd = self
            .io
            .output
            .enabled(self.elapsed, 1)
            .then_some(self.io.output);
        let seconds = dt as f64 * 0.001;
        let cmd = if let Some(x) = &mut self.io.equipment {
            x.feed(
                self.worm.as_mut().unwrap(),
                self.helm_drive.as_mut().unwrap(),
            );
            if let Some(q) = j.survey.and_then(|p| p.beat) {
                if x.enabled && cmd.is_some_and(|o| matches!(o.mode, Mode::Sail | Mode::Tack)) {
                    self.worm.as_mut().unwrap().moving_limit(q.motion_a as f64);
                }
            }
            cmd.filter(|_| x.enabled)
        } else {
            cmd
        };
        let (mut next, motion, drive, helm) = if let Some(w) = &mut self.worm {
            let rudder = self
                .helm_drive
                .as_mut()
                .zip(j.h1_steering.as_ref().map(|p| p.hinge));
            let (next, m, draw, helm) = plant.advance_worm(self.b, t, seconds, cmd, w, rudder);
            (next, m, Some(draw), helm)
        } else {
            let (next, m) = plant.advance(self.b, t, seconds, cmd);
            (next, m, None, None)
        };
        if j.worm_duty || j.worm_tracking || self.worm.is_some() {
            let demand = plant.demand(self.b.sail, t + seconds * 0.5, cmd, motion.shaft);
            self.tracking.observe(demand, self.b.sail, seconds);
            if let Some(d) = &mut self.duty {
                d.samples.push(demand);
            }
        }
        if (j.integrated.is_none() || j.ingress.as_ref().is_some_and(|p| p.unpowered))
            && self.damage.as_ref().is_some_and(|x| !x.powered)
        {
            next.wh = self.b.wh;
        } else if let Some(p) = &j.h1_steering {
            let watts = self.dynamic.steering(
                p,
                c,
                motion,
                cmd.is_some(),
                seconds,
                self.ctrl.activity(),
                self.elapsed % c.control_ms == 0,
                (drive, helm),
            );
            next.wh = if let Some(x) = &mut self.io.equipment {
                x.step(
                    self.elapsed,
                    seconds,
                    &self.b,
                    world,
                    drive.unwrap().bus + helm.unwrap().bus,
                    self.damage.as_deref_mut(),
                    self.io.output.mode,
                )
            } else {
                (self.b.wh - watts * seconds / 3600.).max(0.)
            };
        } else if let Some(p) = &j.power {
            if self.elapsed % c.control_ms == 0 {
                self.meter.light(p, c, &self.b);
            }
            // Legacy jobs use the constant allowance. Detailed jobs replace
            // it entirely before the next status observation is captured.
            let replacement = j.dynamic_power.as_ref().map(|profile| {
                self.dynamic.step(
                    profile,
                    p,
                    c,
                    motion,
                    cmd.is_some(),
                    self.elapsed,
                    seconds,
                    self.ctrl.activity(),
                    drive,
                )
            });
            next.wh = self
                .meter
                .step(p, c, motion, cmd, self.b.wh, seconds, replacement);
            if let Some(profile) = &j.dynamic_power {
                self.dynamic.finish(profile, p, &self.meter.watts, seconds);
            }
        }
        if self.io.restrained {
            next.p = self.b.p + self.b.ground(world) * seconds;
            next.q = self.b.q;
            next.v = self.b.v;
            next.w = V::ZERO;
            next.az = 0.;
            next.sail = self.b.sail;
            next.rudder = self.b.rudder;
        }
        for (i, actor) in [s.actor, j.traffic.as_ref().and_then(|x| x.second)]
            .into_iter()
            .enumerate()
        {
            let Some(a) = actor else { continue };
            let d = swept(
                self.b.p - a.pos(t),
                next.p - a.pos(t + dt as f64 * 0.001),
                a.radius + c.length * 0.5,
            );
            self.stats.close = self.stats.close.min(d);
            let prev = self.stats.actor_clearance_m[i];
            self.stats.actor_clearance_m[i] = Some(prev.unwrap_or(d).min(d));
            self.stats.hit = self.stats.close <= 0.;
        }
        if self.trip.is_none() {
            self.stats.shore = self
                .stats
                .shore
                .min(s.bank - self.b.p.y.abs().max(next.p.y.abs()) - c.length * 0.5);
        }
        if let Some(r) = &j.reach {
            self.actual.score(
                r,
                self.trip.as_deref_mut(),
                (&self.b, &next),
                (c, j.sea.as_ref().and_then(|s| s.installed.as_ref())),
                t + seconds,
            );
        }
        self.stats.grounded = self.stats.shore <= 0. || self.actual.ground;
        if self.elapsed % 50 == 0 {
            let wave = world.elevation(self.b.p, t);
            let wet = wave > self.b.p.z - c.cg.z + c.deck || plant.loads(&self.b, t).immersed_deck;
            self.stats.deck |= wet;
            self.stats.wet_ticks += u32::from(wet);
        }
        self.stats.error += self
            .trip
            .as_deref()
            .map_or(self.b.p.y, |t| t.measure(self.b.p).1)
            .powi(2)
            * dt as f64;
        if self.elapsed % c.control_ms == 0 {
            self.stats.forecast.clear_matches();
        }
        if let (Some(p), Some(x)) = (&j.ingress, &mut self.damage) {
            x.update(p, &self.b, &mut self.c, world, self.elapsed, seconds);
        }
        if self.world.sea.is_some() {
            let h = sea::exposure(&self.c, &self.b, &self.world, t);
            self.world.sea.as_mut().unwrap().shaft_rate = (next.sail - self.b.sail) / seconds;
            self.world
                .sea
                .as_mut()
                .unwrap()
                .update(&self.c, &self.b, h, self.actual.in_weeds, dt);
        }
        self.elapsed += dt;
        self.b = next;

        self.grant();
    }
    fn metrics(&self) -> Value {
        let c = &self.c;
        let j = &self.job;
        let world = &self.world;
        let s = &world.scenario;
        let plant = make_plant(c, world, j);
        let mode = self.terminal;
        let horizon = if self.interactive {
            self.elapsed
        } else {
            s.seconds * 1000
        };
        let longest = self
            .stats
            .longest
            .max(horizon.saturating_sub(self.stats.last));
        let mut metrics = json!({"terminal":mode,"time_ms":self.elapsed,"position":self.b.p,"yaw":self.b.angles().0,
 "end_error_m":(s.end-self.b.p.x).hypot(self.b.p.y),"closest_goal_m":self.stats.min_dist,"rms_cross_m":(self.stats.error/self.elapsed.max(1)as f64).sqrt(),
 "max_cross_m":self.stats.max_y,"peak_tilt_rad":self.stats.max_tilt,"deck_contact":self.stats.deck,"min_clearance_m":self.stats.close.is_finite().then_some(self.stats.close),
 "wet_checks":self.stats.wet_ticks,"heave_rmse_m":self.stats.heave.rmse_m(),"heave":self.stats.heave.metrics(),
 "sailing_max_error_deg":self.stats.settled_error.to_degrees(),"post_request_drift_m":self.stats.requested_at.map(|p|(self.b.p-p).with_z(0.).length()),
 "entered_exclusion":self.stats.max_y>=s.permit,"eligible_cells":self.stats.cells,
 "min_bank_m":self.stats.shore,"collision":self.stats.hit,"near":self.stats.close>0.&&self.stats.close<c.near_m,"avoid_ms":self.stats.avoidance,
 "detections":self.io.hits,"misses":self.io.misses,"false_tracks":self.io.ghosts,"tacks":self.ctrl.tactics.tacks,"jibes":self.ctrl.tactics.jibes,
 "fallback":self.ctrl.tactics.fallback,"reserve_margin_wh":self.b.wh-c.reserve,"used_wh":plant.initial().wh-self.b.wh,
 "request_ms":self.stats.abort,"fault":self.ctrl.record.abort,"retrieval_requests":u32::from(self.stats.abort.is_some()),
 "eligible":self.stats.samples.len(),"attempts":self.stats.attempts,"cells":self.stats.cells.len(),"total_cells":(s.end/c.cell_m).ceil()as u32,
 "longest_gap_ms":longest,"samples_ms":self.stats.samples});
        metrics["domain"] = json!(self.stats.domain);
        if let Some(x) = &world.sea {
            metrics["sea"] = json!({"carry":x.carry,"submerged_ms":x.submerged_ms,"spray":x.spray,"cad":displacement::CAD});
            if let Some(e) = &self.io.equipment {
                metrics["sea"]["wind"] = json!({"attempts":e.attempted,"stock_disagree":e.stock_disagree,"outside_incidence":e.outside_flow,
                "acquisition_j":e.acquisition_j,"hardware_rejected":e.rejected_wind,"wet_rejected":e.wet_reject,
                "receiver_rejected":self.ctrl.inputs.sonic.rejected,"scores":self.stats.wind_score});
            }
        }
        metrics["guidance_error"] = self.stats.guidance_error.metrics();
        if let Some(x) = &self.damage {
            metrics["ingress"] = json!(x);
            if let Some(e) = &self.io.equipment {
                metrics["integrated"] = e.summary(self.elapsed);
                metrics["integrated"]["valid_cells"] = json!(self.stats.valid_cells);
                metrics["integrated"]["carry"]["steering_m3"] = json!(x.steering_m3);
            }
        }
        if let Some(r) = &j.reach {
            metrics["geography"] = r.report(&self.navigator, &self.actual);
            if let Some(t) = &self.trip {
                let (_, _, dist, extent) = t.measure(self.b.p);
                metrics["geography"]["regional"] = t.summary(true);
                metrics["min_bank_m"] = Value::Null;
                metrics["end_error_m"] = json!(dist);
                metrics["total_cells"] = json!((extent / c.cell_m).ceil() as u32);
            }
        }
        if j.bench_trace {
            metrics["bench"] = json!(&self.stats.bench);
        }
        if j.survey.is_some_and(|p| p.approach) {
            metrics["tack_assists"] = json!(self.ctrl.tack_assists);
        }
        if j.settle_ms.is_some() {
            let st = &self.stats;
            metrics["survey"] = json!({"settled":st.settled_samples,"cells":st.settled_cells,
                "low_re":st.low_re,"high_heel":st.high_heel,"off_angle":st.off_angle,
                "mean_weight":st.table_weight/st.ticks.max(1) as f64});
        }
        if j.sensor.is_some() {
            metrics["navigation"] = self.stats.navigation.metrics();
            if matches!(j.policy.as_str(), "predictive" | "economy") && j.contacts() {
                metrics["contact_estimation"] = self.stats.contacts.metrics(&self.io, j.tracking());
            }
        }
        if j.dynamic_power.is_some() || j.h1_steering.is_some() {
            if j.integrated.is_some() {
                // The old account includes a static hotel-load allowance.
                // Only expose its disjoint axis partitions on the new boat.
                let axes = json!(self.dynamic);
                metrics["axes"] = json!({"wing":axes["wing"],"rudder":axes["rudder"]});
            } else {
                metrics["dynamic_power"] = json!(self.dynamic);
            }
        }
        if j.h1_steering.is_some() {
            let [disabled, tilt, vertical, cross, along, deck] = self.stats.rejected;
            metrics["first_rejection"] = json!({ "disabled":disabled, "tilt":tilt,
                "vertical":vertical, "cross":cross, "along":along, "deck":deck });
            metrics["effects"] = json!(self.ctrl.effects());
        }
        if let Some(w) = &self.helm_drive {
            metrics["helm_drive"] = json!(w.report());
        }
        if let Some(w) = &self.worm {
            metrics["worm"] = json!(w.report());
            if let Some(h) = &self.ctrl.inputs.drive_health {
                metrics["worm_health"] = self.health_summary(w, h);
            }
        }
        if let Some(d) = &self.duty {
            metrics["worm_duty"] = json!(d);
        }
        if j.worm_duty || j.worm_tracking || self.worm.is_some() {
            metrics["worm_tracking"] = json!(self.tracking);
        }
        if j.estimators.is_some() || j.dynamic_power.is_some() || j.low_power_control.is_some() {
            metrics["effects"] = json!(self.ctrl.effects());
            metrics["duties"] = json!(self.meter.duties);
        }
        if j.estimators.is_some() {
            metrics["actor_clearance_m"] = json!(self.stats.actor_clearance_m);
            metrics["contact_support"] = self.stats.contacts.support();
        }
        if j.current() {
            metrics["current"] = self.stats.current.metrics();
        }
        if j.wave() {
            metrics["forecast"] = self.stats.forecast.metrics();
        }
        if j.rig.is_some() {
            let st = &self.stats;
            metrics["helm"] = json!({"grants":st.enabled_ticks,"high":st.rudder_high,
                "rms_rad":(st.enabled_ticks>0).then(||(st.rudder_sq/st.enabled_ticks as f64).sqrt()),
                "peak_mast_nm":st.mast_peak,"over_torque":st.torque_exceeded});
        }
        if j.section.is_some() {
            let st = &self.stats;
            metrics["section"] = json!({"ticks":st.ticks,"supported":st.supported,"blended":st.blended,"reverse":st.reversed});
            if j.section.as_ref().is_some_and(|p| p.version == 2) {
                let e = &st.edges;
                metrics["edges"] = json!({"eligible":e.eligible,"correct":e.correct,"changes":e.changes,"exchanged":e.exchanged});
            }
        }
        if j.power.is_some() {
            metrics["power"] = json!(self.meter);
        }
        metrics
    }
}

#[cfg(not(target_arch = "wasm32"))]
fn run(c: &Config, j: &Job) -> Value {
    if let Some(request) = j.sortie {
        return sortie::run(c, j, request);
    }
    let mut sim = Simulation::new(c.clone(), j.clone()).expect("unsupported job");
    let mut frames = vec![];
    if !j.trace {
        sim.advance_to(u64::MAX);
    } else {
        loop {
            if sim.elapsed % 100 == 0 || sim.terminal.is_some() {
                frames.push(sim.snapshot());
            }
            if sim.terminal.is_some() {
                break;
            }
            sim.advance();
        }
    }
    let metrics = sim.metrics();
    let trace = if j.trace {
        let mut trace = sim.trace_header();
        trace["frames"] = Value::Array(frames);
        trace["received"] = json!(sim.io.log);
        trace
    } else {
        Value::Null
    };
    let stats = &sim.stats;
    json!({"job":j,"metrics":metrics,"trace":trace,"host":{"ticks":stats.ticks,"max_ns":stats.peak_ns,"mean_ns":stats.cmd_ns/stats.ticks.max(1)}})
}
#[cfg(target_arch = "wasm32")]
fn main() {}
#[cfg(not(target_arch = "wasm32"))]
fn main() {
    if std::env::args().nth(1).as_deref() == Some("bindings") {
        println!("{}", bindings::catalog());
        return;
    }
    if std::env::args().nth(1).as_deref() == Some("installed-bindings") {
        println!("{}", bindings::installed());
        return;
    }
    if std::env::args().nth(1).as_deref() == Some("worm") {
        return worm::sweep();
    }
    if std::env::args().nth(1).as_deref() == Some("feather") {
        return feather::study();
    }
    let mut batch: Batch =
        serde_json::from_reader(io::stdin().lock()).expect("invalid v1 sailing batch");
    assert_eq!(batch.schema, 1);
    batch.mount().expect("regional chart admission failed");
    if std::env::args().nth(1).as_deref() == Some("reach-release") {
        println!(
            "{}",
            json!(batch
                .jobs
                .iter()
                .map(|j| reach::release(j, &batch.config))
                .collect::<Vec<_>>())
        );
        return;
    }
    assert!(
        batch.config.valid(),
        "unsupported geometry or resource allocation"
    );
    assert!((1..=32).contains(&batch.workers) && !batch.jobs.is_empty());
    // Fault jobs can stop in seconds while upwind trials run for minutes.
    // Reserve work per job, never per timestep. Preserve input order on stdout.
    use std::sync::{
        atomic::{AtomicUsize, Ordering},
        OnceLock,
    };
    let next = AtomicUsize::new(0);
    let rows: Vec<_> = (0..batch.jobs.len()).map(|_| OnceLock::new()).collect();
    std::thread::scope(|scope| {
        for _ in 0..batch.workers.min(rows.len()) {
            scope.spawn(|| loop {
                let index = next.fetch_add(1, Ordering::Relaxed);
                let Some(job) = batch.jobs.get(index) else {
                    break;
                };
                rows[index].set(run(&batch.config, job)).unwrap();
            });
        }
    });
    let rows: Vec<_> = rows
        .into_iter()
        .map(|slot| slot.into_inner().unwrap())
        .collect();
    serde_json::to_writer(io::stdout().lock(), &rows).unwrap();
}
