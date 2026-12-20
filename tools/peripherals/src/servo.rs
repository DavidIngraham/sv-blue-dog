//! Compare the exact generated profile, PWM counts and first-fault latch.
use blue_s1::{Frame, Loop, profile::*};
#[repr(C)]
#[derive(Default)]
struct State {
    heat: [f32; 3],
    cycle: u32,
    running: bool,
    released: bool,
    fault: u32,
}
#[repr(C)]
#[derive(Default)]
struct Pwm {
    ticks: [u16; 3],
    target: f32,
    drive: bool,
}
unsafe extern "C" {
    fn s1_step(s: &mut State, f: &Frame, out: &mut Pwm) -> bool;
}
#[test]
fn interlocks_pwm_and_thermal() {
    let mut c = State::default();
    let mut r = Loop::default();
    let mut out = Pwm::default();
    let mut driven = 0;
    for cycle in 0..100_000 {
        let angle = cycle as f32 * 0.123;
        let (sn, cs) = angle.sin_cos();
        let mut sample = Frame {
            cycle,
            vm: MIN_V + (MAX_V - MIN_V) * (0.5 + 0.5 * sn),
            iu: 0.11 * cs,
            iv: 0.13 * sn,
            ntc_c: 42. + 16. * sn,
            rpm: RPM * sn,
            sin_e: sn,
            cos_e: cs,
            request_a: 0.7 * sn,
            valid: true,
            permit: true,
            clear_n: true,
            enabled: true,
            arm: true,
        };
        if cycle <= 40_000 {
            match cycle % 100 {
                0 => sample = Frame::default(),
                92 => match cycle / 100 % 7 {
                    0 => sample.valid = false,
                    1 => sample.vm = 0.,
                    2 => sample.iu = PEAK_A,
                    3 => sample.rpm = f32::INFINITY,
                    4 => sample.ntc_c = STOP_C,
                    5 => sample.cycle += 1,
                    _ => sample.enabled = false,
                },
                _ => {}
            }
        } else {
            sample.iu = CMD_A;
            sample.iv = -CMD_A * 0.5
        }
        // SAFETY: matching repr(C) records from s1.h, each borrowed for one call.
        let drive = unsafe { s1_step(&mut c, &sample, &mut out) };
        let pwm = r.step(Some(sample)).ok().flatten();
        assert_eq!(pwm.is_some(), drive);
        assert_eq!(pwm.is_some(), out.drive);
        assert_eq!(r.fault().map_or(0, |e| e as u32), c.fault);
        if let Some(p) = pwm {
            assert_eq!(p.ticks, out.ticks, "PWM count at sample {cycle}");
            assert_eq!(p.target_a, out.target);
            driven += 1
        }
    }
    assert!(driven > 65_000);
    assert_eq!(r.fault(), Some(blue_s1::Fault::Rms));
}
