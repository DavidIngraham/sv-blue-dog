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
    /// Explicit, unreleased Hatchery stress mode, Gaussian sigma at the peak.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub stress_spread_deg: Option<f64>,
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
    #[serde(skip)]
    pub sea: Option<Box<super::sea::Sea>>,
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

fn dispersion(deep: f64, depth: Option<f64>) -> f64 {
    let Some(h) = depth else { return deep };
    let mut k = deep.max((deep / h).sqrt());
    for _ in 0..8 {
        let t = (k * h).tanh();
        k -= (k * t - deep) / (t + k * h * (1. - t * t));
    }
    k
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
        let spread = spec.stress_spread_deg;
        if spread.is_some_and(|v| {
            !(1.0..=40.).contains(&v)
                || n != 1
                || spec.swell.is_some()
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
                        let edge = |q: f64| {
                            spec.lower + (spec.upper - spec.lower) * (q / bins as f64).powf(1.35)
                        };
                        let a = edge(i as f64);
                        let width = edge((i + 1) as f64) - a;
                        let draw = |stream| uniform(seed, stream, i as u64);
                        let r = a + width * (0.15 + 0.7 * draw(41));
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
    pub fn install(&mut self, sea: super::sea::Sea, g: f64) {
        if sea.trial.forcing {
            let mut tail = Vec::new();
            for a in &mut self.waves {
                // First bound harmonic per component. Preserve component variance.
                let k = a.k.length();
                let opposition = (-a.k.dot(self.scenario.current) / a.sigma).clamp(0., 0.45);
                let f = (0.5 * k * a.a * (1. + opposition)).min(0.16);
                a.a /= (1. + f * f).sqrt();
                tail.push(Wave {
                    a: a.a * f,
                    k: 2. * a.k,
                    sigma: 2. * a.sigma,
                    omega: 2. * a.omega,
                    phase: 2. * a.phase,
                    bed: a.bed * a.bed,
                });
            }
            self.waves.extend(tail);
            // Narrow oblique group, converging at the nominal path at t=12s.
            if sea.trial.wake_m > 0. && self.scenario.hs > 0. {
                for i in -2..=2 {
                    let sigma = TAU * (0.83 + 0.09 * i as f64);
                    let k = V::new(0.6, 0.8, 0.)
                        * dispersion(
                            sigma * sigma / g,
                            self.scenario.jonswap.and_then(|s| s.depth),
                        );
                    let omega = sigma + k.dot(self.scenario.current);
                    self.waves.push(Wave {
                        a: sea.trial.wake_m / 5.,
                        k,
                        sigma,
                        omega,
                        phase: 12. * (omega - k.x * self.scenario.launch_speed),
                        bed: 0.,
                    });
                }
            }
        }
        self.sea = Some(Box::new(sea));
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
        let e = (k * p.z.min(0.)).exp().max(w.bed.sqrt());
        let image = if w.bed == 0. { 0. } else { w.bed / e };
        let u = w.a * w.sigma / (1. - w.bed);
        let horizontal = d * (e + image);
        let vertical = V::Z * (e - image);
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
