//! Traffic truth and keyed assessment. This module is only in the simulator.
//! The Packet stream has no identifiers, labels, coverage geometry or class.
use super::{
    sensors::Sim,
    world::{Actor, Scenario},
};
use blue_sailing::{ContactTelemetry, TRACKS};
use glam::DVec3 as V;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use std::collections::BTreeMap;

#[derive(Clone, Default, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct Traffic {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub second: Option<Actor>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub blind_start_ms: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub blind_duration_ms: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub occlusion_start_ms: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub occlusion_duration_ms: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub occluded_actor: Option<usize>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub reverse_returns: Option<bool>,
}
impl Traffic {
    pub fn valid(&self, s: &Scenario) -> bool {
        let interval = |start: Option<u64>, len: Option<u64>| match (start, len) {
            (None, None) => true,
            (Some(x), Some(d)) => x <= 3_600_000 && d > 0 && d <= 3_600_000,
            _ => false,
        };
        interval(self.blind_start_ms, self.blind_duration_ms)
            && interval(self.occlusion_start_ms, self.occlusion_duration_ms)
            && (self.occluded_actor.is_none() || self.occlusion_start_ms.is_some())
            && (self.occlusion_start_ms.is_none()
                || match self.occluded_actor.unwrap_or(0) {
                    0 => s.actor.is_some(),
                    1 => self.second.is_some(),
                    _ => false,
                })
            && self.second.is_none_or(|a| {
                s.actor.is_some()
                    && a.radius > 0.
                    && a.radius < 30.
                    && a.start.is_finite()
                    && a.start.z == 0.
                    && a.velocity.length() < 20.
                    && a.velocity.z == 0.
            })
    }
    pub fn blind(&self, t: u64) -> bool {
        self.blind_start_ms
            .is_some_and(|x| t >= x && t - x < self.blind_duration_ms.unwrap_or(0))
    }
    pub fn occluded(&self, i: usize, t: u64) -> bool {
        self.occluded_actor.unwrap_or(0) == i
            && self
                .occlusion_start_ms
                .is_some_and(|x| t >= x && t - x < self.occlusion_duration_ms.unwrap_or(0))
    }
}
#[derive(Serialize)]
pub struct ScanTruth {
    pub at: u64,
    pub labels: [Option<usize>; 2],
    pub count: u8,
}

#[derive(Default)]
pub struct Score {
    last: Option<u64>,
    scans: u64,
    unaligned: u64,
    empty: u64,
    associations: u64,
    dropped: u64,
    swaps: u64,
    changes: u64,
    // Last physical assignment remains distinct from the label of the last
    // measurement, so a false hit cannot conceal an identity exchange.
    physical: BTreeMap<u32, usize>,
    keys: BTreeMap<u32, Option<usize>>,
    prior: [Option<(u32, u64)>; 2],
    matched: u64,
    within: u64,
    sigma_count: u64,
    pos: f64,
    vel: f64,
    false_grants: u64,
    confirmed_false: u64,
    supported_false: u64,
    supported_physical: u64,
    simultaneous: u64,
    opportunities: u64,
    tracked: u64,
    coasting: u64,
}
impl Score {
    fn assign(&mut self, obs: &ContactTelemetry, keys: &ScanTruth) {
        self.scans += 1;
        self.empty += u64::from(keys.count == 0);
        self.unaligned += u64::from(!obs.aligned);
        for i in 0..usize::from(keys.count) {
            let id = obs.assignments[i];
            if id == 0 {
                self.dropped += 1;
                continue;
            }
            self.keys.insert(id, keys.labels[i]);
            let Some(actor) = keys.labels[i] else {
                continue;
            };
            self.associations += 1;
            if self
                .physical
                .insert(id, actor)
                .is_some_and(|old| old != actor)
            {
                self.swaps += 1;
            }
            if self.prior[actor].is_some_and(|(last, t)| id != last && keys.at - t <= 8500) {
                self.changes += 1;
            }
            self.prior[actor] = Some((id, keys.at));
        }
    }

    pub fn observe(
        &mut self,
        now: u64,
        obs: &ContactTelemetry,
        io: &Sim,
        actors: [Option<Actor>; 2],
        own: V,
        range: f64,
    ) {
        if let Some(stamp) = obs.scan_ms.filter(|&stamp| Some(stamp) != self.last) {
            self.last = Some(stamp);
            if let Some(keys) = io.keys.iter().find(|k| k.at == stamp) {
                self.assign(obs, keys);
            }
        }
        // Grant-time comparison to the actor associated with the latest
        // physical return. Include all coasted states, including duplicates
        // for one actor in dispersion statistics. Count each actor at
        // most once per grant in continuity coverage.
        let mut distinct = [false; 2];
        let seconds = now as f64 * 0.001;
        for t in obs.tracks.iter().flatten() {
            let Some(&label) = self.keys.get(&t.id) else {
                continue;
            };
            let Some(i) = label else {
                self.false_grants += 1;
                self.confirmed_false += u64::from(t.hits > 1);
                self.supported_false += u64::from(t.sustained());
                continue;
            };
            self.supported_physical += u64::from(t.sustained());
            let Some(actor) = actors[i] else {
                continue;
            };
            let distance = V::new(t.x as f64, t.y as f64, 0.).distance(actor.pos(seconds));
            let velocity = V::new(t.vx as f64, t.vy as f64, 0.).distance(actor.velocity);
            if !distance.is_finite() || !velocity.is_finite() {
                continue;
            }
            self.matched += 1;
            self.pos += distance * distance;
            self.vel += velocity * velocity;
            self.coasting += u64::from(obs.scan_ms.is_some_and(|s| s > t.capture_ms));
            distinct[i] = true;
            if let Some(sigma) = t.sigma_m {
                self.sigma_count += 1;
                self.within += u64::from(distance <= 2. * sigma as f64);
            }
        }
        self.simultaneous += u64::from(distinct.iter().all(|&x| x));
        for (i, a) in actors.iter().enumerate() {
            if a.is_some_and(|actor| actor.pos(seconds).distance(own.with_z(0.)) <= range) {
                self.opportunities += 1;
                self.tracked += u64::from(distinct[i]);
            }
        }
        // The score is paired by simulator-only keys. No nearest-truth
        // reassignment that could make a swapped association look right.
        if self.keys.len() > 2 * TRACKS {
            let active = |id: &u32| obs.tracks.iter().flatten().any(|t| t.id == *id);
            self.keys.retain(|id, _| active(id));
            self.physical.retain(|id, _| active(id));
        }
    }
    pub fn metrics(&self, io: &Sim, trial: bool) -> Value {
        let rms = |sq: f64| (self.matched > 0).then(|| (sq / self.matched as f64).sqrt());
        json!({"scans":self.scans,"empty_scans":self.empty,"blind_scans":io.blind_scans,"occlusions":io.occluded,
            "unaligned_scans":trial.then_some(self.unaligned),"associations":self.associations,"unassigned":self.dropped,
            "swaps":self.swaps,"identity_changes":self.changes,"false_track_grants":self.false_grants,"confirmed_false_grants":self.confirmed_false,
            "comparisons":self.matched,"coasting_grants":self.coasting,"simultaneous_grants":self.simultaneous,
            "position_rmse_m":rms(self.pos),"velocity_rmse_mps":rms(self.vel),"sigma_comparisons":self.sigma_count,
            "within_2sigma":self.within,"truth_grants":self.opportunities,"tracked_grants":self.tracked})
    }
    pub fn support(&self) -> Value {
        json!({"physical_grants":self.supported_physical,"false_grants":self.supported_false})
    }
}
