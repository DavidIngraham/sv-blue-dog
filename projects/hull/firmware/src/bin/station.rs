//! Pipe-only negative grant fixture for the disposable shore rehearsal.
//! Use public verification material only. No sockets or board capabilities.
//! The script starts and restarts this process inside a new temporary folder.
use blue_edge::{Edge, Event, Keys, Link, Permit, Task};
use blue_vc1_bench::{
    Bench, EXTERNAL_STOP, ROUTE, Trace,
    bridge::{self, CONFIG, VESSEL},
    fixture::{GOAL, ID},
    state::{ERASED, Journal, Slot, Store},
};
use serde_json::{Value, json};
use std::{
    fs::{self, OpenOptions},
    io::{self, BufRead, Write},
    path::PathBuf,
    time::Instant,
};

struct Disk([PathBuf; 2]);
impl Store for Disk {
    fn read(&self, index: usize) -> Option<Slot> {
        fs::read(self.0.get(index)?).ok()?.try_into().ok()
    }
    fn replace(&mut self, index: usize, data: &Slot) -> bool {
        self.0.get(index).is_some_and(|path| {
            OpenOptions::new()
                .write(true)
                .open(path)
                .and_then(|mut f| {
                    f.write_all(data)?;
                    f.sync_data()
                })
                .is_ok()
        })
    }
}
fn inhibited(t: &Trace) {
    assert!(t.requests.is_none());
    assert_ne!(t.faults & ROUTE, 0);
    assert_eq!(t.answer.expires, t.answer.issued);
    assert_eq!(t.answer.mode, blue_sailing::Mode::Retrieve);
}

#[path = "station/objective.rs"]
mod objective;

fn public_keys(q: &Value) -> Keys {
    let key = |name: &str| serde_json::from_value::<[u8; 32]>(q["public"][name].clone()).unwrap();
    Keys {
        command: key("command"),
        activation: key("activation"),
        release: key("release"),
    }
}

struct Device {
    edge: Edge,
    vc1: Bench<Disk>,
    epoch: u64,
    ticks: u64,
    sent: Option<Event>,
}
impl Device {
    fn start(q: &Value, utc: u64) -> Self {
        let keys = public_keys(q);
        let restart = q["op"] == "restart";
        let folder = PathBuf::from("inhibited-sc01");
        let files = Disk([folder.join("one.slot"), folder.join("two.slot")]);
        let db = folder.join("edge.sqlite");
        let journal = if restart {
            assert!(db.is_file());
            Journal::restart(files, ID)
        } else {
            assert_eq!(q["op"], "provision");
            fs::create_dir(&folder).expect("only an empty temporary rehearsal is permitted");
            for path in &files.0 {
                let mut f = OpenOptions::new()
                    .write(true)
                    .create_new(true)
                    .open(path)
                    .unwrap();
                f.write_all(&ERASED).unwrap();
                f.sync_all().unwrap();
            }
            Journal::provision(files, ID)
        }
        .unwrap();
        let mut edge = Edge::open(db, VESSEL, CONFIG, keys).unwrap();
        if restart {
            assert!(edge.restart(utc).unwrap().is_none())
        }
        let epoch = u64::from(journal.state().boot);
        assert_eq!(edge.status_at(utc).unwrap()["boot_epoch"], epoch);
        let mut vc1 = Bench::new(journal, GOAL, blue_sailing::sonic::SPAN960, None);
        let cold = vc1.without_chart(None, || 100);
        inhibited(&cold);
        assert!(edge.record(&bridge::status(&cold, utc).unwrap()).unwrap());
        Self {
            vc1,
            edge,
            epoch,
            ticks: 100,
            sent: None,
        }
    }
    fn handle(&mut self, q: &Value, utc: u64) -> Value {
        match q["op"].as_str().unwrap() {
            "tx" => {
                let batch = self
                    .edge
                    .batch_shared(utc, Link::LoRa.allowance().0 - Link::LoRa.charge(32))
                    .unwrap();
                self.sent = batch.first().cloned();
                json!({"events":batch})
            }
            "ack" => {
                let e = self.sent.take().unwrap();
                self.edge.ack(&e, q["ack_seq"].as_u64().unwrap()).unwrap();
                json!({"ok":true})
            }
            "command" => {
                // A station task alone never grants the other local permits.
                let permit = Permit {
                    authority_epoch: self.epoch,
                    sole_owner: q["owner"] == true,
                    ..Default::default()
                };
                let now = Instant::now();
                let task: Task = serde_json::from_value(q["task"].clone()).unwrap();
                let tick = self.ticks + 100;
                let clock = || tick + u64::try_from(now.elapsed().as_millis()).unwrap();
                match bridge::inhibited_stop(
                    &mut self.vc1,
                    &mut self.edge,
                    &task,
                    Link::LoRa,
                    utc,
                    permit,
                    clock,
                ) {
                    Ok(report) => {
                        let elapsed = now.elapsed();
                        self.ticks = tick;
                        inhibited(&report.trace);
                        assert_ne!(report.trace.faults & EXTERNAL_STOP, 0);
                        assert_eq!(report.trace.stop_receipt, Some(task.id));
                        assert_eq!(report.queued.payload["task_id"], task.id);
                        assert_eq!(report.queued.epoch, self.epoch);
                        json!({"ok":true,"disposition":report.decision,
                            "elapsed_us":elapsed.as_micros(),"enqueue_ms":report.queued_ms-report.received_ms,
                            "epoch":self.epoch,"seq":report.queued.seq})
                    }
                    Err(detail) => {
                        json!({"ok":false,"disposition":{"state":"rejected","detail":detail,"next_byte":0}})
                    }
                }
            }
            _ => panic!("unknown rehearsal operation"),
        }
    }
}
fn main() {
    if std::env::args().nth(1).as_deref() == Some("--chart-trial") {
        objective::run();
        return;
    }
    let mut active: Option<Device> = None;
    for line in io::stdin().lock().lines() {
        let q: Value = serde_json::from_str(&line.unwrap()).unwrap();
        let utc = q["utc"].as_u64().unwrap();
        let result = if let Some(d) = active.as_mut() {
            d.handle(&q, utc)
        } else {
            active = Some(Device::start(&q, utc));
            json!({"ok":true})
        };
        let health = active.as_mut().unwrap().edge.status_at(utc).unwrap();
        assert_eq!(health["motion_permitted"], false);
        println!(
            "{}",
            json!({"result":result,"pending":health["queued"],"boot":health["boot_epoch"],"outputs":false})
        );
    }
}
