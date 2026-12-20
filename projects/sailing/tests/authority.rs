//! Operational packet, maneuver and dispatch tests, independent of the world.
use blue_sailing::{guidance::*, *};

fn make() -> Controller {
    Controller::new(
        1,
        Some(Record::default()),
        Intent {
            end: 55.,
            corridor: 12.,
            limit: 40.,
            reserve: 10.,
        },
        line,
    )
    .with_legacy_navigation()
}
fn packet(i: usize, t: u64) -> Packet {
    let mut p = Packet {
        epoch: 1,
        sequence: t as u32 + 1,
        version: 1,
        capture: t,
        received: t,
        valid: 1,
        channel: i as u8,
        ..Packet::default()
    };
    match i {
        STATUS => {
            p.data[0] = 50.;
            p.data[3] = 1.;
        }
        WIND => {
            p.data[0] = 1.5;
            p.data[1] = 4.;
        }
        GNSS => p.data[2] = 1.,
        _ => {}
    }
    p
}
fn fill(c: &mut Controller, t: u64) {
    for i in 0..5 {
        assert!(c.inputs.receive(packet(i, t), t, 1));
    }
}

#[test]
fn wind_ages_from_capture_and_never_from_retry_or_delivery() {
    let mut c = make();
    assert!(!c.inputs.fresh(WIND, 0));
    let mut v = packet(WIND, 10);
    v.received = 110;
    assert!(c.inputs.receive(v, 110, 1));
    assert!(!c.inputs.fresh(WIND, 109));
    assert!(c.inputs.fresh(WIND, 1010));
    assert!(!c.inputs.fresh(WIND, 1011));
    v.received = 1200;
    assert!(!c.inputs.receive(v, 1200, 1));
    assert!(!c.inputs.fresh(WIND, 1200));
    assert!(c.inputs.receive(packet(WIND, 1300), 1300, 1));
    assert!(c.inputs.fresh(WIND, 1300));
}

#[test]
fn missing_stale_reordered_and_wrong_epoch() {
    let mut c = make();
    assert_eq!(c.step(0).mode, Mode::Waiting);
    fill(&mut c, 50);
    let request = c.step(100);
    assert!(request.enabled(249, 1));
    assert!(!request.enabled(250, 1));
    assert!(!request.enabled(101, 2));
    assert!(c.inputs.fresh(GNSS, 5050));
    assert!(!c.inputs.fresh(GNSS, 5051));
    for bad in [
        packet(GNSS, 0),
        packet(GNSS, 50),
        packet(GNSS, 120),
        Packet {
            epoch: 0,
            ..packet(GNSS, 80)
        },
        Packet {
            version: 2,
            ..packet(GNSS, 81)
        },
    ] {
        assert!(!c.inputs.receive(bad, 100, 1));
    }
    let mut invalid = packet(SCAN, 110);
    invalid.count = 3;
    assert!(!c.inputs.receive(invalid, 110, 1));
    assert_eq!(c.step(200).mode, Mode::Retrieve);
}

#[test]
fn abort_wins_over_restoration_and_survives_restart() {
    for reserve in [true, false] {
        let mut c = make();
        fill(&mut c, 0);
        c.step(0);
        let mut p = packet(STATUS, 25);
        if reserve {
            p.data[0] = 10.;
        } else {
            p.data[3] = 0.;
        }
        c.inputs.receive(p, 100, 1);
        fill(&mut c, 100);
        c.inputs.estimate.x = 55.;
        let request = c.step(100);
        assert_eq!(request.mode, Mode::Retrieve);
        assert_eq!(
            request.fault,
            if reserve {
                Fault::Reserve
            } else {
                Fault::Safety
            }
        );
        let mut reset = Controller::new(2, Some(c.record), c.goal, ensemble);
        assert_eq!(reset.step(0).mode, Mode::Retrieve);
        assert_eq!(
            Controller::new(3, None, c.goal, line).step(0).mode,
            Mode::Retrieve
        );
    }
}

#[test]
fn independent_fallback_and_limits() {
    let mut c = make();
    fill(&mut c, 0);
    c.planner = |_, _, _| Some(f32::NAN);
    c.feedback = |_, _, _, _| (f32::INFINITY, 0.);
    let a = c.step(0);
    assert!(a.sail.is_finite());
    assert_eq!(c.tactics.fallback, 2);
    c.feedback = |_, _, _, _| (9., -9.);
    let o = c.step(100);
    assert_eq!((o.sail, o.rudder), (1.57, -0.52));
    assert_eq!(c.step(251).fault, Fault::Deadline);
}

#[test]
fn traffic_and_limits_preempt_committed_maneuver() {
    let mut c = make();
    fill(&mut c, 0);
    c.tactics.started = Some(0);
    let mut p = packet(SCAN, 25);
    p.count = 1;
    p.data[0] = 15.;
    p.data[2] = -1.;
    c.inputs.receive(p, 100, 1);
    assert_eq!(c.step(100).mode, Mode::Avoid);
    assert!(c.tactics.started.is_none());
    let mut c = make();
    fill(&mut c, 0);
    c.inputs.estimate.vy = 0.8;
    assert_eq!(c.step(0).mode, Mode::Boundary);
    c.inputs.estimate.y = 41.;
    assert_eq!(c.step(100).fault, Fault::Domain);
}

#[test]
fn stale_wind_removes_permission_but_does_not_erase_other_faults() {
    let mut c = make();
    fill(&mut c, 0);
    c.step(0);
    for t in (100..=1100).step_by(100) {
        for i in [IMU, STATUS, SCAN] {
            c.inputs.receive(packet(i, t), t, 1);
        }
        let o = c.step(t);
        assert_eq!(o.enabled(t, 1), t <= 1000);
    }
    fill(&mut c, 1200);
    assert!(c.step(1200).enabled(1200, 1));
}

#[test]
fn overrun_suppresses_the_proposed_command() {
    struct Delayed {
        clock: core::cell::Cell<u64>,
    }
    impl Platform for Delayed {
        fn now_ms(&self) -> u64 {
            let t = self.clock.get();
            self.clock.set(t + 100);
            t
        }
        fn receive(&mut self) -> Option<Packet> {
            None
        }
        fn dispatch(&mut self, out: Output, r: Record) {
            assert!(!out.enabled(100, 1));
            assert!(r.lost);
        }
    }
    let mut c = make();
    fill(&mut c, 0);
    assert_eq!(
        execute(&mut c, &mut Delayed { clock: 0.into() }).fault,
        Fault::Deadline
    );
}
