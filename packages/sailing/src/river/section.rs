//! Optional finite-wing section data. Tables at fixed aspect ratio are
//! assembled by the host from the identified CAD and VSPAERO archive.
use super::plant::{Config, Rig};
use glam::DVec3 as V;
use serde::{Deserialize, Serialize};

/// Variant-specific mass and trim axis. Shaft y is port-positive in chord units.
#[derive(Deserialize, Serialize, Debug, Clone, Copy)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Installation {
    pub shaft_y: f64,
    pub mass: f64,
    pub cg: V,
    pub shift: f64,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub edge_radius: Option<f64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub neutral_rad: Option<f64>,
    pub glass: f64,
    pub rating: f64,
    pub pivot: f64,
    pub friction: f64,
    pub rate: f64,
}

#[derive(Deserialize, Serialize, Debug, Clone)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct Section {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub flow: Option<Flow>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub installation: Option<Installation>,
    pub version: u8,
    pub scale: f64,
    pub thickness: f64,
    pub stress: bool,
    // x/chord, port and starboard ordinates in the FLU frame at zero trim.
    pub(super) shape: Vec<[f64; 3]>,
    // signed table incidence, FLU lift multiplier, drag, midchord yaw coefficient
    forward: Vec<[f64; 4]>,
    reverse: Vec<[f64; 4]>,
    low: f64,
    high: f64,
    heel: f64,
    limit: f64,
    nu: f64,
    min_re: f64,
}
/// Four corners in order: nominal, spanwise, slow, slow with spanwise
/// flow. Each row gives alpha and CL/CD/CM on the two physical edges.
#[derive(Deserialize, Serialize, Debug, Clone)]
#[serde(deny_unknown_fields)]
pub struct Flow {
    speeds: [f64; 2],
    beta_deg: f64,
    tables: [Vec<[f64; 7]>; 4],
}
impl Flow {
    fn valid(&self) -> bool {
        self.speeds[0] > self.speeds[1]
            && self.speeds[1] > 0.
            && (1.0..=60.).contains(&self.beta_deg)
            && self.tables.iter().all(|rows| {
                rows.len() >= 3
                    && rows.len() == self.tables[0].len()
                    && rows.windows(2).all(|p| p[0][0] < p[1][0])
                    && rows.iter().zip(&self.tables[0]).all(|(r, first)| {
                        r[0] == first[0]
                            && r[0].abs() < 90.
                            && r[2] >= 0.
                            && r[5] >= 0.
                            && r[1..].iter().all(|x| x.abs() < 5.)
                    })
            })
    }
}
#[derive(Serialize, Clone, Copy, Debug, Default)]
pub struct Sample {
    #[serde(skip)]
    pub recovery_rate: f64,
    pub incidence_deg: f64,
    pub reverse: bool,
    pub reynolds: f64,
    pub weight: f64,
    pub supported: bool,
    pub cl: f64,
    pub cd: f64,
    pub cm: f64,
}

fn ramp(x: f64) -> f64 {
    let s = x.clamp(0., 1.);
    s * s * (3. - 2. * s)
}

impl Section {
    pub fn outside(&self, s: &Sample, roll: f64) -> (bool, bool, bool) {
        (
            s.reynolds < self.min_re,
            roll.to_degrees().abs() > self.heel,
            !(self.low..=self.high).contains(&s.incidence_deg),
        )
    }
    pub fn neutral(&self) -> f64 {
        self.installation.and_then(|i| i.neutral_rad).unwrap_or(0.)
    }
    fn mirrored(&self, i: Installation) -> bool {
        let Some(r) = i.edge_radius else { return false };
        let Some(n) = i.neutral_rad else { return false };
        if !(0.0 < r
            && r < 0.05
            && i.pivot == 0.5
            && i.shift == 0.
            && (n == 0. || (n - core::f64::consts::FRAC_PI_2).abs() < 1e-12)
            && self.shape.len() >= 3
            && self.shape.len() % 2 == 1)
        {
            return false;
        }
        let [x, p, s] = self.shape[self.shape.len() / 2];
        x == 0.5
            && ((p + s) / 2. - i.shaft_y).abs() < 1e-12
            && self
                .shape
                .iter()
                .zip(self.shape.iter().rev())
                .all(|(a, b)| (a[0] + b[0] - 1.).abs() < 1e-12 && a[1] == b[1] && a[2] == b[2])
    }
    pub fn valid(&self, c: &Config, rig: Rig) -> bool {
        let chord = (c.sail / c.aspect).sqrt();
        let offset = self.installation.map_or(0., |i| i.shaft_y);
        ((self.version == 1
            && self
                .installation
                .is_none_or(|i| i.neutral_rad.is_none() && i.edge_radius.is_none()))
            || (self.version == 2 && self.installation.is_some_and(|i| self.mirrored(i))))
            && self.installation.is_none_or(|i| {
                i.mass > 0.
                    && i.mass < 2. * c.mass
                    && i.cg.x == rig.cg_x
                    && i.cg.y.abs() < c.beam / 2.
                    && i.cg.z.abs() < c.length
                    && i.rating == rig.torque_nm
                    && i.pivot == rig.pivot
                    && i.shift.abs() < 1.
                    && i.glass > 0.
                    && i.friction >= 0.
                    && i.rate > 0.
                    && i.rate <= c.sail_rate
                    && i.shaft_y.abs() < 0.5
            })
            && (0.5..=1.5).contains(&self.scale)
            && self.thickness > 0.
            && self.low < self.high
            && self.heel > 0.
            && self.limit > 0.
            && self.nu > 0.
            && self.min_re > 0.
            && self.flow.as_ref().is_none_or(|g| {
                c.loft.is_some()
                    && self.version == 2
                    && g.valid()
                    && self.forward.len() >= 2
                    && g.tables[0][0][0] < self.forward[0][0]
                    && g.tables[0].last().unwrap()[0] > self.forward.last().unwrap()[0]
            })
            && self.shape.len() >= 3
            && self.shape[0][0] == 0.
            && self.shape.last().unwrap()[0] == 1.
            && self.shape.windows(2).all(|p| p[0][0] < p[1][0])
            && self.shape.iter().all(|&[x, port, starboard]| {
                port >= starboard
                    && rig.mast.abs()
                        + chord
                            * (x - rig.pivot)
                                .hypot((port - offset).abs().max((starboard - offset).abs()))
                        <= c.length / 2.
            })
            && [&self.forward, &self.reverse].into_iter().all(|table| {
                table.len() >= 2
                    && table[0][0] < self.low
                    && table.last().unwrap()[0] > self.high
                    && table.windows(2).all(|p| p[0][0] < p[1][0])
                    && table
                        .iter()
                        .all(|r| r[2] >= 0. && r[1..].iter().all(|v| v.abs() < 5.))
            })
    }

    // Resolve the actual incoming edge in wing coordinates. Crossing wind
    // sides is not authority to reflect the camber or rotate the servo by pi.
    pub fn sample(&self, wind: V, trim: f64, heel: f64, chord: f64) -> Sample {
        let (s, c) = trim.sin_cos();
        let along = c * wind.x + s * wind.y;
        let normal = c * wind.y - s * wind.x;
        let reverse = along < 0.;
        let a = (-normal).atan2(along.abs()).to_degrees();
        let re = along.hypot(normal) * chord / self.nu;
        let mut output = Sample {
            incidence_deg: a,
            reverse,
            reynolds: re,
            ..Sample::default()
        };
        let table = if reverse {
            &self.reverse
        } else {
            &self.forward
        };
        let (lo, hi) = if let Some(g) = &self.flow {
            (g.tables[0][0][0], g.tables[0].last().unwrap()[0])
        } else {
            (table[0][0], table.last().unwrap()[0])
        };
        if a <= lo || a >= hi {
            return output;
        }
        let mut envelope = 1.;
        let mut pressure = 1.;
        if let Some(g) = &self.flow {
            let beta = wind.z.abs().atan2(along.hypot(normal)).to_degrees();
            let span = (beta / g.beta_deg).min(1.);
            let slow = ((g.speeds[0] - wind.length()) / (g.speeds[0] - g.speeds[1])).clamp(0., 1.);
            let i = g.tables[0].partition_point(|r| r[0] < a);
            let component = |k: usize| {
                let col = if reverse { k + 3 } else { k };
                let v = g.tables.each_ref().map(|rows| {
                    let (x, y) = (rows[i - 1], rows[i]);
                    x[col] + (a - x[0]) / (y[0] - x[0]) * (y[col] - x[col])
                });
                (1. - slow) * (v[0] + span * (v[1] - v[0])) + slow * (v[2] + span * (v[3] - v[2]))
            };
            output.cl = component(1);
            output.cd = component(2);
            output.cm = component(3);
            // Solver coefficients use full speed. Convert to the projected
            // dynamic pressure used by load(), then fade beyond the last ray.
            pressure = 1. / beta.min(g.beta_deg).to_radians().cos().powi(2);
            envelope = ramp(2. - beta / g.beta_deg);
        } else {
            let i = table.partition_point(|r| r[0] < a);
            let (x, y) = (table[i - 1], table[i]);
            let t = (a - x[0]) / (y[0] - x[0]);
            let interp = |j: usize| x[j] + t * (y[j] - x[j]);
            output.cl = interp(1);
            output.cd = interp(2);
            output.cm = interp(3);
        }
        let degrees = heel.to_degrees().abs();
        output.supported = (self.low..=self.high).contains(&a)
            && re >= self.min_re
            && degrees <= self.heel
            && output.cl.abs() <= self.limit
            && envelope == 1.;
        // Out-of-policy samples are always counted. Smoothly rejoin the
        // original separated-flow proxy by the last available table node.
        output.weight = ramp((a - lo) / (self.low - lo))
            * ramp((hi - a) / (hi - self.high))
            * ramp((2. * self.heel - degrees) / self.heel)
            * ramp(re / self.min_re)
            * ramp(2. - output.cl.abs() / self.limit)
            * envelope;
        output.cl *= pressure;
        output.cd *= pressure;
        output.cm *= pressure;
        output
    }
}
impl Sample {
    /// Return the force at the mast and a separate mast torque. The polar
    /// moment is about midchord, so shift its origin exactly once.
    pub fn load(self, wind: V, trim: f64, chord: f64, pivot: f64, rho_area: f64) -> (V, f64) {
        let u = wind.with_z(0.);
        let q = 0.5 * rho_area * u.length();
        let force = q * (self.cd * u + self.cl * V::Z.cross(u));
        let normal = trim.cos() * force.y - trim.sin() * force.x;
        (
            force,
            chord * (q * u.length() * self.cm + (0.5 - pivot) * normal),
        )
    }
}

#[test]
fn incidence_edge_and_transfer() {
    let table = vec![
        [-12., 0., 0.1, 0.],
        [0., -0.3, 0.1, -0.1],
        [16., -0.7, 0.1, 0.],
    ];
    let wing = Section {
        flow: None,
        installation: None,
        version: 1,
        scale: 1.,
        thickness: 2.,
        stress: false,
        shape: vec![],
        forward: table,
        reverse: vec![
            [-12., 0., 0.1, 0.],
            [0., 0.3, 0.1, 0.1],
            [16., 0.7, 0.1, 0.],
        ],
        low: -4.,
        high: 8.,
        heel: 20.,
        limit: 0.9,
        nu: 0.000015,
        min_re: 60000.,
    };
    let flow = 5. * V::X;
    let a = wing.sample(flow, 0., 0., 0.4);
    let b = wing.sample(-flow, 0., 0., 0.4);
    assert!(!a.reverse && b.reverse && a.supported && b.supported);
    assert_eq!(a.weight, 1.);
    let (fa, ma) = a.load(flow, 0., 0.4, 0.5, 2.);
    let (fb, mb) = b.load(-flow, 0., 0.4, 0.5, 2.);
    assert!(fa.y < 0. && fb.y < 0. && ma < 0. && mb > 0.);
    let (_, shifted) = a.load(flow, 0., 0.4, 0.6, 2.);
    assert!((shifted + 0.04 * fa.y - ma).abs() < 1e-10);
    assert_eq!(wing.sample(flow, 0., 0.8, 0.4).weight, 0.);
    assert_eq!(wing.sample(V::ZERO, 0., 0., 0.4).weight, 0.);
    assert_eq!(wing.sample(V::Y, 0., 0., 0.4).weight, 0.);
    let edge = wing.sample(flow, 10f64.to_radians(), 0., 0.4);
    assert!(!edge.supported && edge.weight > 0. && edge.weight < 1.);
    let grid = Flow {
        speeds: [5., 1.8],
        beta_deg: 30.,
        tables: [0.1, 0.2, 0.3, 0.4].map(|c| {
            [-20., 0., 24.]
                .map(|alpha| [alpha, c, 0.1, 0., -c, 0.1, 0.])
                .to_vec()
        }),
    };
    assert!(grid.valid());
    let expanded = Section {
        flow: Some(grid),
        ..wing
    };
    let ray = 3.4 * (V::X * 15f64.to_radians().cos() + V::Z * 15f64.to_radians().sin());
    let expected = 0.25 / 15f64.to_radians().cos().powi(2);
    for sign in [1., -1.] {
        let s = expanded.sample(sign * ray, 0., 0., 0.4);
        assert!((s.cl - sign * expected).abs() < 1e-8);
        assert_eq!(expanded.sample(sign * V::Y, 0., 0., 0.4).weight, 0.);
    }
    let slow = expanded.sample(1.8 * V::X, 0., 0., 0.4);
    assert!(!slow.supported && slow.weight > 0. && slow.weight < 1.);
}
