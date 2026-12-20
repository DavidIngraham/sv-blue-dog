//! Durable loopback exercise. Synthetic UTC only. No radio, vessel, lab,
//! controller intervention, supervisor attestation or wall-clock guarantee.
use blue_edge::{Edge, Event, Keys, Link, public_key};
use serde_json::{Value, json};
use std::collections::BTreeMap;
use std::path::Path;

const UTC: u64 = 1_800_000_000;
const DAY: u64 = 24 * 3600;
const CFG: &str = "SC-01-PV2-960";

fn open(path: impl AsRef<Path>) -> Edge {
    Edge::open(
        path,
        "sc01",
        CFG,
        Keys {
            release: public_key(&[1; 32]),
            activation: public_key(&[2; 32]),
            command: public_key(&[3; 32]),
        },
    )
    .unwrap()
}

fn status(epoch: u64, seq: u64, time: u64) -> Event {
    Event {
        vessel_id: "sc01".into(),
        source_id: "vc1".into(),
        config_id: CFG.into(),
        clock_id: "virtual".into(),
        epoch,
        seq,
        utc_s: UTC + time,
        kind: "status".into(),
        schema: "blue.status.v1".into(),
        payload: json!({"boot_epoch":epoch,"datum":"WGS84","lat_deg":45.70,"lon_deg":-121.46,
            "position_valid":true,"faults":[],"mode":"hold","emergency":false,
            "recovery":false,"heading_deg":92.,"heel_deg":1.5,
            "pose":{"v":1,"ms":time*1000,"nav":time*1000,"hms":0,"h":null,"p":1,"w":-2,"r":0}}),
    }
}

fn service(t: u64) -> Value {
    json!({"v":1,"profile":"science","qualified":false,"commissioned_utc":UTC,
        "observed_utc":UTC+t,"elapsed_s":t,"scheduled":8,"accepted":7,
        "longest_miss":1,"unscheduled":1,"remote_s":90,"onsite_s":1500,
        "visit_s":1500,"cost_minor":1200,"currency":"USD","censored":false,
        "due_utc":UTC+t+5,"cause":"calibration"})
}

#[test]
fn service_is_private_sparse_unqualified_and_separate_from_delivery_age() {
    let mut e = status(1, 1, 100);
    e.payload["service"] = service(100);
    e.validate().unwrap();
    for (key, bad) in [
        ("qualified", json!(true)),
        ("v", json!(2)),
        ("profile", json!("platform")),
        ("commissioned_utc", json!(UTC + 101)),
        ("observed_utc", json!(UTC + 101)),
        ("elapsed_s", json!(99)),
        ("due_utc", json!(UTC - 1)),
        ("due_utc", json!(UTC + 99)),
        ("scheduled", json!(6)),
        ("accepted", json!(9)),
        ("longest_miss", json!(2)),
        ("longest_miss", json!(0)),
        ("onsite_s", json!(-1)),
        ("unscheduled", json!(0.1)),
        ("cost_minor", json!(1u64 << 53)),
        ("currency", json!("usd")),
        ("cause", json!("clear")),
        ("private_note", json!("invalid extension")),
    ] {
        let mut x = e.clone();
        x.payload["service"][key] = bad;
        assert!(x.validate().is_err(), "{key}");
    }
    let mut x = e.clone();
    x.kind = "science".into();
    assert!(x.validate().is_err());
    e.config_id.push_str("-BLANK");
    assert!(e.validate().is_err());
    e.payload["service"] = json!({"v":1,"profile":"platform","qualified":false,
        "due_utc":null,"scheduled":null,"accepted":null,"unscheduled":null,"remote_s":87});
    e.validate().unwrap();
    e.payload["service"]["due_utc"] = json!(UTC + 5);
    assert!(e.validate().is_err());
    e.payload["service"] = Value::Null;
    e.validate().unwrap();
}

#[test]
fn all_short_service_sequences_and_no_impossible_ones() {
    let mut e = status(2, 1, 10);
    e.payload["service"] = service(10);
    e.payload["service"]["due_utc"] = json!(UTC + 10);
    for n in 0_u32..=8 {
        let mut feasible = std::collections::BTreeSet::new();
        for bits in 0_u32..(1 << n) {
            let mut longest = 0;
            let mut current = 0;
            for i in 0..n {
                current = if bits & (1 << i) == 0 { current + 1 } else { 0 };
                longest = longest.max(current);
            }
            feasible.insert((bits.count_ones(), longest));
        }
        for accepted in 0..=n {
            for longest in 0..=n {
                let service = &mut e.payload["service"];
                service["scheduled"] = json!(n);
                service["accepted"] = json!(accepted);
                service["longest_miss"] = json!(longest);
                assert_eq!(
                    e.validate().is_ok(),
                    feasible.contains(&(accepted, longest))
                );
            }
        }
    }
}

#[test]
fn a_missing_prefix_or_older_record_cannot_be_confirmed_as_current() {
    let mut edge = open(":memory:");
    let mut ordered = [
        status(1, 1, 3),
        status(1, 2, 2),
        status(1, 3, 4),
        status(1, 4, 5),
    ];
    ordered[0].kind = "science".into();
    ordered[0].schema = "blue.science.v1".into();
    // Transport order, source clock order and acquisition order differ.
    for i in [3, 1, 0] {
        edge.record(&ordered[i]).unwrap();
    }
    assert!(edge.ack(&ordered[3], 4).is_err());
    edge.record(&ordered[2]).unwrap();
    for i in [3, 0, 1, 2] {
        let b = edge.batch(Link::LoRa, 1).unwrap();
        assert_eq!(b[0], ordered[i]);
        edge.ack(&b[0], 0).unwrap();
    }
    assert_eq!(edge.replay("vc1", 1, 1, 4).unwrap(), 4);
    assert_eq!(edge.batch(Link::Dock, 4).unwrap(), ordered);
}

/// Independent contiguous checkpoints at the receiving end. A gap does
/// not erase a later event. Repeated payload identity must be exact.
#[derive(Default)]
struct Destination {
    seen: BTreeMap<(u64, u64), Event>,
    ack: BTreeMap<u64, u64>,
    prior: Option<(u64, u64)>,
    retries: usize,
    current_at: Option<u64>,
    max_interval: u64,
}

impl Destination {
    fn receive(&mut self, e: &Event, time: u64) {
        let k = (e.epoch, e.seq);
        if let Some(old) = self.seen.insert(k, e.clone()) {
            assert_eq!(old, *e);
            self.retries += 1;
        } else if e.utc_s < UTC + DAY {
            assert!(
                self.prior.is_none_or(|last| k > last),
                "history {k:?} after {:?}",
                self.prior
            );
            self.prior = Some(k);
        } else {
            assert!(UTC + time - e.utc_s <= 30);
            let last = self.current_at.replace(time).unwrap_or(DAY);
            self.max_interval = self.max_interval.max(time - last);
        }
        let p = self.ack.entry(e.epoch).or_default();
        while self.seen.contains_key(&(e.epoch, *p + 1)) {
            *p += 1;
        }
    }
}

#[test]
fn twenty_four_hours_offline_then_two_links_with_lost_reply_reboot_and_replay() {
    let path = std::env::temp_dir().join(format!(
        "edge-day-{}-{}.sqlite",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    let mut edge = open(&path);
    let mut originals = BTreeMap::new();
    let (mut epoch, mut seq) = (1, 0);
    let mut snapshot = None;
    for t in (0..DAY).step_by(12) {
        if t == DAY / 2 {
            drop(edge);
            edge = open(&path);
            edge.restart(UTC + t).unwrap();
            assert_eq!(edge.service_snapshot("vc1").unwrap(), snapshot);
            assert_eq!(edge.status_at(UTC + t).unwrap()["mode"], "hold");
            epoch += 1;
            seq = 0;
        }
        seq += 1;
        let mut e = status(epoch, seq, t);
        if t == 3600 {
            e.payload["service"] = service(t);
            snapshot = Some(e.clone());
        }
        assert!(edge.record(&e).unwrap());
        originals.insert((epoch, seq), e);
        if t % 300 == 0 {
            seq += 1;
            let mut s = status(epoch, seq, t);
            s.kind = "science".into();
            s.schema = "blue.science.v1".into();
            s.payload = json!({"window_id":t/300,"sample_valid":false});
            assert!(edge.record(&s).unwrap());
            originals.insert((epoch, seq), s);
        }
        assert!(edge.batch(Link::Offline, 100).unwrap().is_empty());
    }
    let count = originals.len();
    assert_eq!(count, 7488);
    let mut rx = Destination::default();
    let mut airtime = 0;
    let mut peak = 0;
    let mut done = None;
    for t in DAY..DAY + 600 {
        if (t - DAY).is_multiple_of(12) {
            seq += 1;
            let e = status(epoch, seq, t);
            assert!(edge.record(&e).unwrap());
            originals.insert((epoch, seq), e);
        }
        let link = if t < DAY + 120 { Link::LoRa } else { Link::Lte };
        let (budget, seconds) = link.allowance();
        if !(t - DAY).is_multiple_of(seconds) {
            continue;
        }
        let batch = edge
            .batch_limited(link, 100, budget - link.charge(32))
            .unwrap();
        if batch.is_empty() {
            continue;
        }
        assert!(batch.len() <= 100);
        if t == DAY {
            assert_eq!(batch[0].utc_s, UTC + t);
        }
        let mut charge = link.charge(32);
        for event in &batch {
            assert_eq!(event.epoch, batch[0].epoch);
            let n = serde_json::to_vec(&event).unwrap().len();
            charge += link.charge(n);
            if link == Link::LoRa {
                airtime += link.airtime_ms(n);
            }
            rx.receive(event, t);
        }
        assert!(charge <= budget);
        peak = peak.max(batch.len());
        if t == DAY || t == DAY + 135 {
            drop(edge);
            edge = open(&path);
            continue;
        }
        edge.ack(&batch[0], rx.ack[&batch[0].epoch]).unwrap();
        if rx.seen.len() == originals.len() && edge.status_at(UTC + t).unwrap()["queued"] == 0 {
            done = Some(t - DAY);
            break;
        }
    }
    assert_eq!(rx.seen.len(), originals.len());
    for (key, event) in &originals {
        assert_eq!(rx.seen.get(key), Some(event), "{key:?}");
    }
    assert!(rx.retries > 0 && rx.max_interval <= 30);
    let drain = done.expect("journal stalled");
    assert!(DAY + drain - rx.current_at.unwrap() <= 30);
    assert_eq!(edge.service_snapshot("vc1").unwrap(), snapshot);
    assert_eq!(edge.service_snapshot("unknown").unwrap(), None);
    assert_eq!(
        edge.status_at(UTC + DAY + drain).unwrap()["motion_permitted"],
        false
    );
    assert_eq!(
        edge.status_at(UTC + DAY + drain).unwrap()["retained"],
        originals.len()
    );
    eprintln!(
        "24h offline {count} queued, drain {drain}s, {} unique, {} retries, max current interval {}s, peak batch {peak}, LoRa data airtime {airtime}ms",
        rx.seen.len(),
        rx.retries,
        rx.max_interval
    );
    drop(edge);
    std::fs::remove_file(path).unwrap();
}
