//! Simulated capture, conversion and delivery. The V2 IMU never transports
//! a solved orientation. Both profiles use the standard timestamped packets.
use super::{
    contacts::{ScanTruth, Traffic},
    head_schedule as w1, mems,
    plant::*,
    world::*,
};
use blue_sailing::*;
use glam::DVec3 as V;
use serde::{Deserialize, Serialize};
use std::collections::VecDeque;

/// Faults in the optional local link are independent of actuator faults.
/// Capture clock, half-open dropout. Omit either disturbance when unused.
#[derive(Default, Clone, Copy, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct HealthScript {
    #[serde(default, skip_serializing_if = "Option::is_none")]
    drop_from_ms: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    drop_to_ms: Option<u64>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    corrupt_ms: Option<u64>,
}
impl HealthScript {
    fn drops(&self, now: u64) -> bool {
        self.drop_from_ms
            .zip(self.drop_to_ms)
            .is_some_and(|(a, b)| (a..b).contains(&now))
    }
    pub fn valid(&self) -> bool {
        let aligned = |t: u64| t % HEALTH_PERIOD_MS == 0;
        match (self.drop_from_ms, self.drop_to_ms) {
            (Some(a), Some(b)) => {
                a < b
                    && aligned(a)
                    && aligned(b)
                    && self.corrupt_ms.is_none_or(|t| aligned(t) && !self.drops(t))
            }
            (None, None) => self.corrupt_ms.is_some_and(aligned),
            _ => false,
        }
    }
}

pub const IMU_PERIOD_MS: u64 = 50;
pub const IMU_DELAY_MS: u64 = 30;
pub const PACKET_VERSION: u8 = 1;

#[test]
fn local_health_disturbances_follow_capture_clock() {
    let mut s = Sim::default();
    let events = HealthScript {
        drop_from_ms: Some(100),
        drop_to_ms: Some(200),
        corrupt_ms: Some(300),
    };
    assert!(events.valid());
    assert!(!HealthScript {
        drop_to_ms: Some(101),
        ..events
    }
    .valid());
    assert!(!HealthScript {
        corrupt_ms: Some(100),
        ..events
    }
    .valid());
    let mut r = Receiver::default();
    r.drive_health = Some(DriveHealth::default());
    for now in (0..=400).step_by(50) {
        s.now = now;
        s.capture_health(HealthReason::None, Some(events));
        if let Some(p) = s.receive() {
            assert_eq!(now, p.capture + 50);
            assert_eq!(r.receive(p, now, 1), now != 350);
        } else {
            assert!(!matches!(now, 50 | 250 | 350));
        }
    }
    assert_eq!(s.missed_health, 1);
    assert_eq!(r.drive_health.unwrap().reason, HealthReason::Corrupt);
}

/// A failed command consumes a slot too. The queue contains only capture
/// times, never validity or a simulator truth variable. A controller restart
/// cannot make a previously used head slot available again.
#[derive(Default)]
pub(super) struct HeadBudget([Option<u64>; w1::ATTEMPTS]);
impl HeadBudget {
    fn issue(&mut self, now: u64) -> bool {
        if self.0[0].is_some_and(|t| now.saturating_sub(t) < w1::MIN_GAP_MS)
            || self.0[w1::ATTEMPTS - 1].is_some_and(|t| now.saturating_sub(t) < w1::WINDOW_MS)
        {
            return false;
        }
        self.0.rotate_right(1);
        self.0[0] = Some(now);
        true
    }
}

#[test]
fn command_gap_retry_ceiling_and_rewind() {
    let mut budget = HeadBudget::default();
    assert!(budget.issue(0));
    assert!(!budget.issue(w1::MIN_GAP_MS - 1));
    for i in 1..w1::ATTEMPTS {
        assert!(budget.issue(i as u64 * w1::MIN_GAP_MS));
    }
    assert!(!budget.issue(0));
    assert!(!budget.issue(w1::WINDOW_MS - 1));
    assert!(budget.issue(w1::WINDOW_MS));
    assert!(!budget.issue(w1::WINDOW_MS));
}

#[derive(Default)]
pub struct Sim {
    pub local_order: Option<LocalOrder>,
    pub interlock_open: bool,
    pub fast_wind: bool,
    pub restrained: bool,
    pub(super) wind_budget: HeadBudget,
    pub(super) wind_delay_ms: Option<u64>,
    pub(super) equipment: Option<Box<super::integrated::Equipment>>,
    pub errors: mems::Errors,
    pub now: u64,
    pub queue: VecDeque<Packet>,
    pub output: Output,
    pub record: Record,
    pub log: Vec<Packet>,
    pub trace: bool,
    pub hits: u32,
    pub misses: u32,
    pub ghosts: u32,
    // Never serialized in a Packet. Sole consumer is the simulator scorer.
    pub keys: VecDeque<ScanTruth>,
    pub blind_scans: u32,
    pub occluded: u32,
    pub missed_health: u32,
}
impl Platform for Sim {
    fn now_ms(&self) -> u64 {
        self.now
    }
    fn receive(&mut self) -> Option<Packet> {
        if self.queue.front()?.received > self.now {
            return None;
        }
        let p = self.queue.pop_front()?;
        if p.channel as usize == GNSS && p.valid == 1 {
            if let Some(e) = &mut self.equipment {
                e.own_fix(&p);
            }
        }
        if self.trace {
            self.log.push(p);
        }
        Some(p)
    }
    fn dispatch(&mut self, out: Output, record: Record) {
        self.output = out;
        self.record = record;
    }
    fn motion_permitted(&self) -> bool {
        !self.interlock_open
            && self.equipment.as_ref().is_none_or(|device| {
                device.host && !device.motion_latched && device.inhibit.is_none()
            })
    }
    fn take_local_order(&mut self) -> Option<LocalOrder> {
        self.local_order.take()
    }
}
pub fn probability(s: &Scenario, class: Class, range: f64, relative: f64) -> f64 {
    let scale = s.range
        * match class {
            Class::Boat => 1.,
            Class::Kayak => 0.72,
            Class::Debris => 0.42,
        };
    (s.visibility * (0.76 + 0.24 * relative.cos()) * (-(range / scale).powi(2)).exp()
        / (1. + 1.8 * s.combined_hs()))
    .clamp(0., 1.)
}
impl Sim {
    pub fn capture_health(&mut self, reason: HealthReason, script: Option<HealthScript>) {
        if self.now % HEALTH_PERIOD_MS != 0 {
            return;
        }
        if script.is_some_and(|x| x.drops(self.now)) {
            self.missed_health += 1;
            return;
        }
        let mut p = drive_report(
            self.now,
            1,
            (self.now / HEALTH_PERIOD_MS + 1) as u32,
            reason,
        );
        if script.is_some_and(|x| x.corrupt_ms == Some(self.now)) {
            // One bit in the transmitted checksum is wrong.
            p.data[2] = ((p.data[2] as u16) ^ 1) as f32;
        }
        self.enqueue(p);
    }
    pub(super) fn enqueue(&mut self, p: Packet) {
        let index = self
            .queue
            .partition_point(|old| (old.received, old.channel) <= (p.received, p.channel));
        self.queue.insert(index, p);
    }
    pub fn capture(
        &mut self,
        b: &State,
        plant: &Plant,
        seed: u64,
        sensors: Option<&mems::Sensors>,
        traffic: Option<&Traffic>,
    ) {
        let now = self.now;
        let t = now as f64 / 1000.;
        let world = plant.world;
        let s = &world.scenario;
        let (yaw, pitch, roll) = b.angles();
        let ground = b.ground(world);
        let wind = b.apparent(plant.c.rig(), world, t);
        let fault = t >= s.onset;
        for (i, (period, delay)) in [
            sensors.map_or((500, 200), |cfg| (cfg.gnss_period_ms, cfg.gnss_delay_ms)),
            sensors.map_or((IMU_PERIOD_MS, IMU_DELAY_MS), |cfg| {
                (cfg.imu_period_ms, cfg.imu_delay_ms)
            }),
            (w1::MIN_GAP_MS, self.wind_delay_ms.unwrap_or(w1::NOMINAL_MS)),
            (100, 50),
            (500, s.latency),
            sensors.map_or((200, 100), |cfg| (cfg.mag_period_ms, cfg.mag_delay_ms)),
        ]
        .into_iter()
        .enumerate()
        {
            if now % period != 0 || (i == MAG && sensors.is_none()) {
                continue;
            }
            let n = |j: u64| {
                let stream = 100 + i as u64 * 20 + j;
                // Centered triangular error; scale specifies the half width.
                (uniform(seed, stream, now) + uniform(seed, stream + 10, now) - 1.) * s.noise
            };
            let mut p = Packet {
                capture: now,
                received: now + delay,
                version: if sensors.is_some() { 2 } else { PACKET_VERSION },
                channel: i as u8,
                sequence: (now / period + 1) as u32,
                epoch: 1,
                valid: 1,
                ..Packet::default()
            };
            let v = &mut p.data;
            if self
                .equipment
                .as_ref()
                .is_some_and(|e| !e.nav && matches!(i, GNSS | IMU | MAG))
            {
                continue;
            }
            match i {
                GNSS => {
                    if fault && matches!(s.fault, FaultCase::Dropout | FaultCase::Combined) {
                        continue;
                    }
                    let pos = sensors.map_or(V::splat(0.6), |cfg| cfg.gnss_noise_m);
                    let vel = sensors.map_or(V::splat(0.08), |cfg| cfg.gnss_noise_mps);
                    v[..4].copy_from_slice(&[
                        (b.p.x + pos.x * n(0)) as f32,
                        (b.p.y + pos.y * n(1)) as f32,
                        (ground.x + vel.x * n(2)) as f32,
                        (ground.y + vel.y * n(3)) as f32,
                    ]);
                    if sensors.is_some() {
                        v[4] = (b.p.z + pos.z * n(4)) as f32;
                        v[5] = (ground.z + vel.z * n(5)) as f32;
                    }
                    if let Some(e) = &self.equipment {
                        let arm = e.antenna(plant.c);
                        let offset = b.q * arm;
                        let rate = b.q * b.w.cross(arm);
                        for (i, x) in [offset.x, offset.y, rate.x, rate.y, offset.z, rate.z]
                            .into_iter()
                            .enumerate()
                        {
                            v[i] += x as f32;
                        }
                    }
                }
                IMU if sensors.is_some() => {
                    let cfg = sensors.unwrap();
                    let force = if self.restrained {
                        b.q.conjugate() * (V::Z * plant.c.gravity)
                    } else {
                        plant.specific_force(b, t, cfg.lever_m)
                    };
                    if !self.errors.imu(&mut p, cfg, seed, s.noise, b.w, force) {
                        continue;
                    }
                }
                MAG => {
                    self.errors
                        .mag(&mut p, sensors.unwrap(), seed, s.noise, b.q);
                    if let Some(e) = &self.equipment {
                        p.data[0] += e.magnetic(now);
                    }
                }
                IMU => {
                    // V1 only. CG vertical acceleration is the plant's preceding
                    // integration midpoint (zero at launch). Timestamp the
                    // capture as before. The heave scorer uses the pose at
                    // capture, with no compensation for this half-step lag.
                    v[..5].copy_from_slice(&[
                        angle((yaw + 0.02 * n(0)) as f32),
                        (b.w.z + 0.01 * n(1)) as f32,
                        (roll + 0.015 * n(2)) as f32,
                        (pitch + 0.015 * n(3)) as f32,
                        (b.az + 0.12 * n(4)) as f32,
                    ]);
                }
                WIND => {
                    if world.sea.as_ref().is_some_and(|s| s.trial.adaptive)
                        && !self.fast_wind
                        && now % 800 != 0
                    {
                        continue;
                    }
                    if let Some(e) = &mut self.equipment {
                        if world
                            .sea
                            .as_ref()
                            .is_some_and(|s| s.trial.installed.is_some())
                            && (!e.mast || !self.wind_budget.issue(now))
                        {
                            continue;
                        }
                        let measured = e.wind(b, plant, now, n(0));
                        if let Some(trial) = world.sea.as_ref().and_then(|x| x.trial.stability) {
                            use stability::Source;
                            if !e.wind_available(now) {
                                continue;
                            }
                            let cfg = trial.profile;
                            if trial.source == Source::Reference {
                                p.count = 3;
                                v[..3].copy_from_slice(&wind.as_vec3().to_array());
                                self.enqueue(p);
                                continue;
                            }
                            if trial.source == Source::Diverse
                                && uniform(seed, 625, now) >= cfg.wind_loss as f64
                            {
                                let k = if measured.is_some() { 6 } else { 0 };
                                p.count = if k == 6 { 5 } else { 2 };
                                v[k] = wind.x as f32
                                    + cfg.wind_noise_mps * n(6) as f32
                                    + cfg.wind_bias_mps;
                                v[k + 1] = wind.y as f32 + cfg.wind_noise_mps * n(7) as f32
                                    - cfg.wind_bias_mps;
                                if k == 0 {
                                    self.enqueue(p);
                                    continue;
                                }
                            }
                        }
                        let Some(measured) = measured else { continue };
                        if world
                            .sea
                            .as_ref()
                            .is_some_and(|s| s.trial.sensor != super::sea::Sensor::Legacy)
                        {
                            p.count = p.count.max(4);
                            v[..4].copy_from_slice(&e.path_mps.map(|x| x as f32));
                            v[4] = e.spread_us as f32;
                            v[5] = e.peak_us as f32;
                        } else {
                            v[0] = angle((-measured.y).atan2(-measured.x) as f32);
                            v[1] = measured.length() as f32;
                        }
                    } else {
                        v[0] = angle(((-wind.y).atan2(-wind.x) + 0.06 * n(0)) as f32);
                        v[1] = (wind.with_z(0.).length() + 0.3 * n(1)).max(0.) as f32;
                    }
                }
                STATUS => {
                    if let Some(trial) = world
                        .sea
                        .as_ref()
                        .and_then(|x| x.trial.stability)
                        .filter(|x| x.balance)
                    {
                        // Hypothetical compensated strain channel, sampled at the
                        // status cadence and delivered with its transport delay.
                        let cfg = trial.profile;
                        let signal = plant.loads(b, t).sail.moment.x as f32
                            + cfg.load_bias_nm
                            + cfg.load_noise_nm * n(4) as f32;
                        if signal.abs() < 40. {
                            v[4] = (signal * 20.).round() / 20.;
                            p.count = 1;
                        }
                    }
                    v[..4].copy_from_slice(&[
                        b.wh as f32,
                        (b.sail
                            + 0.01 * n(1)
                            + world.sea.as_ref().map_or(0., |a| {
                                a.trial.encoder_bias_rad
                                    + a.trial.lash_rad * (self.output.sail as f64 - b.sail).signum()
                            })) as f32,
                        (b.rudder + 0.01 * n(2)) as f32,
                        1.,
                    ]);
                }
                SCAN => {
                    if fault && s.fault == FaultCase::ScanLoss {
                        continue;
                    }
                    // Coverage is an explicit simulated sensor self-report.
                    // Neither scene visibility nor absence of detections
                    // is a health signal. V2 cannot encode a reason code.
                    let blind = traffic.is_some_and(|t| t.blind(now));
                    let mut labels = [None; 2];
                    if let Some(e) = &mut self.equipment {
                        labels = e.scan(
                            now,
                            seed,
                            [s.actor, traffic.and_then(|t| t.second)],
                            traffic,
                            &mut p,
                        );
                        self.hits += p.count as u32;
                        self.blind_scans += u32::from(p.valid == 0);
                    } else if blind {
                        p.valid = 0;
                        self.blind_scans += 1;
                    } else {
                        for (key, a) in [s.actor, traffic.and_then(|t| t.second)]
                            .into_iter()
                            .enumerate()
                        {
                            let Some(a) = a else {
                                continue;
                            };
                            if traffic.is_some_and(|t| t.occluded(key, now)) {
                                self.occluded += 1;
                                self.misses += 1;
                                continue;
                            }
                            let d = (a.pos(t) - b.p).with_z(0.);
                            let bearing = d.y.atan2(d.x);
                            if uniform(seed, if key == 0 { 20 } else { 24 }, now)
                                < probability(s, a.class, d.length(), bearing - yaw)
                            {
                                let dv = a.velocity - ground;
                                let idx = usize::from(p.count);
                                labels[idx] = Some(key);
                                p.count += 1;
                                self.hits += 1;
                                let k = 4 * key as u64;
                                v[4 * idx..4 * idx + 4].copy_from_slice(&[
                                    (d.length() + 1.4 * n(k)).max(0.) as f32,
                                    angle((bearing + 0.05 * n(k + 1)) as f32),
                                    (dv.x + 0.12 * n(k + 2)) as f32,
                                    (dv.y + 0.12 * n(k + 3)) as f32,
                                ]);
                            } else {
                                self.misses += 1;
                            }
                        }
                        if p.count < 2 && uniform(seed, 21, now) < s.false_alarm {
                            let j = p.count as usize * 4;
                            p.count += 1;
                            self.ghosts += 1;
                            let a = yaw + uniform(seed, 22, now) * 1.8 - 0.9;
                            let flow = -V::new(a.cos(), a.sin(), 0.);
                            v[j..j + 4].copy_from_slice(&[
                                (6. + 20. * uniform(seed, 23, now)) as f32,
                                angle(a as f32),
                                flow.x as f32,
                                flow.y as f32,
                            ]);
                        }
                        if p.count == 2 && traffic.is_some_and(|t| t.reverse_returns == Some(true))
                        {
                            v.rotate_left(4);
                            labels.swap(0, 1);
                        }
                    }
                    while self
                        .keys
                        .front()
                        .is_some_and(|k| now - k.at > MAX_AGE[SCAN])
                    {
                        self.keys.pop_front();
                    }
                    self.keys.push_back(ScanTruth {
                        at: now,
                        labels,
                        count: p.count,
                    });
                }
                _ => unreachable!(),
            }
            self.enqueue(p);
        }
    }
}
