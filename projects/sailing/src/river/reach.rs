//! The chart is a controller input. Independent continuous rectangles and water
//! levels are exclusively scoring truth, including when replaying legacy policy.
use super::*;
use geography::{Chart, Level, Navigator, Policy};
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Trial {
    pub enabled: bool,
    pub package: Vec<u8>,
    pub checksum: u32,
    pub policy: Policy,
    pub levels: Vec<(u64, Level)>,
    pub truth: Vec<[f64; 6]>, // xmin,ymin,xmax,ymax,depth m,kind (0 water,2 land,3 vegetation,4 restricted)
    pub actual_stage: f64,
    pub actual_fall: f64,
}
impl Trial {
    pub fn chart(&self) -> Option<Chart<'_>> {
        Chart::open(&self.package, self.checksum, self.policy)
    }
    pub fn validate(&self, c: &Config) -> Result<(), &'static str> {
        if self.chart().is_none()
            || self.policy.draft + 0.0001 < (c.depth + c.span.max(c.rudder_span)) as f32
            || self.policy.radius < c.length as f32 / 2.
            || self.truth.iter().any(|x| x[0] >= x[2] || x[1] >= x[3])
        {
            return Err("invalid reach package or vessel envelope");
        }
        Ok(())
    }
    pub fn receive(&self, n: &mut Navigator, ms: u64) {
        for &(arrival, level) in &self.levels {
            // A future-dated report is invalid at delivery. It cannot become
            // a valid observation simply by waiting in the replay buffer.
            if arrival <= ms && level.observed <= self.policy.start.saturating_add(arrival / 1000) {
                n.receive(
                    self.policy,
                    level,
                    self.policy.start.saturating_add(ms / 1000),
                );
            }
        }
    }
    pub fn report(&self, n: &Navigator, a: &Actual) -> Value {
        let mut v = json!(n.log);
        v["truth"] = json!(a);
        v["checksum"] = json!(self.checksum);
        v["enabled"] = json!(self.enabled);
        v["reach"] = json!(self.policy.reach);
        v["reference"] = json!(self.policy.reference);
        v["radius_m"] = json!(self.policy.radius);
        v["required_m"] = json!(self.policy.clearance);
        v
    }
}
/// Screen the requested leg using only the current observations, before release.
#[cfg(not(target_arch = "wasm32"))]
pub fn release(j: &Job, c: &Config) -> Value {
    if j.scenario.stress() {
        return json!({"permitted":false,"reason":"stress only"});
    }
    let Some(r) = j
        .reach
        .as_ref()
        .filter(|r| r.enabled && r.validate(c).is_ok())
    else {
        return json!({"permitted":false});
    };
    let mut n = Navigator::default();
    r.receive(&mut n, 0);
    let w = j.scenario.wind;
    let b = Belief {
        wind_from: (-w.y).atan2(-w.x) as f32,
        wh: c.initial as f32,
        ..Default::default()
    };
    let ok = n
        .guard(
            &r.chart().unwrap(),
            &b,
            0,
            j.scenario.end as f32,
            c.reserve as f32,
            false,
            &mut Output::default(),
        )
        .is_ok();
    json!({"permitted":ok,"decision":n.log,"checksum":r.checksum})
}
#[derive(Default, Serialize)]
pub struct Actual {
    pub ground: bool,
    vegetation: bool,
    restricted: bool,
    min_ukc_m: Option<f64>,
}
impl Actual {
    pub fn score(&mut self, r: &Trial, a: &State, b: &State, c: &Config, t: f64) {
        let d = c.length * 0.5;
        let mut depth = f64::INFINITY;
        for &[x, y, u, v, z, k] in &r.truth {
            if a.p.x.min(b.p.x) - d > u
                || a.p.x.max(b.p.x) + d < x
                || a.p.y.min(b.p.y) - d > v
                || a.p.y.max(b.p.y) + d < y
            {
                continue;
            }
            match k as i32 {
                2 => self.ground = true,
                3 => self.vegetation = true,
                4 => self.restricted = true,
                _ => depth = depth.min(z),
            }
        }
        if depth.is_finite() {
            let ukc = depth + r.actual_stage
                - r.actual_fall * t / 3600.
                - c.depth
                - c.span.max(c.rudder_span)
                + a.p.z.min(b.p.z)
                - c.cg.z;
            self.min_ukc_m = Some(self.min_ukc_m.unwrap_or(ukc).min(ukc));
            self.ground |= ukc <= 0.;
        }
    }
}
