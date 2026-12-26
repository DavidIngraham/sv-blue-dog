#![cfg(feature = "host")]
//! Inhibited clock replay only. Integrate a hypothetical accessory load,
//! without a rail, relay, real sensor, route permission or science credit.
use blue_edge::{Edge, Event, Keys, Link, public_key};
use blue_sailing::{Mode, sonic::SPAN960};
use blue_vc1_bench::{
    AUTHORITY, Bench, FLOOD, RESET, Review, Trace,
    bridge::{self, CONFIG, VESSEL},
    fixture::*,
    ps1::POLL_MS,
    state::Journal,
};
use serde_json::{Value, json};

const DAY: u64 = 86_400;
struct Plan {
    gap: u64,
    length: u64,
    warm: u64,
    response: u64,
    settle: u64,
    depth: f64,
    watts: f64,
    days: u64,
    model: Value,
}

fn plan() -> Plan {
    let model: Value = serde_json::from_str(include_str!(
        "../../../../../../studies/steering/duty-inputs.json"
    ))
    .unwrap();
    let p = &model["parts"];
    let duty = &p["inputs"];
    let lab = &p["integratedTrial"];
    let blank = &p["sealedTrial"];
    assert_eq!(model["unmatched_credit"], false);
    assert_eq!(blank["scienceEligible"], false);
    assert_eq!(blank["probeAreaM2"].as_f64(), Some(0.));
    assert_eq!(blank["payloadW"].as_f64(), Some(0.));
    let reserve =
        p["sail"]["usableWh"].as_f64().unwrap() * duty["reserveFractionOfUsable"].as_f64().unwrap();
    assert_eq!(reserve as f32, GOAL.reserve);
    let gap = p["serviceScreen"]["dutyGapHours"].as_f64().unwrap() * 3600.;
    assert_eq!(gap * duty["windowsPerDay"].as_f64().unwrap(), DAY as f64);
    let seconds = |v: &Value| {
        let n = v.as_f64().unwrap();
        assert!(n > 0. && n.fract() == 0.);
        n as u64
    };
    Plan {
        gap: seconds(&json!(gap)),
        length: seconds(&duty["secondsPerWindow"]),
        warm: seconds(&lab["warmupS"]),
        response: seconds(&lab["responseS"]),
        settle: seconds(&p["surveyTrial"]["settleS"]),
        depth: lab["sampleDepthM"].as_f64().unwrap(),
        watts: duty["payloadW"].as_f64().unwrap(),
        days: seconds(&p["serviceTargets"]["targetDays"]),
        model,
    }
}

#[derive(Clone, Copy, PartialEq)]
enum Load {
    Scheduled,
    Continuous,
    Off,
    Blank,
}

// One second of fully observed input. Gaps in observations are explicit,
// separate from a known absence of immersion or a loss of accessory power.
#[derive(Clone, Copy)]
struct Input {
    depth: Option<f64>,
    stable: bool,
    power_good: bool,
    review: Review,
    observation: bool,
}

impl Plan {
    fn nominal(&self, s: u64) -> Input {
        // A fresh positive review is a synthetic input to isolate duty,
        // not a simulation of 14 days of usable energy or safe transit.
        Input {
            depth: Some(self.depth),
            stable: true,
            power_good: true,
            review: review(FIRST + 1000 * s, u32::try_from(s + 1).unwrap()),
            observation: true,
        }
    }
}

// 'complete' means the entire timed slot was available, including warm-up.
// This deliberately conservative continuity diagnostic is not AcceptWindow.
#[derive(Default)]
struct Tape {
    next: u64,
    powered: u64,
    immersed: u64,
    settled: u64,
    available: u64,
    delayed: u64,
    scheduled: u64,
    complete: u64,
    gap: bool,
}

impl Tape {
    /// Integrate the half-open interval [s,s+1) once. Thermal readiness at
    /// its left edge requires all previous warm-up seconds, uninterrupted.
    fn tick(&mut self, p: &Plan, mode: Load, s: u64, i: Input) -> bool {
        assert_eq!(
            s, self.next,
            "no interpolation across gaps or duplicate seconds"
        );
        self.next += 1;
        let offset = s % p.gap;
        let inside = offset < p.length && mode != Load::Blank;
        let admitted = i.review.boot == 1
            && u64::from(i.review.sequence) == s + 1
            && i.review.valid(FIRST + s * 1000, GOAL.reserve);
        let on = admitted
            && i.power_good
            && (mode == Load::Continuous || (mode == Load::Scheduled && inside));
        let wet = on && i.depth.is_some_and(|d| d.is_finite() && d >= p.depth);
        let ready = inside
            && wet
            && i.stable
            && i.observation
            && self.immersed >= p.warm
            && self.settled >= p.settle;
        self.powered += u64::from(on);
        self.available += u64::from(ready);
        // Sensitivity only. Waiting another response time is neither an
        // accuracy tolerance nor a new sample-acceptance rule.
        self.delayed += u64::from(ready && self.immersed >= p.warm + p.response);
        self.immersed = if wet { self.immersed + 1 } else { 0 };
        self.settled = if i.stable { self.settled + 1 } else { 0 };
        if inside {
            if offset == 0 {
                self.gap = false
            }
            self.gap |= !wet || !i.stable || !i.observation;
            if offset + 1 == p.length {
                self.scheduled += 1;
                self.complete += u64::from(!self.gap && ready);
            }
        }
        ready
    }

    /// This synthetic benchmark makes no claim about censoring, successful
    /// deployments or required visits. Only completed scheduled slots count.
    fn service(&self, blank: bool) -> Value {
        let start = UTC;
        json!({"v":1, "profile":if blank {"platform"} else {"science"},
            "qualified":false,"commissioned_utc":start,"observed_utc":start+self.next,
            "elapsed_s":self.next,"scheduled":self.scheduled,"accepted":0,
            "longest_miss":self.scheduled})
    }
    fn stats(&self, p: &Plan, blank: bool) -> Value {
        let service = self.service(blank);
        blue_edge::service::validate(&json!({"service":service}), UTC + self.next).unwrap();
        json!({"powered_s":self.powered,"payload_wh":p.watts*self.powered as f64/3600.,
            "post_warmup_observed_s":self.available,"uninterrupted_slots":self.complete,
            "post_warmup_plus_one_response_s":self.delayed,
            "interrupted_or_missed":self.scheduled-self.complete,"service":service})
    }
}

fn steady(p: &Plan, mode: Load) -> Value {
    let mut tape = Tape::default();
    for s in 0..p.days * DAY {
        tape.tick(p, mode, s, p.nominal(s));
    }
    let slots = p.days * DAY / p.gap;
    let expected = match mode {
        Load::Continuous => DAY * p.days,
        Load::Scheduled => slots * p.length,
        _ => 0,
    };
    assert_eq!(tape.powered, expected);
    assert_eq!(tape.scheduled, if mode == Load::Blank { 0 } else { slots });
    assert_eq!(tape.complete, if expected == 0 { 0 } else { slots });
    let stats = tape.stats(p, mode == Load::Blank);
    if mode == Load::Scheduled {
        assert_eq!(tape.available, slots * (p.length - p.warm.max(p.settle)));
        assert_eq!(
            tape.delayed,
            slots * (p.length - (p.warm + p.response).max(p.settle))
        );
        let control = p.model["lab_wh_day"].as_f64().unwrap() * p.days as f64;
        assert!((stats["payload_wh"].as_f64().unwrap() - control).abs() < 1e-9);
    }
    stats
}

fn interruptions(p: &Plan) -> Value {
    let mut tape = Tape::default();
    let mut ready = Vec::new();
    let mut last = false;
    // Losses start after a valid warm-up. The second slot is missed
    // entirely. The third is a complete retry in a new window.
    let start = p.warm + 3;
    for s in 0..2 * p.gap + p.length {
        let mut i = p.nominal(s);
        if s == start {
            i.depth = Some(p.depth.next_down())
        }
        if s == 2 * start {
            i.power_good = false
        }
        if s == 3 * start {
            i.depth = None
        }
        if s == 4 * start {
            i.observation = false
        }
        if s == 5 * start {
            i.stable = false
        }
        if (p.gap..2 * p.gap).contains(&s) {
            // Exact equality to the full protected budget excludes this
            // window. A later synthetic review admits only a new slot.
            i.review.usable_wh = GOAL.reserve + i.review.next_wh + i.review.return_wh;
            assert!(!i.review.valid(FIRST + s * 1000, GOAL.reserve));
        }
        let r = tape.tick(p, Load::Scheduled, s, i);
        if r && !last {
            ready.push(s)
        }
        last = r;
    }
    let delay = 1 + p.warm;
    assert_eq!(
        ready,
        [
            p.warm,
            start + delay,
            2 * start + delay,
            3 * start + delay,
            4 * start + 1,
            5 * start + 1 + p.settle,
            2 * p.gap + p.warm
        ]
    );
    assert_eq!(
        (tape.scheduled, tape.complete, tape.powered),
        (3, 1, p.length * 2 - 1)
    );
    json!({"ready_since_s":ready,"totals":tape.stats(p,false)})
}

fn edge() -> Edge {
    Edge::open(
        ":memory:",
        VESSEL,
        CONFIG,
        Keys {
            release: public_key(&[1; 32]),
            activation: public_key(&[2; 32]),
            command: public_key(&[3; 32]),
        },
    )
    .unwrap()
}

fn status(t: &Trace, tape: &Tape) -> Event {
    let mut e = bridge::status(t, UTC + tape.next).unwrap();
    e.payload["service"] = tape.service(false);
    e.validate().unwrap();
    e
}

/// A zero shaft witness is deliberately independent of the repeated
/// request. The frozen controller must reject it before five seconds.
fn stalled_witness() -> u64 {
    let mut bench = Bench::new(
        Journal::provision(Memory::default(), ID).unwrap(),
        GOAL,
        SPAN960,
        None,
    );
    let mut axes = axes();
    let mut issued = prime(&mut bench);
    for n in 1..=50 {
        let scene = capture(&mut bench, &mut axes, issued, n);
        let trace = bench.step(scene.inputs(), None, || scene.now);
        if let Some(next) = trace.requests {
            issued = next;
            continue;
        }
        assert_eq!(trace.answer.fault, blue_sailing::Fault::Servo);
        assert_eq!(trace.answer.mode, Mode::Retrieve);
        assert_eq!(trace.start_ms - FIRST, 3600);
        return trace.start_ms - FIRST;
    }
    panic!("missing stall protection")
}

/// Start the VC1 grant replay with a separately preconditioned synthetic
/// accessory. This tests an interruption during sampling. The earlier
/// thermal history is a meter fixture, not a successful controller run.
fn stop(p: &Plan, water: Option<bool>, expired: bool) -> Value {
    let mut bench = Bench::new(
        Journal::provision(Memory::default(), ID).unwrap(),
        GOAL,
        SPAN960,
        None,
    );
    let mut tape = Tape::default();
    let mut axes = axes();
    let mut issued = prime(&mut bench);
    let cut = (p.warm + 1) * 1000;
    while tape.next < p.warm {
        tape.tick(p, Load::Scheduled, tape.next, p.nominal(tape.next));
    }
    let mut n = 0;
    let mut journal = edge();
    let t = loop {
        n += 1;
        let scene = capture(&mut bench, &mut axes, issued, n);
        let elapsed = scene.now - FIRST + 1000 * p.warm;
        let mut input = scene.inputs();
        if elapsed >= cut {
            input.water = water;
            if expired {
                input.review.captured_ms =
                    scene.now - blue_sailing::MAX_AGE[blue_sailing::STATUS] - 1;
            }
        }
        let trace = bench.step(input, None, || scene.now);
        if elapsed >= cut {
            break trace;
        }
        assert_eq!(trace.faults, 0, "unexpected interruption t={elapsed}");
        issued = trace.requests.unwrap();
        assert!(
            issued
                .iter()
                .all(|frame| frame[5] <= 1 && frame[6..8] == [0, 0]),
            "unexpected request flags"
        );
        assert!(journal.record(&status(&trace, &tape)).unwrap());
        if (elapsed + POLL_MS).is_multiple_of(1000) {
            tape.tick(p, Load::Scheduled, tape.next, p.nominal(tape.next));
        }
    };
    let cause = if expired { AUTHORITY } else { FLOOD };
    assert_eq!(t.faults & cause, cause);
    assert_eq!(t.answer.mode, Mode::Retrieve);
    assert!(t.requests.is_none());
    assert_eq!(tape.powered * 1000, cut);
    assert!(tape.available > 0);
    let first = status(&t, &tape);
    assert!(journal.record(&first).unwrap());
    assert!(journal.batch(Link::Offline, 8).unwrap().is_empty());
    let restart = Journal::restart(bench.into_store(), ID).unwrap();
    let old = restart.state();
    assert_eq!(old.boot, 2);
    assert_eq!(old.faults & (RESET | cause), RESET | cause);
    assert_eq!(old.first_loss_boot, 1);
    assert_eq!(old.first_loss_ms, t.start_ms);
    // Keep the original loss. No review survives reboot and no fresh
    // authority is fabricated during the rest of this slot.
    while tape.next < p.length {
        let mut i = p.nominal(tape.next);
        i.review = Review::default();
        tape.tick(p, Load::Scheduled, tape.next, i);
    }
    let mut b = Bench::new(restart, GOAL, SPAN960, None);
    let retry_ms = p.length * 1000 - cut;
    let replay = Scene::new(retry_ms, 1);
    let mut stale = replay.inputs();
    // Leave a confirmed wet detector wet on retry. Reconnect a missing
    // detector as dry to verify that this alone does not clear a latch.
    stale.water = Some(water == Some(true));
    let ret = b.step(stale, None, || retry_ms);
    assert_eq!(ret.answer.mode, Mode::Retrieve);
    assert!(ret.requests.is_none());
    assert_eq!(tape.powered * 1000, cut);
    assert_eq!((tape.scheduled, tape.complete), (1, 0));
    let last = status(&ret, &tape);
    assert!(journal.record(&last).unwrap());
    assert!(!journal.record(&first).unwrap());
    let mut forged = first.clone();
    forged.payload["service"]["qualified"] = json!(true);
    assert!(journal.record(&forged).is_err());
    forged.config_id = p.model["parts"]["sealedTrial"]["identity"]
        .as_str()
        .unwrap()
        .into();
    forged.payload["service"] = tape.service(false);
    assert!(forged.validate().is_err());
    forged.payload["service"] = Tape::default().service(true);
    forged.validate().unwrap();
    let mut delivered = Vec::new();
    // Reverse-path loss before each ACK. The contiguous prefix is scoped
    // to the producer boot. Delayed history must never overwrite boot 2.
    let mut seen = vec![false; n as usize];
    while delivered.len() < n as usize + 1 {
        let batch = journal.batch(Link::Lte, 8).unwrap();
        assert!(!batch.is_empty());
        assert_eq!(journal.batch(Link::Lte, 8).unwrap(), batch);
        for e in &batch {
            let prefix = if e.epoch == first.epoch {
                assert!(!std::mem::replace(&mut seen[e.seq as usize - 1], true));
                seen.iter().take_while(|&&done| done).count() as u64
            } else {
                1
            };
            journal.ack(e, prefix).unwrap();
        }
        delivered.extend(batch);
    }
    assert!(delivered.contains(&first) && delivered.contains(&last));
    assert!(seen.iter().all(|&done| done));
    assert!(journal.batch(Link::Lte, 8).unwrap().is_empty());
    assert_eq!(
        journal.service_snapshot(&first.source_id).unwrap().as_ref(),
        Some(&last)
    );
    json!({"main_bay_water":water,"expired_review":expired,"start_boot_ms":FIRST,"preconditioned_s":p.warm,
        "retained_loss_boot":old.first_loss_boot,"retained_loss_ms":old.first_loss_ms,
        "faults":first.payload["faults"],"retry_faults":last.payload["faults"],
        "retrieve_boot_ms":t.start_ms,"retry_boot":ret.state.boot,"retry_inhibited":ret.requests.is_none(),
        "offline_unique":delivered.len(),"totals":tape.stats(p,false)})
}

#[test]
fn fixed_duty_and_observation_gaps() {
    let p = plan();
    let report = json!({"runtime":p.model["runtime"],"hardware_measured":false,"output":false,
        "stationary_witness_trip_ms":stalled_witness(),
        "science_id":CONFIG,"blank_id":p.model["parts"]["sealedTrial"]["identity"],
        "scheduled":steady(&p,Load::Scheduled),"continuous":steady(&p,Load::Continuous),
        "off":steady(&p,Load::Off),"blank":steady(&p,Load::Blank),
        "interruptions":interruptions(&p),"stops":[stop(&p,Some(true),false),
            stop(&p,None,false),stop(&p,Some(false),true)]});
    println!("VC1 inhibited payload {}", report);
    if let Some(path) = std::env::var_os("BLUE_DUTY_REPORT") {
        std::fs::write(path, serde_json::to_vec_pretty(&report).unwrap()).unwrap();
    }
}
