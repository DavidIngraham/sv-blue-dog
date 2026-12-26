# Inhibited VC1 integration bench

This package checks whether one set of observations survives the trip from the peripheral codecs and power checks to the real sailing controller and back to a retained receipt. It has **no electrical outputs, motion release, automatic rearm or production startup code**. The [SC-01 mission](../../../../../models/science/mission.sysml) does not authorize a water trial. A synthetic permission flag is an input to a software test only.

## What crosses each boundary

- [Supply and lease](src/power.rs) use timestamped integer microvolt readings and a challenge belonging to this boot. The [PS1 constants](src/ps1.rs) are generated from the single-bank bench definition by [the native model export](../../../../../tools/peripherals/ps1.py). Repeat observations cannot fill a missed 100 ms sample. Require 5 s under load and evidence strictly younger than 300 ms. A stage failure consumes a durable attempt once per transition. A simulated lease does not service a real watchdog or operate a selector.
- [Wind and AIS](src/sensors.rs) validate acquisition time, sequence and identity separately from byte integrity. A diagnostic W1G reply supplies four reciprocal paths to the sailing wind estimator. Invalid or uncalibrated shots stay invalid. N1 presence, valid traffic observations and the independently supplied watch are different facts. A heartbeat cannot clear a missing watch. No live receiver or installed calibration is implied.
- [Wing and helm](src/bus.rs) use separate, inhibited exchanges. All 48 bytes in an S1D0 message have a fixed purpose. Bytes 0–3 hold the magic, 4 the axis, 5 the operation (0 probe, 1 requested position, 2 readback), 6 the fault flags and 7 zero. Little-endian u32 vessel, fit, boot and sequence follow. Two u64 times give issue or capture and exclusive expiry in boot milliseconds. The last eight bytes hold a little-endian f32 shaft angle in radians and the CRC32 of the first 44 bytes. Missing shaft data has a flag and zero storage. Never treat it as a measured zero. The CRC protects against corruption and does not authenticate a sender. Samples must agree on the carrier cycle and elapsed time. The Rust S1 protection state and an independent shaft witness both constrain feedback. The dry diagnostic protocol has no arm bit.
- [One grant](src/integration.rs) assembles a bounded packet list and calls `blue_sailing::execute_chart`. The synthetic producer cannot inject prevalidated status, wind or actuator health. The energy review requires every modeled permission and strictly more usable energy than the next leg, protected return and reserve together. A signed stop can reach this bench even without a valid chart or sensors. A requested shaft angle is never fed back as a measurement.
- [The restart record](src/state.rs) uses two independently replaceable 48-byte slots. VCB1 has vessel, fit, generation, boot, failed starts, sticky causes, first affected boot, first affected boot-relative millisecond, four reserved zero bytes and CRC32. Provisioning requires two positively erased slots. Restart validates identities and generation order, persists the next boot and latches RESET. No power cycle clears the first loss. A failed readback removes authority. The file surrogate cannot prove physical erase independence or flash life.
- [Host-only bridge](src/bridge.rs) uses the native edge's verified tasks, journal and receipts. A stop must be recorded in the same grant with a matching task ID, boot and sequence. The [reader](src/route.rs) binds a prepared region to the reviewed source digest, boot, start, origin and target. The [test profile](src/trial.rs) derives installed 960 mm limits from the [pinned model, CAD load and registered chart](../../../../../tools/peripherals/route.py). The 40 m east fixture starts at a predeclared WGS84 coordinate. It does not estimate a physical launch point, commission navigation, validate a GNSS lever arm or qualify a return maneuver.

- [Inhibited duty replay](tests/duty.rs) compares four accessory schedules and interrupts a live dry grant. It integrates the laboratory allowance on the host only. The [model bindings and protocol](../../../../../studies/steering/duty.md) distinguish elapsed power, usable observations, credited samples and retrieval.

## Repeat the checks

Use the locked Rust dependencies and Arm binutils described in the [peripheral checks](../../../../../tools/peripherals/README.md). Run commands at repository root after preparing the current model and chart. Keep `CARGO_TARGET_DIR` absolute when overriding compiler output.

```sh
bash tools/peripherals/check.sh
uv run --no-project --with unicorn==2.1.4 python -m tools.peripherals.vc1_probe
bash tools/peripherals/mailbox.sh
uv run --no-project --with unicorn==2.1.4 python -m tools.peripherals.u575_probe
uv run --locked python -m pytest -q projects/vessel/assembly/tests/test_vc1.py projects/vessel/power/supervisor/tests/test_power_supervisor.py
cargo build --locked -p blue-vc1-bench --release --features host --bin vc1-station
cargo build --locked --manifest-path projects/shore/backend/Cargo.toml
python3 -m studies.steering.rehearsal "${CARGO_TARGET_DIR:-projects/shore/backend/target}/debug/blue-shore" "${CARGO_TARGET_DIR:-target}/release/vc1-station"
```

The [linked dry fixture](src/bin/dry.rs) and [native trace](src/bin/trace.rs) compare a nominal proposal and a failed grant. The two existing U575ZI debugger examples keep their own ABI. Their checks cover scheduling and chart refusal independently. Neither linked binary includes the hosted SQLite store or HTTP client. The [station rehearsal](../../../../../studies/steering/rehearsal.py) instead launches disposable loopback stations with newly generated local test credentials. Its production-mode negative path accepts only signed stops. A separate simulated clock, previously registered BD02 package, synthetic observations and fixed destination exercise one admitted proposal and subsequent inhibition. No operator database, transmitter or device is used.

See the [evidence and remaining gaps](../../../../../studies/steering/rust-baseline.md). Before any physical use, resolve the fitted processor and pin map, directional authenticated links, protected persistent storage, trusted clock and epoch source, loaded power and stop tests, independent supervisor, shaft calibration, watchdog and real-time bounds. A successful dry run cannot select hardware or authorize motion.

The [W1G dry bench guide](../../../../../studies/steering/wet-bench.md) separates a missed response from a received error and compares the corrected estimator with the real 60-byte decoder. Run `cargo test --locked --release -p blue-vc1-bench --features host --test wetting` for the matching timing, eligibility, power-age, no-output and recovery checks. Preserve the eight capture traces and their original source identities.
