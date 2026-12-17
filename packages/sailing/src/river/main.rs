//! JSON batch adapter. One process, no graphics, no wall time in state updates.
mod contacts;
mod current;
mod dynamic;
mod forecast;
mod heave;
mod mems;
mod navigation;
mod plant;
mod power;
mod section;
mod sensors;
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
struct Job {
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
    worm: Option<worm::Profile>,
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
}
impl Job {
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
    json!({"ns":io.now*1_000_000,"p":b.p,"frd":[b.q*V::X,b.q*V::NEG_Y,b.q*V::NEG_Z],
 "yaw":yaw,"pitch":pitch,"roll":roll,"ground":b.ground(w),"body_rate_flu":b.w,"water_relative_flu":b.v,
 "wind":w.wind(b.p,t),"sail":b.chord_angle(p.c),"encoder":b.sail,"rudder":b.rudder,"energy_j":b.wh*3600.,"az":b.az,
 "eta":w.elevation(b.p,t),"actor":w.scenario.actor.map(|a|a.pos(t)),
 "forces_flu":p.loads(b,t),"command":io.output,"estimate":ctrl.inputs.at(io.now)})
}

#[derive(Default)]
struct Stats {
    edges: EdgeChecks,
    samples: Vec<u64>,
    cells: BTreeSet<u32>,
    attempts: u32,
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
    meter: power::Meter,
    dynamic: dynamic::Meter,
    worm: Option<worm::Drive>,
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
}
impl Simulation {
    fn new(mut c: Config, j: Job) -> Result<Self, &'static str> {
        if c.loft.is_some() && (j.rig.is_some() || j.section.is_some() || j.power.is_some()) {
            return Err("H1 loading cannot be overridden by a legacy installation");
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
            if j.dynamic_power.is_none()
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
        if (j.dynamic_power.is_some() || j.low_power_control.is_some())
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
        let world = World::new(j.scenario.clone(), &c, j.seed, j.bins)?;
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
        let planner = match j.policy.as_str() {
            "line" => line,
            "ensemble" => ensemble,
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
            Some(Record::default()),
            Intent {
                end: s.end as f32,
                corridor: 12.,
                limit: (s.permit - s.margin) as f32,
                reserve: c.reserve as f32,
            },
            planner,
        );
        if j.sensor.is_none() {
            ctrl = ctrl.with_legacy_navigation();
        }
        if let Some(p) = c.section.as_ref().filter(|p| p.version == 2) {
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
        let io = Sim {
            trace: j.trace,
            ..Sim::default()
        };

        let b = make_plant(&c, &world, &j).initial();
        let stats = Stats {
            close: f64::INFINITY,
            shore: s.bank - c.length / 2.,
            min_dist: s.end,
            ..Stats::default()
        };
        let mut sim = Self {
            meter: power::Meter::default(),
            dynamic: dynamic::Meter::default(),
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
        };
        sim.grant();
        Ok(sim)
    }
    fn trace_header(&self) -> Value {
        let mut header = json!({"schema":1, "world":self.world,
            "heave_profile":heave::profile(self.c.control_ms,self.job.sensor.as_ref())});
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
    fn snapshot(&self) -> Value {
        let mut f = frame(
            &self.b,
            &make_plant(&self.c, &self.world, &self.job),
            &self.ctrl,
            &self.io,
        );
        if self.job.power.is_some() {
            f["power"] = json!(self.meter);
        }
        if self.job.dynamic_power.is_some() {
            f["dynamic_power"] = json!(self.dynamic);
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
        let c = &self.c;
        let j = &self.job;
        let world = &self.world;
        let s = &world.scenario;
        let plant = make_plant(c, world, j);
        self.io.now = self.elapsed;
        let t = self.elapsed as f64 * 0.001;
        let (_, pitch, roll) = self.b.angles();
        let tilt = (pitch.cos() * roll.cos()).clamp(-1., 1.).acos();
        self.stats.max_tilt = self.stats.max_tilt.max(tilt);
        self.stats.max_y = self.stats.max_y.max(self.b.p.y.abs());
        let dist = (s.end - self.b.p.x).hypot(self.b.p.y);
        self.stats.min_dist = self.stats.min_dist.min(dist);
        if self.elapsed % IMU_PERIOD_MS == 0 {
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
        if self.elapsed % c.control_ms == 0 {
            #[cfg(not(target_arch = "wasm32"))]
            let begin = Instant::now();
            let out = execute(&mut self.ctrl, &mut self.io);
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
                && self.elapsed % (c.sample_period_s * 1000) == 0
            {
                self.stats.attempts += 1;
                if out.enabled(self.elapsed, 1)
                    && tilt <= c.tilt
                    && self.b.az.abs() <= c.vertical
                    && self.b.p.y.abs() <= c.sample_width_m
                    && (0.0..=s.end).contains(&self.b.p.x)
                    && !plant.loads(&self.b, t).immersed_deck
                {
                    self.stats.samples.push(self.elapsed);
                    self.stats.cells.insert(
                        ((self.b.p.x / c.cell_m).floor() as u32)
                            .min((s.end / c.cell_m).ceil() as u32 - 1),
                    );
                    self.stats.longest = self.stats.longest.max(self.elapsed - self.stats.last);
                    self.stats.last = self.elapsed;
                }
            }
        }
        self.terminal = if self.stats.hit {
            Some("collision")
        } else if self.stats.grounded {
            Some("shore")
        } else if tilt > 1.1
            || !self.b.p.is_finite()
            || !self.b.w.is_finite()
            || self.b.v.length() > 10.
        {
            Some("outside_model")
        } else if self.b.wh <= 0. {
            Some("empty")
        } else if self.io.output.mode == Mode::Finish {
            Some(if dist <= 4. { "finish" } else { "false_finish" })
        } else if self.stats.abort.is_some_and(|a| self.elapsed >= a + 15000) {
            Some("await_team")
        } else if self.elapsed >= s.seconds * 1000 {
            Some(if self.stats.abort.is_some() {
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
        let (mut next, motion, drive) = if let Some(w) = &mut self.worm {
            let (next, m, draw) = plant.advance_worm(self.b, t, seconds, cmd, w);
            (next, m, Some(draw))
        } else {
            let (next, m) = plant.advance(self.b, t, seconds, cmd);
            (next, m, None)
        };
        if j.worm_duty || j.worm_tracking || self.worm.is_some() {
            let demand = plant.demand(self.b.sail, t + seconds * 0.5, cmd, motion.shaft);
            self.tracking.observe(demand, self.b.sail, seconds);
            if let Some(d) = &mut self.duty {
                d.samples.push(demand);
            }
        }
        if let Some(p) = &j.power {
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
        self.stats.shore = self
            .stats
            .shore
            .min(s.bank - self.b.p.y.abs().max(next.p.y.abs()) - c.length * 0.5);
        self.stats.grounded = self.stats.shore <= 0.;
        if self.elapsed % 50 == 0 {
            let wave = world.elevation(self.b.p, t);
            let wet = wave > self.b.p.z - c.cg.z + c.deck || plant.loads(&self.b, t).immersed_deck;
            self.stats.deck |= wet;
            self.stats.wet_ticks += u32::from(wet);
        }
        self.stats.error += self.b.p.y.powi(2) * dt as f64;
        if self.elapsed % c.control_ms == 0 {
            self.stats.forecast.clear_matches();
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
        let longest = self.stats.longest.max(s.seconds * 1000 - self.stats.last);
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
        metrics["guidance_error"] = self.stats.guidance_error.metrics();
        if j.sensor.is_some() {
            metrics["navigation"] = self.stats.navigation.metrics();
            if matches!(j.policy.as_str(), "predictive" | "economy") && j.contacts() {
                metrics["contact_estimation"] = self.stats.contacts.metrics(&self.io, j.tracking());
            }
        }
        if j.dynamic_power.is_some() {
            metrics["dynamic_power"] = json!(self.dynamic);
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
    let mut sim = Simulation::new(c.clone(), j.clone()).expect("unsupported job");
    let mut frames = vec![];
    loop {
        if j.trace && (sim.elapsed % 100 == 0 || sim.terminal.is_some()) {
            frames.push(sim.snapshot());
        }
        if sim.terminal.is_some() {
            break;
        }
        sim.advance();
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
    json!({"job":j,"metrics":metrics,"trace":trace,"host":{"ticks":stats.ticks,"max_ns":stats.peak_ns,"mean_ns":stats.cmd_ns/stats.ticks}})
}
#[cfg(target_arch = "wasm32")]
fn main() {}
#[cfg(not(target_arch = "wasm32"))]
fn main() {
    if std::env::args().nth(1).as_deref() == Some("worm") {
        return worm::sweep();
    }
    let batch: Batch =
        serde_json::from_reader(io::stdin().lock()).expect("invalid v1 sailing batch");
    assert_eq!(batch.schema, 1);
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
