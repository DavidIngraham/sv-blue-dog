# River simulator

[Control and estimation](../../libraries/autonomy/README.md) run against the [host plant](src/river), compiled for the native runner or WebAssembly. The [viewer](replay) and [shore application](../shore/README.md) consume the same simulated state. The [U575 bench](../vessel/avionics/controller/bench) has its own hardware entry point.

Use Linux or Ubuntu 24.04 in WSL with rustup, Node.js 22 and npm. From this folder run the following commands.

```sh
rustup target add wasm32-unknown-unknown thumbv8m.main-none-eabihf
cargo test --locked
cargo build --locked --release --bin river
npm ci --prefix replay --ignore-scripts --no-fund --no-audit
```

Start at the [model contracts](../../models/verification-system/requirements.sysml), [synthetic inputs](../../models/verification-system/river.sysml) and [assembly drivers](../vessel/assembly/analysis/README.md). The [study guide](../../docs/simulation-studies.md) explains assumptions and coverage. The [matched yaw study](../../studies/steering/moments.md) gives the full command sequence and separate controls. Output under `build/analysis/` is disposable unless explicitly retained with its inputs and runtime.

## How to interpret a run

A virtual arrival is useful for a controller comparison. It gives no credit for a reference-matched observation or field recovery. Use the [H1 lab and installed simulator](../../docs/mission-simulation.md) to separate truth, controller inputs and operator telemetry. Run the [paired controls](../../studies/steering/README.md) before attributing an effect to the hull, controller or weather. Load the [compact candidate](../vessel/assembly/candidates/compact/README.md) for new-vessel packaging questions.

## Regional chart and drawing

Open the solar simulator and choose **Reach map**. Select a starting point, inspect the proposed track, choose a destination or pick a closer point on the chart. **Local chart** shows the detailed onboard cells. A displayed track can still be withheld by the mission guard. The six starts, both endpoints and chart transition logic share [one offline BD02 package](../../evidence/course/hood-lyle/README.md). No authority to launch follows from this software trial.

The 960 mm and 720 mm kits follow [the 1.32 m reference assembly](../vessel/assembly/candidates/reference/cad/Assembly-index.json) with 1,033 and 1,043 native bodies. The 37-body radio, X sheets and W1G move with the mast. R1 and the output clamps move with the helm. The [viewer export](../vessel/assembly/analysis/rig_view.py) verifies sources and body bounds, then reduces drawing detail for the browser. It uses the matching STEP to recover the helm housing when the native OBJ triangulation omits it.

For each kit the [installed load](../vessel/assembly/candidates/reference/cad/Checks.json) includes provisions. The 23.984 and 24.003 kg of raw solids become 25.592 and 25.618 kg in the installed simulation. The solver uses the selected mass, center of gravity, inertia, trim and waterline, with probe position, [actuator inertia](../vessel/actuation/servo/cad/Inertia.json) and seal drag matched to the kit. The 21.04 kg [control loading](../vessel/assembly/analysis/fixtures/sea/load-cases.json) remains available for reference experiments. The wave and aerodynamic force calculations retain the reference flow models. The water trial, calibration and structural gates remain open.

The [local station](../shore/web/README.md) can run this same engine with its chart and production mesh. The station's operator view receives messages through the simulated link. The split-screen vessel uses simulator truth, so a link outage need not freeze the boat.

Run `uv run python -m projects.vessel.assembly.analysis.rig_view` after changing the source assemblies. Regeneration needs the measured SolidCraft CLI version, with `fast-simplification==0.1.13` installed in `.tools/mesh-export` or the active Python environment. Normal publishing needs neither. A stale retained display fails the binding. Check the private regression fixture produced during a site build with `BLUE_BROWSER=chrome node projects/simulation/replay/hood-lyle-check.mjs build/analysis/shore/research/solar.html build/analysis/browser`.

From this package, run `cargo test --locked`, `cargo check --locked --no-default-features --lib`, then `cargo build --locked --release --no-default-features --features region-bench --bin u575 --target thumbv8m.main-none-eabihf`. The U575 bench linked 181,256 bytes of text and 113,288 bytes of static RAM. Static allocations include 76,288 bytes of search scratch and 18,592 bytes for the passage and cache storage. The external image is excluded. Earlier disassembly suggested about 26 kB of boot and 7 kB of loop stack frames. These are estimates from individual prologues. Actual watermark, nested calls, interrupts, timing, fragmentation and media faults still require target testing.

[BLUE_CHART](../../libraries/autonomy/src/region_bench.rs) is a debugger-fed ReadAt mailbox. Wait for startup before writing its configuration, then submit the fresh mission key in BLUE_IO last. Return the requested byte range, received length and matching serial acknowledgement, in that order. The bench clears old words at boot, consumes authorization once and inhibits on a read timeout. It has no authenticated arming, live media update, persistent authority epoch or measured bus deadline. The [reader and planner](../../libraries/autonomy/src/region.rs) need a real bounded-latency read implementation and independently approved immutable package identity before live use.
