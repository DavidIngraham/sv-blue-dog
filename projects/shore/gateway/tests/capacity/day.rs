//! Twenty-four hours without transport followed by one short gateway
//! window and then independent Cat-M fallback. A real file is closed and
//! reopened for every simulated reboot and reconnect. Time is virtual.
use super::*;
use std::{env, fs, path::PathBuf};

const PER_BOOT: u64 = 43_200_000 / PERIOD_MS;
const OFFLINE_S: u64 = 86_400;
const GATEWAY_MS: u64 = 120_000;
const LTE_LIMIT_S: u64 = 1800;

struct History {
    edge: Edge,
    path: PathBuf,
    sample: Event,
    acquired: [u64; 2],
    seen: [BTreeSet<u64>; 2],
    prefix: [u64; 2],
    duplicates: usize,
    next_sample: u64,
    next_poll: u64,
    window: Window,
    latest_ms: Option<u64>,
    last_arrival: u64,
    max_gap: u64,
    max_age: u64,
}

fn open(path: &std::path::Path, e: &Event) -> Edge {
    Edge::open(
        path,
        &e.vessel_id,
        &e.config_id,
        Keys {
            release: public_key(&[1; 32]),
            activation: public_key(&[2; 32]),
            command: public_key(&ROLE),
        },
    )
    .unwrap()
}

impl History {
    fn new(sample: Event) -> Self {
        let path = env::temp_dir().join(format!(
            "blue-day-{}-{}.sqlite",
            std::process::id(),
            sample.vessel_id
        ));
        fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(&path)
            .unwrap();
        let edge = open(&path, &sample);
        let mut h = Self {
            path,
            edge,
            sample,
            acquired: [0; 2],
            seen: Default::default(),
            prefix: [0; 2],
            duplicates: 0,
            next_sample: 0,
            next_poll: 0,
            window: Window::default(),
            latest_ms: None,
            last_arrival: 0,
            max_gap: 0,
            max_age: 0,
        };
        // Two independent monotonically sequenced boot epochs. Intentional
        // repeated identity checks exercise the persisted duplicate guard.
        for boot in 0..2 {
            for _ in 0..PER_BOOT {
                h.capture(boot);
            }
            let last = h.event(boot, h.acquired[boot]);
            drop(h.edge);
            h.edge = open(&h.path, &h.sample);
            if boot == 0 {
                assert!(h.edge.restart(last.utc_s + 8).unwrap().is_none());
            }
            assert!(!h.edge.record(&last).unwrap());
        }
        assert_eq!(h.queued(), 2 * (PER_BOOT + PER_BOOT / 40));
        assert!(h.edge.batch(Link::Offline, 100).unwrap().is_empty());
        h
    }
    fn event(&self, boot: usize, seq: u64) -> Event {
        let mut e = self.sample.clone();
        let block = (seq - 1) / 41;
        let offset = (seq - 1) % 41;
        let elapsed = (boot as u64 * PER_BOOT + block * 40 + offset.min(39)) * PERIOD_MS;
        e.utc_s = START - OFFLINE_S + elapsed / 1000;
        e.epoch += boot as u64;
        e.seq = seq;
        if offset == 40 {
            e.kind = "science".into();
            e.schema = "blue.science.v1".into();
            // Sparse and explicitly unqualified. No publication/credit.
            e.payload =
                json!({"boot_epoch":boot+1,"sample_valid":false,"sensor_id":"capacity-only"});
        } else {
            e.payload["wind_utc"] = json!(e.utc_s);
            e.payload["course_utc"] = json!(e.utc_s);
            e.payload["boot_epoch"] = json!(boot + 1);
            e.payload["path"] = json!(if elapsed < OFFLINE_S * 1000 {
                "Offline"
            } else if elapsed < OFFLINE_S * 1000 + GATEWAY_MS {
                "LoRa"
            } else {
                "LTE"
            });
        }
        e
    }
    fn capture(&mut self, boot: usize) {
        self.acquired[boot] += 1;
        let e = self.event(boot, self.acquired[boot]);
        assert!(self.edge.record(&e).unwrap());
        if (self.acquired[boot] + 1).is_multiple_of(41) {
            self.acquired[boot] += 1;
            let sample = self.event(boot, self.acquired[boot]);
            assert!(self.edge.record(&sample).unwrap());
        }
    }
    fn advance(&mut self, now: u64) {
        while self.next_sample <= now {
            self.capture(1);
            self.next_sample += PERIOD_MS;
        }
    }
    fn receive(&mut self, e: &Event, ms: u64) -> u64 {
        let boot = (e.epoch - self.sample.epoch) as usize;
        assert!(e.seq > 0 && e.seq <= self.acquired[boot]);
        assert_eq!(e, &self.event(boot, e.seq));
        if !self.seen[boot].insert(e.seq) {
            self.duplicates += 1
        }
        while self.seen[boot].contains(&(self.prefix[boot] + 1)) {
            self.prefix[boot] += 1;
        }
        if e.kind == "status" && e.utc_s >= START {
            let acquired = (e.utc_s - START) * 1000;
            if self.latest_ms.is_none_or(|v| acquired > v) {
                self.endpoint(ms);
                self.latest_ms = Some(acquired);
                self.last_arrival = ms;
            }
        }
        self.prefix[boot]
    }
    fn endpoint(&mut self, ms: u64) {
        self.max_gap = self.max_gap.max(ms - self.last_arrival);
        self.max_age = self.max_age.max(ms - self.latest_ms.unwrap_or(0));
    }
    fn queued(&self) -> u64 {
        self.edge.status_at(START).unwrap()["queued"]
            .as_u64()
            .unwrap()
    }
}

#[test]
#[ignore = "full 12-vessel store-and-forward replay, two restarts, 24 h + recovery"]
fn day_without_transport() {
    let mut hulls: Vec<_> = CAPTURE
        .lines()
        .map(|r| History::new(serde_json::from_str(r).unwrap()))
        .collect();
    assert_eq!(hulls.len(), 12);
    let queued_before: u64 = hulls.iter().map(History::queued).sum();
    let mut gate = radio::Gateway::default();
    let mut audit = Window::default();
    let mut now = 0;
    let mut attempts = 0usize;
    let mut lost = 0;
    let mut airtime = 0;
    while now < GATEWAY_MS {
        let h = hulls.iter_mut().min_by_key(|h| h.next_poll).unwrap();
        now = now.max(h.next_poll);
        if now >= GATEWAY_MS {
            break;
        }
        h.next_poll = now + POLL_MS;
        h.advance(now);
        let utc = START + now / 1000;
        let demand = h.edge.demand(utc).unwrap();
        let granted = gate.request(utc, &h.sample.vessel_id, demand);
        if granted > 0 {
            assert_eq!(granted, audit.left(utc))
        }
        let room = granted.min(h.window.left(utc));
        let mut burst = Exchange::default();
        let batch = h
            .edge
            .batch_shared(utc, room.saturating_sub(L.charge(32)))
            .unwrap();
        if let Some(e) = batch.first() {
            let bytes = radio::encoded(e, L).unwrap();
            burst.send(&bytes);
            let event = radio::observed(&bytes, L).unwrap();
            let prefix = h.receive(&event, now + burst.ms);
            burst.send(&serde_json::to_vec(&json!({"ack_seq":prefix})).unwrap());
            attempts += 1;
            if attempts.is_multiple_of(10) {
                lost += 1
            } else {
                h.edge.ack(e, prefix).unwrap()
            }
        }
        h.window.debit(utc, burst.bytes);
        audit.debit(utc, burst.bytes);
        gate.spend(utc, &h.sample.vessel_id, burst.bytes).unwrap();
        assert_eq!(audit.used, gate.used());
        now += burst.ms;
        airtime += burst.ms;
    }
    let lte_start = now.div_ceil(1000);
    for h in &mut hulls {
        h.advance(lte_start * 1000 - 1);
        h.endpoint(lte_start * 1000);
        assert!(h.latest_ms.is_some());
    }
    let lora_gap = hulls.iter().map(|h| h.max_gap).max().unwrap();
    let lora_age = hulls.iter().map(|h| h.max_age).max().unwrap();
    let queued_lora: u64 = hulls.iter().map(History::queued).sum();
    let mut elapsed = 0;
    let mut lte_bytes = 0;
    let mut lost_lte = 0;
    let mut batches = 0usize;
    for second in 0..LTE_LIMIT_S {
        elapsed = second + 1;
        let t = (lte_start + second) * 1000;
        let mut drained = true;
        for h in &mut hulls {
            h.advance(t);
            // Application bytes only. Reserve request framing and return
            // prefix. No implicit perfect link or unbounded burst.
            let batch = h.edge.batch_limited(Link::Lte, 100, 39_800).unwrap();
            if batch.is_empty() {
                continue;
            }
            drained = false;
            let data = serde_json::to_vec(&json!({"events":batch})).unwrap();
            let arrival = t + Link::Lte.airtime_ms(data.len());
            let mut prefix = 0;
            for e in &batch {
                assert_eq!(e.epoch, batch[0].epoch);
                prefix = h.receive(e, arrival);
            }
            let ack = serde_json::to_vec(&json!({"ack_seq":prefix})).unwrap();
            assert!(data.len() + ack.len() <= 40_000);
            lte_bytes += data.len() + ack.len();
            batches += 1;
            if batches.is_multiple_of(20) {
                lost_lte += 1
            } else {
                h.edge.ack(&batch[0], prefix).unwrap()
            }
        }
        if drained {
            break;
        }
    }
    let mut duplicates = 0;
    let mut unique = 0;
    let mut gap = 0;
    let mut age = 0;
    for mut h in hulls {
        h.endpoint((lte_start + elapsed) * 1000);
        gap = gap.max(h.max_gap);
        age = age.max(h.max_age);
        assert_eq!(h.prefix, h.acquired);
        assert_eq!(h.queued(), 0);
        unique += h.prefix.iter().sum::<u64>();
        duplicates += h.duplicates;
        drop(h.edge);
        fs::remove_file(h.path).unwrap();
    }
    assert!(duplicates > 0 && lost_lte > 0 && lost > 0);
    let report = json!({
        "source_sha256":blue_edge::sha256(CAPTURE.replace("\r\n","\n").as_bytes()),
        "vessels":12,"offline_s":OFFLINE_S,"boot_epochs":2,"status_period_ms":PERIOD_MS,
        "science_every_statuses":40,"queued_offline":queued_before,"queued_after_lora":queued_lora,
        "lora_end_ms":now,"lora_wire_bytes":gate.total,"lora_airtime_ms":airtime,"lora_lost_acks":lost,
        "lora_max_interval_ms":lora_gap,"lora_max_acquisition_age_ms":lora_age,
        "lte_start_s":lte_start,"lte_recovery_s":elapsed,"lte_application_bytes":lte_bytes,
        "lte_lost_acks":lost_lte,"lte_bytes_s_per_vessel":40000,"max_interval_ms":gap,"max_age_ms":age,
        "unique_received":unique,"retries_received":duplicates,"pending":0
    });
    println!("{report}");
    if let Some(path) = env::var_os("BLUE_DAY_REPORT") {
        fs::write(path, serde_json::to_string_pretty(&report).unwrap() + "\n").unwrap();
    }
}
