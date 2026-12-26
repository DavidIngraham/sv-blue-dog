//! One local instance per tab. Bytes are borrowed only until the next export.
//! No imported clock, host callbacks, WASI, threading or renderer dependencies.
use super::*;
use std::cell::RefCell;

thread_local! {
    static BYTES: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
    static RUN: RefCell<Option<Simulation>> = const { RefCell::new(None) };
    static GOAL: RefCell<Option<loiter::Loiter>> = const { RefCell::new(None) };
}

#[no_mangle]
pub extern "C" fn input(len: usize) -> *mut u8 {
    BYTES.with_borrow_mut(|bytes| {
        bytes.resize(len, 0);
        bytes.as_mut_ptr()
    })
}

#[no_mangle]
pub extern "C" fn output_len() -> usize {
    BYTES.with_borrow(Vec::len)
}

fn write(result: Result<Value, &'static str>) -> *const u8 {
    BYTES.with_borrow_mut(|bytes| {
        bytes.clear();
        let v = result.unwrap_or_else(|message| json!({"error":message}));
        serde_json::to_writer(&mut *bytes, &v).unwrap();
        bytes.as_ptr()
    })
}

fn load(score_only: bool, preview: bool, interactive: bool) -> Result<Value, &'static str> {
    let mut batch: Batch = BYTES
        .with_borrow(|data| serde_json::from_slice(data))
        .map_err(|_| "Invalid sailing batch")?;
    if batch.schema != 1 || batch.jobs.len() != 1 || !batch.config.valid() || batch.workers != 1 {
        return Err("Expected one v1 sailing job");
    }
    batch.mount()?;
    let mut job = batch.jobs.remove(0);
    if interactive && job.sea.as_ref().is_some_and(|x| x.stability.is_some()) {
        return Err("Stability experiments require an isolated study");
    }
    if preview {
        return Ok(reach::release_with_deadline(
            &job,
            &batch.config,
            !interactive,
        ));
    }
    if score_only {
        job.trace = false;
        job.worm_duty = false;
        job.bench_trace = false;
    }
    let mut sim = Simulation::new(batch.config, job)?;
    if interactive {
        sim.interactive = true;
        sim.stop_device();
    }
    if score_only {
        sim.advance_to(u64::MAX);
        return Ok(sim.metrics());
    }
    let manifest = sim.trace_header();
    RUN.with_borrow_mut(|slot| *slot = Some(sim));
    GOAL.with_borrow_mut(|slot| *slot = None);
    Ok(manifest)
}

#[no_mangle]
pub extern "C" fn start() -> *const u8 {
    write(load(false, false, false))
}

/// An operator session continues until reset, a physical limit or a fault.
/// It uses the same estimate, radio command and actuator contracts as a trial.
#[no_mangle]
pub extern "C" fn start_interactive() -> *const u8 {
    write(load(false, false, true))
}

#[no_mangle]
pub extern "C" fn score() -> *const u8 {
    write(load(true, false, false))
}

/// Evaluate the route without replacing or advancing the running boat.
#[no_mangle]
pub extern "C" fn preview() -> *const u8 {
    write(load(false, true, false))
}

#[no_mangle]
pub extern "C" fn preview_interactive() -> *const u8 {
    write(load(false, true, true))
}

/// A local-ENU objective is previewed and explicitly committed by the
/// authenticated edge adapter. Both calls validate against live inputs.
#[no_mangle]
pub extern "C" fn objective() -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let (target, commit, deadline_ms, dock): ([f32; 2], bool, Option<u64>, bool) = BYTES
            .with_borrow(|data| serde_json::from_slice(data))
            .map_err(|_| "Invalid ENU objective")?;
        let result = slot.as_mut().ok_or("No active trial")?.plan_order(
            target,
            commit,
            0.,
            None,
            Some(reach::RouteOrder {
                deadline_ms,
                finish_mission: dock,
            }),
        )?;
        if commit && result["permitted"] == true {
            GOAL.with_borrow_mut(|slot| *slot = None);
        }
        Ok(result)
    }))
}

/// Preview or commit a transit and continuous estimated containment goal.
/// Distances are ENU metres. Dwell seconds are boat time, independent of RF.
#[no_mangle]
pub extern "C" fn loiter() -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let (center, radius, seconds, commit, deadline_ms): (
            [f32; 2],
            f32,
            u64,
            bool,
            Option<u64>,
        ) = BYTES
            .with_borrow(|data| serde_json::from_slice(data))
            .map_err(|_| "Invalid loiter intent")?;
        let mut mission =
            loiter::Loiter::new(center, radius, seconds)?.with_mission_order(reach::RouteOrder {
                deadline_ms,
                finish_mission: false,
            });
        let result = mission.plan(slot.as_mut().ok_or("No active trial")?, commit)?;
        if commit && result["permitted"] == true {
            GOAL.with_borrow_mut(|slot| *slot = Some(mission));
        }
        Ok(result)
    }))
}

#[no_mangle]
pub extern "C" fn steer() -> *const u8 {
    helm_request(true)
}

#[no_mangle]
pub extern "C" fn preview_steer() -> *const u8 {
    helm_request(false)
}

fn helm_request(commit: bool) -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let helm: Helm = BYTES
            .with_borrow(|data| serde_json::from_slice(data))
            .map_err(|_| "Invalid helm request")?;
        let sim = slot.as_mut().ok_or("No active trial")?;
        let result = sim.check_change(helm)?;
        if matches!(helm, Helm::Route) && !matches!(sim.ctrl.helm, Helm::Route) {
            return Err("A new guarded objective is required");
        }
        if sim.trip.is_some() && !matches!(helm, Helm::Route) {
            // A short manual grant needs its own clearance and return basis.
            // Use the chart guard's 2 s lead + 6 s look-ahead as a reference
            // distance. The guard separately sweeps momentum and current on
            // every tick. This check point is never an arrival objective.
            let b = sim.ctrl.inputs.at(sim.elapsed);
            let heading = match helm {
                Helm::Heading { yaw } => yaw,
                Helm::Manual { .. } => b.yaw,
                _ => unreachable!(),
            };
            let p = sim.job.reach.as_ref().unwrap().policy;
            let distance = 8. * p.progress.max(b.vx.hypot(b.vy));
            let target = [
                b.x + distance * heading.cos(),
                b.y + distance * heading.sin(),
            ];
            let decision = sim.plan_order(
                target,
                commit,
                0.,
                None,
                Some(reach::RouteOrder {
                    deadline_ms: None,
                    finish_mission: false,
                }),
            )?;
            if decision["permitted"] != true {
                return Ok(json!({"error":format!("BD02 veto {}",decision["reason"])}));
            }
        }
        if commit {
            // Replace the reference leg's scheduled change at the same tick.
            sim.schedule(LocalOrder {
                helm,
                route_distance_m: None,
                finish_mission: false,
            })?;
            GOAL.with_borrow_mut(|slot| *slot = None);
        }
        Ok(json!(result))
    }))
}

// Request an absolute simulation time. Return the first reached integration
// boundary, the packets since the previous read and the final score if stopped.
#[no_mangle]
pub extern "C" fn hold() -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        slot.as_mut().ok_or("No active session")?.stop_device();
        GOAL.with_borrow_mut(|goal| *goal = None);
        Ok(json!(null))
    }))
}

/// Model the independent drive-permission input to the vessel platform.
#[no_mangle]
pub extern "C" fn interlock(open: u32) -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        slot.as_mut().ok_or("No active session")?.io.interlock_open = open != 0;
        Ok(json!(null))
    }))
}

#[no_mangle]
pub extern "C" fn advance(target_ms: u32) -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let sim = slot.as_mut().ok_or("No active trial")?;
        if u64::from(target_ms) < sim.elapsed {
            return Err("Restart before rewinding");
        }
        GOAL.with_borrow_mut(|slot| {
            let target = u64::from(target_ms);
            if let Some(goal) = slot {
                sim.advance_goal(goal, target);
            } else {
                sim.advance_to(target);
            }
        });
        let leg = sim
            .trip
            .as_ref()
            .filter(|_| matches!(sim.ctrl.helm, Helm::Route))
            .and_then(|t| t.active_leg());
        let goal = GOAL.with_borrow(|slot| slot.as_ref().map(|g| g.report(sim.elapsed)));
        let value = json!({"frame":sim.snapshot(),"received":sim.io.log,"leg":leg,"goal":goal,"arrived":sim.arrived,
            "eligible":sim.stats.samples.len(),"metrics":sim.terminal.map(|_|sim.metrics())});
        sim.io.log.clear();
        Ok(value)
    }))
}
