# Sailing simulator

## Regional chart and drawing

Open the solar simulator and choose **Reach map**. Select a starting point, inspect the proposed track, choose a destination or pick a closer point on the chart. **Local chart** shows the detailed onboard cells. A displayed track can still be withheld by the mission guard. The six starts, both endpoints and chart transition logic share [one offline BD02 package](../../evidence/course/hood-lyle/README.md). No authority to launch follows from this software trial.

The 960 mm and 720 mm kits follow [the linked SC-01 assembly](../hull/cad/SC01/Assembly-index.json) with 1,033 and 1,043 native bodies. The 37-body radio, X sheets and W1G move with the mast. R1 and the output clamps move with the helm. The [viewer export](../hull/analysis/rig_view.py) verifies sources and body bounds, then reduces drawing detail for the browser. It uses the matching STEP to recover the helm housing when the native OBJ triangulation omits it.

For each kit the [installed load](../hull/cad/SC01/Checks.json) includes provisions. The 23.984 and 24.003 kg of raw solids become 25.592 and 25.618 kg in the installed simulation. The solver uses the selected mass, center of gravity, inertia, trim and waterline, with probe position, [actuator inertia](../servo/cad/Inertia.json) and seal drag matched to the kit. The 21.04 kg [control loading](../hull/analysis/fixtures/sea/load-cases.json) remains available for reference experiments. The wave and aerodynamic force calculations retain the reference flow models. The water trial, calibration and structural gates remain open.

The [local station](../shore/web/README.md) can run this same engine with its chart and production mesh. The station's operator view receives messages through the simulated link. The split-screen vessel uses simulator truth, so a link outage need not freeze the boat.

Run `uv run python -m projects.hull.analysis.rig_view` after changing the source assemblies. Regeneration needs the measured SolidCraft CLI version, with `fast-simplification==0.1.13` installed in `.tools/mesh-export` or the active Python environment. Normal publishing needs neither. A stale retained display fails the binding. Check the private regression fixture produced during a site build with `BLUE_BROWSER=chrome node projects/sailing/replay/hood-lyle-check.mjs build/analysis/shore/research/solar.html build/analysis/browser`.

From this package, run `cargo test --locked`, `cargo check --locked --no-default-features --lib`, then `cargo build --locked --release --no-default-features --features region-bench --bin u575 --target thumbv8m.main-none-eabihf`. The U575 bench linked 181,256 bytes of text and 113,288 bytes of static RAM. Static allocations include 76,288 bytes of search scratch and 18,592 bytes for the passage and cache storage. The external image is excluded. Earlier disassembly suggested about 26 kB of boot and 7 kB of loop stack frames. These are estimates from individual prologues. Actual watermark, nested calls, interrupts, timing, fragmentation and media faults still require target testing.

[BLUE_CHART](src/region_bench.rs) is a debugger-fed ReadAt mailbox. Wait for startup before writing its configuration, then submit the fresh mission key in BLUE_IO last. Return the requested byte range, received length and matching serial acknowledgement, in that order. The bench clears old words at boot, consumes authorization once and inhibits on a read timeout. It has no authenticated arming, live media update, persistent authority epoch or measured bus deadline. The [reader and planner](src/region.rs) need a real bounded-latency read implementation and independently approved immutable package identity before live use.

## H1 sailing lab

After the toolchain setup below, run these commands from the repository root.

```sh
uv run python -m projects.hull.analysis.studio
node projects/sailing/replay/studio-check.mjs build/analysis/sailing-loop/studio msedge
node projects/sailing/replay/twin-check.mjs build/analysis/sailing-loop/studio msedge
```

Open `build/analysis/sailing-loop/studio/sail.html` locally with WebGL 2 and WebAssembly. The optional smoke test uses an installed browser and writes test outputs beside the page. Substitute `chrome` for `msedge` if needed. The [exporter](../hull/analysis/studio.py) resolves SC-01 H1, the paired drives, crescent polars, strip loads and survey inputs. The rendering illustrates the experiment. Use the physical model for geometry and loads.

1. **Trial setup** starts a new line east from the origin. Choose the scenario before editing weather, pilot, goal, duration and seed. The four wave shortcuts restore the scenario wind and current. Launch clears previous steering changes.
2. **Helm** applies the next command on a 100 ms grant. Choose Route for automatic guidance, Heading for a compass bearing or Manual for shaft and rudder angles. A slider sends its value immediately for that grant. Avoidance, boundary and stop logic take priority. Use Restart to replay the timed inputs. New input replaces pending future commands.
3. **Signals** pauses the experiment. Follow an arrow to filter the channels. Select any combination and click a plot to seek. CSV retains separate time stamps for each series. The six sampling rejection counters record the first failed check in enable, tilt, vertical acceleration, cross-track, along-track and wet deck order. Packet payload ordering follows [the receiver](src/observation.rs). Plots sample frames every 100 ms and include the latest state. Electrical peaks between frames require the integrated drive report.
4. **Monte Carlo** holds configuration and timed inputs fixed across consecutive seeds. A worker runs the same virtual clock to termination with frame and packet logging off. Select a seed to run it again with telemetry. Save results for the base job, seeds, metrics, source fingerprints and runtime. Native jobs exports completed rows with tracing off. Set the batch's `workers` field to the desired native concurrency from 1 through 32.

From Linux or WSL, run `build/analysis/sailing-loop/target/release/river < jobs.json > results.json` from the project root after building `cargo build --release --locked --bin river` in this package. **Telemetry** also exports one native job and the observed trace. The optional job field `changes` contains strictly increasing grant times in milliseconds and tagged helm requests in radians. Heading yaw increases counterclockwise from east. The [session](src/river/session.rs) validates these events and shares the stepping loop across native and browser execution. Simulation steering is excluded from board builds and from released mission jobs.

This lab explores individual legs. The [mission supervisor](../hull/analysis/passage.py) owns admission and the return allowance. The interactive preset carries no mission release. Its displayed reserve margin excludes a planned return.

### SC-01 traceability and ingress experiments

Open **Coverage → Requirements → SC-020 → Leak → Run Leak**. Select **Signals** to inspect the simulated water, contact, controller mode and sampling history. A diagram block opens its coverage entries. A flow filters recorded signals. A disabled flow has no observation in the trace. The virtual probes use fixed jobs. **Trial setup → Water ingress** provides editable variations for one boat or a seeded ensemble. To clear a previous fault, turn ingress off before selecting another experimental setup.

The [model](../../models/science/mission.sysml) owns the telemetry names and units expected for each annotated subject, along with the provisional ingress assumptions. The [requirements](../../models/science/requirements.sysml) attach virtual probe names to the two relevant verification definitions. The release binary emits its [component declarations](src/river/bindings.rs) with the argument `bindings`. Rust resolves the function anchors at compile time. The [coverage exporter](../hull/analysis/twin.py) uses upstream native queries for inherited occurrences, connections, dependencies, allocations and verification targets. It checks the declared signal contract, implementation paths and observed packet-independent frame values. A unit label match cannot detect an incorrectly scaled numerical implementation.

The scope is the SC-01 vessel hierarchy and its mission-level actions and relationships. References can resolve to the same installed article. The seven implementation dimensions are engineering judgments. New unreviewed occurrences remain visible as unassessed. Direct mapping means a matching registry entry exists. It does not confer physical validation. Some dependencies have no implementation assessment. The recovery team is external. Parameter provenance identifies the selected model and executable, without proving every source constant is equivalent.

The build writes `coverage.json`, `ingress-jobs.json`, `ingress-results.json` and `provenance.json` beside the page. Keep these together for the same build. The coverage record carries job and result digests, source hashes, the candidate fingerprint and native and browser executable identities. Compare the original native evidence with an exported job only for the same scenario and revision. Edited trials remain exploratory. The [offline test](replay/twin-check.mjs) replays all nine jobs in WebAssembly and checks terminal state, sampling times, water mass and alarm sequence against native output.

The [ingress implementation](src/river/ingress.rs) uses 32 equal-area columns per equivalent bay. The pressure head is evaluated at the opening, using a quasi-static free surface. The main and steering spaces share a transfer opening only in the failed-barrier probe. Accumulated water contributes weight, moment and diagonal inertia about the dry reference. The approximation omits slosh, changing momentum flux and detailed internal clearances. Centre deck clearance and the separate lost-buoyancy capacity screen have different meanings. Neither proves recovery.

The detector is an opt-in host experiment. A local version 2 channel 7 packet carries one Boolean as 0 or 1 at each 100 ms grant. A missing report triggers conservative retrieval in this trial. A false dry report is indistinguishable from dry. Confirmation precedes sample scoring on the same grant. Local gap and request records survive controller reconstruction in simulator memory. The actuator commands are disabled during power removal. The watch energy is a share of the control budget. The link flag is a delivery proxy, without an actual network, durable journal, lab transaction or shore acknowledgement. These experiments cannot authorize a mission or establish board performance.

## NR-01 observation reach

Can a sail-only controller keep a sampler on a transect through uncertain wind, waves and traffic? This experiment uses [NR-01](../../models/archive/gorge/nr01.sysml), a hypothetical payload withdrawal and team retrieval. The [longer campaign](../../tools/boat_analysis/mission/monitoring.py) retains its own propulsion and scheduling assumptions. The [trial review](analysis/README.md) reports the comparison.

## Run from the Blue Dog root

Use the prepared project environment described in the [project README](../../README.md). Rustup stable, Cargo and the optional Node/npm tools run on Linux. On Windows the driver uses Ubuntu-24.04 WSL in this checkout. Run the shell setup in Linux or WSL.

```sh
cd projects/sailing
rustup target add thumbv8m.main-none-eabihf wasm32-unknown-unknown
cargo test --locked
cargo build --locked --release --no-default-features --features board --bin u575 --target thumbv8m.main-none-eabihf
arm-none-eabi-size -A ../../build/analysis/sailing-loop/target/thumbv8m.main-none-eabihf/release/u575
cd replay && npm ci --no-audit --no-fund
```

The following commands use the repository Python environment from the root. Only the HTML option needs the frontend dependencies. Use a fresh output directory or omit it for a timestamped run under `build/analysis/sailing-loop`.

```sh
uv run python -m tools.boat_analysis.cli sail rough --swell --browser --output build/analysis/live
uv run python -m tools.boat_analysis.cli sail optimize --seed 19241 --allocation-study --workers 8 --step-ms 10 --count 6 --output build/analysis/layouts
uv run python -m tools.boat_analysis.cli sail rough --swell --step-ms 10 --rig build/analysis/layouts/selection.json --browser --output build/analysis/layout-live
uv run python -m tools.boat_analysis.cli sail batch --workers 4 --rig build/analysis/layouts/selection.json --held-out --bracket --count 6
uv run python -m tools.boat_analysis.cli sail batch --workers 4 --held-out --count 6 --swell --output build/analysis/water
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/water/batch.json --job-index 37 --browser
uv run python -m tools.boat_analysis.cli sail rough --replay --output build/analysis/my-rough
uv run python -m tools.boat_analysis.cli sail beat --policy ensemble --step-ms 10
uv run python -m tools.boat_analysis.cli sail crossing --seed 6521 --replay
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/my-rough/batch.json
uv run python -m tools.boat_analysis.cli sail --help
uv run python -m tools.testing projects/sailing/tests/test_sailing_loop.py
```

**Open `sail.html` directly** in a WebGL 2 and WebAssembly browser. It contains the Rust simulation, configuration, scenario presets and procedural scene. No server or precomputed voyage is needed. Build once per model or code revision. Native OpenSysML preparation, Python campaign studies and STM32 peripherals stay on their respective platforms.

- Drag to orbit, scroll to zoom, use 1–4 to switch cameras, Space to pause or resume, and R to relaunch. The slider reviews recorded history at 100 ms grants. Playback rejoins the live state at the latest frame. The time multiplier requests more integration steps. Slow displays can fall behind wall time.
- **Trial setup** pauses the run. Choose a scenario before changing weather, seed, guidance and wave systems. Launch starts with fresh controller and sensor state. Heading in the instrument display is clockwise from north. Wave directions in setup are propagation angles counterclockwise from east.
- **Telemetry** compares estimated heave to hull motion and water height, plots the realized spectrum and lists forces. Export a native job or a trace with received packets. Use `sail --repeat path/to/batch.json` on the exported job. A partial trace covers only the recorded grants. The job specifies a full run. The browser also accepts a zero-based job selected at build time from a native JONSWAP batch. This enables detailed inspection of a failure without storing every trajectory.
- The graphics-free Rust runner distributes whole jobs as workers become free. Select `--bins 16`, `32` or `64` for 64, 128 or 256 modes per system. Use `--gamma` for wind-sea enhancement and `--swell` to add the independent preset. Saved v1 jobs without a `jonswap` member and the explicit `--legacy-waves` option retain the coarse study spectrum. See [comparison and browser checks](analysis/browser.md).

For a separate debug view, open `replay.html` locally after `--replay`. Orbit the camera, play or scrub. Read the estimated heave against vertical motion of the centre of gravity (CG). In `results.json`, inspect `trace.frames[].forces_flu` for newtons and newton-metres about CG, `command` versus achieved angles, and `trace.received` for the exact delayed packet stream. The Rust runner reads v1 batch JSON on stdin and writes an ordered array on stdout. For a custom case pass one `jobs[i].scenario` object via `--scenario-file`. Repeating a saved batch checks current native inputs and compares jobs, metrics and traces if adjacent results exist. Host time is excluded. Batch mode omits frame histories. Reproduce a trial by its scenario, policy, seed and bracket in the saved job, selecting trace for inspection.

## From the model to the loads

[Inputs](../../models/configurations/sailing-loop.sysml) and the [applicable mass analysis](../../models/analyses/configuration-mass.sysml) are resolved by the pinned OpenSysML service. Geometry, CG, mass and the bank are design estimates. The declared transient coefficients, assumed symmetric rotating foil, actuator, motion and sensor parameters have **no Blue Dog calibration**. The inherited [monitoring study](../../models/configurations/wave-monitoring.sysml) supplies provisional air/water properties, coefficient scales and sample limits, not its hull or motor.

New JONSWAP trips use the [equipment budget](../../models/configurations/upwind.sysml) and [component meter](src/river/power.rs). Saved jobs without `power`, legacy waves and historical search protocols keep their constant allowance. See [loaded rate and energy study](analysis/upwind.md) for assumptions and validation.

To [isolate ship control power](analysis/state_power.md), add `--dynamic-power` on a V2 economy run. To change how the controller responds to disturbed motion, add `--low-power-control damped` or `--low-power-control adaptive`. The switches are independent. Leaving both off retains the reference meter and pilot. From the repository root, use fresh output folders.

```sh
uv run python -m tools.boat_analysis.cli sail rough --policy economy --drive-rate 1.45 --step-ms 10 --dynamic-power --low-power-control adaptive --browser --output build/analysis/sailing-loop/power-live
uv run python -m tools.boat_analysis.cli sail beat --policy economy --drive-rate 1.45 --step-ms 10 --dynamic-power --replay --output build/analysis/sailing-loop/power-replay
uv run python -m projects.sailing.analysis.state_power --workers 6 --output build/analysis/sailing-loop/state-power
```

Inspect `metrics.dynamic_power.wh` divided by elapsed hours for mean demand. `watts` holds the last interval and `peak` retains simultaneous channel maxima. Compare `state`, `drives` and their sum `scoped` separately from `bus` and `battery`. The [electrical model](analysis/drive_energy.md) flags insufficient torque, current and voltage without altering the shaft trajectory. The [control study](analysis/low_power_control.md) covers the optional board builds. CPU activity estimates leave the 4 MHz bench clock and actual control grant scheduling unchanged.

```sh
uv run python -m tools.boat_analysis.cli sail beat --policy upwind --drive-rate 1.45 --step-ms 10 --held-out --browser
uv run python -m tools.boat_analysis.cli sail beat --policy upwind --drive-rate 0.25 --solar --sun-elevation 45 --sun-azimuth 180 --irradiance 600 --step-ms 10 --browser
```

The upwind option selects trial 105 and uses the shaft rate in rad/s under load. Explicitly set the rate to reproduce a study point. In **Trial setup** change the rate, sun and guidance. In **Telemetry** compare component bus watts and cumulative Wh, area in shadow and energy lost. Each trace frame and the final metrics carry `power`. Positive battery W means withdrawal including losses. Solar is a hypothetical deck installation disabled by default. Solar azimuth in degrees goes clockwise from north. Irradiance is direct normal W/m². No station holding, dock, thermal or measured current model.

Build with `--features board,upwind` in place of `--features board` to link the bench fixture for policy word zero at 0.85 rad/s. It uses the same estimator, controller, monitor and observation interface as the host. Its status packet must supply measured stored energy. The electrical and shadow calculations live in the simulator. The bench requires V2 observations with the existing mission words and startup rules.

### Energy-aware actuation

Use `--policy economy` for [energy-aware control](src/energy.rs) with the predictive navigator. Both use the same reversible wing, tracking sensors and motor model. The command below uses the study's loaded speed and no solar. In **Trial setup** switch to **Predictive passing + route return** for the same starting conditions without command shaping.

```sh
uv run python -m tools.boat_analysis.cli sail beat --policy economy --drive-rate 1.45 --step-ms 10 --held-out --browser
uv run python -m projects.sailing.analysis.actuator_energy --workers 12
```

The [paired study](analysis/actuator_energy.md) compares wing plus rudder Wh divided by elapsed hours. Supply a fresh `--out` directory for a second run. Look at `lostCellIDs`, `newHazards`, `terminal` and `meanLongestGapS` alongside `drivesW`. The optional `--features board,economy` bench build uses 1.45 rad/s on policy word zero. Below 0.85 rad/s the control stage passes the predictive commands through unchanged. These fixtures leave startup authority and the default build unchanged.

### Predictive passing and return

Use `--policy predictive` on a new transverse-wing job, or select **Predictive passing + route return** in the browser. The first command runs a crossing. The second opens a previously difficult overtaking case after the [paired traffic study](analysis/predictive.md) has generated its batches.

```sh
uv run python -m tools.boat_analysis.cli sail crossing --policy predictive --drive-rate 1.45 --step-ms 10 --held-out --browser
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/passing-review/retained/predictive-batch.json --job-index 131 --browser
```

The optional `board,predictive` bench fixture uses 1.45 rad/s and the existing policy word zero. Traffic decisions use only delivered scans and estimated motion. The 28 s trajectory approximation is specific to the eastbound study. Leave the boundary, safety and servo guards enabled. See [packet regressions](tests/predictive.rs) for both passing sides and scan loss.

### Dynamics and coordinate frames

1. World coordinates are local east, north, up (ENU), metres. This is synthetic water with zero mean elevation, no chart origin or surveyed depth. Internally the right-handed hull axes are forward, port, up (FLU). Angles increase from east towards north. For a point at body offset r, velocity is CG ground velocity plus the rotated cross product of angular velocity and r. Subtract that velocity from wind at the moving rig or from current plus local wave velocity at each submerged foil. The sideways component is what produces leeway resistance and changes the rudder's local incidence.
2. [Foil loads](src/river/plant.rs) use horizontal relative flow u and incidence α of the incoming flow relative to the chord. Lift coefficient is the limited half-slope times sin(2α). Drag adds profile drag, induced drag CL²/(π e AR) and a broadside sin⁴α term. Multiply the along-flow drag and perpendicular lift by ρ A |u|² / 2. The symmetric surrogate loses lift broadside. It cannot predict separated flow, ventilation, hysteresis or the final rig's polar. Keel and rudder use immersed span fractions. Forces at offsets produce moments r × F. Steering sign is chosen for positive yaw with forward motion.
3. The trimmed waterplane has six wall-sided columns centred about the model CG. Effective equilibrium draft is mass divided by water density and effective waterplane area. Each column displaces area times local depth clipped between dry and deck immersion. Its vertical force acts at the wetted centroid. Roll and pitch change both immersion and lever arms. Hull damping is axis-wise quadratic relative drag, linear heave and angular damping. Deck contact flags extrapolation. No trapped water, breaking, slamming, capsize recovery or measured response operators are represented.
4. With uniform current, use through-current body velocity v, body angular velocity w, diagonal effective mass M and inertia I. Body acceleration is M⁻¹(F − w × Mv). Angular acceleration is I⁻¹(τ − w × Iw − v × Mv). Rotation uses a normalized quaternion exponential. Midpoint integration advances all six axes, stored energy and first-order rate-limited actuators. A disabled drive holds position and a jam freezes the achieved sail angle. Added translation mass and radii of gyration are hypotheses. See [Fossen's marine craft equations](https://www.fossen.biz/html/marineCraftModel.html) for the more general coupled formulation. This implementation has no measured off-diagonal inertia or radiation memory.
5. [Water](src/river/world.rs) drives each column and submerged foil. A crest under the bow can increase pitch moment while the wave velocity also changes the rudder incidence. These effects need the same phase at different locations. Gusts use two bounded harmonics and a spatial phase. Indexed SplitMix64 draws isolate wave phases, gusts and observation errors.

### Comparing mast locations

The [IC-01 sizing geometry](../../models/archive/gorge/ic01.sysml) gives [NR-01](../../models/archive/gorge/nr01.sysml) two distinct coordinates. Hull x is forward from midships. The mast is at −0.148117 hull lengths, or 17.8 cm aft of midships and 15.2 cm aft of the estimated mass centre. On the 1.20 m hull this is 42.2 cm forward of the stern. The separate 0.523842 fraction locates the pivot within the 41.3 cm wing chord. See the [existing geometry convention](../../tools/boat_analysis/geometry/vessel.py) and the plan view under **Telemetry**. Both views use that chord fraction. The symmetric section, deck fittings and mounting clearance are illustrative.

The [steady sizing calculation](../../models/libraries/marine/sailing.sysml) includes the sail lever, aerodynamic moment about the mast and rudder side load. In the transient model the wing force acts at a moving centre of pressure. The existing lever from mass centre to mast contributes its usual cross product. Add a yaw moment of `chord × (0.5 − pivot + scale × CP) × (cos(trim) Fy − sin(trim) Fx)`. The signed CP displacement from midchord follows [Li et al., equations 5.2 and 5.6](https://doi.org/10.1017/jfm.2022.89). It tends toward the incoming edge at low incidence and toward midchord broadside. The wing is a symmetric proxy. The thin-plate measurements motivate the lever alone. The steady wing polar, stall behaviour and hinge loads still need independent comparison. Old jobs without a rig record and explicit legacy-wave runs retain the earlier point load at the mast.

Use **Trial setup → Rig layout** to compare the packaged trial, NR-01 and mast-only positions at the same seed. **Telemetry** shows the geometry. The trial also moves the rudder and changes the wing pivot. The mast-only options retain the original appendages and pivot. The rendered antenna posts are illustrative and move to the opposite end to clear the wing. A layout file is rederived from the live grid and mass inputs. A stale or inconsistent selection fails. Native batches carry the reference configuration plus an optional per-job rig, so the controller receives the same sensor interface throughout. See the [paired search, results and limits](analysis/rig.md).

### Comparing wing sections

Use the [section study](analysis/section.md) for the reproducible search, matched runs, true-scale diagram and limitations. For the leading trial run

```sh
uv run python -m tools.boat_analysis.cli sail rough --swell --step-ms 10 --rig projects/sailing/analysis/rig-selection.json --camber 0.5 --browser
```

**Trial setup → Wing section** switches between the symmetric proxy and eleven CAD camber scales from 0.5 to 1.5. **Telemetry** shows the current plan, enlarged section, pivot, incidence, Reynolds number and use of the load table. Use `--section-stress` with `--camber` for the adverse coefficients. No section argument starts the original approximation. A saved job with a v1 section includes its normalized shape and both tables. The [mesh and section view](replay/section.mjs) use the same points. The 3D profile is extruded vertically. The caps and mounting hardware imply no structural fit.

The [section adapter](../../tools/boat_analysis/optimization/section.py) maps CAD X forward and CAD Z to starboard at zero trim. Each shape point stores chord fraction and the two ordinates positive to port in chord units. The [Rust evaluator](src/river/section.rs) projects relative flow onto the wing chord and its port normal. Negative chordwise flow selects edge 1. Table incidence is atan2 of negative normal flow and absolute chordwise flow. Rows carry degrees, signed lift multiplying up cross flow, drag along flow and yaw moment about midchord. For dynamic pressure q, area S, chord c and signed normal force F, add c × (q S CM + (0.5 − pivot) F) to the moment of the force at the mast. The table replaces the proxy force and moment together.

Inspect `trace.frames[].forces_flu.section` and `metrics.section`. The table has full weight inside the incidence, lift, Reynolds and heel limits. Outside, cubic smooth steps reduce its weight to zero by the outer incidence samples, twice the heel or lift limit, or zero Reynolds number. The remainder uses the approximate force and moving pressure centre described above. The counters sample at 100 ms. Blending is a numerical assumption. The static optimizer uses only in-policy values. The archived grid has no thickness axis and no measured separation, viscous drag or mast interference. The controller receives no coefficients or true airflow.

### Running a complete wing installation

The [reversible crescent study](analysis/crescent.md) constrains the shaft to midchord on the mean line. The two halves match fore and aft. Each physical edge can lead. The archived [pivot study](analysis/wing.md) and NR-01 reference use the Simulation dock’s own isolated solver instance. Switching focus resets the experiment. A trial has no access to command dispatch.

```sh
uv run python -m tools.boat_analysis.cli sail rough --wing projects/sailing/analysis/predictive-selection.json --step-ms 10 --swell --browser
```

Open the generated `sail.html`. The installation locks the rig and section together. Choose a different sea or fault, then export a job and run `uv run python -m tools.boat_analysis.cli sail --repeat exported.json --replay` for a native replay. Omit `--browser` for a headless run. A changed model or mismatched source fingerprint requires regenerating the selection.

For a v2 installation `encoder` is the measured shaft angle in radians and `sail` is the physical angle used by the force law and the renderer. The trial sets encoder zero across the boat, with physical angle π/2 + encoder and the same ±1.57 rad stops. The longitudinal comparison sets zero along the boat and uses the previous trim with the same revised steering gains. Both run the [shared controller](src/guidance.rs). For a link check use `cargo build --locked --release --no-default-features --features board,crescent --bin u575 --target thumbv8m.main-none-eabihf` from this package. The ordinary board build retains its existing trim. Confirm mechanical indexing, sweep clearance, stop locations and sensor polarity before considering the transverse setup for hardware.

The installed section carries an extra offset y in chord units, positive to port. Add c × y × axial force to the midchord translation above. The shaft lies on the mean line. The solver, mesh and section view use this offset. The plant updates mass and centre of gravity at zero trim, holds inertia radii fixed and assumes a drive that holds position under overload. The archived search uses an allowance. New metered jobs estimate blocked drive demand separately. See the study for the separate torque, speed and electrical checks.

## How to read the water

The [1973 JONSWAP report](https://airsea.ucsd.edu/wp-content/uploads/sites/10/2019/10/Jonswap-Hasselmann1973.pdf) motivates a peaked wind-wave spectrum. Here Hs and intrinsic peak period Tp are prescribed, independent of the wind. Using the shape for a second swell is a sensitivity experiment. It infers neither fetch nor a Columbia River swell climatology. [Spectrum](../../models/configurations/sailing-loop.sysml) binds provisional settings. The default crossing swell has Hs 0.12 m, Tp 5 s and propagation −0.52 rad. Zero height explicitly selects calm for that system.

For intrinsic frequency f in Hz, set r = f Tp. The relative density is r⁻⁵ exp(−1.25 r⁻⁴) γ^b with b = exp(−0.5 ((r − 1)/s)²). Width s is 0.07 below peak and 0.09 above. Raising γ from 1 to 3.3 concentrates energy near the peak at fixed variance. Sample log-frequency cells over 0.55–2.5 times peak. Each direction takes a different rotating subcell midpoint to reduce phase locking. Multiply density by r for the logarithmic measure and by cos(Δθ)^n on the forward half-plane. Four angular midpoints at ±22.5° and ±67.5° and n = 4 are deliberately coarse. Each realized weight w gives a = Hs √(w / (8 Σw)). Thus Σa²/2 = Hs²/16 per system. Stream 1 supplies local sea phases, stream 3 supplies swell. Their variances add in expectation. A short trace need not have that variance. The older trial uses four linear midpoints over 0.7–1.6 times peak and three fixed direction weights.

Intrinsic angular frequency σ = 2πf gives deep-water |k| = σ²/g. Earth frequency ω = σ + k·current. Reject a component if the along-wave ground group speed reaches zero or reverses. Height sums a cos(k·x − ωt + φ). Slopes use −a k sin of that phase. Orbital velocity uses a σ exp(|k| min(z,0)) times horizontal propagation direction times cosine and vertical sine. The acceleration uses the intrinsic material derivative. The solver has no depth transformation, shoaling, refraction, breaking or measured validity at high steepness. Use motion and deck-contact diagnostics to identify extrapolation. Calibrate the band, enhancement, spread and separate systems against synchronized gauge arrays and measured current, then compare held-out spectra and hull response.

## Rendering and time

The [browser adapter](src/river/browser.rs) and native runner use the same integration, dispatch, estimation, collision and scoring code. The UI requests elapsed milliseconds. Rust returns a snapshot at the first reached integration boundary. No wall time enters physics. Each v1 frame stores elapsed ns, centre of gravity in east/north/up metres, forward/right/down axes in that frame, joules, achieved angles and actor position. Commands and packets use ms. The [Three.js scene](replay/river.mjs) converts the hull basis to forward/port/up, querying the [same realized coefficients](replay/surface.mjs) at the returned time. A separated cosine addition formula evaluates a nonuniform mesh. Its centre vertex is checked against the Rust hull-point elevation. Float32 upload, triangle interpolation and spatial undersampling at distance limit visible detail. The check covers submitted heights, without GPU pixel parity or optical calibration.

The illustration uses procedural hills and trees, a wing surrogate, sun and sky shading, shadow maps, planar reflection, cosmetic surface roughness and foam. Only the specified straight banks and actor envelopes participate in collision checks. For higher realism, replace illustrative terrain with licensed registered terrain, measure sky and water radiance and compare synchronized images. The C++ sensor renderer can consume the same field and exposure-time pose through the [sensor contract](../../models/verification-system/interfaces.sysml). No rendered image feeds the controller.

## Execution and replacement boundaries

[Platform V1](src/lib.rs) supplies a monotonic grant and due packets, then receives the command and retained record. At each boundary capture, deliver due packets sorted by arrival and channel, run control every 100 ms, score and integrate. Nominal steps of 20, 10 or 5 ms split at 50 ms capture boundaries. A 100 ms completion overrun inhibits dispatch. Commands expire at 150 ms. Host time is diagnostic only. The [hardware fixture](src/u575.rs) uses SysTick assuming a 4 MHz reset clock and a single producer 32-slot bench mailbox. The producer must never lap the consumer. Write the seven config words and the mission key last. TX serial publishes completion. This is a memory transport for bring-up, with no authenticated arming, actual sensor buses, PWM, persistent storage, board clock verification, modem or watchdog integration. Reset waits for a new bench mission. The application can restore an explicit record and fails closed without one.

New voyages and the STM32 bench use **V2 sensor packets** with the [navigation filter](src/navigation.rs). The platform mailbox and batch schema stay at version 1. Use `sail rough --navigation legacy` to select the simplified V1 observations on the host or browser. Older saved jobs without a navigation choice retain V1. The [navigation review](analysis/heave.md) gives the model bindings, matched comparison, timing and error definitions.

| V2 channel | Capture / latency | Observation and units |
| --- | --- | --- |
| GNSS | 2 Hz / 200 ms | east and north in m, east and north velocity in m/s, up in m, up velocity in m/s |
| IMU | 20 Hz / 30 ms | angular rate in rad/s and specific force in m/s², each in body forward-left-up axes |
| Magnetic | 5 Hz / 100 ms | three field components in µT, body forward-left-up |
| Wind | 5 Hz / 100 ms | apparent incoming angle from bow to port and speed |
| Status | 10 Hz / 50 ms | stored Wh, achieved sail/rudder rad, affirmative test permission |
| Scan | 2 Hz / configurable, normally 300 ms | zero to two range, ENU bearing and relative ENU velocity tuples |

[Sensor emulation](src/river/sensors.rs) uses bounded triangular errors. Track detection probability multiplies visibility, a bearing factor and Gaussian range falloff divided by a wave-height penalty. Boat, kayak and debris scales are 1, 0.72 and 0.42. Empty scans, spurious tracks and service loss differ. The baseline scene has one actor. An optional [traffic file](analysis/contact-crossing.json) adds a second actor or changes availability, occlusion or return order. Both paths receive at most two returns and no actor identity. Relative velocity is a noisy sensor surrogate. No images are processed.

The [receiver](src/observation.rs) rejects bad epochs, order, payloads and ages. V2 couples position, velocity, orientation and sensor biases in a 15-state error covariance. A bounded history permits delayed magnetic and GNSS corrections. V1 retains scalar position filtering and complementary heading. It receives solved attitude and gravity-compensated acceleration at the centre of gravity from the previous integration midpoint. V2 evaluates specific force from loads at capture and corrects for mounting offset and gravity in firmware. Both paths independently time and qualify the estimated vertical motion. An unavailable estimate carries no evidence of calm water.

Compare `metrics.guidance_error` at control grants on both paths and `metrics.navigation` at the matched inertial capture on V2. The `metrics.heave` version 2 score uses distinct matched captures and counts missing estimates. Historical `heave_rmse_m` without a version used a different time reference. No incoming-wave prediction or hardware calibration follows from the trial.

The optional [V2 estimator comparison](analysis/estimation_trial.md) keeps the same sensor configuration. From the repository root, try

```sh
uv run python -m tools.boat_analysis.cli sail beat --policy economy --drive-rate 1.45 --held-out --estimation-trial --replay
uv run python -m tools.boat_analysis.cli sail crossing --policy economy --drive-rate 1.45 --swell --estimation-trial --traffic-file projects/sailing/analysis/contact-crossing.json --browser
uv run python -m projects.sailing.analysis.estimation_trial --workers 6 --output build/analysis/sailing-loop/observer-test
```

The saved `estimation_trial` switch selects a [wave response model](src/wave.rs), [contact tracker](src/tracker.rs) and [current and leeway fit](src/current.rs). Use predictive or economy control to exercise the tracker. The forecast and current are diagnostic only. Missing current and leeway mean unavailable. Inspect `metrics.current`, `metrics.forecast` and `metrics.contact_estimation` together with `current_match`, `forecast_matches` and `contacts` in the recorded frames. A V2 baseline with an empty traffic object enables the same tracking diagnostics for comparison. Repeats retain the saved selection and traffic. For the optional STM32 bench comparison build with `--features board,economy,estimation-trial`. No installed sensors, new packet channels or board timing are assumed.

[Guidance](src/guidance.rs) accepts only belief, intent and tack side. A research planner can replace the heading function, or a feedback candidate can replace the angle proposal. Invalid proposals fall back independently. Keep training and model selection offline, freeze weights before held-out evaluation and budget inference separately. No learned weights ship here.

To [separate the estimator effects](analysis/estimator_effects.md), use independent V2 selectors. An omitted family stays on its baseline. The original `--estimation-trial` still enables the three original experimental families together. Choose either that switch or individual selectors when creating a job. Saved jobs retain their selection on repeat.

```sh
uv run python -m tools.boat_analysis.cli sail rough --wave-estimator monitor --replay
uv run python -m tools.boat_analysis.cli sail crossing --policy economy --drive-rate 1.45 --tracking-estimator guarded --current-estimator trial --wave-estimator monitor --browser
uv run python -m projects.sailing.analysis.water_speed_trade --output build/analysis/sailing-loop/water-speed
```

| Selector | Choices | Scope |
| --- | --- | --- |
| `--wave-estimator` | `baseline`, `trial`, `monitor` | Monitor publishes the trial estimate while the economy controller uses baseline heave. |
| `--tracking-estimator` | `baseline`, `trial`, `guarded` | An explicit nonbaseline selection requires predictive or economy control. See the [traffic confidence study](analysis/tracking_confidence.md). |
| `--current-estimator` | `baseline`, `trial` | Trial logs conditional inference. The [water-speed instrument comparison](analysis/water_speed_trade.md) is a separate host-only replay. It adds no telemetry channel or board device. |

The line follower chooses a feasible track or a close-hauled heading. The alternative searches 25 pairs of 14-second legs under three correlated wind offsets, penalizing switching and worst-case endpoint error. An assumed speed proxy replaces expensive forward solves. It lacks a current predictor and calibrated scenario weights. Tactics holds a committed heading until within 0.23 rad or a timeout after 18 s. Trim follows apparent wind with reduced incidence during jibes or high heel. Heading feedback combines proportional error and rate damping. A 60-second lateral boundary projection uses a supplied strip and margin. Collision response uses 28-second closest approach, an 8 m trigger and a held course change. These trial heuristics cover neither arbitrary exclusion polygons nor all vessel responsibilities under [Inland Rule 8](https://www.navcen.uscg.gov/sites/default/files/pdf/navRules/Handbook/Nav%20Rules%20Handbook_Corrected_08-12-2024.pdf#page=26).

## Calibration sequence

Weigh the instrumented boat and locate CG, use a pendulum for inertia and record heel versus applied moment and heave/roll/pitch free decay. Fit restoring slopes and damping before fitting propulsion. Tow at several speeds and leeway angles with synchronized force, water speed and attitude. Measure both-tack sail loads and rudder steps with mast wind, GNSS, servo position, current draw and a common clock. Use independent wave gauges, reference position/attitude and labelled traffic to fit wave transfer, sensor delays, false alarms and missed-track rates. Preserve raw logs, calibration version and dropout flags. Split by day and encounter before fitting. Compare held-out phase, force residuals, maneuver completion, drift and sample quality against an independent water reference. Recheck steady force closure against the configured sailing solver before extrapolating any transient result to the Columbia.
