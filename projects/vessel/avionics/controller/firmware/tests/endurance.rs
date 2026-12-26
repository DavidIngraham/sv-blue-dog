//! Short authority and sensor traces at long uptime. Do not credit this
//! as continuous runtime, scientific coverage, radio range or reliability.
use blue_vc1_bench::{
    AUTHORITY, Bench, DEADLINE, EXTERNAL_STOP, POWER, Stop,
    bus::{Axis, Monitor, SAMPLE, Ticket},
    fixture::*,
    power::Lease,
    ps1::*,
    sensors::{AisRx, Loss, WindRx},
    state::Journal,
};

const WRAP: u64 = 1 << 32;
const DAY90: u64 = 90 * 86400 * 1000;

#[test]
fn same_short_grant_and_receipt_at_low_word_rollover_and_90_days() {
    for first in [FIRST, WRAP - 25, DAY90] {
        let mut bench = Bench::new(
            Journal::provision(Memory::default(), ID).unwrap(),
            GOAL,
            blue_sailing::sonic::SPAN960,
            None,
        );
        let mut stations = axes();
        for t in (first - FIRST..first).step_by(POLL_MS as usize) {
            let _ = bench.request_power(t, bank(t));
        }
        let mut requests = bench.probe(first - POLL_MS).unwrap();
        for index in 1..=3 {
            let t = first + (index as u64 - 1) * 100;
            let mut scene = Scene::new(t, index);
            scene.pulse = bench.request_power(t, bank(t));
            scene.capture(&mut stations, requests, [sample(t - 50); 2]);
            let mut input = scene.inputs();
            if index == 3 {
                input.stop = Some(Stop {
                    id: 123,
                    boot: 1,
                    completed_ms: first - 1,
                });
            }
            let trace = bench.step(input, None, || t);
            assert_eq!(trace.nav_ms, Some(t - 50));
            assert_eq!(trace.wind.unwrap().ms, t - 50);
            assert_eq!(trace.faults & (AUTHORITY | POWER | DEADLINE), 0);
            if index == 3 {
                assert_ne!(trace.faults & EXTERNAL_STOP, 0);
                assert_eq!(trace.stop_receipt, Some(123));
                assert!(trace.requests.is_none());
                println!(
                    "first={first} last={t} capture={} stop_ms={} first_loss={}",
                    t - 50,
                    t - first + 1,
                    trace.state.first_loss_ms
                );
            } else {
                assert_eq!(trace.faults, 0);
                assert_eq!(trace.answer.expires, t + 150);
                requests = trace.requests.unwrap();
            }
        }
    }
}

#[test]
fn replay_lease_and_sensor_clocks_cannot_turn_wrapped_old_data_into_fresh() {
    let mut lease = Lease::new(1);
    let challenge = lease.challenge(WRAP - 1).unwrap();
    assert!(lease.accept(challenge, 1, true, true, WRAP));
    assert!(lease.live(WRAP + MAX_AGE_MS - 1));
    assert!(!lease.live(WRAP + MAX_AGE_MS));
    let mut reboot = Lease::new(2);
    let _ = reboot.challenge(WRAP - 1);
    assert!(!reboot.accept(challenge, 1, true, true, WRAP));
    assert!(!reboot.live(WRAP));
    for t in [WRAP - 40, WRAP + 40, DAY90] {
        let earlier = Scene::new(t - 100, 1);
        let recent = Scene::new(t, 2);
        let mut ais = AisRx::default();
        let mut wind = WindRx::default();
        let msg = earlier.inputs().ais.unwrap();
        ais.receive(msg, 1, t - 100).unwrap();
        ais.receive(recent.inputs().ais.unwrap(), 1, t).unwrap();
        assert_eq!(ais.receive(msg, 1, t + 1), Err(Loss::Sequence));
        assert!(!ais.live(t + 1));
        assert_eq!(ais.receive(msg, 2, t + 1), Err(Loss::Epoch));
        assert_eq!(ais.receive(msg, 1, t + 1500), Err(Loss::Clock));
        let v = earlier.inputs().air.unwrap();
        assert_eq!(wind.decode(v, 1, t).unwrap().capture, t - 150);
        assert!(wind.decode(v, 1, t + 1).is_none());
        assert!(WindRx::default().decode(v, 1, t + 1000).is_none());
        assert!(WindRx::default().decode(v, 2, t + 1).is_none());
    }
}

#[test]
fn s1_apex_rollover_and_repeated_sample_remain_distinct() {
    let mut node = Monitor::new(ID, 1, Axis::Wing);
    let step = blue_s1::profile::HZ / 10;
    for (index, cycle) in [0_u32.wrapping_sub(step), 0, 0, step * 2]
        .into_iter()
        .enumerate()
    {
        let t = WRAP - 100 + 100 * index as u64;
        let ticket = Ticket {
            identity: ID,
            boot: 1,
            sequence: index as u32 + 1,
            issued_ms: t,
            expires_ms: t + 150,
        };
        let mut s = sample(t + 50);
        s.motor.as_mut().unwrap().cycle = cycle;
        s.apex.as_mut().unwrap().adc_cycle = cycle;
        s.apex.as_mut().unwrap().encoder_cycle = cycle;
        let reply = node
            .respond(&ticket.request(Axis::Wing, None).unwrap(), s)
            .unwrap();
        let response = ticket.feedback(Axis::Wing, &reply, t + 100).unwrap();
        assert_eq!(response.flags & SAMPLE != 0, index >= 2);
    }
}

#[test]
fn inter_grant_dip_cannot_be_erased_by_recovery() {
    let mut b = Bench::new(
        Journal::provision(Memory::default(), ID).unwrap(),
        GOAL,
        blue_sailing::sonic::SPAN960,
        None,
    );
    let probe = prime(&mut b);
    let mut low = bank(FIRST - 75);
    low.bus_uv = BUS_TRIP_UV;
    assert!(b.request_power(FIRST - 75, low).is_none());
    let scene = capture(&mut b, &mut axes(), probe, 1);
    let out = b.step(scene.inputs(), None, || FIRST);
    assert_ne!(out.faults & POWER, 0);
    assert_eq!(out.state.first_loss_ms, FIRST - 75);
    assert!(out.requests.is_none());
    let j = Journal::restart(b.into_store(), ID).unwrap();
    assert_eq!(j.state().first_loss_boot, 1);
    assert_eq!(j.state().first_loss_ms, FIRST - 75);
}
