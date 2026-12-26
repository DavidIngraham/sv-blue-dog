//! Bounded two-leg contact prediction for the eastbound research transect.
//! World axes east/north, m, m/s, radians, boot ms. No traffic IDs or map truth.
use crate::{
    angle,
    guidance::{self, Intent},
    tracker::{self, Bank, HORIZON},
    unit, Belief, ContactEstimate, ContactTelemetry, Packet, Receiver, TRACKS,
};
use libm::hypotf;

#[derive(Default, Copy, Clone)]
struct Track {
    x: f32,
    y: f32,
    u: f32,
    v: f32,
    seen: u64,
    hits: u8,
    id: u32,
    capture: u64,
    sigma: f32,
    speed_sigma: f32,
    existence: Option<f32>,
}
impl Track {
    fn at(self, now: u64) -> Self {
        let dt = (now - self.seen) as f32 * 0.001;
        Self {
            x: self.x + self.u * dt,
            y: self.y + self.v * dt,
            ..self
        }
    }
    fn threat(self, b: &Belief) -> Option<f32> {
        let (x, y, u, v) = (self.x - b.x, self.y - b.y, self.u - b.vx, self.v - b.vy);
        let closing = -(x * u + y * v);
        let t = (closing / (u * u + v * v).max(0.001)).clamp(0., HORIZON as f32);
        // Always preserve the 28 s nominal risk trigger. A covariance
        // envelope may also trigger within the remaining coast interval.
        // Beyond expiry we have a motion hypothesis, no confidence claim.
        let supported = t.min(self.support());
        ((hypotf(x + u * t, y + v * t) < 8.
            || self.sigma > 0.
                && hypotf(x + u * supported, y + v * supported) < 8. + self.margin(supported))
            && (closing > 0. || hypotf(x, y) < 5. + self.margin(0.)))
        .then_some(t)
    }
    fn support(self) -> f32 {
        tracker::lifetime_ms(self.hits, self.u)
            .saturating_sub(self.seen.saturating_sub(self.capture)) as f32
            * 0.001
    }
    fn margin(self, t: f32) -> f32 {
        tracker::margin(self.sigma, self.speed_sigma, t)
    }
    // Low-support distant returns remain in the bank. Evaluate them at
    // every scan, including the near interval on the return-to-route
    // velocity. Never wait for confirmation of a close or astern target.
    fn actionable(self, b: &Belief, home: f32) -> bool {
        let (x, y) = (self.x - b.x, self.y - b.y);
        if self.existence.is_none_or(|p| p >= tracker::SUSTAIN)
            || x < 0. && self.u > b.vx
            || hypotf(x, y) < tracker::CLOSE + self.margin(0.)
        {
            return true;
        }
        let (e, n) = unit(home);
        [(b.vx, b.vy), (e - 0.12, n)].into_iter().any(|(u, v)| {
            let (du, dv) = (self.u - u, self.v - v);
            let t = (-(x * du + y * dv) / (du * du + dv * dv).max(0.001)).max(0.);
            t <= tracker::URGENT
                && hypotf(x + du * t, y + dv * t)
                    < tracker::CLOSE + self.margin(t.min(self.support()))
        })
    }
    fn report(z: &[f32], b: &Belief, now: u64, capture: u64) -> Self {
        let dt = (now - capture) as f32 * 0.001;
        let (e, n) = unit(z[1]);
        Self {
            x: b.x + z[0] * e + dt * z[2],
            y: b.y + z[0] * n + dt * z[3],
            u: b.vx + z[2],
            v: b.vy + z[3],
            seen: now,
            capture,
            hits: 1,
            ..Self::default()
        }
    }
}

#[derive(Copy, Clone)]
struct Maneuver {
    course: f32,
    start: u64,
    side: f32,
    cause: u32,
}

#[derive(Default)]
pub(super) struct Passing {
    last: Option<u64>,
    tracks: [Option<Track>; 2],
    id: u32,
    assignments: [u32; 2],
    bank: Bank,
    trial: bool,
    episode: Option<(u64, u64)>,
    plan: Option<Maneuver>,
    command: Option<f32>,
}

// A constant ground-velocity contact and first-order own velocity response.
// Integrate the minimum *within* each second. Include the route return in
// every trial so a slow contact cannot disappear behind a safe first turn.
fn clearance(
    b: &Belief,
    g: &Intent,
    traffic: &[Option<Track>],
    h: f32,
    seconds: usize,
    back: f32,
    trial: bool,
) -> f32 {
    let (mut x, mut y, mut u, mut v) = (b.x, b.y, b.vx, b.vy);
    let velocity = |a: f32| {
        let (e, n) = unit(a);
        if b.wind_from.abs() <= 1.15 && angle(a - b.wind_from).abs() < 1.15 {
            (0.30, 0.78 * n.signum())
        } else {
            (e - 0.12, n)
        }
    };
    let (out, home) = (velocity(h), velocity(back));
    let mut d2 = 10000f32;
    let mut bounded = 100f32;
    for i in 0..HORIZON {
        let w = if i < seconds { out } else { home };
        u += 0.38 * (w.0 - u);
        v += 0.38 * (w.1 - v);
        for a in traffic.iter().flatten() {
            let (dx, dy) = (a.x + a.u * i as f32 - x, a.y + a.v * i as f32 - y);
            let (du, dv) = (a.u - u, a.v - v);
            let t = (-(dx * du + dy * dv) / (du * du + dv * dv).max(0.00001)).clamp(0., 1.);
            let (e, n) = (dx + du * t, dy + dv * t);
            d2 = d2.min(e * e + n * n);
            if a.sigma > 0. && (i as f32) < a.support() {
                // Nominal clearance above remains over both complete legs.
                // Bound only the supported portion of this segment, with
                // the maximum spread there, even on the returning leg.
                let end = (a.support() - i as f32).min(1.);
                let q = t.min(end);
                bounded = bounded.min(hypotf(dx + du * q, dy + dv * q) - a.margin(i as f32 + end));
            }
        }
        x += u;
        y += v;
        if y.abs() >= g.limit {
            // A finite negative clearance is possible for a feasible
            // path. A domain violation must never outrank it.
            return if trial { f32::NEG_INFINITY } else { -1. };
        }
    }
    libm::sqrtf(d2).min(bounded)
}

impl Passing {
    // First respond conservatively. Distant weak reports may affect the
    // hold only after a full coast window of continuous, healthy coverage.
    // Reacquire on a long quiet interval or a coverage/transport gap.
    fn acquired(&mut self, capture: u64, hit: bool, aligned: bool) -> bool {
        if !aligned
            || self
                .episode
                .is_some_and(|(_, t)| capture - t > tracker::COAST)
        {
            self.episode = None;
        }
        if hit && aligned {
            let e = self.episode.get_or_insert((capture, capture));
            e.1 = capture;
        }
        self.episode
            .is_some_and(|(start, _)| capture - start >= tracker::COAST)
    }
    /// At least two distinct scans agreed on a contact. Expiry and
    /// association stay with the tracker, including in a passing maneuver.
    pub(super) fn corroborated(&self) -> bool {
        if self.trial {
            self.bank.confirmed()
        } else {
            self.tracks.iter().flatten().any(|p| p.hits > 1)
        }
    }
    pub(super) fn telemetry(&self, now: u64) -> ContactTelemetry {
        if self.trial {
            return self.bank.telemetry(now);
        }
        let mut result = ContactTelemetry {
            scan_ms: self.last,
            assignments: self.assignments,
            ..ContactTelemetry::default()
        };
        for (i, p) in self.tracks.iter().enumerate() {
            if let Some(track) = p.filter(|p| p.seen <= now) {
                let t = track.at(now);
                result.tracks[i] = Some(ContactEstimate {
                    id: t.id,
                    x: t.x,
                    y: t.y,
                    vx: t.u,
                    vy: t.v,
                    capture_ms: t.capture,
                    hits: t.hits,
                    ..ContactEstimate::default()
                });
            }
        }
        result
    }

    // Associate each observation at most once. A missed detection coasts
    // from its last measurement, never from a repeated control tick.
    fn observe(&mut self, scan: Packet, now: u64, b: &Belief) -> Option<Track> {
        let mut occupied = [false; 2];
        let mut first = None;
        let mut soon = f32::INFINITY;
        self.assignments = [0, 0];
        for (slot, z) in scan
            .data
            .chunks_exact(4)
            .take(scan.count as usize)
            .enumerate()
        {
            let mut a = Track::report(z, b, now, scan.capture);
            if let Some(t) = a.threat(b) {
                if t < soon {
                    soon = t;
                    first = Some(a);
                }
            }
            let mut best = None;
            let mut dist = 5.;
            for (i, old) in self.tracks.iter().enumerate() {
                if occupied[i] {
                    continue;
                }
                if let Some(o) = old {
                    let p = o.at(now);
                    let d = hypotf(p.x - a.x, p.y - a.y) + hypotf(p.u - a.u, p.v - a.v);
                    if d < dist {
                        dist = d;
                        best = Some(i);
                    }
                }
            }
            let i = if let Some(i) = best {
                let p = self.tracks[i].unwrap().at(now);
                a.x += 0.52 * (p.x - a.x);
                a.y += 0.52 * (p.y - a.y);
                a.u += 0.78 * (p.u - a.u);
                a.v += 0.78 * (p.v - a.v);
                a.hits = p.hits.saturating_add(1);
                a.id = p.id;
                i
            } else {
                self.id = self.id.wrapping_add(1).max(1);
                a.id = self.id;
                (0..2)
                    .filter(|&i| !occupied[i])
                    .min_by_key(|&i| self.tracks[i].map(|p| p.seen))
                    .unwrap()
            };
            occupied[i] = true;
            self.assignments[slot] = a.id;
            self.tracks[i] = Some(a);
        }
        first
    }

    pub(super) fn update(
        &mut self,
        scan: Packet,
        now: u64,
        b: &Belief,
        g: &Intent,
        history: Option<&Receiver>,
        guarded: bool,
    ) -> Option<f32> {
        if self.last.is_some_and(|last| scan.capture <= last) || scan.capture > now {
            return self.command;
        }
        let revisit = guarded
            && now - scan.capture < 500
            && self.last.is_some_and(|t| scan.capture - t <= 500);
        self.last = Some(scan.capture);
        self.trial = history.is_some();
        let mut traffic = [None; TRACKS + 2];
        let mut raw = None;
        let mut defer = false;
        let count = if let Some(receiver) = history {
            self.bank
                .observe(scan, receiver.history(scan.capture), guarded);
            let estimate = self.bank.telemetry(now);
            defer =
                guarded && self.acquired(scan.capture, scan.count > 0, revisit && estimate.aligned);
            let home = guidance::returning(b, g, angle(b.yaw - b.wind_from).signum()).unwrap_or(0.);
            for (slot, track) in traffic.iter_mut().zip(estimate.tracks) {
                if let Some(t) = track {
                    *slot = Some(Track {
                        id: t.id,
                        x: t.x,
                        y: t.y,
                        u: t.vx,
                        v: t.vy,
                        capture: t.capture_ms,
                        seen: now,
                        hits: t.hits,
                        sigma: t.sigma_m.unwrap_or_default(),
                        speed_sigma: t.sigma_mps.unwrap_or_default(),
                        existence: t.existence.filter(|_| !t.sustained()),
                    });
                }
            }
            // Independent raw guard. Neither rejected gates, exhausted
            // capacity, unavailable history nor smoothing can hide an
            // urgent return. Unassigned observations stay in clearance
            // scoring for this decision but are never called confirmed.
            let mut soon = f32::INFINITY;
            for (i, z) in scan
                .data
                .chunks_exact(4)
                .take(scan.count as usize)
                .enumerate()
            {
                let mut report = Track::report(z, b, now, scan.capture);
                report.id = estimate.assignments[i];
                if defer {
                    report.existence = estimate
                        .tracks
                        .iter()
                        .flatten()
                        .find(|t| t.id == report.id)
                        .and_then(|t| t.existence.filter(|_| !t.sustained()));
                }
                if let Some(t) = report.threat(b) {
                    if t < soon && report.actionable(b, home) {
                        soon = t;
                        raw = Some(report);
                    }
                }
                // Include each raw trajectory in geometric clearance but
                // never count an assigned raw hit as another vessel.
                traffic[TRACKS + i] = Some(report);
            }
            TRACKS + 2
        } else {
            for slot in &mut self.tracks {
                if slot.is_some_and(|p| {
                    now - p.seen > if p.hits == 1 && p.u < 1.3 { 3500 } else { 8500 }
                }) {
                    *slot = None;
                }
            }
            raw = self.observe(scan, now, b);
            traffic[..2].copy_from_slice(&self.tracks.map(|a| a.map(|p| p.at(now))));
            2
        };
        // Distant weak evidence can defer a diversion or cease to hold
        // one. Keep the full 28 s geometry (including deferred reports)
        // for comparing the alternative paths of an actual diversion.
        let all = &traffic[..count];
        let mut required = traffic;
        if defer {
            let home = guidance::returning(b, g, angle(b.yaw - b.wind_from).signum()).unwrap_or(0.);
            for p in &mut required {
                if p.is_some_and(|t| !t.actionable(b, home)) {
                    *p = None;
                }
            }
        }
        let tracks = &required[..count];
        let distinct = || {
            tracks
                .iter()
                .enumerate()
                .filter_map(|(i, p)| p.as_ref().filter(|t| i < TRACKS || t.id == 0))
        };
        let hazard = distinct()
            .filter_map(|a| a.threat(b).map(|t| (t, *a)))
            .min_by(|a, b| a.0.total_cmp(&b.0))
            .map(|(_, a)| a)
            .or(raw);
        let beat = b.wind_from.abs() <= 1.15;
        // Keep every report in the clearance check. A distant, unconfirmed
        // second return must not reverse a committed turn through an already
        // tracked contact. Permit an immediate revision for close or urgent
        // conflicts. The initial urgent response never waits for confirmation.
        if let Some(m) = self.plan {
            let urgent = self.trial && raw.is_some_and(|a| a.threat(b).is_some_and(|t| t <= 2.));
            // Two vessels can arrive on different scans. Conversely an
            // expired trigger must not hold a maneuver through a chain of
            // unrelated single reports. Replan against all active returns.
            let expired = self.trial && m.cause != 0 && !distinct().any(|a| a.id == m.cause);
            let multiple = if self.trial {
                distinct().count() >= 2
            } else {
                scan.count == 2
            };
            if hazard.is_some()
                && now - m.start >= 1000
                && (expired
                    || ((urgent
                        || (multiple
                            && distinct().all(|p| {
                                p.hits > 1
                                    || hypotf(p.x - b.x, p.y - b.y) < 8.
                                    || p.threat(b).is_some_and(|t| t <= 2.)
                            })))
                        && clearance(
                            b,
                            g,
                            tracks,
                            m.course,
                            12,
                            guidance::returning(b, g, m.side).unwrap_or(0.),
                            self.trial,
                        ) < 6.))
            {
                self.plan = None;
            }
        }
        if self.plan.is_none() {
            self.command = None;
            if raw.is_none() && hazard.is_some_and(|a| a.hits == 1) {
                let target =
                    guidance::returning(b, g, angle(b.yaw - b.wind_from).signum()).unwrap_or(0.);
                if clearance(b, g, tracks, target, 0, target, self.trial) >= 8.5 {
                    return None;
                }
            }
            let a = hazard?;
            let side = angle(b.yaw - b.wind_from).signum();
            let home = guidance::returning(b, g, side).unwrap_or(0.);
            // Relative position matters for a vessel coming up astern.
            // For a crossing, favor the water behind the other vessel.
            let sign = if a.x < b.x && a.u > b.vx {
                -(a.y - b.y).signum()
            } else if a.v.abs() > 0.35 {
                -a.v.signum()
            } else if (a.y - b.y).abs() > 1.5 {
                -(a.y - b.y).signum()
            } else {
                -1.
            };
            // A slower observed contact allows a reach or opposite close
            // haul before a costly broad turn. The 0.83 m/s split is an
            // own-speed proxy, not an inferred vessel class.
            let options = if beat && hypotf(a.u, a.v) < 0.83 {
                [
                    angle(b.wind_from + side * 1.22),
                    angle(b.wind_from - side * 0.77),
                    angle(b.wind_from + side * 2.42),
                    angle(b.wind_from - side * 2.42),
                ]
            } else if beat {
                [
                    angle(b.wind_from + sign * 2.42),
                    angle(b.wind_from - sign * 2.42),
                    angle(b.wind_from + sign * 0.77),
                    angle(b.wind_from - sign * 0.77),
                ]
            } else if a.x < b.x && a.u > b.vx {
                [sign * 1.22, sign * 0.98, -sign * 0.9, -sign * 1.3]
            } else {
                [sign * 0.90, -sign * 0.90, sign * 0.48, -sign * 0.48]
            };
            let mut cost = f32::INFINITY;
            let mut course = options[0];
            for (i, &h) in options.iter().enumerate() {
                // On a reach the nominal 1.22 rad turn toward the wind
                // can put the hull in irons just as the stern is swept.
                // Use the established sailing limit to preserve steerage.
                let h = if guarded
                    && !beat
                    && a.x < b.x
                    && a.u > b.vx
                    && angle(h - b.wind_from).abs() < guidance::UPWIND_CLOSE
                {
                    angle(b.wind_from + angle(h - b.wind_from).signum() * guidance::UPWIND_CLOSE)
                } else {
                    h
                };
                for t in [6, 12, 18] {
                    let d = clearance(b, g, all, h, t, home, self.trial);
                    let score = (9. - d).max(0.) + 0.6 * i as f32 + 0.02 * t as f32;
                    if score < cost {
                        cost = score;
                        course = h;
                    }
                }
            }
            self.plan = Some(Maneuver {
                course,
                start: now,
                side: angle(course - b.wind_from).signum(),
                cause: a.id,
            });
        }
        let m = self.plan.unwrap();
        let home = guidance::returning(b, g, m.side).unwrap_or(0.);
        let d = clearance(b, g, tracks, home, 0, home, self.trial);
        let elapsed = now - m.start;
        // Delay convergence while a faster contact is sweeping the stern.
        // Position and speed are measured along this eastbound transect.
        let astern = distinct()
            .any(|p| p.u > b.vx + 0.5 && p.u > 0.8 && p.x < b.x + 2. && (p.y - b.y).abs() < 10.);
        let clear = !astern
            && elapsed >= 1000
            && (d >= 8.5
                || (d > 5.
                    && hazard.is_none()
                    && distinct()
                        .all(|p| (p.x - b.x) * (p.u - b.vx) + (p.y - b.y) * (p.v - b.vy) > 0.)));
        if clear {
            self.plan = None;
            self.command = None;
        } else {
            self.command = Some(m.course);
        }
        self.command
    }
}

#[cfg(test)]
mod trial_checks {
    use super::*;
    #[test]
    fn acquire_a_full_episode_before_deferring_low_support() {
        let mut p = Passing::default();
        assert!(!p.acquired(20000, true, true));
        assert!(!p.acquired(28000, true, true));
        assert!(p.acquired(28500, false, true));
        assert!(!p.acquired(29000, false, false));
        assert!(!p.acquired(29500, true, true));
        assert!(!p.acquired(39000, true, true));
    }
    #[test]
    fn immediate_raw_and_overtaking_conflicts_keep_priority() {
        let b = Belief {
            vx: 0.88,
            ..Belief::default()
        };
        let far = Track {
            x: 24.,
            u: -0.12,
            existence: Some(0.2),
            ..Track::default()
        };
        assert!(far.threat(&b).is_some());
        assert!(!far.actionable(&b, 0.));
        for p in [
            Track { x: 8.5, ..far },
            Track {
                x: 6.,
                u: 0.87,
                ..far
            },
            Track {
                x: -15.,
                u: 2.,
                ..far
            },
            Track {
                existence: None,
                ..far
            },
            Track {
                existence: Some(tracker::SUSTAIN),
                ..far
            },
        ] {
            assert!(p.actionable(&b, 0.));
        }
    }
    #[test]
    fn full_horizon_geometry_survives_short_lived_confidence() {
        let b = Belief::default();
        let p = Track {
            x: 24.,
            y: 8.3,
            u: -1.,
            sigma: 0.6,
            speed_sigma: 0.1,
            hits: 1,
            ..Track::default()
        };
        assert!(p.margin(24.) > 5.);
        assert_eq!(p.threat(&b), None);
        assert_eq!(Track { y: 7.9, ..p }.threat(&b), Some(24.));
        assert_eq!(Track { x: 2., ..p }.threat(&b), Some(2.));
    }
    #[test]
    fn domain_violation_loses_to_a_feasible_signed_clearance() {
        let b = Belief {
            wind_from: 1.7,
            ..Belief::default()
        };
        let goal = Intent {
            end: 55.,
            corridor: 1.,
            limit: 2.,
            reserve: 10.,
        };
        let p = Track {
            sigma: 1.,
            speed_sigma: 0.1,
            hits: 2,
            ..Track::default()
        };
        let outside = clearance(&b, &goal, &[Some(p)], 1.2, 12, 0., true);
        let inside = clearance(&b, &goal, &[Some(p)], 0., 12, 0., true);
        assert!(inside < -1. && outside < inside);
    }
}
