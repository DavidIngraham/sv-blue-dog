//! V2 instrument synthesis. Input is plant truth, output is strictly the
//! drop-in Packet transport. No solved orientation, CG height correction or
//! gravity-compensated acceleration leaves the IMU simulation.
use super::{sensors::IMU_PERIOD_MS, world::uniform};
use blue_sailing::Packet;
use glam::{DQuat, DVec3 as V};
use serde::{Deserialize, Serialize};

#[derive(Deserialize, Serialize, Clone, Copy, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum Navigation {
    Legacy,
    Mems,
}

/// Values accompany each new job. Triangular noise and residual calibration
/// half-widths use SI units except the magnetic triad (µT). Walk increments
/// have half-width proportional to the square root of elapsed seconds.
#[derive(Deserialize, Serialize, Clone)]
#[serde(deny_unknown_fields, rename_all = "camelCase")]
pub struct Sensors {
    pub imu_period_ms: u64,
    pub imu_delay_ms: u64,
    pub gnss_period_ms: u64,
    pub gnss_delay_ms: u64,
    pub mag_period_ms: u64,
    pub mag_delay_ms: u64,
    pub lever_m: V,
    #[serde(rename = "magFieldUT")]
    pub mag_field_ut: V,
    pub gyro_noise: f64,
    pub accel_noise: f64,
    pub mag_noise: f64,
    pub gyro_bias: f64,
    pub accel_bias: f64,
    pub gyro_walk: f64,
    pub accel_walk: f64,
    pub mag_walk: f64,
    pub gyro_range: f64,
    pub accel_range: f64,
    pub gnss_noise_m: V,
    pub gnss_noise_mps: V,
    pub imu_gap_start_ms: u64,
    pub imu_gap_duration_ms: u64,
}

impl Sensors {
    pub fn valid(&self) -> bool {
        // The embedded receiver uses fixed nominal alignment. Changing a
        // physical offset or field tests sensitivity to a mounting/model error.
        self.imu_period_ms == IMU_PERIOD_MS
            && [self.mag_period_ms, self.gnss_period_ms]
                .into_iter()
                .all(|p| p > 0 && p <= 10_000 && p % IMU_PERIOD_MS == 0)
            && [self.imu_delay_ms, self.mag_delay_ms, self.gnss_delay_ms]
                .into_iter()
                .all(|d| d <= 10_000)
            && self.lever_m.length() <= 2.
            && self.mag_field_ut.length() <= 5000.
            && [self.gnss_noise_m, self.gnss_noise_mps]
                .into_iter()
                .all(|v| v.min_element() >= 0. && v.max_element() <= 1000.)
            && [
                self.gyro_noise,
                self.accel_noise,
                self.mag_noise,
                self.gyro_bias,
                self.accel_bias,
                self.gyro_walk,
                self.accel_walk,
                self.mag_walk,
            ]
            .into_iter()
            .all(|n| (0.0..=1000.).contains(&n))
            && [self.gyro_range, self.accel_range]
                .into_iter()
                .all(|n| (1e-5..=1000.).contains(&n))
            && self
                .imu_gap_start_ms
                .saturating_add(self.imu_gap_duration_ms)
                <= u32::MAX as u64
    }
}

#[derive(Default)]
pub struct Errors {
    gyro: V,
    accel: V,
    mag: V,
}

fn noise(seed: u64, stream: u64, now: u64) -> V {
    let draw = |i| uniform(seed, stream + i, now) + uniform(seed, stream + i + 3, now) - 1.;
    V::new(draw(0), draw(1), draw(2))
}

fn put(p: &mut Packet, offset: usize, signal: V, range: V, quantum: V) {
    for axis in 0..3 {
        let step = quantum[axis];
        let value = (signal[axis] / step).round() * step;
        // Signed 16-bit BMI088 has one fewer positive code. IST8310 uses
        // its own 0.3 µT conversion and per-axis measurement range.
        let lo = -(range[axis] / step).floor().min(32768.) * step;
        let hi = (range[axis] / step).floor().min(32767.) * step;
        if !value.is_finite() || signal[axis].abs() >= range[axis] || value < lo || value > hi {
            p.valid = 0;
        }
        p.data[offset + axis] = if value.is_finite() {
            value.clamp(lo, hi) as f32
        } else {
            0.
        };
    }
}

impl Errors {
    /// Evolve bias even across a transport gap. Each axis and effect has an
    /// independent counter stream, unaffected by worker or packet order.
    pub fn imu(
        &mut self,
        p: &mut Packet,
        cfg: &Sensors,
        seed: u64,
        factor: f64,
        omega: V,
        specific_force: V,
    ) -> bool {
        let now = p.capture;
        if now == 0 {
            self.gyro = noise(seed, 300, 0) * cfg.gyro_bias;
            self.accel = noise(seed, 310, 0) * cfg.accel_bias;
        } else {
            let dt = (cfg.imu_period_ms as f64 / 1000.).sqrt();
            self.gyro += noise(seed, 320, now) * cfg.gyro_walk * dt;
            self.accel += noise(seed, 330, now) * cfg.accel_walk * dt;
        }
        if (cfg.imu_gap_start_ms..cfg.imu_gap_start_ms + cfg.imu_gap_duration_ms).contains(&now) {
            return false;
        }
        let gyro = omega + factor * (self.gyro + noise(seed, 340, now) * cfg.gyro_noise);
        let accel =
            specific_force + factor * (self.accel + noise(seed, 350, now) * cfg.accel_noise);
        for (offset, signal, range) in [(0, gyro, cfg.gyro_range), (3, accel, cfg.accel_range)] {
            put(p, offset, signal, V::splat(range), V::splat(range / 32768.));
        }
        true
    }

    pub fn mag(&mut self, p: &mut Packet, cfg: &Sensors, seed: u64, factor: f64, q: DQuat) {
        if p.capture > 0 {
            let dt = (cfg.mag_period_ms as f64 / 1000.).sqrt();
            self.mag += noise(seed, 360, p.capture) * cfg.mag_walk * dt;
        }
        let field = q.conjugate() * cfg.mag_field_ut
            + factor * (self.mag + noise(seed, 370, p.capture) * cfg.mag_noise);
        put(p, 0, field, V::new(1600., 1600., 2500.), V::splat(0.3));
    }
}

#[test]
fn quantization_and_saturation_are_distinct() {
    let mut p = Packet {
        valid: 1,
        ..Packet::default()
    };
    put(
        &mut p,
        0,
        V::new(1.4, -1.4, 0.1),
        V::splat(1600.),
        V::splat(0.3),
    );
    assert_eq!(&p.data[..3], &[1.5, -1.5, 0.]);
    assert_eq!(p.valid, 1);
    put(
        &mut p,
        3,
        V::new(-4., 0., 4.),
        V::splat(3.),
        V::splat(3. / 32768.),
    );
    assert_eq!(p.valid, 0);
    assert_eq!(p.data[3], -3.);
    assert!(p.data[5] < 3.);
}
