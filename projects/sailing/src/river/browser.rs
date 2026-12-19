//! One local instance per tab. Bytes are borrowed only until the next export.
//! No imported clock, host callbacks, WASI, threading or renderer dependencies.
use super::*;
use std::cell::RefCell;

thread_local! {
    static BYTES: RefCell<Vec<u8>> = const { RefCell::new(Vec::new()) };
    static RUN: RefCell<Option<Simulation>> = const { RefCell::new(None) };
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

fn load(score_only: bool) -> Result<Value, &'static str> {
    let mut batch: Batch = BYTES
        .with_borrow(|data| serde_json::from_slice(data))
        .map_err(|_| "Invalid sailing batch")?;
    if batch.schema != 1 || batch.jobs.len() != 1 || !batch.config.valid() || batch.workers != 1 {
        return Err("Expected one v1 sailing job");
    }
    let mut job = batch.jobs.remove(0);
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
    Ok(manifest)
}

#[no_mangle]
pub extern "C" fn start() -> *const u8 {
    write(load(false))
}

#[no_mangle]
pub extern "C" fn score() -> *const u8 {
    write(load(true))
}

#[no_mangle]
pub extern "C" fn steer() -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let helm = BYTES
            .with_borrow(|data| serde_json::from_slice(data))
            .map_err(|_| "Invalid helm request")?;
        Ok(json!(slot
            .as_mut()
            .ok_or("No active trial")?
            .schedule(helm)?))
    }))
}

// Request an absolute simulation time. Return the first reached integration
// boundary, the packets since the previous read and the final score if stopped.
#[no_mangle]
pub extern "C" fn advance(target_ms: u32) -> *const u8 {
    write(RUN.with_borrow_mut(|slot| {
        let sim = slot.as_mut().ok_or("No active trial")?;
        if u64::from(target_ms) < sim.elapsed {
            return Err("Restart before rewinding");
        }
        sim.advance_to(u64::from(target_ms));
        let value = json!({"frame":sim.snapshot(),"received":sim.io.log,
            "eligible":sim.stats.samples.len(),"metrics":sim.terminal.map(|_|sim.metrics())});
        sim.io.log.clear();
        Ok(value)
    }))
}
