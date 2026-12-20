//! Accounting screen on measured simulator *packet shapes*. It never
//! generates navigation evidence, wind data or scientific credit. Only the
//! acquisition schedule, safety transitions and lost replies are prescribed.
use blue_edge::{Edge, Event, Keys, Link, Permit, Task, public_key, radio, sign};
use serde_json::{Value, json};
use std::collections::BTreeSet;

#[path = "capacity/day.rs"]
mod day;

const CAPTURE: &str = include_str!("../../../../reviews/sea_trials/rust/loraburst.jsonl");
const L: Link = Link::LoRa;
const START: u64 = 1_800_000_300;
const STOP_MS: u64 = 300_000;
const PERIOD_MS: u64 = 7_500;
const POLL_MS: u64 = 1500;
const ROLE: [u8; 32] = [3; 32]; // public, disposable blue-edge test signer

#[derive(Clone, Copy, Debug, PartialEq)]
enum Path {
    SingleRadio,
    SharedJson,
    SharedCompact,
    Deadline,
    Paced,
    Oldest,
}
impl Path {
    fn deadlines(self) -> bool {
        matches!(self, Self::Deadline | Self::Paced | Self::Oldest)
    }
    fn compact(self) -> bool {
        self.deadlines() || self == Self::SharedCompact
    }
}
#[derive(Clone, Copy, Debug, PartialEq)]
enum Profile {
    Routine,
    Emergency,
    Backlog,
    MissingPeer,
}
#[derive(Default)]
struct Window {
    until: u64,
    used: usize,
}
impl Window {
    fn left(&mut self, utc: u64) -> usize {
        if utc >= self.until {
            self.until = utc + 5;
            self.used = 0;
        }
        1536 - self.used
    }
    fn debit(&mut self, utc: u64, n: usize) {
        assert!(n <= self.left(utc));
        self.used += n;
    }
}

// Verify each frame and the time budget independently. No assumed
// compression factor, free downlink, duplicate removal or pooled air slots.
#[derive(Default)]
struct Exchange {
    bytes: usize,
    ms: u64,
}
impl Exchange {
    fn send(&mut self, data: &[u8]) {
        let mut rx = radio::Assembly::default();
        let mut output = None;
        let mut symbols4 = 0;
        for chunk in radio::split(data).unwrap() {
            assert!(chunk.len() <= 128);
            self.bytes += chunk.len();
            let blocks = (8 * chunk.len() + 16).div_ceil(28);
            symbols4 += 49 + 4 * (8 + 5 * blocks);
            output = rx.push(&chunk).unwrap();
        }
        let ms = (symbols4 as u64 * 256).div_ceil(1000);
        assert_eq!(ms, L.airtime_ms(data.len()));
        self.ms += ms;
        assert_eq!(output.as_deref(), Some(data));
    }
}
struct Hull {
    edge: Edge,
    sample: Event,
    next_poll: u64,
    next_sample: u64,
    last_seq: u64,
    last_arrival: u64,
    last_capture: u64,
    confirmed: u64,
    interval: u64,
    age: u64,
    late: u32,
    stale: u32,
    returned: usize,
    archive_min_bytes: usize,
    captured: usize,
    delivered: u32,
    arrivals: BTreeSet<u64>,
    prefix: u64,
    window: Window,
    task: Option<Task>,
    scheduled: bool,
    active: bool,
}
impl Hull {
    fn new(sample: Event, profile: Profile) -> Self {
        let edge = Edge::open(
            ":memory:",
            &sample.vessel_id,
            &sample.config_id,
            Keys {
                release: public_key(&[1; 32]),
                activation: public_key(&[2; 32]),
                command: public_key(&ROLE),
            },
        )
        .unwrap();
        let mut h = Self {
            edge,
            sample,
            next_poll: 0,
            next_sample: 0,
            last_seq: 0,
            last_arrival: 0,
            last_capture: 0,
            confirmed: 0,
            interval: 0,
            age: 0,
            late: 0,
            stale: 0,
            returned: 0,
            archive_min_bytes: 0,
            captured: 0,
            delivered: 0,
            arrivals: BTreeSet::new(),
            prefix: 0,
            window: Window::default(),
            task: None,
            scheduled: false,
            active: false,
        };
        h.sample.seq = 0;
        if profile == Profile::Backlog {
            // Exactly 2 minutes of pre-link history per boat. The one-boat
            // journal test separately exercises a full day without a link.
            for ms in (0..120_000).step_by(PERIOD_MS as usize) {
                h.capture(START + ms / 1000 - 120, false);
            }
        }
        h
    }
    fn capture(&mut self, utc: u64, alarm: bool) {
        let e = &mut self.sample;
        e.utc_s = utc;
        e.seq += 1;
        e.payload["wind_utc"] = json!(utc);
        e.payload["course_utc"] = json!(utc);
        let mut event = e.clone();
        if alarm {
            event.payload["faults"] = json!(["Helm", "Abort"]);
            event.payload["recovery"] = json!(true);
            event.payload["emergency"] = json!(true);
            event.payload["mode"] = json!("Retrieve");
        }
        assert!(self.edge.record(&event).unwrap());
        if utc >= START {
            self.captured += 1;
            // Even a perfectly ordered error-free caller must transmit
            // these exact observations and a return prefix of at least
            // one digit. Exclude the initial backlog from this bound.
            let ack = serde_json::to_vec(&json!({"ack_seq":0})).unwrap();
            self.archive_min_bytes +=
                L.charge(radio::encoded(&event, L).unwrap().len()) + L.charge(ack.len());
        }
    }
    fn schedule(&mut self, now: u64, profile: Profile, index: usize) {
        let alarm = profile == Profile::Emergency && index.is_multiple_of(3);
        while self.next_sample <= now {
            self.capture(
                START + self.next_sample / 1000,
                alarm && (60_000..180_000).contains(&self.next_sample),
            );
            self.next_sample += PERIOD_MS;
        }
        if alarm && !self.scheduled && now >= 60_000 {
            self.scheduled = true;
            let mut task = Task {
                id: 1,
                kind: "command".into(),
                vessel_id: self.sample.vessel_id.clone(),
                issued_utc: START + 60,
                expires_utc: START + 90,
                sha256: String::new(),
                signature: String::new(),
                metadata: json!({"config_id":self.sample.config_id,"authority_epoch":1,"seq":1,
                    "command":"mode","args":{"mode":"hold"}}),
            };
            sign(&mut task, &ROLE).unwrap();
            self.task = Some(task);
        }
    }
    fn endpoint(&mut self, t: u64) {
        let span = t - self.last_arrival;
        self.interval = self.interval.max(span);
        self.age = self.age.max(t - self.last_capture);
        if t - self.last_capture > 120_000 {
            self.stale += 1
        }
        if span > 30_000 {
            self.late += 1
        }
    }
    fn receive(&mut self, e: &Event, t: u64) {
        self.arrivals.insert(e.seq);
        while self.arrivals.contains(&(self.prefix + 1)) {
            self.prefix += 1;
        }
        // A delayed old sample or duplicate never refreshes the vessel.
        if e.seq > self.last_seq && e.utc_s >= START {
            self.endpoint(t);
            self.last_arrival = t;
            self.last_capture = (e.utc_s - START) * 1000;
            self.last_seq = e.seq;
            self.delivered += 1;
        }
    }
}

fn exercise(n: usize, path: Path, profile: Profile, drop_every: usize) -> Value {
    let mut hulls: Vec<_> = CAPTURE
        .lines()
        .take(n)
        .map(|line| Hull::new(serde_json::from_str(line).unwrap(), profile))
        .collect();
    let mut gate = radio::Gateway::default();
    let mut audit = Window::default();
    let mut now = 0;
    let mut bytes = 0;
    let mut occupied = 0;
    let mut reports = 0;
    let mut lost = 0;
    let mut command_bytes = 0;
    let mut control_bytes = 0;
    let mut downlink = 0;
    let mut stale_commands = 0;
    while now < STOP_MS {
        let (i, h) = hulls
            .iter_mut()
            .enumerate()
            .min_by_key(|(_, h)| h.next_poll)
            .unwrap();
        now = now.max(h.next_poll);
        if now >= STOP_MS {
            break;
        }
        h.next_poll = now + POLL_MS;
        h.schedule(now, profile, i);
        let peer = profile == Profile::MissingPeer && i == 0;
        if peer && (30_000..165_000).contains(&now) {
            continue;
        }
        let utc = START + now / 1000;
        let remaining = h.window.left(utc);
        let room = if path == Path::SingleRadio {
            remaining
        } else if path.deadlines() {
            let (demand, _) = h.edge.priority_head(utc, path == Path::Paced).unwrap();
            let priority = if h.task.is_some() {
                radio::Priority::Urgent
            } else if path == Path::Oldest && demand == radio::Priority::Due {
                radio::Priority::ByAge(std::cmp::Reverse(h.confirmed))
            } else {
                demand
            };
            let quota = gate.request(utc, &h.sample.vessel_id, priority);
            if quota > 0 {
                assert_eq!(quota, audit.left(utc))
            }
            quota.min(remaining)
        } else {
            let (pending, urgent) = h.edge.gateway_demand().unwrap();
            let quota = gate.offer(
                utc,
                &h.sample.vessel_id,
                pending || h.task.is_some(),
                urgent || h.task.is_some(),
            );
            if quota > 0 {
                assert_eq!(quota, audit.left(utc));
            }
            quota.min(remaining)
        };
        let mut burst = Exchange::default();
        if let Some(t) = h.task.as_ref() {
            let b = serde_json::to_vec(t).unwrap();
            if utc >= t.expires_utc {
                stale_commands += 1;
                h.task = None;
            } else if room >= L.charge(b.len()) + L.charge(176) {
                burst.send(&b);
                command_bytes += burst.bytes;
                downlink += burst.bytes;
                let reply = h.edge.offer(t, L, utc, Permit::bench(1)).unwrap();
                assert_eq!(reply.state, "applied");
                burst.send(&serde_json::to_vec(&reply).unwrap());
                control_bytes += burst.bytes;
                h.active = true;
                h.task = None;
            }
        }
        // Leave room for the small reverse receipt but charge actual bytes.
        let allowance = room.saturating_sub(burst.bytes + L.charge(32));
        let batch = if path.deadlines() {
            h.edge.shared(utc, allowance, path == Path::Paced)
        } else if path == Path::SharedCompact {
            h.edge.batch_compact(1, allowance)
        } else {
            h.edge.batch_limited(L, 1, allowance)
        }
        .unwrap();
        if let Some(e) = batch.first() {
            let raw = if path.compact() {
                radio::encoded(e, L).unwrap()
            } else {
                serde_json::to_vec(e).unwrap()
            };
            burst.send(&raw);
            let event = radio::observed(&raw, L).unwrap();
            assert_eq!(&event, e);
            h.receive(e, now + burst.ms);
            let prior = burst.bytes;
            burst.send(&serde_json::to_vec(&json!({"ack_seq":h.prefix})).unwrap());
            downlink += burst.bytes - prior;
            reports += 1;
            h.returned += 1;
            if (drop_every > 0 && reports % drop_every == 0)
                || (peer && (165_000..250_000).contains(&now) && h.returned.is_multiple_of(2))
            {
                lost += 1
            } else {
                h.edge.ack(e, h.prefix).unwrap();
                let seq = e.seq.max(h.prefix);
                let start = if profile == Profile::Backlog {
                    START - 120
                } else {
                    START
                };
                h.confirmed = h.confirmed.max(start + (seq - 1) * PERIOD_MS / 1000);
            }
        }
        assert!(burst.bytes <= room);
        h.window.debit(utc, burst.bytes);
        if path != Path::SingleRadio {
            gate.spend(utc, &h.sample.vessel_id, burst.bytes).unwrap();
            audit.debit(utc, burst.bytes);
            assert_eq!(audit.used, gate.used());
        }
        bytes += burst.bytes;
        // One half-duplex path across every hull, including lost replies.
        now += burst.ms;
        occupied += burst.ms;
    }
    if path != Path::SingleRadio {
        assert_eq!(gate.total, bytes as u64)
    }
    assert!(occupied <= now);
    let mut pending = 0;
    for (i, h) in hulls.iter_mut().enumerate() {
        // A saturated radio does not suspend the acquisition clock.
        h.schedule(STOP_MS - 1, profile, i);
        h.endpoint(now.min(STOP_MS).max(h.last_arrival));
        pending += h.edge.status_at(START + now / 1000).unwrap()["queued"]
            .as_u64()
            .unwrap();
        assert!(h.delivered > 0);
    }
    let gap = hulls.iter().map(|h| h.interval).max().unwrap();
    let age = hulls.iter().map(|h| h.age).max().unwrap();
    let current: Vec<_> = hulls.iter().map(|h| h.delivered).collect();
    let acquired = hulls.iter().map(|h| h.captured).sum::<usize>();
    let archive = hulls.iter().map(|h| h.archive_min_bytes).sum::<usize>() + control_bytes;
    assert_eq!(acquired, n * (STOP_MS / PERIOD_MS) as usize);
    let working = &hulls[usize::from(profile == Profile::MissingPeer)..];
    let working_gap = working.iter().map(|h| h.interval).max().unwrap();
    let working_age = working.iter().map(|h| h.age).max().unwrap();
    let stale = hulls.iter().map(|h| h.stale).sum::<u32>();
    if profile == Profile::MissingPeer {
        assert!(hulls[0].stale > 0 && lost > 0);
    }
    let late = hulls.iter().map(|h| h.late).sum::<u32>();
    let applied = hulls.iter().filter(|h| h.active).count();
    assert_eq!(
        applied + stale_commands,
        if profile == Profile::Emergency {
            n.div_ceil(3)
        } else {
            0
        }
    );
    println!(
        "{path:?} {n:02} {profile:?} /{drop_every}: max gap {gap}ms, age {age}ms, gaps>30s {late}, queued {pending}, current {current:?}, lost {lost}, held {applied}"
    );
    json!({"profile":format!("{profile:?}"),"link":format!("{path:?}"),"vessels":n,"drop_every_reply":drop_every,
        "max_delivery_interval_ms":gap,"max_acquisition_age_ms":age,"late_intervals":late,"delivered_per_vessel":current,
        "online_max_interval_ms":working_gap,"online_max_age_ms":working_age,"stale_intervals":stale,
        "transmissions":reports,"lost_acks":lost,"applied_holds":applied,"expired_holds":stale_commands,
        "new_acquisitions":acquired,"compact_error_free_min_bytes":archive,"commands_and_receipts":control_bytes,
        "pending":pending,"total_wire_bytes":bytes,"downlink_bytes":downlink,"command_bytes":command_bytes,
        "airtime_ms":occupied,"stop_ms":now})
}

#[test]
#[ignore = "matched 3..12-vessel contention trials, nightly or manual only"]
fn one_half_duplex_gateway_load_and_recovery() {
    let mut rows = Vec::new();
    for path in [
        Path::SingleRadio,
        Path::SharedJson,
        Path::SharedCompact,
        Path::Deadline,
        Path::Paced,
        Path::Oldest,
    ] {
        for n in [3, 6, 7, 8, 9, 12] {
            if (7..=9).contains(&n) && !matches!(path, Path::Deadline | Path::Oldest) {
                continue;
            }
            for profile in [Profile::Routine, Profile::Emergency, Profile::Backlog] {
                for drops in [0, 10] {
                    rows.push(exercise(n, path, profile, drops));
                }
            }
            if path.compact() {
                rows.push(exercise(n, path, Profile::MissingPeer, 0));
            }
        }
    }
    if let Some(path) = std::env::var_os("BLUE_GATEWAY_REPORT") {
        let report = json!({"source_sha256":blue_edge::sha256(CAPTURE.replace("\r\n","\n").as_bytes()),
            "horizon_ms":STOP_MS,"acquisition_period_ms":PERIOD_MS,"poll_period_ms":POLL_MS,
            "shared_bytes_per_window":1536,"window_seconds":5,"ideal_full_windows_bytes":STOP_MS/5000*1536,"rows":rows});
        std::fs::write(path, serde_json::to_string_pretty(&report).unwrap() + "\n").unwrap();
    }
}
