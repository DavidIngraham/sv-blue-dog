#![cfg(feature = "host")]
//! Software-only identity and clock from blue-edge's test enrollment. No
//! production keys, deployable artifact, bootloader or motion authority.
use blue_edge::{
    CHUNK, Edge, FACTORY, Keys, Link, Permit, SMALL, Task, inspect_bd02, public_key, sha256, sign,
};
use blue_sailing::{
    Mode,
    region::{Search, Slice, Voyage},
    sonic::SPAN960,
};
use blue_vc1_bench::{
    Bench, EXTERNAL_STOP, ROUTE, Trace,
    bridge::{self, CONFIG, VESSEL},
    fixture::*,
    route::Mounted,
    state::Journal,
    trial::{ORIGIN, POLICY},
};
use serde_json::{Value, json};

const MAP: &[u8] = include_bytes!("../../../../../../evidence/course/hood-lyle/columbia.bd02");
const RELEASE: [u8; 32] = [1; 32];
const ACTIVATE: [u8; 32] = [2; 32];
const COMMAND: [u8; 32] = [3; 32];

fn station() -> Edge {
    enrolled(":memory:")
}
fn enrolled(path: impl AsRef<std::path::Path>) -> Edge {
    Edge::open(
        path,
        VESSEL,
        CONFIG,
        Keys {
            release: public_key(&RELEASE),
            activation: public_key(&ACTIVATE),
            command: public_key(&COMMAND),
        },
    )
    .unwrap()
}

fn task(id: u64, kind: &str, mut m: Value, data: &[u8]) -> Task {
    m["config_id"] = json!(CONFIG);
    let mut t = Task {
        id,
        kind: kind.into(),
        vessel_id: VESSEL.into(),
        issued_utc: UTC,
        expires_utc: UTC + 30,
        sha256: if data.is_empty() {
            String::new()
        } else {
            sha256(data)
        },
        metadata: m,
        signature: String::new(),
    };
    sign(
        &mut t,
        match kind {
            "command" => &COMMAND,
            "activate" => &ACTIVATE,
            _ => &RELEASE,
        },
    )
    .unwrap();
    t
}

fn load(edge: &mut Edge) -> blue_edge::InstalledRegion {
    let t = task(1, "map", inspect_bd02(MAP).unwrap(), MAP);
    assert!(edge.acquire_region(UTC, 1, &t.sha256).is_err());
    assert!(edge.offer(&t, Link::LoRa, UTC, Permit::bench(1)).is_err());
    edge.offer(&t, Link::Dock, UTC, Permit::default()).unwrap();
    for (i, b) in MAP.chunks(CHUNK).enumerate() {
        if i == 1 {
            assert!(edge.acquire_region(UTC, 1, &t.sha256).is_err());
        }
        edge.chunk(&t, Link::Lte, UTC, (i * CHUNK) as u64, b, &sha256(b))
            .unwrap();
    }
    assert!(
        edge.acquire_region(UTC, 1, &sha256(b"wrong chart"))
            .is_err()
    );
    assert!(edge.acquire_region(UTC, 2, &t.sha256).is_err());
    assert!(edge.acquire_region(UTC - 1, 1, &t.sha256).is_err());
    edge.acquire_region(UTC, 1, &t.sha256).unwrap()
}

fn voyage(revision: u32) -> Voyage {
    Voyage {
        origin: ORIGIN,
        target: [GOAL.end, 0.],
        revision,
    }
}
fn harness(route: &Mounted<'_>) -> Bench<Memory> {
    Bench::new(
        Journal::provision(Memory::default(), ID).unwrap(),
        GOAL,
        SPAN960,
        Some(route.binding()),
    )
}
fn delivered(edge: &mut Edge, t: &Trace) {
    let e = bridge::status(t, UTC + t.end_ms / 1000).unwrap();
    assert_eq!(e.payload["position_valid"], false);
    assert_eq!(e.payload["bench"]["output"], false);
    let n = serde_json::to_vec(&e).unwrap().len();
    assert!(n <= SMALL);
    assert!(edge.record(&e).unwrap());
    assert!(!edge.record(&e).unwrap());
    assert!(edge.batch(Link::Offline, 1).unwrap().is_empty());
    assert_eq!(
        edge.batch_limited(Link::LoRa, 1, Link::LoRa.allowance().0)
            .unwrap(),
        std::slice::from_ref(&e)
    );
    edge.ack(&e, e.seq).unwrap();
    assert!(edge.batch(Link::Lte, 1).unwrap().is_empty());
    println!(
        "private feedback {}B (+ framing {}B): {}",
        n,
        Link::LoRa.charge(n) - n,
        serde_json::to_string(&e).unwrap()
    );
}
fn stopped(t: &Trace, mask: u32) {
    assert_eq!(t.faults & mask, mask);
    assert_eq!(t.answer.mode, Mode::Retrieve);
    assert!(t.requests.is_none());
    assert_eq!(t.answer.expires, t.answer.issued);
}

#[test]
fn grant_and_tx_queue_timed_from_complete_receipt_with_contention_and_lost_ack() {
    use blue_edge::radio::{Assembly, FRAME, split};
    let path = std::env::temp_dir().join(format!(
        "vc1-grant-{}-{}.sqlite",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    std::fs::OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(&path)
        .unwrap();
    let mut edge = enrolled(&path);
    let image = load(&mut edge);
    let source = Slice(image.bytes());
    let pin = image.pin();
    let mut search = Search::EMPTY;
    let mut route = Mounted::prepare(
        &source,
        pin,
        1,
        voyage(pin.revision),
        POLICY,
        None,
        &mut search,
    )
    .unwrap();
    let mut b = harness(&route);
    let mut axes = axes();
    let ping = prime(&mut b);
    let scene = capture(&mut b, &mut axes, ping, 1);
    let a = bridge::regional_step(
        &mut b,
        scene.inputs(),
        &edge,
        &image,
        &mut route,
        UTC + 5,
        || FIRST,
    );
    let old = bridge::status(&a, UTC + 5).unwrap();
    assert!(edge.record(&old).unwrap());
    let scene = capture(&mut b, &mut axes, a.requests.unwrap(), 2);
    let link = Link::LoRa;
    let hold = task(
        2,
        "command",
        json!({"authority_epoch":1,"seq":1,"command":"mode","args":{"mode":"hold"}}),
        &[],
    );
    let bytes = serde_json::to_vec(&hold).unwrap();
    let frames = split(&bytes).unwrap();
    assert!(frames.iter().all(|f| f.len() <= FRAME));
    let mut broken = Assembly::default();
    assert_eq!(broken.push(&frames[0]).unwrap(), None);
    assert!(broken.push(&[]).is_err());
    assert!(broken.push(&frames[1]).is_err());
    let mut rx = Assembly::default();
    for f in &frames[1..] {
        assert_eq!(rx.push(f).unwrap(), None);
    }
    assert!(edge.status_at(UTC + 5).unwrap()["last_command"].is_null());
    let inbound = rx.push(&frames[0]).unwrap().unwrap();
    let origin = std::time::Instant::now();
    let task = serde_json::from_slice(&inbound).unwrap();
    let clock = || scene.now + u64::try_from(origin.elapsed().as_millis()).unwrap();
    let report = bridge::Cycle {
        edge: &mut edge,
        bench: &mut b,
        image: &image,
        route: &mut route,
    }
    .process_stop(
        scene.inputs(),
        &task,
        link,
        UTC + 5,
        Permit::bench(1),
        clock,
    )
    .unwrap();
    let elapsed = origin.elapsed();
    assert!(elapsed.as_millis() <= 1000);
    assert_eq!(report.trace.sequence, 2);
    assert_eq!(report.trace.stop_receipt, Some(hold.id));
    stopped(&report.trace, EXTERNAL_STOP);
    assert_eq!(report.queued.payload["task_id"], hold.id);
    // A full SQLite WAL transaction is durable from the perspective of this
    // process before the cycle returns. This is no claim about MCU flash.
    drop(edge);
    let mut edge = enrolled(&path);
    assert_eq!(edge.status_at(UTC + 5).unwrap()["queued"], 2);
    assert!(bridge::stop(&mut edge, &task, link, UTC + 5, scene.now, Permit::bench(1)).is_err());

    // Reproduce native path charges. Reserve the deployed receipt limit
    // first, charge the actual receipt, then reserve the telemetry reply.
    let (budget, window) = link.allowance();
    let reply = serde_json::to_vec(&report.decision).unwrap();
    assert!(link.charge(bytes.len()) + link.charge(176) <= budget);
    let used = link.charge(bytes.len()) + link.charge(reply.len()) + link.charge(32);
    let data = serde_json::to_vec(&report.queued).unwrap();
    assert!(data.len() <= SMALL);
    let wire = split(&data).unwrap();
    assert_eq!(
        link.charge(data.len()),
        wire.iter().map(Vec::len).sum::<usize>()
    );
    let total = used + link.charge(data.len());
    let airtime = [bytes.len(), reply.len(), data.len(), 32]
        .map(|n| link.airtime_ms(n))
        .into_iter()
        .sum::<u64>();
    assert!(total <= budget && airtime < window * 1000);
    println!(
        "native stop accepted {}ms, signed decode→controller→journal {}μs, command/receipt/status bytes {}/{}/{}, {} / {} frames, {}B wire incl telemetry ack, {}ms illustrative airtime in {}s",
        report.decision_ms - report.received_ms,
        elapsed.as_micros(),
        bytes.len(),
        reply.len(),
        data.len(),
        frames.len(),
        wire.len(),
        total,
        airtime,
        window
    );

    // An additional busy channel cannot truncate a status. Recovery must
    // preserve the same queued status and identity across a retry.
    let busy = budget - used - (budget - total + 1);
    let insufficient = edge.batch_limited(link, 100, busy).unwrap();
    assert!(!insufficient.contains(&report.queued));
    for remaining in [budget - used, budget - link.charge(32)] {
        let out = edge.batch_limited(link, 100, remaining).unwrap();
        assert_eq!(out.first(), Some(&report.queued));
        let mut rx = Assembly::default();
        for f in &wire[1..] {
            assert!(rx.push(f).unwrap().is_none());
        }
        assert_eq!(rx.push(&wire[0]).unwrap().unwrap(), data);
    }
    edge.ack(&report.queued, 0).unwrap();
    assert_eq!(edge.batch(link, 100).unwrap(), std::slice::from_ref(&old));
    edge.ack(&old, 2).unwrap();
    assert!(edge.batch(link, 100).unwrap().is_empty());
    drop(edge);
    std::fs::remove_file(path).unwrap();
}

#[test]
fn installed_chart_plan_and_signed_stop_through_real_grant_and_durable_receipt() {
    let mut edge = station();
    let image = load(&mut edge);
    let source = Slice(image.bytes());
    let pin = image.pin();
    let mut search = Search::EMPTY;
    let mut route = Mounted::prepare(
        &source,
        pin,
        1,
        voyage(pin.revision),
        POLICY,
        None,
        &mut search,
    )
    .unwrap();
    let mut b = harness(&route);
    let mut axes = axes();
    let ping = prime(&mut b);
    let scene = capture(&mut b, &mut axes, ping, 1);
    let a = bridge::regional_step(
        &mut b,
        scene.inputs(),
        &edge,
        &image,
        &mut route,
        UTC + 5,
        || FIRST,
    );
    let j = route.journal();
    println!(
        "chart {:.1}m draft {:.6} planning {:.1}W return {:.5}Wh outward {:.5}Wh reason {} mode {:?} faults {}",
        route.path_metres(),
        POLICY.draft,
        POLICY.watts,
        j.return_wh,
        j.outward_wh,
        j.reason,
        a.answer.mode,
        a.faults
    );
    assert_eq!(a.faults, 0);
    assert!(j.return_wh > 0. && j.outward_wh > 0. && j.plans > 0);
    assert!(!j.online);
    delivered(&mut edge, &a);
    let hold = task(
        2,
        "command",
        json!({"authority_epoch":1,"seq":1,"command":"mode","args":{"mode":"hold"}}),
        &[],
    );
    let p = Permit::bench(1);
    let mut forged = hold.clone();
    forged.id += 1;
    assert!(bridge::stop(&mut edge, &forged, Link::LoRa, UTC + 5, FIRST, p).is_err());
    let revoke = bridge::stop(&mut edge, &hold, Link::LoRa, UTC + 5, FIRST + 1, p).unwrap();
    let scene = capture(&mut b, &mut axes, a.requests.unwrap(), 2);
    let mut input = scene.inputs();
    input.stop = Some(revoke);
    let t = bridge::regional_step(&mut b, input, &edge, &image, &mut route, UTC + 5, || {
        scene.now
    });
    stopped(&t, EXTERNAL_STOP);
    assert_eq!(t.stop_receipt, Some(hold.id));
    assert_eq!(t.end_ms - revoke.completed_ms, 99);
    delivered(&mut edge, &t);
    assert_eq!(edge.status_at(UTC + 5).unwrap()["motion_permitted"], false);
    edge.restart(UTC + 6).unwrap();
    assert!(
        bridge::stop(
            &mut edge,
            &hold,
            Link::Dock,
            UTC + 6,
            FIRST + 1,
            Permit::bench(2)
        )
        .is_err()
    );
    assert!(edge.check_reader(UTC + 6, &image).is_err());
    assert!(edge.acquire_region(UTC + 6, 1, &sha256(MAP)).is_err());
    let restarted = Journal::restart(b.into_store(), ID).unwrap();
    assert_eq!(restarted.state().first_loss_boot, 1);
    assert_eq!(restarted.state().first_loss_ms, t.start_ms);
    let mut reset = Bench::new(restarted, GOAL, SPAN960, Some(route.binding()));
    assert!(reset.probe(0).is_none());
}

#[test]
fn checked_reader_and_clock_loss_require_new_review_no_silent_unmapped_fallback() {
    let mut edge = station();
    let image = load(&mut edge);
    let source = Slice(image.bytes());
    let pin = image.pin();
    let mut search = Search::EMPTY;
    let mut route = Mounted::prepare(
        &source,
        pin,
        1,
        voyage(pin.revision),
        POLICY,
        None,
        &mut search,
    )
    .unwrap();
    for t in [UTC + 4, UTC + 6, POLICY.valid_to] {
        let mut bench = harness(&route);
        let probe = prime(&mut bench);
        let scene = capture(&mut bench, &mut axes(), probe, 1);
        stopped(
            &bridge::regional_step(
                &mut bench,
                scene.inputs(),
                &edge,
                &image,
                &mut route,
                t,
                || FIRST,
            ),
            ROUTE,
        );
    }
    let mut no_reader = harness(&route);
    let probe = prime(&mut no_reader);
    let scene = capture(&mut no_reader, &mut axes(), probe, 1);
    stopped(&no_reader.step(scene.inputs(), None, || FIRST), ROUTE);
    edge.mount_reader(None).unwrap();
    let new = edge.acquire_region(UTC + 5, 1, &sha256(MAP)).unwrap();
    assert!(edge.check_reader(UTC + 5, &image).is_err());
    assert!(edge.check_reader(UTC + 5, &new).is_ok());
    let mut stale = harness(&route);
    let probe = prime(&mut stale);
    let scene = capture(&mut stale, &mut axes(), probe, 1);
    stopped(
        &bridge::regional_step(
            &mut stale,
            scene.inputs(),
            &edge,
            &image,
            &mut route,
            UTC + 5,
            || FIRST,
        ),
        ROUTE,
    );
    assert!(stale.probe(FIRST + 1).is_none());
    let mut wrong = POLICY;
    wrong.reference += 1;
    assert!(
        Mounted::prepare(
            &source,
            pin,
            1,
            voyage(pin.revision),
            wrong,
            None,
            &mut search
        )
        .is_err()
    );
    let mut absent = POLICY;
    absent.offline = None;
    assert!(
        Mounted::prepare(
            &source,
            pin,
            1,
            voyage(pin.revision),
            absent,
            None,
            &mut search
        )
        .is_err()
    );
    let damaged = Slice(&MAP[..MAP.len() - 1]);
    assert!(
        Mounted::prepare(
            &damaged,
            pin,
            1,
            voyage(pin.revision),
            POLICY,
            None,
            &mut search
        )
        .is_err()
    );
}

#[test]
fn interrupted_transfer_then_interrupted_trial_cannot_restore_the_reader_or_grant() {
    let mut edge = station();
    let image = load(&mut edge);
    let data = vec![4; CHUNK + 3];
    let digest = sha256(FACTORY.as_bytes());
    let ota = task(
        3,
        "ota",
        json!({"serial":VESSEL,"hardware":"VC1-U575","model":"VC1",
        "baseline_sha256":digest,"release":"2","campaign":"exercise",
        "dependency_sha256":digest,"recovery_sha256":digest,"version":2,"slot":1,"bytes":data.len()}),
        &data,
    );
    let grant = |epoch| {
        task(
            4,
            "activate",
            json!({"serial":VESSEL,"campaign":"exercise","target_id":3,"authority_epoch":epoch,"seq":1}),
            &data,
        )
    };
    let part = &data[..CHUNK];
    edge.offer(&ota, Link::Dock, UTC, Permit::default())
        .unwrap();
    edge.chunk(&ota, Link::Dock, UTC, 0, part, &sha256(part))
        .unwrap();
    assert!(
        edge.offer(&grant(1), Link::Dock, UTC, Permit::bench(1))
            .is_err()
    );
    edge.restart(UTC + 1).unwrap();
    assert!(edge.check_reader(UTC + 1, &image).is_err());
    let current = edge.acquire_region(UTC + 1, 2, &sha256(MAP)).unwrap();
    assert_eq!(
        edge.offer(&ota, Link::Lte, UTC + 1, Permit::default())
            .unwrap()
            .next_byte,
        CHUNK as u64
    );
    let last = &data[CHUNK..];
    assert!(
        edge.chunk(&ota, Link::LoRa, UTC + 1, CHUNK as u64, last, &sha256(last))
            .is_err()
    );
    edge.chunk(&ota, Link::Lte, UTC + 1, CHUNK as u64, last, &sha256(last))
        .unwrap();
    let p = Permit::bench(2);
    assert!(edge.offer(&grant(1), Link::Dock, UTC + 1, p).is_err());
    assert!(
        edge.offer(
            &grant(2),
            Link::Dock,
            UTC + 1,
            Permit {
                power_qualified: false,
                ..p
            }
        )
        .is_err()
    );
    edge.offer(&grant(2), Link::Dock, UTC + 1, p).unwrap();
    assert!(edge.check_reader(UTC + 1, &current).is_err());
    assert!(edge.acquire_region(UTC + 1, 2, &sha256(MAP)).is_err());
    assert_eq!(edge.restart(UTC + 2).unwrap().unwrap().state, "rollback");
    let status = edge.status_at(UTC + 2).unwrap();
    assert_eq!(status["motion_permitted"], false);
    assert_eq!(status["boot_epoch"], 3);
    assert!(status["last_command"].is_null());
    assert_eq!(status["running"]["version"], 1);
    assert!(edge.check_reader(UTC + 2, &current).is_err());
    assert_eq!(
        edge.offer(&grant(2), Link::Dock, UTC + 2, p).unwrap().state,
        "rollback"
    );
}
