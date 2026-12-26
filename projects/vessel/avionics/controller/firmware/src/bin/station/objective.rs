//! Separate synthetic clock and demo-only, prebound target. A proposal is
//! examined on an inhibited bus. No chart approval or firmware key is minted.
use super::public_keys;
use blue_edge::{CHUNK, Edge, Event, Link, Permit, Task, sha256};
use blue_sailing::{
    GNSS, Mode, Receiver,
    region::{Search, Slice, Voyage},
    sonic::SPAN960,
};
use blue_vc1_bench::{
    Bench,
    bridge::{self, CONFIG, VESSEL},
    fixture::{FIRST, GOAL, ID, Memory, Scene, axes, capture, prime},
    route::Mounted,
    state::Journal,
    trial::{LAUNCH_LON_LAT_E7, ORIGIN, POINT_LON_LAT_E7, POLICY, UTC},
};
use serde_json::{Value, json};
use std::{
    fs,
    io::{self, BufRead},
    time::Instant,
};

fn point([lon, lat]: [i32; 2]) -> Value {
    json!({"lon_deg":f64::from(lon)/1e7,"lat_deg":f64::from(lat)/1e7})
}

/// One test-only commissioning fix from the V2 estimator using a separate
/// source and journal identity. Its measured local origin comes from the
/// same stationary fixture as the subsequent grant. All checks are virtual.
fn observation(utc: u64, manifest: &Task) -> Event {
    let scene = Scene::new(FIRST, 1);
    let mut rx = Receiver::default();
    for p in scene.nav {
        assert!(rx.receive(p, FIRST, 1))
    }
    assert!(rx.fresh(GNSS, FIRST));
    let s = rx.at(FIRST);
    assert!(s.nav_valid && s.x == 0.0 && s.y == 0.0);
    let review = scene.inputs().review;
    assert!(review.valid(FIRST, GOAL.reserve));
    let pos = point(LAUNCH_LON_LAT_E7);
    Event {
        vessel_id: VESSEL.into(),
        source_id: "vc1-check".into(),
        config_id: CONFIG.into(),
        clock_id: "synthetic".into(),
        epoch: 1,
        seq: 1,
        utc_s: utc,
        kind: "status".into(),
        schema: "blue.status.v1".into(),
        payload: json!({"position_valid":true,"datum":"WGS84","lon_deg":pos["lon_deg"],"lat_deg":pos["lat_deg"],
            "mode":"Dry","boot_epoch":1,"faults":[],"emergency":false,"recovery":false,"low_energy":false,
            "trial_ended":false,"chart_revision":manifest.metadata["revision"],"chart_sha256":manifest.sha256,
            "usable_wh":review.usable_wh,"reserve_wh":GOAL.reserve,"return_wh":review.return_wh,
            "bench":{"output":false,"phase":"synthetic position check","nav_ms":s.nav_at_ms}}),
    }
}

fn transmit(edge: &mut Edge, e: &Event, utc: u64) {
    let batch = edge
        .batch_shared(utc, Link::LoRa.allowance().0 - Link::LoRa.charge(32))
        .unwrap();
    assert_eq!(batch.as_slice(), std::slice::from_ref(e));
}

/// Read only a chart whose bytes the harness has just retrieved through
/// authenticated content requests. The edge checks its signed manifest,
/// original digest, complete chunk sequence and current policy again.
pub(super) fn run() {
    let mut lines = io::stdin().lock().lines();
    let mut read = || serde_json::from_str::<Value>(&lines.next().unwrap().unwrap()).unwrap();
    let q = read();
    let keys = public_keys(&q);
    let utc = q["utc"].as_u64().unwrap();
    assert!((UTC..POLICY.valid_to).contains(&utc));
    let mut edge = Edge::open(":memory:", VESSEL, CONFIG, keys).unwrap();
    let map = serde_json::from_value::<Task>(q["map"].clone()).unwrap();
    assert_eq!(map.kind, "map");
    assert!(
        edge.offer(&map, Link::LoRa, utc, Permit::default())
            .is_err()
    );
    let mut receipt = edge
        .offer(&map, Link::Dock, utc, Permit::default())
        .unwrap();
    for (i, chunk) in fs::read("delivered.bd02")
        .unwrap()
        .chunks(CHUNK)
        .enumerate()
    {
        receipt = edge
            .chunk(
                &map,
                Link::Dock,
                utc,
                (i * CHUNK) as u64,
                chunk,
                &sha256(chunk),
            )
            .unwrap()
    }
    assert_eq!(receipt.state, "applied");
    let image = edge.acquire_region(utc, 1, &map.sha256).unwrap();
    let initial = observation(utc, &map);
    assert!(edge.record(&initial).unwrap());
    transmit(&mut edge, &initial, utc);
    let target = point(POINT_LON_LAT_E7);
    println!(
        "{}",
        json!({"events":[initial],"map":receipt,"goal":target})
    );

    let q = read();
    edge.ack(&initial, q["ack_seq"].as_u64().unwrap()).unwrap();
    let utc = q["utc"].as_u64().unwrap();
    // Start after the complete local envelope, before decoding or checking
    // the signed task. Never count a grant timed only after verification.
    let started = Instant::now();
    let task: Task = serde_json::from_value(q["task"].clone()).unwrap();
    task.verify(&keys).unwrap();
    assert_eq!(task.kind, "command");
    assert_eq!(task.metadata["command"], "objective");
    assert_eq!(task.metadata["args"], target);
    let mut policy = POLICY;
    policy.start = utc - FIRST / 1000;
    assert!(policy.start >= UTC);
    edge.check_reader(utc, &image).unwrap();
    let source = Slice(image.bytes());
    let pin = image.pin();
    let mut search = Search::EMPTY;
    let mut route = Mounted::prepare(
        &source,
        pin,
        1,
        Voyage {
            origin: ORIGIN,
            target: [GOAL.end, 0.],
            revision: pin.revision,
        },
        policy,
        None,
        &mut search,
    )
    .unwrap();
    let mut b = Bench::new(
        Journal::provision(Memory::default(), ID).unwrap(),
        GOAL,
        SPAN960,
        Some(route.binding()),
    );
    let probe = prime(&mut b);
    let mut axes = axes();
    let scene = capture(&mut b, &mut axes, probe, 1);
    let input = scene.inputs();
    assert!(input.review.valid(FIRST, GOAL.reserve));
    // This branch exists only in the host-only private demonstration. A
    // synthetic permit does not substitute for a real inventory or owner.
    let before = edge.status_at(utc).unwrap();
    assert_eq!(before["map"]["eligible"], true);
    assert_eq!(before["mode"], "hold");
    let command = edge
        .offer(&task, Link::LoRa, utc, Permit::bench(1))
        .unwrap();
    assert_eq!(command.state, "applied");
    let after = edge.status_at(utc).unwrap();
    assert_eq!(after["last_command"]["task_id"], task.id);
    assert_eq!(after["last_command"]["args"], target);
    assert_eq!(after["mode"], "objective");
    assert_eq!(after["motion_permitted"], false);
    let grant = Instant::now();
    let trace = bridge::regional_step(&mut b, input, &edge, &image, &mut route, utc, || {
        FIRST + u64::try_from(grant.elapsed().as_millis()).unwrap()
    });
    assert_eq!(trace.faults, 0);
    assert_eq!(trace.answer.mode, Mode::Sail);
    assert!(trace.answer.enabled(trace.end_ms, 1));
    let request = trace.requests.unwrap();
    let mut status = bridge::status(&trace, utc).unwrap();
    status.payload["task_id"] = json!(task.id);
    status.payload["chart_revision"] = json!(pin.revision);
    status.payload["chart_sha256"] = json!(map.sha256);
    status.payload["goal_state"] = json!("accepted");
    assert!(edge.record(&status).unwrap());
    let elapsed_us = started.elapsed().as_micros();
    assert!(elapsed_us <= 1_000_000);
    transmit(&mut edge, &status, utc);
    println!(
        "{}",
        json!({"events":[status],"receipt":command,"elapsed_us":elapsed_us,"route_m":route.path_metres(),
        "grant_tick_ms":trace.start_ms,"proposal_rad":[trace.answer.sail,trace.answer.rudder],
        "planned_target_east_m":GOAL.end,"output":false,"map_digest":map.sha256})
    );

    let q = read();
    edge.ack(&status, q["ack_seq"].as_u64().unwrap()).unwrap();
    let utc = q["utc"].as_u64().unwrap();
    let now = Instant::now();
    let stop: Task = serde_json::from_value(q["task"].clone()).unwrap();
    let scene = capture(&mut b, &mut axes, request, 2);
    let report = bridge::Cycle {
        edge: &mut edge,
        bench: &mut b,
        image: &image,
        route: &mut route,
    }
    .process_stop(
        scene.inputs(),
        &stop,
        Link::LoRa,
        utc,
        Permit {
            authority_epoch: 1,
            sole_owner: true,
            ..Default::default()
        },
        || scene.now + u64::try_from(now.elapsed().as_millis()).unwrap(),
    )
    .unwrap();
    let stop_us = now.elapsed().as_micros();
    assert!(stop_us <= 1_000_000);
    assert_eq!(report.trace.answer.mode, Mode::Retrieve);
    assert_eq!(report.trace.stop_receipt, Some(stop.id));
    assert!(report.trace.requests.is_none());
    assert_eq!(report.trace.answer.expires, report.trace.answer.issued);
    // A retry may recover the old disposition. It cannot undo HOLD.
    assert_eq!(
        edge.offer(&task, Link::LoRa, utc, Permit::bench(1))
            .unwrap(),
        command
    );
    assert_eq!(edge.status_at(utc).unwrap()["mode"], "hold");
    transmit(&mut edge, &report.queued, utc);
    println!(
        "{}",
        json!({"events":[report.queued],"receipt":report.decision,
        "elapsed_us":stop_us,"output":false,"previous_task_replayed":false})
    );
    let q = read();
    edge.ack(&report.queued, q["ack_seq"].as_u64().unwrap())
        .unwrap();
    let state = edge.status_at(q["utc"].as_u64().unwrap()).unwrap();
    assert_eq!(state["queued"], 0);
    assert_eq!(state["mode"], "hold");
    println!("{}", json!({"ok":true,"outputs":false}));
}
