//! SC-01 diagnostic rough-water model. The added inertia and drag estimates
//! are sensitivity inputs. No mission release is permitted for these profiles.
use super::{
    plant::{Config, Forces, Load, State},
    sea::{Sea, Start},
    world::World,
    Job,
};
use glam::DVec3 as V;
use serde::{Deserialize, Serialize};
use std::f64::consts::PI;

#[derive(Clone, Copy, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Trial {
    pub straight_m: f64,
    pub center_x_m: f64,
    pub toe_m: f64,
    pub shell_gap_m: f64,
    pub radius_m: f64,
    pub vertical_m: f64,
    pub foam_density: f64,
    pub mount_kg: f64,
    pub normal_cd: f64,
    pub axial_cd: f64,
    pub air_cd: f64,
    /// Port, starboard. The jacket and hydrodynamic drag remain after loss.
    pub retained: [f64; 2],
    /// A sensitivity factor on the incident pressure-gradient load only.
    pub incident: f64,
    pub inverted_deg: f64,
}

impl Trial {
    // Stations on the long axis of each capsule. The skin is below the
    // existing PV deck, with no panel credit or deck volume substitution.
    fn center(&self, c: &Config) -> V {
        V::new(
            self.center_x_m,
            0.5 * c.beam + self.shell_gap_m + self.radius_m,
            self.toe_m + self.vertical_m + c.deck - 0.125,
        )
    }
    fn volume(&self) -> f64 {
        PI * self.radius_m * self.vertical_m * (self.straight_m + 4. * self.radius_m / 3.)
    }
    pub fn install(&self, c: &mut Config, j: &Job) -> Result<(), &'static str> {
        let a = self.center(c);
        let r = self.radius_m;
        let l = self.straight_m;
        if j.leg.is_some()
            || j.sea
                .as_ref()
                .is_none_or(|s| ![s.short_span_m, s.intermediate_span_m].contains(&s.span_m))
            || ![0., 0.025, 0.035, 0.05, 0.065].contains(&r)
            || !(self.vertical_m == r || r > 0. && self.vertical_m == 0.035)
            || self.toe_m != -0.007
            || self.center_x_m != -0.06
            || self.shell_gap_m != 0.004
            || l != 0.64
            || a.z + self.vertical_m >= c.deck
            || a.x.abs() + 0.5 * l + r > 0.5 * c.length
            || !(15.0..=90.).contains(&self.foam_density)
            || !(0.1..=1.).contains(&self.mount_kg)
            || !(0.1..=2.).contains(&self.normal_cd)
            || !(0.05..=1.).contains(&self.axial_cd)
            || !(0.1..=2.).contains(&self.air_cd)
            || !(0.0..=1.5).contains(&self.incident)
            || self.retained.iter().any(|x| !(0.0..=1.).contains(x))
            || !(150.0..=180.).contains(&self.inverted_deg.abs())
            || (j.sea.as_ref().unwrap().start == Start::Inverted
                && !j.ingress.as_ref().is_some_and(|i| i.unpowered))
        {
            return Err("Invalid storm experiment or attempted release");
        }
        if r == 0. {
            return Ok(());
        }
        // Distributed foam and an installation allowance lumped symmetrically
        // at the shoulders. Preserve parallel-axis shifts of the baseline.
        let m = c.mass;
        let foam = 2. * self.foam_density * self.volume();
        let mass = foam + self.mount_kg;
        let d = a.with_y(0.) - c.cg;
        let mut inertia = c.inertia_radii * c.inertia_radii * m;
        inertia += m * mass / (m + mass) * (V::splat(d.length_squared()) - d * d);
        inertia += mass * a.y.powi(2) * V::new(1., 0., 1.);
        let cap = 4. * r / (3. * l + 4. * r);
        let transverse = (1. - cap) * r * r / 4. + cap * r * r / 5.;
        let vertical = transverse * (self.vertical_m / r).powi(2);
        let longitudinal =
            (1. - cap) * l * l / 12. + cap * (l * l / 4. + 3. * l * r / 8. + r * r / 5.);
        inertia +=
            foam * V::new(
                transverse + vertical,
                longitudinal + vertical,
                longitudinal + transverse,
            ) + self.mount_kg * 0.17f64.powi(2) * V::new(0., 1., 1.);
        c.mass += mass;
        c.cg += d * mass / c.mass;
        c.inertia_radii = (inertia / c.mass).map(f64::sqrt);
        Ok(())
    }

    pub fn beam(&self, c: &Config) -> f64 {
        if self.radius_m == 0. {
            c.beam
        } else {
            2. * (self.center(c).y + self.radius_m)
        }
    }
}

// Circular segment below d = water head / projected normal. The first
// moment towards the dry side is negative. Return fraction and centroid.
fn segment(r: f64, d: f64) -> (f64, f64) {
    if d <= -r {
        return (0., 0.);
    }
    if d >= r {
        return (1., 0.);
    }
    let x = d / r;
    let a = (1. - x * x).max(0.).sqrt();
    let theta = (-x).acos();
    let area = theta + x * a;
    if area < 1e-10 {
        return (0., 0.);
    }
    (area / PI, -2. * r * a * a * a / (3. * area))
}

#[derive(Default, Clone, Copy, Debug, Serialize)]
pub struct Loads {
    pub incident: Load,
    pub collars: Load,
    pub wet_l: [f64; 2],
    pub mount_n: [f64; 2],
    pub mast_root_nm: f64,
    pub max_slope: f64,
    pub min_effective_g: f64,
    #[serde(skip)]
    wet_mass: f64,
    #[serde(skip)]
    orbital: V,
    #[serde(skip)]
    local_added: V,
    #[serde(skip)]
    angular_added: V,
}

impl Loads {
    /// Accumulate displaced-fluid pressure-gradient and local added mass.
    /// Pressure acts on the immersed volume at the wet first moment. Added
    /// mass uses a diagonal approximation with separate angular inertia.
    pub fn submerged(&mut self, c: &Config, trial: &Trial, r: V, dm: f64, acc: V, orbital: V) {
        self.incident.add(r, dm * trial.incident * acc);
        self.orbital += dm * orbital;
        self.wet_mass += dm;
        self.add_inertia(r, dm * c.added, acc);
    }
    fn add_inertia(&mut self, r: V, ma: V, acc: V) {
        self.incident.add(r, ma * acc);
        self.local_added += ma;
        self.angular_added += V::new(
            ma.y * r.z * r.z + ma.z * r.y * r.y,
            ma.x * r.z * r.z + ma.z * r.x * r.x,
            ma.x * r.y * r.y + ma.y * r.x * r.x,
        );
    }
    /// Rigid momentum references mean current. The hydrodynamic momentum
    /// references the local wave velocity. This removes a spurious yaw/heel
    /// couple on a body translating with the wave orbital motion.
    pub fn accelerations(&self, b: &State, mass: f64, inertia: V, f: Load) -> (V, V) {
        let a = self.local_added;
        let u = if self.wet_mass > 1e-9 {
            self.orbital / self.wet_mass
        } else {
            V::ZERO
        };
        let rel = b.v - u;
        let ir = inertia + self.angular_added;
        let dv =
            (f.force - b.w.cross(mass * b.v + a * rel) - a * b.w.cross(u)) / (V::splat(mass) + a);
        let dw = (f.moment - b.w.cross(ir * b.w) - rel.cross(a * rel)) / ir;
        (dv, dw)
    }
}

impl Sea {
    pub fn storm_loads(&self, c: &Config, b: &State, w: &World, t: f64, up: V, f: &mut Forces) {
        let Some(p) = &self.trial.storm else { return };
        let s = f.storm.as_mut().unwrap();
        let a = p.center(c) - c.cg;
        let r = p.radius_m;
        let n = if self.trial.fine { 12 } else { 6 };
        let l = p.straight_m;
        let h = n / 3;
        // Integrate the cylinder with n strips, and each hemisphere with
        // n/3 strips. Preserve exact displaced volume on every refinement.
        for side in 0..2 {
            if r == 0. {
                break;
            }
            let mut reaction = V::ZERO;
            let sign = if side == 0 { 1. } else { -1. };
            for i in -h..n + h {
                let (x, dx, r2) = if (0..n).contains(&i) {
                    (l * ((i as f64 + 0.5) / n as f64 - 0.5), l / n as f64, r * r)
                } else {
                    let j = if i < 0 { -i - 1 } else { i - n };
                    let dx = r / h as f64;
                    let d = (j as f64 + 0.5) * dx;
                    (
                        (0.5 * l + d) * if i < 0 { -1. } else { 1. },
                        dx,
                        r * r - d * d - dx * dx / 12.,
                    )
                };
                let radius = r2.sqrt();
                let arm = V::new(a.x + x, sign * a.y, a.z);
                let point = b.point(arm);
                let sample = w.sample(point, t);
                // Map the ellipse to a circle before clipping, and map the
                // centroid back. Reuse the exact same axes for projected drag.
                let ratio = p.vertical_m / r;
                let scale = V::new(0., 1., ratio);
                let normal = (b.q.conjugate() * (V::Z - sample.slope)) * scale;
                let (wet, offset) = segment(
                    radius,
                    (sample.height - point.z) / normal.length().max(1e-10),
                );
                let dv = PI * r2 * dx * ratio;
                let axis = normal.normalize_or_zero() * scale;
                let width = |v: V| v.z.hypot(v.y * ratio);
                let air = b.apparent(arm, w, t).with_x(0.);
                let airborne =
                    0.5 * c.air * p.air_cd * (1. - wet) * 2. * radius * dx * width(air) * air;
                s.collars.add(arm, airborne);
                reaction += airborne;
                if wet == 0. {
                    continue;
                }
                let o = arm + axis * offset;
                let vol = dv * wet;
                s.wet_l[side] += vol * 1000.;
                let dm = c.rho * vol * p.retained[side];
                let water = b.q.conjugate() * (sample.orbital + w.shear(point, sample.height));
                let relative = water - b.v - b.w.cross(o);
                let accel = b.q.conjugate() * sample.accel;
                let cross = relative.with_x(0.);
                let drag = 0.5
                    * c.rho
                    * wet
                    * (2. * radius * dx * p.normal_cd * cross * width(cross)
                        + V::X
                            * p.axial_cd
                            * relative.x
                            * relative.x.abs()
                            * (PI * r * p.vertical_m * dv / p.volume()));
                let pressure = dm * (up * c.gravity + p.incident * accel);
                s.collars.add(o, pressure + drag);
                // Slender elliptical strips. The added inertia normal to
                // each axis scales with the square of the perpendicular radius.
                let ma = V::new(0., ratio, 1. / ratio) * dm;
                s.add_inertia(o, ma, accel);
                reaction += pressure + drag + ma * accel;
            }
            s.mount_n[side] = reaction.length();
        }
        s.mast_root_nm = (f.sail.moment - (V::new(c.mast, 0., c.deck) - c.cg).cross(f.sail.force))
            .with_z(0.)
            .length();
        f.hull.force += s.incident.force + s.collars.force;
        f.hull.moment += s.incident.moment + s.collars.moment;
    }
}

/// Observations at 50 ms boundaries. Keep the first excursion, the last
/// sustained recovery and its persistence separate from controller authority.
#[derive(Default, Serialize)]
pub struct Summary {
    pub loaded_kg: f64,
    pub beam_m: f64,
    pub mount_n: [f64; 2],
    pub mast_root_nm: f64,
    pub max_slope: f64,
    pub nonpositive_g_ms: u64,
    pub inverted_ms: u64,
    pub deck_awash_ms: u64,
    pub upright_ms: u64,
    pub final_tilt_rad: f64,
    pub final_freeboard_m: f64,
    pub min_freeboard_m: f64,
    pub tilts: u32,
    pub wet_l: [f64; 2],
    #[serde(skip)]
    over: bool,
}
impl Summary {
    pub fn capture(
        &mut self,
        plant: &super::Plant,
        b: &State,
        t: u64,
        tilt: f64,
        s: &Loads,
        recovery: f64,
    ) {
        let c = plant.c;
        let p = plant.world.sea.as_ref().unwrap().trial.storm.unwrap();
        self.loaded_kg = c.mass;
        self.beam_m = p.beam(c);
        let mut fb = f64::INFINITY;
        for x in [-0.34, 0., 0.34] {
            let a = b.point(V::new(x, 0., c.deck) - c.cg);
            fb = fb.min(a.z - plant.world.elevation(a, t as f64 * 0.001));
        }
        self.min_freeboard_m = if t == 0 {
            fb
        } else {
            self.min_freeboard_m.min(fb)
        };
        self.final_freeboard_m = fb;
        self.final_tilt_rad = tilt;
        self.mast_root_nm = self.mast_root_nm.max(s.mast_root_nm);
        self.max_slope = self.max_slope.max(s.max_slope);
        for side in 0..2 {
            self.mount_n[side] = self.mount_n[side].max(s.mount_n[side]);
            self.wet_l[side] = self.wet_l[side].max(s.wet_l[side]);
        }
        self.tilts += u32::from(!self.over && tilt > 1.1);
        self.over = tilt > 1.1;
        if t > 0 {
            self.nonpositive_g_ms += 50 * u64::from(s.min_effective_g <= 0.);
            self.inverted_ms += 50 * u64::from(tilt > PI * 0.83);
            self.deck_awash_ms += 50 * u64::from(fb < 0.);
            self.upright_ms = if tilt < recovery.to_radians() {
                self.upright_ms + 50
            } else {
                0
            };
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn wet_area_and_first_moment() {
        assert_eq!(segment(0.05, -0.05), (0., 0.));
        assert_eq!(segment(0.05, 0.05), (1., 0.));
        let (a, h) = segment(0.08, 0.);
        assert_eq!(a, 0.5);
        assert!((h + 4. * 0.08 / (3. * PI)).abs() < 1e-12);
        for d in -99..=99 {
            let (a, x) = segment(1., d as f64 / 100.);
            let (b, y) = segment(1., -d as f64 / 100.);
            assert!((a + b - 1.).abs() < 1e-12);
            assert!((x * a - y * b).abs() < 1e-12);
        }
    }
}
