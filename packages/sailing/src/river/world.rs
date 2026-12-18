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
}

#[derive(Clone, Copy, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Jonswap {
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
            && self.wind.length() <= 16.
            && self.current.length() <= 2.
            && self.current.z == 0.
            && self.wind.z == 0.
            && (0.0..=1.).contains(&self.gust)
            && (0.0..=0.6).contains(&self.hs)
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
    pub a: f64,
    pub k: V,
    pub sigma: f64,
    pub omega: f64,
    pub phase: f64,
}
#[derive(Default, Debug, Serialize)]
pub struct Sample {
    pub height: f64,
    pub slope: V,
    pub orbital: V,
    pub accel: V,
}
#[derive(Serialize)]
pub struct World {
    pub scenario: Scenario,
    pub waves: Vec<Wave>,
    pub gust_phase: f64,
    #[serde(skip_serializing_if = "Vec::is_empty")]
    pub systems: Vec<System>,
}

#[derive(Serialize)]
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

// Energy density up to a constant. Normalize after quadrature on the retained band.
fn density(r: f64, gamma: f64) -> f64 {
    let width = if r <= 1. { 0.07 } else { 0.09 };
    let peak = (-0.5 * ((r - 1.) / width).powi(2)).exp();
    r.powi(-5) * (-1.25 * r.powi(-4)).exp() * gamma.powf(peak)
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
        if !(0.0..=0.6).contains(&self.hs)
            || !(1.0..=15.).contains(&self.period)
            || self.direction.abs() > TAU
            || !(1.0..=7.).contains(&self.gamma)
            || !(0.0..=32.).contains(&self.exponent)
        {
            return Err("Wave parameters exceed the deep-water trial limits");
        }
        let start = waves.len();
        let lo = spec.lower / self.period;
        let hi = spec.upper / self.period;
        let n = spec.directions;
        let step = (hi / lo).ln() / bins as f64;
        let mut sum = 0.;
        if self.hs > 0. {
            for i in 0..bins {
                // Rotate sub-bin midpoints across directions. A single shared
                // frequency per row would make the rays phase-lock at a buoy.
                for j in 0..n {
                    let u = ((i + j) % n) as f64 + 0.5;
                    let r = spec.lower * (step * (i as f64 + u / n as f64)).exp();
                    let sigma = TAU * r / self.period;
                    let offset = ((j as f64 + 0.5) / n as f64 - 0.5) * PI;
                    let d = self.direction + offset;
                    let k = V::new(d.cos(), d.sin(), 0.) * sigma.powi(2) / gravity;
                    let omega = sigma + k.dot(current);
                    if omega <= 0.5 * sigma {
                        return Err("Opposing current blocks this spectrum. Reduce current or increase peak period.");
                    }
                    // d(f/fp) = r d(log f). Constant factors cancel in normalization.
                    let weight = r * density(r, self.gamma) * offset.cos().powf(self.exponent);
                    sum += weight;
                    waves.push(Wave {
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
        if !s.valid() || !(1..=128).contains(&bins) {
            return Err("Unsupported scenario or frequency count");
        }
        let mut waves = vec![];
        let mut systems = vec![];
        let mut sum = 0.;
        if let Some(spec) = s.jonswap {
            if !(0.3..=0.9).contains(&spec.lower)
                || !(1.2..=4.).contains(&spec.upper)
                || !(1..=16).contains(&spec.directions)
                || bins < 8
                || s.combined_hs() > 0.6
            {
                return Err("Invalid JONSWAP band, grid, or combined height above 0.6 m");
            }
            let sea = Swell {
                hs: s.hs,
                period: s.period,
                direction: s.direction,
                gamma: spec.gamma,
                exponent: spec.exponent,
            };
            systems.push(sea.append(spec, bins, c.gravity, s.current, seed, 1, &mut waves)?);
            if let Some(remote) = spec.swell {
                systems.push(remote.append(spec, bins, c.gravity, s.current, seed, 3, &mut waves)?);
            }
        } else if s.hs > 0. {
            for i in 0..bins {
                let f = 0.7 + 0.9 * (i as f64 + 0.5) / bins as f64;
                let sigma = TAU * f / s.period;
                for j in -1..=1 {
                    let d = s.direction + 0.38 * j as f64;
                    let k = V::new(d.cos(), d.sin(), 0.) * sigma.powi(2) / c.gravity;
                    let omega = sigma + k.dot(s.current);
                    if omega <= sigma * 0.5 {
                        return Err("blocked wave outside model");
                    }
                    let weight =
                        f.powi(-5) * (-1.25 * f.powi(-4)).exp() * if j == 0 { 2. } else { 1. };
                    sum += weight;
                    waves.push(Wave {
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
            scenario: s,
            waves,
            systems,
            gust_phase: TAU * uniform(seed, 2, 0),
        })
    }
    pub fn wind(&self, p: V, t: f64) -> V {
        let s = &self.scenario;
        let q = t * 0.43 + self.gust_phase + 0.015 * p.x;
        let k = s.gust * (0.65 * q.sin() + 0.35 * (q * 2.36).sin());
        s.wind * (1. + k) + V::Z.cross(s.wind) * (s.gust * 0.55 * (q * 0.6).cos())
    }
    pub fn sample(&self, p: V, t: f64) -> Sample {
        sample_waves(&self.waves, p, t)
    }
    pub fn elevation(&self, p: V, t: f64) -> f64 {
        self.waves
            .iter()
            .map(|w| w.a * (w.k.dot(p) - w.omega * t + w.phase).cos())
            .sum()
    }
}

fn sample_waves(waves: &[Wave], p: V, t: f64) -> Sample {
    let mut r = Sample::default();
    for w in waves {
        let (s, c) = (w.k.dot(p) - w.omega * t + w.phase).sin_cos();
        let k = w.k.length();
        let d = w.k / k;
        let u = w.a * w.sigma * (k * p.z.min(0.)).exp();
        r.height += w.a * c;
        r.slope -= w.k * (w.a * s);
        r.orbital += u * (d * c + V::Z * s);
        r.accel += u * w.sigma * (d * s - V::Z * c);
    }
    r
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
