//! Public software-only fixture keys and a synthetic SC-01 clock.
use blue_edge::*;
use serde_json::{Value, json};
use std::path::Path;

const NOW: u64 = 1_800_000_100;
const V: &str = "sc01";
const C: &str = "SC-01-PV2-960";
const REL: [u8; 32] = [1; 32];
const ACT: [u8; 32] = [2; 32];
const CMD: [u8; 32] = [3; 32];

fn keys() -> Keys {
    Keys {
        release: public_key(&REL),
        activation: public_key(&ACT),
        command: public_key(&CMD),
    }
}
fn edge() -> Edge {
    Edge::open(":memory:", V, C, keys()).unwrap()
}
fn make(kind: &str, id: u64, mut meta: Value, content: &[u8]) -> Task {
    meta["config_id"] = json!(C);
    let mut t = Task {
        id,
        vessel_id: V.into(),
        kind: kind.into(),
        issued_utc: NOW,
        expires_utc: NOW + 30,
        sha256: if content.is_empty() {
            String::new()
        } else {
            sha256(content)
        },
        metadata: meta,
        signature: String::new(),
    };
    sign(
        &mut t,
        match kind {
            "command" => &CMD,
            "activate" => &ACT,
            _ => &REL,
        },
    )
    .unwrap();
    t
}
fn command(id: u64, seq: u64, action: &str, args: Value) -> Task {
    let mut meta = json!({"authority_epoch":1,"seq":seq,"command":action,"args":args});
    if action != "abort" && !(action == "mode" && args["mode"] == "hold") {
        meta["status_binding_sha256"] =
            json!(binding_digest(&status_binding(&control_status(), seq - 1)));
    }
    make("command", id, meta, &[])
}
fn version(data: &[u8]) -> Task {
    make(
        "ota",
        10,
        json!({"serial":V,"hardware":"VC1-U575","model":"VC1",
       "baseline_sha256":sha256(FACTORY.as_bytes()),"release":"2","campaign":"exercise",
       "dependency_sha256":sha256(FACTORY.as_bytes()),"recovery_sha256":sha256(FACTORY.as_bytes()),
       "version":2,"slot":1,"bytes":data.len()}),
        data,
    )
}
fn grant(data: &[u8]) -> Task {
    make(
        "activate",
        11,
        json!({"serial":V,"campaign":"exercise","target_id":10,"authority_epoch":1,"seq":1}),
        data,
    )
}
fn install(e: &mut Edge, t: &Task, data: &[u8]) -> Receipt {
    let mut r = e.offer(t, Link::Dock, NOW, Permit::default()).unwrap();
    for (i, b) in data.chunks(CHUNK).enumerate() {
        r = e
            .chunk(t, Link::Lte, NOW, (i * CHUNK) as u64, b, &sha256(b))
            .unwrap();
    }
    r
}

fn event(seq: u64, kind: &str) -> Event {
    Event {
        vessel_id: V.into(),
        config_id: C.into(),
        source_id: "vc1".into(),
        clock_id: "gnss".into(),
        epoch: 1,
        seq,
        utc_s: NOW + seq,
        kind: kind.into(),
        schema: format!("blue.{kind}.v1"),
        payload: json!({"value":2.0}),
    }
}

fn motion() -> Event {
    let mut e = event(1, "status");
    e.payload = json!({"datum":"WGS84", "lat_deg":45.7, "lon_deg":-121.4,
        "heading_deg":355.0,"heel_deg":-2.5,"position_valid":true,"faults":[],
        "pose":{"v":1,"ms":6150,"nav":6100,"hms":6000,"h":-41,"p":-22,
                "w":1020,"r":14,"l":null}});
    e
}

fn control_status() -> Event {
    let mut e = motion();
    e.utc_s = NOW;
    for flag in ["emergency", "recovery", "trial_ended", "low_energy"] {
        e.payload[flag] = json!(false);
    }
    e.payload["boot_epoch"] = json!(1);
    e.payload["chart_revision"] = json!(8);
    e
}

#[test]
fn objective_deadline_is_independent_of_delivery_and_requires_device_support() {
    let mut state = control_status();
    let deadline = command(
        1,
        1,
        "objective",
        json!({
            "lat_deg":45.7, "lon_deg":-121.4, "mission_deadline_utc":NOW+8
        }),
    );
    assert!(deadline.expires_utc > NOW + 8);
    assert!(deadline.verify_status_binding(&state, NOW).is_err());
    state.payload["mission_deadline_v1"] = json!(true);
    deadline.verify_status_binding(&state, NOW + 7).unwrap();
    let err = deadline.verify_status_binding(&state, NOW + 8).unwrap_err();
    assert!(err.contains("mission deadline passed"));
    let mut invalid = deadline;
    invalid.metadata["args"]["mission_deadline_utc"] = json!(NOW);
    assert!(invalid.validate().is_err());
}

#[test]
fn latest_status_orders_by_observation_utc_and_rejects_unrelated_ties() {
    let mut edge = edge();
    let mut prior = control_status();
    prior.utc_s = NOW - 1;
    prior.epoch = 999;
    prior.source_id = "other".into();
    edge.record(&prior).unwrap();
    let mut fault = control_status();
    fault.payload["helm_fault"] = json!(true);
    edge.record(&fault).unwrap();
    assert_eq!(edge.local_status().unwrap(), Some(fault.clone()));
    prior.utc_s = NOW;
    prior.seq = 2;
    edge.record(&prior).unwrap();
    assert!(edge.local_status().is_err());
    fault.utc_s += 1;
    fault.seq += 1;
    edge.record(&fault).unwrap();
    assert_eq!(edge.local_status().unwrap(), Some(fault));
}

#[test]
fn movement_requires_local_status_and_signed_identity_even_when_the_link_is_thin() {
    let t = command(1, 1, "steer", json!({"rudder_rad":0.4}));
    let mut e = edge();
    let mut p = Permit::bench(1);
    p.safe_to_interrupt = false; // no maintenance grant
    assert!(e.offer(&t, Link::LoRa, NOW, p).is_err());
    let report = control_status();
    e.record(&report).unwrap();
    let mut old = t.clone();
    old.metadata
        .as_object_mut()
        .unwrap()
        .remove("status_binding_sha256");
    sign(&mut old, &CMD).unwrap();
    assert!(e.offer(&old, Link::Dock, NOW, p).is_err());
    let mut changed = report.clone();
    changed.payload["chart_revision"] = json!(9);
    assert!(t.verify_status_binding(&changed, NOW).is_err());
    changed = report.clone();
    changed.payload["chart_sha256"] = json!("a".repeat(64));
    assert!(t.verify_status_binding(&changed, NOW).is_err());
    changed = report.clone();
    changed.clock_id = "other".into();
    assert!(t.verify_status_binding(&changed, NOW).is_err());
    assert!(t.verify_status_binding(&report, NOW + 120).is_ok());
    assert!(t.verify_status_binding(&report, NOW + 121).is_err());
    assert!(t.verify_status_binding(&report, NOW - 1).is_err());
    assert!(
        e.offer(
            &t,
            Link::Dock,
            NOW,
            Permit {
                motion_ready: false,
                ..p
            }
        )
        .is_err()
    );
    let size = serde_json::to_vec(&t).unwrap().len();
    assert!(
        size <= SMALL
            && Link::LoRa.charge(size) + Link::LoRa.charge(176) <= Link::LoRa.allowance().0
    );
    let receipt = e.offer(&t, Link::LoRa, NOW, p).unwrap();
    changed = report;
    changed.seq = 2;
    changed.payload["faults"] = json!(["steering"]);
    e.record(&changed).unwrap();
    assert_eq!(e.offer(&t, Link::Dock, NOW, p).unwrap(), receipt);
    let next = command(2, 2, "steer", json!({"rudder_rad":0.3}));
    assert!(e.offer(&next, Link::Dock, NOW, p).is_err());
    assert_eq!(e.status_at(NOW).unwrap()["last_command"]["task_id"], 1);
}

#[test]
fn sparse_pose_preserves_unknown_heave_and_lights_without_affecting_legacy_records() {
    let mut e = motion();
    e.validate_pose().unwrap();
    let q = &mut e.payload["pose"];
    q["h"] = Value::Null;
    q["hms"] = json!(0);
    q.as_object_mut().unwrap().remove("l");
    e.validate_pose().unwrap();
    for state in [true, false] {
        e.payload["pose"]["l"] = json!(state);
        e.validate_pose().unwrap();
    }
    for field in ["w", "r", "p"] {
        e.payload["pose"][field] = Value::Null;
        e.validate_pose().unwrap();
    }
    e.payload["position_valid"] = json!(false);
    e.validate_pose().unwrap();
    event(2, "status").validate_pose().unwrap();
    e.kind = "science".to_owned();
    e.payload["pose"] = json!("different research instrument");
    e.validate_pose().unwrap();
}

#[test]
fn malformed_pose_is_rejected_before_journaling_or_acknowledgement() {
    let mut edge = edge();
    for (key, value) in [
        ("v", json!(2)),
        ("ms", json!(6151)),
        ("nav", json!(6151)),
        ("nav", json!(5849)),
        ("hms", json!(5999)),
        ("hms", json!(6151)),
        ("h", json!(0.2)),
        ("p", json!(1572)),
        ("w", json!(3151)),
        ("r", json!(-1001)),
        ("l", json!(1)),
        ("truth", json!(0)),
    ] {
        let mut e = motion();
        e.payload["pose"][key] = value;
        assert!(edge.record(&e).is_err(), "{key}");
    }
    let mut bad = motion();
    bad.payload["position_valid"] = json!(false);
    assert!(edge.record(&bad).is_err());
    assert!(edge.batch(Link::Lte, 1).unwrap().is_empty());
    assert!(edge.record(&motion()).unwrap());
}

#[test]
fn radio_retries_preserve_exact_pose_and_never_truncate_a_large_status() {
    let mut edge = edge();
    let mut e = motion();
    e.payload["padding"] = json!("");
    let n = serde_json::to_vec(&e).unwrap().len();
    e.payload["padding"] = json!("x".repeat(SMALL - n));
    assert_eq!(serde_json::to_vec(&e).unwrap().len(), SMALL);
    edge.record(&e).unwrap();
    let mut larger = e.clone();
    larger.seq = 2;
    larger.payload["padding"] = json!("x".repeat(SMALL - n + 1));
    edge.record(&larger).unwrap();
    let budget = Link::LoRa.charge(SMALL);
    assert!(budget + Link::LoRa.charge(32) <= Link::LoRa.allowance().0);
    assert!(
        edge.batch_limited(Link::LoRa, 2, budget - 1)
            .unwrap()
            .is_empty()
    );
    assert!(edge.batch(Link::Offline, 2).unwrap().is_empty());
    assert_eq!(
        edge.batch_limited(Link::LoRa, 2, budget).unwrap(),
        [e.clone()]
    );
    assert!(!edge.record(&e).unwrap());
    assert_eq!(edge.batch(Link::Lte, 2).unwrap(), [larger, e]);
}

#[test]
fn sustained_radio_status_preserves_the_turn_for_history() {
    let mut e = edge();
    let wire = Link::LoRa.charge(SMALL);
    let send = |e: &mut Edge, n, k| {
        let mut r = event(n, k);
        r.payload["data"] = json!("X".repeat(650));
        e.record(&r).unwrap();
        r
    };
    let take = |e: &Edge| {
        let b = e.batch_limited(Link::LoRa, 100, wire).unwrap();
        assert_eq!(b.len(), 1);
        b[0].clone()
    };
    let science = send(&mut e, 1, "science");
    for seq in (2..28).step_by(2) {
        let newest = send(&mut e, seq, "status");
        assert_eq!(take(&e), newest);
        // Selection is not delivery. Retry without a receipt before reopening
        // the gap on a continuously updating stream.
        assert_eq!(take(&e), newest);
        e.ack(&newest, 0).unwrap();
        send(&mut e, seq + 1, "status");
        let gap = take(&e);
        assert_eq!(gap.seq, seq - 1);
        if seq == 2 {
            assert_eq!(gap, science);
        }
        e.ack(&gap, seq).unwrap();
        e.ack(&newest, 0).unwrap();
        assert!(!e.record(&gap).unwrap());
    }
    let mut urgent = event(30, "status");
    let a = send(&mut e, 28, "status");
    e.ack(&a, 0).unwrap();
    urgent.payload["emergency"] = json!(true);
    e.record(&urgent).unwrap();
    assert_eq!(take(&e), urgent);
}

#[test]
fn lost_reply_retained_reconnect_gaps_and_gateway_reset() {
    let path = std::env::temp_dir().join(format!(
        "edge-{}-{}.sqlite",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    let open = || Edge::open(&path, V, C, keys()).unwrap();
    let mut e = open();
    let a = event(1, "science");
    let b = event(3, "status");
    assert!(e.record(&a).unwrap());
    assert!(!e.record(&a).unwrap());
    assert!(e.record(&event(1, "status")).is_err());
    e.record(&b).unwrap();
    assert!(e.batch(Link::Offline, 4).unwrap().is_empty());
    assert_eq!(e.batch(Link::LoRa, 1).unwrap(), std::slice::from_ref(&b));
    drop(e);
    let mut e = open();
    assert_eq!(e.batch(Link::Lte, 1).unwrap(), std::slice::from_ref(&b));
    e.ack(&b, 0).unwrap();
    assert!(e.ack(&b, 4).is_err());
    let missing = event(2, "science");
    e.record(&missing).unwrap();
    assert_eq!(e.batch(Link::Dock, 2).unwrap(), [a, missing.clone()]);
    e.ack(&missing, 3).unwrap();
    assert_eq!(e.status().unwrap()["queued"], 0);
    assert_eq!(e.status().unwrap()["retained"], 3);
    assert_eq!(e.replay("vc1", 1, 1, 3).unwrap(), 3);
    assert!(Edge::open(&path, "other", C, keys()).is_err());
    let mut different = keys();
    different.command = public_key(&[55; 32]);
    assert!(Edge::open(&path, V, C, different).is_err());
    drop(e);
    std::fs::remove_file(path).unwrap();
}

#[test]
fn frame_limit_reorder_loss_conflict_and_no_mixed_messages() {
    assert_eq!(Link::choose(false, false, false), Link::Offline);
    assert_eq!(Link::choose(false, false, true), Link::LoRa);
    assert_eq!(Link::choose(false, true, true), Link::Lte);
    assert_eq!(Link::choose(true, true, true), Link::Dock);
    let data = vec![7; SMALL];
    let frames = radio::split(&data).unwrap();
    assert!(radio::split(&[0; SMALL + 1]).is_err());
    assert!(frames.iter().all(|f| f.len() <= radio::FRAME));
    let mut r = radio::Assembly::default();
    for f in frames[1..].iter().rev() {
        assert!(r.push(f).unwrap().is_none());
    }
    assert!(r.push(&frames[1]).unwrap().is_none());
    assert_eq!(r.push(&frames[0]).unwrap(), Some(data));
    assert!(r.push(&frames[0]).is_err());
    let mut r = radio::Assembly::default();
    r.push(&frames[0]).unwrap();
    let mut corrupt = frames[0].clone();
    corrupt[45] ^= 1;
    assert!(r.push(&corrupt).is_err());
    let mut r = radio::Assembly::default();
    r.push(&frames[0]).unwrap();
    assert!(r.push(&radio::split(&[8; SMALL]).unwrap()[1]).is_err());
    let mut e = edge();
    let mut big = event(1, "science");
    big.payload = json!({"raw":"x".repeat(SMALL)});
    e.record(&big).unwrap();
    assert!(e.batch(Link::LoRa, 100).unwrap().is_empty());
    assert_eq!(e.batch(Link::Lte, 100).unwrap(), [big]);
}

#[test]
fn signed_control_requires_role_clock_sequence_and_local_progress() {
    let mut e = edge();
    e.record(&control_status()).unwrap();
    let p = Permit::bench(1);
    let t = command(1, 1, "steer", json!({"rudder_rad":0.52}));
    let mut bad = t.clone();
    bad.signature = String::new();
    assert!(e.offer(&bad, Link::LoRa, NOW, p).is_err());
    sign(&mut bad, &REL).unwrap();
    assert!(e.offer(&bad, Link::LoRa, NOW, p).is_err());
    bad = t.clone();
    bad.metadata["args"] = json!({"rudder_rad":-0.52});
    assert!(e.offer(&bad, Link::Lte, NOW, p).is_err());
    bad = t.clone();
    bad.metadata["authority_epoch"] = json!(2);
    sign(&mut bad, &CMD).unwrap();
    assert!(e.offer(&bad, Link::Lte, NOW, p).is_err());
    assert!(e.offer(&t, Link::LoRa, NOW + 31, p).is_err());
    assert!(e.offer(&t, Link::LoRa, NOW - 1, p).is_err());
    assert!(e.offer(&t, Link::Lte, NOW, Permit::default()).is_err());
    assert!(e.offer(&t, Link::LoRa, NOW + 30, p).is_err());
    let r = e.offer(&t, Link::LoRa, NOW + 29, p).unwrap();
    assert_eq!(r.state, "applied");
    assert!(
        e.offer(&command(2, 1, "abort", json!({})), Link::LoRa, NOW + 29, p)
            .is_err()
    );
    e.helm_fault().unwrap();
    assert_eq!(e.offer(&t, Link::Lte, NOW + 29, p).unwrap(), r);
    assert_eq!(e.status_at(NOW + 29).unwrap()["mode"], "hold");
    assert!(
        e.offer(
            &command(3, 2, "steer", json!({"rudder_rad":0.})),
            Link::Lte,
            NOW + 29,
            p
        )
        .is_err()
    );
    e.offer(&command(4, 2, "abort", json!({})), Link::LoRa, NOW + 29, p)
        .unwrap();
    e.restart(NOW + 29).unwrap();
    let st = e.status_at(NOW + 29).unwrap();
    assert_eq!(st["boot_epoch"], 2);
    assert_eq!(st["aborted"], true);
    assert_eq!(st["helm_fault"], true);
    assert_eq!(st["motion_permitted"], false);
    assert!(
        e.offer(&command(5, 3, "abort", json!({})), Link::Lte, NOW + 29, p)
            .is_err()
    );
}

#[test]
fn stop_preempts_preview_without_replaying_the_interrupted_passage() {
    let mut edge = edge();
    edge.record(&control_status()).unwrap();
    let pilot = Permit::bench(1);
    let stop_only = Permit {
        authority_epoch: 1,
        sole_owner: true,
        ..Permit::default()
    };
    let leg = command(1, 1, "objective", json!({"lat_deg":45.7,"lon_deg":-121.5}));
    let queued = command(2, 2, "mode", json!({"mode":"return"}));
    let hold = command(3, 3, "mode", json!({"mode":"hold"}));
    let resume = command(4, 4, "mode", json!({"mode":"survey"}));
    let abort = command(5, 5, "abort", json!({}));
    let receipt = edge.offer(&leg, Link::Lte, NOW, pilot).unwrap();
    assert_eq!(edge.status_at(NOW).unwrap()["mode"], "objective");
    assert!(hold.supersedes(&queued) && abort.supersedes(&hold));
    assert!(!command(6, 6, "mode", json!({"mode":"hold"})).supersedes(&abort));
    assert!(edge.offer(&hold, Link::Offline, NOW, stop_only).is_err());
    assert!(
        edge.offer(&hold, Link::LoRa, NOW, Permit::default())
            .is_err()
    );
    edge.offer(&hold, Link::LoRa, NOW + 1, stop_only).unwrap();
    assert!(edge.offer(&queued, Link::Lte, NOW + 2, pilot).is_err());
    assert_eq!(
        edge.offer(&leg, Link::Dock, NOW + 2, pilot).unwrap(),
        receipt
    );
    let state = edge.status_at(NOW + 2).unwrap();
    assert_eq!(state["last_command"]["task_id"], hold.id);
    assert_eq!(state["mode"], "hold");
    assert_eq!(state["aborted"], false);
    edge.offer(&resume, Link::Dock, NOW + 3, pilot).unwrap();
    edge.offer(&abort, Link::LoRa, NOW + 4, stop_only).unwrap();
    let late = command(6, 6, "mode", json!({"mode":"hold"}));
    edge.offer(&late, Link::Lte, NOW + 5, stop_only).unwrap();
    assert_eq!(edge.status_at(NOW + 5).unwrap()["aborted"], true);
    let mut g = radio::Gateway::default();
    g.request(NOW, "old", queued.command_priority());
    assert!(g.request(NOW, "cancel", hold.command_priority()) > 0);
    assert!(g.request(NOW, "emergency", abort.command_priority()) > 0);
    assert_eq!(g.request(NOW, "cancel", hold.command_priority()), 0);
}

#[test]
fn shorter_grant_is_exclusive_even_if_first_observed_before_the_deadline() {
    let mut t = command(22, 1, "steer", json!({"rudder_rad":0.19}));
    t.expires_utc = NOW + 25;
    sign(&mut t, &CMD).unwrap();
    for seconds in [24, 25, 26] {
        let mut e = edge();
        e.record(&control_status()).unwrap();
        let p = Permit::bench(1);
        // Prechecking an envelope early must not extend it while the device
        // waits to evaluate it against its current authority and clock.
        t.verify(&keys()).unwrap();
        let reply = e.offer(&t, Link::LoRa, NOW + seconds, p);
        if seconds == 24 {
            let receipt = reply.unwrap();
            assert_eq!(receipt.state, "applied");
            assert_eq!(e.status_at(NOW + 24).unwrap()["mode"], "manual");
            assert_eq!(e.offer(&t, Link::Lte, NOW + 24, p).unwrap(), receipt);
            assert_eq!(e.status_at(NOW + 25).unwrap()["mode"], "hold");
            // The station may receive a duplicate *receipt* after expiry.
            // The original signed *task* still fails the device time gate.
            assert!(e.offer(&t, Link::Lte, NOW + 26, p).is_err());
            e.restart(NOW + 27).unwrap();
            assert!(e.offer(&t, Link::Lte, NOW + 28, p).is_err());
        } else {
            assert!(reply.is_err());
        }
        let state = e.status_at(NOW + 29).unwrap();
        assert_eq!(state["mode"], "hold");
        assert!(state["last_command"].is_null());
    }
}

#[test]
fn ota_recovery_and_activation_are_independent_of_chunk_ack() {
    let d = vec![9; CHUNK + 3];
    let t = version(&d);
    let g = grant(&d);
    let p = Permit::bench(1);
    let mut e = edge();
    assert!(e.offer(&t, Link::LoRa, NOW, p).is_err());
    assert!(e.offer(&g, Link::Lte, NOW, p).is_err());
    e.offer(&t, Link::Lte, NOW, p).unwrap();
    let (a, b) = d.split_at(CHUNK);
    assert!(e.chunk(&t, Link::LoRa, NOW, 0, a, &sha256(a)).is_err());
    assert!(
        e.chunk(&t, Link::Lte, NOW, CHUNK as u64, b, &sha256(b))
            .is_err()
    );
    assert!(e.chunk(&t, Link::Lte, NOW, 0, a, &sha256(b)).is_err());
    e.chunk(&t, Link::Lte, NOW, 0, a, &sha256(a)).unwrap();
    e.restart(NOW).unwrap();
    let p = Permit::bench(2);
    assert_eq!(
        e.offer(&t, Link::Dock, NOW, p).unwrap().next_byte,
        CHUNK as u64
    );
    assert!(
        e.chunk(&t, Link::Dock, NOW, 0, &[8; CHUNK], &sha256(&[8; CHUNK]))
            .is_err()
    );
    assert_eq!(
        e.chunk(&t, Link::Dock, NOW, 0, a, &sha256(a))
            .unwrap()
            .next_byte,
        CHUNK as u64
    );
    assert!(
        e.chunk(&t, Link::Dock, NOW, CHUNK as u64, &[0; 3], &sha256(&[0; 3]))
            .is_err()
    );
    assert_eq!(
        e.chunk(&t, Link::Dock, NOW, CHUNK as u64, b, &sha256(b))
            .unwrap()
            .state,
        "staged"
    );
    assert_eq!(e.status_at(NOW).unwrap()["running"]["version"], 1);
    assert!(e.offer(&g, Link::Dock, NOW, p).is_err());
    let mut grant = g.clone();
    grant.metadata["authority_epoch"] = json!(2);
    sign(&mut grant, &ACT).unwrap();
    assert!(
        e.offer(
            &grant,
            Link::Dock,
            NOW,
            Permit {
                reserve_protected: false,
                ..p
            }
        )
        .is_err()
    );
    assert!(
        e.offer(
            &grant,
            Link::Dock,
            NOW,
            Permit {
                local_recovery_ready: false,
                ..p
            }
        )
        .is_err()
    );
    e.offer(&grant, Link::Dock, NOW, p).unwrap();
    assert_eq!(e.restart(NOW + 1).unwrap().unwrap().state, "rollback");
    assert_eq!(
        e.offer(&grant, Link::Dock, NOW + 1, p).unwrap().state,
        "rollback"
    );
    assert_eq!(e.status_at(NOW + 1).unwrap()["running"]["version"], 1);
}

#[test]
fn interrupted_trial_timeout_wrong_image_and_confirmation() {
    let d = b"synthetic trial image";
    for result in ["healthy", "timeout", "service", "image"] {
        let mut e = edge();
        assert_eq!(install(&mut e, &version(d), d).state, "staged");
        e.offer(&grant(d), Link::Dock, NOW, Permit::bench(1))
            .unwrap();
        match result {
            "healthy" => assert_eq!(e.confirm(NOW + 9, true).unwrap().state, "applied"),
            "timeout" => assert_eq!(
                e.status_at(NOW + 10).unwrap()["last_outcome"]["state"],
                "rollback"
            ),
            "service" => assert_eq!(
                e.confirm_identity(NOW + 1, 10, &sha256(d), true, false)
                    .unwrap()
                    .state,
                "rollback"
            ),
            "image" => assert_eq!(
                e.confirm_identity(NOW + 1, 10, &sha256(b"bad"), true, true)
                    .unwrap()
                    .state,
                "rollback"
            ),
            _ => unreachable!(),
        };
        assert_eq!(
            e.status_at(NOW + 11).unwrap()["running"]["version"],
            if result == "healthy" { 2 } else { 1 }
        );
        assert!(e.confirm(NOW + 12, true).is_err());
    }
}

const MAP: &[u8] = include_bytes!("../../../../evidence/course/hood-lyle/columbia.bd02");
#[test]
fn approved_map_and_local_level_expire_without_navigation_authority() {
    let mut e = edge();
    let p = Permit::bench(1);
    let t = make("map", 20, inspect_bd02(MAP).unwrap(), MAP);
    let mut corrupt = MAP.to_vec();
    corrupt[80] ^= 2;
    assert!(inspect_bd02(&corrupt).is_err());
    assert!(e.offer(&t, Link::LoRa, NOW, p).is_err());
    install(&mut e, &t, MAP);
    assert_eq!(
        e.status_at(1_799_999_999).unwrap()["map"]["eligible"],
        false
    );
    assert_eq!(e.status_at(NOW).unwrap()["map"]["eligible"], true);
    let l = make(
        "level",
        21,
        json!({"base_sha256":t.sha256,"reach_id":20261219,"datum":77,"station":"trial","agency":"USGS","utc_s":NOW-30,"level_mm":900,"conversion_mm":-700,"uncertainty_mm":100}),
        &[],
    );
    for field in ["datum", "base_sha256", "reach_id"] {
        let mut bad = l.clone();
        bad.metadata[field] = if field == "base_sha256" {
            json!(sha256(b"bad"))
        } else {
            json!(56)
        };
        sign(&mut bad, &REL).unwrap();
        assert!(e.offer(&bad, Link::LoRa, NOW, p).is_err());
    }
    e.offer(&l, Link::LoRa, NOW, p).unwrap();
    let mut old = l.clone();
    old.id += 1;
    old.metadata["utc_s"] = json!(NOW - 31);
    sign(&mut old, &REL).unwrap();
    assert!(e.offer(&old, Link::LoRa, NOW, p).is_err());
    assert_eq!(e.simulated_level(NOW).unwrap().unwrap().stage, 0.2);
    assert!(e.simulated_level(NOW + 30).unwrap().is_none());
    assert_eq!(e.status_at(NOW + 30).unwrap()["gauge_qualified"], false);
    assert_eq!(
        e.status_at(1_800_086_400).unwrap()["map"]["eligible"],
        false
    );
}

#[test]
fn approved_local_revision_waits_for_current_reader() {
    // CI sets this for the separate offline preparation and upload exercise.
    // Ordinary cargo test uses the same water with a new trial revision.
    let (fields, bytes) = if let Some(path) = std::env::var_os("BLUE_EDGE_PIN") {
        let pin = Path::new(&path);
        (
            serde_json::from_slice::<Value>(&std::fs::read(pin).unwrap()).unwrap(),
            std::fs::read(pin.with_extension("bd02")).unwrap(),
        )
    } else {
        let mut b = MAP.to_vec();
        b[60..64].copy_from_slice(&2_u32.to_le_bytes());
        let mut fields = inspect_bd02(MAP).unwrap();
        fields["revision"] = json!(2);
        fields["sha256"] = json!(sha256(&b));
        fields["crc32"] = json!(crc32fast::hash(&b));
        (fields, b)
    };
    let proposed = make(
        "map",
        31,
        inspect_candidate(&bytes, &fields).unwrap(),
        &bytes,
    );
    let mut wrong = fields.clone();
    wrong["datum"] = json!(78);
    assert!(inspect_candidate(&bytes, &wrong).is_err());
    let mut e = edge();
    let base = make("map", 30, inspect_bd02(MAP).unwrap(), MAP);
    install(&mut e, &base, MAP);
    e.mount_reader(Some(&base.sha256)).unwrap();
    e.offer(&proposed, Link::Dock, NOW, Permit::default())
        .unwrap();
    let mut last = None;
    for (i, b) in bytes.chunks(CHUNK).enumerate() {
        last = Some(e.chunk(
            &proposed,
            Link::Dock,
            NOW,
            (i * CHUNK) as u64,
            b,
            &sha256(b),
        ));
    }
    assert!(last.unwrap().is_err());
    assert_eq!(e.status_at(NOW).unwrap()["map"]["revision"], 1);
    e.mount_reader(None).unwrap();
    assert_eq!(install(&mut e, &proposed, &bytes).state, "applied");
    assert_eq!(
        e.status_at(NOW).unwrap()["map"]["revision"],
        fields["revision"]
    );
    let mut down = base;
    down.id = 32;
    sign(&mut down, &REL).unwrap();
    assert!(e.offer(&down, Link::Dock, NOW, Permit::default()).is_err());
}

#[test]
fn radio_budgets_include_each_header_and_withhold_incomplete_records() {
    let lora = Link::LoRa;
    assert_eq!(lora.allowance(), (1536, 5));
    assert_eq!(lora.charge(92), 128);
    assert_eq!(lora.charge(93), 165);
    assert_eq!(lora.charge(SMALL), 1456);
    assert_eq!(lora.charge(SMALL + 1), usize::MAX);
    assert_eq!(lora.airtime_ms(92), 216);
    assert!(lora.airtime_ms(93) > lora.airtime_ms(92));
    assert_eq!(Link::Lte.airtime_ms(40_000), 1000);
    assert_eq!(Link::Dock.airtime_ms(262_144), 1000);
    for n in [1, 92, 93, 184, 185, SMALL] {
        let f = radio::split(&vec![3; n]).unwrap();
        assert_eq!(lora.charge(n), f.iter().map(Vec::len).sum::<usize>());
    }
    let mut e = edge();
    let a = event(1, "status");
    let b = event(2, "status");
    e.record(&a).unwrap();
    e.record(&b).unwrap();
    let size = lora.charge(serde_json::to_vec(&b).unwrap().len());
    assert!(e.batch_limited(lora, 100, size - 1).unwrap().is_empty());
    assert_eq!(
        e.batch_limited(lora, 100, size).unwrap(),
        std::slice::from_ref(&b)
    );
    assert_eq!(e.batch_limited(lora, 100, 2 * size).unwrap(), [b, a]);
    let t = command(1, 1, "steer", json!({"rudder_rad":0.52}));
    assert!(e.offer(&t, lora, NOW, Permit::default()).is_err());
    assert!(e.offer(&t, lora, NOW + 31, Permit::bench(1)).is_err());
    let st = e.status_at(NOW + 31).unwrap();
    assert!(st["last_command"].is_null());
    assert_eq!(st["mode"], "hold");
}

#[test]
fn manual_setpoint_expires_on_outage_or_clock_rewind_without_rearming() {
    for lost_at in [NOW + 30, NOW + 31, NOW - 1] {
        let mut e = edge();
        e.record(&control_status()).unwrap();
        let t = command(1, 1, "steer", json!({"rudder_rad":0.37}));
        let receipt = e.offer(&t, Link::LoRa, NOW, Permit::bench(1)).unwrap();
        let active = e.status_at(NOW + 29).unwrap();
        assert_eq!(active["mode"], "manual");
        assert_eq!(active["command_expires_utc"], NOW + 30);
        assert_eq!(e.status_at(lost_at).unwrap()["mode"], "hold");
        assert_eq!(
            e.offer(&t, Link::Lte, NOW + 1, Permit::bench(1)).unwrap(),
            receipt
        );
        assert!(e.status_at(NOW + 1).unwrap()["last_command"].is_null());
    }
}
