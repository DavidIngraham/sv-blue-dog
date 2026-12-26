//! The chart is a controller input. Independent continuous rectangles
//! provide physical contact and scoring for BD01. BD02 uses a separate lookup
//! on the same surveyed source at the true position and stage. That exercise
//! can detect trajectory mistakes but does not independently validate the ENC.
use super::*;
use base64::{engine::general_purpose::STANDARD, Engine};
use geography::{Chart, Level, Navigator, Policy};
use region::{Approval, Cache, Error, Header, Passage, ReadAt, Search, Slice, Voyage};
use std::{cell::RefCell, sync::Arc};

/// Host storage is immutable and shared across the batch. The embedded reader
/// uses the same ReadAt contract without requiring an in-memory copy.
struct Mounted {
    image: Vec<u8>,
    header: Header,
}
impl ReadAt for Mounted {
    fn bytes(&self) -> u32 {
        Slice(&self.image).bytes()
    }
    fn read(&self, at: u32, to: &mut [u8]) -> Result<(), Error> {
        Slice(&self.image).read(at, to)
    }
}
impl Batch {
    pub(super) fn mount(&mut self) -> Result<(), &'static str> {
        // Bind static loaded geometry before either BD01 or BD02 creates a
        // first passage. Repeatable on a prepared batch, preserves larger
        // caller margins, and leaves historical uninstalled controls alone.
        for job in &mut self.jobs {
            if let (Some(r), Some(load)) = (
                &mut job.reach,
                job.sea.as_ref().and_then(|s| s.installed.as_ref()),
            ) {
                if !r.policy.valid()
                    || r.policy.draft + 0.0001
                        < (self.config.depth + self.config.span.max(self.config.rudder_span)) as f32
                {
                    return Err("Invalid unbound vessel margins");
                }
                let watts = job.integrated.as_ref().map_or(0., |p| p.payload_w as f32);
                r.policy.draft = r.policy.draft.max(load.draft_floor() as f32);
                r.policy.watts = r.policy.watts.max(underbody::PLATFORM_W + watts);
            }
        }
        let mut mounted = None;
        for trial in self.jobs.iter_mut().filter_map(|j| j.sea.as_mut()) {
            if trial.installed.is_some() {
                if !trial.attempt_j.is_finite() || trial.attempt_j <= 0. {
                    return Err("Missing W1G attempt cost");
                }
                trial.attempt_j = trial.attempt_j.max(head_schedule::REPLY_J);
            }
        }
        for r in self
            .jobs
            .iter_mut()
            .filter_map(|j| j.reach.as_mut())
            .filter(|r| r.region.is_some())
        {
            if mounted.is_none() {
                let image = STANDARD
                    .decode(
                        self.regional
                            .take()
                            .ok_or("BD02 regional package missing")?,
                    )
                    .map_err(|_| "invalid BD02 encoding")?;
                let pin = Approval {
                    sha256: columbia::SHA256,
                    crc32: columbia::CRC32,
                    revision: columbia::REVISION,
                };
                let header = Header::open(&Slice(&image), pin)
                    .map_err(|_| "BD02 package failed approval")?;
                mounted = Some(Arc::new(Mounted { image, header }));
            }
            r.mount = mounted.clone();
        }
        Ok(())
    }
}

pub struct Trip {
    track: RefCell<Passage>,
    score: Cache,
    rejected: Option<Error>,
}

/// Physical scoring only. The independent navigation decision never reads
/// this function. Preserve the historic four-metre mark for non-home legs.
pub(super) fn score_finish(home: bool, range: f64) -> &'static str {
    if range.is_finite() && range >= 0. && range <= if home { 3. } else { 4. } {
        "finish"
    } else {
        "false_finish"
    }
}

#[test]
fn home_scoring_does_not_borrow_the_mark_tolerance() {
    assert_eq!(score_finish(true, 3.), "finish");
    assert_eq!(score_finish(true, 3.000_001), "false_finish");
    assert_eq!(score_finish(true, 4.), "false_finish");
    assert_eq!(score_finish(false, 4.), "finish");
    assert_eq!(score_finish(false, 4.000_001), "false_finish");
    assert_eq!(score_finish(true, f64::NAN), "false_finish");
}

impl Trip {
    /// Release every waypoint while keeping the installed chart available
    /// to evaluate physical clearance as the unpowered boat drifts.
    pub(super) fn cancel(&mut self) {
        let v = self.track.get_mut();
        *v = Passage::new(v.header(), v.mission);
    }
    pub(super) fn home(&self) -> bool {
        self.track.borrow().mission.target == [0., 0.]
    }
    pub(super) fn active_leg(&self) -> Option<([f32; 2], [f32; 2])> {
        let path = self.track.borrow();
        (path.next > 0 && path.next < path.path().len()).then(|| path.active())
    }
    pub fn summary(&self, route: bool) -> Value {
        let v = self.track.borrow();
        let mut result = json!({"header":v.header(),"activity":v.cache.stats,"next":v.next,"metres":v.metres,
            "minimum_cm":v.minimum_cm,"rejection":self.rejected.map(|e|format!("{:?}",e)),
            "search_bytes":std::mem::size_of::<Search>(),"voyage_bytes":std::mem::size_of::<Passage>()});
        if route {
            result["route"] = json!(v.path())
        }
        result
    }
    /// True physical metrics projected onto the active segment, independent
    /// of the estimator and preserving cumulative sample-cell numbering.
    pub fn measure(&self, p: V) -> (f64, f64, f64, f64) {
        let v = self.track.borrow();
        let [x, y] = v.mission.target;
        let dist = (x as f64 - p.x).hypot(y as f64 - p.y);
        if v.path().is_empty() {
            return (0., 0., dist, dist.max(1.));
        }
        let (a, b) = v.active();
        let heading = ((b[1] - a[1]) as f64).atan2((b[0] - a[0]) as f64);
        let (s, c) = heading.sin_cos();
        let (u, w) = (p.x - a[0] as f64, p.y - a[1] as f64);
        let done = v.path()[..v.next]
            .windows(2)
            .map(|d| (d[1][0] - d[0][0]).hypot(d[1][1] - d[0][1]) as f64)
            .sum::<f64>();
        (done + u * c + w * s, w * c - u * s, dist, v.metres as f64)
    }
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Trial {
    pub enabled: bool,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub region: Option<Voyage>,
    #[serde(skip)]
    mount: Option<Arc<Mounted>>,
    pub package: Vec<u8>,
    pub checksum: u32,
    pub policy: Policy,
    pub levels: Vec<(u64, Level)>,
    pub truth: Vec<[f64; 6]>, // xmin,ymin,xmax,ymax,depth m,kind (0 water,2 land,3 vegetation,4 restricted)
    pub actual_stage: f64,
    pub actual_fall: f64,
}
impl Trial {
    pub fn prepare(&self) -> Option<Box<Trip>> {
        let voyage = self.region?;
        let src = self.mount.as_deref()?;
        let mut v = Passage::new(src.header, voyage);
        let mut n = Navigator::default();
        self.receive(&mut n, 0);
        let rejected = match n.floor(self.policy, 0) {
            Some(stage) => v
                .plan(src, &mut Box::new(Search::EMPTY), self.policy, stage)
                .err(),
            None => Some(Error::MissingLevel),
        };
        Some(Box::new(Trip {
            track: RefCell::new(v),
            score: Cache::new(src.header),
            rejected,
        }))
    }
    pub fn chart<'a>(&'a self, trip: Option<&'a Trip>) -> Option<Chart<'a>> {
        if self.region.is_some() {
            Chart::regional(self.mount.as_deref()?, &trip?.track, self.policy)
        } else {
            Chart::open(&self.package, self.checksum, self.policy)
        }
    }
    pub fn validate(&self, c: &Config) -> Result<(), &'static str> {
        let valid = if let Some(v) = self.region {
            self.enabled
                && self.checksum == columbia::CRC32
                && v.revision == columbia::REVISION
                && self.package.is_empty()
                && self.truth.is_empty()
                && self
                    .mount
                    .as_deref()
                    .is_some_and(|m| m.header.check_policy(self.policy).is_ok())
                && v.origin
                    .iter()
                    .chain(v.target.iter())
                    .all(|x| x.is_finite())
                && v.target[0].hypot(v.target[1]) >= 5.
        } else {
            self.chart(None).is_some()
        };
        if !valid
            || self.policy.draft + 0.0001 < (c.depth + c.span.max(c.rudder_span)) as f32
            || self.policy.radius < c.length as f32 / 2.
            || self.truth.iter().any(|x| x[0] >= x[2] || x[1] >= x[3])
        {
            return Err("invalid reach package or vessel envelope");
        }
        Ok(())
    }
    pub fn receive(&self, n: &mut Navigator, ms: u64) {
        for &(arrival, level) in &self.levels {
            // A future-dated report is invalid at delivery. It cannot become
            // a valid observation simply by waiting in the replay buffer.
            if arrival <= ms && level.observed <= self.policy.start.saturating_add(arrival / 1000) {
                n.receive(
                    self.policy,
                    level,
                    self.policy.start.saturating_add(ms / 1000),
                );
            }
        }
    }
    pub fn report(&self, n: &Navigator, a: &Actual) -> Value {
        let mut v = json!(n.log);
        v["truth"] = json!(a);
        v["checksum"] = json!(self.checksum);
        v["enabled"] = json!(self.enabled);
        v["reach"] = json!(self.policy.reach);
        v["reference"] = json!(self.policy.reference);
        v["radius_m"] = json!(self.policy.radius);
        v["required_m"] = json!(self.policy.clearance);
        v["draft_m"] = json!(self.policy.draft);
        v["motion_m"] = json!(self.policy.motion);
        v["survey_uncertainty_m"] = json!(self.policy.uncertainty);
        v["budget_w"] = json!(self.policy.watts);
        v
    }
}
/// Screen the requested leg using only the current observations, before release.
#[cfg(not(target_arch = "wasm32"))]
pub fn release(j: &Job, c: &Config) -> Value {
    release_with_deadline(j, c, true)
}

pub(super) fn release_with_deadline(j: &Job, c: &Config, deadline: bool) -> Value {
    if !j.matching_tail() {
        return json!({"permitted":false,"reason":"Inconsistent sealed tail or payload"});
    }
    if j.scenario.stress() || j.sea.as_ref().is_some_and(|s| s.storm.is_some()) {
        return json!({"permitted":false,"reason":"stress only"});
    }
    let Some(r) = j
        .reach
        .as_ref()
        .filter(|r| r.enabled && r.validate(c).is_ok())
    else {
        return json!({"permitted":false});
    };
    let trip = r.prepare();
    let mut n = Navigator::default();
    if !deadline {
        n.without_mission_deadline();
    }
    r.receive(&mut n, 0);
    let w = j.scenario.wind;
    let b = Belief {
        wind_from: (-w.y).atan2(-w.x) as f32,
        wh: c.initial as f32,
        ..Default::default()
    };
    let ok = n
        .guard(
            &r.chart(trip.as_deref()).unwrap(),
            &b,
            0,
            j.scenario.end as f32,
            c.reserve as f32,
            false,
            &mut Output::default(),
        )
        .is_ok();
    let mut report = json!({"permitted":ok,"decision":n.log,"checksum":r.checksum,
        "draft_m":r.policy.draft,"budget_w":r.policy.watts});
    if let Some(t) = trip {
        report["regional"] = t.summary(false);
        report["route"] = json!(t.track.borrow().path());
    }
    report
}
/// Re-screen the current estimate, level history, remaining mission time
/// and protected energy on both preview and acknowledgement. No physical
/// integrator, estimator, guard, timebase or mission origin is reinitialized.
impl Simulation {
    /// Test the requested course including a future dwell allowance. A
    /// containment leg must stay inside the disk, including intermediate
    /// BD02 waypoints. The return prefix may legitimately leave the disk.
    pub(super) fn plan_order(
        &mut self,
        target: [f32; 2],
        commit: bool,
        dwell_s: f32,
        zone: Option<([f32; 2], f32)>,
        order: Option<RouteOrder>,
    ) -> Result<Value, &'static str> {
        let now = self.elapsed;
        if self.ctrl.record.abort != Fault::None
            || self.ctrl.record.lost
            || self.ctrl.record.finished
            || !self.ctrl.inputs.all(now)
        {
            return Err("BD02 objective unavailable in current authority or sensor state");
        }
        let r = self
            .job
            .reach
            .as_deref()
            .filter(|r| r.enabled)
            .ok_or("BD02 chart not enabled")?;
        let src = r.mount.as_deref().ok_or("BD02 image unavailable")?;
        let mut voyage = r.region.ok_or("A regional voyage is required")?;
        voyage.target = target;
        let b = self.ctrl.inputs.at(now);
        if !b.nav_valid || !b.wh.is_finite() {
            return Err("No valid vessel estimate");
        }
        let pos = [b.x, b.y];
        let mut n = self.navigator.clone();
        if let Some(order) = order {
            let deadline = order
                .deadline_ms
                .map(|deadline| deadline.saturating_sub((dwell_s * 1000.).ceil() as u64));
            n.set_mission_deadline(deadline);
        }
        let floor = n.floor(r.policy, now).ok_or("BD02 no usable level")?;
        let mut v = Passage::new(src.header, voyage);
        if let Err(reason) = v.redirect(src, &mut Box::new(Search::EMPTY), r.policy, floor, pos) {
            return Ok(json!({"permitted":false,"reason":format!("{reason:?}")}));
        }
        if let Some(([x, y], radius)) = zone {
            if v.path()[v.next..]
                .iter()
                .any(|p| (p[0] - x).hypot(p[1] - y) > radius)
            {
                return Ok(json!({"permitted":false,"reason":"Outside loiter area"}));
            }
        }
        let next = v.active().1;
        let mut out = Output {
            mode: Mode::Sail,
            heading: (next[1] - b.y).atan2(next[0] - b.x),
            ..Default::default()
        };
        let distance = (target[0] - b.x).hypot(target[1] - b.y);
        let track = RefCell::new(v);
        let mut policy = r.policy;
        if order.is_none() && dwell_s > 0. {
            policy.duration -= dwell_s;
            if policy.duration <= now as f32 / 1000. {
                return Ok(json!({"permitted":false,"reason":"Dwell exceeds remaining horizon"}));
            }
        }
        let hold_wh = if dwell_s > 0. {
            dwell_s * policy.watts / 3600. + policy.turn_wh
        } else {
            0.
        };
        let map = Chart::regional(src, &track, policy).ok_or("BD02 invalid chart")?;
        if n.guard(
            &map,
            &b,
            now,
            distance,
            self.ctrl.goal.reserve + hold_wh,
            false,
            &mut out,
        )
        .is_err()
        {
            return Ok(json!({"permitted":false,"reason":n.log.reason,"decision":n.log}));
        }
        let v = track.into_inner();
        let mut report = json!({"permitted":true,"decision":n.log,"target":target,"start":pos,"next":v.next,
           "route":&v.path()[v.next-1..],"home":if target==[0.;2]{Vec::new()}else{v.path().iter().rev().copied().collect::<Vec<_>>()},
           "elapsed_ms":now});
        if commit {
            // Scheduling is fallible. Swap only once every check has passed.
            let change = self.schedule(LocalOrder {
                helm: Helm::Route,
                route_distance_m: Some(distance),
                finish_mission: order.is_none_or(|order| order.finish_mission),
            })?;
            let Some(t) = self.trip.as_mut() else {
                unreachable!("mounted regional trial")
            };
            *t.track.get_mut() = v;
            t.rejected = None;
            if let Some(order) = order {
                n.set_mission_deadline(order.deadline_ms);
            }
            self.navigator = n;
            self.stats.min_dist = distance as f64;
            report["change"] = json!(change)
        }
        Ok(report)
    }
}

#[derive(Clone, Copy)]
pub(super) struct RouteOrder {
    pub deadline_ms: Option<u64>,
    pub finish_mission: bool,
}

impl loiter::NavigationPort for Simulation {
    fn observed(&self, center: [f32; 2], radius_m: f32) -> loiter::Observation {
        let now = self.io.now_ms();
        let belief = self.ctrl.inputs.at(now);
        let log = &self.navigator.log;
        loiter::Observation {
            now_ms: now,
            position: [belief.x, belief.y],
            wind_from: belief.wind_from,
            inside: self.ctrl.inside_disk(&belief, now, center, radius_m),
            fresh: belief.nav_valid && self.ctrl.inputs.all(now),
            inhibited: self.ctrl.record.abort != Fault::None
                || self.ctrl.record.lost
                || log.reason != 0,
            arrived_home: self.ctrl.record.finished && self.io.output.mode == Mode::Finish,
            wh: belief.wh,
            protected_wh: self.ctrl.goal.reserve + log.return_wh + log.outward_wh,
            planning_w: self.job.reach.as_ref().map_or(0., |r| r.policy.watts),
        }
    }

    fn route(
        &mut self,
        target: [f32; 2],
        commit: bool,
        dwell_s: f32,
        zone: Option<([f32; 2], f32)>,
        order: Option<RouteOrder>,
    ) -> Result<Value, &'static str> {
        self.plan_order(target, commit, dwell_s, zone, order)
    }

    fn request_recovery(&mut self) {
        self.stop_device();
        self.ctrl.inhibit(Fault::Domain);
    }
}
#[derive(Default, Serialize)]
pub struct Actual {
    pub ground: bool,
    vegetation: bool,
    #[serde(skip)]
    pub in_weeds: bool,
    restricted: bool,
    min_ukc_m: Option<f64>,
}
impl Actual {
    pub fn score(
        &mut self,
        r: &Trial,
        trip: Option<&mut Trip>,
        (a, b): (&State, &State),
        (c, load): (&Config, Option<&sea::Installed>),
        t: f64,
    ) {
        self.in_weeds = false;
        let d = c.length * 0.5;
        let mut depth = f64::INFINITY;
        if let Some(trip) = trip {
            let obs = trip.track.borrow();
            let q = obs.global([
                ((a.p.x + b.p.x) * 0.5) as f32,
                ((a.p.y + b.p.y) * 0.5) as f32,
            ]);
            let radius = (d + 0.5 * (a.p.x - b.p.x).abs().max((a.p.y - b.p.y).abs())) as f32;
            match trip.score.footprint(r.mount.as_deref().unwrap(), q, radius) {
                Ok(z @ 1..=65530) => depth = z as f64 * 0.01,
                Ok(65533) => self.restricted = true,
                Ok(65534) => {
                    self.vegetation = true;
                    self.in_weeds = true
                }
                _ => self.ground = true,
            }
        }
        for &[x, y, u, v, z, k] in &r.truth {
            if a.p.x.min(b.p.x) - d > u
                || a.p.x.max(b.p.x) + d < x
                || a.p.y.min(b.p.y) - d > v
                || a.p.y.max(b.p.y) + d < y
            {
                continue;
            }
            match k as i32 {
                2 => self.ground = true,
                3 => {
                    self.in_weeds = true;
                    self.vegetation = true
                }
                4 => self.restricted = true,
                _ => depth = depth.min(z),
            }
        }
        if depth.is_finite() {
            let immersed = load.map_or_else(
                || c.depth + c.span.max(c.rudder_span) - a.p.z.min(b.p.z) + c.cg.z,
                |p| p.actual_draft(a.q, a.p.z).max(p.actual_draft(b.q, b.p.z)),
            );
            let ukc = depth + r.actual_stage - r.actual_fall * t / 3600. - immersed;
            self.min_ukc_m = Some(self.min_ukc_m.unwrap_or(ukc).min(ukc));
            self.ground |= ukc <= 0.;
        }
    }
}
