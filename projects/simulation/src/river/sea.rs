//! SC-01 unreleased Gorge study. Physical state is owned by the environment,
//! never by a controller boot epoch. Only sensor packets cross that boundary.
use super::{
    displacement as cad,
    plant::{Config, Forces, State},
    world::{uniform, World},
    Job,
};
use glam::{DQuat as Q, DVec3 as V};
use serde::{Deserialize, Serialize};
use std::f64::consts::{FRAC_PI_2, PI, TAU};

#[derive(Clone, Copy, Debug, Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Exposure {
    pub water_kg: f64,
    pub wing_kg: f64,
    pub wet: f64,
    pub weed: f64,
    pub film: f64,
    pub dirt: f64,
    pub vent: [f64; 2],
    pub age_ms: u64,
}
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq)]
pub enum Start {
    Established,
    Drift,
    Feather,
    Inverted,
}
#[derive(Clone, Copy, Debug, Deserialize, Serialize, PartialEq)]
pub enum Sensor {
    Legacy,
    Raw,
    Motion,
    Corrected,
}
/// One dry installed load, resolved from the native component ledger. CG and
/// equilibrium waterplane are both relative to the K1 construction origin.
/// Live carried water is outside this record and is still added by the plant.
#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Installed {
    pub identity: String,
    pub span_m: f64,
    pub mass_kg: f64,
    pub cg_m: V,
    pub inertia_radii_m: V,
    pub waterline_m: f64,
    pub pitch_deg: f64,
    pub ledger_sha256: String,
}

impl Installed {
    /// Maximum depth below the construction origin along a rotated vertical.
    /// CAD envelopes include the outer shoe and every possible R1 shaft angle.
    fn below_origin(up: V) -> f64 {
        super::underbody::BOXES
            .iter()
            .map(|x| {
                let axis = |k: usize| -up[k] * x[if up[k] >= 0. { k } else { k + 3 }];
                axis(0) + axis(1) + axis(2)
            })
            .fold(f64::NEG_INFINITY, f64::max)
    }
    /// Admission is based only on the selected installation and its static
    /// trim. Never use a future wave or physical truth to grant a sortie.
    pub(super) fn draft_floor(&self) -> f64 {
        let up = Q::from_rotation_y(self.pitch_deg.to_radians()).conjugate() * V::Z;
        let draft = self.waterline_m + Self::below_origin(up);
        if self.identity == "SC-01-PV2-960-BLANK" {
            draft.max(super::underbody::BLANK_FLOOR)
        } else {
            draft
        }
    }
    /// Truth scorer only. z is the actual CG altitude in the undisturbed
    /// water frame. Attitude and heave are therefore each applied once.
    pub(super) fn actual_draft(&self, orientation: Q, z: f64) -> f64 {
        let up = orientation.conjugate() * V::Z;
        Self::below_origin(up) + up.dot(self.cg_m) - z
    }
    fn valid(&self, span: f64, shoulder: (f64, f64)) -> bool {
        let fit = match self.identity.as_str() {
            "COMPACT-STUDY" => (0.72..=0.96).contains(&span) && shoulder == (0., 0.),
            "SC-01-PV2-960" | "SC-01-PV2-960-BLANK" => span == 0.96 && shoulder == (0., 0.),
            "SC-01-PV2-720" => span == 0.72 && shoulder == (0.025, 0.035),
            _ => false,
        };
        let d = self.inertia_radii_m * self.inertia_radii_m;
        // These are numerical support checks, not a design mass allocation.
        fit && span == self.span_m
            && self.ledger_sha256.len() == 64
            && self.ledger_sha256.bytes().all(|b| b.is_ascii_hexdigit())
            && (15.0..=35.).contains(&self.mass_kg)
            && self.cg_m.is_finite()
            && self.cg_m.abs().cmple(V::new(0.3, 0.08, 0.3)).all()
            && self.inertia_radii_m.is_finite()
            && self.inertia_radii_m.min_element() > 0.04
            && self.inertia_radii_m.max_element() < 1.
            && 2. * d.max_element() <= d.element_sum()
            && self.pitch_deg.abs() <= 8.
            && self.waterline_m - 0.66 * self.pitch_deg.to_radians().sin().abs() > -0.105
            && self.waterline_m + 0.66 * self.pitch_deg.to_radians().sin().abs() < 0.125
    }
    fn mass_properties(&self, deck: f64) -> (f64, V, V) {
        (
            self.mass_kg,
            self.cg_m + V::Z * (deck - 0.125),
            self.inertia_radii_m,
        )
    }
    pub(super) fn cg_above_water(&self) -> f64 {
        let (s, c) = self.pitch_deg.to_radians().sin_cos();
        self.cg_m.z * c - self.cg_m.x * s - self.waterline_m
    }
}

fn installed<'de, D: serde::Deserializer<'de>>(d: D) -> Result<Option<Installed>, D::Error> {
    // Absent means the historical control. A supplied null is a broken
    // installation request and must never silently switch to that control.
    Installed::deserialize(d).map(Some)
}

#[derive(Clone, Debug, Deserialize, Serialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Trial {
    #[serde(
        default,
        deserialize_with = "installed",
        skip_serializing_if = "Option::is_none"
    )]
    pub installed: Option<Installed>,
    /// Compact loft quadrature in the same construction frame and order
    /// as the CAD cells. Disallow substitution on all production fits.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub study_cells: Option<Vec<[f64; 7]>>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub storm: Option<super::storm::Trial>,
    pub cad: String,
    pub start: Start,
    pub fine: bool,
    pub forcing: bool,
    pub sensor: Sensor,
    /// Absent retains the original study's sensor and correction policy.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub wind_head: Option<super::wind_head::Backend>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub wind_integrity: Option<blue_sailing::sonic::Integrity>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub roll_observer: Option<blue_sailing::roll::Calibration>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub stability: Option<blue_sailing::stability::Trial>,
    pub adaptive: bool,
    pub depower: bool,
    pub foul: bool,
    #[serde(default)]
    pub carry: Exposure,
    pub span_m: f64,
    pub installed_span_m: f64,
    pub intermediate_span_m: f64,
    pub short_span_m: f64,
    pub rig_mass_kg: f64,
    pub sealed_fraction: f64,
    pub tip_kg: f64,
    pub rig_datum_m: f64,
    pub drain_s: f64,
    pub deck_capacity_kg: f64,
    pub retained_kg: f64,
    pub ventilation_s: f64,
    pub impact_cd: f64,
    pub shear_per_s: f64,
    pub turbulence: f64,
    pub ramp_s: f64,
    pub wake_m: f64,
    pub rain: f64,
    pub spray_per_s: f64,
    pub shed_s: f64,
    pub weed_area_m2: f64,
    pub film_hours: f64,
    pub dry_s: f64,
    pub path_gain_uncertainty: f64,
    pub encoder_bias_rad: f64,
    pub lash_rad: f64,
    pub attempt_j: f64,
    pub gust_mps: f64,
    pub gust_trim_rad: f64,
    pub recovery_deg: f64,
    pub target_angle_deg: f64,
    pub target_speed_mps: f64,
    pub target_speed_fraction: f64,
    pub target_response_s: f64,
}
#[derive(Clone, Debug)]
pub struct Sea {
    pub trial: Trial,
    pub carry: Exposure,
    pub seed: u64,
    pub contact: bool,
    pub spray: u32,
    pub submerged_ms: u64,
    pub shaft_rate: f64,
}
impl Sea {
    pub fn install(j: &Job, c: &mut Config) -> Result<Self, &'static str> {
        let p = j.sea.as_deref().unwrap();
        let e = p.carry;
        let compact = p
            .installed
            .as_ref()
            .is_some_and(|l| l.identity == "COMPACT-STUDY");
        let variant = compact && p.stability.is_some_and(|t| t.reach.is_some());
        if compact != p.study_cells.is_some()
            || compact
                && (p.stability.is_none() || p.storm.is_some() || j.integrated.is_none() || p.fine)
            || p.study_cells.as_ref().is_some_and(|cells| {
                let volume: f64 = cells.iter().map(|a| a[3]).sum();
                !(1..=4096).contains(&cells.len())
                    || volume * c.rho <= p.installed.as_ref().map_or(0., |l| l.mass_kg)
                    || volume > c.length * c.beam * (c.depth + c.span + c.deck)
                    || cells.iter().any(|a| {
                        a.iter().any(|x| !x.is_finite())
                            || a[0].abs() > c.length / 2.
                            || a[1].abs() > c.beam / 2.
                            || a[2] > 0.125
                            || a[2] < 0.125 - c.deck - c.depth - c.span
                            || a[3..].iter().any(|x| *x <= 0.)
                            || a[3] > a[4] * a[5] * a[6] + 1e-10
                    })
            })
        {
            return Err("Compact study requires an isolated integrated pilot");
        }
        if let Some(trial) = p.stability {
            if !trial.valid()
                || p.sensor != Sensor::Corrected
                || p.installed.is_none()
                || p.start != Start::Established
                || j.policy != "economy"
                || j.sensor.is_none()
                || j.reach.is_none()
                || c.control_ms != trial.profile.step_ms
                || j.leg.is_some()
                || j.h1_steering.is_none()
                || j.section
                    .as_ref()
                    .is_none_or(|s| (s.neutral() - FRAC_PI_2).abs() > 0.001)
            {
                return Err("Invalid stability experiment");
            }
        }
        if let Some(cal) = p.roll_observer {
            if !cal.valid()
                || p.sensor != Sensor::Corrected
                || p.storm.is_some()
                || !p.installed.as_ref().is_some_and(|fit| {
                    matches!(
                        fit.identity.as_str(),
                        "SC-01-PV2-960" | "SC-01-PV2-960-BLANK" | "COMPACT-STUDY"
                    )
                })
            {
                return Err("Invalid roll observer fit");
            }
        }
        if let Some(w) = p.wind_integrity {
            if !w.valid()
                || p.sensor != Sensor::Corrected
                || p.installed.is_none()
                || !variant && p.span_m != p.intermediate_span_m
                || p.recovery_deg != 20.
                || p.gust_mps <= 0.
                || !p.depower
            {
                return Err("Invalid wind integrity trial");
            }
        }
        if p.wind_head.is_some() && (p.sensor == Sensor::Legacy || p.installed.is_none()) {
            return Err("W1G firmware requires an installed acoustic head");
        }
        if j.integrated.is_none()
            || j.sensor.is_none()
            || j.span_strips.is_none()
            || c.loft.is_none()
            || p.cad != cad::CAD
            || !(0.0..=0.25).contains(&p.path_gain_uncertainty)
            || j.section
                .as_ref()
                .is_none_or(|s| s.version != 2 || s.neutral() == 0.)
            || (!j.changes.is_empty() && p.start == Start::Inverted)
            || p.installed_span_m != 1.2
            || p.intermediate_span_m != 0.96
            || p.short_span_m != 0.72
            || !variant
                && ![p.installed_span_m, p.intermediate_span_m, p.short_span_m].contains(&p.span_m)
            || !(0.5..=2.).contains(&p.rig_mass_kg)
            || j.leg.is_some() && p.start == Start::Inverted
            || if variant {
                !(0.045..=0.165).contains(&c.mast)
            } else {
                (c.mast - 0.105).abs() > 1e-6 || compact && p.span_m != p.intermediate_span_m
            }
            || (c.sail - 0.4).abs() > 1e-6
            || (c.aspect - 3.6).abs() > 1e-6
            || [
                p.sealed_fraction,
                p.rain,
                e.wet,
                e.weed,
                e.film,
                e.dirt,
                e.vent[0],
                e.vent[1],
            ]
            .iter()
            .any(|x| !(0.0..=1.).contains(x))
            || [p.drain_s, p.ventilation_s, p.shed_s, p.film_hours, p.dry_s]
                .iter()
                .any(|x| !(0.05..=1e5).contains(x))
            || [
                p.tip_kg,
                p.rig_datum_m,
                p.deck_capacity_kg,
                p.retained_kg,
                p.impact_cd,
                p.shear_per_s,
                p.turbulence,
                p.ramp_s,
                p.wake_m,
                p.spray_per_s,
                p.weed_area_m2,
                p.encoder_bias_rad.abs(),
                p.lash_rad,
                p.attempt_j,
                p.gust_mps,
                p.gust_trim_rad,
                p.recovery_deg,
                e.water_kg,
                e.wing_kg,
            ]
            .iter()
            .zip([
                0.3, 1.4, 3., 1., 3., 0.8, 0.35, 30., 0.15, 10., 0.06, 0.15, 0.08, 0.1, 30., 0.5,
                45., 3., 1.,
            ])
            .any(|(&v, max)| !(0.0..=max).contains(&v))
            || e.age_ms > 1_000_000_000_000
            || p.target_response_s != 1.
            || p.target_angle_deg != 5.
            || p.target_speed_mps != 0.5
            || p.target_speed_fraction != 0.05
        {
            return Err("Invalid SC-01 Gorge trial, geometry or exposure");
        }
        let z0 = p.rig_datum_m + c.deck - 0.125;
        let ratio = p.span_m / p.installed_span_m;
        let z1 = cad::HEAD[3] + c.deck - 0.125 + p.span_m - p.installed_span_m;
        let z2 = c.deck + (z0 - c.deck) * ratio;
        let remain = p.rig_mass_kg - p.tip_kg;
        let dz = (p.tip_kg * (z1 - z0) + remain * (z2 - z0)) / c.mass;
        let dr = (p.tip_kg * (z1 - c.cg.z).powi(2) + remain * (z2 - c.cg.z).powi(2)
            - p.rig_mass_kg * (z0 - c.cg.z).powi(2))
            / c.mass
            - dz * dz;
        c.sail *= ratio;
        c.aspect *= ratio;
        c.cg.z += dz;
        c.inertia_radii.x = (c.inertia_radii.x.powi(2) + dr).sqrt();
        c.inertia_radii.y = (c.inertia_radii.y.powi(2) + dr).sqrt();
        if let Some(storm) = &p.storm {
            storm.install(c, j)?;
        }
        if let Some(load) = &p.installed {
            let shoulder = p.storm.map_or((0., 0.), |s| (s.radius_m, s.vertical_m));
            if !load.valid(p.span_m, shoulder) {
                return Err("Invalid SC-01 installed load, trim or shoulder");
            }
            // Span and shoulder geometry stay active. Replace the old rig
            // point masses and any analytical shoulder mass exactly once.
            (c.mass, c.cg, c.inertia_radii) = load.mass_properties(c.deck);
        }
        Ok(Self {
            trial: p.clone(),
            carry: e,
            seed: j.seed,
            contact: false,
            spray: 0,
            submerged_ms: 0,
            shaft_rate: 0.,
        })
    }
    pub fn launch(&self, c: &Config, b: &mut State, w: &World) {
        let wave = w.sample(V::ZERO, 0.);
        let normal = (V::Z - wave.slope).normalize();
        let mut q = Q::from_rotation_arc(V::Z, normal) * b.q;
        if self.trial.start == Start::Inverted {
            q *= Q::from_rotation_x(self.trial.storm.map_or(PI, |x| x.inverted_deg.to_radians()));
        }
        b.p.z = wave.height + c.cg.z * normal.z;
        if self.trial.start == Start::Inverted {
            b.p.z = wave.height + c.deck - c.cg.z - 0.045;
        } else if let Some(load) = &self.trial.installed {
            q *= Q::from_rotation_y(load.pitch_deg.to_radians());
            b.p.z = wave.height + load.cg_above_water() / normal.z;
        }
        b.q = q;
        if self.trial.start == Start::Drift {
            b.v = V::ZERO;
        }
        b.v += q.conjugate() * wave.orbital;
        if self.trial.start == Start::Feather {
            let u = b.apparent(c.rig(), w, 0.);
            let a = u.y.atan2(u.x);
            b.sail = (a.rem_euclid(PI) - FRAC_PI_2).clamp(-1.57, 1.57);
        }
    }
    pub fn gust(&self, wind: V, p: V, t: f64) -> V {
        let d = wind.normalize_or_zero();
        let mut v = V::ZERO;
        for j in 0..5 {
            let k = TAU / (4. * 2f64.powi(j));
            let phi = k
                * ((p.dot(d) - wind.length() * t) + 0.43 * p.dot(V::Z.cross(d)) + 0.7 * p.z)
                + TAU * uniform(self.seed, 1050, j as u64);
            v += V::new(
                phi.sin(),
                0.68 * (1.1 * phi).cos(),
                0.32 * (1.7 * phi).sin(),
            ) * (1.3f64.powi(j) / 5.);
        }
        v * (wind.length() * self.trial.turbulence)
    }
    pub fn update(&mut self, c: &Config, b: &State, h: [f64; 5], contact: bool, ms: u64) {
        let p = &self.trial;
        let e = &mut self.carry;
        let dt = ms as f64 * 0.001;
        let [deck, tip, keel, rudder, crest] = h;
        let over = (deck / 0.08).clamp(0., 1.);
        e.water_kg = relax(
            e.water_kg,
            p.deck_capacity_kg * over,
            dt,
            if over > 0. { 0.25 } else { p.drain_s },
        );
        e.wing_kg = relax(
            e.wing_kg,
            if tip >= 0. { p.retained_kg } else { 0. },
            dt,
            if tip >= 0. { 0.5 } else { p.drain_s },
        );
        for (vent, d) in e.vent.iter_mut().zip([keel, rudder]) {
            *vent = relax(
                *vent,
                ((0.03 - d) / 0.08).clamp(0., 1.),
                dt,
                if d < 0. { 0.08 } else { p.ventilation_s },
            );
        }
        if tip >= 0. {
            self.submerged_ms += ms;
        }
        if p.foul {
            let bucket = e.age_ms / 50;
            let event = |stream| uniform(self.seed, stream, bucket);
            if e.age_ms % 50 < ms {
                let spray = p.spray_per_s * (over + crest + 0.25 * p.rain);
                if event(2000) < 1. - (-0.05 * spray).exp() {
                    self.spray += 1;
                    e.wet = (e.wet + 0.2 + 0.65 * event(2001)).min(1.);
                    e.dirt = (e.dirt + 0.004 * event(2002)).min(1.);
                }
            }
            if tip >= 0. {
                e.wet = 1.;
            }
            let pooling = 1. + 2. * (-((b.angles().2.abs() - 0.148) / 0.06).powi(2)).exp();
            e.wet = relax(e.wet, p.rain * 0.18, dt, p.dry_s * pooling);
            if contact && !self.contact {
                e.weed = (e.weed + 0.3 + 0.7 * event(2003)).min(1.);
            }
            if !contact {
                e.weed *= (-dt * (0.1 + b.v.length() / c.length) / p.shed_s).exp();
            }
            e.film = relax(e.film, 1., dt, p.film_hours * 3600.);
            e.dirt = relax(e.dirt, 0., dt, 3600. / (0.1 + p.rain));
        }
        self.contact = contact;
        e.age_ms += ms;
    }
}
fn relax(x: f64, target: f64, dt: f64, tau: f64) -> f64 {
    x + (target - x) * (-(-dt / tau).exp_m1())
}

/// Local tangent integration over weighted CAD cells. Four distributed stations
/// retain wave phase and orbital acceleration differences across the waterplane.
impl Sea {
    pub fn hull(&self, c: &Config, b: &State, w: &World, t: f64, up: V, f: &mut Forces) -> f64 {
        let p = &self.trial;
        let e = &self.carry;
        let scales = if p.study_cells.is_some() {
            (c.length / 1.32, c.beam / 0.38)
        } else {
            (1., 1.)
        };
        let mut sites = std::array::from_fn::<_, 4, _>(|i| {
            let r = V::new(
                scales.0 * if i & 1 == 0 { -0.29 } else { 0.29 },
                scales.1 * if i & 2 == 0 { -0.095 } else { 0.095 },
                0.,
            ) - c.cg;
            let a = b.point(r);
            let s = w.sample(a, t);
            (r, s.height - a.z, b.q.conjugate() * (V::Z - s.slope), s)
        });
        let cells: &[[f64; 7]] =
            p.study_cells
                .as_deref()
                .unwrap_or(if p.fine { &cad::FINE } else { &cad::BODY });
        let mut kinematics = [(V::ZERO, V::ZERO); 4];
        if p.storm.is_some() {
            f.storm.get_or_insert_with(Default::default).min_effective_g = c.gravity;
            for (field, (point, _, _, s)) in kinematics.iter_mut().zip(&sites) {
                *field = (
                    b.q.conjugate() * s.accel,
                    b.q.conjugate() * (s.orbital + w.shear(b.point(*point), s.height)),
                );
            }
        }
        let mut volume = 0.;
        for &[x, y, z, dv, dx, dy, dz] in cells {
            let r = V::new(x, y, z + c.deck - 0.125) - c.cg;
            let i = usize::from(x > 0.) + 2 * usize::from(y > 0.);
            let (o, h, n, _) = &sites[i];
            let dist = h - n.dot(r - *o);
            let width = V::new(dx, dy, dz);
            let extent = (*n * width).length().max(1e-8);
            let wet = (0.5 + dist / extent).clamp(0., 1.);
            if wet > 0. {
                let a = r - *n * width * width * (0.5 * (1. - wet) / extent);
                f.flotation.add(a, up * (c.rho * c.gravity * dv * wet));
                if let (Some(storm), Some(loads)) = (p.storm.as_ref(), f.storm.as_mut()) {
                    loads.submerged(
                        c,
                        storm,
                        a,
                        c.rho * dv * wet,
                        kinematics[i].0,
                        kinematics[i].1,
                    );
                }
                volume += dv * wet;
            }
        }
        let wet = (c.rho * volume / c.mass).clamp(0., 1.);
        for (r, h, n, s) in &mut sites {
            let rel = b.q.conjugate() * (s.orbital + w.shear(b.point(*r), s.height))
                - b.v
                - b.w.cross(*r);
            let local = ((*h + c.depth) / (c.depth + 0.03)).clamp(0., 1.);
            let slam = n.dot(rel).max(0.);
            let entry = (1. - ((*h + c.depth) / 0.065).abs()).max(0.);
            let area = c.length * c.beam * c.waterplane * 0.25;
            let pressure = 0.5 * c.rho * area * p.impact_cd * entry * slam * slam;
            let over = (*h - n.z * c.deck).max(0.);
            f.immersed_deck |= over > 0.;
            if let Some(storm) = f.storm.as_mut() {
                storm.max_slope = storm.max_slope.max(s.slope.length());
                storm.min_effective_g = storm.min_effective_g.min(c.gravity + s.accel.z);
                let normal = n.normalize_or_zero();
                let surface = if n.z >= 0. { -c.depth } else { c.deck };
                let head = (*h - surface * n.z) / n.length();
                let contact = (*r) + V::Z * surface;
                let speed = normal.dot(rel - b.w.cross(V::Z * surface)).max(0.);
                let impact = 0.5
                    * c.rho
                    * area
                    * normal.z.abs()
                    * p.impact_cd
                    * speed
                    * speed
                    * (1. - (head / 0.065).abs()).max(0.);
                f.hull.add(contact, normal * impact);
            } else {
                f.hull.add(
                    *r,
                    up * pressure + local * 0.25 * c.mass * c.added * (b.q.conjugate() * s.accel),
                );
            }
            let ww = rel * V::new(1., 1., 0.);
            f.hull.add(
                *r + V::Z * c.deck,
                0.5 * c.rho * c.beam * 0.25 * over.min(0.1) * ww * ww.length(),
            );
        }
        f.gravity.add(
            V::new(-0.08, 0., c.deck) - c.cg,
            -up * (c.gravity * e.water_kg),
        );
        f.hull.moment -= wet * c.damping * b.w * b.w.abs() * 0.35;
        wet
    }
    pub fn rig(&self, c: &Config, b: &State, w: &World, t: f64, up: V, f: &mut Forces) -> f64 {
        let span = (c.sail * c.aspect).sqrt();
        let n = if self.trial.fine { 16 } else { 8 };
        let q = Q::from_rotation_z(b.chord_angle(c));
        let axis = q * V::Y;
        let head = V::new(c.mast, 0., c.deck + span + 0.062) - c.cg;
        f.gravity.add(head, -up * c.gravity * self.carry.wing_kg);
        let mut air = 0.;
        let mut air_z = 0.;
        for i in 0..=n {
            let tip = i == n;
            let dim = if tip { cad::HEAD } else { cad::WING };
            let dz = if tip { 0.06 } else { (span - 0.006) / n as f64 };
            let z = if tip {
                dim[3] - 0.125 + span - self.trial.installed_span_m
            } else {
                0.006 + dz * (i as f64 + 0.5)
            };
            let r = V::new(c.mast, 0., c.deck + z) - c.cg + q * V::new(dim[1] - 0.105, dim[2], 0.);
            let a = b.point(r);
            let elev = w.elevation(a, t);
            let wet = (0.5
                + (elev - a.z) / ((up.z * dz).hypot(up.dot(q * V::X) * 0.24).max(0.035)))
            .clamp(0., 1.);
            if !tip {
                air += 1. - wet;
                air_z += z * (1. - wet);
            }
            if wet == 0. {
                continue;
            }
            let scale = if tip {
                1.
            } else {
                (span - 0.006) / (self.trial.installed_span_m - 0.006)
            };
            let vol = dim[0] * scale * self.trial.sealed_fraction / if tip { 1. } else { n as f64 };
            f.flotation.add(r, up * c.rho * c.gravity * vol * wet);
            let sample = w.sample(a, t);
            let rel = b.q.conjugate() * (sample.orbital + w.shear(a, elev)) - b.v - b.w.cross(r);
            let area = if tip { 0.003 } else { c.sail / n as f64 };
            let normal = rel.dot(axis);
            let drag = axis * (normal * normal.abs()) + 0.04 * rel * rel.length();
            f.hull.add(r, 0.5 * c.rho * wet * area * drag);
        }
        // Lift acts at the centroid of the exposed span. Moving it vertically
        // changes roll and pitch but does not alter the shaft torque.
        if air > 0. {
            f.sail.moment += V::Z.cross(f.sail.force) * (air_z / air - span / 2.);
        }
        air / n as f64
    }
}
pub fn exposure(c: &Config, b: &State, w: &World, t: f64) -> [f64; 5] {
    let depth = |x, z| {
        let a = b.point(V::new(x, 0., z) - c.cg);
        w.elevation(a, t) - a.z
    };
    let s = w.sample(b.p, t);
    [
        depth(0.34, c.deck).max(depth(-0.34, c.deck)),
        depth(c.mast, c.deck + (c.sail * c.aspect).sqrt() + 0.062),
        depth(c.keel_x, -c.depth),
        depth(-c.arm, -c.depth),
        ((s.slope.length() - 0.14) * 4.).clamp(0., 1.),
    ]
}

#[derive(Default, Serialize)]
pub struct WindScore {
    pub accepted: u64,
    pub beyond_target: u64,
    pub sum_angle_deg: f64,
    pub sum_abs_speed: f64,
    pub sum_apparent_deg: f64,
    pub sum_speed_bias: f64,
    pub low_confidence: u64,
    #[serde(skip)]
    last: Option<u64>,
}
impl WindScore {
    pub fn measure(
        &mut self,
        e: &super::integrated::Equipment,
        input: &blue_sailing::Receiver,
        p: &Trial,
    ) {
        let Some(s) = input.sonic.solution else {
            return;
        };
        let Some((ms, wind, app)) = e.reference else {
            return;
        };
        if input.sonic.alternate_ms == Some(s.ms) || s.ms != ms || self.last == Some(ms) {
            return;
        }
        self.last = Some(ms);
        let err = |a: f32, w: V| {
            let d = a as f64 - (-w.y).atan2(-w.x);
            d.sin().atan2(d.cos()).to_degrees().abs()
        };
        let angle = err(s.wind_from, wind);
        let speed = wind.with_z(0.).length();
        let bias = s.speed as f64 - speed;
        self.accepted += 1;
        self.low_confidence += u64::from(s.confidence < 0.5);
        self.beyond_target += u64::from(
            angle > p.target_angle_deg
                || bias.abs() > p.target_speed_mps.max(p.target_speed_fraction * speed),
        );
        self.sum_angle_deg += angle;
        self.sum_apparent_deg += err(s.apparent, app);
        self.sum_abs_speed += bias.abs();
        self.sum_speed_bias += bias;
    }
}

#[derive(Default, Serialize)]
pub struct Domain {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub storm: Option<super::storm::Summary>,
    pub stop: Option<&'static str>,
    pub knockdown_ms: Option<u64>,
    pub inversion_ms: Option<u64>,
    pub recovered_ms: Option<u64>,
    pub first_unsupported_ms: Option<u64>,
    pub unsupported_ms: u64,
    pub first_event: Option<serde_json::Value>,
    pub peak_speed: f64,
    pub max_rate: f64,
    #[serde(skip)]
    last: Option<(u64, Forces)>,
    #[serde(skip)]
    upright: Option<u64>,
}
impl Domain {
    pub fn track(&mut self, plant: &super::Plant, b: &State, tilt: f64, t: u64, j: &Job) {
        let finite = b.w.is_finite()
            && b.p.is_finite()
            && b.v.is_finite()
            && b.q.is_finite()
            && tilt.is_finite()
            && b.wh.is_finite();
        self.peak_speed = self.peak_speed.max(b.v.length());
        self.max_rate = self.max_rate.max(b.w.length());
        let cause = if !finite {
            Some("nonfinite")
        } else if b.v.length() > 10. {
            Some("speed")
        } else if tilt > 1.1 {
            Some("tilt")
        } else {
            None
        };
        if let Some(reason) = cause {
            if self.first_event.is_none() {
                self.first_event = Some(
                    serde_json::json!({"reason":reason,"ms":t,"previous":self.last,"velocity":b.v,"omega":b.w,"tilt":tilt}),
                );
            }
            if reason != "tilt" || j.sea.is_none() || j.leg.is_some() {
                self.stop = Some(reason);
            }
        }
        if !finite {
            return;
        }
        if tilt > 1.1 {
            self.knockdown_ms.get_or_insert(t);
        }
        if tilt > PI * 0.83 {
            self.inversion_ms.get_or_insert(t);
        }
        if self.knockdown_ms.is_some()
            && j.sea
                .as_ref()
                .is_some_and(|p| tilt < p.recovery_deg.to_radians())
        {
            if t >= *self.upright.get_or_insert(t) + 2000 {
                self.recovered_ms.get_or_insert(t);
            }
        } else {
            self.upright = None;
        }
        if t % 50 == 0 {
            let f = plant.loads(b, t as f64 * 0.001);
            if let (Some(loads), Some(sea)) = (f.storm.as_ref(), j.sea.as_ref()) {
                let report = self.storm.get_or_insert_with(Default::default);
                report.capture(plant, b, t, tilt, loads, sea.recovery_deg);
            }
            if let Some((prev, old)) = &self.last {
                if old.section.is_some_and(|s| !s.supported) {
                    self.unsupported_ms += t - prev;
                }
            }
            if f.section.is_some_and(|s| !s.supported) {
                self.first_unsupported_ms.get_or_insert(t);
            }
            self.last = Some((t, f));
        }
    }
}

#[cfg(test)]
mod installed_tests {
    use super::*;
    #[derive(Deserialize)]
    struct Request {
        #[serde(default, deserialize_with = "installed")]
        installed: Option<Installed>,
    }

    fn sample() -> Installed {
        Installed {
            identity: "SC-01-PV2-960".into(),
            span_m: 0.96,
            mass_kg: 25.,
            cg_m: V::new(-0.08, 0.001, -0.09),
            inertia_radii_m: V::new(0.32, 0.43, 0.34),
            pitch_deg: -2.,
            waterline_m: -0.01,
            ledger_sha256: "4d".repeat(32),
        }
    }

    #[test]
    fn absent_record_and_malformed_record_are_distinct() {
        assert!(serde_json::from_str::<Request>("{}")
            .unwrap()
            .installed
            .is_none());
        for text in [r#"{"installed":null}"#, r#"{"installed":{}}"#] {
            assert!(serde_json::from_str::<Request>(text).is_err());
        }
    }
    #[test]
    fn heel_pitch_and_heave_use_one_undisturbed_datum() {
        let mut load = sample();
        let pitch = load.pitch_deg.to_radians();
        let orientation = Q::from_rotation_y(pitch);
        let z = load.cg_above_water();
        assert!((load.actual_draft(orientation, z) - load.draft_floor()).abs() < 1e-12);
        let pose = Q::from_rotation_x(0.16) * orientation;
        let depth = load.actual_draft(pose, z);
        assert!((depth - load.actual_draft(pose, z - 0.08) + 0.08).abs() < 1e-12);
        assert!((depth - load.draft_floor()).abs() > 1e-5);
        load.pitch_deg = 0.;
        load.identity = "SC-01-PV2-960-BLANK".into();
        assert!(load.valid(0.96, (0., 0.)));
        assert!(!load.valid(0.72, (0.025, 0.035)));
        assert_eq!(load.draft_floor(), crate::underbody::BLANK_FLOOR);
    }
    #[test]
    fn one_shipset_one_collar_and_one_datum_correction() {
        let mut load = sample();
        for reef in [false, true] {
            let shoulder = if reef {
                load.span_m = 0.72;
                load.identity = "SC-01-PV2-720".into();
                (0.025, 0.035)
            } else {
                (0., 0.)
            };
            assert!(load.valid(load.span_m, shoulder));
            assert!(!load.valid(1.2, shoulder));
            assert!(!load.valid(load.span_m, (0.05, 0.05)));
            let (mass, center, radii) = load.mass_properties(0.147);
            assert_eq!(mass, 25.);
            assert_eq!(radii, load.inertia_radii_m);
            assert!((center.z + 0.068).abs() < 1e-12);
            let normal = Q::from_rotation_y(load.pitch_deg.to_radians()).conjugate() * V::Z;
            assert!(
                (load.cg_above_water() - normal.dot(load.cg_m) + load.waterline_m).abs() < 1e-12
            );
        }
        assert!(!load.valid(0.72, (0., 0.)));
    }
    #[test]
    fn reject_outside_hydro_and_inconsistent_radii() {
        for bad in [
            Installed {
                mass_kg: f64::NAN,
                ..sample()
            },
            Installed {
                pitch_deg: 12.,
                ..sample()
            },
            Installed {
                waterline_m: 0.124,
                ..sample()
            },
            Installed {
                inertia_radii_m: V::new(0.05, 0.05, 0.41),
                ..sample()
            },
            Installed {
                ledger_sha256: String::new(),
                ..sample()
            },
        ] {
            assert!(!bad.valid(0.96, (0., 0.)));
        }
    }
}
