//! Fixed memory reach planner. ENU metres, boot milliseconds, UTC seconds.
//! BD01 tiles are addressed in place. No allocation or simulator truth input.
use crate::{angle, Belief, Fault, Mode, Output};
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
#[derive(Default)]
pub struct Navigator {
    pub log: Journal,
    level: Option<Level>,
    last: Option<u64>,
    next: usize,
    wind: f32,
    goal: f32,
}
pub struct Chart<'a> {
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
            || ![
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
            || p.start >= p.valid_to
        {
            return None;
        }
        Some(Self {
            data: &file[20..20 + SIZE],
            p,
        })
    }
    /// Leave room to complete an upwind tack before reaching a charted bank.
    /// Tighten only the approached side. Never expand the mission corridor.
    pub(crate) fn tack_corridor(&self, b: &Belief, width: f32, stage: f32) -> f32 {
        if b.wind_from.abs() > 1.15 || b.y.abs() < 3. {
            return width;
        }
        let edge = b.y.signum() * (width + self.p.radius);
        if self.sweep([b.x, edge], [b.x + 16., edge], stage) != 0 {
            width.min(7.)
        } else {
            width
        }
    }
    /// Minimum depth over a conservative square enclosing the footprint.
    fn check(&self, [x, y]: Point, stage: f32, extra: f32) -> (u8, f32) {
        let (x, y) = self.p.home_from.map_or((x, y), |e| (e - x, -y));
        let r = self.p.radius + extra;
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
        let log = &mut self.log;
        let was_online = log.online;
        let live = self.level.filter(|x| utc < x.expires);
        log.online = live.is_some();
        log.level_age_s = self.level.map(|l| utc.saturating_sub(l.observed));
        log.observed_stage_m = self.level.map(|l| l.stage);
        log.level_error_m = self.level.map(|l| l.error);
        let remaining = p.duration - now as f32 / 1000.;
        if remaining <= 0. || p.start.saturating_add(ceilf(p.duration) as u64) > p.valid_to {
            log.reason = 6;
            return Err(Fault::Domain);
        }
        let stage = if let Some(l) = live {
            l.stage
                - l.error
                - p.fall
                    * (p.duration
                        + if p.start >= l.observed {
                            (p.start - l.observed) as f32
                        } else {
                            -((l.observed - p.start) as f32)
                        })
                    / 3600.
        } else if let Some(v) = p.offline {
            v
        } else {
            log.reason = 7;
            return Err(Fault::Domain);
        };
        let changed = self.last.is_some() && stage != log.stage_m;
        log.stage_m = stage;
        let (h, ukc) = map.check(pos, stage, 0.);
        log.ukc_m = ukc;
        if h != 0 {
            log.reason = h;
            return Err(Fault::Domain);
        }
        if self.last.is_none_or(|at| now.saturating_sub(at) >= 15000)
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
        while self.next < 3 && b.x >= log.route[self.next][0] - 2. {
            self.next += 1
        }
        let target = log.route[self.next];
        let desired = atan2f(target[1] - b.y, target[0] - b.x);
        let free = !manual && out.mode == Mode::Sail;
        if free
            && b.wind_from.abs() > 1.15
            && log.route[1][1] != 0.
            && angle(desired - b.wind_from).abs() > 0.90
        {
            out.heading = desired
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
    fn charted_bank_advances_the_approaching_tack_only() {
        let (p, mut data, _) = fixture();
        let cells = &mut data[20..20 + SIZE];
        // Tile (3,4), local (7,0) at ENU (30,16).
        let offset = 2 * ((4 * 8 + 3) * 64 + 7);
        cells[offset..offset + 2].copy_from_slice(&65535_u16.to_le_bytes());
        let map = Chart { data: cells, p };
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
