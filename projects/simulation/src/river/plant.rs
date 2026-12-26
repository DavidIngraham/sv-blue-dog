//! Body axes forward, port, up internally. q rotates body into ENU. v is
//! through the *mean* current at CG. w is body angular velocity, rad/s.
use super::power::Motion;
use super::world::{FaultCase, World};
use blue_sailing::Output;
use glam::{DQuat as Q, DVec3 as V, EulerRot};
use serde::{Deserialize, Serialize};
use std::f64::consts::PI;

/// Per-trial rigid translations in forward metres from midships. A positive
/// arm puts the rudder aft. Old jobs omit this extension and use the old load.
#[derive(Deserialize, Serialize, Debug, Clone, Copy)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Rig {
    pub mast: f64,
    pub keel_x: f64,
    pub arm: f64,
    pub cg_x: f64,
    pub pivot: f64,
    pub pressure_scale: f64,
    pub high_rudder_rad: f64,
    pub torque_nm: f64,
}

impl Rig {
    pub fn apply(self, c: &mut Config) -> Result<(), &'static str> {
        let chord = (c.sail / c.aspect).sqrt();
        if self.mast.abs() + chord * self.pivot.max(1. - self.pivot) > c.length / 2.
            || self.keel_x.abs() + c.keel / c.span / 2. > c.length / 2.
            || self.arm <= 0.
            || self.arm + c.rudder / c.rudder_span / 2. > c.length / 2.
            || self.cg_x.abs() >= c.length / 2.
            || !(0.1..=0.9).contains(&self.pivot)
            || !(0.0..=1.5).contains(&self.pressure_scale)
            || self.high_rudder_rad <= 0.
            || self.torque_nm <= 0.
        {
            return Err("Unsupported rig or appendage envelope");
        }
        c.mast = self.mast;
        c.arm = self.arm;
        c.keel_x = self.keel_x;
        c.cg.x = self.cg_x;
        c.layout = Some(self);
        Ok(())
    }
}

// Li et al., JFM 937, A6 (2022), equations 5.2 and 5.6, thin plate.
// Signed distance from midchord toward the incoming edge in chord lengths.
// Only the moment arm is borrowed. Blue Dog retains its own force surrogate.
fn pressure_fraction(alpha: f64) -> f64 {
    let cos = alpha.cos();
    // At broadside neither edge leads. Remove the residual tanh tail
    // before resolving the incoming side at floating-point roundoff.
    if cos.abs() < 1e-12 {
        return 0.;
    }
    let a = cos.abs().clamp(0., 1.).acos();
    let attached = 0.5 * (1. - ((a - 14f64.to_radians()) / 6f64.to_radians()).tanh());
    cos.signum() * (attached * (0.3 - 3.5 * a * a) + (1. - attached) * 0.2 * (1. - 2. * a / PI))
}

fn mast_moment(wind: V, force: V, sail: f64, chord: f64, rig: &Rig) -> f64 {
    shaft_moment(wind, force, sail, chord, rig.pivot, rig.pressure_scale)
}

fn shaft_moment(wind: V, force: V, sail: f64, chord: f64, pivot: f64, scale: f64) -> f64 {
    let alpha = (-wind.y).atan2(-wind.x) - sail;
    let lever = chord * (0.5 - pivot + scale * pressure_fraction(alpha));
    lever * (sail.cos() * force.y - sail.sin() * force.x)
}

/// SC-01 only. Each row is bottom, top, mean area, x centroid, RMS x
/// and RMS y in metres (area in m²), referenced to the loaded waterline.
#[derive(Deserialize, Serialize, Debug, Clone)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Loft {
    bands: Vec<[f64; 6]>,
    // Area weights and dimensionless waterline offsets, one side only.
    strips: Vec<[f64; 4]>,
    pub(super) keel_z: f64,
    pub(super) fingerprint: String,
}

impl Loft {
    fn valid(&self, c: &Config) -> bool {
        let mut moments = [0.; 4];
        for &[w, y, x, spread] in &self.strips {
            if w <= 0. || y <= 0. || spread <= 0. {
                return false;
            }
            moments[0] += w;
            moments[1] += w * y * y;
            moments[2] += w * x;
            moments[3] += w * (x * x + spread * spread);
        }
        if moments
            .iter()
            .zip([1., 1., 0., 1.])
            .any(|(a, b)| (a - b).abs() > 1e-9)
        {
            return false;
        }
        let mut last = -c.depth - c.span;
        let mut volume = 0.;
        let mut moment = 0.;
        for &[lo, hi, area, x, sx, sy] in &self.bands {
            if (lo - last).abs() > 1e-8
                || hi <= lo
                || area <= 0.
                || sx <= 0.
                || sy <= 0.
                || x.abs() + sx > c.length / 2.
                || sy > c.beam / 2.
            {
                return false;
            }
            let dv = area * (hi.min(0.) - lo.min(0.));
            volume += dv;
            moment += dv * x;
            last = hi;
        }
        self.fingerprint.len() == 64
            && self.fingerprint.bytes().all(|x| x.is_ascii_hexdigit())
            && (-c.depth - c.span..-c.depth).contains(&self.keel_z)
            && (last - c.deck).abs() < 1e-8
            && (volume * c.rho - c.mass).abs() < 1e-7
            && (moment / volume - c.cg.x).abs() < 1e-8
            && c.cg.y == 0.
    }

    fn buoyancy(&self, c: &Config, b: &State, world: &World, t: f64, up: V, f: &mut Forces) {
        // Locally horizontal water at the band midpoint. Project each column
        // onto world vertical, reversing the wet end under inversion.
        for &[lo, hi, area, x, sx, sy] in &self.bands {
            let half = (hi - lo) / 2.;
            // Four wave samples per band. Integrate each quadrant over
            // transverse strips instead of concentrating its area at one y.
            for i in [-1., 1.] {
                for j in [-1., 1.] {
                    let sample = V::new(x + i * sx, j * sy, lo + half) - c.cg;
                    let level = world.elevation(b.point(sample), t) - b.p.z;
                    for &[weight, y, offset, spread] in &self.strips {
                        let r =
                            V::new(x + sx * (offset + i * spread), j * sy * y, lo + half) - c.cg;
                        let h = level - up.dot(r);
                        f.immersed_deck |= (hi - c.deck).abs() < 1e-8 && h >= up.z * half;
                        let wet = (half + h / up.z.abs().max(1e-10)).clamp(0., 2. * half);
                        let center = r - V::Z * up.z.signum() * (half - wet / 2.);
                        f.flotation
                            .add(center, up * (c.rho * c.gravity * area * weight * wet / 4.));
                    }
                }
            }
        }
    }
}

#[derive(Deserialize, Serialize, Debug, Clone)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Config {
    pub identity: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub loft: Option<Loft>,
    pub team: bool,
    pub length: f64,
    pub beam: f64,
    pub depth: f64,
    pub deck: f64,
    pub sail: f64,
    pub aspect: f64,
    pub mast: f64,
    pub keel: f64,
    pub span: f64,
    pub rudder: f64,
    pub arm: f64,
    pub rudder_span: f64,
    pub initial: f64,
    pub reserve: f64,
    pub load: f64,
    pub hold: f64,
    pub rho: f64,
    pub air: f64,
    pub gravity: f64,
    pub slope: f64,
    pub peak: f64,
    pub cd: f64,
    pub efficiency: f64,
    pub broadside: f64,
    pub foil_limit: f64,
    pub tilt: f64,
    pub vertical: f64,
    pub plant_step: f64,
    pub parity: f64,
    pub inertia_radii: V,
    pub damping: V,
    pub added: V,
    pub drag: V,
    pub heave_damping: f64,
    pub waterplane: f64,
    pub keel_x: f64,
    pub sail_rate: f64,
    pub rudder_rate: f64,
    pub range_m: f64,
    pub latency_ms: u64,
    pub false_alarm: f64,
    pub visibility: f64,
    pub near_m: f64,
    pub sample_period_s: u64,
    pub sample_width_m: f64,
    pub cell_m: f64,
    pub control_ms: u64,
    pub mass: f64,
    pub cg: V,
    #[serde(skip)]
    pub layout: Option<Rig>,
    #[serde(skip)]
    pub transverse: Option<(f64, f64)>,
    #[serde(skip)]
    pub span_strips: usize,
    #[serde(skip)]
    pub section: Option<super::section::Section>,
    #[serde(skip)]
    pub(super) water: Option<super::ingress::Ballast>,
    #[serde(skip)]
    pub(super) hydro: Option<(V, f64, f64)>,
}
impl Config {
    pub fn valid(&self) -> bool {
        (match &self.loft {
            None => self.identity == "NR-01" && self.team && self.draft() < self.depth,
            Some(h) => self.identity == "SC-01-H1" && !self.team && h.valid(self),
        }) && self.control_ms == 100
            && self.sample_period_s > 0
            && self.initial > self.reserve
            && self.inertia_radii.min_element() > 0.
            && self.drag.min_element() >= 0.
            && self.damping.min_element() >= 0.
            && self.added.min_element() >= 0.
            && [
                self.mass,
                self.length,
                self.beam,
                self.depth,
                self.deck,
                self.sail,
                self.keel,
                self.span,
                self.rudder,
                self.arm,
                self.aspect,
                self.rudder_span,
                self.air,
                self.rho,
                self.gravity,
                self.load,
                self.hold,
                self.reserve,
                self.cell_m,
                self.sail_rate,
                self.rudder_rate,
                self.efficiency,
                self.peak,
                self.slope,
                self.foil_limit,
                self.broadside,
                self.waterplane,
                self.vertical,
                self.tilt,
                self.near_m,
                self.plant_step,
                self.heave_damping,
                self.cd,
                self.parity,
                self.sample_width_m,
            ]
            .iter()
            .all(|v| *v > 0.)
    }
    // Use the same static polar interpolation when tabulating installation
    // coefficients and integrating the plant. Only the latter knows the
    // actual wind, heel, immersion and attachment history.
    fn section_load(
        &self,
        section: &super::section::Section,
        rig: &Rig,
        wind: V,
        trim: f64,
        roll: f64,
        attachment: f64,
        lift_scale: f64,
        mut force: V,
        mut torque: f64,
    ) -> (V, f64, super::section::Sample) {
        let c = self;
        let chord = (c.sail / c.aspect).sqrt();
        let mut sample = section.sample(wind, trim, roll, chord);
        if section.flow.is_some() {
            // High incidence: signed normal pressure and profile drag.
            // Reattachment after an edge exchange takes approximately
            // one convective time. Never carry lift through broadside.
            let u = wind.with_z(0.);
            let normal = V::new(-trim.sin(), trim.cos(), 0.);
            force = lift_scale
                * 0.5
                * c.air
                * c.sail
                * u.length()
                * (normal * (c.broadside * u.dot(normal)) + c.cd * u);
            torque = mast_moment(wind, force, trim, chord, rig);
            sample.recovery_rate = (sample.weight - attachment) * (u.length() / chord).min(40.);
            sample.weight = sample.weight.min(attachment);
        }
        let (air, moment) = sample.load(wind, trim, chord, rig.pivot, c.air * c.sail);
        force = force.lerp(lift_scale * air, sample.weight);
        torque += sample.weight * (lift_scale * moment - torque);
        if let Some(h) = section.installation {
            torque += chord * h.shaft_y * (trim.cos() * force.x + trim.sin() * force.y);
        }
        (force, torque, sample)
    }

    /// Tabulate static upright wing forces and shaft moment in the encoder
    /// frame, indexed by relative wind direction. No simulated state enters.
    pub(super) fn appendages(
        &self,
        slope: f32,
        speed: f64,
    ) -> Result<blue_sailing::stability::Appendages, &'static str> {
        let section = self.section.as_ref().ok_or("Missing wing polar")?;
        let rig = self.layout.as_ref().ok_or("Missing wing layout")?;
        if section.flow.is_none()
            || section.installation.is_none()
            || (section.neutral() - PI / 2.).abs() > 1e-6
            || self.transverse.is_some()
        {
            return Err("Moment forecast requires transverse V2 polar");
        }
        Ok(blue_sailing::stability::Appendages {
            wing: core::array::from_fn(|i| {
                let (y, x) = (2. * i as f64 - 180.).to_radians().sin_cos();
                let wind = V::new(x * speed, y * speed, 0.);
                let (f, m, _) = self.section_load(
                    section,
                    rig,
                    wind,
                    section.neutral(),
                    0.,
                    1.,
                    1.,
                    V::ZERO,
                    0.,
                );
                [f.x, f.y, m].map(|v| (v / speed.powi(2)) as f32)
            }),
            water: (0.5 * self.rho * self.rudder) as f32,
            lift_limit: self.foil_limit as f32,
            induced: (self.rudder / (PI * self.efficiency * self.rudder_span.powi(2))) as f32,
            broadside: self.broadside as f32,
            slope,
        })
    }

    pub fn draft(&self) -> f64 {
        self.mass / (self.rho * self.length * self.beam * self.waterplane)
    }
    pub fn rig(&self) -> V {
        V::new(
            self.mast,
            0.,
            self.deck + 0.5 * (self.sail * self.aspect).sqrt(),
        ) - self.cg
    }
}

#[derive(Clone, Copy, Default, Serialize, Debug)]
pub struct Load {
    pub force: V,
    pub moment: V,
}
impl Load {
    pub(super) fn add(&mut self, point: V, f: V) {
        self.force += f;
        self.moment += point.cross(f);
    }
}
#[derive(Default, Serialize, Debug)]
pub struct Forces {
    /// Integrated wetted area fraction before ventilation, for scoring only.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub rudder_wet: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub storm: Option<super::storm::Loads>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub section: Option<super::section::Sample>,
    pub sail: Load,
    pub keel: Load,
    pub rudder: Load,
    pub hull: Load,
    pub flotation: Load,
    pub gravity: Load,
    pub total: Load,
    pub immersed_deck: bool,
}
#[derive(Clone, Copy)]
pub struct State {
    attachment: f64,
    pub p: V,
    pub q: Q,
    pub v: V,
    pub w: V,
    pub sail: f64,
    pub rudder: f64,
    pub wh: f64,
    pub az: f64,
}
struct Rate {
    recovery: f64,
    dp: V,
    dv: V,
    dw: V,
    ds: f64,
    dr: f64,
    power: f64,
    motion: Motion,
    az: f64,
}

pub struct Plant<'a> {
    pub c: &'a Config,
    pub world: &'a World,
    pub lift_scale: f64,
    pub drag_scale: f64,
}
fn foil(flow: V, chord: f64, area: f64, aspect: f64, air: bool, c: &Config) -> V {
    let u = flow.with_z(0.);
    let speed = u.length();
    if speed < 1e-8 {
        return V::ZERO;
    }
    let alpha = (-u.y).atan2(-u.x) - chord;
    let (rho, slope, limit, cd0) = if air {
        (c.air, c.slope, c.peak, c.cd)
    } else {
        (c.rho, 4.4, c.foil_limit, 0.012)
    };
    let cl = (0.5 * slope * (2. * alpha).sin()).clamp(-limit, limit);
    let cd = cd0 + cl * cl / (PI * c.efficiency * aspect) + c.broadside * alpha.sin().powi(4);
    0.5 * rho * area * speed * (cd * u + cl * V::Z.cross(u))
}

impl State {
    /// Physical angle of the directed chord, including the fixed mount.
    pub fn chord_angle(&self, c: &Config) -> f64 {
        self.sail
            + if c.transverse.is_some() {
                PI / 2.
            } else {
                c.section.as_ref().map_or(0., |s| s.neutral())
            }
    }
    pub fn angles(&self) -> (f64, f64, f64) {
        self.q.to_euler(EulerRot::ZYX)
    }
    pub fn ground(&self, w: &World) -> V {
        self.q * self.v + w.scenario.current
    }
    pub fn point(&self, r: V) -> V {
        self.p + self.q * r
    }
    pub fn apparent(&self, r: V, world: &World, t: f64) -> V {
        self.q.conjugate() * (world.wind(self.point(r), t) - self.ground(world)) - self.w.cross(r)
    }
    fn integrate(&self, rate: &Rate, omega: V, dt: f64) -> Self {
        Self {
            attachment: (self.attachment + dt * rate.recovery).clamp(0., 1.),
            p: self.p + dt * rate.dp,
            q: (self.q * Q::from_scaled_axis(dt * omega)).normalize(),
            v: self.v + dt * rate.dv,
            w: self.w + dt * rate.dw,
            sail: self.sail + dt * rate.ds,
            rudder: self.rudder + dt * rate.dr,
            wh: (self.wh - dt * rate.power / 3600.).max(0.),
            az: rate.az,
        }
    }
}
impl Plant<'_> {
    pub fn initial(&self) -> State {
        let s = &self.world.scenario;
        State {
            attachment: 1.,
            q: Q::from_rotation_z(s.heading),
            p: V::Z * self.c.cg.z,
            v: V::X * s.launch_speed,
            w: V::ZERO,
            // Preserve the supplied undirected launch line. Map it to the
            // reachable half-turn. A zero launch selects the nearer neutral.
            sail: if self.c.transverse.is_some()
                || self.c.section.as_ref().is_some_and(|p| p.neutral() != 0.)
            {
                if s.launch_trim == 0. {
                    0.
                } else {
                    (s.launch_trim - s.launch_trim.signum() * PI / 2.).clamp(-1.57, 1.57)
                }
            } else {
                s.launch_trim
            },
            rudder: 0.,
            az: 0.,
            wh: if s.fault == FaultCase::Reserve {
                self.c.reserve + 0.035
            } else {
                self.c.initial
            },
        }
    }
    pub fn loads(&self, b: &State, t: f64) -> Forces {
        let c = self.c;
        let world = self.world;
        let up = b.q.conjugate() * V::Z;
        let mut f = Forces::default();
        f.gravity.force = -up * c.mass * c.gravity;
        if let Some(water) = c.water {
            f.gravity.add(water.arm, -up * water.kg * c.gravity);
        }
        let mut wet_body = 1.;
        if let Some(sea) = &world.sea {
            wet_body = sea.hull(c, b, world, t, up, &mut f);
        } else if let Some(h) = &c.loft {
            h.buoyancy(c, b, world, t, up, &mut f);
        } else {
            // Six wall-sided columns. The displacement centroid is trimmed under the
            // native CG. Local clipped water height changes force AND its moment arm.
            let draft = c.draft();
            let area = c.length * c.beam * c.waterplane / 6.;
            for i in [-1., 0., 1.] {
                for j in [-1., 1.] {
                    let r = V::new(i * c.length / 3., j * c.beam * 0.29, -c.cg.z);
                    let p = b.point(r);
                    let eta = world.elevation(p, t);
                    let h = eta - p.z;
                    f.immersed_deck |= h >= c.deck;
                    let wet = (draft + h).clamp(0., draft + c.deck);
                    f.flotation.add(
                        r + V::Z * (0.5 * wet - draft),
                        up * (c.rho * c.gravity * area * wet),
                    );
                }
            }
        }
        let sample = world.sample(b.p, t);
        let water = b.q.conjugate() * (sample.orbital + world.shear(b.p, sample.height)) - b.v;
        f.hull.force += wet_body
            * (self.drag_scale * c.drag * water * water.abs() + V::Z * c.heave_damping * water.z);
        f.hull.moment -= wet_body * c.damping * b.w;
        if let Some((arm, cd_area, wave_drag)) = c.hydro {
            // Face load and wave encounter resistance in body coordinates.
            let point = b.point(arm);
            let wave = world.sample(point, t);
            if wave.height > point.z {
                let flow = b.q.conjugate() * wave.orbital - b.v - b.w.cross(arm);
                f.hull
                    .add(arm, 0.5 * c.rho * cd_area * flow.length() * flow);
            }
            let orbital = (b.q.conjugate() * sample.orbital).x;
            f.hull.force.x -= wave_drag * c.drag.x * b.v.x * orbital.abs();
        }
        if c.span_strips > 0 && world.sea.is_none() {
            // Relative acceleration term for the existing diagonal added
            // mass. Buoyancy already accounts for wave elevation.
            f.hull.force += c.mass * c.added * (b.q.conjugate() * sample.accel);
        }
        let r = c.rig();
        let wind = b.apparent(r, world, t);
        let trim = b.chord_angle(c);
        let mut force = self.lift_scale * foil(wind, trim, c.sail, c.aspect, true, c);
        let mut torque = 0.;
        if let Some((pivot, scale)) = c.transverse {
            torque = shaft_moment(wind, force, trim, (c.sail / c.aspect).sqrt(), pivot, scale);
        } else if let Some(rig) = &c.layout {
            let chord = (c.sail / c.aspect).sqrt();
            torque = mast_moment(wind, force, trim, chord, rig);
            if let Some(section) = &c.section {
                let sample;
                (force, torque, sample) = c.section_load(
                    section,
                    rig,
                    wind,
                    trim,
                    b.angles().2,
                    b.attachment,
                    self.lift_scale,
                    force,
                    torque,
                );
                f.section = Some(sample);
            }
        }
        f.sail.add(r, force);
        f.sail.moment.z += torque;
        if let Some(sea) = &world.sea {
            let exposed = sea.rig(c, b, world, t, up, &mut f);
            f.sail.force *= exposed;
            f.sail.moment *= exposed;
            sea.storm_loads(c, b, world, t, up, &mut f);
        }
        for (surface, x, span, area, chord, z) in [
            (
                &mut f.keel,
                c.keel_x,
                c.span,
                c.keel,
                0.,
                c.loft
                    .as_ref()
                    .map_or(-c.depth - 0.5 * c.span, |h| h.keel_z),
            ),
            (
                &mut f.rudder,
                -c.arm,
                c.rudder_span,
                c.rudder,
                -b.rudder,
                -c.depth - 0.5 * c.rudder_span,
            ),
        ] {
            if c.span_strips > 0 {
                // Preserve full area and first moment with linear strip
                // weights. Clip each strip at its local wave tangent.
                let n = c.span_strips as f64;
                let dz = span / n;
                let middle = -c.depth - span * 0.5;
                let variance = (span * span - dz * dz) / 12.;
                for i in 0..c.span_strips {
                    let offset = (i as f64 + 0.5) * dz - 0.5 * span;
                    let weight = (1. + offset * (z - middle) / variance) / n;
                    let r = V::new(x, 0., middle + offset) - c.cg;
                    let p = b.point(r);
                    let wave = world.sample(p, t);
                    let projection = (V::Z - wave.slope).dot(b.q * V::Z);
                    let wet = (0.5 + (wave.height - p.z) / (dz * projection.abs().max(1e-10)))
                        .clamp(0., 1.);
                    let full = x == -c.arm
                        && world
                            .sea
                            .as_ref()
                            .and_then(|s| s.trial.stability)
                            .is_some_and(|t| t.fully_wet);
                    let wet = if full { 1. } else { wet };
                    if x == -c.arm
                        && world
                            .sea
                            .as_ref()
                            .is_some_and(|s| s.trial.stability.is_some())
                    {
                        *f.rudder_wet.get_or_insert(0.) += weight * wet;
                    }
                    let r = r - V::Z * (projection.signum() * 0.5 * dz * (1. - wet));
                    let flow = b.q.conjugate() * (wave.orbital + world.shear(p, wave.height))
                        - b.v
                        - b.w.cross(r);
                    let authority = world.sea.as_ref().map_or(1., |s| {
                        let i = usize::from(x == -c.arm);
                        (1. - 0.78 * if full { 0. } else { s.carry.vent[i] })
                            * (1. - s.carry.weed * if i == 1 { 0.6 } else { 0.2 })
                    });
                    surface.add(
                        r,
                        foil(
                            flow,
                            chord,
                            area * weight * wet * authority,
                            span * span / area,
                            false,
                            c,
                        ),
                    );
                }
                continue;
            }
            let r = V::new(x, 0., z) - c.cg;
            let p = b.point(r);
            let wave = world.sample(p, t);
            let fraction = if c.loft.is_some() {
                (c.depth + span + z) / span
            } else {
                0.5
            };
            let immersion = ((wave.height - p.z) / span + fraction).clamp(0., 1.);
            let flow = b.q.conjugate() * wave.orbital - b.v - b.w.cross(r);
            surface.add(
                r,
                foil(flow, chord, area * immersion, span * span / area, false, c),
            );
        }
        if let Some(sea) = &world.sea {
            let weeds = sea.trial.weed_area_m2 * sea.carry.weed;
            let a = V::new(-c.arm, 0.03, -c.depth - 0.5 * c.rudder_span) - c.cg;
            let flow = water - b.w.cross(a);
            f.rudder.add(a, 0.5 * c.rho * weeds * flow.length() * flow);
        }
        for load in [f.gravity, f.flotation, f.hull, f.sail, f.keel, f.rudder] {
            f.total.force += load.force;
            f.total.moment += load.moment;
        }
        f
    }
    /// Proper acceleration in FLU at the sensor. Reevaluate loads at the
    /// exact capture boundary. The currently achieved controls set forces,
    /// while actuator commands affect only their later rates of change.
    pub fn specific_force(&self, b: &State, t: f64, lever: V) -> V {
        let rate = self.rate(b, t, None);
        let cg = rate.dv + b.w.cross(b.v) + b.q.conjugate() * (V::Z * self.c.gravity);
        cg + rate.dw.cross(lever) + b.w.cross(b.w.cross(lever))
    }

    fn rate(&self, b: &State, t: f64, cmd: Option<Output>) -> Rate {
        let c = self.c;
        let loads = self.loads(b, t);
        let f = loads.total;
        let mut m = c.mass * (V::ONE + c.added);
        let mut inertia = c.mass * c.inertia_radii * c.inertia_radii;
        if let Some(water) = c.water {
            m += V::splat(water.kg);
            inertia += water.inertia;
        }
        if let Some(sea) = &self.world.sea {
            m += V::splat(sea.carry.water_kg + sea.carry.wing_kg);
            inertia += V::new(1., 1., 0.)
                * sea.carry.wing_kg
                * (c.deck + (c.sail * c.aspect).sqrt() - c.cg.z).powi(2);
        }
        let (dv, dw) = if let Some(s) = loads.storm {
            let sea = self.world.sea.as_ref().unwrap();
            let mass =
                c.mass + sea.carry.water_kg + sea.carry.wing_kg + c.water.map_or(0., |w| w.kg);
            s.accelerations(b, mass, inertia, f)
        } else {
            let momentum = m * b.v;
            (
                (f.force - b.w.cross(momentum)) / m,
                (f.moment - b.w.cross(inertia * b.w) - b.v.cross(momentum)) / inertia,
            )
        };
        let jam = self.world.scenario.fault;
        let stuck =
            matches!(jam, FaultCase::Stuck | FaultCase::Combined) && t >= self.world.scenario.onset;
        // Disabled drives hold achieved angle. No fictitious successful depowering.
        let (s, r) = cmd.map_or((b.sail, b.rudder), |o| (o.sail as f64, o.rudder as f64));
        // Conservative non-backdriving drive study. Hold if available torque
        // cannot overcome the opposing signed load, even without a jam.
        let blocked = c
            .section
            .as_ref()
            .and_then(|p| p.installation)
            .is_some_and(|h| {
                let torque = (loads.sail.moment - c.rig().cross(loads.sail.force)).z;
                h.friction - (s - b.sail).signum() * torque >= h.rating
            });
        let ds = if stuck || blocked {
            0.
        } else {
            ((s - b.sail) / 0.18).clamp(-c.sail_rate, c.sail_rate)
        };
        let dr = ((r - b.rudder) / 0.12).clamp(-c.rudder_rate, c.rudder_rate);
        let motion = Motion {
            ds,
            dr,
            shaft: (loads.sail.moment - c.rig().cross(loads.sail.force)).z,
            rudder_normal: loads
                .rudder
                .force
                .dot(V::new(b.rudder.sin(), b.rudder.cos(), 0.)),
            stalled: (stuck || blocked) && (s - b.sail).abs() > 0.01,
        };
        Rate {
            recovery: loads.section.map_or(0., |a| a.recovery_rate),
            dp: b.ground(self.world),
            dv,
            dw,
            az: (b.q * (dv + b.w.cross(b.v))).z,
            ds,
            dr,
            motion,
            power: if cmd.is_some() { c.load } else { c.hold },
        }
    }
    pub fn advance(&self, b: State, t: f64, dt: f64, cmd: Option<Output>) -> (State, Motion) {
        let half = b.integrate(&self.rate(&b, t, cmd), b.w, dt * 0.5);
        let mid = self.rate(&half, t + dt * 0.5, cmd);
        (b.integrate(&mid, half.w, dt), mid.motion)
    }

    /// Shaft load is the external aerodynamic moment, positive in
    /// increasing encoder radians. Do not turn torque saturation in the
    /// reference motor into an imposed jam in a replay.
    pub fn demand(&self, angle: f64, t: f64, cmd: Option<Output>, load: f64) -> [f64; 4] {
        let s = &self.world.scenario;
        let jam = matches!(s.fault, FaultCase::Stuck | FaultCase::Combined) && t >= s.onset;
        [
            cmd.map_or(angle, |u| u.sail as f64),
            load,
            u8::from(cmd.is_some()) as f64,
            u8::from(jam) as f64,
        ]
    }

    /// Predict the shaft angle at the aerodynamic midpoint on a private
    /// drive copy. Only the corrected full step advances energy, timers,
    /// thermal state and actuator motion on the realized trajectory.
    pub fn advance_worm(
        &self,
        b: State,
        t: f64,
        dt: f64,
        cmd: Option<Output>,
        drive: &mut super::worm::Drive,
        mut helm: Option<(&mut super::worm::Drive, f64)>,
    ) -> (
        State,
        Motion,
        super::worm::Interval,
        Option<super::worm::Interval>,
    ) {
        let helm_demand = |motion: Motion, hinge: f64| {
            [
                cmd.map_or(b.rudder, |u| u.rudder as f64),
                motion.hinge(self.c, hinge)
                    - self.world.sea.as_ref().map_or(0., |s| {
                        s.carry.weed
                            * 0.18
                            * (cmd.map_or(0., |u| u.rudder as f64 - b.rudder) * 50.).tanh()
                    }),
                u8::from(cmd.is_some()) as f64,
                0.,
            ]
        };
        let initial = self.rate(&b, t, cmd);
        let mut half = b.integrate(&initial, b.w, dt * 0.5);
        let mut predictor = *drive;
        predictor.advance(self.demand(b.sail, t, cmd, initial.motion.shaft), dt * 0.5);
        half.sail = predictor.angle;
        if let Some((h, fraction)) = &mut helm {
            let mut predictor = **h;
            predictor.advance(helm_demand(initial.motion, *fraction), dt * 0.5);
            half.rudder = predictor.angle;
        }
        // Diagnostic only. Keep motor accounting live as a shadow load
        // (ineligible for endurance credit). Never energize a denied command.
        let ideal = cmd.filter(|_| {
            self.world
                .sea
                .as_ref()
                .and_then(|s| s.trial.stability)
                .is_some_and(|trial| trial.instant)
        });
        if let Some(u) = ideal {
            half.sail = u.sail as f64;
            half.rudder = u.rudder as f64;
        }
        let mut mid = self.rate(&half, t + dt * 0.5, cmd);
        let steering = helm.map(|(h, fraction)| {
            let draw = h.advance(helm_demand(mid.motion, fraction), dt);
            if let Some(u) = ideal {
                h.angle = u.rudder as f64;
            }
            mid.dr = (h.angle - b.rudder) / dt;
            mid.motion.dr = mid.dr;
            draw
        });
        let draw = drive.advance(self.demand(b.sail, t + dt * 0.5, cmd, mid.motion.shaft), dt);
        if let Some(u) = ideal {
            drive.angle = u.sail as f64;
        }
        mid.ds = (drive.angle - b.sail) / dt;
        mid.motion.ds = mid.ds;
        mid.motion.stalled = draw.stall;
        let mut next = b.integrate(&mid, half.w, dt);
        next.sail = drive.angle;
        (next, mid.motion, draw, steering)
    }
}

#[test]
fn plate_moment_symmetry_and_axis_transfer() {
    let rig = Rig {
        mast: 0.,
        arm: 0.5,
        pivot: 0.5,
        keel_x: 0.,
        cg_x: 0.,
        pressure_scale: 1.,
        torque_nm: 1.5,
        high_rudder_rad: 0.45,
    };
    let alpha = 0.18;
    assert!((pressure_fraction(alpha) - pressure_fraction(-alpha)).abs() < 1e-12);
    assert!((pressure_fraction(alpha) + pressure_fraction(alpha + PI)).abs() < 1e-12);
    assert!(pressure_fraction(PI / 2.).abs() < 1e-12);
    let f = V::new(2., -4., 0.);
    let wind = V::new(-5., -1., 0.);
    let moment = mast_moment(wind, f, 0., 0.4, &rig);
    assert!(moment < 0.);
    assert!((moment + mast_moment(wind.with_y(1.), f.with_y(4.), 0., 0.4, &rig)).abs() < 1e-12);
    // Translating the pivot by +10% chord with a stationary wing must
    // preserve total moment about the original origin.
    let moved = Rig { pivot: 0.6, ..rig };
    assert!((0.04 * f.y + mast_moment(wind, f, 0., 0.4, &moved) - moment).abs() < 1e-12);
}
