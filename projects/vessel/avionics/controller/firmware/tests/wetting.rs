//! Dry W1F1 diagnostic compatibility with the frozen simulated W1G trace.
//! Validate timings and status bytes, never synthesize ADC evidence. The
//! SC-01 scenario and the stationary, inhibited firmware rig are distinct.
#![cfg(feature = "host")]

use blue_sailing::{MAX_AGE, Mode, WIND, sonic};
use blue_vc1_bench::{
    AIR, Bench, POWER,
    fixture::{FIRST, GOAL, ID, Memory, axes, bank, capture, prime, wind},
    sensors::{ClockMap, Report, Wind, WindRx},
    state::Journal,
};
use blue_wind::{DISAGREE, Observation, wire};
use serde_json::{Value, json};
use std::path::Path;

#[path = "../../../../../simulation/src/river/head_schedule.rs"]
mod schedule;

const FIRST_SHOT: u64 = (wire::FIRST_SLOT_US + wire::SETTLE_US) as u64;
const SHIFT: u64 = (1_u64 << 32).div_ceil(1000); // Cross the W1 timer wrap.

fn saved(name: &str) -> Value {
    let path = Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../../../../studies/steering")
        .join(name);
    serde_json::from_slice(&std::fs::read(path).unwrap()).unwrap()
}

fn command(code: u8) -> wire::Command {
    let mut reader = wire::Parser::default();
    assert!(reader.push(0xa5, 0).is_none());
    assert!(reader.push(code, 87).is_none());
    let c = reader.push(!code, 174).unwrap();
    assert_eq!(c.evaluation(), 2);
    c
}

fn arrival(bytes: &[u8], cmd: u8, serial: u32, captured: u64, received: u64) -> Wind<'_> {
    let mapped_us = captured * 1000 - 4000;
    Wind {
        requested: cmd,
        serial,
        calibrated: true,
        report: Report {
            bytes,
            received_ms: received,
            clock: ClockMap {
                vc_boot: 1,
                node_boot: 1,
                raw: mapped_us as u32,
                aligned_us: mapped_us,
                valid: true,
            },
        },
    }
}

/// Construct the most permissive hypothetical diagnostic (head asserts
/// success). Real DSP may withhold or refit the paths. Even this candidate
/// must pass both checksums and the unmodified receiver's path limits.
fn diagnostic(p: &Value, cmd: u8, serial: u32, capture_ms: u64) -> [u8; wire::EDGE_BYTES] {
    let v: [f32; 4] = core::array::from_fn(|i| p["path_mps"][i].as_f64().unwrap() as f32);
    let [a, b, c, d] = v;
    let obs = Observation {
        x: (a + b) * 0.5,
        y: (c + d) * 0.5,
        ..Default::default()
    };
    // The two diagnostic header components are path averages. The
    // simulator's wind_local_mps is the rotated head-plane vector.
    for (i, y) in [obs.x + obs.y, obs.y - obs.x].into_iter().enumerate() {
        assert!(
            (y * core::f32::consts::FRAC_1_SQRT_2
                - p["wind_local_mps"][i].as_f64().unwrap() as f32)
                .abs()
                < 1e-5
        );
    }
    let t = (capture_ms * 1000 - FIRST_SHOT) as u32;
    let mut bytes = [0; wire::EDGE_BYTES];
    bytes[..32].copy_from_slice(&wire::header(
        command(cmd),
        serial,
        t,
        &obs,
        wire::MAX_CYCLES,
    ));
    let spread = p["spread_us"].as_f64().unwrap();
    let peak = p["peak_us"].as_f64().unwrap();
    let delay = p["delay_us"].as_array().unwrap();
    assert_eq!(delay.len(), 8);
    let mut lo = f64::INFINITY;
    let mut hi = f64::NEG_INFINITY;
    let mut maximum = 0_f64;
    for pair in delay.as_chunks::<2>().0 {
        let f = pair[0].as_f64().unwrap();
        let r = pair[1].as_f64().unwrap();
        lo = lo.min(f + r);
        hi = hi.max(f + r);
        maximum = maximum.max(f.abs()).max(r.abs());
    }
    assert!((hi - lo - spread).abs() < 1e-6 && (maximum - peak).abs() < 1e-6);
    for (dst, x) in bytes[32..56].as_chunks_mut::<4>().0.iter_mut().zip([
        a,
        b,
        c,
        d,
        spread as f32,
        peak as f32,
    ]) {
        dst.copy_from_slice(&x.to_le_bytes());
    }
    let sum = wire::checksum(&bytes[32..56]);
    bytes[56..].copy_from_slice(&sum.to_le_bytes());
    bytes
}

fn rolling_ok(t: &[u64]) -> bool {
    // Independent check of observations in (t-1000,t]. Failed attempts
    // and controller restarts never restore spent slots.
    t.windows(2).all(|pair| {
        pair[1]
            .checked_sub(pair[0])
            .is_some_and(|dt| dt >= schedule::MIN_GAP_MS)
    }) && t
        .windows(schedule::ATTEMPTS + 1)
        .all(|run| run[schedule::ATTEMPTS] - run[0] >= schedule::WINDOW_MS)
}

#[test]
fn diagnostic_reply_never_promotes_a_rejected_combined_vector() {
    use blue_wind::{AMBIGUOUS, BAD_FRAME, CLIPPED, DIAGNOSTIC, RANGE, SHAPE, WEAK};
    for (combined, diagnostic) in [(2, 7), (18, 23)] {
        let measure = command(combined);
        let exchange = command(diagnostic);
        assert_eq!(measure.measurement(), exchange.measurement());
        assert_eq!(measure.swapped(), exchange.swapped());
        let start = (SHIFT * 1000 - FIRST_SHOT) as u32;
        let good = wind(3, start, diagnostic);
        assert!(wire::decode_edges(&good).is_some());
        let mut bytes = good;
        let now = SHIFT + schedule::NOMINAL_MS;
        for status in [
            BAD_FRAME, CLIPPED, WEAK, SHAPE, AMBIGUOUS, DISAGREE, RANGE, DIAGNOSTIC,
        ] {
            let rejected = Observation {
                status,
                x: 8.,
                y: -1.,
                ..Default::default()
            };
            for op in [measure, exchange] {
                let hdr = wire::header(op, 3, start, &rejected, wire::MAX_CYCLES);
                assert_eq!(&hdr[16..24], &[0; 8]);
                assert!(wire::decode_edges(&hdr).is_none());
                // A previous success's payload concatenated after a 32-byte
                // rejection must still fail even when both CRCs match.
                bytes[..32].copy_from_slice(&hdr);
                let input = arrival(&bytes, diagnostic, 3, SHIFT, now);
                assert!(WindRx::default().decode(input, 1, now).is_none());
            }
        }
        let observed = arrival(&good, diagnostic, 3, SHIFT, now);
        assert!(
            WindRx::default()
                .decode(
                    Wind {
                        calibrated: false,
                        ..observed
                    },
                    1,
                    now
                )
                .is_none()
        );
        let mut receiver = WindRx::default();
        assert!(receiver.decode(observed, 1, now).is_some());
        let t = SHIFT + schedule::MIN_GAP_MS;
        let another = wind(4, (t * 1000 - FIRST_SHOT) as u32, diagnostic);
        let mut advanced = arrival(&another, diagnostic, 4, t, t + schedule::NOMINAL_MS);
        advanced.report.clock.node_boot = 2;
        assert!(
            receiver
                .decode(advanced, 1, advanced.report.received_ms)
                .is_none()
        );
    }
}

#[test]
fn diagnostic_time_and_physical_budget_are_distinct() {
    let record = saved("head-fit.json");
    let t = &record["timing"];
    assert_eq!(record["physical"], false);
    for (name, expected) in [
        ("replyBytes", wire::EDGE_BYTES as u64),
        ("requestBytes", 3),
        ("activeLimit", schedule::ATTEMPTS as u64),
        ("budgetIntervalMs", schedule::WINDOW_MS),
        ("minGapMs", schedule::MIN_GAP_MS),
        ("deliveryMs", schedule::NOMINAL_MS),
        ("slowDeliveryMs", schedule::SLOW_MS),
        ("missedDeliveryMs", schedule::LATE_MS),
        ("triggerAgeMs", schedule::TRIGGER_MS),
    ] {
        assert_eq!(t[name], expected);
    }
    assert_eq!(t["measuredWakeAvailable"], false);
    assert_eq!(t["measuredIdleAvailable"], false);
    let j = t["attemptJ"].as_f64().unwrap();
    assert!((schedule::REPLY_J - j).abs() < 1e-12);
    let watts = t["plannedIdleW"].as_f64().unwrap()
        + j * schedule::ATTEMPTS as f64 * 1000. / schedule::WINDOW_MS as f64;
    assert!(
        (watts - t["planW"].as_f64().unwrap()).abs() < 1e-12
            && watts < t["allocationW"].as_f64().unwrap()
    );
    let lead = wire::earliest_edge_us(wire::MAX_CYCLES).unwrap();
    let wire_s =
        (lead as f64 + 30. * f64::from(wire::UART_DIVISOR) / f64::from(wire::CLOCK_MHZ)) * 1e-6;
    assert!(wire_s + t["planningWakeS"].as_f64().unwrap() <= t["wallS"].as_f64().unwrap());
    assert!(wire::earliest_edge_us(wire::MAX_CYCLES + 1).is_none());
    assert!(rolling_ok(&[0, 200, 400, 1000]));
    assert!(!rolling_ok(&[0, 199, 400]));
    assert!(!rolling_ok(&[0, 200, 400, 999]));
    assert!(!rolling_ok(&[0, 200, 400, 0]));

    let first_valid = (u64::from(lead) - FIRST_SHOT).div_ceil(1000);
    let mut bytes = wind(9, (SHIFT * 1000 - FIRST_SHOT) as u32, 23);
    bytes[24..28].copy_from_slice(&wire::MAX_CYCLES.to_le_bytes());
    let crc = wire::checksum(&bytes[..28]);
    bytes[28..32].copy_from_slice(&crc.to_le_bytes());
    for elapsed in [
        first_valid - 1,
        first_valid,
        schedule::NOMINAL_MS,
        schedule::SLOW_MS,
        MAX_AGE[WIND],
        MAX_AGE[WIND] + 1,
        schedule::LATE_MS,
    ] {
        let now = SHIFT + elapsed;
        let obs = arrival(&bytes, 23, 9, SHIFT, now);
        let mut rx = WindRx::default();
        let frame = rx.decode(obs, 1, now);
        assert_eq!(
            frame.map(|p| p.capture),
            (first_valid..=MAX_AGE[WIND])
                .contains(&elapsed)
                .then_some(SHIFT)
        );
        assert!(rx.decode(obs, 1, now + 1).is_none());
        assert!(rx.decode(obs, 2, now + 1).is_none());
    }
}

#[derive(Copy, Clone, Debug, PartialEq)]
enum FaultCase {
    Absent,
    Rejected,
    Corrupt,
    Repeated,
    Power,
}

/// One dry control series. Slot zero is a *separate* previously accepted
/// calibration fixture at t=7.05 s. Rebase VC1 clocks without relabelling
/// steering, motion, wave state or exposure as observations of this rig.
fn dry(case: &Value, fault: FaultCase) -> Value {
    const START: u64 = 7100;
    const GOOD: u64 = 7400;
    const LOST: u64 = 7800;
    let row = |ms: u64| &case["timeline"][ms as usize / 100]["packet"];
    let mut bench = Bench::new(
        Journal::provision(Memory::default(), ID).unwrap(),
        GOAL,
        sonic::SPAN960,
        None,
    );
    let mut sensors = axes();
    let mut request = prime(&mut bench);
    let rebased = |ms: u64| FIRST + ms - START;
    let good = diagnostic(row(GOOD), 7, 2, rebased(GOOD));
    let mut damaged = good;
    damaged[35] ^= 1;
    let error = Observation {
        status: DISAGREE,
        ..Default::default()
    };
    let header = wire::header(
        command(7),
        3,
        (rebased(LOST) * 1000 - FIRST_SHOT) as u32,
        &error,
        wire::MAX_CYCLES,
    );
    assert_eq!(header[12], DISAGREE as u8);
    assert!(row(LOST)["spread_us"].as_f64().unwrap() > 0.28);
    assert!(wire::decode_edges(&header).is_none());
    let mut last_good = None;
    let mut last_request = None;
    for n in 1..=17 {
        let scene = capture(&mut bench, &mut sensors, request, n);
        let now = scene.now;
        let ms = now - FIRST + START;
        let mut input = scene.inputs();
        if n != 1 {
            input.air = if ms == GOOD + schedule::NOMINAL_MS {
                Some(arrival(&good, 7, 2, rebased(GOOD), now))
            } else if ms == LOST + schedule::NOMINAL_MS {
                match fault {
                    FaultCase::Absent => None,
                    FaultCase::Rejected => Some(arrival(&header, 7, 3, rebased(LOST), now)),
                    FaultCase::Corrupt => Some(arrival(&damaged, 7, 2, rebased(GOOD), now)),
                    FaultCase::Repeated => Some(arrival(&good, 7, 2, rebased(GOOD), now)),
                    FaultCase::Power => {
                        input.challenge =
                            bench.request_power(now, bank(now - blue_vc1_bench::ps1::MAX_AGE_MS));
                        None
                    }
                }
            } else {
                None
            };
        }
        let t = bench.step(input, None, || now);
        if let Some(next) = t.requests {
            assert_eq!(t.faults, 0);
            let accepted = t.wind.unwrap().ms + START - FIRST;
            if ms >= GOOD + schedule::NOMINAL_MS {
                assert_eq!(accepted, GOOD);
            }
            last_good = Some(accepted);
            last_request = Some(ms);
            request = next;
            continue;
        }
        assert_eq!(last_good, Some(GOOD), "{fault:?} {ms} {t:?}");
        let stop = match fault {
            FaultCase::Absent => GOOD + MAX_AGE[WIND] + 100,
            _ => LOST + schedule::NOMINAL_MS,
        };
        assert_eq!(ms, stop, "{fault:?} {t:?}");
        assert_eq!(last_request, Some(ms - 100));
        let expected = if fault == FaultCase::Power {
            POWER
        } else {
            AIR
        };
        assert_ne!(t.faults & expected, 0);
        assert_eq!(t.answer.mode, Mode::Retrieve);
        assert!(!t.answer.enabled(now, t.state.boot));
        assert_eq!(t.state.first_loss_ms, now);
        let restored = Journal::restart(bench.into_store(), ID).unwrap();
        let marker = restored.state();
        assert_eq!((marker.first_loss_boot, marker.first_loss_ms), (1, now));
        let mut after = Bench::new(restored, GOAL, sonic::SPAN960, None);
        assert!(after.probe(FIRST).is_none());
        let retried = after.without_chart(None, || FIRST);
        assert!(retried.requests.is_none());
        assert_ne!(retried.faults & expected, 0);
        return json!({"fault":format!("{fault:?}"),"accepted_ms":last_good,
            "last_dry_request_ms":last_request,"retrieve_ms":ms,"sticky_boot":marker.boot,
            "motion":false});
    }
    panic!("missing inhibition after loss: {fault:?}")
}

/// Evaluate only the supplied capture sequence. Do not reschedule attempts,
/// rerun the boat or infer what the analog head would have returned.
fn compare(trial: &Value) -> Value {
    let timeline = trial["timeline"].as_array().unwrap();
    let mut receivers = [WindRx::default(), WindRx::default()];
    let mut times = vec![];
    let mut disagreement = vec![];
    let mut charged = 0.;
    let mut hardware = 0;
    let mut wire_eligible = 0;
    let mut solutions = 0;
    let mut shared = 0;
    let mut pending = 0;
    let mut missed = 0;
    let mut longest = 0;
    let mut first_missed = None;
    let mut wire_return = None;
    let mut last_shared = None;
    let mut first_fresh_loss = None;
    let mut first_recovery = None;
    let mut first_shared_loss = None;
    let mut first_shared_recovery = None;
    let mut ever_fresh = false;
    let mut shared_update = None;
    for (index, row) in timeline.iter().enumerate() {
        let ms = row["ms"].as_u64().unwrap();
        assert_eq!(ms, index as u64 * 100);
        if let Some(when) = shared_update.take() {
            assert_eq!(when + schedule::NOMINAL_MS, ms);
            last_shared = Some(when);
        }
        let fresh = row["fresh"].as_bool().unwrap();
        if !fresh && ever_fresh {
            first_fresh_loss.get_or_insert(ms);
        } else if fresh && first_fresh_loss.is_some() {
            first_recovery.get_or_insert(ms);
        }
        ever_fresh |= fresh;
        if let Some(old) = last_shared {
            if ms - old > MAX_AGE[WIND] {
                first_shared_loss.get_or_insert(ms);
            } else if first_shared_loss.is_some() {
                first_shared_recovery.get_or_insert(ms);
            }
        }
        if !row["query"].as_bool().unwrap() {
            assert_eq!(row["attempts"], times.len());
            continue;
        }
        assert_eq!(ms % schedule::MIN_GAP_MS, 0);
        times.push(ms);
        assert_eq!(row["attempts"], times.len());
        charged += schedule::REPLY_J;
        let p = &row["packet"];
        let valid = p["wind_valid"].as_bool().unwrap();
        let serial = times.len() as u32;
        let outcome = [7, 23]
            .into_iter()
            .zip(&mut receivers)
            .map(|(cmd, rx)| {
                let at = SHIFT + ms;
                let now = at + schedule::NOMINAL_MS;
                let bytes = diagnostic(p, cmd, serial, at);
                let possible = wire::decode_edges(&bytes).is_some();
                if valid {
                    let decoded = rx.decode(arrival(&bytes, cmd, serial, at, now), 1, now);
                    assert_eq!(
                        decoded.map(|packet| (packet.capture, packet.received)),
                        possible.then_some((at, now))
                    );
                }
                valid && possible
            })
            .collect::<Vec<_>>();
        assert_eq!(outcome[0], outcome[1]);
        let wire = outcome[0];
        hardware += u32::from(valid);
        wire_eligible += u32::from(wire);
        if wire {
            if first_missed.is_some() {
                wire_return.get_or_insert(ms);
            }
            missed = 0;
        } else {
            missed += 1;
            longest = longest.max(missed);
            first_missed.get_or_insert(ms);
        }
        let later = timeline.get(index + 1);
        pending += u32::from(later.is_none() && valid);
        let solved = later.is_some_and(|frame| frame["acceptedMs"].as_u64() == Some(ms));
        if solved {
            assert!(valid);
            solutions += 1;
            if wire {
                shared += 1;
                shared_update = Some(ms);
            }
        }
        if valid && !wire {
            let v = &p["path_mps"];
            let gap = |i: usize| (v[i].as_f64().unwrap() - v[i + 1].as_f64().unwrap()).abs();
            assert!(gap(0).max(gap(2)) > 0.4);
            disagreement.push(json!({"capture_ms":ms,"gap_mps":gap(0).max(gap(2)),
                "spread_us":p["spread_us"],"solver_solution_at_next_grant":later.map(|_|solved)}));
        }
    }
    assert!(rolling_ok(&times));
    json!({"case":trial["case"],"last_grant_ms":timeline.last().unwrap()["ms"],
        "charged_j":charged,"attempts":times.len(),"solver_head_pass":hardware,"pending_at_cut":pending,
        "wire_pass_after_solver_head":wire_eligible,"solver_solutions":solutions,
        "solver_solutions_passing_wire":shared,"first_wire_rejection_ms":first_missed,
        "next_wire_pass_ms":wire_return,"max_consecutive_wire_rejections":longest,
        "first_unavailable_grant_ms":first_fresh_loss,"first_available_again_ms":first_recovery,
        "fixed_schedule_intersection_loss_ms":first_shared_loss,
        "fixed_schedule_intersection_return_ms":first_shared_recovery,
        "wire_rejected_after_solver_head_pass":disagreement})
}

#[test]
fn frozen_edges_do_not_override_the_firmware_gate() {
    let replay = saved("wet-control.json");
    let cases = replay["cases"].as_array().unwrap();
    let rows: Vec<_> = cases.iter().map(compare).collect();
    assert_eq!(cases.len(), 8);
    for (key, expected) in [
        ("attempts", 271),
        ("solver_head_pass", 265),
        ("wire_pass_after_solver_head", 255),
        ("pending_at_cut", 6),
        ("solver_solutions", 246),
        ("solver_solutions_passing_wire", 240),
    ] {
        assert_eq!(
            rows.iter().map(|r| r[key].as_u64().unwrap()).sum::<u64>(),
            expected
        );
    }
    for (i, case) in cases.iter().take(2).enumerate() {
        assert_eq!(case["case"]["seed"], 4201);
        let end = &case["firstLoss"];
        assert_eq!(end["reason"], 14);
        assert_eq!(end["ms"], 8500);
        assert_eq!(end["last_solution"], 7400);
        assert_eq!(end["attempts"], 26);
        assert!((end["acquisition_j"].as_f64().unwrap() - 26. * schedule::REPLY_J).abs() < 1e-9);
        assert_eq!(rows[i]["first_unavailable_grant_ms"], 8500);
        assert_eq!(rows[i]["first_available_again_ms"], 9500);
    }
    let mismatch = rows[1]["wire_rejected_after_solver_head_pass"]
        .as_array()
        .unwrap();
    assert!(
        mismatch
            .iter()
            .any(|p| p["capture_ms"] == 9400 && p["solver_solution_at_next_grant"] == true)
    );
    assert_eq!(rows[4]["case"]["seed"], 4204);
    assert_eq!(rows[4]["fixed_schedule_intersection_loss_ms"], 8300);
    assert_eq!(rows[4]["fixed_schedule_intersection_return_ms"], 8700);
    let injected = [
        FaultCase::Absent,
        FaultCase::Rejected,
        FaultCase::Corrupt,
        FaultCase::Repeated,
        FaultCase::Power,
    ]
    .map(|fault| dry(&cases[0], fault));
    let data = json!({"solver":replay["solver"],"hardware_measured":false,"cases":rows,"inhibited_grants":injected});
    if let Some(file) = std::env::var_os("BLUE_WET_REPORT") {
        std::fs::write(file, serde_json::to_string_pretty(&data).unwrap()).unwrap();
    }
}
