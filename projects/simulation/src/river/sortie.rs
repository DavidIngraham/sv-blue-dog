//! One bounded scientific-software trial per native job. Establish the same
//! protected BD02 route as the browser and dispatch through the shared Loiter
//! admission gate. A refusal is a result. Physics is never fed to guidance.
use super::*;

#[derive(Clone, Copy, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub(super) struct Request {
    at_ms: u64,
    center: [f32; 2],
    radius_m: f32,
    dwell_s: u64,
    #[serde(default)]
    preventive: u8,
    #[serde(default)]
    drift: bool,
    #[serde(default)]
    compact: bool,
    #[serde(default)]
    delivery: u8,
}

impl Request {
    pub(super) fn delay(self) -> u64 {
        match self.delivery {
            1 => head_schedule::SLOW_MS,
            2 => head_schedule::LATE_MS,
            _ => head_schedule::NOMINAL_MS,
        }
    }
    pub(super) fn trim(self) -> Option<(f32, f32)> {
        match self.preventive {
            1 => Some((0.23, 0.)),
            2 => Some((0.16, 0.)),
            3 => Some((0.16, 0.3)),
            4 => Some((0.12, 0.4)),
            _ => None,
        }
    }
}

fn denied(stage: &str, at_ms: u64, detail: Value) -> Value {
    json!({"stage":stage, "at_ms":at_ms, "refusal":detail})
}

/// A sparse observer stream is separate from the full 100 ms replay. Report
/// both truth and estimator in ENU; both are relative to the original launch.
#[derive(Serialize)]
struct Sample {
    ms: u64,
    phase: &'static str,
    position: [f64; 2],
    estimate: Option<[f32; 2]>,
    nav_age_ms: Option<u64>,
    nav_q: Option<[f32; 4]>,
    nav_rate: Option<[f32; 3]>,
    nav_sigma_m: Option<f32>,
    yaw: f32,
    heading: f32,
    roll: f32,
    sail: f32,
    apparent: f32,
    wind_age_ms: Option<u64>,
    angle_of_flow_rad: Option<f32>,
    wind_fresh: bool,
    wind_from: f32,
    mode: Mode,
    gate: u8,
    wh: f64,
    protected_wh: f64,
    actuating: bool,
}

fn sample(s: &Simulation, phase: &'static str) -> Sample {
    let now = s.elapsed;
    let b = s.ctrl.inputs.at(now);
    let log = &s.navigator.log;
    Sample {
        ms: now,
        phase,
        position: [s.b.p.x, s.b.p.y],
        estimate: b.nav_valid.then_some([b.x, b.y]),
        nav_age_ms: b.nav_valid.then(|| now.saturating_sub(b.nav_at_ms)),
        nav_q: b.nav_valid.then_some(b.q_body_to_enu),
        nav_rate: b.nav_valid.then_some(b.body_rate),
        nav_sigma_m: b.nav_valid.then(|| {
            let v = b.nav_variance;
            (v[0] + v[1]).sqrt()
                + 0.001 * now.saturating_sub(b.nav_at_ms) as f32 * (v[3] + v[4]).sqrt()
        }),
        yaw: b.yaw,
        heading: s.io.output.heading,
        roll: b.roll,
        sail: b.sail,
        apparent: b.apparent,
        wind_age_ms: s
            .ctrl
            .inputs
            .sonic
            .solution
            .map(|q| now.saturating_sub(q.ms)),
        angle_of_flow_rad: s.ctrl.inputs.sonic.solution.map(|q| q.incidence),
        wind_fresh: s.ctrl.inputs.fresh(WIND, now),
        wind_from: b.wind_from,
        mode: s.io.output.mode,
        gate: log.reason,
        wh: s.b.wh,
        protected_wh: s.c.reserve + f64::from(log.return_wh + log.outward_wh),
        actuating: s.io.output.enabled(now, 1),
    }
}

#[derive(Default, Serialize)]
struct Minimum {
    peak_discharge_w: f64,
    peak_load_w: f64,
    maneuver_ms: u64,
    min_margin_wh: Option<f64>,
    sailed_m: f64,
    outward_m: f64,
    home_m: f64,
    goal_cross_m: f64,
    powered_during_retrieval: bool,
    first_loss: Option<Value>,
    online_solutions: u32,
    truth_dwell_ms: u64,
}
impl Minimum {
    fn observe(&mut self, s: &Simulation, start: u64, from: V, phase: &str, r: &Request) {
        // Independent water-frame evidence. Require both endpoints of
        // every integration interval inside the disk during the last
        // continuous authorized dwell. Never use it in Loiter or Control.
        if phase == "loiter" {
            let inside = |p: V| {
                (p.x - r.center[0] as f64).hypot(p.y - r.center[1] as f64) <= r.radius_m as f64
            };
            self.truth_dwell_ms = if inside(from) && inside(s.b.p) {
                self.truth_dwell_ms + s.elapsed - start
            } else {
                0
            };
        } else if phase != "return" {
            self.truth_dwell_ms = 0;
        }
        if matches!(s.io.output.mode, Mode::Tack | Mode::Jibe) {
            self.maneuver_ms += s.elapsed - start
        }
        if let Some(e) = &s.io.equipment {
            if s.stats.abort.is_none() {
                self.online_solutions = s.ctrl.inputs.sonic.accepted;
            } else if self.first_loss.is_none() {
                let last = s.ctrl.inputs.sonic.solution.map(|v| v.ms);
                self.first_loss = Some(json!({"ms":s.elapsed,"last_solution":last,
                    "wind_fresh":s.ctrl.inputs.fresh(WIND,s.elapsed),"last_attempt":e.last_wind_attempt,
                    "last_acquired":e.last_wind_acquired,"pending":e.last_wind_acquired.is_some_and(|t|s.elapsed<t+s.io.wind_delay_ms.unwrap_or(head_schedule::NOMINAL_MS)),
                    "attempts":e.attempted,"wet":e.wet_reject,"outside":e.outside_flow,
                    "hardware":e.rejected_wind,"receiver":s.ctrl.inputs.sonic.rejected,"useful":self.online_solutions,
                    "acquisition_j":e.acquisition_j,"reason":s.navigator.log.reason}));
            }
            self.peak_discharge_w = self.peak_discharge_w.max(e.battery_w);
            self.peak_load_w = self
                .peak_load_w
                .max(e.service_w + e.lab_w + e.radio_w + e.drive_w);
        }
        if s.stats.abort.is_some() && s.io.output.enabled(s.elapsed, 1) {
            self.powered_during_retrieval = true;
        }
        let log = &s.navigator.log;
        let margin = s.b.wh - s.c.reserve - f64::from(log.return_wh + log.outward_wh);
        self.min_margin_wh = Some(self.min_margin_wh.map_or(margin, |a| a.min(margin)));
        let distance = (s.b.p - from).truncate().length();
        if phase != "interrupted" && s.stats.abort.is_none() {
            self.sailed_m += distance;
            if matches!(phase, "launch" | "transit" | "reacquire") {
                self.outward_m += distance
            }
            if phase == "return" {
                self.home_m += distance
            }
            let [x, y] = r.center.map(f64::from);
            if x != 0. || y != 0. {
                self.goal_cross_m = self
                    .goal_cross_m
                    .max((x * s.b.p.y - y * s.b.p.x).abs() / x.hypot(y));
            }
        }
    }
}

/// Continue only a latched retrieval as a passive, unrescued counterfactual.
/// Its energy, displacement or incidental approach cannot improve the score.
fn exposure(s: &mut Simulation) -> Value {
    let Some(at) = s.stats.abort else {
        return Value::Null;
    };
    let start = s.elapsed;
    let mut powered = false;
    while s.terminal == Some("await_team") && s.elapsed < s.job.scenario.seconds * 1000 {
        if s.io.output.enabled(s.elapsed, 1) || !s.ctrl.record.lost {
            powered = true;
            break;
        }
        s.terminal = None;
        s.advance();
        s.io.log.clear();
        if s.terminal.is_none() {
            s.terminal = Some("await_team")
        }
    }
    json!({"from_ms":start,"request_ms":at,"end_ms":s.elapsed,"after_request_ms":s.elapsed.saturating_sub(at),
        "outcome":s.terminal,"powered":powered,"position_m":s.b.p,"truth":s.actual,
        "remaining_wh":s.b.wh,"fault":s.ctrl.record.abort})
}

pub(super) fn run(c: &Config, j: &Job, r: Request) -> Value {
    if j.leg.is_some()
        || j.bench_trace
        || !j.changes.is_empty()
        || r.at_ms == 0
        || r.preventive > 4
        || r.delivery > 2
        || r.at_ms % c.control_ms != 0
        || r.at_ms >= j.scenario.seconds.saturating_mul(1000)
    {
        return denied("protocol", 0, json!("Invalid sortie schedule"));
    }
    let mut goal = match loiter::Loiter::new(r.center, r.radius_m, r.dwell_s) {
        Ok(g) => g,
        Err(reason) => return denied("protocol", 0, json!(reason)),
    };
    let release = reach::release(j, c);
    if release["permitted"] != true {
        return denied("launch", 0, release);
    }
    let mut sim = match Simulation::new(c.clone(), j.clone()) {
        Ok(s) => s,
        Err(reason) => return denied("configuration", 0, json!(reason)),
    };
    let mut points = Vec::new();
    let mut screen = Minimum::default();
    while sim.elapsed < r.at_ms && sim.terminal.is_none() {
        let (t0, p) = (sim.elapsed, sim.b.p);
        sim.advance();
        screen.observe(&sim, t0, p, "launch", &r);
        if !r.compact && sim.elapsed % 100 == 0 {
            points.push(sample(&sim, "launch"))
        }
    }
    if let Some(reason) = sim.terminal {
        let mut result = denied("departure", sim.elapsed, json!(reason));
        result["metrics"] = sim.metrics();
        result["screen"] = json!(screen);
        if r.drift {
            result["exposure"] = exposure(&mut sim)
        }
        return result;
    }
    for commit in [false, true] {
        let verdict = match goal.plan(&mut sim, commit) {
            Ok(v) => v,
            Err(reason) => json!(reason),
        };
        if verdict["permitted"] != true {
            let mut result = denied(
                if commit { "commit" } else { "preview" },
                sim.elapsed,
                verdict,
            );
            result["metrics"] = sim.metrics();
            result["screen"] = json!(screen);
            if r.drift {
                result["exposure"] = exposure(&mut sim)
            }
            return result;
        }
    }
    let mut phases = vec![json!([sim.elapsed, goal.phase])];
    let mut profile = Vec::new();
    while sim.terminal.is_none() {
        let start = sim.elapsed;
        let origin = sim.b.p;
        let before = goal.phase;
        // Charge at physical integration resolution, decimate only the observer stream.
        sim.advance_goal(&mut goal, start + j.step_ms);
        if goal.phase != before {
            phases.push(json!([sim.elapsed, goal.phase]));
        }
        screen.observe(&sim, start, origin, before, &r);
        if sim.elapsed % 100 == 0 || sim.terminal.is_some() {
            if !r.compact || sim.terminal.is_some() || before != goal.phase {
                points.push(sample(&sim, goal.phase));
            }
            if j.trace {
                profile.push(sim.snapshot());
            }
            sim.io.log.clear();
        }
    }
    let mut result = json!({"stage":"voyage","release":release,"phases":phases,"goal":goal.report(sim.elapsed),
        "last_leg":sim.trip.as_ref().and_then(|t|t.active_leg()),
        "screen":screen,"metrics":sim.metrics(),"points":points,"trace":profile});
    if r.drift {
        result["exposure"] = exposure(&mut sim)
    }
    result
}
