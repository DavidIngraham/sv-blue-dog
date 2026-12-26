//! Short-window aerodynamic roll moment from V2 inertial measurements.
//! FLU signs, SI units. Diagnostic only, with no wind or authority input.
use crate::{Belief, Packet, GRAVITY, HEAVE_MAX_AGE_MS, IMU_ARM};
use libm::{cosf, sinf};

pub const WINDOW_MS: u64 = 300;
const STEP: u64 = 50;
const N: usize = (WINDOW_MS / STEP) as usize + 1;

/// Virtual SC-01 fit. Gains correspond to Load::features in order.
#[derive(Clone, Copy, Debug)]
#[cfg_attr(
    feature = "host",
    derive(serde::Serialize, serde::Deserialize),
    serde(deny_unknown_fields, rename_all = "camelCase")
)]
pub struct Calibration {
    pub window_ms: u64,
    pub max_age_ms: u64,
    pub inertia_scale: f32,
    pub righting_nm: f32,
    pub cubic_nm: f32,
    pub damping_nms: f32,
    pub lateral_kg_m: f32,
    pub vertical_kg_m: f32,
    pub yaw_nms: f32,
    pub yaw_kg_m2: f32,
    pub deadband_nm: f32,
    pub vertical_fraction: f32,
}
impl Calibration {
    fn gains(self) -> [f32; 8] {
        [
            self.inertia_scale,
            self.righting_nm,
            self.cubic_nm,
            self.damping_nms,
            self.lateral_kg_m,
            self.vertical_kg_m,
            self.yaw_nms,
            self.yaw_kg_m2,
        ]
    }
    pub fn valid(self) -> bool {
        self.window_ms == WINDOW_MS
            && (1..=HEAVE_MAX_AGE_MS).contains(&self.max_age_ms)
            && self.gains().iter().all(|v| v.is_finite())
            && (0.0..=1.).contains(&self.inertia_scale)
            && self.inertia_scale > 0.
            && self.righting_nm >= 0.
            && self.damping_nms >= 0.
            && self.lateral_kg_m <= 0.
            && self.deadband_nm.is_finite()
            && self.deadband_nm > 0.
            && self.vertical_fraction > 0.
            && self.vertical_fraction <= 1.
    }
}

#[derive(Clone, Copy, Default)]
struct Sample {
    ms: u64,
    rate: [f32; 3],
    terms: [f32; 8],
}

#[derive(Clone, Copy)]
#[cfg_attr(feature = "host", derive(serde::Serialize))]
pub struct Load {
    pub capture_ms: u64,
    pub moment_nm: f32,
    /// Outside the empirical deadband. Larger errors remain possible.
    pub resolved: bool,
    /// Wave correction was large within the last window. Suppress direction.
    pub wave_limited: bool,
    /// Mean angular momentum rate incl. gyroscopic coupling (N m), sine of
    /// heel and its cube, roll rate (rad/s), lateral and heel-weighted up
    /// acceleration (m/s²), yaw rate (rad/s) and yaw acceleration (rad/s²).
    pub features: [f32; 8],
}

#[derive(Default)]
pub struct Observer {
    fit: Option<(Calibration, [f32; 3])>,
    history: [Sample; N],
    count: usize,
    load: Option<Load>,
    last_wave_ms: Option<u64>,
}
impl Observer {
    /// Nominal installed principal moments at CG, kg m². Refit loses history.
    pub fn install(&mut self, cal: Calibration, inertia: [f32; 3]) {
        self.clear();
        self.fit = (cal.valid() && inertia.iter().all(|v| v.is_finite() && *v > 0.))
            .then_some((cal, inertia));
    }
    pub(crate) fn clear(&mut self) {
        self.count = 0;
        self.load = None;
        self.last_wave_ms = None;
    }
    /// The window ends at the most recent IMU capture, in boot milliseconds.
    pub(crate) fn at(&self, now: u64) -> Option<Load> {
        let age_limit = self.fit?.0.max_age_ms;
        self.load.filter(|x| {
            now.checked_sub(x.capture_ms)
                .is_some_and(|age| age <= age_limit)
        })
    }
    pub(crate) fn observe(&mut self, b: &Belief, packet: &Packet, az: Option<f32>) {
        let Some((cal, [ix, iy, iz])) = self.fit else {
            return;
        };
        let ms = packet.capture;
        let [p, q, r] = b.body_rate;
        let heel = sinf(b.roll);
        let [x, _, z] = IMU_ARM;
        // Remove centripetal acceleration and the gravity projection. Handle
        // the tangential lever term by integrating the gyro endpoints below.
        let ay =
            packet.data[4] - b.accel_bias[1] - q * (p * x + r * z) - GRAVITY * heel * cosf(b.pitch);
        let Some(up) = az else {
            self.clear();
            return;
        };
        let terms = [
            (iz - iy) * q * r,
            heel,
            heel * heel * heel,
            p,
            ay,
            up * heel,
            r,
            0.,
        ];
        if !b.nav_valid
            || b.nav_at_ms != ms
            || b.outside_tilt()
            || !terms.iter().chain(&b.body_rate).all(|a| a.is_finite())
        {
            self.clear();
            return;
        }
        if self.count > 0 && ms.checked_sub(self.history[self.count - 1].ms) != Some(STEP) {
            self.clear();
        }
        if self.count == N {
            self.history.rotate_left(1);
            self.count -= 1;
        }
        self.history[self.count] = Sample {
            ms,
            rate: b.body_rate,
            terms,
        };
        self.count += 1;
        if self.count < N {
            return;
        }
        // Trapezoidal averages. Angular impulse avoids differentiating each
        // noisy gyro sample. Infer water side force via lateral acceleration.
        let mut features = [0.; 8];
        for (i, s) in self.history.iter().enumerate() {
            let weight = if i == 0 || i == N - 1 { 0.5 } else { 1. };
            for (v, t) in features.iter_mut().zip(s.terms) {
                *v += t * weight / (N - 1) as f32;
            }
        }
        let scale = 1000. / WINDOW_MS as f32;
        let dp = (p - self.history[0].rate[0]) * scale;
        let dr = (r - self.history[0].rate[2]) * scale;
        features[0] += ix * dp;
        features[4] -= x * dr - z * dp;
        features[7] = dr;
        // Effective coefficients include the water reaction under yaw and
        // the changing righting moment under wave acceleration.
        let moment_nm: f32 = features.iter().zip(cal.gains()).map(|(v, k)| v * k).sum();
        // A large vertical correction can briefly pass through zero during
        // a wave reversal. Require a whole window free of such corrections.
        if (features[5] * cal.vertical_kg_m).abs() >= cal.vertical_fraction * cal.deadband_nm {
            self.last_wave_ms = Some(ms);
        }
        let wave_limited = self.last_wave_ms.is_some_and(|t| ms - t < WINDOW_MS);
        self.load = moment_nm.is_finite().then_some(Load {
            capture_ms: ms,
            moment_nm,
            resolved: !wave_limited && moment_nm.abs() > cal.deadband_nm,
            wave_limited,
            features,
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    // Unit gain isolates the inertial term from any fitted coefficients.
    fn fixture() -> Observer {
        let mut o = Observer::default();
        let c = Calibration {
            window_ms: WINDOW_MS,
            max_age_ms: 150,
            inertia_scale: 1.,
            righting_nm: 0.,
            cubic_nm: 0.,
            damping_nms: 0.,
            lateral_kg_m: 0.,
            vertical_kg_m: 0.,
            yaw_nms: 0.,
            yaw_kg_m2: 0.,
            deadband_nm: 1.,
            vertical_fraction: 0.5,
        };
        o.install(c, [2., 3., 1.]);
        o
    }

    fn sample(o: &mut Observer, ms: u64, accel: f32, roll: f32) {
        let b = Belief {
            nav_valid: true,
            nav_at_ms: ms,
            roll,
            body_rate: [accel * ms as f32 * 0.001, 0., 0.],
            ..Default::default()
        };
        let mut p = Packet {
            capture: ms,
            ..Default::default()
        };
        p.data[4] = GRAVITY * sinf(roll) - IMU_ARM[2] * accel;
        o.observe(&b, &p, Some(0.));
    }

    #[test]
    fn signed_impulse_compensates_the_lever_and_expires_on_capture_time() {
        for a in [-1., 0., 1.] {
            let mut o = fixture();
            for i in 0..6 {
                sample(&mut o, i * STEP, a, 0.4);
                assert!(o.at(i * STEP).is_none());
            }
            sample(&mut o, 300, a, 0.4);
            let load = o.at(450).unwrap();
            assert_eq!(load.capture_ms, 300);
            assert!((load.moment_nm - 2. * a).abs() < 1e-5);
            assert!(load.features[4].abs() < 1e-5);
            assert_eq!(load.resolved, a != 0.);
            assert!(o.at(299).is_none() && o.at(451).is_none());
        }
    }

    #[test]
    fn wave_reversal_requires_a_complete_clear_window() {
        let mut o = fixture();
        let (mut cal, inertia) = o.fit.unwrap();
        cal.vertical_kg_m = 1.;
        o.install(cal, inertia);
        let mut b = Belief {
            nav_valid: true,
            roll: 0.5,
            ..Default::default()
        };
        for i in 0..=18 {
            let ms = i * STEP;
            b.nav_at_ms = ms;
            b.body_rate[0] = ms as f32 * 0.001;
            let packet = Packet {
                capture: ms,
                ..Default::default()
            };
            o.observe(&b, &packet, Some(if i == 6 { 18. } else { 0. }));
            if i >= 6 {
                let load = o.at(ms).unwrap();
                assert!(load.moment_nm > cal.deadband_nm);
                assert_eq!(load.wave_limited, i < 18);
                assert_eq!(load.resolved, i >= 18);
            }
        }
    }

    #[test]
    fn interrupted_histories_must_rebuild_the_entire_window() {
        let mut o = fixture();
        for i in 0..=6 {
            sample(&mut o, i * STEP, 1., 0.);
        }
        assert!(o.at(300).is_some());
        for i in 8..14 {
            sample(&mut o, i * STEP, 1., 0.);
            assert!(o.at(i * STEP).is_none());
        }
        sample(&mut o, 700, 1., 0.);
        assert!(o.at(700).is_some());
        sample(&mut o, 750, 1., crate::MAX_ROLL_RAD + 0.01);
        assert!(o.at(750).is_none());
        for i in 16..=22 {
            sample(&mut o, i * STEP, 1., 0.);
        }
        assert!(o.at(1100).is_some());
        sample(&mut o, 1150, f32::NAN, 0.);
        assert!(o.at(1150).is_none());
    }
}
