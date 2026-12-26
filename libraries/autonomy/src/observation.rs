//! Fixed-capacity observation receiver. V2 raw MEMS is the default. V1
//! solved attitude is available only through the explicit legacy constructor.
use crate::{angle, unit};
use libm::{atan2f, hypotf};
pub const GNSS: usize = 0;
pub const IMU: usize = 1;
pub const WIND: usize = 2;
pub const STATUS: usize = 3;
pub const SCAN: usize = 4;
pub const MAG: usize = 5;
// The V2 trial requires an accepted magnetic observation within 1.5 s.
pub const MAX_AGE: [u64; 6] = [5000, 300, 1000, 500, 1500, 1500];
// Trial observability limits for vertical motion only. Horizontal navigation
// and the independent 300 ms attitude safety check retain their own validity.
pub const HEAVE_MAX_AGE_MS: u64 = 150;
pub const HEAVE_MAX_GAP_MS: u64 = 100;
pub const HEAVE_WARMUP_MS: u64 = 6000;
pub const HEAVE_POLE_RAD_S: f32 = 0.5;
// Existing attitude domain shared by the estimator and health supervisor.
pub const MAX_ROLL_RAD: f32 = 1.1;
pub const MAX_PITCH_RAD: f32 = 0.95;

/// Milliseconds in the current boot epoch. Sequence increases independently per
/// channel. V2 GNSS = E,N,VE,VN,U,VU at CG in m and m/s. IMU = 3 body
/// FLU angular rates (rad/s), then 3 FLU specific forces at IMU (m/s²).
/// MAG = 3 calibrated FLU field components in microtesla.
/// V1 GNSS = E,N,VE,VN. IMU = yaw,yaw rate,roll,pitch,Earth-up gravity-
/// compensated acceleration at the CG. V1 has no magnetometer.
/// Wind = apparent FROM in body axes, speed. Status = Wh, sail/rudder radians,
/// affirmative safety permission. Scan = up to two [range,bearing ENU,dVE,dVN].
#[derive(Clone, Copy, Default, Debug)]
#[repr(C)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Packet {
    pub capture: u64,
    pub received: u64,
    pub epoch: u32,
    pub sequence: u32,
    pub version: u8,
    pub channel: u8,
    pub valid: u8,
    pub count: u8,
    pub data: [f32; 8],
}

#[derive(Default, Copy, Clone, Debug)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Belief {
    /// Raw MEMS solution as of nav_at_ms in boot milliseconds. V1 has no
    /// 3D solution or covariance. Zero fields there mean unavailable.
    pub nav_valid: bool,
    pub nav_at_ms: u64,
    pub z: f32,
    pub vz: f32,
    /// Unit quaternion (w,x,y,z) rotating body FLU into ENU and measured
    /// body angular rates with estimated gyro bias removed, rad/s.
    pub q_body_to_enu: [f32; 4],
    pub body_rate: [f32; 3],
    pub gyro_bias: [f32; 3],
    pub accel_bias: [f32; 3],
    /// Diagonal at nav_at_ms: ENU position, ENU velocity, local attitude,
    /// body gyro bias, body accelerometer bias. Units are squared SI.
    pub nav_variance: [f32; 15],
    pub gnss_rejected: u32,
    pub mag_rejected: u32,
    pub x: f32,
    pub y: f32,
    pub vx: f32,
    pub vy: f32,
    pub yaw: f32,
    pub rate: f32,
    pub roll: f32,
    pub pitch: f32,
    /// CG displacement in metres, positive up relative to an estimated local
    /// mean. Only meaningful with heave_valid. Use heave_m for live consumers.
    pub heave: f32,
    pub heave_valid: bool,
    /// IMU capture time in milliseconds in this boot epoch, not arrival time.
    pub heave_at_ms: u64,
    /// Trial-only conditional deviation. Use only with valid heave and a
    /// present encounter. The baseline has no uncertainty estimate.
    #[cfg_attr(feature = "host", serde(skip_serializing_if = "no_deviation"))]
    pub heave_sigma_m: f32,
    #[cfg_attr(feature = "host", serde(skip_serializing_if = "Option::is_none"))]
    pub encounter: Option<crate::Encounter>,
    #[cfg_attr(feature = "host", serde(skip_serializing_if = "Option::is_none"))]
    pub current: Option<crate::Drift>,
    pub apparent: f32,
    /// Apparent wind speed in m/s at the same capture as the signed
    /// body-frame apparent wind angle above. Check WIND freshness separately.
    #[cfg_attr(feature = "host", serde(skip_serializing))]
    pub apparent_speed_mps: f32,
    pub wind_from: f32,
    pub variance: f32,
    pub wh: f32,
    pub sail: f32,
    pub rudder: f32,
    pub permitted: bool,
}

#[cfg(feature = "host")]
fn no_deviation(v: &f32) -> bool {
    *v == 0.
}

impl Belief {
    /// Return vertical motion only after acquisition and while fresh at now.
    pub fn heave_m(&self, now: u64) -> Option<f32> {
        (self.heave_valid
            && self.heave.is_finite()
            && now.checked_sub(self.heave_at_ms)? <= HEAVE_MAX_AGE_MS)
            .then_some(self.heave)
    }

    pub(crate) fn outside_tilt(&self) -> bool {
        self.roll.abs() > MAX_ROLL_RAD || self.pitch.abs() > MAX_PITCH_RAD
    }
}

/// Causal acceleration-to-displacement filter H(s) = s / (s + p)^3.
/// The zero at DC rejects constant accelerometer bias and defines the moving
/// local mean. At high frequency it approaches double integration. Long waves
/// are attenuated and phase is frequency dependent. No absolute datum or
/// incoming wave phase can be recovered from this observation alone.
#[derive(Default)]
struct Heave {
    start: Option<u64>,
    at_ms: u64,
    value: f32,
    ready: bool,
    last_acceleration: f32,
    stages: [f32; 3],
}

impl Heave {
    fn reset(&mut self, b: &mut Belief) {
        *self = Self::default();
        self.publish(b);
    }
    fn publish(&self, b: &mut Belief) {
        b.heave = self.value;
        b.heave_at_ms = self.at_ms;
        b.heave_valid = self.ready;
    }
    fn observe(&mut self, capture: u64, acceleration: f32) {
        let gap = capture.saturating_sub(self.at_ms);
        if self.start.is_none() || !(1..=HEAVE_MAX_GAP_MS).contains(&gap) {
            *self = Self::default();
            self.start = Some(capture);
        } else {
            // Trapezoidal integration of each leaky stage using actual capture
            // intervals. Preserve both ends of the previous stage's sample.
            let p = HEAVE_POLE_RAD_S;
            let dt = gap as f32 * 0.001;
            let gain = dt / (2. + p * dt);
            let mut sum = self.last_acceleration + acceleration;
            for stage in &mut self.stages {
                let old = *stage;
                *stage += gain * (sum - 2. * p * old);
                sum = old + *stage;
            }
            self.value = self.stages[1] - p * self.stages[2];
            self.ready = self.start.is_some_and(|t| capture - t >= HEAVE_WARMUP_MS);
        }
        self.at_ms = capture;
        self.last_acceleration = acceleration;
    }
}

#[derive(Default)]
pub struct Receiver {
    pub roll: crate::roll::Observer,
    #[cfg(feature = "host")]
    pub balance: Option<(u64, f32)>,
    pub sonic: crate::sonic::Estimator,
    #[cfg(feature = "host")]
    pub water_watch: Option<WaterWatch>,
    pub estimate: Belief,
    #[cfg(any(feature = "host", feature = "drive-health"))]
    pub drive_health: Option<crate::DriveHealth>,
    latest: [Option<Packet>; 6],
    // A rejected update after an explicit sensor invalidation cannot
    // resurrect an older accepted aid on the way to a new posterior.
    invalid_fix: Option<u64>,
    invalid_field: Option<u64>,
    legacy: bool,
    navigation: crate::navigation::Navigation,
    heave: Heave,
    wave: Option<crate::wave::Observer>,
    monitor: bool,
    wind: [f32; 2],
    /// A recovered status in the same grant cannot erase an earlier denial.
    pub(crate) denied: bool,
    pub(crate) minimum_wh: Option<f32>,
}
impl Receiver {
    /// Bind the surveyed GNSS arm before alignment. Never change frames
    /// under a live replay buffer or reinterpret V1 position packets.
    #[cfg(feature = "host")]
    pub fn install_fix_arm(&mut self, arm: [f32; 3]) -> bool {
        if self.legacy
            || self.latest.iter().any(Option::is_some)
            || !arm.iter().all(|x| x.is_finite())
        {
            return false;
        }
        self.navigation.fix_arm = arm;
        true
    }

    #[cfg(feature = "host")]
    pub fn accepted_fix_ms(&self) -> Option<u64> {
        self.navigation.stamp(GNSS)
    }

    #[cfg(feature = "host")]
    pub(crate) fn take_replayed(&mut self) -> u16 {
        core::mem::take(&mut self.navigation.replayed_propagations)
    }
    pub(crate) fn select_wave(&mut self, mode: crate::WaveMode) -> bool {
        if self.legacy {
            return false;
        }
        self.wave = (mode != crate::WaveMode::Baseline).then(crate::wave::Observer::default);
        self.monitor = mode == crate::WaveMode::Monitor;
        true
    }
    /// Replace the height only in the local copy that command shaping sees.
    /// In monitor mode both observers have the same real acceleration input
    /// and shared navigation checks, but otherwise independent filter state.
    pub(crate) fn trim_observation(&self, b: &mut Belief, now: u64) {
        if self.monitor {
            self.heave.publish(b);
            b.heave_valid &= b.nav_valid && b.heave_m(now).is_some();
            b.encounter = None;
            b.heave_sigma_m = 0.;
        }
    }
    /// Own posterior at sensor capture, with interpolation only inside the
    /// current continuous navigation segment. No extrapolation or V1 truth.
    pub fn history(&self, at_ms: u64) -> Option<crate::OwnMotion> {
        if self.legacy || !self.estimate.nav_valid {
            return None;
        }
        self.navigation.motion_at(at_ms)
    }
    /// A fresh inertial load never substitutes for a missing WIND packet.
    pub fn roll_load(&self, now: u64) -> Option<crate::roll::Load> {
        if !self.attitude_fresh(now) || !self.fresh(GNSS, now) {
            return None;
        }
        self.roll.at(now)
    }
    fn reset_motion(&mut self) {
        self.roll.clear();
        self.heave.reset(&mut self.estimate);
        if let Some(w) = &mut self.wave {
            w.clear(&mut self.estimate);
        }
    }
    /// V1 comparison only. The packet version is fixed for this receiver.
    pub fn legacy() -> Self {
        Self {
            legacy: true,
            ..Self::default()
        }
    }
    pub(crate) fn attitude_fresh(&self, now: u64) -> bool {
        self.fresh(IMU, now) && (self.legacy || self.fresh(MAG, now))
    }
    pub fn fresh(&self, i: usize, now: u64) -> bool {
        #[cfg(any(feature = "host", feature = "drive-health"))]
        if i == crate::DRIVE_HEALTH {
            return self.drive_health.is_some_and(|h| h.healthy(now));
        }
        self.latest.get(i).copied().flatten().is_some_and(|p| {
            let at = if !self.legacy && matches!(i, GNSS | IMU | MAG) {
                let Some(t) = self.navigation.stamp(i) else {
                    return false;
                };
                if (i == GNSS && self.invalid_fix.is_some_and(|bad| bad >= t))
                    || (i == MAG && self.invalid_field.is_some_and(|bad| bad >= t))
                {
                    return false;
                }
                t
            } else {
                p.capture
            };
            p.valid == 1
                && now >= p.received
                && now.checked_sub(at).is_some_and(|age| age <= MAX_AGE[i])
        })
    }
    /// A missed cadence can leave a direct anchor. Explicit invalidation
    /// and a mismatched solution stamp cannot be treated as a packet gap.
    pub(crate) fn wind_anchor(&self, now: u64) -> bool {
        self.latest[WIND]
            .zip(self.sonic.solution)
            .is_some_and(|(p, s)| p.valid == 1 && p.capture == s.ms && p.received <= now)
    }
    /// Timestamp of the encoder pair used by the host actuator forecast.
    #[cfg(feature = "host")]
    pub(crate) fn encoder_capture(&self, now: u64) -> Option<u64> {
        self.latest[STATUS]
            .filter(|_| self.fresh(STATUS, now))
            .map(|p| p.capture)
    }

    pub fn scan(&self) -> Option<Packet> {
        self.latest[SCAN]
    }
    pub fn all(&self, now: u64) -> bool {
        #[cfg(any(feature = "host", feature = "drive-health"))]
        if self.drive_health.is_some_and(|h| !h.healthy(now)) {
            return false;
        }
        (0..if self.legacy { 5 } else { 6 }).all(|i| self.fresh(i, now))
    }
    /// Discard wrong-session, late or replayed envelopes. New negative health
    /// reports and malformed numerical payloads invalidate the prior observation.
    /// True means a usable packet reached the estimator. Aiding observations
    /// still face time alignment and innovation checks before granting freshness.
    pub fn receive(&mut self, mut p: Packet, now: u64, epoch: u32) -> bool {
        let i = p.channel as usize;
        #[cfg(feature = "host")]
        if i == WATER {
            let Some(w) = &mut self.water_watch else {
                return false;
            };
            if p.version != 2
                || p.epoch != epoch
                || p.capture != now
                || p.received != now
                || p.valid != 1
                || p.count != 1
                || !matches!(p.data[0], 0.0 | 1.0)
                || w.last.is_some_and(|t| t >= now)
            {
                return false;
            }
            w.last = Some(now);
            w.confirmed |= p.data[0] == 1.;
            return true;
        }
        #[cfg(any(feature = "host", feature = "drive-health"))]
        if i == crate::DRIVE_HEALTH {
            return self
                .drive_health
                .as_mut()
                .is_some_and(|h| h.receive(p, now, epoch));
        }
        if i >= self.latest.len()
            || (self.legacy && i == MAG)
            || p.version != if self.legacy { 1 } else { 2 }
            || p.epoch != epoch
            || p.received > now
            || p.capture > p.received
            || now - p.capture > MAX_AGE[i]
        {
            return false;
        }
        let prev = self.latest[i];
        if prev.is_some_and(|old| old.sequence >= p.sequence || old.capture >= p.capture) {
            return false;
        }
        let v = p.data;
        if p.valid != 1
            || !v.iter().all(|n| n.is_finite() && n.abs() < 100000.0)
            || match i {
                GNSS => hypotf(v[2], v[3]) > 20. || (!self.legacy && v[5].abs() > 20.),
                MAG => false,
                IMU if !self.legacy => {
                    v[..3].iter().any(|a| a.abs() >= 2000f32.to_radians())
                        || v[3..6].iter().any(|a| a.abs() >= 3. * crate::GRAVITY)
                }
                IMU => {
                    v[0].abs() > 3.15
                        || v[1].abs() > 10.
                        || v[2].abs() > 3.15
                        || v[3].abs() > 1.58
                        || v[4].abs() > 100.
                }
                WIND => {
                    (self.sonic.mount.is_none()
                        && (p.count != 0 || v[0].abs() > 3.15 || !(0.0..=60.).contains(&v[1])))
                        || (!self.legacy && !self.attitude_fresh(now))
                }
                STATUS => v[0] < 0. || v[1].abs() > 3.15 || v[2].abs() > 1.,
                _ => {
                    p.count > 2
                        || v.chunks_exact(4)
                            .take(p.count as usize)
                            .any(|a| a[0] < 0. || a[1].abs() > 3.15 || hypotf(a[2], a[3]) > 50.)
                }
            }
        {
            p.valid = 0;
        }
        let solved = if i == WIND && self.sonic.mount.is_some() && p.valid == 1 {
            let s = self.sonic.observe(&p);
            if s.is_none() {
                return false;
            }
            s
        } else {
            None
        };
        self.latest[i] = Some(p);
        if i == STATUS {
            self.denied |= p.valid != 1 || v[3] != 1.;
            if p.valid == 1 {
                self.minimum_wh = Some(self.minimum_wh.map_or(v[0], |old| old.min(v[0])));
            }
        }
        if p.valid == 0 {
            #[cfg(feature = "host")]
            if i == STATUS {
                self.balance = None;
            }
            if i == IMU {
                self.reset_motion();
                self.navigation.clear(&mut self.estimate);
            } else if !self.legacy && matches!(i, GNSS | MAG) {
                if i == GNSS {
                    self.invalid_fix = Some(p.capture);
                } else {
                    self.invalid_field = Some(p.capture);
                }
                self.estimate.nav_valid = false;
                self.reset_motion();
            }
            return false;
        }
        if !self.legacy && matches!(i, GNSS | IMU | MAG) {
            let az = self.navigation.receive(p, &mut self.estimate);
            let available = self.attitude_fresh(now) && self.fresh(GNSS, now);
            let b = &mut self.estimate;
            b.nav_valid = available;
            if i == IMU {
                self.sonic.pose(b);
                self.roll.observe(b, &p, az);
            }
            if !available || b.outside_tilt() || (i == IMU && now - p.capture > HEAVE_MAX_AGE_MS) {
                self.reset_motion();
            } else if let Some(w) = &mut self.wave {
                if let Some(a) = az {
                    if self.monitor {
                        self.heave.observe(p.capture, a);
                    }
                    w.observe(b, p.capture, a);
                } else if i == GNSS && self.navigation.stamp(GNSS) == Some(p.capture) {
                    w.velocity(p.capture, v[5]);
                }
            } else if let Some(a) = az {
                self.heave.observe(p.capture, a);
                self.heave.publish(b);
            }
            return true;
        }
        let b = &mut self.estimate;
        let dt = prev
            .filter(|old| old.valid == 1)
            .map_or(0., |old| (p.capture - old.capture) as f32 * 0.001);
        match i {
            GNSS => {
                // Isotropic random-walk position error with observed ground velocity as input.
                let pred = b.variance + 0.09 * dt;
                let k = if dt == 0. || dt > 2. {
                    1.
                } else {
                    pred / (pred + 0.0625)
                };
                b.x = (b.x + b.vx * dt) * (1. - k) + v[0] * k;
                b.y = (b.y + b.vy * dt) * (1. - k) + v[1] * k;
                b.variance = k * 0.0625;
                b.vx = v[2];
                b.vy = v[3];
            }
            IMU => {
                b.rate = v[1];
                b.yaw = if dt == 0. {
                    v[0]
                } else {
                    let yaw = b.yaw + b.rate * dt;
                    angle(yaw + 0.35 * angle(v[0] - yaw))
                };
                b.roll = v[2];
                b.pitch = v[3];
                if b.outside_tilt() || now - p.capture > HEAVE_MAX_AGE_MS {
                    self.heave.reset(b);
                } else {
                    self.heave.observe(p.capture, v[4]);
                    self.heave.publish(b);
                }
            }
            WIND if solved.is_some() => {
                let s = solved.unwrap();
                b.apparent = s.apparent;
                b.apparent_speed_mps = s.apparent_speed;
                let (x, y) = unit(s.wind_from);
                let a = if dt == 0. {
                    1.
                } else {
                    1. - libm::expf(-dt / 0.55)
                };
                self.wind[0] += a * (x * s.speed - self.wind[0]);
                self.wind[1] += a * (y * s.speed - self.wind[1]);
                b.wind_from = atan2f(self.wind[1], self.wind[0]);
            }
            WIND => {
                b.apparent = v[0];
                b.apparent_speed_mps = v[1];
                let (x, y) = unit(b.yaw + v[0]);
                let a = if dt == 0. { 1. } else { 0.14 };
                self.wind[0] += a * (x * v[1] - b.vx - self.wind[0]);
                self.wind[1] += a * (y * v[1] - b.vy - self.wind[1]);
                b.wind_from = atan2f(self.wind[1], self.wind[0]);
            }
            STATUS => {
                #[cfg(feature = "host")]
                {
                    self.balance =
                        (p.count == 1 && v[4].abs() <= 100.).then_some((p.capture, v[4]));
                }
                b.wh = v[0];
                b.sail = v[1];
                self.sonic.status(p.capture, v[1]);
                b.rudder = v[2];
                b.permitted = v[3] == 1.;
            }
            _ => {}
        }
        true
    }
    /// Extrapolate from acquisition time, never from the requested scenario state.
    pub fn at(&self, now: u64) -> Belief {
        let mut b = self.estimate;
        b.heave_valid = self.fresh(IMU, now) && b.heave_m(now).is_some();
        if !self.legacy {
            b.nav_valid = self.attitude_fresh(now) && self.fresh(GNSS, now);
            b.heave_valid &= b.nav_valid;
            if !b.heave_valid {
                b.encounter = None;
                b.heave_sigma_m = 0.;
            }
            b.current = b
                .current
                .filter(|c| b.nav_valid && now >= c.at_ms && now <= c.through_ms);
            if b.nav_valid {
                let dt = now.saturating_sub(b.nav_at_ms) as f32 * 0.001;
                b.x += b.vx * dt;
                b.y += b.vy * dt;
                b.z += b.vz * dt;
            }
            return b;
        }
        if let Some(p) = self.latest[GNSS] {
            let dt = now.saturating_sub(p.capture) as f32 * 0.001;
            b.x += b.vx * dt;
            b.y += b.vy * dt;
            b.variance += dt * 0.09;
        }
        b
    }
}

#[cfg(test)]
mod tests {
    extern crate std;
    use super::*;

    fn imu(t: u64, acceleration: f32) -> Packet {
        let mut p = Packet {
            capture: t,
            received: t + 30,
            epoch: 7,
            sequence: t as u32 + 1,
            version: 1,
            channel: IMU as u8,
            valid: 1,
            ..Packet::default()
        };
        p.data[4] = acceleration;
        p
    }

    fn stationary(r: &mut Receiver, start: u64) {
        for t in (start..=start + 6000).step_by(50) {
            let p = imu(t, 0.);
            assert!(r.receive(p, p.received, 7));
            let b = r.at(p.received);
            assert_eq!(b.heave_at_ms, t);
            assert_eq!(b.heave_valid, t == start + 6000);
            assert_eq!(b.heave_m(p.received), b.heave_valid.then_some(0.));
        }
    }

    #[test]
    fn heave_expires_independently_and_reacquires_from_capture_time() {
        let mut r = Receiver::legacy();
        assert_eq!(r.at(0).heave_m(0), None);
        stationary(&mut r, 0);
        assert_eq!(r.estimate.heave_m(5999), None);
        // Duplicate, wrong-boot and out-of-window envelopes cannot refresh or
        // erase a good sample. The next accepted 100 ms gap is still valid.
        assert!(!r.receive(imu(6000, 1.), 6080, 7));
        assert!(!r.receive(imu(6050, 1.), 6080, 8));
        assert_eq!(r.at(6150).heave_m(6150), Some(0.));
        assert!(!r.at(6151).heave_valid);
        assert!(r.fresh(IMU, 6151));
        assert!(r.receive(imu(6100, 0.), 6170, 7));
        assert!(r.at(6170).heave_valid);
        stationary(&mut r, 6201);
        assert!(!r.receive(imu(12251, 0.), 12552, 7));
        assert!(!r.at(12552).heave_valid);
        stationary(&mut r, 12600);
        assert!(!Receiver::legacy().at(0).heave_valid);
    }

    #[test]
    fn heave_loses_history_on_invalid_delayed_and_overturned_samples() {
        for (roll, pitch, acceleration, age, valid) in [
            (0., 0., f32::NAN, 30, 1),
            (0., 0., 0., 30, 0),
            (-1.11, 0., 0., 30, 1),
            (0., 0.96, 0., 30, 1),
            (0., 0., 0., 151, 1),
        ] {
            let mut r = Receiver::legacy();
            stationary(&mut r, 0);
            let mut p = imu(6050, acceleration);
            p.data[2] = roll;
            p.data[3] = pitch;
            p.valid = valid;
            p.received = p.capture + age;
            let accepted = r.receive(p, p.received, 7);
            assert_eq!(accepted, valid == 1 && acceleration.is_finite());
            assert!(!r.at(p.received).heave_valid);
            assert_eq!(r.fresh(IMU, p.received), accepted);
            stationary(&mut r, if age > 100 { 6200 } else { 6100 });
        }
    }

    /// Frozen historical 20 Hz reference, used for comparison only. The
    /// previous implementation directly published this damped integrator.
    #[derive(Default)]
    struct Previous {
        z: f32,
        velocity: f32,
    }

    impl Previous {
        fn step(&mut self, a: f32) -> f64 {
            self.velocity += 0.05 * (a - 1.2 * self.velocity - 0.6 * self.z);
            self.z += 0.05 * self.velocity;
            self.z as f64
        }
    }

    #[test]
    fn heave_response_in_combined_motion_with_acceleration_bias() {
        // Report same-time gain and positive phase lead by projecting onto
        // complete cycles. Roll and pitch vary independently. The V1 payload
        // is already vertical at the CG, so neither should rotate it again.
        const SAMPLES: u64 = 420 * 20;
        for period_s in [1.2, 2., 2.4, 2.8, 3., 5., 10.] {
            let w = core::f64::consts::TAU / period_s;
            let mut r = Receiver::legacy();
            let mut old = Previous::default();
            let mut sums = [[0f64; 4]; 2];
            for t in (0..60000 + 50 * SAMPLES).step_by(50) {
                let seconds = t as f64 * 0.001;
                let (s, c) = (w * seconds).sin_cos();
                let z = 0.1 * s;
                let a = (0.03 - w * w * z) as f32;
                let mut p = imu(t, a);
                p.data[2] = (0.32 * (3. * seconds).sin()) as f32;
                p.data[3] = (0.18 * (5. * seconds).cos()) as f32;
                assert!(r.receive(p, p.received, 7));
                let baseline = if t == 0 { 0. } else { old.step(a) };
                if t >= 60000 {
                    let estimate = r.at(p.received).heave_m(p.received).unwrap() as f64;
                    for (sum, h) in sums.iter_mut().zip([baseline, estimate]) {
                        sum[0] += h * s;
                        sum[1] += h * c;
                        sum[2] += h;
                        sum[3] += (h - z).powi(2);
                    }
                }
            }
            for (name, [s, c, offset, error]) in ["prior", "trial"].into_iter().zip(sums) {
                let gain = 2. * s.hypot(c) / (0.1 * SAMPLES as f64);
                let lead = c.atan2(s);
                let mean = offset / SAMPLES as f64;
                let rms = (error / SAMPLES as f64).sqrt();
                std::println!("{name} period={period_s}s gain={gain:.4} lead={:.2}deg bias={mean:.5}m rms={rms:.5}m", lead.to_degrees());
                if name == "trial" {
                    // Check the discrete transfer function, not field accuracy.
                    let k = 40. * (w * 0.025).tan();
                    assert!((gain - w * w * k / (0.25 + k * k).powf(1.5)).abs() < 0.001);
                    assert!((lead - 3. * (0.5 / k).atan()).abs() < 0.001);
                    assert!(mean.abs() < 0.0001);
                } else {
                    assert!((mean - 0.05).abs() < 0.0001);
                }
            }
        }
    }

    #[test]
    fn heave_rejects_constant_bias_and_recovers_from_an_acceleration_spike() {
        // One centimetre is a synthetic reporting band, not an acceptance limit.
        for spike in [false, true] {
            let mut r = Receiver::legacy();
            let mut old = Previous::default();
            let mut peak = [0f64; 2];
            let mut last = [0u64; 2];
            for t in (0..=46000).step_by(50) {
                let a = if spike && t == 6000 {
                    10.
                } else if !spike && t >= 6000 {
                    0.05
                } else {
                    0.
                };
                let p = imu(t, a);
                assert!(r.receive(p, p.received, 7));
                let baseline = old.step(a);
                if t >= 6000 {
                    let estimate = r.at(p.received).heave_m(p.received).unwrap() as f64;
                    for (i, z) in [baseline, estimate].into_iter().enumerate() {
                        peak[i] = peak[i].max(z.abs());
                        if z.abs() > 0.01 {
                            last[i] = t - 6000;
                        }
                    }
                }
            }
            std::println!(
                "spike={spike} [prior, trial] peak_m={peak:?} last_outside_1cm_ms={last:?}"
            );
            assert!(peak[1] > 0.01 && last[1] < 20000);
            assert_eq!(last[0] == 40000, !spike);
        }
    }
}

/// Experimental synchronous local contact. Silence is distinct from dry.
#[cfg(feature = "host")]
pub const WATER: usize = 7;
#[cfg(feature = "host")]
#[derive(Default, Clone, Copy)]
pub struct WaterWatch {
    pub last: Option<u64>,
    pub confirmed: bool,
}
