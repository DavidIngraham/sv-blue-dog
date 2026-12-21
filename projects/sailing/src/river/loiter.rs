//! Shared native and WebAssembly simulation goal. The sailing controller, planner and
//! estimator remain the only steering and admission path. No truth positions.
use super::*;

#[derive(Clone)]
pub(super) struct Loiter {
    center: [f32; 2],
    radius: f32,
    dwell: u64,
    since: Option<u64>,
    return_authorized: Option<u64>,
    target: [f32; 2],
    pub(super) phase: &'static str,
}

fn dist(a: [f32; 2], b: [f32; 2]) -> f32 {
    (a[0] - b[0]).hypot(a[1] - b[1])
}

impl Loiter {
    pub(super) fn new(center: [f32; 2], radius: f32, seconds: u64) -> Result<Self, &'static str> {
        if !center.iter().all(|v| v.is_finite())
            || !(20.0..=250.0).contains(&radius)
            || !(5..=3600).contains(&seconds)
        {
            return Err("Invalid loiter geometry or time");
        }
        Ok(Self {
            center,
            radius,
            dwell: seconds * 1000,
            since: None,
            return_authorized: None,
            target: center,
            phase: "transit",
        })
    }

    fn remaining(&self, now: u64) -> u64 {
        self.since
            .map_or(self.dwell, |t| self.dwell.saturating_sub(now - t))
    }

    pub(super) fn report(&self, now: u64) -> Value {
        json!({"state":self.phase, "target":self.target, "remaining_ms":self.remaining(now)})
    }

    /// Choose a reachable crosswind leg directed into the disk. Both
    /// alternatives go through the same BD02, level, time and energy guards.
    pub(super) fn plan(
        &mut self,
        sim: &mut Simulation,
        commit: bool,
    ) -> Result<Value, &'static str> {
        let now = sim.elapsed;
        let b = sim.ctrl.inputs.at(now);
        let pos = [b.x, b.y];
        let seconds = self.remaining(now) as f32 / 1000.;
        if !sim.ctrl.inside_disk(&b, now, self.center, self.radius) {
            self.target = self.center;
            return sim.guarded_leg(self.center, commit, seconds, None);
        }
        let (sin, cos) = b.wind_from.sin_cos();
        let point = |sign: f32| {
            let d = self.radius * 0.52 * sign;
            [self.center[0] - d * sin, self.center[1] + d * cos]
        };
        let mut ends = [point(1.), point(-1.)];
        ends.sort_by(|a, b| dist(*b, pos).total_cmp(&dist(*a, pos)));
        let mut last = json!({"permitted":false,"reason":"No viable reach"});
        for end in ends {
            if dist(end, pos) <= 6. {
                continue;
            }
            last = sim.guarded_leg(end, commit, seconds, Some((self.center, self.radius)))?;
            if last["permitted"] == true {
                self.target = end;
                self.phase = "loiter";
                self.since.get_or_insert(now);
                break;
            }
        }
        Ok(last)
    }

    fn home(&mut self, sim: &mut Simulation, completed: bool) {
        self.phase = "interrupted";
        if sim
            .objective([0., 0.], true)
            .is_ok_and(|q| q["permitted"] == true)
        {
            if completed {
                self.phase = "return";
                self.return_authorized = Some(sim.elapsed);
            }
            self.target = [0., 0.];
        } else {
            // A rejected replan cannot leave the old mission active.
            sim.ctrl.inhibit(Fault::Domain);
            sim.io.output = Output::default();
        }
    }

    pub(super) fn tick(&mut self, sim: &mut Simulation) {
        let now = sim.elapsed;
        if sim.ctrl.record.abort != Fault::None
            || sim.ctrl.record.lost
            || sim.navigator.log.reason != 0
        {
            self.phase = "interrupted";
            return;
        }
        if sim.terminal.is_some() {
            // Report the receiver's estimate only. Truth scoring may still
            // reject a physical miss even if the controller declares home.
            self.phase = if self.phase == "return"
                && self.return_authorized.is_some_and(|t| t < now)
                && self.since.is_some_and(|t| {
                    t.saturating_add(self.dwell) <= self.return_authorized.unwrap_or(0)
                })
                && sim.io.output.mode == Mode::Finish
                && sim.ctrl.record.finished
            {
                "complete"
            } else {
                "interrupted"
            };
            return;
        }
        if matches!(self.phase, "return" | "interrupted" | "complete") {
            return;
        }
        let b = sim.ctrl.inputs.at(now);
        let pos = [b.x, b.y];
        if !b.nav_valid || !sim.ctrl.inputs.all(now) {
            // A missing grant already inhibits the controller. Do not
            // synthesize a chart fault by redirecting on stale inputs.
            // The next healthy estimate must reacquire a whole dwell.
            self.since = None;
            self.phase = "degraded";
            return;
        }
        let inside = sim.ctrl.inside_disk(&b, now, self.center, self.radius);
        let policy = sim.job.reach.as_ref().unwrap().policy;
        let log = &sim.navigator.log;
        let allowance = self.remaining(now) as f32 * policy.watts / 3_600_000.;
        if !b.wh.is_finite()
            || b.wh <= sim.ctrl.goal.reserve + log.return_wh + log.outward_wh + allowance
        {
            self.home(sim, false);
            return;
        }
        let changed = inside != self.since.is_some();
        if !inside && (changed || self.phase == "degraded") {
            self.since = None;
            self.phase = "reacquire";
        }
        if inside && self.remaining(now) == 0 && !sim.interactive {
            self.home(sim, true);
            return;
        }
        if (changed || dist(pos, self.target) <= 6.)
            && !self.plan(sim, true).is_ok_and(|q| q["permitted"] == true)
        {
            self.home(sim, false);
        }
    }

    /// Observe the same decision boundaries regardless of polling cadence.
    pub(super) fn advance_to(&mut self, sim: &mut Simulation, target: u64) {
        let period = sim.c.control_ms;
        while sim.elapsed < target && sim.terminal.is_none() {
            let grant = (sim.elapsed / period + 1) * period;
            sim.advance_to(grant.min(target));
            if sim.elapsed >= grant || sim.terminal.is_some() {
                self.tick(sim);
            }
        }
    }
}
