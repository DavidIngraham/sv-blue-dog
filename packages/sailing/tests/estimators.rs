//! Independent switches over the same production V2 packet transport.
#![cfg(feature = "host")]
use blue_sailing::{guidance::*, *};
use serde_json::{json, to_value};

fn economy() -> Controller {
    Controller::new(
        1,
        Some(Record::default()),
        Intent {
            end: 55.,
            corridor: 12.,
            limit: 40.,
            reserve: 5.,
        },
        line,
    )
    .with_economy(1.45)
}

#[test]
fn explicit_settings_require_a_complete_known_tuple() {
    assert_eq!(
        to_value(Estimators::trial()).unwrap(),
        json!({"wave":"trial","current":"trial","tracking":"trial"})
    );
    let mut n = 0;
    for w in ["baseline", "trial", "monitor"] {
        for t in ["baseline", "trial", "guarded"] {
            for c in ["baseline", "trial"] {
                let tuple = json!({"wave":w,"tracking":t,"current":c});
                let selector: Estimators = serde_json::from_value(tuple.clone()).unwrap();
                assert_eq!(to_value(selector).unwrap(), tuple);
                n += 1;
            }
        }
    }
    assert_eq!(n, 18);
    for invalid in [
        json!({"wave":"monitor"}),
        json!({"wave":"new","tracking":"trial","current":"trial"}),
        json!({"wave":"monitor","tracking":"trial","current":"trial","override":true}),
    ] {
        assert!(serde_json::from_value::<Estimators>(invalid).is_err());
    }
}

#[test]
fn monitor_provides_trial_readouts_and_preserves_each_command_until_abort() {
    let mut cases = [
        economy(),
        economy().with_estimators(Estimators {
            wave: WaveMode::Monitor,
            ..Estimators::default()
        }),
        economy().with_estimators(Estimators {
            current: CurrentMode::Trial,
            ..Estimators::default()
        }),
        economy().with_estimation_trial(),
        economy().with_estimators(Estimators::trial()),
        economy().with_estimators(Estimators {
            tracking: TrackingMode::Guarded,
            wave: WaveMode::Monitor,
            current: CurrentMode::Trial,
        }),
    ];
    let mut packets = Vec::new();
    for t in (0..=18000u64).step_by(50) {
        let omega = std::f32::consts::TAU / 2.4;
        let (s, c) = (omega * t as f32 * 0.001).sin_cos();
        for (channel, period, lag, data) in [
            (
                IMU,
                50,
                30,
                [0., 0., 0., 0., 0., GRAVITY - 0.06 * omega * omega * s],
            ),
            (GNSS, 500, 200, [0., 0., 0., 0., 0.06 * s, 0.06 * omega * c]),
            (
                MAG,
                200,
                100,
                [FIELD_ENU[0], FIELD_ENU[1], FIELD_ENU[2], 0., 0., 0.],
            ),
            (WIND, 200, 100, [1.5, 3., 0., 0., 0., 0.]),
            (SCAN, 500, 300, [0.; 6]),
            (STATUS, 100, 50, [50., 0., 0., 1., 0., 0.]),
        ] {
            if t % period != 0 {
                continue;
            }
            let mut p = Packet {
                epoch: 1,
                sequence: t as u32 + 1,
                capture: t,
                received: t + lag,
                version: 2,
                channel: channel as u8,
                valid: u8::from(!(channel == IMU && t == 17500)),
                ..Packet::default()
            };
            p.data[..6].copy_from_slice(&data);
            packets.push(p);
        }
    }
    packets.sort_by_key(|p| (p.received, p.channel));
    let mut sequence = packets.into_iter().peekable();
    let mut different = false;
    let mut last = Output::default();
    for now in (0..=18000).step_by(100) {
        while let Some(mut p) = sequence.next_if(|p| p.received <= now) {
            // One ideal encoder fixture follows the previous reference
            // command. Every controller receives the identical observations.
            if p.channel as usize == STATUS {
                p.data[1] = last.sail;
                p.data[2] = last.rudder;
            }
            for controller in &mut cases {
                controller.inputs.receive(p, now, 1);
            }
        }
        let outputs = cases.each_mut().map(|ctrl| ctrl.step(now));
        last = outputs[0];
        let b = cases.each_ref().map(|ctrl| ctrl.inputs.at(now));
        assert_eq!(to_value(outputs[0]).unwrap(), to_value(outputs[1]).unwrap());
        assert_eq!(to_value(outputs[0]).unwrap(), to_value(outputs[2]).unwrap());
        assert_eq!(to_value(outputs[3]).unwrap(), to_value(outputs[4]).unwrap());
        assert!(b[0].encounter.is_none());
        assert_eq!(b[1].heave_m(now), b[3].heave_m(now));
        assert_eq!(
            to_value(b[1].encounter).unwrap(),
            to_value(b[3].encounter).unwrap()
        );
        if (7000..17500).contains(&now) {
            assert!(b[1].encounter.is_some());
            assert!(outputs[0].enabled(now, 1));
            different |= (b[0].heave - b[1].heave).abs() > 0.01;
        }
        if now >= 17600 {
            assert!(b.iter().all(|s| !s.heave_valid && s.encounter.is_none()));
            assert!(outputs
                .iter()
                .all(|o| o.mode == Mode::Retrieve && o.fault != Fault::None));
        }
    }
    assert!(different);
    let stats = cases.each_ref().map(|c| c.effects());
    assert_eq!(stats[0], stats[1]);
    assert_eq!(stats[0], stats[2]);
    assert_eq!(stats[3], stats[4]);
    assert!(stats[0].steady > 0);
}
