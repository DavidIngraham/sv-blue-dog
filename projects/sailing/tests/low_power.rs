//! The real transport still delivers every observation at its own capture
//! and receipt time when the higher-level planner reuses a steady course.
#![cfg(feature = "host")]
use blue_sailing::{guidance::*, *};
use std::collections::VecDeque;

#[derive(Default)]
struct Bus {
    t: u64,
    rx: VecDeque<Packet>,
    sent: Output,
}

impl Platform for Bus {
    fn now_ms(&self) -> u64 {
        self.t
    }
    fn receive(&mut self) -> Option<Packet> {
        if self.rx.front()?.received > self.t {
            return None;
        }
        self.rx.pop_front()
    }
    fn dispatch(&mut self, output: Output, _record: Record) {
        self.sent = output;
    }
}

#[test]
fn course_reuse_never_bypasses_aiding_feedback_or_supervisor() {
    for policy in [LowPowerControl::Damped, LowPowerControl::Adaptive] {
        let pilot = || {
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
            .with_low_power_control(policy)
        };
        let mut c = pilot();
        let mut monitor = pilot().with_estimators(Estimators {
            wave: WaveMode::Monitor,
            ..Estimators::default()
        });
        let mut bus = Bus::default();
        let mut reused = 0;
        let mut replay = 0;
        for t in (0..=10200).step_by(50) {
            for (channel, period, lag, data) in [
                (IMU, 50, 30, [0., 0., 0., 0., 0., GRAVITY]),
                (
                    MAG,
                    200,
                    100,
                    [FIELD_ENU[0], FIELD_ENU[1], FIELD_ENU[2], 0., 0., 0.],
                ),
                (GNSS, 500, 200, [0.; 6]),
                (WIND, 200, 100, [1.5, 3., 0., 0., 0., 0.]),
                (
                    STATUS,
                    100,
                    50,
                    [50., bus.sent.sail, bus.sent.rudder, 1., 0., 0.],
                ),
                (SCAN, 500, if t == 7500 { 500 } else { 300 }, [0.; 6]),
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
                    valid: u8::from(!(channel == IMU && t == 10000)),
                    ..Packet::default()
                };
                p.data[..6].copy_from_slice(&data);
                bus.rx.push_back(p);
            }
            if t % 100 != 0 {
                continue;
            }
            bus.rx
                .make_contiguous()
                .sort_by_key(|p| (p.received, p.channel));
            bus.t = t;
            for packet in bus.rx.iter().take_while(|p| p.received <= t) {
                monitor.inputs.receive(*packet, t, 1);
            }
            let diagnostic = monitor.step(t);
            let cmd = execute(&mut c, &mut bus);
            let a = c.activity();
            assert_eq!(
                (cmd.sail, cmd.rudder, cmd.heading, cmd.mode),
                (
                    diagnostic.sail,
                    diagnostic.rudder,
                    diagnostic.heading,
                    diagnostic.mode
                )
            );
            assert_eq!(a.imu, if t == 0 { 0 } else { 2 });
            assert_eq!(a.gnss, u8::from(t % 500 == 200));
            assert_eq!(a.status, u8::from(t > 0));
            replay += u32::from(a.replay_imu);
            if (1000..=10000).contains(&t) {
                assert!(a.control && cmd.enabled(t, 1));
                if (8000..8300).contains(&t) {
                    assert!(a.planning && !a.damped);
                }
                if !a.planning {
                    reused += 1;
                }
            }
            if t > 10000 {
                assert!(!cmd.enabled(t, 1) && !a.control && !a.planning);
                assert_eq!(cmd.fault, Fault::Safety);
            }
        }
        assert!(replay > 0);
        assert_eq!(reused > 0, policy == LowPowerControl::Adaptive);
    }
}

#[test]
fn a_policy_name_cannot_select_a_different_controller() {
    for (value, policy) in [
        ("damped", LowPowerControl::Damped),
        ("adaptive", LowPowerControl::Adaptive),
    ] {
        assert_eq!(
            serde_json::to_value(policy).unwrap(),
            serde_json::json!(value)
        );
    }
    for v in [
        serde_json::json!("economy"),
        serde_json::json!("Adaptive"),
        serde_json::json!(0),
    ] {
        assert!(serde_json::from_value::<LowPowerControl>(v).is_err());
    }
}
