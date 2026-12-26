//! Vessel loiter executive. It receives controller observations and proposes
//! routes through navigation. The experiment runner has no input here.
use super::{json, reach::RouteOrder, Value};

pub(super) struct Observation {
    pub now_ms: u64,
    pub position: [f32; 2],
    pub wind_from: f32,
    pub inside: bool,
    pub fresh: bool,
    pub inhibited: bool,
    pub arrived_home: bool,
    pub wh: f32,
    pub protected_wh: f32,
    pub planning_w: f32,
}

pub(super) trait NavigationPort {
    fn observed(&self, center: [f32; 2], radius_m: f32) -> Observation;
    fn route(
        &mut self,
        target: [f32; 2],
        commit: bool,
        dwell_s: f32,
        zone: Option<([f32; 2], f32)>,
        order: Option<RouteOrder>,
    ) -> Result<Value, &'static str>;
    fn request_recovery(&mut self);
}

#[derive(Clone)]
pub(super) struct Loiter {
    center: [f32; 2],
    radius: f32,
    dwell: u64,
    since: Option<u64>,
    return_authorized: Option<u64>,
    order: Option<RouteOrder>,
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
            order: None,
            target: center,
            phase: "transit",
        })
    }

    #[cfg(target_arch = "wasm32")]
    pub(super) fn with_mission_order(mut self, order: RouteOrder) -> Self {
        self.order = Some(order);
        self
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
        navigation: &mut impl NavigationPort,
        commit: bool,
    ) -> Result<Value, &'static str> {
        let b = navigation.observed(self.center, self.radius);
        let now = b.now_ms;
        let pos = b.position;
        let seconds = self.remaining(now) as f32 / 1000.;
        if !b.inside {
            self.target = self.center;
            return navigation.route(self.center, commit, seconds, None, self.order);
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
            last = navigation.route(
                end,
                commit,
                seconds,
                Some((self.center, self.radius)),
                self.order,
            )?;
            if last["permitted"] == true {
                self.target = end;
                self.phase = "loiter";
                self.since.get_or_insert(now);
                break;
            }
        }
        Ok(last)
    }

    fn home(&mut self, navigation: &mut impl NavigationPort, completed: bool, now: u64) {
        self.phase = "interrupted";
        let order = self.order.map(|order| RouteOrder {
            finish_mission: true,
            ..order
        });
        if navigation
            .route([0., 0.], true, 0., None, order)
            .is_ok_and(|q| q["permitted"] == true)
        {
            if completed {
                self.phase = "return";
                self.return_authorized = Some(now);
            }
            self.target = [0., 0.];
        } else {
            // A rejected replan cannot leave the old mission active.
            navigation.request_recovery();
        }
    }

    pub(super) fn tick(&mut self, navigation: &mut impl NavigationPort) {
        let b = navigation.observed(self.center, self.radius);
        let now = b.now_ms;
        if b.inhibited {
            self.phase = "interrupted";
            return;
        }
        if b.arrived_home {
            // Report the receiver's estimate only. Truth scoring may still
            // reject a physical miss even if the controller declares home.
            self.phase = if self.phase == "return"
                && self.return_authorized.is_some_and(|t| t < now)
                && self.since.is_some_and(|t| {
                    t.saturating_add(self.dwell) <= self.return_authorized.unwrap_or(0)
                }) {
                "complete"
            } else {
                "interrupted"
            };
            return;
        }
        if matches!(self.phase, "return" | "interrupted" | "complete") {
            return;
        }
        if !b.fresh {
            // A missing grant already inhibits the controller. Do not
            // synthesize a chart fault by redirecting on stale inputs.
            // The next healthy estimate must reacquire a whole dwell.
            self.since = None;
            self.phase = "degraded";
            return;
        }
        let inside = b.inside;
        let allowance = self.remaining(now) as f32 * b.planning_w / 3_600_000.;
        if !b.wh.is_finite() || b.wh <= b.protected_wh + allowance {
            self.home(navigation, false, now);
            return;
        }
        let changed = inside != self.since.is_some();
        if !inside && (changed || self.phase == "degraded") {
            self.since = None;
            self.phase = "reacquire";
        }
        if inside && self.remaining(now) == 0 && self.order.is_none_or(|o| o.deadline_ms.is_some())
        {
            self.home(navigation, true, now);
            return;
        }
        if (changed || dist(b.position, self.target) <= 6.)
            && !self
                .plan(navigation, true)
                .is_ok_and(|q| q["permitted"] == true)
        {
            self.home(navigation, false, now);
        }
    }
}
