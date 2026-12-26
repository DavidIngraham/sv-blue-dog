# Inspect the SC-01 H1 hull family

The [outer hull](../cad/H1/README.md) is an editable SolidCraft parent. These checks compare the selected load, the independent CAD loft and the simulator's reduced geometry. All outputs are local studies. They are unsuitable for authorizing manufacture or deployment.

## Repeat the Gorge comparison

Use the prepared model, the [sailing toolchain](../../../simulation/README.md) and the [SC-01 CAD exchange environment](../candidates/reference/cad/README.md). Put the isolated CAD directory on PYTHONPATH, supply a C compiler via CC and use a fresh output directory. The checked-in head and hull tables are inputs. With the same checkout and native binary throughout, run the following commands in order.

```sh
uv run python -m projects.vessel.assembly.analysis.sea_trial --out build/analysis/gorge-run --workers 12 --seeds 8
uv run python -m projects.vessel.assembly.analysis.gorge_checks build/analysis/gorge-run
uv run python -m studies.sailing.gorge build/analysis/gorge-run --cross
```

The first command ranks twelve combinations on four seeds and runs eight independent seeds per comparison. The second checks the exported geometry, independent righting moments, resolution and stock firmware response. The last command adds the two crossed passage configurations, checks matched seeds, leg permissions, carried state and battery accounting, then replaces the [review summary](../../../../studies/sailing/gorge.json) and [single-leg rows](../../../../studies/sailing/gorge.csv). Omit `--cross` to package an already completed directory again. Use [the study](../../../../docs/simulation-studies.md#which-rig-would-i-test-in-the-gorge) to interpret these virtual results.

For a cross-platform check, build the site and run `node studies/sailing/gorge_web.mjs build/analysis/shore/research/solar.html build/analysis/gorge-run` from the repository root. The [web replay](../../../../studies/sailing/gorge-web.json) records both executable hashes, single-leg results and the first observed differences in one same-input trace. The comparison expects the retained native runs, the eight confirmation seeds and the selected rig. Wind rejection, tacking and sampling decisions can diverge as rounding differences accumulate.

After a geometry change, export the full-height reference first. To export the alternate assembly call `prototype.build(output=prototype.OUT / "Span960", span_m=span)` with `span` from `BlueDogScienceHull::gorgeCandidate.spanM`. Rebuild the displacement cells with `uv run python -m projects.vessel.assembly.analysis.sea_geometry`. Rebuild the local velocity table with `uv run python -m projects.vessel.assembly.analysis.head_flow` and g++ on PATH. Review the free-flow, mesh and gap sensitivity checks before rerunning the study.

## Compare H1 steering

Use the prepared checkout and the [sailing toolchain](../../../simulation/README.md). Choose a fresh directory. Run the audit on the same checkout and model.

```sh
uv run python -m projects.vessel.assembly.analysis.steering build/analysis/SC-01/control-trial
uv run python -m projects.vessel.assembly.analysis.steering_audit build/analysis/SC-01/control-trial
```

Read [the study](../../../../docs/simulation-studies.md#when-does-steering-save-energy) alongside `summary.json`. The study writes the parent, ordered input batch, results and provenance with hashes and the runtime revision. The sibling audit JSON pairs outcomes by route, seed and controller and evaluates the native sortie rule separately. The audit assumes an equally expensive return solely to challenge the low-energy start. The simulator has no return planner.

Use the [H1 trial](../../../../models/science/hull.sysml) with the shared [electrical sensitivity](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/verification-system/drive-energy.sysml) and [hinge and friction inputs](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/configurations/upwind.sysml). Only the motor constants and efficiencies, disabled draw, hinge, friction and motion threshold transfer. H1 specifies active holding and enabled bias. The legacy service allocations carried in the drive record do not contribute to pack withdrawal. The two power partitions in each axis overlap. Sum moving, holding, stalled and disabled, or sum mechanical output, transmission loss, winding heat, conversion loss and electronics. Never add these two totals.

## Compare the crescent and the two drives

Use the same prepared checkout. The first command needs the isolated OpenVSP 3.54.0 environment and writes both mesh levels, the two edges, solver files and the grid. The [H1 polar fixture](h1-polars.json) is the compact solver output used in the regression test. The [study](../../../../docs/simulation-studies.md#can-a-faster-wing-cost-more-per-reading) uses the nominal fine grid. The signed NR-01 mass, battery and installed wing remain separate.

```sh
uv run python -m projects.vessel.assembly.analysis.polars build/analysis/SC-01/h1-polar
uv run python -m projects.vessel.assembly.analysis.coupled build/analysis/SC-01/coupled-01 build/analysis/SC-01/h1-polar/polars.json
uv run python -m projects.vessel.assembly.analysis.sea_checks build/analysis/SC-01/coupled-01 build/analysis/SC-01/seas-01
uv run python -m projects.vessel.assembly.analysis.steering_report build/analysis/SC-01/coupled-01 build/analysis/SC-01/seas-01 build/analysis/SC-01/steering.html
```

Choose fresh directories. To repeat without solving, pass the reviewed fixture as the last argument to the second command. The driver checks the H1 planform, native panel plan, paired edge tables and shaft placement. Use the solver files for an independent geometry and mesh review. Read each summary with its batch, the run provenance and the following comparisons.

| Directory | Change |
| --- | --- |
| reference | Original H1 transverse foil and analytical drives |
| polar | H1 crescent, shaft offset, 1.45 rad/s loaded wing and 2.25 Nm governor, analytical drives |
| servo | Same crescent, both V2 electromechanical drives and wing health reports |
| coupled | Add four strips per underwater foil and relative acceleration of added mass |
| reference_swell, servo_swell, swell | Add the same independent wave system to reference, servo and coupled respectively |
| refined | Double the strips for the first two swell seeds per course |

The [V2 drive](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/sailing/analysis/worm_assembly.md) uses the 3268G018BX4 motor and 108 to 1 transmission on both axes. It retains the 35 ms speed loop tuning and its original nominal inertia compensation. [H1 assumptions](../../../../models/science/hull.sysml) set the actual shaft inertias and the rudder torque ceiling. The helm has local protection and the pilot sees its encoder. Only the wing has the extra health telemetry. The model does not establish hardware fit or operation with a backdrivable 2804.

Use the native worm and helm_drive records for individual 1 ms peaks, sleep, wakes, inverter losses and magnetic energy. The simultaneous drive peak uses the hull step average. A step flagged as stalled contains at least one interval without observed encoder progress under demand. It does not establish a jam. For these drives the meter combines wake with electronics and positive magnetic storage with conversion. The additional bias test adds 48 mW per active controller to the V2 profile. The separate direction study uses two seeds per course with the same wind sea and rotates only the swell.

## Check heel control and survey routing

Start from a prepared model and fresh output paths. The optional first command rebuilds the eight VSPAERO cases in the isolated solver environment. Compare its flow.json against the [compact grid](h1-flow.json) used with [the two reference meshes](h1-polars.json). The remaining commands run the [survey study](../../../../docs/simulation-studies.md#can-heel-control-improve-coverage), verify result hashes, export the CSV and render an offline course comparison.

```sh
uv run python -m projects.vessel.assembly.analysis.flow_grid build/analysis/SC-01/flow-01
uv run python -m projects.vessel.assembly.analysis.survey build/analysis/SC-01/passage-01
uv run python -m projects.vessel.assembly.analysis.survey_report build/analysis/SC-01/passage-01 build/analysis/SC-01/passage.csv
uv run python -m projects.vessel.assembly.analysis.survey_view build/analysis/SC-01/passage.csv build/analysis/SC-01/passage.html
```

The [trial inputs](../../../../models/science/hull.sysml) apply to the coupled H1 configuration with two worm drives and four strips per underwater foil. Each ordinary block contains eight draws on each of four courses, first without and then with independent swell. Use the same draw across pilots. The original arm repeats adaptive with the earlier aerodynamic model. All other arms use the expanded model. Heel adds tilt control to adaptive. Survey also prioritizes settling and considers heading offsets. Selective uses the survey logic except when the estimated wind comes from more than 2.35 radians off the route, where adaptive retains control.

The passage pilot adds short intervals of reduced wing load on upwind tacks. I used the first six upwind swell draws for development. The holdout uses seeds 7521–7524 per course in swell for adaptive, heel, survey, selective and passage. The fine block repeats seeds 6521–6522 at a 5 ms hull step. Fault trials include low battery, a crossing and losses of sensors or control. Keep each block separate. Use the candidate and provenance files with the matching jobs and results. The quick option (`--quick`) exercises only two ordinary draws per course without swell and cannot supply the full report. Use `--legacy` only to reproduce the earlier seven standalone arms without leg checks.

### How are legs released?

The [supervisor](passage.py) calls [AdmitSortie](../../../../models/science/mission.sysml) before releasing each 55 m segment. In this experiment the reach, watch, retrieval team, vessel and operator are assumed ready for each release. Inspect the input snapshots and refusals in each admission file. Only released jobs go to the sailing runner. The runner checks the budget and lifetime, starts from the authorized charge and adds the home allowance to the controller's reserve threshold. The planning file defines the synthetic pack and time envelope. A time limit bounds expenditure and cannot establish headway.

Only the main swell block adds home legs. Match by pilot and outward course, with 2000 added to the outward seed. The home trial rotates wind, current and the two wave directions into the return frame and uses the remaining charge. Motion, estimator, actuator temperature and wave phase restart. It assumes the turnaround has already happened. After a successful outward leg the remaining journey is the home segment itself, so the additional return allowance is zero. Each attempted leg incurs its simulated pack cost. An incomplete or refused return earns no completed round trip. The CSV reports both legs together in combinedWh and counts only fully sampled outward lines followed by a return in completeReturned. The deniedReserve column in each aggregate fault row records low-charge starts refused before simulation.

In the CSV, use either the all row or the individual courses. The settled count requires the preceding second to pass every gate at every hull step. SettledCells counts each section once per attempt and settledFull requires a finish with all six sections. Costs charge every attempt in the row. Blank ratios have zero qualifying outcomes. The original instantaneous counts remain available as eligible and full. None of these counts establishes acceptance of a science observation.

### Check endpoint trim, tack recovery and return headway

Use a separate output directory for the three-way comparison. The selective and interval pilots retain their energy-only releases. The approach pilot uses endpoint intervals, a bounded wing response during slow tacks, transit steering on the way home and the additional headway check.

```sh
uv run python -m projects.vessel.assembly.analysis.survey build/analysis/SC-01/approach-01 --approach
uv run python -m projects.vessel.assembly.analysis.survey_report build/analysis/SC-01/approach-01 build/analysis/SC-01/approach.csv
uv run python -m projects.vessel.assembly.analysis.survey_view build/analysis/SC-01/approach.csv build/analysis/SC-01/approach.html
```

Each forecast file contains the planning jobs and their ground speeds. The supervisor uses the same course forecast across otherwise identical release conditions. The outbound screen uses seeds 12501–12504 and the home screen uses 14501–14504. Forecasts assume nominal health and no encounter. The separate adverse-current probe changes the downwind course to a 1 m/s following current, which opposes the return. Its admission records are outside the ordinary score.

Both the main swell and additional four-draw blocks include home legs. The first four ordinary upwind draws were used for endpoint development. The additional return draws were also exercised during development and are a repeatability check. The two home policies differ in sampling and steering as well as tack assistance. Do not attribute the return difference to a single change. The CSV counts each turn that received assistance once, regardless of how many commands changed within it.

### Repeat the prebuild checks

Use a prepared model and two new directories. The [trial driver](prebuild.py) reads the H1 configuration and [perturbations](../../../../models/science/hull.sysml) through OpenSysML. The [case selector](bench_cases.py) checks the hashes of the run files before exporting the report and two simulated histories.

```sh
uv run python -m projects.vessel.assembly.analysis.prebuild build/analysis/SC-01/prebuild-01
uv run python -m projects.vessel.assembly.analysis.bench_cases build/analysis/SC-01/prebuild-01 build/analysis/SC-01/bench-01
```

Each survey case repeats seeds 24601–24612 on the upwind line. Each home case uses the battery state after a separate downwind line and the reciprocal seeds 26601–26612. The return probes use the original forecast seeds. The hidden perturbations apply only after release. An error of 0.15 m/s reduces the following current from 0.16 to 0.01 m/s. An error of 0.30 m/s reverses it to 0.14 m/s against the boat. The wing scale multiplies force and moment together at fixed mass and geometry. Disabling assistance suppresses only the neutral command during tacks. All trials retain the safety checks and deadlines.

Read summary.csv with legs.csv, the admission and forecast records, candidate.json and provenance.json. The survey and home rows describe different legs. The spent energy includes failed attempts up to termination. The missed forecast count includes a failure to finish or achieved progress below the derated forecast. A finish and full section coverage are separate outcomes.

Open index.html in the second directory for the matched comparisons. In loads.csv, rows for the same leg, seed and time can satisfy several selection criteria. The table selects extrema during sailing and tacking and both incoming edges inside and outside the nominal range. In tacks.csv, relative time zero marks the first intervention of the assisted turn with the largest absolute shaft torque at intervention for each leg type. The windows include up to five seconds before intervention and 18 seconds after it. They can include subsequent maneuvers.

Each row samples the simulated boat before the next motion step at 100 ms intervals. Positions are metres in the route frame. The airflow and force vectors use body coordinates with x forward, y port and z up. Air velocity points in the direction air travels. Shaft torque is signed about the up axis with the mast lever arm removed. Chord angle and shaft encoder angle use different zeros. The yaw rate field is the body z rate. The requested angle is the new command and pack Wh is remaining charge. The [bench plan](../../../../docs/validation-plan.md#which-wing-measurements-come-first) describes what to measure independently. These exports are simulation inputs for test planning and carry no physical qualification.

## Reproduce the paired comparison

Start with the repository's prepared model and the [sailing replay dependencies](../../../simulation/README.md). The examples use new run directories. On Windows the viewer uses the sailing package's WSL installation of esbuild and Three.js.

```sh
uv run python -m tools.boat_analysis.cli hull --grid --cad --ticks straight rough beat --output build/analysis/SC-01/loft/H1
uv run python -m tools.boat_analysis.cli hull --index -1 -1 1 --cad --ticks straight rough beat --output build/analysis/SC-01/loft/H1-light
uv run python -m tools.boat_analysis.cli hull --step-ms 5 --ticks straight rough beat --output build/analysis/SC-01/loft/H1-fine
uv run python -m projects.vessel.assembly.analysis.check build/analysis/SC-01/loft/H1 --chord 0.18 > build/analysis/SC-01/loft/H1-static.json
uv run python -m projects.vessel.assembly.analysis.check build/analysis/SC-01/loft/H1-light --chord 0.18 > build/analysis/SC-01/loft/H1-light-static.json
uv run python -m projects.vessel.assembly.analysis.explore build/analysis/SC-01/loft/H1 build/analysis/SC-01/loft/Explore.html --compare build/analysis/SC-01/loft/H1-light
```

Open Explore.html locally. Choose values or load a row from the results. The viewer displays the numerical surface and shows a command for the chosen point. It never runs a solver or edits the model. Negative ballast room excludes a point from the tick comparison. For an alternate parent, rerun the grid and check the lightest passing index before reusing the light-hull command.

## Interpret the files

* Check the fingerprint in candidate.json against the loft in batch.json. The completion manifest provenance.json records source, executable and artifact hashes. Two timesteps of the same shape should share a candidate fingerprint.
* Compare static righting arms in metres at fixed trim. The CAD check finds the submerged centre by clipping the rotated mesh to a horizontal plane. The second estimate integrates the simulator's transverse strips in flat water. It checks the input representation independently of the Rust time integration. The longitudinal offset is a residual at constrained pitch. Free pitch may change the equilibrium significantly.
* At exactly 90 degrees a column has no vertical extent. The independent mesh still yields a lever. The static comparison leaves the second value empty. The runtime regularizes near-horizontal columns. Do not use it for an inversion decision.
* Compare terminal reason, completion time, peak tilt and tracking using the same seed. The [study discussion](../../../../docs/simulation-studies.md#what-does-the-hull-change) distinguishes numerical sensitivity from measurement.
