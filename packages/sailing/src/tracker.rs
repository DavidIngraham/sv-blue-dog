//! Embedded contact tracking. The only observations are the two anonymous
//! ENU returns on a healthy scan and buffered own motion at the capture.
use crate::{unit, OwnMotion, Packet};
use libm::{logf, sqrtf};

pub const TRACKS: usize = 4;
const RANGE: f32 = 0.6;
const BEARING: f32 = 0.025;
const SPEED: f32 = 0.06;
const Q: f32 = 0.0016;
const GATE: f32 = 18.47;
const TENTATIVE: u64 = 3500;
pub(crate) const COAST: u64 = 8500;
const MARGIN: f32 = 2.;
pub(super) const HORIZON: usize = 28;

// Guarded variant only. These uncertain inputs are hypotheses about
// clutter and detection, independent of the simulator's scenario knobs.
const BIRTH: f32 = 0.20;
const PD: f32 = 0.50;
const CLUTTER: f32 = 0.50;
const HIT_LIMIT: f32 = 4.;
const ODDS_LIMIT: f32 = 64.;
pub(super) const SUSTAIN: f32 = 0.75;
pub(super) const URGENT: f32 = 8.5;
pub(super) const CLOSE: f32 = 8.;

#[cfg(feature = "host")]
pub fn confidence_profile() -> serde_json::Value {
    serde_json::json!({"birthProbability":BIRTH,"detectionProbability":PD,
        "gateClutter":CLUTTER,"hitMultiplierLimit":HIT_LIMIT,"oddsLimit":ODDS_LIMIT,
        "sustainedProbability":SUSTAIN,"urgentS":URGENT,"closeM":CLOSE,
        "pointingRad":crate::guidance::UPWIND_CLOSE})
}

pub(super) fn lifetime_ms(hits: u8, east_speed: f32) -> u64 {
    if hits < 2 && east_speed < 1.3 {
        TENTATIVE
    } else {
        COAST
    }
}

#[cfg(feature = "host")]
pub fn contact_profile() -> serde_json::Value {
    serde_json::json!({"trackCapacity":TRACKS,"returnCapacity":2,
        "rangeSigmaM":RANGE,"bearingSigmaRad":BEARING,"speedSigmaMps":SPEED,
        "processVariance":Q,"gate":GATE,"tentativeMs":TENTATIVE,"coastMs":COAST,
        "marginSigma":MARGIN,"horizonS":HORIZON})
}

/// One local track propagated to the current control grant in ENU m, m/s.
/// Sigma is a per-axis envelope. The comparison heuristic has no covariance.
#[derive(Clone, Copy, Default, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct ContactEstimate {
    pub id: u32,
    pub capture_ms: u64,
    pub x: f32,
    pub y: f32,
    pub vx: f32,
    pub vy: f32,
    pub hits: u8,
    pub sigma_m: Option<f32>,
    pub sigma_mps: Option<f32>,
    #[cfg_attr(feature = "host", serde(skip_serializing_if = "Option::is_none"))]
    pub existence: Option<f32>,
    #[cfg_attr(feature = "host", serde(skip_serializing_if = "Option::is_none"))]
    pub protected: Option<bool>,
}
impl ContactEstimate {
    /// Evidence for a sustained distant diversion. Urgent raw and
    /// near-field observations do not require this evidence.
    pub fn sustained(self) -> bool {
        self.protected.unwrap_or(self.hits > 1)
    }
}

/// Diagnostic output. Return order is that of the received packet; zero
/// means no assignment. A local track ID is never a sensor or vessel ID.
#[derive(Default, Clone, Copy)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct ContactTelemetry {
    pub scan_ms: Option<u64>,
    pub assignments: [u32; 2],
    pub aligned: bool,
    pub tracks: [Option<ContactEstimate>; TRACKS],
}

// Independent east and north filters. The range/bearing conversion uses
// the larger principal variance for both axes, dominating the first-order
// Cartesian error ellipse at any bearing without false axis precision.
#[derive(Default, Clone, Copy)]
struct Axis {
    p: f32,
    v: f32,
    pp: f32,
    pv: f32,
    vv: f32,
}
impl Axis {
    fn at(self, t: f32) -> Self {
        Self {
            p: self.p + t * self.v,
            pp: self.pp + t * (2. * self.pv + t * (self.vv + Q * t / 3.)),
            pv: self.pv + t * (self.vv + Q * t / 2.),
            vv: self.vv + t * Q,
            ..self
        }
    }
    fn distance(self, m: Self) -> (f32, f32) {
        let (a, b, c) = (self.pp + m.pp, self.pv, self.vv + m.vv);
        let (x, y) = (m.p - self.p, m.v - self.v);
        let det = a * c - b * b;
        ((x * (c * x - b * y) + y * (a * y - b * x)) / det, det)
    }
    fn correct(&mut self, m: Self) {
        // Two scalar updates with independent measurement noise. The
        // positive diagonal forms avoid cancellation at large gains.
        let dp = m.p - self.p;
        let ip = 1. / (self.pp + m.pp);
        self.p += self.pp * ip * dp;
        self.v += self.pv * ip * dp;
        self.vv = (self.vv - self.pv * self.pv * ip).max(1e-8);
        self.pp *= m.pp * ip;
        self.pv *= m.pp * ip;
        let dv = m.v - self.v;
        let iv = 1. / (self.vv + m.vv);
        self.p += self.pv * iv * dv;
        self.v += self.vv * iv * dv;
        self.pp = (self.pp - self.pv * self.pv * iv).max(1e-8);
        self.vv *= m.vv * iv;
        self.pv *= m.vv * iv;
    }
}
#[derive(Clone, Copy, Default)]
struct Posterior {
    x: Axis,
    y: Axis,
    id: u32,
    seen: u64,
    hits: u8,
    odds: f32,
    protected: bool,
}
impl Posterior {
    fn measurement(z: &[f32], own: OwnMotion) -> Self {
        let (e, n) = unit(z[1]);
        let spread = RANGE.max(z[0] * BEARING);
        let axis = |p, v| Axis {
            p,
            v,
            pp: spread * spread + own.variance,
            vv: SPEED * SPEED + own.velocity_variance,
            pv: 0.,
        };
        Self {
            x: axis(own.x + z[0] * e, own.vx + z[2]),
            y: axis(own.y + z[0] * n, own.vy + z[3]),
            seen: own.at_ms,
            hits: 1,
            id: 0,
            odds: 0.,
            protected: false,
        }
    }
    fn at(self, now: u64) -> Option<Self> {
        let age = now.checked_sub(self.seen)?;
        let limit = lifetime_ms(self.hits, self.x.v);
        if age > limit {
            return None;
        }
        let t = age as f32 * 0.001;
        Some(Self {
            x: self.x.at(t),
            y: self.y.at(t),
            ..self
        })
    }
    fn estimate(self) -> ContactEstimate {
        ContactEstimate {
            id: self.id,
            capture_ms: self.seen,
            hits: self.hits,
            x: self.x.p,
            y: self.y.p,
            vx: self.x.v,
            vy: self.y.v,
            sigma_m: Some(sqrtf(self.x.pp.max(self.y.pp))),
            sigma_mps: Some(sqrtf(self.x.vv.max(self.y.vv))),
            existence: (self.odds > 0.).then(|| self.odds / (1. + self.odds)),
            protected: (self.odds > 0.).then_some(self.protected),
        }
    }
    fn cost(self, m: Self) -> f32 {
        let (x, a) = self.x.distance(m.x);
        let (y, b) = self.y.distance(m.y);
        // Twice the negative Gaussian log likelihood up to a shared
        // constant. Penalize diffuse predictions rather than matching
        // clutter to an old track simply because its gate is wider.
        if x + y <= GATE && a > 0. && b > 0. {
            x + y + logf(a) + logf(b)
        } else {
            f32::INFINITY
        }
    }

    // Hard-assignment Bernoulli approximation. For a Gaussian innovation
    // in 4D, the density times gate volume is G² exp(-NIS/2) / 8.
    // Discarded associations and shared own-motion errors violate
    // independence. Bound evidence from any one return accordingly.
    fn evidence(&mut self, observation: Option<Self>) {
        let ratio = observation.map_or(0., |z| {
            let d2 = self.x.distance(z.x).0 + self.y.distance(z.y).0;
            (GATE * GATE / (8. * CLUTTER)) * libm::expf(-0.5 * d2)
        });
        let factor = (1. - PD + PD * ratio).min(HIT_LIMIT);
        self.odds = (self.odds * factor).clamp(1. / ODDS_LIMIT, ODDS_LIMIT);
        // A later occlusion must not demote an established contact before
        // the ordinary bounded coast expires. Keep reporting the live odds.
        self.protected |= self.odds / (1. + self.odds) >= SUSTAIN;
    }
}

/// Bound the propagated per-axis dispersion using |cov(p,v)| <= sigma_p sigma_v.
pub(super) fn margin(position: f32, speed: f32, t: f32) -> f32 {
    if position <= 0. {
        return 0.;
    }
    let r = position + t * speed;
    MARGIN * sqrtf(r * r + Q * t * t * t / 3.)
}

#[derive(Default)]
pub(super) struct Bank {
    states: [Option<Posterior>; TRACKS],
    id: u32,
    last: Option<u64>,
    aligned: bool,
    assigned: [u32; 2],
}
impl Bank {
    pub fn telemetry(&self, now: u64) -> ContactTelemetry {
        ContactTelemetry {
            scan_ms: self.last,
            aligned: self.aligned,
            assignments: self.assigned,
            tracks: self
                .states
                .map(|s| s.and_then(|a| a.at(now)).map(Posterior::estimate)),
        }
    }
    pub fn confirmed(&self) -> bool {
        self.states.iter().flatten().any(|s| s.hits > 1)
    }
    #[cfg(test)]
    fn update(&mut self, scan: Packet, own: Option<OwnMotion>) {
        self.observe(scan, own, false)
    }
    pub fn observe(&mut self, scan: Packet, own: Option<OwnMotion>, guarded: bool) {
        if scan.valid != 1 || scan.count > 2 || self.last.is_some_and(|ms| scan.capture <= ms) {
            return;
        }
        self.last = Some(scan.capture);
        self.assigned = [0, 0];
        self.aligned = false;
        // Do not store a coasting prediction as a new posterior. Repeated
        // misses propagate once from the last true observation epoch.
        let predicted = self.states.map(|s| s.and_then(|a| a.at(scan.capture)));
        for (s, p) in self.states.iter_mut().zip(predicted) {
            if p.is_none() {
                *s = None;
            }
        }
        let Some(own) = own.filter(|o| o.at_ms == scan.capture) else {
            return;
        };
        self.aligned = true;
        if scan.count == 0 && !guarded {
            return;
        }
        let len = scan.count as usize;
        let mut observations = [Posterior::default(); 2];
        let mut order = [0usize, 1];
        for (i, z) in scan.data.chunks_exact(4).take(len).enumerate() {
            observations[i] = Posterior::measurement(z, own);
        }
        // Canonical order makes tie breaking and new IDs independent of
        // tuple order. Retain the inverse map for offline auditing.
        if len == 2 && scan.data[..4] > scan.data[4..] {
            order.swap(0, 1);
            observations.swap(0, 1);
        }
        let mut costs = [[f32::INFINITY; TRACKS + 1]; 2];
        for (i, row) in costs.iter_mut().enumerate() {
            row[TRACKS] = 0.;
            if i < len {
                for (k, v) in predicted.iter().enumerate() {
                    if let Some(a) = v {
                        row[k] = a.cost(observations[i]);
                    }
                }
            }
        }
        // Exact global nearest neighbour for two measurements. Enumerate
        // the 21 one-to-one choices including unmatched/birth alternatives.
        // Maximize gated cardinality first, then the joint likelihood.
        let mut best = (3, f32::INFINITY);
        let mut map = [TRACKS; 2];
        for i in 0..=TRACKS {
            for k in 0..=TRACKS {
                if i == k && i < TRACKS {
                    continue;
                }
                let cost = costs[0][i] + costs[1][k];
                let key = ((i == TRACKS) as u8 + (k == TRACKS) as u8, cost);
                if cost.is_finite() && key < best {
                    best = key;
                    map = [i, k];
                }
            }
        }
        // Reserve every matched slot before allocating a birth. Never evict
        // a confirmed track for a lone hit, even when the packet is full.
        for i in 0..len {
            let k = map[i];
            let mut m = observations[i];
            if k < TRACKS {
                let mut p = predicted[k].unwrap();
                if guarded {
                    p.evidence(Some(m));
                }
                p.x.correct(m.x);
                p.y.correct(m.y);
                p.hits = p.hits.saturating_add(1);
                p.seen = scan.capture;
                m = p;
            } else {
                let slot = (0..TRACKS)
                    .filter(|&s| !map.contains(&s) && self.states[s].is_none_or(|p| p.hits == 1))
                    .min_by_key(|&s| self.states[s].map(|p| p.seen));
                let Some(slot) = slot else {
                    continue;
                };
                self.id = self.id.wrapping_add(1).max(1);
                m.id = self.id;
                if guarded {
                    m.odds = BIRTH / (1. - BIRTH);
                }
                map[i] = slot;
            }
            self.assigned[order[i]] = m.id;
            self.states[map[i]] = Some(m);
        }
        // A saturated packet could have truncated another observation.
        // No negative evidence there, or on a repeated, invalid or
        // unaligned scan. Never advance the measurement epoch on a miss.
        if guarded && len < 2 {
            for state in self.states.iter_mut().flatten() {
                if state.seen < scan.capture {
                    state.evidence(None);
                }
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn scan(ms: u64, count: u8, data: [f32; 8]) -> Packet {
        Packet {
            capture: ms,
            received: ms + 300,
            count,
            data,
            valid: 1,
            ..Packet::default()
        }
    }
    fn own(at_ms: u64) -> Option<OwnMotion> {
        Some(OwnMotion {
            at_ms,
            x: 3.,
            vx: 0.5,
            variance: 0.02,
            velocity_variance: 0.005,
            ..OwnMotion::default()
        })
    }
    #[test]
    fn bounded_evidence_uses_unique_aligned_scan_opportunities() {
        let mut b = Bank::default();
        let z = [10., 0., -0.5, 0., 0., 0., 0., 0.];
        let prob = |b: &Bank, t| b.telemetry(t).tracks[0].unwrap().existence.unwrap();
        b.observe(scan(0, 1, z), own(0), true);
        assert_eq!(prob(&b, 0), BIRTH);
        b.observe(scan(500, 1, z), own(500), true);
        assert!(prob(&b, 500) < SUSTAIN);
        b.observe(scan(1000, 1, z), own(1000), true);
        let p = prob(&b, 1000);
        assert!(p > SUSTAIN);
        b.observe(scan(1000, 0, z), own(1000), true);
        b.observe(
            Packet {
                valid: 0,
                ..scan(1500, 0, z)
            },
            own(1500),
            true,
        );
        b.observe(scan(2000, 0, z), None, true);
        b.observe(
            scan(2500, 2, [33., 0., 0., 0., 45., 0., 0., 0.]),
            own(2500),
            true,
        );
        assert_eq!(prob(&b, 2500), p);
        b.observe(scan(3000, 0, z), own(3000), true);
        assert!(prob(&b, 3000) < SUSTAIN);
        assert!(b.telemetry(3000).tracks[0].unwrap().sustained());
        assert_eq!(b.telemetry(3000).tracks[0].unwrap().capture_ms, 1000);
    }
    #[test]
    fn gate_edge_match_lowers_confidence() {
        let z = [10., 0., -0.5, 0.];
        let mut p = Posterior::measurement(&z, own(0).unwrap());
        let mut m = p;
        let birth = BIRTH / (1. - BIRTH);
        p.odds = birth;
        m.x.p += libm::sqrtf(2. * m.x.pp * (GATE - 0.01));
        assert!(p.cost(m).is_finite());
        p.evidence(Some(m));
        assert!(p.odds < birth);
    }
    #[test]
    fn crossing_identity_survives_reversal_misses_and_delayed_capture() {
        let mut bank = Bank::default();
        bank.update(scan(0, 2, [9., 0., 0.5, 0., 11., 0., -1.5, 0.]), own(0));
        let a = bank.telemetry(300);
        let first = a.tracks[0].unwrap();
        assert!((first.x - 12.3).abs() < 1e-5);
        assert_ne!(a.assignments[0], a.assignments[1]);
        bank.update(scan(500, 0, [0.; 8]), own(500));
        let coast = bank.telemetry(800).tracks[0].unwrap();
        assert!(coast.sigma_m > first.sigma_m);
        assert_eq!(coast.capture_ms, 0);
        // Coincident positions. Distinct signed velocities resolve the
        // association. Deliberately supply the tuples in reversed order.
        bank.update(
            scan(1000, 2, [10., 0., -1.5, 0., 10., 0., 0.5, 0.]),
            own(1000),
        );
        let b = bank.telemetry(1300);
        assert_eq!(b.assignments, [a.assignments[1], a.assignments[0]]);
        assert!(bank.confirmed());
        assert!(b.tracks[0].unwrap().sigma_m < coast.sigma_m);
        bank.update(scan(1000, 1, [4.; 8]), own(1000));
        bank.update(scan(500, 1, [5.; 8]), own(500));
        assert_eq!(bank.telemetry(1400).tracks[0].unwrap().hits, 2);
        assert!(bank.telemetry(9500).tracks[0].is_some());
        assert!(bank.telemetry(9501).tracks[0].is_none());
    }
    #[test]
    fn history_gap_never_invents_a_match_or_refreshes_a_false_track() {
        let mut bank = Bank::default();
        let hit = [9., 0., 0.5, 0., 0., 0., 0., 0.];
        bank.update(scan(0, 1, hit), None);
        assert_eq!(bank.telemetry(300).assignments, [0, 0]);
        bank.update(scan(500, 1, hit), own(500));
        bank.update(scan(1000, 1, hit), own(500));
        assert!(!bank.telemetry(1300).aligned);
        assert!(!bank.confirmed());
        assert!(bank.telemetry(4000).tracks[0].is_some());
        assert!(bank.telemetry(4001).tracks[0].is_none());
        assert!(margin(0.5, 0.1, 20.) > margin(0.5, 0.1, 5.));
        assert_eq!(margin(0., 0., 20.), 0.);
    }
    #[test]
    fn global_association_reserves_slots_before_birth() {
        let mut bank = Bank::default();
        for i in 0..2 {
            let t = i * 500;
            bank.update(scan(t, 2, [10., 0., -0.5, 0., 20., 0., -0.5, 0.]), own(t));
        }
        let ids = bank.telemetry(800).assignments;
        bank.update(
            scan(1000, 2, [3., 0., 0., 0., 10., 0., -0.5, 0.]),
            own(1000),
        );
        let new = bank.telemetry(1300);
        assert_eq!(new.assignments[1], ids[0]);
        assert!(!ids.contains(&new.assignments[0]));
        assert_eq!(new.tracks[1].unwrap().id, ids[1]);
    }
}
