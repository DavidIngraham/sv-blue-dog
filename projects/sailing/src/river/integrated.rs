//! Opt-in SC-01 installed equipment. World truth ends at the sensor models.
//! A receiver heartbeat never clears a previously observed target.
use super::*;
use std::collections::VecDeque;

#[derive(Serialize, Deserialize, Clone)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub(super) struct Installation {
    version: String,
    keel_variant: String,
    wind_variant: String,
    lab: String,
    ais: String,
    motor: String,
    full_v: f64,
    empty_v: f64,
    pack_ohm: f64,
    trip_a: f64,
    radio_delay_ms: u64,
    report_ms: u64,
    stale_ms: u64,
    range_m: f64,
    loss: f64,
    near_far_db: f64,
    fix_error_m: f64,
    drift_mps: f64,
    wind_arm_m: f64,
    acoustic_path_m: f64,
    clock_hz: f64,
    sound_mps: f64,
    echo_s: f64,
    mag_bias_u_t: f64,
    pump_w: f64,
    pump_lpm: f64,
    pickup_m: f64,
    prime_m: f64,
    probe_cd: f64,
    response_s: f64,
    warmup_s: f64,
    sample_depth_m: f64,
    calibration_scale: f64,
    fouling_per_hour: f64,
    queue_depth: u64,
    upload_ms: u64,
    air_c: f64,
    irradiance: f64,
    sun_elevation_rad: f64,
    sun_bearing_rad: f64,
    shadow: f64,
    sea_drag: f64,
    deck_fraction: f64,
    receiver_recovery_ms: u64,
    watch_interval_ms: u64,
    report_j: f64,
    position_rate_mps: f64,
    voltage_hysteresis_v: f64,
    status_ms: u64,
    minimum_test_w: f64,
    host_start_ms: u64,
    branch_start_ms: u64,
    fix_arm_m: f64,
    fix_height_m: f64,
    wind_clock_divisions: f64,
    simulated_load_proof: bool,
    prequalified: bool,
    trip_v: f64,
    release_v: f64,
    dwell_ms: u64,
    attempt_limit: u64,
    poll_ms: u64,
    standby_input_w: f64,
    capacity_wh: f64,
    control_w: f64,
    navigation_w: f64,
    journal_w: f64,
    wind_w: f64,
    radio_active_w: f64,
    radio_idle_w: f64,
    payload_w: f64,
    conversion: f64,
    ais_w: f64,
    voltage_limit_v: f64,
    uv_v: f64,
    derate_c: f64,
    stop_c: f64,
    command_a: f64,
    phase_limit_a: f64,
    wing_ratio: f64,
    helm_ratio: f64,
    deck_area: f64,
    efficiency: f64,
    limit_w: f64,
    awake_w: f64,
    sleep_w: f64,
    probe_area: f64,
    fingerprint: String,
    probe: V,
    pub pump: bool,
    pub transmitting: [bool; 2],
    pub events: Vec<Event>,
    #[serde(default)]
    replay: Option<Replay>,
    #[serde(default)]
    pub carry: Carry,
}

#[derive(Serialize, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
struct Replay {
    // Host decoder outcomes sampled by report index; acoustic residuals in m/s.
    decoded: Vec<[Option<Fix>; 2]>,
    residual: Vec<[f64; 2]>,
}
#[derive(Serialize, Deserialize, Clone, Copy, PartialEq, Debug)]
pub enum Failure {
    Watch,
    Recovery,
    Weather,
    Link,
    Mast,
    Receiver,
    Silence,
    Lab,
    Wind,
    Axis,
    Brake,
    Short,
    Shadow,
    PumpBlocked,
    PumpDry,
    Nav,
    Bias,
    Calibration,
    Brownout,
    FailedStart,
    Interference,
    Host,
}
#[derive(Serialize, Deserialize, Clone)]
#[serde(deny_unknown_fields)]
pub struct Event {
    fault: Failure,
    start: u64,
    end: u64,
}

impl Installation {
    pub fn active(&self, x: Failure, t: u64) -> bool {
        self.events
            .iter()
            .any(|e| e.fault == x && (e.start..e.end).contains(&t))
    }
    pub fn validate(&self, c: &Config, j: &Job) -> bool {
        let p = self;
        p.version == "SC-01-I1"
            && p.keel_variant == "K1"
            && p.wind_variant == "W1F"
            && p.lab == "HAB-01A"
            && !p.motor.is_empty()
            && !p.ais.is_empty()
            && c.loft
                .as_ref()
                .is_some_and(|h| h.fingerprint == p.fingerprint)
            && j.sensor.is_some()
            && j.h1_steering.is_some()
            && j.span_strips.is_some()
            && j.worm
                .is_some_and(|d| d.matches(p.wing_ratio, p.phase_limit_a))
            && j.helm_drive
                .is_some_and(|d| d.matches(p.helm_ratio, p.phase_limit_a))
            && j.ingress.as_ref().is_some_and(|i| {
                !i.unpowered
                    && i.cycle_ms.is_none()
                    && (0.0..=i.steering.volume()).contains(&self.carry.steering_m3)
            })
            && (p.capacity_wh - c.initial).abs() < 1e-8
            && p.full_v > p.empty_v
            && p.empty_v > p.uv_v
            && p.voltage_limit_v > p.empty_v
            && p.pack_ohm >= 0.
            && p.trip_a > 0.
            && p.stop_c > p.derate_c
            && p.phase_limit_a >= p.command_a
            && p.command_a > 0.
            && p.report_ms >= 500
            && p.report_ms % 500 == 0
            && p.radio_delay_ms < p.report_ms
            && p.stale_ms > p.report_ms
            && p.stale_ms <= 60000
            && p.receiver_recovery_ms <= 60000
            && p.watch_interval_ms == 500
            && p.status_ms >= 100
            && p.status_ms % 100 == 0
            && p.poll_ms == c.control_ms
            && p.dwell_ms > 0
            && p.attempt_limit > 0
            && p.minimum_test_w > 0.
            && p.release_v > p.trip_v
            && p.trip_v > 0.
            && p.standby_input_w >= 0.
            && p.wind_clock_divisions >= 1.
            && p.air_c > -273.15
            && p.sample_depth_m >= 0.
            && p.fix_arm_m.abs() < c.length
            && p.fix_height_m.abs() < c.length
            && p.host_start_ms <= 60000
            && p.branch_start_ms <= 60000
            && p.upload_ms >= 100
            && p.upload_ms % 100 == 0
            && p.queue_depth > 0
            && p.queue_depth <= 4096
            && p.probe.is_finite()
            && p.probe.length() < c.length
            && p.conversion > 0.
            && p.clock_hz > 0.
            && p.acoustic_path_m > 0.
            && p.sound_mps > 100.
            && p.response_s > 0.
            && p.prime_m > p.pickup_m
            && p.warmup_s >= 0.
            && p.range_m > 0.
            && [
                p.efficiency,
                p.loss,
                p.shadow,
                p.conversion,
                p.deck_fraction,
            ]
            .iter()
            .all(|x| (0.0..=1.).contains(x))
            && [
                p.sea_drag,
                p.irradiance,
                p.ais_w,
                p.control_w,
                p.navigation_w,
                p.radio_active_w,
                p.radio_idle_w,
                p.wind_w,
                p.journal_w,
                p.payload_w,
                p.pump_w,
                p.pump_lpm,
                p.probe_area,
                p.probe_cd,
                p.deck_area,
                p.limit_w,
                p.awake_w,
                p.sleep_w,
                p.fix_error_m,
                p.drift_mps,
                p.fouling_per_hour,
                p.report_j,
                p.pickup_m,
                p.position_rate_mps,
                p.voltage_hysteresis_v,
            ]
            .iter()
            .all(|x| *x >= 0.)
            && p.events
                .iter()
                .all(|e| e.start < e.end && e.start % 100 == 0 && e.end % 100 == 0)
            && p.replay.as_ref().is_none_or(|r| {
                r.decoded.len() as u64 == j.scenario.seconds.saturating_mul(1000) / p.report_ms + 1
                    && !r.residual.is_empty()
                    && r.decoded.iter().enumerate().all(|(k, pair)| {
                        pair.iter().enumerate().all(|(i, f)| {
                            f.is_none_or(|v| {
                                v.source_ms == k as u64 * p.report_ms
                                    && v.id == 100000001 + i as u32
                                    && v.channel == (k + i) % 2
                                    && v.position.is_finite()
                                    && v.velocity.is_finite()
                            })
                        })
                    })
            })
            && p.carry.pending.len() <= p.queue_depth as usize
            && p.carry.pending.iter().all(|r| r.ms <= p.carry.clock_ms)
            && p.carry.clock_ms <= 8640000000
    }
    pub fn hydro(&self) -> (V, f64, f64) {
        (self.probe, self.probe_area * self.probe_cd, self.sea_drag)
    }
}

#[derive(Clone, Copy, Serialize, Deserialize)]
struct Fix {
    source_ms: u64,
    id: u32,
    position: V,
    velocity: V,
    channel: usize,
}
#[derive(Default, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Carry {
    #[serde(default)]
    pub steering_m3: f64,
    clock_ms: u64,
    pending: VecDeque<Reading>,
    signal: [f64; 3],
    temperature: [f64; 2],
}
#[derive(Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Reading {
    ms: u64,
    depth_m: f64,
    channels: [f64; 3],
    valid: bool,
}
#[derive(Default, Serialize)]
pub(super) struct Equipment {
    #[serde(skip)]
    pub p: Option<Box<Installation>>,
    #[serde(skip)]
    waiting: [Option<Fix>; 2],
    #[serde(skip)]
    own: Option<(u64, V, V)>,
    #[serde(skip)]
    last_report: u64,
    #[serde(skip)]
    recovering: bool,
    #[serde(skip)]
    wake: u64,
    #[serde(skip)]
    loss_latched: bool,
    #[serde(skip)]
    tx_until: u64,
    #[serde(skip)]
    warm_s: f64,
    #[serde(skip)]
    journal: Vec<Reading>,
    #[serde(skip)]
    received: Vec<u64>,
    pub carry: Carry,
    pub inhibit: Option<Failure>,
    pub reason_ms: Option<u64>,
    tracks: [Option<Fix>; 2],
    pub age_ms: [Option<u64>; 2],
    pub uncertainty_m: [f64; 2],
    pub cpa_m: [Option<f64>; 2],
    pub tcpa_s: [Option<f64>; 2],
    pub reports: u64,
    pub missed: u64,
    pub stale: u64,
    pub restarts: u64,
    pub host: bool,
    pub boot: u64,
    pub recovered: bool,
    pub failed_starts: u64,
    pub proving_ms: u64,
    pub status_sent: u64,
    pub status_missed: u64,
    pub motion_latched: bool,
    pub battery_w: f64,
    pub return_margin_wh: f64,
    #[serde(skip)]
    qualified_at: Option<u64>,
    #[serde(skip)]
    proof_since: Option<u64>,
    pub healthy: bool,
    pub wind_mps: [f64; 2],
    pub rejected_wind: u64,
    pub mast: bool,
    pub nav: bool,
    pub link: bool,
    pub pack_v: f64,
    pub bus_a: f64,
    pub peak_a: f64,
    pub brownout: bool,
    pub trip: bool,
    pub drive_w: f64,
    pub service_w: f64,
    pub lab_w: f64,
    pub radio_w: f64,
    pub solar_w: f64,
    pub solar_wh: f64,
    pub drive_wh: f64,
    pub service_wh: f64,
    pub lab_wh: f64,
    pub radio_wh: f64,
    pub rejected_wh: f64,
    pub dissipation_wh: f64,
    pub pump_wh: f64,
    pub pumped_l: f64,
    pub pumping: bool,
    pub depth_m: f64,
    pub valid: u64,
    pub rejected: u64,
    pub dropped: u64,
    pub uploaded: u64,
    pub avoided_s: f64,
    pub avoidance_wh: f64,
    pub enabled: bool,
}

impl Equipment {
    pub fn locked_out(&self) -> bool {
        self.p
            .as_ref()
            .is_some_and(|p| self.failed_starts >= p.attempt_limit)
    }
    pub fn new(p: Box<Installation>, wh: f64) -> Self {
        let v = p.empty_v + (p.full_v - p.empty_v) * wh / p.capacity_wh;
        Self {
            pack_v: v,
            brownout: !p.prequalified,
            host: p.prequalified,
            boot: u64::from(p.prequalified),
            carry: p.carry.clone(),
            p: Some(p),
            ..Default::default()
        }
    }
    pub fn interlock(&mut self, t: u64) {
        use Failure::*;
        let p = self.p.as_ref().unwrap();
        // An outage invalidates the previous motion lease. Recovery of the
        // host does not rearm the drives. A failed start restarts the dwell.
        let was_host = self.host;
        if p.active(Brownout, t) || p.active(Host, t) || self.pack_v <= p.trip_v {
            self.brownout = true;
            self.proof_since = None;
            self.qualified_at = None;
            self.proving_ms = 0;
        } else if self.brownout {
            if self.pack_v >= p.release_v
                && p.simulated_load_proof
                && self.failed_starts < p.attempt_limit
            {
                self.proving_ms = t - *self.proof_since.get_or_insert(t);
                if self.proving_ms >= p.dwell_ms {
                    if p.active(FailedStart, t) {
                        self.failed_starts += 1;
                        self.proof_since = None;
                        self.proving_ms = 0;
                    } else {
                        self.brownout = false;
                        self.qualified_at = Some(t);
                    }
                }
            } else {
                self.proof_since = None;
                self.proving_ms = 0;
            }
        }
        self.host = !self.brownout && self.qualified_at.is_none_or(|q| t >= q + p.host_start_ms);
        self.recovered = self.host && !was_host;
        if self.recovered {
            self.boot += 1;
        }
        let branch = self.host
            && self
                .qualified_at
                .is_none_or(|q| t >= q + p.host_start_ms + p.branch_start_ms);
        self.mast = branch && !p.active(Mast, t);
        self.nav = branch && !p.active(Nav, t);
        self.link = self.mast && !p.active(Link, t);
        let lost = !self.mast || p.active(Receiver, t);
        if lost && !self.recovering {
            self.restarts += 1;
            self.recovering = true;
            self.waiting = [None; 2];
            self.loss_latched = true;
        }
        if lost {
            self.wake = t + p.receiver_recovery_ms;
        }
        self.recovering = lost;
        self.healthy = !lost && t >= self.wake;
        self.trip |= p.active(Short, t);
        self.motion_latched |= self.trip || !self.host || p.active(Axis, t) || p.active(Brake, t);
        self.enabled = branch && !self.motion_latched;
        let cause = [
            Watch, Recovery, Weather, Link, Mast, Receiver, Axis, Brake, Short, Host, Nav, Brownout,
        ]
        .into_iter()
        .find(|&f| p.active(f, t))
        .or(if self.trip {
            Some(Short)
        } else if self.brownout {
            Some(Brownout)
        } else {
            None
        });
        if self.inhibit.is_none() && cause.is_some() {
            self.inhibit = cause;
            self.reason_ms = Some(t);
        }
        if (self.carry.clock_ms + t) % p.status_ms == 0 {
            if self.link {
                self.status_sent += 1;
                self.tx_until = t + p.watch_interval_ms;
            } else {
                self.status_missed += 1;
            }
        } else if t % p.upload_ms == 0 && self.link && t >= self.tx_until {
            if let Some(record) = self.carry.pending.pop_front() {
                self.uploaded += 1;
                self.received.push(record.ms);
                self.tx_until = t + p.watch_interval_ms;
            }
        }
    }
    pub fn antenna(&self, c: &Config) -> V {
        let p = self.p.as_ref().unwrap();
        V::new(p.fix_arm_m, 0., p.fix_height_m) - c.cg
    }
    pub fn own_fix(&mut self, packet: &Packet) {
        let v = packet.data;
        self.own = Some((
            packet.capture,
            V::new(v[0] as f64, v[1] as f64, 0.),
            V::new(v[2] as f64, v[3] as f64, 0.),
        ));
    }
    pub fn scan(
        &mut self,
        now: u64,
        seed: u64,
        actors: [Option<Actor>; 2],
        traffic: Option<&contacts::Traffic>,
        packet: &mut Packet,
    ) -> [Option<usize>; 2] {
        let p = self.p.as_ref().unwrap();
        let mut labels = [None; 2];
        packet.received = now;
        // Generate independent position reports. No ground-truth range, identity or
        // visibility passes into the controller's observation packet.
        let t = now as f64 / 1000.;
        let own = self
            .own
            .map(|(at, pos, vel)| (pos + vel * ((now - at) as f64 / 1000.), vel));
        if self.healthy && now % p.report_ms == 0 {
            let mut signals = [None; 2];
            for (i, a) in actors.into_iter().enumerate() {
                if let Some(a) = a.filter(|_| p.transmitting[i]) {
                    let d = (a.pos(t) - own.map_or(V::ZERO, |x| x.0)).length().max(1.);
                    signals[i] = Some(d);
                }
            }
            for (i, a) in actors.into_iter().enumerate() {
                let Some(d) = signals[i] else { continue };
                let a = a.unwrap();
                let k = now / p.report_ms;
                let n = |s: u64| 2. * uniform(seed, 500 + i as u64 * 12 + s, now) - 1.;
                let weak =
                    signals[1 - i].is_some_and(|other| 20. * (d / other).log10() > p.near_far_db);
                let ok = p.replay.as_ref().map_or_else(
                    || uniform(seed, 600 + i as u64, now) >= p.loss,
                    |r| r.decoded[k as usize][i].is_some(),
                );
                if !ok
                    || weak
                    || d > p.range_m
                    || p.active(Failure::Silence, now)
                    || (i == 1 && p.active(Failure::Interference, now))
                    || traffic.is_some_and(|q| q.occluded(i, now))
                {
                    self.missed += 1;
                    continue;
                }
                let decoded = p.replay.as_ref().and_then(|r| r.decoded[k as usize][i]);
                let v = decoded.map_or(a.velocity, |x| x.velocity);
                self.waiting[i] = Some(Fix {
                    source_ms: now,
                    id: 100000001 + i as u32,
                    position: decoded.map_or_else(|| a.pos(t), |x| x.position)
                        + p.fix_error_m * V::new(n(0), n(1), 0.),
                    velocity: v + p.position_rate_mps * V::new(n(2), n(3), 0.),
                    channel: (i + k as usize) % 2,
                });
            }
        }
        packet.valid = u8::from(self.healthy && !traffic.is_some_and(|q| q.blind(now)));
        for i in 0..2 {
            if self.waiting[i].is_some_and(|r| r.source_ms + p.radio_delay_ms <= now) {
                let r = self.waiting[i].take().unwrap();
                if self.tracks[i].is_none_or(|last| last.source_ms < r.source_ms) {
                    self.tracks[i] = Some(r);
                    self.reports += 1;
                    self.loss_latched = false;
                }
            }
            let Some(r) = self.tracks[i] else { continue };
            let age = now - r.source_ms;
            self.age_ms[i] = Some(age);
            if age > p.stale_ms {
                packet.valid = 0;
                self.stale += 1;
                if self.inhibit.is_none() {
                    self.inhibit = Some(Failure::Silence);
                    self.reason_ms = Some(now);
                }
                continue;
            }
            let Some((pos, vel)) = own else {
                packet.valid = 0;
                continue;
            };
            let dt = age as f64 / 1000.;
            let rel = (r.position + r.velocity * dt - pos).with_z(0.);
            let dv = r.velocity - vel;
            let uncertainty = p.fix_error_m + p.drift_mps * dt;
            self.uncertainty_m[i] = uncertainty;
            let cpa = (-rel.dot(dv) / dv.length_squared().max(1e-10)).max(0.);
            self.tcpa_s[i] = Some(cpa);
            self.cpa_m[i] = Some((rel + dv * cpa).length());
            let idx = packet.count as usize;
            labels[idx] = Some(i);
            packet.data[4 * idx..4 * idx + 4].copy_from_slice(&[
                (rel.length() - uncertainty).max(0.01) as f32,
                rel.y.atan2(rel.x) as f32,
                dv.x as f32,
                dv.y as f32,
            ]);
            packet.count += 1;
        }
        if self.loss_latched {
            packet.valid = 0;
        }
        if packet.valid == 0 {
            packet.count = 0;
            labels = [None; 2];
        }
        labels
    }

    // Rotary head axes turn with the wing. Quantize reciprocal travel times,
    // then undo mount orientation before delivering the body-frame wind.
    pub fn wind(&mut self, b: &plant::State, plant: &Plant, t: u64, n: f64) -> Option<V> {
        let p = self.p.as_ref().unwrap();
        if !self.mast || p.active(Failure::Wind, t) {
            self.rejected_wind += 1;
            return None;
        }
        let w = b.apparent(
            V::new(plant.c.mast, 0., p.wind_arm_m) - plant.c.cg,
            plant.world,
            t as f64 / 1000.,
        );
        let (s, c) = b.chord_angle(plant.c).sin_cos();
        let speed = p.sound_mps * ((273.15 + p.air_c) / 293.15).sqrt();
        let sample = |u: f64| {
            let flight = |x: f64| {
                ((p.acoustic_path_m / (speed + x) + p.echo_s * n)
                    * p.clock_hz
                    * p.wind_clock_divisions)
                    .round()
                    / (p.clock_hz * p.wind_clock_divisions)
            };
            p.acoustic_path_m * 0.5 * (1. / flight(u) - 1. / flight(-u))
        };
        let mut x = sample(c * w.x + s * w.y);
        let mut y = sample(-s * w.x + c * w.y);
        if let Some(r) = &p.replay {
            let residual = r.residual[(t / 200) as usize % r.residual.len()];
            x += residual[0];
            y += residual[1];
        }
        if !x.is_finite() || !y.is_finite() {
            self.rejected_wind += 1;
            return None;
        }
        self.wind_mps = [c * x - s * y, s * x + c * y];
        Some(V::new(self.wind_mps[0], self.wind_mps[1], 0.))
    }
    pub fn magnetic(&self, t: u64) -> f32 {
        let p = self.p.as_ref().unwrap();
        (p.mag_bias_u_t
            * (self.drive_w / self.pack_v.max(1.) + u8::from(p.active(Failure::Bias, t)) as f64))
            as f32
    }
    pub fn feed(&mut self, wing: &mut worm::Drive, helm: &mut worm::Drive) {
        let p = self.p.as_ref().unwrap();
        for (i, d) in [wing, helm].into_iter().enumerate() {
            let temp = d.supply(
                self.pack_v.min(p.voltage_limit_v),
                p.command_a,
                p.phase_limit_a,
                p.derate_c,
                p.stop_c,
                self.carry.temperature[i],
            );
            self.carry.temperature[i] = temp;
        }
    }
    pub fn step(
        &mut self,
        t: u64,
        dt: f64,
        b: &plant::State,
        world: &World,
        drive: f64,
        mut bay: Option<&mut ingress::StateLog>,
        mode: Mode,
    ) -> f64 {
        use Failure::*;
        let p = self.p.as_ref().unwrap();
        let dh = dt / 3600.;
        let arm = b.point(p.probe);
        self.depth_m = world.elevation(arm, t as f64 / 1000.) - arm.z;
        let submerged = self.depth_m >= p.sample_depth_m;
        let lab = !p.active(Lab, t) && self.nav;
        self.warm_s = if lab && submerged {
            self.warm_s + dt
        } else {
            0.
        };
        if lab && submerged {
            // Normalized synthetic pigment, accessory pigment and turbidity.
            let scale = p.calibration_scale
                * (1. - p.fouling_per_hour * (self.carry.clock_ms + t) as f64 / 3600000.).max(0.);
            let patch = (-((arm.x - 25.) / 8.).powi(2)).exp();
            for (x, target) in self.carry.signal.iter_mut().zip([
                1. + patch,
                0.4 + patch,
                0.7 + 0.1 * self.depth_m,
            ]) {
                *x += (scale * target - *x) * (-(-dt / p.response_s).exp_m1());
            }
        }
        let mut pump = 0.;
        if let Some(x) = bay.as_mut() {
            self.pumping = p.pump
                && !self.brownout
                && (x.depth_m >= p.prime_m || self.pumping && x.depth_m > p.pickup_m);
            if self.pumping {
                pump = p.pump_w;
                if !p.active(PumpBlocked, t) && !p.active(PumpDry, t) {
                    let volume = (p.pump_lpm * dt / 60000.).min(x.main_m3);
                    x.main_m3 -= volume;
                    self.pumped_l += volume * 1000.;
                }
            }
        }
        let sun = V::new(
            p.sun_bearing_rad.cos() * p.sun_elevation_rad.cos(),
            p.sun_bearing_rad.sin() * p.sun_elevation_rad.cos(),
            p.sun_elevation_rad.sin(),
        );
        let local = b.q.conjugate() * sun;
        let shade = if p.active(Shadow, t) {
            0.
        } else {
            1. - p.shadow
                * ((b.sail + std::f64::consts::FRAC_PI_2).sin() * local.x
                    - (b.sail + std::f64::consts::FRAC_PI_2).cos() * local.y)
                    .abs()
        };
        let solar = if sun.z > 0. {
            (p.irradiance * p.deck_area * p.deck_fraction * p.efficiency * local.z.max(0.) * shade)
                .min(p.limit_w)
        } else {
            0.
        };
        self.solar_w = solar;
        self.service_w = if self.host {
            p.control_w + p.journal_w
        } else {
            p.standby_input_w
                + if self.brownout && p.simulated_load_proof && self.failed_starts < p.attempt_limit
                {
                    p.minimum_test_w
                } else {
                    0.
                }
        } + if self.nav { p.navigation_w } else { 0. }
            + if self.mast {
                p.wind_w + p.ais_w / p.conversion
            } else {
                0.
            }
            + if solar > 0. { p.awake_w } else { p.sleep_w };
        self.radio_w = if !self.mast {
            0.
        } else if t < self.tx_until {
            p.radio_active_w
        } else {
            p.radio_idle_w
        };
        self.radio_w += (self.reports - self.last_report) as f64 * p.report_j / dt;
        self.last_report = self.reports;
        self.lab_w = if lab { p.payload_w } else { 0. };
        let drive = if self.host { drive } else { 0. };
        self.drive_w = drive;
        let demand = drive + self.service_w + self.lab_w + self.radio_w + pump;
        let net = demand - solar;
        let open = p.empty_v + (p.full_v - p.empty_v) * b.wh / p.capacity_wh;
        let disc = open * open - 4. * p.pack_ohm * net;
        self.pack_v = ((open + disc.max(0.).sqrt()) * 0.5).min(p.full_v);
        self.bus_a = net / self.pack_v.max(1.);
        self.peak_a = self.peak_a.max(self.bus_a.abs());
        self.trip |= self.bus_a > p.trip_a || disc < 0.;
        self.trip |= self.pack_v <= p.uv_v;
        let heat = self.bus_a.powi(2) * p.pack_ohm;
        self.dissipation_wh += heat * dh;
        self.drive_wh += drive * dh;
        self.service_wh += self.service_w * dh;
        self.lab_wh += self.lab_w * dh;
        self.radio_wh += self.radio_w * dh;
        self.solar_wh += solar * dh;
        self.pump_wh += pump * dh;
        if mode == Mode::Avoid {
            self.avoided_s += dt;
            self.avoidance_wh += demand * dh;
        }
        let remaining = b.wh - (net + heat) * dh;
        self.battery_w = (b.wh - remaining.clamp(0., p.capacity_wh)) / dh;
        self.rejected_wh += (remaining - p.capacity_wh).max(0.);
        remaining.clamp(0., p.capacity_wh)
    }
    pub fn observe(&mut self, t: u64, settled: bool) {
        let p = self.p.as_ref().unwrap();
        let valid = settled
            && self.warm_s >= p.warmup_s
            && self.depth_m >= p.sample_depth_m
            && self.inhibit.is_none()
            && !p.active(Failure::Calibration, t)
            && !p.active(Failure::Lab, t);
        let record = Reading {
            ms: self.carry.clock_ms + t,
            depth_m: self.depth_m,
            channels: self.carry.signal,
            valid,
        };
        self.journal.push(record.clone());
        if valid {
            self.valid += 1;
        } else {
            self.rejected += 1;
        }
        if self.carry.pending.len() < p.queue_depth as usize {
            self.carry.pending.push_back(record);
        } else {
            self.dropped += 1;
        }
    }
    pub fn summary(&self, t: u64) -> Value {
        let mut v = json!(self);
        v["carry"]["clock_ms"] = json!(self.carry.clock_ms + t);
        v["journal"] = json!(self.journal);
        v["received_ms"] = json!(self.received);
        v
    }
}
