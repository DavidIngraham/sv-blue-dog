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

fn load(score_only: bool, preview: bool) -> Result<Value, &'static str> {
    let mut batch: Batch = BYTES
        .with_borrow(|data| serde_json::from_slice(data))
        .map_err(|_| "Invalid sailing batch")?;
    if batch.schema != 1 || batch.jobs.len() != 1 || !batch.config.valid() || batch.workers != 1 {
        return Err("Expected one v1 sailing job");
    }
    batch.mount()?;
    let mut job = batch.jobs.remove(0);
    if preview {
        return Ok(reach::release(&job, &batch.config));
    }
    if score_only {
        job.trace = false;
        job.worm_duty = false;
        job.bench_trace = false;
    }
    let mut sim = Simulation::new(batch.config, job)?;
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
    write(load(false, false))
}

#[no_mangle]
pub extern "C" fn score() -> *const u8 {
    write(load(true, false))
}

/// Evaluate the route without replacing or advancing the running boat.
#[no_mangle]
pub extern "C" fn preview() -> *const u8 {
    write(load(false, true))
}

/// A local-ENU objective is previewed and explicitly committed by the
/// authenticated edge adapter. Both calls validate against live inputs.
#[no_mangle]
pub extern "C" fn objective() -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let (target, commit): ([f32; 2], bool) = BYTES
            .with_borrow(|data| serde_json::from_slice(data))
            .map_err(|_| "Invalid ENU objective")?;
        let result = slot
            .as_mut()
            .ok_or("No active trial")?
            .objective(target, commit)?;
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
        let (center, radius, seconds, commit): ([f32; 2], f32, u64, bool) = BYTES
            .with_borrow(|data| serde_json::from_slice(data))
            .map_err(|_| "Invalid loiter intent")?;
        let mut mission = loiter::Loiter::new(center, radius, seconds)?;
        let result = mission.plan(slot.as_mut().ok_or("No active trial")?, commit)?;
        if commit && result["permitted"] == true {
            GOAL.with_borrow_mut(|slot| *slot = Some(mission));
        }
        Ok(result)
    }))
}

#[no_mangle]
pub extern "C" fn steer() -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let helm = BYTES
            .with_borrow(|data| serde_json::from_slice(data))
            .map_err(|_| "Invalid helm request")?;
        let result = slot.as_mut().ok_or("No active trial")?.schedule(helm)?;
        GOAL.with_borrow_mut(|slot| *slot = None);
        Ok(json!(result))
    }))
}

// Request an absolute simulation time. Return the first reached integration
// boundary, the packets since the previous read and the final score if stopped.
#[no_mangle]
pub extern "C" fn advance(target_ms: u32, inhibit: u32) -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let sim = slot.as_mut().ok_or("No active trial")?;
        if u64::from(target_ms) < sim.elapsed {
            return Err("Restart before rewinding");
        }
        GOAL.with_borrow_mut(|slot| {
            let target = u64::from(target_ms);
            if inhibit != 0 {
                // A latched stop removes the actuator grant. Wind, swell,
                // drift, sensing, energy use and chart hazards keep evolving.
                *slot = None;
                while sim.elapsed < target && sim.terminal.is_none() {
                    sim.io.output = Output::default();
                    sim.advance();
                }
                sim.io.output = Output::default();
            } else if let Some(goal) = slot {
                goal.advance_to(sim, target);
            } else {
                sim.advance_to(target);
            }
        });
        let leg = sim.trip.as_ref().and_then(|t| t.active_leg());
        let goal = GOAL.with_borrow(|slot| slot.as_ref().map(|g| g.report(sim.elapsed)));
        let value = json!({"frame":sim.snapshot(),"received":sim.io.log,"leg":leg,"goal":goal,
            "eligible":sim.stats.samples.len(),"metrics":sim.terminal.map(|_|sim.metrics())});
        sim.io.log.clear();
        Ok(value)
    }))
}
