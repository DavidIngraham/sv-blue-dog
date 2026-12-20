//! Reproduce the inhibited U575 fixture on a native host. Output is a
//! private diagnostic line for each grant, with explicit gaps and sources.
use blue_vc1_bench::{Bench, fixture::*, state::Journal};
use serde_json::json;

fn main() {
    let record = Journal::provision(Memory::default(), ID).unwrap();
    let mut bench = Bench::new(record, GOAL, blue_sailing::sonic::SPAN960, None);
    let mut receivers = axes();
    let mut tx = prime(&mut bench);
    for n in 1..=2 {
        let mut scene = capture(&mut bench, &mut receivers, tx, n);
        if n == 2 {
            scene.head[32] ^= 1;
            scene.responses[1] = None;
        }
        let mut input = scene.inputs();
        if n == 2 {
            input.water = Some(true);
        }
        let t = bench.step(input, None, || scene.now);
        println!(
            "{}",
            json!({"fixture":"vc1-dry","vessel":t.state.identity.vessel,
            "boot":t.state.boot,"seq":t.sequence,"capture_ms":t.start_ms,"dispatch_ms":t.end_ms,
            "packets":t.packets,"status_shaft_rad":t.shaft.map(|s|s.and_then(|p|p.shaft_rad)),
            "wind_mps":t.wind.map(|w|w.speed),"wind_ms":t.wind.map(|w|w.ms),
            "nav_ms":t.nav_ms,"heave_m":t.heave_m,"controller":format!("{:?}",t.answer.mode),
            "proposal_rad":t.requests.map(|_|[t.answer.sail,t.answer.rudder]),
            "requests":t.requests.map(|q|[q[0][5],q[1][5]]),"outputs":false,
            "faults":t.faults,"loss_ms":t.state.first_loss_ms})
        );
        if let Some(q) = t.requests {
            tx = q
        }
    }
}
