//! Operational tests with packets only. No dependency on the simulated plant.
use blue_sailing::{guidance::*, *};

fn pilot() -> Controller {
    Controller::new(
        1,
        Some(Record::default()),
        Intent {
            end: 55.,
            corridor: 12.,
            limit: 78.,
            reserve: 10.,
        },
        line,
    )
    .with_legacy_navigation()
    .with_upwind(0.55)
}

fn report(c: &mut Controller, now: u64, contact: Option<bool>, shaft: f32, rudder: f32) -> Output {
    for i in 0..5 {
        let mut p = Packet {
            capture: now,
            received: now,
            sequence: now as u32 + 1,
            version: 1,
            epoch: 1,
            valid: 1,
            channel: i as u8,
            ..Packet::default()
        };
        match i {
            GNSS => p.data[2] = 0.8,
            IMU => p.data[0] = 0.8,
            WIND => {
                p.data[0] = -0.8;
                p.data[1] = 5.;
            }
            STATUS => p.data[..4].copy_from_slice(&[50., shaft, rudder, 1.]),
            SCAN => match contact {
                None => continue,
                Some(true) => {
                    p.count = 1;
                    p.data[..4].copy_from_slice(&[14., 0., -1., 0.]);
                }
                Some(false) => (),
            },
            _ => unreachable!(),
        }
        assert!(c.inputs.receive(p, now, 1));
    }
    c.step(now)
}

#[test]
fn repeated_controller_ticks_do_not_confirm_or_clear_a_contact() {
    for (confirmed, gap) in [(false, false), (true, false), (false, true)] {
        let mut c = pilot();
        let first = report(&mut c, 0, Some(true), 0.8, 0.);
        assert_eq!(first.mode, Mode::Avoid);
        assert!(first.heading < -0.6);
        for i in 1..=32 {
            let scan = if i % 5 == 0 && !(gap && i == 10) {
                Some(i == 5 && confirmed)
            } else {
                None
            };
            let output = report(&mut c, i * 100, scan, 0.8, 0.);
            assert_eq!(output.mode == Mode::Avoid, confirmed || gap || i < 30);
        }
    }
}

#[test]
fn tracking_progress_cannot_hide_a_jam_on_the_other_axis() {
    for fault in [0, 1, 2] {
        let mut c = pilot();
        let mut last = Output::default();
        for i in 0..=40 {
            let shaft = if fault == 1 {
                -1.
            } else {
                -1. + i as f32 * 0.025
            };
            let rudder = if fault == 2 { 0.52 } else { last.rudder };
            last = report(&mut c, i * 100, Some(false), shaft, rudder);
        }
        assert_eq!(
            last.fault,
            if fault == 0 {
                Fault::None
            } else {
                Fault::Servo
            }
        );
    }
}

#[test]
fn a_heading_crossing_with_reverse_motion_does_not_finish_the_tack() {
    let mut c = pilot();
    let mut b = Belief {
        yaw: 0.,
        vx: -0.4,
        ..Belief::default()
    };
    c.tactics.started = Some(0);
    assert!(c.tactics.guide(&b, &c.goal, upwind, 500));
    assert_eq!(c.tactics.tacks, 0);
    b.vx = 0.5;
    b.rate = 1.;
    assert!(c.tactics.guide(&b, &c.goal, upwind, 1000));
    assert_eq!(c.tactics.tacks, 0);
    b.rate = 0.1;
    assert!(c.tactics.guide(&b, &c.goal, upwind, 1500));
    assert_eq!(c.tactics.tacks, 1);
    assert_eq!(pilot().with_upwind(f32::NAN).record.abort, Fault::Safety);
}
