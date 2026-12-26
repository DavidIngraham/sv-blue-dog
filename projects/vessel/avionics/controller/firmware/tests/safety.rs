//! Inhibited V2 dry-bus safety tests. All sources and clocks are synthetic.
use blue_sailing::{Mode, STATUS, WIND};
use blue_vc1_bench::{
    bus::{self, Axis, Ticket},
    fixture::*,
    power::{Attempts, Lease, Supply},
    ps1::*,
    sensors::{AisRx, Loss, WindRx},
    state::{self, Journal, Store},
    *,
};

fn ready() -> (Bench<Memory>, Scene) {
    let mut bench = Bench::new(
        Journal::provision(Memory::default(), ID).unwrap(),
        GOAL,
        blue_sailing::sonic::SPAN960,
        None,
    );
    let ping = prime(&mut bench);
    let scene = capture(&mut bench, &mut axes(), ping, 1);
    (bench, scene)
}
fn first(change: impl FnOnce(&mut Inputs<'_>)) -> Trace {
    let (mut bench, scene) = ready();
    let mut input = scene.inputs();
    change(&mut input);
    bench.step(input, None, || FIRST)
}
fn assert_stop(t: Trace, mask: u32) {
    assert_eq!(t.faults & mask, mask, "{t:?}");
    assert_eq!(t.answer.mode, Mode::Retrieve);
    assert_eq!(t.answer.issued, t.answer.expires);
    assert!(!t.answer.enabled(t.end_ms, t.state.boot));
    assert!(t.requests.is_none());
}

#[test]
fn real_sensor_contracts_reach_two_isolated_monitors() {
    let t = first(|_| {});
    assert_eq!(
        (t.state.boot, t.sequence, t.packets, t.faults),
        (1, 1, 8, 0)
    );
    assert_eq!(t.answer.mode, Mode::Sail);
    assert_eq!(t.wind.unwrap().ms, FIRST - 50);
    assert_eq!(t.nav_ms, Some(FIRST - 50));
    assert!(t.heave_m.is_none());
    let mut receivers = axes();
    for (i, wire) in t.requests.unwrap().into_iter().enumerate() {
        let a = f32::from_le_bytes(wire[40..44].try_into().unwrap());
        assert_eq!(a, [t.answer.sail, t.answer.rudder][i]);
        assert_eq!((wire[4], wire[5], wire[6]), ((i + 1) as u8, 1, 0));
        let epoch = Ticket {
            identity: ID,
            sequence: 2,
            boot: 1,
            issued_ms: FIRST,
            expires_ms: FIRST + 150,
        };
        let mut reading = sample(FIRST + 50);
        reading.shaft_rad = Some(if i == 0 { 0.25 } else { -0.1 });
        let reply = receivers[i].respond(&wire, reading).unwrap();
        let shaft = epoch.feedback(bus::AXES[i], &reply, FIRST + 100).unwrap();
        assert_eq!(shaft.shaft_rad, reading.shaft_rad);
        assert_ne!(shaft.shaft_rad, Some(a));
        assert!(receivers[i].respond(&wire, reading).is_none());
        assert!(
            epoch
                .feedback(bus::AXES[1 - i], &reply, FIRST + 100)
                .is_none()
        );
        assert!(epoch.feedback(bus::AXES[i], &reply, FIRST + 150).is_none());
        assert!(epoch.feedback(bus::AXES[i], &reply, FIRST + 49).is_none());
        for j in 0..bus::SIZE {
            let mut invalid = reply;
            invalid[j] ^= 0x80;
            assert!(
                epoch
                    .feedback(bus::AXES[i], &invalid, FIRST + 100)
                    .is_none()
            );
            let mut invalid = wire;
            invalid[j] ^= 1;
            assert!(axes()[i].respond(&invalid, reading).is_none());
        }
    }
}

#[test]
fn single_and_interacting_interlocks_never_fill_a_missing_axis() {
    for axis in 0..2 {
        for fault in 0..14 {
            let (mut bench, mut scene) = ready();
            let t = Ticket {
                identity: ID,
                boot: 1,
                sequence: 1,
                issued_ms: FIRST - 100,
                expires_ms: FIRST + 50,
            };
            let mut f = sample(FIRST - 50);
            match fault {
                0 => f.shaft_rad = None,
                1 => f.shaft_rad = Some(f32::NAN),
                2 => f.motor.as_mut().unwrap().ntc_c = blue_s1::profile::STOP_C,
                3 => f.motor.as_mut().unwrap().iu = blue_s1::profile::PEAK_A,
                4 => f.jammed = true,
                5 => f.shunts_valid = false,
                6 => f.motor = None,
                7 => f.fit1034_profile_verified = false,
                8 => f.independent_inhibit = false,
                9 => f.apex = None,
                10 => f.apex.as_mut().unwrap().at_us -= 1,
                11 => f.apex.as_mut().unwrap().encoder_cycle += 1,
                12 => f.apex.as_mut().unwrap().adc_cycle += 1,
                _ => {
                    let m = f.motor.as_mut().unwrap();
                    m.permit = true;
                    m.arm = true;
                    m.enabled = true;
                    m.request_a = 1.
                }
            }
            scene.responses[axis] =
                axes()[axis].respond(&t.request(bus::AXES[axis], None).unwrap(), f);
            let out = bench.step(scene.inputs(), None, || FIRST);
            assert_stop(out, [WING, HELM][axis]);
            assert_ne!(out.shaft[axis].unwrap().flags, 0);
            #[cfg(feature = "host")]
            {
                let observation = bridge::status(&out, UTC).unwrap();
                assert!(observation.payload["pose"][["w", "r"][axis]].is_null());
                assert!(
                    observation.payload["bench"]["s1_flags"][axis]
                        .as_u64()
                        .unwrap()
                        > 0
                );
            }
        }
    }
    let t = first(|i| {
        i.feedback[1] = None;
        i.water = Some(true);
        i.conditions.service_or_update = true;
        i.air = None;
    });
    assert_stop(t, HELM | FLOOD | POWER | AIR);
    assert!(t.shaft[1].is_none() && t.wind.is_none());
    assert_stop(first(|i| i.feedback.swap(0, 1)), WING | HELM);
    assert_stop(first(|i| i.water = None), FLOOD);
}

#[test]
fn replays_unknowns_reserve_boundary_and_missing_watch_stop() {
    for n in 0..16 {
        let t = first(|i| match n {
            0 => i.review.reviewed_reach = false,
            1 => i.review.non_ais_watch = false,
            2 => i.review.recovery_ready = false,
            3 => i.review.healthy = false,
            4 => i.review.operator_ready = false,
            5 => i.review.finite_bound = false,
            6 => i.review.next_wh = -1.,
            7 => i.review.return_wh = -1.,
            8 => i.review.usable_wh = f32::INFINITY,
            9 => i.review.return_wh = f32::NAN,
            10 => i.review.usable_wh = GOAL.reserve,
            11 => i.review.captured_ms = FIRST + 1,
            12 => i.review.captured_ms = FIRST - 501,
            13 => i.review.sequence = 2,
            14 => i.review.boot = 2,
            _ => i.challenge = None,
        });
        assert_stop(t, AUTHORITY)
    }
    let mut r = review(FIRST, 1);
    r.usable_wh = 24.;
    assert!(!r.valid(FIRST, 10.));
    r.usable_wh = r.usable_wh.next_up();
    assert!(r.valid(FIRST, 10.));
    assert!(!r.valid(FIRST, 0.));
    assert_stop(first(|i| i.ais = None), RADIO);
    assert_stop(first(|i| i.navigation = &[]), WATCH | SENSOR);
    for n in 0..10 {
        let (mut bench, mut scene) = ready();
        match n {
            0 => scene.nav[0].epoch = 2,
            1 => scene.nav[0].valid = 0,
            2 => scene.nav[0].received = FIRST + 1,
            3 => scene.nav[0].capture = FIRST + 1,
            4 => scene.nav[0].sequence = 0,
            5 => scene.nav[1].channel = STATUS as u8,
            6 => scene.nav[1].channel = WIND as u8,
            7 => scene.nav[3] = scene.nav[0],
            8 => scene.nav[2].data[0] = f32::NAN,
            _ => scene.nav[4].channel = 255,
        }
        assert_stop(bench.step(scene.inputs(), None, || FIRST), SENSOR);
    }
    let (mut bench, scene) = ready();
    let oversized = [scene.nav[0]; 33];
    let mut i = scene.inputs();
    i.navigation = &oversized;
    let out = bench.step(i, None, || FIRST);
    assert_stop(out, SENSOR);
    assert!(out.packets <= 32);
}

#[test]
fn deadline_is_inclusive_and_no_rollback_or_old_epoch_ack() {
    for offsets in [
        [0, 99, 99],
        [0, 100, 100],
        [0, 50, 100],
        [0, -1, 0],
        [0, 2, 1],
    ] {
        let (mut bench, scene) = ready();
        let k = core::cell::Cell::new(0);
        let out = bench.step(scene.inputs(), None, || {
            let idx = k.get();
            k.set(idx + 1);
            (FIRST as i64 + offsets[idx]) as u64
        });
        if offsets[2] == 99 {
            assert_eq!(out.faults, 0)
        } else {
            assert_stop(out, DEADLINE)
        }
    }
    let t = first(|i| {
        i.stop = Some(Stop {
            id: 1,
            boot: 2,
            completed_ms: FIRST - 1,
        })
    });
    assert_eq!(t.faults, 0);
    assert_eq!(t.stop_receipt, None);
    for d in [0, 100, 1000, 1001] {
        let t = first(|i| {
            i.stop = Some(Stop {
                id: 25,
                boot: 1,
                completed_ms: FIRST - d,
            })
        });
        assert_stop(t, EXTERNAL_STOP);
        assert_eq!(t.stop_receipt, (d <= 1000).then_some(25));
    }
}

#[test]
fn w1_clock_rollover_both_orders_and_no_stale_resurrection() {
    for cmd in [7, 23] {
        let now = u64::from(u32::MAX) / 1000 + 80;
        let mut scene = Scene::new(now, 1);
        scene.head = wind(1, ((now - 52) as u32).wrapping_mul(1000), cmd);
        let mut w = scene.inputs().air.unwrap();
        w.requested = cmd;
        let mut rx = WindRx::default();
        // 220,000 cycles + last ADC block + 60 UART bytes. The last
        // expected bit is at T+20,079 us, even in the ideal clock model.
        assert_eq!(blue_wind::wire::earliest_edge_us(220_000), Some(20_079));
        for (delay, valid) in [(11, false), (20, false), (21, true)] {
            let mut early = w;
            early.report.received_ms = now - 52 + delay;
            assert_eq!(WindRx::default().decode(early, 1, now).is_some(), valid);
        }
        assert_eq!(rx.decode(w, 1, now).unwrap().capture, now - 50);
        assert!(rx.decode(w, 1, now).is_none());
        for n in 0..8 {
            let mut w = w;
            match n {
                0 => w.calibrated = false,
                1 => w.requested ^= 16,
                2 => w.serial += 1,
                3 => w.report.clock.vc_boot = 2,
                4 => w.report.clock.valid = false,
                5 => w.report.clock.aligned_us += 100000,
                6 => w.report.received_ms = now + 1,
                _ => w.report.clock.aligned_us -= 1000000,
            }
            assert!(WindRx::default().decode(w, 1, now).is_none());
        }
        for j in 0..60 {
            let mut b = scene.head;
            b[j] ^= 1;
            let mut w = w;
            w.report.bytes = &b;
            assert!(WindRx::default().decode(w, 1, now).is_none());
        }
    }
}

#[test]
fn ais_timeout_gap_loss_and_no_empty_watch_from_heartbeat() {
    let mut rx = AisRx::default();
    let t = u64::from(u32::MAX) / 125 + 110;
    let a = Scene::new(t, 1);
    let b = Scene::new(t + 100, 2);
    assert!(rx.receive(a.inputs().ais.unwrap(), 1, t).unwrap().is_none());
    assert!(
        rx.receive(b.inputs().ais.unwrap(), 1, t + 100)
            .unwrap()
            .is_none()
    );
    assert!(rx.live(t + 1500));
    assert!(!rx.live(t + 1501));
    assert_eq!(
        rx.receive(b.inputs().ais.unwrap(), 1, t + 100),
        Err(Loss::Sequence)
    );
    assert!(!rx.live(t));
    assert_eq!(
        rx.receive(b.inputs().ais.unwrap(), 1, t + 101),
        Err(Loss::Sequence)
    );
    let mut z = Scene::new(FIRST, 1);
    z.raw[3] ^= 1;
    assert_eq!(
        rx.receive(z.inputs().ais.unwrap(), 1, FIRST),
        Err(Loss::Wire)
    );
    let mut p = a.inputs().ais.unwrap();
    p.clock.valid = false;
    assert_eq!(rx.receive(p, 1, t), Err(Loss::Clock));
    let mut p = b.inputs().ais.unwrap();
    p.clock.node_boot = 2;
    assert_eq!(rx.receive(p, 1, t + 100), Err(Loss::Epoch));
    // Sequence advances but acquisition time regresses during a link loss.
    let c = Scene::new(t + 50, 3);
    assert_eq!(
        rx.receive(c.inputs().ais.unwrap(), 1, t + 110),
        Err(Loss::Clock)
    );
    assert!(!rx.live(t + 110));
}

#[test]
fn fresh_n1_contact_after_heartbeat_is_telemetry_only() {
    use blue_n1::link;
    let mut rx = AisRx::default();
    let scene = Scene::new(FIRST, 1);
    let mut report = scene.inputs().ais.unwrap();
    assert_eq!(rx.receive(report, 1, FIRST), Ok(None));
    // Type 1 synthetic AIS in native integer units. No navigational credit.
    let mut payload = [0u8; 21];
    for (offset, bits, value) in [
        (0, 6, 1i32),
        (8, 30, 123456789),
        (50, 10, 20),
        (61, 28, -72_896_374),
        (89, 27, 27_428_999),
        (116, 12, 901),
        (128, 9, 92),
        (137, 6, 45),
    ] {
        for k in 0..bits {
            let i: usize = offset + k;
            payload[i / 8] |= (((value as u32 >> (bits - 1 - k)) & 1) as u8) << (7 - i % 8);
        }
    }
    let mut data = [0; link::WIRE];
    let n = link::Record {
        epoch: 1,
        sequence: 1,
        sample: report.clock.raw + 1250,
        channel: 0,
        faults: 0,
        payload: &payload,
    }
    .write(&mut data)
    .unwrap();
    report.bytes = &data[..n];
    let p = rx.receive(report, 1, FIRST).unwrap().unwrap();
    assert_eq!(p.mmsi, 123456789);
    assert_eq!(p.lon_lat, Some((-72_896_374, 27_428_999)));
    assert_eq!(
        (p.speed, p.course, p.heading),
        (Some(20), Some(901), Some(92))
    );
    assert_eq!(rx.receive(report, 1, FIRST), Err(Loss::Sequence));
    assert!(!rx.live(FIRST));
}

#[test]
fn loaded_release_exact_cutoffs_lease_expiration_and_attempt_persistence() {
    let mut s = Supply::default();
    let mut j = Journal::provision(Memory::default(), ID).unwrap();
    for t in (0..LOADED_MS).step_by(POLL_MS as usize) {
        assert!(!s.sample(t, bank(t), &mut j));
    }
    assert!(s.sample(LOADED_MS, bank(LOADED_MS), &mut j));
    assert!(s.qualified(LOADED_MS + MAX_AGE_MS - 1));
    assert!(!s.qualified(LOADED_MS + MAX_AGE_MS));
    let mut b = bank(5100);
    b.bus_uv = BUS_TRIP_UV + 1;
    b.minimum_cell_uv = CELL_TRIP_UV + 1;
    b.loaded = false;
    assert!(s.sample(5100, b, &mut j));
    b.at_ms = 5200;
    b.bus_uv = BUS_TRIP_UV;
    assert!(!s.sample(5200, b, &mut j));
    assert!(!s.sample(5300, bank(5300), &mut j));
    let mut t = 5400;
    for n in 1..=ATTEMPTS {
        for _ in 0..2 {
            let mut b = bank(t);
            b.stage_failed = true;
            assert!(!s.sample(t, b, &mut j));
            t += 100;
        }
        assert_eq!(j.failed_starts(), Some(n));
        let _ = s.sample(t, bank(t), &mut j);
        t += 100;
    }
    for _ in 0..70 {
        assert!(!s.sample(t, bank(t), &mut j));
        t += 100;
    }
    let j = Journal::restart(j.into_store(), ID).unwrap();
    assert_eq!(j.failed_starts(), Some(ATTEMPTS));
    assert_ne!(j.state().faults & RESET, 0);
    let mut lease = Lease::new(1);
    let old = lease.challenge(1000).unwrap();
    let current = lease.challenge(1010).unwrap();
    assert!(!lease.accept(old, 2, true, true, 1015));
    assert!(!lease.accept(current, 2, false, true, 1015));
    assert!(!lease.accept(current, 2, true, false, 1015));
    assert!(lease.accept(current, 2, true, true, 1309));
    assert!(!lease.accept(current, 3, true, true, 1309));
    assert!(lease.live(1608));
    assert!(!lease.live(1609));
    let q = lease.challenge(1700).unwrap();
    assert!(!lease.accept(q, 3, true, true, 2000));
    assert!(!lease.accept(q, 4, true, true, 1900));
    assert!(!lease.live(1901));
}

#[test]
fn every_interrupted_journal_prefix_and_identity_fault_keeps_reset_inhibited() {
    let (mut bench, mut scene) = ready();
    scene.responses[1] = None;
    let t = bench.step(scene.inputs(), None, || FIRST);
    assert_stop(t, HELM);
    let after = bench.into_store();
    let mut prior = Journal::provision(Memory::default(), ID)
        .unwrap()
        .into_store();
    assert!(Journal::restart(Memory::default(), ID).is_err());
    assert!(Journal::provision(prior.clone(), ID).is_err());
    assert!(
        Journal::restart(
            after.clone(),
            state::Identity {
                vessel: 2,
                fit: 960
            }
        )
        .is_err()
    );
    for n in 0..=state::SIZE {
        prior.0[0][..n].copy_from_slice(&after.0[0][..n]);
        match Journal::restart(prior.clone(), ID) {
            Ok(j) => {
                assert_ne!(j.state().faults & RESET, 0);
                if n == state::SIZE {
                    assert_ne!(j.state().faults & HELM, 0);
                    assert_eq!(
                        (j.state().first_loss_boot, j.state().first_loss_ms),
                        (1, FIRST)
                    );
                }
                let mut boot = Bench::new(j, GOAL, blue_sailing::sonic::SPAN960, None);
                for i in 0..=50 {
                    let _ = boot.request_power(i * 100, bank(i * 100));
                }
                assert!(boot.probe(5000).is_none());
            }
            Err(e) => assert_eq!(e, state::Error::Invalid),
        }
    }
    for j in 0..state::SIZE {
        let mut damaged = after.clone();
        damaged.0[0][j] ^= 1;
        assert!(Journal::restart(damaged, ID).is_err());
    }
}

#[test]
fn repeated_healthy_starts_never_erase_first_loss_or_restore_dry_authority() {
    let mut journal = Journal::provision(Memory::default(), ID).unwrap();
    journal.latch(WING, 7_776_000_000).unwrap();
    let mut store = journal.into_store();
    for boot in 2..=5 {
        let mut journal = Journal::restart(store, ID).unwrap();
        assert_eq!(journal.state().boot, boot);
        assert_eq!(journal.state().first_loss_boot, 1);
        assert_eq!(journal.state().first_loss_ms, 7_776_000_000);
        assert_eq!(journal.state().faults & (WING | RESET), WING | RESET);
        if boot == 2 {
            journal.latch(EXTERNAL_STOP, 0).unwrap();
        }
        assert_ne!(journal.state().faults & EXTERNAL_STOP, 0);
        let mut board = Bench::new(journal, GOAL, blue_sailing::sonic::SPAN960, None);
        for t in (0..=LOADED_MS).step_by(POLL_MS as usize) {
            let _ = board.request_power(t, bank(t));
        }
        assert!(board.probe(LOADED_MS).is_none());
        store = board.into_store();
    }
}

#[test]
fn failed_write_cannot_claim_receipt_or_later_recovery() {
    struct Broken(Memory);
    impl Store for Broken {
        fn read(&self, i: usize) -> Option<state::Slot> {
            self.0.read(i)
        }
        fn replace(&mut self, i: usize, b: &state::Slot) -> bool {
            i == 1 && self.0.replace(i, b)
        }
    }
    let j = Journal::provision(Broken(Memory::default()), ID).unwrap();
    let mut b = Bench::new(j, GOAL, blue_sailing::sonic::SPAN960, None);
    let p = prime(&mut b);
    let scene = capture(&mut b, &mut axes(), p, 1);
    let mut i = scene.inputs();
    i.stop = Some(Stop {
        id: 10,
        boot: 1,
        completed_ms: FIRST,
    });
    let t = b.step(i, None, || FIRST);
    assert_stop(t, STORAGE | EXTERNAL_STOP);
    assert_eq!(t.stop_receipt, None);
    let ticket = Ticket {
        identity: ID,
        boot: 1,
        sequence: 1,
        issued_ms: 0,
        expires_ms: 151,
    };
    assert!(ticket.request(Axis::Wing, None).is_none());
}
