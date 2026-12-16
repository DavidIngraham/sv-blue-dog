//! V1 equipment-bus model. Sun position is held over a reach. The hull's
//! attitude and the directed shaft orientation change on every control tick.
use super::plant::{Config, State};
use blue_sailing::{Mode, Output};
use glam::{DVec2 as P, DVec3 as V};
use serde::{Deserialize, Serialize};

#[derive(Serialize, Deserialize, Clone)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Budget {
    version: u8,
    solar: bool,
    capacity_wh: f64,
    charge_w: f64,
    charge: f64,
    discharge: f64,
    loss_w: f64,
    rail_efficiency: f64,
    compute_w: f64,
    compute_peak_w: f64,
    pub(super) perception_w: f64,
    pub(super) services_w: f64,
    payload_w: f64,
    transmission: f64,
    no_load_w: f64,
    pub(super) driver_w: f64,
    hold_w: f64,
    rudder_hold: f64,
    pub(super) hinge: f64,
    pub(super) friction: f64,
    shaft_radius: f64,
    panel_area: f64,
    solar_support_w: f64,
    efficiency: f64,
    irradiance: f64,
    strip_length: f64,
    inboard: f64,
    sun_azimuth: f64,
    sun_elevation: f64,
    pub(super) moving_rad_s: f64,
}
impl Budget {
    pub fn valid(&self, c: &Config) -> bool {
        self.version == 1
            && self.capacity_wh >= c.initial
            && self.compute_peak_w >= self.compute_w
            && [
                self.rail_efficiency,
                self.transmission,
                self.charge,
                self.discharge,
                self.efficiency,
            ]
            .iter()
            .all(|x| *x > 0. && *x <= 1.)
            && [
                self.charge_w,
                self.loss_w,
                self.compute_w,
                self.perception_w,
                self.services_w,
                self.payload_w,
                self.no_load_w,
                self.driver_w,
                self.hold_w,
                self.rudder_hold,
                self.hinge,
                self.friction,
                self.solar_support_w,
                self.inboard,
                self.moving_rad_s,
            ]
            .iter()
            .all(|x| *x >= 0.)
            && (0.0..=1500.).contains(&self.irradiance)
            && (-90.0..=90.).contains(&self.sun_elevation)
            && (0.0..=360.).contains(&self.sun_azimuth)
            && self.strip_length > 0.
            && self.strip_length <= c.length
            && self.panel_area > 0.
            && self.inboard + self.panel_area / (2. * self.strip_length) <= c.beam * 0.5
            && self.shaft_radius > 0.
            && self.hinge <= 1.
            && self.moving_rad_s > 0.
    }
    /// Direct beam only. Azimuth clockwise from north, elevation from
    /// horizon. Return unshaded bus W and blocked fraction. Back face
    /// and night give zero, irrespective of pitch or roll.
    fn beam(&self, c: &Config, b: &State) -> (f64, f64) {
        if !self.solar || self.irradiance == 0. || self.sun_elevation <= 0. {
            return (0., 0.);
        }
        let (sa, ca) = self.sun_azimuth.to_radians().sin_cos();
        let (se, ce) = self.sun_elevation.to_radians().sin_cos();
        let sun = b.q.conjugate() * V::new(ce * sa, ce * ca, se);
        if sun.z <= 0. {
            return (0., 0.);
        }
        let chord = (c.sail / c.aspect).sqrt();
        let span = chord * c.aspect;
        let (s, g) = b.chord_angle(c).sin_cos();
        let local = |r: P| P::new(g * r.x + s * r.y, g * r.y - s * r.x) / chord;
        let d = local(sun.truncate() * (span / sun.z));
        let w = self.panel_area / (2. * self.strip_length);
        let mut blocked = 0;
        // Project rays from equal-area panel cells onto the wing plane.
        // The shaft and wing share a root at deck height. Include the
        // mean-line offset or the shadow will be displaced on both tacks.
        for i in 0..16 {
            for j in 0..4 {
                for sign in [-1., 1.] {
                    let p = local(P::new(
                        ((i as f64 + 0.5) / 16. - 0.5) * self.strip_length - c.mast,
                        sign * (self.inboard + w * (j as f64 + 0.5) / 4.),
                    ));
                    let nearest = p + d * (-p.dot(d) / d.length_squared().max(1e-24)).clamp(0., 1.);
                    if nearest.length_squared() <= (self.shaft_radius / chord).powi(2)
                        || shade(c, p, d)
                    {
                        blocked += 1
                    }
                }
            }
        }
        (
            self.irradiance * self.efficiency * self.panel_area * sun.z,
            blocked as f64 / 128.,
        )
    }
    fn storage(&self, net: f64) -> f64 {
        if net >= 0. {
            (net * self.charge).min(self.charge_w) - self.loss_w
        } else {
            net / self.discharge - self.loss_w
        }
    }
}

/// Intersect the ray's finite deck projection with either section skin.
/// With the proxy, the section is just the line between the two edges.
fn shade(c: &Config, p: P, d: P) -> bool {
    let origin = if let Some(r) = &c.layout {
        P::new(
            r.pivot,
            c.section
                .as_ref()
                .and_then(|a| a.installation)
                .map_or(0., |i| i.shaft_y),
        )
    } else {
        P::new(0.5, 0.)
    };
    let a = p + origin;
    let z = a + d;
    let low = a.x.min(z.x);
    let high = a.x.max(z.x);
    if high < 0. || low > 1. {
        return false;
    }
    let Some(profile) = &c.section else {
        if d.y.abs() < 1e-12 {
            return a.y.abs() < 1e-10;
        }
        let f = -a.y / d.y;
        return (0.0..=1.).contains(&f) && (0.0..=1.).contains(&(a.x + d.x * f));
    };
    let skin = &profile.shape;
    let start = skin.partition_point(|r| r[0] < low).saturating_sub(1);
    for pair in skin[start..].windows(2) {
        let [x, l, r] = pair[0];
        if x > high {
            break;
        }
        let [x1, l1, r1] = pair[1];
        // Clip the ray to this interval in x. Either endpoint inside or
        // an above-to-below crossing intersects the solid trapezoid.
        let (f, g) = if d.x.abs() < 1e-12 {
            (0., 1.)
        } else {
            let i = (x - a.x) / d.x;
            let j = (x1 - a.x) / d.x;
            (i.min(j).max(0.), i.max(j).min(1.))
        };
        if f > g || x1 <= x {
            continue;
        }
        let offsets = |t: f64| {
            let v = a + t * d;
            let u = (v.x - x) / (x1 - x);
            (v.y - (l + u * (l1 - l)), v.y - (r + u * (r1 - r)))
        };
        let (l0, r0) = offsets(f);
        let (l2, r2) = offsets(g);
        if l0.min(l2) <= 0. && r0.max(r2) >= 0. {
            return true;
        }
    }
    false
}

#[derive(Default, Clone, Copy)]
pub struct Motion {
    pub shaft: f64,
    pub rudder_normal: f64,
    pub stalled: bool,
    pub ds: f64,
    pub dr: f64,
}

#[derive(Default, Serialize, Clone, Copy)]
pub struct Watts {
    wing: f64,
    rudder: f64,
    pub(super) compute: f64,
    perception: f64,
    services: f64,
    pub(super) payload: f64,
    pub(super) support: f64,
    pub(super) safety_floor: f64,
    pub(super) bus: f64,
    unshaded: f64,
    pub(super) solar: f64,
    pub(super) battery: f64,
}
/// Integrals by dispatched mode. Include disabled intervals so each
/// per-mode sum reconciles to the full run, even after an early abort.
#[derive(Default, Serialize)]
pub struct Duties {
    sail: Duty,
    tack: Duty,
    jibe: Duty,
    avoid: Duty,
    boundary: Duty,
    disabled: Duty,
}
#[derive(Default, Serialize)]
struct Duty {
    elapsed_s: f64,
    wing_wh: f64,
    rudder_wh: f64,
}
#[derive(Default, Serialize)]
pub struct Meter {
    #[serde(skip)]
    pub duties: Duties,
    pub(super) watts: Watts,
    wh: Watts,
    shade_fraction: f64,
    peak_bus_w: f64,
    wing_rad: f64,
    rudder_rad: f64,
    wing_moving_s: f64,
    stall_s: f64,
    at_limit_s: f64,
    curtailed_wh: f64,
}
impl Meter {
    pub fn light(&mut self, p: &Budget, c: &Config, b: &State) {
        (self.watts.unshaded, self.shade_fraction) = p.beam(c, b);
        self.watts.solar = self.watts.unshaded * (1. - self.shade_fraction);
    }
    /// Integrate the achieved midpoint rate and opposing load. Absolute
    /// shaft work assumes no regeneration. Positive battery W means drain.
    pub fn step(
        &mut self,
        p: &Budget,
        c: &Config,
        m: Motion,
        cmd: Option<Output>,
        stored: f64,
        dt: f64,
        dynamic: Option<super::dynamic::Replacement>,
    ) -> f64 {
        let w = &mut self.watts;
        let v = m.ds.abs();
        let r = m.dr.abs();
        let wing = c.section.as_ref().and_then(|s| s.installation);
        let friction = wing.map_or(p.friction, |h| h.friction);
        let hinge = m.rudder_normal.abs() * c.rudder / c.rudder_span * p.hinge + p.friction;
        let active = cmd.is_some();
        w.compute = if cmd.is_some_and(|o| o.mode == Mode::Avoid) {
            p.compute_peak_w
        } else {
            p.compute_w
        };
        w.perception = p.perception_w;
        w.services = p.services_w;
        w.payload = if active { p.payload_w } else { 0. };
        w.support = if p.solar { p.solar_support_w } else { 0. };
        w.wing = p.driver_w
            + if m.stalled {
                self.stall_s += dt;
                p.no_load_w
                    + wing.map_or_else(
                        || c.layout.as_ref().map_or(m.shaft.abs(), |l| l.torque_nm),
                        |h| h.rating,
                    ) * c.sail_rate
                        / p.transmission
            } else {
                if v >= p.moving_rad_s {
                    self.wing_moving_s += dt;
                }
                if v >= c.sail_rate * 0.99 {
                    self.at_limit_s += dt;
                }
                (m.shaft.abs() + friction) * v / p.transmission
                    + if v >= p.moving_rad_s {
                        p.no_load_w
                    } else {
                        p.hold_w
                    }
            };
        w.rudder = p.driver_w
            + hinge * r / p.transmission
            + if r >= p.moving_rad_s {
                p.no_load_w
            } else {
                p.rudder_hold * hinge
            };
        // Retain V1 motion counters but replace the two electrical
        // draws before integration. Services and perception already
        // carry the selected allocations, so add only any excess.
        if let Some(x) = dynamic {
            w.wing = x.wing;
            w.rudder = x.rudder;
            w.services += x.services;
            w.perception += x.perception;
        }
        let sum = w.compute + w.perception + w.services + w.payload + w.support + w.wing + w.rudder;
        w.safety_floor = if active {
            0.
        } else {
            ((c.hold - p.loss_w) * p.discharge - sum).max(0.)
        };
        w.bus = sum + w.safety_floor;
        self.peak_bus_w = self.peak_bus_w.max(w.bus);
        let dh = dt / 3600.;
        let duty = match cmd.map(|o| o.mode) {
            Some(Mode::Sail) => &mut self.duties.sail,
            Some(Mode::Tack) => &mut self.duties.tack,
            Some(Mode::Jibe) => &mut self.duties.jibe,
            Some(Mode::Avoid) => &mut self.duties.avoid,
            Some(Mode::Boundary) => &mut self.duties.boundary,
            _ => &mut self.duties.disabled,
        };
        duty.elapsed_s += dt;
        duty.wing_wh += w.wing * dh;
        duty.rudder_wh += w.rudder * dh;
        let rate = p.storage(w.solar - w.bus);
        let limited = rate.clamp(-stored / dh, (p.capacity_wh - stored).max(0.) / dh);
        self.curtailed_wh += (rate - limited).max(0.) * dh;
        w.battery = -limited;
        self.wing_rad += dt * v;
        self.rudder_rad += dt * r;
        macro_rules! integrate {($($k:ident),*)=>{$(self.wh.$k+=w.$k*dh;)*}}
        integrate!(
            wing,
            rudder,
            compute,
            perception,
            services,
            payload,
            support,
            safety_floor,
            bus,
            unshaded,
            solar,
            battery
        );
        (stored + limited * dh).clamp(0., p.capacity_wh)
    }
}
