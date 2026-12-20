//! UTF-8 JSON ABI. Exactly one single-threaded station per worker.
use crate::demo::Demo;
use serde_json::{Value, json};
use std::cell::RefCell;

#[derive(Default)]
struct Instance {
    demo: Demo,
    input: Vec<u8>,
    output: Vec<u8>,
}
thread_local! {static WORKER:RefCell<Instance>=RefCell::default();}

#[unsafe(no_mangle)]
pub extern "C" fn alloc(length: usize) -> *mut u8 {
    WORKER.with_borrow_mut(|s| {
        s.input.resize(length, 0);
        s.input.as_mut_ptr()
    })
}

#[unsafe(no_mangle)]
pub extern "C" fn call() -> usize {
    WORKER.with_borrow_mut(|s| {
        let response = (|| {
            let mut raw = serde_json::from_slice::<Value>(&s.input)
                .map_err(|_| "invalid station envelope".to_owned())?;
            let now = raw["now"].as_u64().ok_or("station UTC required")?;
            if raw["request"]["op"] == "export" {
                s.demo.checkpoint(&mut s.output)?;
                return Ok(None);
            }
            s.demo.call(now, raw["request"].take()).map(Some)
        })();
        let answer = match response {
            Ok(None) => return s.output.len(),
            Ok(Some(v)) => json!({"ok":true,"value":v}),
            Err(e) => json!({"ok":false,"error":e}),
        };
        s.output = serde_json::to_vec(&answer).unwrap();
        s.output.len()
    })
}

#[unsafe(no_mangle)]
pub extern "C" fn result() -> *const u8 {
    WORKER.with_borrow(|s| s.output.as_ptr())
}
