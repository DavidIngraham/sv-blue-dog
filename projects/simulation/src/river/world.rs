//! One pure phase realization for all point queries. ENU, SI, elapsed seconds.
use super::Config;
use glam::DVec3 as V;
use serde::{Deserialize, Serialize};
use std::f64::consts::{PI, TAU};

#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
pub enum FaultCase {
    None,
    Stuck,
    Dropout,
    Combined,
    Reserve,
    ScanLoss,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
pub enum Class {
    Boat,
    Kayak,
    Debris,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Actor {
    pub start: V,
    pub velocity: V,
    pub radius: f64,
    pub class: Class,
}
impl Actor {
    pub fn pos(&self, t: f64) -> V {
        self.start + self.velocity * t
    }
}
#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Swell {
    pub hs: f64,
    pub period: f64,
    pub direction: f64,
    pub gamma: f64,
    pub exponent: f64,
    /// Optional independent incoming band in f/fp and Gaussian angular
    /// deviation in degrees at fp. All three fields travel together.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub lower: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub upper: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub spread_deg: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub sharp: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub skew: Option<f64>,
}

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Jonswap {
    /// Explicit, unreleased Hatchery stress mode, Gaussian sigma at the peak.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub stress_spread_deg: Option<f64>,
    /// Whole-train second-order shape, only for the isolated stress train.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub sharp: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub skew: Option<f64>,
    /// Uniform trial depth in metres. Absent preserves deep-water experiments.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub depth: Option<f64>,
    pub gamma: f64,
    pub exponent: f64,
    pub lower: f64,
    pub upper: f64,
    pub directions: usize,
    pub swell: Option<Swell>,
}

#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Scenario {
    pub name: String,
    /// One localized sensitivity, independent of either random sea state.
    #[serde(default, skip_serializing_if = "std::ops::Not::not")]
    pub wake_passage: bool,
    pub seconds: u64,
    pub end: f64,
    pub bank: f64,
    pub permit: f64,
    pub margin: f64,
    pub heading: f64,
    pub launch_speed: f64,
    pub launch_trim: f64,
    pub wind: V,
    pub gust: f64,
    pub current: V,
    pub hs: f64,
    pub period: f64,
    pub direction: f64,
    // Absent on saved v1 trials using the original, coarse spectrum.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub jonswap: Option<Jonswap>,
    pub actor: Option<Actor>,
    pub fault: FaultCase,
    pub onset: f64,
    pub visibility: f64,
    pub range: f64,
    pub false_alarm: f64,
    pub latency: u64,
    pub noise: f64,
}
impl Scenario {
    pub fn stress(&self) -> bool {
        self.jonswap.is_some_and(|j| j.stress_spread_deg.is_some())
    }
    pub fn combined_hs(&self) -> f64 {
        self.jonswap
            .and_then(|j| j.swell)
            .map_or(self.hs, |w| self.hs.hypot(w.hs))
    }
    pub fn valid(&self) -> bool {
        (1..=3600).contains(&self.seconds)
            && (5.0..=500.).contains(&self.end)
            && (5.0..=1000.).contains(&self.bank)
            && self.permit > self.margin
            && self.margin > 0.
            && self.permit < self.bank
            && self.heading.abs() <= PI
            && (0.0..=2.).contains(&self.launch_speed)
            && self.launch_trim.abs() <= 1.57
            && self.wind.length() <= if self.stress() { 17. } else { 16. }
            && self.current.length() <= 2.
            && self.current.z == 0.
            && self.wind.z == 0.
            && (0.0..=1.).contains(&self.gust)
            && (0.0..=if self.stress() { 1.65 } else { 0.6 }).contains(&self.hs)
            && (1.0..=15.).contains(&self.period)
            && self.direction.abs() <= TAU
            && self.onset >= 0.
            && (0.0..=1.).contains(&self.visibility)
            && (0.0..=1.).contains(&self.false_alarm)
            && self.range > 0.
            && self.latency <= 5000
            && self.latency % 10 == 0
            && (0.0..=5.).contains(&self.noise)
            && self.actor.is_none_or(|a| {
                a.radius > 0.
                    && a.radius < 30.
                    && a.velocity.length() < 20.
                    && a.velocity.z == 0.
                    && a.start.z == 0.
            })
    }
}

/// SplitMix64 indexed by stream and event. No consumption order shared between
/// policies, weather, channels, replays or thread schedules.
pub fn uniform(seed: u64, stream: u64, i: u64) -> f64 {
    let mut z = seed
        .wrapping_add(stream.wrapping_mul(0xd1b54a32d192ed03))
        .wrapping_add(i.wrapping_mul(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
    ((z ^ (z >> 31)) >> 11) as f64 / 9007199254740992.
}
#[derive(Serialize, Clone, Debug)]
pub struct Wave {
    #[serde(skip)]
    bed: f64, // exp(-2 k h), zero in deep water
    pub a: f64,
    pub k: V,
    pub sigma: f64,
    pub omega: f64,
    pub phase: f64,
    #[serde(skip_serializing_if = "Option::is_none")]
    packet: Option<Box<Packet>>,
}

/// Compact envelope in the horizontal plane. Times are seconds from trial
/// start, distances metres, velocity in the shore frame. The intrinsic group
/// speed is only needed by the fluid queries, not the replay mesh.
#[derive(Serialize, Clone, Debug)]
struct Packet {
    at: f64,
    focus: V,
    velocity: V,
    radius: f64,
    #[serde(skip)]
    speed: f64,
}

impl Packet {
    fn relative(&self, p: V, t: f64) -> V {
        V::new(p.x, p.y, 0.) - self.focus - self.velocity * (t - self.at)
    }
    fn weight(&self, r: V) -> f64 {
        (1. - r.length_squared() / self.radius.powi(2)).max(0.)
    }
}
#[derive(Default, Debug, Serialize)]
pub struct Sample {
    pub height: f64,
    pub slope: V,
    pub orbital: V,
    pub accel: V,
}
#[derive(Clone, Serialize)]
pub struct World {
    #[serde(skip)]
    pub sea: Option<Box<super::sea::Sea>>,
    pub scenario: Scenario,
    pub waves: Vec<Wave>,
    pub gust_phase: f64,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub systems: Vec<System>,
}

#[derive(Clone, Serialize)]
pub struct System {
    name: &'static str,
    stream: u64,
    start: usize,
    count: usize,
    min_hz: f64,
    max_hz: f64,
    frequencies: usize,
    spectrum: Swell,
}

impl System {
    /// Expand Re[(sharp - i skew) Z²] k_p/2 in phase-locked sum modes.
    /// Exactly one ray per bin, at most 128 * 129 / 2 pairs per shaped train.
    /// These are bound terms. They add no free-wave random phases or Hs.
    fn add_bound_terms(
        &self,
        waves: &mut Vec<Wave>,
        gravity: f64,
        depth: Option<f64>,
    ) -> Result<(), &'static str> {
        let (Some(sharp), Some(skew)) = (self.spectrum.sharp, self.spectrum.skew) else {
            return Ok(());
        };
        let kp = dispersion((TAU / self.spectrum.period).powi(2) / gravity, depth);
        let radius = 0.5 * kp * sharp.hypot(skew);
        let lag = skew.atan2(sharp);
        for i in self.start..self.start + self.count {
            for j in self.start..=i {
                let (x, y) = (&waves[i], &waves[j]);
                let k = x.k + y.k;
                let magnitude = k.length();
                // The narrow-band closure cannot describe counter-propagating
                // standing oscillations with vanishing horizontal wavenumber.
                if magnitude <= kp * f64::EPSILON.sqrt() {
                    return Err("Degenerate bound wave");
                }
                waves.push(Wave {
                    packet: None,
                    bed: depth.map_or(0., |h| (-2. * magnitude * h).exp()),
                    a: radius * x.a * y.a * if i == j { 1. } else { 2. },
                    k,
                    sigma: x.sigma + y.sigma,
                    omega: x.omega + y.omega,
                    phase: x.phase + y.phase - lag,
                });
            }
        }
        Ok(())
    }
}

// Energy density up to a constant. Normalize after quadrature on the retained band.
fn density(r: f64, gamma: f64) -> f64 {
    let width = if r <= 1. { 0.07 } else { 0.09 };
    let peak = (-0.5 * ((r - 1.) / width).powi(2)).exp();
    r.powi(-5) * (-1.25 * r.powi(-4)).exp() * gamma.powf(peak)
}

fn dispersion(deep: f64, depth: Option<f64>) -> f64 {
    let Some(h) = depth else { return deep };
    let mut k = deep.max((deep / h).sqrt());
    for _ in 0..8 {
        let t = (k * h).tanh();
        k -= (k * t - deep) / (t + k * h * (1. - t * t));
    }
    k
}

// dσ/dk in the water frame. For deep water sinh(2kh) tends to infinity.
fn group_speed(sigma: f64, k: f64, depth: Option<f64>) -> f64 {
    let correction = depth.map_or(0., |h| {
        let x = 2. * k * h;
        x / x.sinh()
    });
    0.5 * (sigma / k) * (1. + correction)
}

impl Swell {
    fn append(
        self,
        spec: Jonswap,
        bins: usize,
        gravity: f64,
        current: V,
        seed: u64,
        stream: u64,
        waves: &mut Vec<Wave>,
    ) -> Result<System, &'static str> {
        if !(0.0..=if spec.stress_spread_deg.is_some() {
            1.65
        } else {
            0.6
        })
            .contains(&self.hs)
            || !(1.0..=15.).contains(&self.period)
            || !(0.0..=TAU).contains(&self.direction.abs())
            || !(1.0..=7.).contains(&self.gamma)
            || !(0.0..=32.).contains(&self.exponent)
        {
            return Err("Wave parameters exceed the deep-water trial limits");
        }
        let start = waves.len();
        let (lower, upper, n) = match (self.lower, self.upper, self.spread_deg) {
            (None, None, None) => (spec.lower, spec.upper, spec.directions),
            (Some(lo), Some(hi), Some(_))
                if stream == 3
                    && spec.stress_spread_deg.is_none()
                    && (0.3..=0.9).contains(&lo)
                    && (1.2..=4.).contains(&hi) =>
            {
                (lo, hi, 1)
            }
            _ => return Err("Incoming swell requires an independent band and spread"),
        };
        let lo = lower / self.period;
        let hi = upper / self.period;
        let spread = spec.stress_spread_deg.or(self.spread_deg);
        match (self.sharp, self.skew) {
            (None, None) => (),
            (Some(a), Some(b))
                if spread.is_some() && (0.0..=1.25).contains(&a) && (0.0..=1.5).contains(&b) => {}
            _ => return Err("Invalid bound-wave shape or missing narrow band"),
        }
        if spread.is_some_and(|v| {
            !(1.0..=40.).contains(&v)
                || n != 1
                || (spec.stress_spread_deg.is_some() && spec.swell.is_some())
                || self.hs > 0.16 * self.period.powi(2)
        }) {
            return Err("Stress trials require one train, one ray per bin and limited steepness");
        }
        let step = (hi / lo).ln() / bins as f64;
        let mut sum = 0.;
        if self.hs > 0. {
            for i in 0..bins {
                // Rotate sub-bin midpoints across directions. A single shared
                // frequency per row would make the rays phase-lock at a buoy.
                for j in 0..n {
                    let u = ((i + j) % n) as f64 + 0.5;
                    let (r, width, offset) = if let Some(sd) = spread {
                        // One seeded direction per frequency. Use independent
                        // stratified frequencies and exact bin widths in f/fp.
                        let edge = |q: f64| lower + (upper - lower) * (q / bins as f64).powf(1.35);
                        let a = edge(i as f64);
                        let width = edge((i + 1) as f64) - a;
                        let draw = |stream| uniform(seed, stream, i as u64);
                        let jitter = 0.15 + 0.7 * draw(41);
                        let r = if self.spread_deg.is_some() || self.sharp.is_some() {
                            edge(i as f64 + jitter)
                        } else {
                            // Preserve legacy unshaped stress realizations.
                            a + width * jitter
                        };
                        let normal = (-2. * (1. - draw(42)).ln()).sqrt() * (TAU * draw(43)).sin();
                        (r, width, normal * sd.to_radians() * r.sqrt())
                    } else {
                        let r = spec.lower * (step * (i as f64 + u / n as f64)).exp();
                        let angle = ((j as f64 + 0.5) / n as f64 - 0.5) * PI;
                        (r, r, angle)
                    };
                    let sigma = TAU * r / self.period;

                    let d = self.direction + offset;
                    let magnitude = dispersion(sigma.powi(2) / gravity, spec.depth);
                    let k = V::new(d.cos(), d.sin(), 0.) * magnitude;
                    let omega = sigma + k.dot(current);
                    if omega <= 0.5 * sigma {
                        return Err("Opposing current blocks this spectrum. Reduce current or increase peak period.");
                    }
                    // d(f/fp) = r d(log f). Constant factors cancel in normalization.
                    let weight = if spread.is_some() {
                        width * density(r, self.gamma)
                    } else {
                        r * density(r, self.gamma) * offset.cos().powf(self.exponent)
                    };
                    sum += weight;
                    waves.push(Wave {
                        packet: None,
                        bed: spec.depth.map_or(0., |h| (-2. * magnitude * h).exp()),
                        a: weight.sqrt(),
                        k,
                        sigma,
                        omega,
                        phase: TAU * uniform(seed, stream, (i * n + j) as u64),
                    });
                }
            }
            for w in &mut waves[start..] {
                w.a *= self.hs / (8. * sum).sqrt();
            }
        }
        Ok(System {
            name: if stream == 1 { "wind_sea" } else { "swell" },
            stream,
            start,
            count: waves.len() - start,
            min_hz: lo,
            max_hz: hi,
            frequencies: bins,
            spectrum: self,
        })
    }
}
impl World {
    pub fn new(s: Scenario, c: &Config, seed: u64, bins: usize) -> Result<Self, &'static str> {
        Self::generate(s, c.gravity, seed, bins)
    }
    fn generate(s: Scenario, gravity: f64, seed: u64, bins: usize) -> Result<Self, &'static str> {
        if !s.valid() || !(1..=128).contains(&bins) {
            return Err("Unsupported scenario or frequency count");
        }
        let mut waves = vec![];
        let mut systems = vec![];
        let mut sum = 0.;
        if let Some(spec) = s.jonswap {
            if spec
                .depth
                .is_some_and(|h| !(0.5..=1000.).contains(&h) || s.combined_hs() > 0.5 * h)
                || !(0.3..=0.9).contains(&spec.lower)
                || !(1.2..=4.).contains(&spec.upper)
                || !(1..=16).contains(&spec.directions)
                || bins < 8
                || s.combined_hs() > if s.stress() { 1.65 } else { 0.6 }
            {
                return Err("Invalid JONSWAP band, grid, or combined height for this trial");
            }
            let sea = Swell {
                hs: s.hs,
                lower: None,
                upper: None,
                spread_deg: None,
                sharp: spec.sharp,
                skew: spec.skew,
                period: s.period,
                direction: s.direction,
                gamma: spec.gamma,
                exponent: spec.exponent,
            };
            systems.push(sea.append(spec, bins, gravity, s.current, seed, 1, &mut waves)?);
            if let Some(remote) = spec.swell {
                systems.push(remote.append(spec, bins, gravity, s.current, seed, 3, &mut waves)?);
            }
            // Keep the linear trains contiguous at their original ordinals.
            // Only their declared ranges enter Hs and directional moments.
            for system in &systems {
                system.add_bound_terms(&mut waves, gravity, spec.depth)?;
            }
        } else if s.hs > 0. {
            for i in 0..bins {
                let f = 0.7 + 0.9 * (i as f64 + 0.5) / bins as f64;
                let sigma = TAU * f / s.period;
                for j in -1..=1 {
                    let d = s.direction + 0.38 * j as f64;
                    let k = V::new(d.cos(), d.sin(), 0.) * sigma.powi(2) / gravity;
                    let omega = sigma + k.dot(s.current);
                    if omega <= sigma * 0.5 {
                        return Err("blocked wave outside model");
                    }
                    let weight =
                        f.powi(-5) * (-1.25 * f.powi(-4)).exp() * if j == 0 { 2. } else { 1. };
                    sum += weight;
                    waves.push(Wave {
                        packet: None,
                        bed: 0.,
                        a: weight.sqrt(),
                        k,
                        sigma,
                        omega,
                        phase: TAU * uniform(seed, 1, waves.len() as u64),
                    });
                }
            }
            for w in &mut waves {
                w.a *= s.hs / (8. * sum).sqrt();
            }
        }
        Ok(Self {
            sea: None,
            scenario: s,
            waves,
            systems,
            gust_phase: TAU * uniform(seed, 2, 0),
        })
    }
    pub fn install(&mut self, sea: super::sea::Sea, g: f64) -> Result<(), &'static str> {
        if sea.trial.forcing {
            self.add_harmonics();
        }
        if self.scenario.wake_passage {
            self.add_wake(sea.trial.wake_m, g)?;
        }
        self.sea = Some(Box::new(sea));
        Ok(())
    }
    fn add_harmonics(&mut self) {
        // Only unshaped *linear* modes get the legacy per-ray correction.
        let preserve_legacy_variance = !self
            .systems
            .iter()
            .any(|s| s.spectrum.spread_deg.is_some() || s.spectrum.sharp.is_some());
        let mut tail = Vec::new();
        let mut harmonics = |modes: &mut [Wave]| {
            for a in modes {
                let k = a.k.length();
                let opposition = (-a.k.dot(self.scenario.current) / a.sigma).clamp(0., 0.45);
                let f = (0.5 * k * a.a * (1. + opposition)).min(0.16);
                // New mixed trains keep Hs on the linear range alone.
                if preserve_legacy_variance {
                    a.a /= (1. + f * f).sqrt();
                }
                tail.push(Wave {
                    packet: None,
                    a: a.a * f,
                    k: 2. * a.k,
                    sigma: 2. * a.sigma,
                    omega: 2. * a.omega,
                    phase: 2. * a.phase,
                    bed: a.bed * a.bed,
                });
            }
        };
        if self.systems.is_empty() {
            harmonics(&mut self.waves);
        } else {
            for s in &self.systems {
                if s.spectrum.sharp.is_none() {
                    harmonics(&mut self.waves[s.start..s.start + s.count]);
                }
            }
        }
        self.waves.extend(tail);
    }
    fn add_wake(&mut self, height: f64, g: f64) -> Result<(), &'static str> {
        if height <= 0. || !height.is_finite() {
            return Err("A crossing passage needs a positive wake amplitude");
        }
        let depth = self.scenario.jonswap.and_then(|s| s.depth);
        let current = self.scenario.current;
        let d = V::new(0.6, 0.8, 0.);
        let at = 12.;
        let focus = V::X * (at * self.scenario.launch_speed);
        let spacing = 0.09;
        for i in -2..=2 {
            let sigma = TAU * (0.83 + spacing * i as f64);
            let magnitude = dispersion(sigma.powi(2) / g, depth);
            let speed = group_speed(sigma, magnitude, depth);
            let k = d * magnitude;
            let omega = sigma + k.dot(current);
            if omega <= 0.5 * sigma || speed + d.dot(current) <= 0. {
                return Err("Opposing current blocks the crossing passage");
            }
            self.waves.push(Wave {
                // Illustrative packet, compact within one intrinsic beat
                // interval. Each envelope advects at its own group velocity.
                packet: Some(Box::new(Packet {
                    at,
                    focus,
                    velocity: d * speed + current,
                    radius: speed / (2. * spacing),
                    speed,
                })),
                a: height / 5.,
                k,
                sigma,
                omega,
                phase: at * omega - k.dot(focus),
                bed: depth.map_or(0., |h| (-2. * magnitude * h).exp()),
            });
        }
        Ok(())
    }
    pub fn shear(&self, p: V, eta: f64) -> V {
        self.sea
            .as_ref()
            .filter(|s| s.trial.forcing)
            .map_or(V::ZERO, |s| {
                self.scenario.current * ((p.z - eta).clamp(-1., 0.) * s.trial.shear_per_s)
            })
    }
    pub fn wind(&self, p: V, t: f64) -> V {
        let s = &self.scenario;
        let q = t * 0.43 + self.gust_phase + 0.015 * p.x;
        let k = s.gust * (0.65 * q.sin() + 0.35 * (q * 2.36).sin());
        let u = s.wind * (1. + k) + V::Z.cross(s.wind) * (s.gust * 0.55 * (q * 0.6).cos());
        self.sea
            .as_ref()
            .filter(|a| a.trial.forcing)
            .map_or(u, |a| {
                let x = (t / a.trial.ramp_s.max(0.001)).clamp(0., 1.);
                let ramp = if a.trial.ramp_s == 0. {
                    1.
                } else {
                    x * x * (3. - 2. * x)
                };
                s.wind + (u - s.wind + a.gust(s.wind, p, t)) * ramp
            })
    }
    pub fn sample(&self, p: V, t: f64) -> Sample {
        sample_waves(&self.waves, p, t)
    }
    pub fn elevation(&self, p: V, t: f64) -> f64 {
        self.waves
            .iter()
            .map(|w| {
                let a = w
                    .packet
                    .as_ref()
                    .map_or(w.a, |v| w.a * v.weight(v.relative(p, t)).powi(4));
                a * (w.k.dot(p) - w.omega * t + w.phase).cos()
            })
            .sum()
    }
}

fn sample_waves(waves: &[Wave], p: V, t: f64) -> Sample {
    let mut r = Sample::default();
    for w in waves {
        let (s, c) = (w.k.dot(p) - w.omega * t + w.phase).sin_cos();
        let k = w.k.length();
        let d = w.k / k;
        let e = (k * p.z.min(0.)).exp().max(w.bed.sqrt());
        let image = if w.bed == 0. { 0. } else { w.bed / e };
        let u = w.a * w.sigma / (1. - w.bed);
        let horizontal = d * (e + image);
        let vertical = V::Z * (e - image);
        if let Some(v) = &w.packet {
            let delta = v.relative(p, t);
            let b = v.weight(delta);
            if b == 0. {
                continue;
            }
            // A=b^4 and its first two derivatives following the mean current.
            // Integrate quadrature displacements (-A sin, A cos), not just
            // the phase. This keeps vertical velocity consistent with eta.
            let rr = v.radius.powi(2);
            let db = 2. * v.speed * delta.dot(d) / rr;
            let a = w.a * b.powi(4);
            let da = 4. * w.a * b.powi(3) * db;
            let dda = w.a * (12. * b.powi(2) * db.powi(2) - 8. * b.powi(3) * v.speed.powi(2) / rr);
            let grad = delta * (-8. * w.a * b.powi(3) / rr);
            r.height += a * c;
            r.slope += grad * c - w.k * (a * s);
            r.orbital += (horizontal * (a * w.sigma * c - da * s)
                + vertical * (a * w.sigma * s + da * c))
                / (1. - w.bed);
            let aa = a * w.sigma.powi(2) - dda;
            let bb = 2. * da * w.sigma;
            r.accel +=
                (horizontal * (aa * s + bb * c) + vertical * (bb * s - aa * c)) / (1. - w.bed);
            continue;
        }
        // For a bound term these are kinematic displacements at the *sum*
        // frequency with a depth taper. No second-order pressure solution.
        r.height += w.a * c;
        r.slope -= w.k * (w.a * s);
        r.orbital += u * (horizontal * c + vertical * s);
        r.accel += u * w.sigma * (horizontal * s - vertical * c);
    }
    r
}

#[test]
fn stress_spectrum_preserves_height_and_band() {
    let mut waves = Vec::new();
    let spec = Jonswap {
        sharp: None,
        skew: None,
        stress_spread_deg: Some(17.),
        gamma: 3.,
        lower: 0.78,
        upper: 1.45,
        depth: None,
        swell: None,
        directions: 1,
        exponent: 0.,
    };
    let sea = Swell {
        lower: None,
        upper: None,
        spread_deg: None,
        sharp: None,
        skew: None,
        hs: 1.3,
        period: 3.2,
        gamma: 3.,
        exponent: 0.,
        direction: 0.,
    };
    sea.append(spec, 16, 9.81, -V::X * 0.85, 7, 1, &mut waves)
        .unwrap();
    assert_eq!(waves.len(), 16);
    let m0 = waves.iter().map(|w| w.a * w.a / 2.).sum::<f64>();
    assert!((4. * m0.sqrt() - sea.hs).abs() < 1e-12);
    assert!(waves
        .iter()
        .all(|w| (spec.lower..spec.upper).contains(&(w.sigma * sea.period / TAU))));
    assert!(sea
        .append(
            Jonswap {
                stress_spread_deg: None,
                ..spec
            },
            16,
            9.81,
            V::ZERO,
            7,
            1,
            &mut waves
        )
        .is_err());
}

#[test]
fn finite_depth_and_impermeable_bed() {
    for h in [0.5, 3.6, 100.] {
        let k = dispersion(0.2, Some(h));
        assert!((k * (k * h).tanh() - 0.2).abs() < 1e-10);
        let w = Wave {
            packet: None,
            a: 0.1,
            k: V::X * k,
            bed: (-2. * k * h).exp(),
            sigma: 1.,
            omega: 1.,
            phase: PI / 2.,
        };
        let sample = sample_waves(&[w], -V::Z * h, 0.);
        assert!(sample.orbital.z.abs() < 1e-12);
    }
}

#[test]
fn jonswap_peak_and_tails() {
    assert!((density(1., 3.3) / density(1., 1.) - 3.3).abs() < 1e-12);
    for r in [0.93, 1.09] {
        let enhancement = 3.3f64.powf((-0.5f64).exp());
        assert!((density(r, 3.3) / density(r, 1.) - enhancement).abs() < 1e-12);
    }
    assert!((density(1.8, 3.3) / density(1.8, 1.) - 1.).abs() < 1e-12);
}

#[test]
fn crest_quadrature_and_velocity() {
    let w = Wave {
        packet: None,
        bed: 0.,
        a: 0.2,
        k: V::X,
        sigma: 3.,
        omega: 3.5,
        phase: 0.,
    };
    // Direct identities for one deep-water mode, including Doppler shift.
    let a = sample_waves(&[w], V::new(0., 0., -1.), 0.);
    assert!((a.height - 0.2).abs() < 1e-12);
    assert!(a.slope.length() < 1e-12);
    assert!((a.orbital.x - 0.6 / 1f64.exp()).abs() < 1e-12);
    assert!((a.accel.z + 1.8 / 1f64.exp()).abs() < 1e-12);
    let w = Wave {
        packet: None,
        bed: 0.,
        a: 0.2,
        k: V::X,
        sigma: 3.,
        omega: 3.5,
        phase: 0.,
    };
    let b = sample_waves(&[w], V::X * PI, PI / 7.);
    assert!((b.slope.x + 0.2).abs() < 1e-12);
    assert!((b.orbital.z - 0.6).abs() < 1e-12);
    assert!((b.accel.x - 1.8).abs() < 1e-12);
}

#[cfg(test)]
mod verification {
    use super::*;
    use serde_json::{json, Value};
    fn mixed() -> Value {
        json!({
            "name":"spectral test", "seconds":120, "end":40., "bank":80., "permit":60.,
            "margin":1., "heading":0., "launch_speed":0.85, "launch_trim":0.,
            "wind":[3.,0.,0.], "gust":0., "current":[-0.18,0.04,0.],
            "hs":0.1, "period":1.2, "direction":0.,
            "jonswap":{"gamma":3.3,"exponent":6.,"depth":3.6,"lower":0.55,"upper":2.6,
                "directions":7, "swell":{"hs":0.35,"period":3.2,"direction":-0.07,
                    "gamma":3., "exponent":0., "lower":0.78, "upper":1.45,
                    "spread_deg":17., "sharp":1.25, "skew":1.3}},
            "fault":"None", "onset":100., "visibility":1., "range":25.,
            "false_alarm":0., "latency":0, "noise":0.
        })
    }
    fn field(s: Value, bins: usize) -> Result<World, &'static str> {
        World::generate(serde_json::from_value(s).unwrap(), 9.81, 4201, bins)
    }
    #[test]
    fn independent_linear_energy_and_bound_shape() {
        for bins in [8, 16, 32, 64, 128] {
            let mut world = field(mixed(), bins).unwrap();
            let linear = bins * 8;
            let pairs = bins * (bins + 1) / 2;
            assert_eq!(world.waves.len(), linear + pairs);
            let p = V::new(1.2, -0.75, 0.);
            let t = 3.4;
            let mut z = V::ZERO;
            for w in &world.waves[7 * bins..linear] {
                let (s, c) = (w.k.dot(p) - w.omega * t + w.phase).sin_cos();
                z += w.a * V::new(c, s, 0.);
                assert!((0.78..1.45).contains(&(w.sigma * 3.2 / TAU)));
            }
            let kp = dispersion((TAU / 3.2).powi(2) / 9.81, Some(3.6));
            let extra = 0.5 * kp * (1.25 * (z.x * z.x - z.y * z.y) + 2. * 1.3 * z.x * z.y);
            assert!((sample_waves(&world.waves[linear..], p, t).height - extra).abs() < 1e-12);
            world.add_harmonics();
            assert_eq!(world.waves.len(), linear + pairs + 7 * bins);
            for system in &world.systems {
                let modes = &world.waves[system.start..system.start + system.count];
                let m0 = modes.iter().map(|w| w.a.powi(2) / 2.).sum::<f64>();
                assert!((m0 - system.spectrum.hs.powi(2) / 16.).abs() < 1e-14);
            }
        }
    }
    #[test]
    fn shaped_reference_keeps_its_release_class_and_frequency_grid() {
        let mut s = mixed();
        s["hs"] = json!(1.3);
        s["period"] = json!(3.2);
        s["current"] = json!([-0.85, 0., 0.]);
        s["jonswap"] = json!({"lower":0.78,"upper":1.45,"gamma":3.,"exponent":0.,
            "directions":1,"stress_spread_deg":17.,"sharp":1.25,"skew":1.3});
        let mut w = field(s.clone(), 16).unwrap();
        assert!(w.scenario.stress());
        assert_eq!(w.systems.len(), 1);
        assert_eq!(w.waves.len(), 152);
        w.add_harmonics();
        assert_eq!(w.waves.len(), 152);
        for (i, m) in w.waves[..16].iter().enumerate() {
            let r = 3.2 * m.sigma / TAU;
            let u = 16. * ((r - 0.78) / (1.45 - 0.78)).powf(1. / 1.35) - i as f64;
            assert!((0.15..=0.85).contains(&u));
            let d = m.k.normalize();
            let cg = group_speed(m.sigma, m.k.length(), None);
            assert!(cg + d.dot(w.scenario.current) > 0.);
            assert!((m.omega - m.sigma - m.k.dot(w.scenario.current)).abs() < 1e-12);
        }
        s["jonswap"]["stress_spread_deg"] = Value::Null;
        assert!(field(s, 16).is_err());
    }
    #[test]
    fn invalid_inputs_and_archive() {
        for key in ["spread_deg", "lower", "upper", "sharp", "skew"] {
            let mut s = mixed();
            s["jonswap"]["swell"].as_object_mut().unwrap().remove(key);
            assert!(field(s, 16).is_err());
        }
        let mut s = mixed();
        s["hs"] = json!(0.5);
        assert!(field(s, 16).is_err());
        let mut s = mixed();
        s["jonswap"]["stress_spread_deg"] = json!(17.);
        assert!(field(s, 16).is_err());
        let mut s = mixed();
        s["current"] = json!([-1.8, 0., 0.]);
        assert!(field(s, 16).is_err());
        let mut s = mixed();
        for key in ["spread_deg", "lower", "upper", "sharp", "skew"] {
            s["jonswap"]["swell"].as_object_mut().unwrap().remove(key);
        }
        let w = field(s, 16).unwrap();
        let archive = serde_json::to_value(&w).unwrap();
        assert!(!w.scenario.wake_passage);
        assert!(archive["scenario"].get("wake_passage").is_none());
        assert_eq!(w.waves.len(), 224);
        assert!(w.waves.iter().all(|v| v.packet.is_none()));
    }
    #[test]
    fn finite_wake_and_material_derivatives() {
        let mut s = mixed();
        s["wind"] = json!([0., 0., 0.]);
        s["wake_passage"] = json!(true);
        s["hs"] = json!(0.);
        s["jonswap"]["swell"]["hs"] = json!(0.);
        let mut w = field(s.clone(), 16).unwrap();
        assert!(w.waves.is_empty());
        w.add_wake(0.035, 9.81).unwrap();
        let focus = V::X * 10.2;
        assert_eq!(w.waves.len(), 5);
        assert!((w.elevation(focus, 12.) - 0.035).abs() < 1e-12);
        for t in [0., 36., 900.] {
            let at = w.sample(focus, t);
            assert_eq!(at.height, 0.);
            assert_eq!(at.slope, V::ZERO);
            assert_eq!(at.orbital, V::ZERO);
            assert_eq!(at.accel, V::ZERO);
        }
        assert_eq!(w.elevation(focus + 20. * V::Y, 12.), 0.);
        assert!(w.sample(focus - 3.6 * V::Z, 12.5).orbital.z.abs() < 1e-12);
        for w in [w, field(mixed(), 16).unwrap()] {
            let t = 12.8;
            let p = focus + V::Y;
            let h = 1e-6;
            let v = w.sample(p, t);
            for d in [V::X, V::Y] {
                let slope = (w.elevation(p + h * d, t) - w.elevation(p - h * d, t)) / (2. * h);
                assert!((slope - d.dot(v.slope)).abs() < 1e-8);
            }
            let q = |dt: f64| w.sample(p + w.scenario.current * dt, t + dt);
            let (a, b) = (q(-h), q(h));
            assert!(((b.height - a.height) / (2. * h) - v.orbital.z).abs() < 1e-8);
            assert!(((b.orbital - a.orbital) / (2. * h) - v.accel).length() < 1e-7);
            // A moving point also sees the advected surface gradient.
            let boat = V::X * 0.85;
            let encounter =
                (w.elevation(p + boat * h, t + h) - w.elevation(p - boat * h, t - h)) / (2. * h);
            assert!(
                (encounter - v.orbital.z - v.slope.dot(boat - w.scenario.current)).abs() < 1e-8
            );
        }
        s["current"] = json!([-0.9, -1.2, 0.]);
        assert!(field(s, 16).unwrap().add_wake(0.035, 9.81).is_err());
    }
}
