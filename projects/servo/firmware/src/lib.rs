//! S1 D.3 FIT1034 inner current loop. A peripheral never grants its own authority.
//! All values are sampled at the same PWM apex. On every error the caller must
//! clear WAKE, ARM and main output enable independently of the next conversion.
#![no_std]
#[cfg(feature = "g431")]
pub mod tim1;
#[allow(clippy::approx_constant)]
pub mod profile {
    include!(concat!(env!("OUT_DIR"), "/profile.rs"));
}
use profile::*;
const _: () = assert!(ARR * 2 * HZ == CLOCK && ARR <= 65535);

/// SI units, mechanical rpm, sensor temperature in Celsius, electrical angle.
/// Set valid only after checking calibration, profile, position, limit switches,
/// authority deadline and ADC aperture. An unqualified rotor must never be armed.
#[repr(C)]
#[derive(Clone, Copy, Default, Debug)]
pub struct Frame {
    pub cycle: u32,
    pub vm: f32,
    pub iu: f32,
    pub iv: f32,
    pub ntc_c: f32,
    pub rpm: f32,
    pub sin_e: f32,
    pub cos_e: f32,
    pub request_a: f32,
    pub valid: bool,
    pub permit: bool,
    pub clear_n: bool,
    pub enabled: bool,
    pub arm: bool,
}
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
#[repr(u8)]
pub enum Fault {
    Frame = 1,
    Bus,
    Thermal,
    Speed,
    Peak,
    Track,
    Rms,
    Interlock,
    Timer,
}
impl Frame {
    /// Instantaneous electrical checks at a single carrier apex. Also usable
    /// by an inhibited telemetry monitor. Passing these checks is neither
    /// permission to energize a bridge nor evidence of continuous RMS margin.
    pub fn sample_fault(&self) -> Option<Fault> {
        let f = *self;
        if !f.valid || ![f.iu, f.iv, f.request_a].iter().all(|n| n.is_finite()) {
            return Some(Fault::Frame);
        }
        if !(MIN_V..=MAX_V).contains(&f.vm) {
            return Some(Fault::Bus);
        }
        if !(MIN_C..STOP_C).contains(&f.ntc_c) {
            return Some(Fault::Thermal);
        }
        if !(-RPM..=RPM).contains(&f.rpm) {
            return Some(Fault::Speed);
        }
        let norm = f.sin_e * f.sin_e + f.cos_e * f.cos_e;
        if !(0.998 < norm && norm < 1.002) {
            return Some(Fault::Frame);
        }
        let currents = [f.iu, f.iv, -f.iu - f.iv];
        if currents.iter().any(|x| x.abs() >= PEAK_A) {
            return Some(Fault::Peak);
        }
        let beta = (currents[1] - currents[2]) / ROOT3;
        if f.iu * f.iu + beta * beta >= SAMPLE_A * SAMPLE_A {
            return Some(Fault::Track);
        }
        None
    }
}
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Pwm {
    pub ticks: [u16; 3],
    pub target_a: f32,
}

#[derive(Clone, Copy, Default, PartialEq, Eq)]
enum Mode {
    #[default]
    Locked,
    Released,
    Running,
}
#[derive(Default)]
pub struct Loop {
    mean_square: [f32; 3],
    last: u32,
    mode: Mode,
    fault: Option<Fault>,
}

impl Loop {
    pub fn fault(&self) -> Option<Fault> {
        self.fault
    }
    pub fn trip(&mut self, fault: Fault) -> Fault {
        self.mode = Mode::Locked;
        *self.fault.get_or_insert(fault)
    }
    /// Ok(None) is a release. Only Ok(Some(_)) can drive. Fault history is
    /// cleared on a successful restart, thermal history only by power loss.
    pub fn step(&mut self, input: Option<Frame>) -> Result<Option<Pwm>, Fault> {
        let Some(f) = input else {
            return Err(self.trip(Fault::Frame));
        };
        if !(f.arm || f.permit || f.enabled) {
            self.mode = Mode::Released;
            self.last = f.cycle;
            return Ok(None);
        }
        if !(f.arm && f.permit && f.clear_n && f.enabled) || self.mode == Mode::Locked {
            return Err(self.trip(Fault::Interlock));
        }
        if self.mode == Mode::Running && f.cycle != self.last.wrapping_add(1) {
            return Err(self.trip(Fault::Frame));
        }
        if let Some(fault) = f.sample_fault() {
            return Err(self.trip(fault));
        }
        let norm = f.sin_e * f.sin_e + f.cos_e * f.cos_e;
        let inv = 1.0 / libm::sqrtf(norm);
        let (sn, cs) = (f.sin_e * inv, f.cos_e * inv);
        let currents = [f.iu, f.iv, -f.iu - f.iv];
        let (alpha, beta) = (currents[0], (currents[1] - currents[2]) / ROOT3);
        for (avg, i) in self.mean_square.iter_mut().zip(currents) {
            let ms = i * i + RIPPLE_A * RIPPLE_A;
            *avg += (ms - *avg) / (HZ as f32 * RMS_S);
            if !avg.is_finite() || *avg >= RMS_A * RMS_A {
                return Err(self.trip(Fault::Rms));
            }
        }
        let limit = CMD_A * ((STOP_C - f.ntc_c) / (STOP_C - DERATE_C)).min(1.0);
        let iq = f.request_a.clamp(-limit, limit);
        let omega = f.rpm * 0.104_719_76;
        let vd = -GAIN * (alpha * cs + beta * sn) - omega * PAIRS * H * iq;
        let vq = GAIN * (iq + alpha * sn - beta * cs) + R * iq + (2.0 / 3.0) * KT * omega;
        let (a, b) = (vd * cs - vq * sn, vd * sn + vq * cs);
        let phases = [a, (ROOT3 * b - a) * 0.5, (-ROOT3 * b - a) * 0.5];
        let bottom = a.min(phases[1].min(phases[2]));
        // Remove common mode and leave the sample window at the carrier apex.
        let ceiling = LIMIT_V.min(f.vm * DUTY) - 2.0 * f.vm / ARR as f32;
        let mag2 = 3.0 * (vd * vd + vq * vq);
        let mut scale = ARR as f32 / f.vm;
        if mag2 > ceiling * ceiling {
            scale *= ceiling / libm::sqrtf(mag2)
        }
        let ticks = phases.map(|v| ((v - bottom) * scale) as u16);
        self.last = f.cycle;
        self.mode = Mode::Running;
        self.fault = None;
        Ok(Some(Pwm {
            ticks,
            target_a: iq,
        }))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn frame() -> Frame {
        Frame {
            vm: MAX_V,
            ntc_c: 25.0,
            cos_e: 1.0,
            request_a: 2.0,
            valid: true,
            permit: true,
            enabled: true,
            arm: true,
            clear_n: true,
            ..Frame::default()
        }
    }
    #[test]
    fn no_implicit_arming() {
        let mut l = Loop::default();
        let mut f = frame();
        assert_eq!(l.step(Some(f)), Err(Fault::Interlock));
        assert_eq!(l.step(None), Err(Fault::Interlock));
        assert_eq!(l.step(Some(Frame::default())), Ok(None));
        f.cycle = u32::MAX;
        assert!(l.step(Some(f)).unwrap().is_some());
        f.cycle = 0;
        assert!(l.step(Some(f)).unwrap().is_some());
        assert_eq!(l.step(Some(f)), Err(Fault::Frame));
        assert_eq!(l.step(Some(frame())), Err(Fault::Frame));
    }
    #[test]
    fn limits_and_missing_data() {
        let f = frame();
        for (i, why) in [
            (
                Frame {
                    vm: MAX_V.next_up(),
                    ..f
                },
                Fault::Bus,
            ),
            (Frame { vm: f32::NAN, ..f }, Fault::Bus),
            (
                Frame {
                    rpm: f32::INFINITY,
                    ..f
                },
                Fault::Speed,
            ),
            (
                Frame {
                    request_a: f32::NAN,
                    ..f
                },
                Fault::Frame,
            ),
            (Frame { ntc_c: STOP_C, ..f }, Fault::Thermal),
            (
                Frame {
                    clear_n: false,
                    vm: 0.,
                    ..f
                },
                Fault::Interlock,
            ),
            (Frame { iu: PEAK_A, ..f }, Fault::Peak),
            (
                Frame {
                    iu: SAMPLE_A,
                    iv: -SAMPLE_A / 2.,
                    ..f
                },
                Fault::Track,
            ),
        ] {
            let mut l = Loop::default();
            l.step(Some(Frame::default())).unwrap();
            assert_eq!(l.step(Some(i)), Err(why));
        }
    }
    #[test]
    fn heat_survives_release() {
        let mut l = Loop::default();
        l.step(Some(Frame::default())).unwrap();
        let mut f = Frame {
            iu: CMD_A,
            iv: -CMD_A / 2.,
            ..frame()
        };
        while f.cycle < 3 * HZ && l.step(Some(f)).is_ok() {
            f.cycle += 1
        }
        assert!(f.cycle > HZ && f.cycle < 3 * HZ);
        assert_eq!(l.fault(), Some(Fault::Rms));
        l.step(Some(Frame::default())).unwrap();
        assert_eq!(l.step(Some(f)), Err(Fault::Rms));
    }
}
