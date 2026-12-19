//! Off-line power-cut branches from the same live H1 state. No supervisor
//! advances in the branch. Neither branch can feed commands into the mission.
use super::*;

#[derive(Clone, Copy, Serialize)]
pub(super) enum Mode {
    Installed,
    Free,
    Held,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    batch: Batch,
    cuts_ms: Vec<u64>,
    horizon_ms: u64,
    tail_ms: u64,
    alignment_deg: f64,
}

fn coast(sim: &Simulation, request: &Request, mode: Mode) -> Value {
    let mut wing = sim.worm.unwrap();
    wing.coast_fixture(mode);
    let mut helm = sim.helm_drive.unwrap();
    let hinge = sim.job.h1_steering.as_ref().unwrap().hinge;
    let mut b = sim.b;
    let plant = make_plant(&sim.c, &sim.world, &sim.job);
    let step = sim.job.step_ms;
    let mut points = vec![];
    let mut peak_rate = 0_f64;
    let mut tail_force = 0.;
    let mut aligned = 0;
    let mut observed = 0;
    let mut peak_torque = 0_f64;
    let mut travel = 0.;
    for ms in (0..=request.horizon_ms).step_by(step as usize) {
        let t = (sim.elapsed + ms) as f64 * 0.001;
        let v = b.apparent(sim.c.rig(), &sim.world, t);
        let speed = v.x.hypot(v.y);
        // Either edge can lead. With no horizontal flow, alignment is unknown.
        let angle = (speed > 1e-6).then(|| {
            (v.y.atan2(v.x) - b.chord_angle(&sim.c))
                .sin()
                .abs()
                .asin()
                .to_degrees()
        });
        let sail = plant.loads(&b, t).sail;
        let torque = (sail.moment - sim.c.rig().cross(sail.force)).z;
        let force = sail.force.length();
        peak_torque = peak_torque.max(torque.abs());
        if ms > request.horizon_ms - request.tail_ms {
            tail_force += force;
            if let Some(a) = angle {
                observed += 1;
                if a <= request.alignment_deg {
                    aligned += 1;
                }
            }
        }
        if ms % 100 == 0 || ms == request.horizon_ms {
            points.push(json!({"ms":ms,"incidenceDeg":angle,"shaftRad":b.sail,"forceN":force,"torqueNm":torque,"windMps":speed}));
        }
        if ms == request.horizon_ms {
            break;
        }
        let (next, m, _, _) = plant.advance_worm(
            b,
            t,
            step as f64 * 0.001,
            None,
            &mut wing,
            Some((&mut helm, hinge)),
        );
        peak_rate = peak_rate.max(m.ds.abs());
        travel += (next.sail - b.sail).abs();
        b = next;
    }
    let n = request.tail_ms / step;
    json!({"mode":mode,"seed":sim.job.seed,"cutMs":sim.elapsed,"travelRad":travel,
        "peakStepRadS":peak_rate,"impactRadS":wing.impact_rad_s,"peakTorqueNm":peak_torque,
        "tailForceN":tail_force/n as f64,"aligned":(observed==n).then_some(aligned==n),
        "points":points})
}

pub(super) fn study() {
    let r: Request = serde_json::from_reader(io::stdin().lock()).expect("invalid coast study");
    assert!(
        r.batch.schema == 1
            && r.batch.config.valid()
            && !r.batch.jobs.is_empty()
            && !r.cuts_ms.is_empty()
            && r.cuts_ms.windows(2).all(|w| w[0] < w[1])
            && (1..=60000).contains(&r.horizon_ms)
            && (1..=r.horizon_ms).contains(&r.tail_ms)
            && (0.0..90.).contains(&r.alignment_deg)
    );
    let mut rows = vec![];
    for j in &r.batch.jobs {
        let mut sim =
            Simulation::new(r.batch.config.clone(), j.clone()).expect("invalid coast donor");
        assert!(
            j.integrated.is_some() && r.horizon_ms % j.step_ms == 0 && r.tail_ms % j.step_ms == 0
        );
        for &ms in &r.cuts_ms {
            assert!(ms % j.step_ms == 0 && ms + r.horizon_ms <= sim.world.scenario.seconds * 1000);
            sim.advance_to(ms);
            if sim.terminal.is_some() || !sim.worm.as_ref().unwrap().sample.enabled {
                rows.push(
                    json!({"seed":j.seed,"cutMs":ms,"unavailable":true,"terminal":sim.terminal}),
                );
                continue;
            }
            for mode in [Mode::Installed, Mode::Free, Mode::Held] {
                rows.push(coast(&sim, &r, mode));
            }
        }
    }
    serde_json::to_writer(io::stdout().lock(), &rows).unwrap();
}
