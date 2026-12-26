//! Fixed memory reach planner. ENU metres, boot milliseconds, UTC seconds.
//! BD01 tiles are addressed in place. No allocation or simulator truth input.
use crate::{
    angle,
    region::{allowed, Passage, ReadAt},
    Belief, Fault, Mode, Output,
};
use core::cell::RefCell;
use libm::{atan2f, ceilf, cosf, floorf, hypotf, sinf};
type Point = [f32; 2];
pub const SIZE: usize = 64 * 48 * 2;
#[derive(Clone, Copy)]
#[cfg_attr(
    feature = "host",
    derive(serde::Serialize, serde::Deserialize),
    serde(deny_unknown_fields)
)]
pub struct Policy {
    pub reach: u32,
    pub reference: u32,
    pub start: u64,
    pub valid_to: u64,
    pub draft: f32,
    pub motion: f32,
    pub clearance: f32,
    pub radius: f32,
    pub uncertainty: f32,
    pub offline: Option<f32>,
    pub fall: f32,
    pub duration: f32,
    pub progress: f32,
    pub watts: f32,
    pub turn_wh: f32,
    pub flow: Point,
    /// Origin of the rotated reciprocal course in the installed ENU frame.
    pub home_from: Option<f32>,
}
#[derive(Clone, Copy)]
#[cfg_attr(
    feature = "host",
    derive(serde::Serialize, serde::Deserialize),
    serde(deny_unknown_fields)
)]
pub struct Level {
    pub reference: u32,
    pub reach: u32,
    pub observed: u64,
    pub expires: u64,
    pub stage: f32,
    pub error: f32,
}
#[derive(Default, Clone, Copy)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Journal {
    /// A terminal interlock leaves its last assessed basis intact across restart.
    pub inhibited_ms: Option<u64>,
    pub position_known: bool,
    pub level_known: bool,
    pub stage_m: f32,
    pub online: bool,
    pub level_age_s: Option<u64>,
    pub observed_stage_m: Option<f32>,
    pub level_error_m: Option<f32>,
    pub ukc_m: f32,
    /// First rejected route in this search, including reciprocal if applicable.
    pub rejected_path: Option<[Point; 4]>,
    pub rejected_reason: u8,
    /// Estimated position, inertial lead and proposed end of the steering check.
    pub projection: Option<[Point; 3]>,
    pub route: [Point; 4],
    pub return_route: [Point; 4],
    pub return_wh: f32,
    pub outward_wh: f32,
    pub vetoes: u32,
    pub rejected: u32,
    pub reason: u8,
    pub hazard: u8,
    pub plans: u32,
}
#[derive(Default, Clone)]
pub struct Navigator {
    pub log: Journal,
    level: Option<Level>,
    last: Option<u64>,
    next: usize,
    wind: f32,
    goal: f32,
    no_mission_deadline: bool,
    mission_deadline_ms: Option<u64>,
}
impl Policy {
    pub fn valid(self) -> bool {
        let p = self;
        !(![
            p.motion,
            p.clearance,
            p.draft,
            p.radius,
            p.uncertainty,
            p.progress,
            p.duration,
            p.watts,
            p.turn_wh,
        ]
        .iter()
        .all(|x| x.is_finite() && *x > 0.)
            || !(1.0..=8.).contains(&p.radius)
            || !p.flow.iter().all(|x| x.is_finite())
            || !p.fall.is_finite()
            || p.fall < 0.
            || p.offline.is_some_and(|x| !x.is_finite())
            || p.start >= p.valid_to)
    }
}
pub struct Chart<'a> {
    region: Option<(&'a dyn ReadAt, &'a RefCell<Passage>)>,
    data: &'a [u8],
    p: Policy,
}
impl<'a> Chart<'a> {
    /// Header: magic, reach, vertical reference, expiry, 48 contiguous 8x8 tiles, FNV-1a.
    /// The separately approved checksum binds the entire file to the mission.
    pub fn open(file: &'a [u8], expected: u32, p: Policy) -> Option<Self> {
        if file.len() != SIZE + 24
            || &file[..4] != b"BD01"
            || file[4..8] != p.reach.to_le_bytes()
            || file[8..12] != p.reference.to_le_bytes()
            || file[12..20] != p.valid_to.to_le_bytes()
            || file[20 + SIZE..] != expected.to_le_bytes()
            || file[..20 + SIZE]
                .iter()
                .fold(2166136261u32, |v, x| (v ^ *x as u32).wrapping_mul(16777619))
                != expected
            || !p.valid()
        {
            return None;
        }
        Some(Self {
            data: &file[20..20 + SIZE],
            region: None,
            p,
        })
    }
    /// Attach the admitted regional passage to the same actuator interlock.
    pub fn regional(src: &'a dyn ReadAt, passage: &'a RefCell<Passage>, p: Policy) -> Option<Self> {
        let v = passage.try_borrow().ok()?;
        v.header().check_policy(p).ok()?;
        Some(Self {
            region: Some((src, passage)),
            data: &[],
            p,
        })
    }
    pub(crate) fn leg(&self, b: &Belief) -> Option<(Point, Point, Point)> {
        let (src, passage) = self.region?;
        let mut v = passage.borrow_mut();
        v.update(src, b).ok()?;
        let (a, end) = v.active();
        Some((a, end, v.mission.target))
    }
    /// Leave room to complete an upwind tack before reaching a charted bank.
    /// Tighten only the approached side. Never expand the mission corridor.
    pub(crate) fn tack_corridor(&self, b: &Belief, width: f32, stage: f32) -> f32 {
        if b.wind_from.abs() > 1.15 || b.y.abs() < 3. {
            return width;
        }
        let edge = b.y.signum() * (width + self.p.radius);
        let world = |x: f32| {
            if let Some((_, v)) = self.region {
                let v = v.borrow();
                if !v.path().is_empty() {
                    let (a, d) = v.active();
                    let hd = atan2f(d[1] - a[1], d[0] - a[0]);
                    return [
                        a[0] + x * cosf(hd) - edge * sinf(hd),
                        a[1] + x * sinf(hd) + edge * cosf(hd),
                    ];
                }
            }
            [x, edge]
        };
        if self.sweep(world(b.x), world(b.x + 16.), stage) != 0 {
            width.min(7.)
        } else {
            width
        }
    }
    /// Minimum depth over a conservative square enclosing the footprint.
    fn check(&self, [x, y]: Point, stage: f32, extra: f32) -> (u8, f32) {
        let (x, y) = self.p.home_from.map_or((x, y), |e| (e - x, -y));
        let r = self.p.radius + extra;
        if let Some((src, passage)) = self.region {
            let mut v = passage.borrow_mut();
            let at = v.global([x, y]);
            let z = v.cache.footprint(src, at, r).unwrap_or_default();
            let ukc = z as f32 * 0.01 + stage - self.p.draft - self.p.motion - self.p.uncertainty;
            return match z {
                65535 => (2, -999.),
                65534 => (3, -999.),
                65533 => (4, -999.),
                1..=65530 => (if ukc < self.p.clearance { 5 } else { 0 }, ukc),
                _ => (1, -999.),
            };
        }
        if !x.is_finite()
            || !y.is_finite()
            || x - r < -32.
            || x + r >= 96.
            || y - r < -48.
            || y + r >= 48.
        {
            return (1, -999.);
        }
        let mut least = 65530u16;
        for j in floorf((y - r + 48.) / 2.) as usize..=floorf((y + r + 48.) / 2.) as usize {
            for i in floorf((x - r + 32.) / 2.) as usize..=floorf((x + r + 32.) / 2.) as usize {
                let k = 2 * ((j / 8 * 8 + i / 8) * 64 + j % 8 * 8 + i % 8);
                let v = u16::from_le_bytes([self.data[k], self.data[k + 1]]);
                if v == 0 || v >= 65531 {
                    return (
                        match v {
                            65535 => 2,
                            65534 => 3,
                            65533 => 4,
                            _ => 1,
                        },
                        -999.,
                    );
                }
                least = least.min(v);
            }
        }
        let ukc = least as f32 / 100. + stage - self.p.draft - self.p.motion - self.p.uncertainty;
        (if ukc < self.p.clearance { 5 } else { 0 }, ukc)
    }
    fn sweep(&self, a: Point, b: Point, stage: f32) -> u8 {
        let n = ceilf(hypotf(b[0] - a[0], b[1] - a[1])).max(1.);
        if !n.is_finite() || n > 180. {
            return 1;
        }
        for i in 0..=n as usize {
            let t = i as f32 / n;
            let h = self
                .check(
                    [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])],
                    stage,
                    0.51,
                )
                .0;
            if h != 0 {
                return h;
            }
        }
        0
    }
    fn plan(
        &self,
        a: Point,
        b: Point,
        stage: f32,
        wind: f32,
        log: &mut Journal,
    ) -> Option<([Point; 4], f32, f32)> {
        let mut best = None;
        let mut low = f32::INFINITY;
        let p = self.p;
        'routes: for y in [0., -12., 12., -16., 16., -24., 24., -32., 32., -40., 40.] {
            let dx = (b[0] - a[0]) / 3.;
            let path = [a, [a[0] + dx, y], [b[0] - dx, y], b];
            let mut sec = 0.;
            let mut turns = if y == 0. { 0. } else { 2. };
            for pair in path.windows(2) {
                let (u, v) = (pair[0], pair[1]);
                let h = self.sweep(u, v, stage);
                if h != 0 {
                    if log.rejected_path.is_none() {
                        log.rejected_path = Some(path);
                        log.rejected_reason = h;
                    }
                    log.hazard = h;
                    log.rejected += 1;
                    continue 'routes;
                }
                let (x, y) = (v[0] - u[0], v[1] - u[1]);
                let heading = atan2f(y, x);
                let beat = angle(heading - wind).abs() < 0.98;
                if beat {
                    turns += 1.;
                }
                let speed = p.progress * if beat { 0.55 } else { 1. }
                    + p.flow[0] * cosf(heading)
                    + p.flow[1] * sinf(heading);
                if speed <= 0. {
                    if log.rejected_path.is_none() {
                        log.rejected_path = Some(path);
                        log.rejected_reason = 12;
                    }
                    log.rejected += 1;
                    continue 'routes;
                }
                sec += hypotf(x, y) / speed;
            }
            let wh = sec * p.watts / 3600. + turns * p.turn_wh;
            // Keep the tack controller on course when there is no obstruction.
            if y == 0. && angle(wind).abs() <= 1.15 {
                return Some((path, wh, sec));
            }
            if wh < low {
                best = Some((path, wh, sec));
                low = wh
            }
        }
        best
    }
}
impl Navigator {
    /// Operate without a scheduled mission end. Chart validity and the
    /// configured water-level forecast window still apply.
    pub fn without_mission_deadline(&mut self) {
        self.set_mission_deadline(None);
    }

    /// Set the deadline from an onboard mission order, in the vessel's
    /// monotonic clock domain. Chart validity remains an independent bound.
    pub fn set_mission_deadline(&mut self, deadline_ms: Option<u64>) {
        self.no_mission_deadline = true;
        self.mission_deadline_ms = deadline_ms;
    }

    fn remaining(&self, p: Policy, now: u64) -> f32 {
        let elapsed = now as f32 / 1000.;
        let chart = p.valid_to.saturating_sub(p.start) as f32 - elapsed;
        if let Some(deadline) = self.mission_deadline_ms {
            chart.min(deadline as f32 / 1000. - elapsed)
        } else if self.no_mission_deadline {
            chart
        } else if p.start.saturating_add(ceilf(p.duration) as u64) > p.valid_to {
            0.
        } else {
            p.duration - elapsed
        }
    }

    /// Keep the evidence for an already latched decision. Before re-arming a
    /// new commissioning requires a new navigator and fresh package review.
    pub fn restart(&mut self, latched: bool) {
        let retained = self.log;
        let no_mission_deadline = self.no_mission_deadline;
        let mission_deadline_ms = self.mission_deadline_ms;
        *self = Self::default();
        self.no_mission_deadline = no_mission_deadline;
        self.mission_deadline_ms = mission_deadline_ms;
        if latched {
            self.log = retained;
        }
    }

    /// The same 2 s inertial lead and 6 s proposal interval as guard().
    /// A sweep is a diagnostic, never approval for unattended drifting.
    /// If fix or stage is unknown, don't invent a last-good clearance.
    pub(crate) fn inhibited(&mut self, map: &Chart, b: Option<&Belief>, now: u64) -> Fault {
        if self.log.inhibited_ms.is_some() {
            return Fault::Stale;
        }
        self.log.inhibited_ms = Some(now);
        let fault = self.drift_check(map, b, now);
        if fault != Fault::None {
            return fault;
        }
        self.log.reason = 14; // no reviewed drift-only leg after loss of sensing
        Fault::Stale
    }

    /// Assess passive drift during a deliberate stop or loss of guidance.
    /// No waypoint or active command is needed to monitor clearance.
    pub(crate) fn drift_check(&mut self, map: &Chart, b: Option<&Belief>, now: u64) -> Fault {
        let p = map.p;
        let utc = p.start.saturating_add(now / 1000);
        let floor = self.floor(p, now);
        let remaining = self.remaining(p, now);
        let log = &mut self.log;
        log.online = self.level.is_some_and(|l| utc < l.expires);
        log.level_age_s = self.level.map(|l| utc.saturating_sub(l.observed));
        log.observed_stage_m = self.level.map(|l| l.stage);
        log.level_error_m = self.level.map(|l| l.error);
        log.level_known = floor.is_some();
        log.position_known = b.is_some();
        log.projection = None;
        log.ukc_m = -999.;
        if let Some(stage) = floor {
            log.stage_m = stage;
        }
        if remaining <= 0. {
            log.reason = 6;
            return Fault::Domain;
        }
        let Some(stage) = floor else {
            log.reason = 7;
            return Fault::Domain;
        };
        let Some(b) = b else {
            log.reason = 13; // location unknown
            return Fault::Stale;
        };
        let pos = [b.x, b.y];
        let lead = [b.x + 2. * b.vx, b.y + 2. * b.vy];
        let dest = [lead[0] + 6. * b.vx, lead[1] + 6. * b.vy];
        log.projection = Some([pos, lead, dest]);
        let (here, ukc) = map.check(pos, stage, 0.);
        log.ukc_m = ukc;
        let hazard = if here != 0 {
            here
        } else {
            let h = map.sweep(pos, lead, stage);
            if h != 0 {
                h
            } else {
                map.sweep(lead, dest, stage)
            }
        };
        log.hazard = hazard;
        if hazard != 0 {
            log.reason = hazard;
            return Fault::Domain;
        }
        Fault::None
    }
    /// Reject future, expired, mismatched and replayed reports without replacing a good one.
    pub fn receive(&mut self, p: Policy, l: Level, utc: u64) -> bool {
        if l.reference != p.reference
            || l.reach != p.reach
            || l.observed > utc
            || l.expires > p.valid_to
            || l.expires <= utc
            || !l.stage.is_finite()
            || !l.error.is_finite()
            || l.error < 0.
            || self.level.is_some_and(|x| x.observed >= l.observed)
        {
            return false;
        }
        self.level = Some(l);
        self.last = None;
        true
    }
    /// Conservative floor over the mission horizon from usable telemetry
    /// or the configured disconnected bound. Never infer a stage from terrain.
    pub fn floor(&self, p: Policy, now: u64) -> Option<f32> {
        let utc = p.start.saturating_add(now / 1000);
        let live = self.level.filter(|x| utc < x.expires);
        Some(if let Some(l) = live {
            l.stage
                - l.error
                - p.fall
                    * (p.duration
                        + if self.no_mission_deadline {
                            now as f32 / 1000.
                        } else {
                            0.
                        }
                        + if p.start >= l.observed {
                            (p.start - l.observed) as f32
                        } else {
                            -((l.observed - p.start) as f32)
                        })
                    / 3600.
        } else {
            p.offline?
        })
    }
    /// Screen the controller proposal before dispatch. Caller latches errors.
    pub fn guard(
        &mut self,
        map: &Chart,
        b: &Belief,
        now: u64,
        end: f32,
        reserve: f32,
        manual: bool,
        out: &mut Output,
    ) -> Result<(), Fault> {
        let p = map.p;
        let utc = p.start.saturating_add(now / 1000);
        let pos = [b.x, b.y];
        let goal = [end, 0.];
        let predicted = self.floor(p, now);
        let remaining = self.remaining(p, now);
        let log = &mut self.log;
        let was_online = log.online;
        let live = self.level.filter(|x| utc < x.expires);
        log.online = live.is_some();
        log.level_age_s = self.level.map(|l| utc.saturating_sub(l.observed));
        log.observed_stage_m = self.level.map(|l| l.stage);
        log.level_error_m = self.level.map(|l| l.error);
        if remaining <= 0. {
            log.reason = 6;
            return Err(Fault::Domain);
        }
        let Some(stage) = predicted else {
            log.reason = 7;
            return Err(Fault::Domain);
        };
        let changed = self.last.is_some() && stage != log.stage_m;
        log.position_known = true;
        log.level_known = true;
        log.stage_m = stage;
        let (h, ukc) = map.check(pos, stage, 0.);
        log.ukc_m = ukc;
        if h != 0 {
            log.reason = h;
            return Err(Fault::Domain);
        }
        if let Some((src, passage)) = map.region {
            let mut v = passage.borrow_mut();
            if v.update(src, b).is_err() {
                log.reason = 8;
                return Err(Fault::Domain);
            }
            let path = v.path();
            log.route = core::array::from_fn(|k| {
                if k == 0 {
                    pos
                } else {
                    path[(v.next + k - 1).min(path.len() - 1)]
                }
            });
            log.return_route = core::array::from_fn(|k| path[(path.len() - 1).saturating_sub(k)]);
            if !allowed(v.minimum_cm, p, stage) {
                log.reason = 5;
                return Err(Fault::Domain);
            }
            log.plans = log.plans.saturating_add(1);
            let Some((duration, outward, back)) = v.cost(p, pos, b.wind_from) else {
                log.reason = 12;
                return Err(Fault::Domain);
            };
            log.return_wh = back;
            log.outward_wh = outward;
            if duration > remaining {
                log.reason = 9;
                return Err(Fault::Domain);
            }
            // The live leg may have drifted from its original preflight line.
            let target = log.route[1];
            drop(v);
            let hazard = map.sweep(pos, target, stage);
            if hazard != 0 {
                log.reason = hazard;
                return Err(Fault::Domain);
            }
        } else if self.last.is_none_or(|at| now.saturating_sub(at) >= 15000)
            || changed
            || was_online != log.online
            || self.goal != end
            || angle(b.wind_from - self.wind).abs() > 0.45
        {
            log.plans += 1;
            log.hazard = 0;
            log.rejected_path = None;
            log.rejected_reason = 0;
            let outward = map.plan(pos, goal, stage, b.wind_from, log);
            let back = if p.home_from.is_some() {
                Some(([goal; 4], 0., 0.))
            } else {
                map.plan(goal, [0., 0.], stage, b.wind_from, log)
            };
            let (Some((path, wh, t)), Some((ret, rwh, rt))) = (outward, back) else {
                log.reason = 8;
                return Err(Fault::Domain);
            };
            log.route = path;
            log.return_route = ret;
            log.return_wh = rwh;
            log.outward_wh = wh;
            if t + rt > remaining {
                log.reason = 9;
                return Err(Fault::Domain);
            }
            self.wind = b.wind_from;
            self.goal = end;
            self.last = Some(now);
            self.next = 1;
        }
        if !b.wh.is_finite() || b.wh <= reserve + log.return_wh + log.outward_wh {
            log.reason = 10;
            return Err(Fault::Reserve);
        }
        let free = !manual && out.mode == Mode::Sail;
        if map.region.is_none() {
            while self.next < 3 && b.x >= log.route[self.next][0] - 2. {
                self.next += 1
            }
            let target = log.route[self.next];
            let desired = atan2f(target[1] - b.y, target[0] - b.x);
            if free
                && b.wind_from.abs() > 1.15
                && log.route[1][1] != 0.
                && angle(desired - b.wind_from).abs() > 0.90
            {
                out.heading = desired
            }
        }
        // Check momentum separately from the proposed track, including drift.
        let lead = [b.x + 2. * b.vx, b.y + 2. * b.vy];
        log.projection = Some([pos, lead, lead]);
        let h = map.sweep(pos, lead, stage);
        if h != 0 {
            log.reason = h;
            return Err(Fault::Domain);
        }
        for delta in [0., 0.45, -0.45, 0.9, -0.9, 1.35, -1.35] {
            let hd = if delta == 0. {
                out.heading
            } else {
                angle(out.heading + delta)
            };
            if delta != 0. && (!free || angle(hd - b.wind_from).abs() < 0.90) {
                continue;
            }
            let reach = 6. * hypotf(b.vx, b.vy).max(p.progress);
            let dest = [
                lead[0] + reach * cosf(hd) + 6. * p.flow[0],
                lead[1] + reach * sinf(hd) + 6. * p.flow[1],
            ];
            log.projection = Some([pos, lead, dest]);
            let h = map.sweep(lead, dest, stage);
            if h == 0 {
                out.heading = hd;
                return Ok(());
            }
            log.hazard = h;
            log.vetoes += 1;
        }
        log.reason = 11;
        Err(Fault::Domain)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn fixture() -> (Policy, [u8; SIZE + 24], u32) {
        let p = Policy {
            reach: 1,
            reference: 2,
            start: 1000,
            valid_to: 3000,
            draft: 0.5,
            motion: 0.125,
            clearance: 0.25,
            radius: 2.,
            uncertainty: 0.125,
            offline: Some(0.),
            fall: 0.,
            duration: 900.,
            progress: 0.5,
            watts: 6.,
            turn_wh: 0.01,
            flow: [0., 0.],
            home_from: None,
        };
        let mut data = [0; SIZE + 24];
        data[..4].copy_from_slice(b"BD01");
        data[4..8].copy_from_slice(&p.reach.to_le_bytes());
        data[8..12].copy_from_slice(&p.reference.to_le_bytes());
        data[12..20].copy_from_slice(&p.valid_to.to_le_bytes());
        for cell in data[20..20 + SIZE].chunks_mut(2) {
            cell[0] = 100;
        }
        let sum = data[..20 + SIZE]
            .iter()
            .fold(2166136261u32, |v, x| (v ^ *x as u32).wrapping_mul(16777619));
        data[20 + SIZE..].copy_from_slice(&sum.to_le_bytes());
        (p, data, sum)
    }
    #[test]
    fn package_and_footprint() {
        let (p, mut d, s) = fixture();
        let m = Chart::open(&d, s, p).unwrap();
        assert_eq!(m.check([0., 0.], 0., 0.), (0, 0.25));
        assert_eq!(m.check([0., 0.], -0.001, 0.).0, 5);
        assert_eq!(m.check([95., 0.], 0., 0.).0, 1);
        assert!(Chart::open(&d[..SIZE], s, p).is_none());
        assert!(Chart::open(&d, s, Policy { reach: 2, ..p }).is_none());
        d[40] ^= 1;
        assert!(Chart::open(&d, s, p).is_none());
    }

    #[test]
    fn adjusted_shoe_depth_and_stage_withdraw_an_unsafe_route() {
        let (mut p, d, checksum) = fixture();
        // The sounded cell is exactly 1 m. At 7 cm stage error the old
        // point estimate just passed. Motion and survey errors are additive.
        p.motion = 0.18;
        p.uncertainty = 0.10;
        p.clearance = 0.20;
        p.draft = 0.444005;
        let mut n = Navigator::default();
        assert!(n.receive(
            p,
            Level {
                reference: p.reference,
                reach: p.reach,
                observed: p.start,
                expires: p.start + 2,
                stage: 0.,
                error: 0.07
            },
            p.start
        ));
        let floor = n.floor(p, 0).unwrap();
        let legacy = Chart::open(&d, checksum, p).unwrap();
        assert_eq!(legacy.check([0., 0.], floor, 0.).0, 0);
        for depth in [0.462821, 0.459079] {
            p.draft = depth;
            let corrected = Chart::open(&d, checksum, p).unwrap();
            assert_eq!(corrected.check([0., 0.], 0., 0.).0, 0);
            assert_eq!(corrected.check([0., 0.], floor, 0.).0, 5);
            assert_eq!(corrected.sweep([0., 0.], [4., 0.], floor), 5);
        }
    }

    #[test]
    fn stale_motion_is_not_a_steering_proposal() {
        let (mut p, d, checksum) = fixture();
        let mut n = Navigator::default();
        let map = Chart::open(&d, checksum, p).unwrap();
        let mut b = Belief {
            vx: 0.5,
            ..Default::default()
        };
        assert_eq!(n.inhibited(&map, Some(&b), 200), Fault::Stale);
        assert_eq!(n.log.reason, 14); // no approved passive maneuver
        assert_eq!(n.log.projection, Some([[0., 0.], [1., 0.], [4., 0.]]));
        n.restart(true);
        assert_eq!(n.log.inhibited_ms, Some(200));
        assert_eq!(n.log.reason, 14);
        n.restart(false);
        assert_eq!(n.log.inhibited_ms, None);
        assert_eq!(n.inhibited(&map, None, 300), Fault::Stale);
        assert!(!n.log.position_known);
        assert!(n.log.projection.is_none());
        assert_eq!(n.log.reason, 13);
        n.restart(false);
        b.x = 91.;
        assert_eq!(n.inhibited(&map, Some(&b), 400), Fault::Domain);
        assert_eq!(n.log.hazard, 1); // future sweep leaves package
        n.restart(false);
        p.offline = None;
        let map = Chart::open(&d, checksum, p).unwrap();
        assert_eq!(n.inhibited(&map, Some(&b), 500), Fault::Domain);
        assert!(!n.log.level_known);
        assert_eq!(n.log.reason, 7);
        assert_eq!(n.log.ukc_m, -999.);
    }
    #[test]
    fn charted_bank_advances_the_approaching_tack_only() {
        let (p, mut data, _) = fixture();
        let cells = &mut data[20..20 + SIZE];
        // Tile (3,4), local (7,0) at ENU (30,16).
        let offset = 2 * ((4 * 8 + 3) * 64 + 7);
        cells[offset..offset + 2].copy_from_slice(&65535_u16.to_le_bytes());
        let map = Chart {
            data: cells,
            p,
            region: None,
        };
        let mut b = Belief {
            x: 25.,
            y: 5.,
            wind_from: 0.,
            ..Default::default()
        };
        assert_eq!(map.tack_corridor(&b, 12., 0.), 7.);
        b.y = -5.;
        assert_eq!(map.tack_corridor(&b, 12., 0.), 12.);
        b.y = 5.;
        b.wind_from = 1.57;
        assert_eq!(map.tack_corridor(&b, 12., 0.), 12.);
    }
    #[test]
    fn observations_and_expiry() {
        let (mut p, d, s) = fixture();
        p.offline = None;
        let mut n = Navigator::default();
        let l = Level {
            reach: 1,
            reference: 2,
            observed: 1000,
            expires: 1010,
            stage: 0.1,
            error: 0.1,
        };
        assert!(!n.receive(p, Level { reference: 3, ..l }, 1000));
        assert!(!n.receive(p, l, 999));
        assert!(n.receive(p, l, 1000));
        assert!(!n.receive(p, l, 1001));
        assert!(!n.receive(p, Level { observed: 999, ..l }, 1001));
        let m = Chart::open(&d, s, p).unwrap();
        let b = Belief {
            wh: 10.,
            wind_from: 1.57,
            ..Default::default()
        };
        let mut out = Output::default();
        assert!(n.guard(&m, &b, 0, 55., 1., false, &mut out).is_ok());
        assert_eq!(
            n.guard(&m, &b, 10000, 55., 1., false, &mut out),
            Err(Fault::Domain)
        );
        assert_eq!(n.log.reason, 7);
    }
    #[test]
    fn unscheduled_navigation_keeps_chart_expiry_and_return_reserve() {
        let (p, d, s) = fixture();
        let map = Chart::open(&d, s, p).unwrap();
        let mut belief = Belief {
            wh: 10.,
            wind_from: 1.57,
            ..Default::default()
        };
        let now = 901_000;
        let mut out = Output::default();
        let mut nav = Navigator::default();
        assert_eq!(
            nav.guard(&map, &belief, now, 55., 1., false, &mut out),
            Err(Fault::Domain)
        );
        assert_eq!(nav.log.reason, 6);
        nav.without_mission_deadline();
        nav.restart(false);
        nav.guard(&map, &belief, now, 55., 1., false, &mut out)
            .unwrap();
        belief.wh = 1.;
        assert_eq!(
            nav.guard(&map, &belief, now + 100, 55., 1., false, &mut out),
            Err(Fault::Reserve)
        );
        belief.wh = 10.;
        assert_eq!(
            nav.guard(&map, &belief, 2_000_000, 55., 1., false, &mut out),
            Err(Fault::Domain)
        );
        assert_eq!(nav.log.reason, 6);
    }
    #[test]
    fn reserve_and_manual_veto() {
        let (p, d, s) = fixture();
        let m = Chart::open(&d, s, p).unwrap();
        let mut n = Navigator::default();
        let mut b = Belief {
            wh: 10.,
            wind_from: 1.57,
            ..Default::default()
        };
        let mut out = Output::default();
        n.guard(&m, &b, 0, 55., 1., false, &mut out).unwrap();
        b.wh = 1. + n.log.return_wh + n.log.outward_wh;
        assert_eq!(
            n.guard(&m, &b, 100, 55., 1., false, &mut out),
            Err(Fault::Reserve)
        );
        b.wh = 10.;
        b.x = 93.;
        assert_eq!(
            n.guard(&m, &b, 200, 55., 1., true, &mut out),
            Err(Fault::Domain)
        );
        let m = Chart::open(
            &d,
            s,
            Policy {
                flow: [1., 0.],
                ..p
            },
        )
        .unwrap();
        assert_eq!(
            Navigator::default().guard(
                &m,
                &Belief {
                    wh: 10.,
                    ..Default::default()
                },
                0,
                55.,
                1.,
                false,
                &mut out
            ),
            Err(Fault::Domain)
        );
    }
}
