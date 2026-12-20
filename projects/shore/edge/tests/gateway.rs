//! Same application events from the unmodified 12-vessel Light launch.
use blue_edge::{
    Event, Link, SMALL,
    radio::{self, Gateway},
};
use serde_json::json;
const BURST: &str = include_str!("../../../../reviews/sea_trials/rust/loraburst.jsonl");
const LINK: Link = Link::LoRa;
fn burst() -> Vec<Event> {
    BURST
        .lines()
        .map(|l| serde_json::from_str(l).unwrap())
        .collect()
}

#[test]
fn whole_wire_roundtrip_and_independent_accounting() {
    let events = burst();
    assert_eq!(events.len(), 12);
    for e in events {
        let json = serde_json::to_vec(&e).unwrap();
        let bytes = radio::encoded(&e, LINK).unwrap();
        assert!(bytes.starts_with(b"BS1"));
        let frames = radio::split(&bytes).unwrap();
        let mut r = radio::Assembly::default();
        let mut got = None;
        for (i, f) in frames.iter().rev().enumerate() {
            assert!(got.is_none());
            assert!(f.len() <= 128);
            assert_eq!(f[34] as usize, frames.len() - 1 - i);
            got = r.push(f).unwrap();
        }
        let restored = radio::observed(&got.unwrap(), LINK).unwrap();
        assert_eq!(serde_json::to_vec(&restored).unwrap(), json);
        assert_eq!(radio::observed(&json, Link::Lte).unwrap(), e);
        assert_eq!(radio::payload_len(&e, LINK), bytes.len());
        let wire: usize = frames.iter().map(Vec::len).sum();
        assert_eq!(wire, bytes.len() + 36 * bytes.len().div_ceil(92));
        assert_eq!(LINK.charge(bytes.len()), wire);
        assert!(wire < LINK.charge(json.len()));
        println!(
            "{} JSON {}B, BS1 {}B, {} frames {}B + ACK {}B",
            e.vessel_id,
            json.len(),
            bytes.len(),
            frames.len(),
            wire,
            LINK.charge(32)
        );
        for k in 0..bytes.len() {
            assert!(radio::observed(&bytes[..k], LINK).is_err());
        }
        assert!(radio::observed(&bytes, Link::Lte).is_err());
        let mut damage = bytes;
        damage.push(0);
        assert!(radio::observed(&damage, LINK).is_err());
    }
}

#[test]
fn integer_float_null_and_missing_data_are_distinct() {
    let mut e = burst().remove(0);
    for v in [
        json!(null),
        json!(false),
        json!(u64::MAX),
        json!(i64::MIN),
        json!(0),
        json!(0.0),
        json!(-0.0),
        json!(f64::MIN_POSITIVE),
        json!(f64::MAX),
        json!(1.2345678901234567),
        json!([null, true, "arbitrary", "aļü☀"]),
    ] {
        e.payload["trial_s"] = v;
        let bytes = radio::encoded(&e, LINK).unwrap();
        assert!(bytes.starts_with(b"BS1"));
        let copy = radio::observed(&bytes, LINK).unwrap();
        assert_eq!(
            serde_json::to_vec(&copy).unwrap(),
            serde_json::to_vec(&e).unwrap()
        );
    }
    e.payload.as_object_mut().unwrap().remove("pose");
    let copy = radio::observed(&radio::encoded(&e, LINK).unwrap(), LINK).unwrap();
    assert!(copy.payload.get("pose").is_none());
    e.payload["future_field"] = json!(true);
    assert_eq!(
        radio::encoded(&e, LINK).unwrap(),
        serde_json::to_vec(&e).unwrap()
    );
    e.payload["future_field"] = json!("A".repeat(SMALL));
    assert!(radio::encoded(&e, LINK).is_err());
    assert_eq!(radio::payload_len(&e, LINK), usize::MAX);
    assert_eq!(
        radio::observed(&radio::encoded(&e, Link::Lte).unwrap(), Link::Lte).unwrap(),
        e
    );
}

#[test]
fn no_borrowing_from_prior_windows_future_time_or_replayed_turns() {
    let mut g = Gateway::default();
    assert_eq!(g.offer(10, "sc01", true, false), 1536);
    assert!(g.spend(10, "sc02", 1).is_err());
    assert_eq!(g.offer(10, "sc01", true, false), 1536);
    g.spend(10, "sc01", 1000).unwrap();
    assert!(g.spend(10, "sc01", 1).is_err());
    assert_eq!(g.offer(10, "sc02", true, false), 536);
    assert!(g.spend(10, "sc02", 537).is_err());
    assert_eq!(g.offer(11, "sc01", true, false), 0);
    assert_eq!(g.offer(11, "sc03", true, true), 536);
    g.spend(11, "sc03", 536).unwrap();
    let mut g: Gateway = serde_json::from_slice(&serde_json::to_vec(&g).unwrap()).unwrap();
    assert_eq!(g.offer(14, "sc02", true, false), 0);
    assert_eq!(g.offer(15, "sc01", true, false), 0);
    assert_eq!(g.offer(15, "sc02", true, false), 1536);
    g.spend(15, "sc02", 20).unwrap();
    assert_eq!(g.offer(14, "sc01", true, false), 0);
    assert_eq!(g.retry_utc(), 20);
    assert_eq!(g.used(), 20);
    assert_eq!(g.total, 1556);
}

#[test]
fn deadline_promotion_respects_safety_transitions_and_history_identity() {
    use radio::Priority::{Current, Due, History, Idle, Urgent};
    let mut prior = burst().remove(0);
    prior.seq = 3;
    let mut old = prior.clone();
    old.seq = 1;
    let mut latest = prior.clone();
    latest.seq = 4;
    latest.utc_s += 7;
    let now = prior.utc_s + 14;
    assert_eq!(
        radio::compact_first(now, Some(&latest), &old, Some(&prior)),
        (Current, &latest)
    );
    assert_eq!(
        radio::compact_first(now + 1, Some(&latest), &old, Some(&prior)),
        (Due, &latest)
    );
    assert_eq!(
        radio::candidate(now, Some(&latest), &old, Some(&prior), true),
        (History, &old)
    );
    assert_eq!(
        radio::candidate(now, Some(&latest), &latest, Some(&prior), true),
        (Idle, &latest)
    );
    assert_eq!(
        radio::candidate(now + 1, Some(&latest), &old, Some(&prior), true),
        (Due, &latest)
    );
    for field in [
        "emergency",
        "low_energy",
        "recovery",
        "helm_fault",
        "trial_ended",
    ] {
        let mut fault = latest.clone();
        fault.payload[field] = json!(true);
        assert_eq!(
            radio::candidate(now, Some(&fault), &old, Some(&prior), true),
            (Urgent, &fault)
        );
        // An old fault on a late transfer is evidence, not a new alarm.
        fault.seq = 2;
        assert_eq!(
            radio::candidate(now, Some(&fault), &old, Some(&prior), true),
            (History, &old)
        );
    }
    latest.epoch += 1;
    latest.seq = 1;
    assert_eq!(
        radio::candidate(now, Some(&latest), &old, Some(&prior), true),
        (Urgent, &latest)
    );

    let mut g = Gateway::default();
    assert_eq!(g.request(now, "one", History), 1536);
    assert_eq!(g.request(now, "two", Due), 1536);
    assert_eq!(g.request(now, "three", Urgent), 1536);
    assert_eq!(g.request(now, "two", Due), 0);
    // The disappeared priority holder cannot strand the gateway.
    assert_eq!(g.request(now + 5, "two", Due), 1536);
    g.spend(now + 5, "two", 500).unwrap();
    assert_eq!(g.request(now + 5, "one", History), 1036);
}

#[test]
fn a_contact_does_not_refresh_acquisition_or_preempt_an_alarm() {
    use radio::Priority::{Current, History, Urgent};
    let mut prior = burst().remove(0);
    prior.payload["trial_ended"] = json!(true);
    let now = prior.utc_s + 135;
    let mut held = prior.clone();
    held.seq += 1;
    held.payload["heartbeat_utc"] = json!(now);
    assert_eq!(
        radio::compact_first(now, Some(&held), &held, Some(&prior)),
        (Current, &held)
    );
    let restored = radio::observed(&radio::encoded(&held, LINK).unwrap(), LINK).unwrap();
    assert_eq!(restored.utc_s, prior.utc_s);
    prior.payload["heartbeat_utc"] = json!(now);
    assert_eq!(
        radio::compact_first(now, Some(&held), &held, Some(&prior)),
        (History, &held)
    );
    held.payload["recovery"] = json!(true);
    assert_eq!(
        radio::compact_first(now, Some(&held), &held, Some(&prior)),
        (Urgent, &held)
    );
}
