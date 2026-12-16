//! Paired traffic and safety regressions driven solely by received v1 packets.
use blue_sailing::{
    guidance::{line, Intent},
    *,
};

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
    .with_predictive(1.45)
}

/// Relative east/north displacement and velocity at capture, 500 ms before delivery.
fn tick(
    c: &mut Controller,
    last: Output,
    now: u64,
    y: f32,
    vy: f32,
    contacts: Option<&[[f32; 4]]>,
) -> Output {
    for channel in 0..5 {
        let mut p = Packet {
            capture: now,
            received: now,
            epoch: 1,
            sequence: now as u32 + 1,
            version: 1,
            valid: 1,
            channel: channel as u8,
            ..Packet::default()
        };
        match channel {
            GNSS => p.data[..4].copy_from_slice(&[0.0008 * now as f32, y, 0.8, vy]),
            IMU => (),
            WIND => p.data[..2].copy_from_slice(&[1.65, 5.]),
            STATUS => p.data[..4].copy_from_slice(&[50., last.sail, last.rudder, 1.]),
            SCAN => {
                let Some(observations) = contacts else {
                    continue;
                };
                p.capture -= 500;
                p.count = observations.len() as u8;
                for (a, [x, y, du, dv]) in p.data.chunks_exact_mut(4).zip(observations) {
                    a.copy_from_slice(&[x.hypot(*y), y.atan2(*x), *du, *dv]);
                }
            }
            _ => unreachable!(),
        }
        assert!(c.inputs.receive(p, now, 1));
    }
    c.step(now)
}

#[test]
fn astern_turn_survives_missed_observations_then_converges_to_route() {
    for sign in [1., -1.] {
        let mut c = pilot();
        let mut out = Output::default();
        for i in 0..=185 {
            let t = i as f32 / 10.;
            let y = -sign * (0.72 * t).min(7.);
            let pass = [-14. + 1.1 * t, sign * 1.8 - y, 1.1, 0.];
            let scan = if i % 5 != 0 {
                None
            } else if (5..=50).contains(&i) {
                Some(&[][..])
            } else {
                Some(core::slice::from_ref(&pass))
            };
            out = tick(&mut c, out, 500 + 100 * i, y, 0., scan);
            if i <= 130 {
                assert_eq!(out.mode, Mode::Avoid);
                assert!(out.heading * sign < 0.);
            }
        }
        assert_eq!(out.mode, Mode::Sail);
        assert!(out.heading * sign > 0.);
    }
}

#[test]
fn two_tracks_are_scored_together_in_either_order() {
    let late = [15., 65., 0., 1.];
    let imminent = [-7., -1.8, 1.1, 0.];
    for scan in [[late, imminent], [imminent, late]] {
        let out = tick(&mut pilot(), Output::default(), 500, 0., 0., Some(&scan));
        assert_eq!(out.mode, Mode::Avoid);
        assert!(out.heading > 0.);
    }
}

#[test]
fn contact_loss_does_not_excuse_a_missing_scan_stream() {
    let mut c = pilot();
    let scan = [[-9., 1.4, 1.1, 0.]];
    let mut out = tick(&mut c, Output::default(), 500, 0., 0., Some(&scan));
    for t in (600..=1500).step_by(100) {
        out = tick(&mut c, out, t, 0., 0., None);
        assert_eq!(out.mode, Mode::Avoid);
    }
    out = tick(&mut c, out, 1600, 0., 0., None);
    assert_eq!(out.mode, Mode::Retrieve);
    assert_eq!(out.fault, Fault::Safety);
    let resumed = tick(&mut c, out, 1700, 0., 0., Some(&[]));
    assert_eq!(resumed.mode, Mode::Retrieve);
    assert!(!resumed.enabled(1700, 1));
}

#[test]
fn projected_boundary_and_latency_have_independent_vetoes() {
    let mut c = pilot();
    let first = tick(
        &mut c,
        Output::default(),
        500,
        0.,
        0.,
        Some(&[[-10., 1.5, 1.1, 0.]]),
    );
    let abort = tick(&mut c, first, 600, 0., -1.4, None);
    assert_eq!(abort.fault, Fault::Domain);
    assert_eq!(abort.mode, Mode::Retrieve);
    let mut c = pilot();
    let first = tick(
        &mut c,
        Output::default(),
        500,
        0.,
        0.,
        Some(&[[-10., 1.5, 1.1, 0.]]),
    );
    assert_eq!(
        tick(&mut c, first, 651, 0., 0., None).fault,
        Fault::Deadline
    );
}
