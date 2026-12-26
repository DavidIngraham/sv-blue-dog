# Running the SC-01-I1 encounter study

Can this installation reach a sampling line, collect usable observations and return when traffic or a fault interrupts the run? I keep the [H1 reference](../cad/H1/README.md) and use a separate [SysML trial configuration](../../../../models/science/hull.sysml) to ask that question. See the [study results](../../../../docs/simulation-studies.md#what-happens-when-the-equipment-sails-together) and [current assessment](../../../../docs/current-assessment.md).

## Fixed wing-tip wind

The [W1G assembly](../../sensors/wind/cad/up/README.md) is common to the I1 presets. The browser can inspect the same cap on H1, whose reference controller retains its simpler midspan sensor. The I1 sensor rotates with the measured shaft in the simulation. Local, undisturbed and reported velocities use forward and port body components in m/s. Check `wind_valid` before interpreting held samples. The optional firmware replay adds calibrated residuals after the timing calculation. It does not reproduce the current flow as ADC waveforms.

Run `uv run python -m studies.sailing.wind_tip` from the prepared root. It writes per-seed outcomes and input fingerprints in `build/analysis/SC-01/wind-upwind`. Compare the same installation with shear, surface layers, tip attenuation and post wake active or disabled. The PV2 seeds are 4201–4212 and the worm seeds are 6521–6526. Earlier I1 drive and return tables used the one-metre sensor assumption. Keep those results separate from the [installed wind comparison](../../../../docs/simulation-studies.md#what-wind-does-the-wing-tip-see).

## Solar candidate

The [PV2 experiment in Fleet](https://davidingraham.github.io/sv-blue-dog/fleet/?experiment=solar) and native comparison load the [deck overlay](../cad/PV2/README.md). For the original I1 experiments below, keep the gross-area panel assumption. Run from the root after preparation, choosing fresh output directories for both mission commands.

```sh
uv run python -m projects.vessel.assembly.analysis.deck_cells
uv run python -m projects.vessel.assembly.analysis.solar_mission build/analysis/SC-01/pv-train
uv run python -m projects.vessel.assembly.analysis.solar_mission build/analysis/SC-01/pv-test --winner long
```

Use the finer grid in `build/analysis/h1-solar/deck-cells.json` to compare the one-tracker electrical layouts. Keep positive hot voltage margin and compare retained summer starts at reduced production. For the second round, rank by completed upwind legs, then lowest total net Wh per valid reading on finishes, counting energy from every attempt. Training uses seeds 4101–4112 and evaluation uses 4201–4212. The reference holds trim for two sampling periods and recovers for four. The four fast recapture cases use the same timing, one period less recovery, one more hold period or one more recovery period. The longer hold won training.

Inspect the paired templates, per-seed summaries, candidate and provenance in each output directory. The fresh comparison also writes outbound and home decisions and results for both daylight arms. The dark control covers isolated outbound legs. Use the returned subset for the denominator of the mission energy metric. No future sun enters either release decision.

## Reproduce the experiment

Start at the repository root with the [pinned tools](../../../../README.md), native Rust and the sailing simulator dependencies installed. Use a new output directory for each run.

```sh
uv run python -m tools.boat_analysis.cli prepare
uv run python -m projects.vessel.assembly.analysis.integrated build/analysis/SC-01/mission-i1 --cases clear crossing two low-pack no-watch upwind restart lost-watch stuck-dry
uv run python -m projects.vessel.assembly.analysis.integrated build/analysis/SC-01/studio-i1 --trial --studio
uv run python -m projects.vessel.assembly.analysis.integrated build/analysis/SC-01/replay-i1 --trial --firmware --cases crossing two near-far restart
```

The first experiment runs a fresh admission check and independent return probes before each leg. The forecast assumes no charging and excludes future traffic, faults and hidden floodwater. At the turn the boat carries its energy, elapsed time, drive temperatures, water volumes, remaining hazards and queued observations. It restarts the dynamics in the reciprocal frame and reacquires tracks. This omits the actual turning maneuver and its energy. The cases use assumed readiness and synthetic weather. Neither the checks nor their outcome authorize a launch.

The second experiment bypasses admission for deliberate fault injection. Open `standard/sail.html` or `pump/sail.html` locally, choose **Trial setup → Scenario**, launch and open **Signals**. Each page uses its own loading. The pages run single legs with the statistical receiver. Building them requires the Rust WebAssembly target and the dependencies in [replay](../../../simulation/replay/package.json). The public H1 page keeps its baseline coverage.

The third experiment needs a C compiler. The [replay adapter](sensor_replay.py) generates radio samples, runs the N1 receiver and reads framed positions through the serial parser. It repeats a sequence of W1F estimator errors measured on synthetic acoustic inputs. Range, interference, mounting motion, timing and losses remain simulated. This is an offline firmware comparison. It cannot establish real antenna sensitivity or acoustic accuracy.

Use `--seed 6521 --count 8 --workers 4` for eight paired seeds. Home seeds advance by 2000. Use `--trace` for frame histories on small selections. The [runner](integrated.py) lists all cases. The default seed is 6521.

## Repeat the matched study

Run from the repository root. The review consumes the original batch files and checks the source hashes, executable, ordered seeds and replay results. Use the two studio pages generated above for the browser check. Substitute the installed Playwright browser channel if needed.

```sh
uv run python -m projects.vessel.assembly.analysis.matched build/analysis/SC-01/paired-i1 --seed 6521 --count 24 --workers 12
uv run python -m studies.sailing.encounters build/analysis/SC-01/paired-i1
uv run python -m studies.sailing.plot_encounters build/analysis/SC-01/paired-i1
node projects/simulation/replay/installed-check.mjs build/analysis/SC-01/studio-i1 build/analysis/SC-01/paired-i1 msedge
```

The 600 native legs comprise four cases with four I1 pilots and one selective H1 reference, plus five upwind sensitivity cases. Each uses the same 24 seeds. The four pilots use the existing economy controller, its damped and adaptive variants, and adaptive steering with selective survey control. Matching preserves environmental draws. Different trajectories can expose the sensors to different local conditions. The statistical receiver is active on I1. The H1 reference uses its own sensor and bus models. An empty H1 valid count means the installed laboratory was absent.

Each result file contains the shared configuration, a job template and ordered outcomes. Substitute each recorded seed into that template to replay. The review writes `comparison.csv`, `trip-windows.csv` and `review.json`. Wh averages include interrupted legs. The paired energy difference uses only seeds where both pilots finished. In the browser, **Monte Carlo** compares the four I1 pilots on the selected scenario and can export native jobs. **Twin** shows the installation, equipment links and recorded signals. Choose **Wing → stall monitor** to compare signed opposing load, net static capacity, current and progress time. A trip snapshot captures the inner drive step even if the displayed frames miss it.

Open `results.html` to compare cases and inspect selected trip windows. The first run and two borderline trips show the difference between load at the trip and load over the preceding half second.

The slow-response sensitivity scales the position time constant from 0.24 to 0.435 s while retaining the mechanical speed limit. The friction sensitivity sets the static coefficient to the running value of 0.05. The lower budget case solves for the equivalent friction giving 65% combined forward efficiency. That case also changes reverse efficiency. Neither changes the electrical current limit, encoder threshold or 500 ms stall timer. The numerical check halves the hull step while retaining the 1 ms drive integration.

## Compare upwind drives and control

Can the wing start turning under load, hold when unpowered and collect more usable readings on a beat? I use [beatTrade](../../../../models/science/hull.sysml) with the [S1 electrical limits](../../../../models/science/budget.sysml). I keep I1 as a reference. The new profiles are experiments on the same hull allowance. The shortlist is for bench testing.

```sh
uv run python -m projects.vessel.assembly.analysis.beat build/analysis/SC-01/beat-study
uv run python -m projects.vessel.assembly.analysis.beat build/analysis/SC-01/beat-study-holdout --holdout
uv run python -m studies.sailing.beat_review build/analysis/SC-01/beat-study
uv run python -m projects.vessel.assembly.analysis.beat_mission build/analysis/SC-01/beat-live
uv run python -m studies.sailing.plot_beat build/analysis/SC-01/beat-study build/analysis/SC-01/beat-live
node projects/simulation/replay/installed-check.mjs build/analysis/SC-01/beat-live build/analysis/SC-01/beat-study msedge
```

Open `beat-study/results.html` for the analysis. In `beat-live/standard/sail.html` choose **Trial setup → Upwind → Wing experiment → Q16 · both assists**. Select the scenario before the experiment because scenario changes restore the original boat. Use **Twin → Wing → stall monitor** to inspect a reversal. Monte Carlo can repeat the wing experiments or hold the gear fixed for the four legacy pilots. The pump page retains the separate pump loading.

### How the comparisons work

The [native driver](beat.py) runs seeds 6521–6544 for development and 16521–16544 for a separate check. The first set includes draws used to choose timing and trim. The second set checks transfer to other draws in the same synthetic reach. No seed represents a measured probability. The [drive review](../../../../studies/sailing/beat_review.py) adds the high-torque winding and backdrivable drive to the second set. It also freezes the shaft commands and external loads from finished Q16 legs, then replays them under a regulated 16 V bus and the same S1 command and phase limits. Use the paired untripped count and tracking error with every energy comparison. A frozen load cannot respond to the alternative motor.

In `comparison.csv`, the paired energy difference uses seeds on which both the trial and Q16 with both assists finished. Energy per useful reading divides the sum of net pack draw on all attempts by the count of valid observations on finished legs. Zero useful observations leave the ratio undefined. The [separate mission run](beat_mission.py) uses approach control, two release decisions, return probes and the real pack balance from the outward simulation. The encounter screens alone confer no launch permission.

### Mechanical choices

Q is worm pitch diameter divided by module. The 180∶1 concepts use a 3∶1 input stage and a one-start worm with 60 wheel teeth at 0.4 mm module. The 24 mm pitch wheel needs a tooth strength, wear and bearing check. The 18 mm axial gear bay in the [S1 housing](../../actuation/servo/cad/README.md) must also accommodate the input stage and change of axis. These figures describe pitch geometry. They do not demonstrate assembly clearance, backlash, seal drag or manufacturability.

| Worm | Pitch diameter | Centre distance | Nominal static self-lock | Net starting torque |
| --- | --- | --- | --- | --- |
| Original Q34 | 13.6 mm | 18.8 mm | Yes | 0.63 N·m |
| Q21 | 8.4 mm | 16.2 mm | Yes | 0.87 N·m |
| Q16 | 6.4 mm | 15.2 mm | Yes | 1.02 N·m |
| Q6 | 2.4 mm | 13.2 mm | No | 1.52 N·m |

Q34 uses the inherited lead angle expressed on the same pitch basis. The trial applies 80% to the input stage, then worm losses to the output. For Q16, static lock needs friction of at least 0.0625 against an assumed 0.07. Running friction of 0.05 permits backdriving in motion. The rough case raises both coefficients by 20%. Check wet and lubricated holding, wear, shock, backlash and unpowered slip before accepting the gear. Q6 runs into the travel stop on the unpowered fixture. No profile establishes the full 2.25 N·m challenge at 1.45 rad/s.

### Compare S1 gearbox architectures

Run these from the repository root with a fresh output directory.

```sh
uv run python -m projects.vessel.assembly.analysis.transmission build/analysis/SC-01/short-study
uv run python -m studies.sailing.transmissions build/analysis/SC-01/short-study
```

Open `results.html` for the comparison or `sail.html` for the simulator. Select **Trial setup → Upwind → Wing experiment**. Launch the trial and select **Monte Carlo → Wing experiments**. Use native results for paired comparisons. Threshold crossings can differ between native and browser arithmetic.

The [study](transmission.py) uses the S1 D.3 FIT1034 on both axes. Only the wing gearbox and its holding behavior vary. All profiles use the same bounded tack, sampling intervals, 180∶1 ratio, 0.45 A command, 0.55 A phase ceiling and 500 ms no-progress interlock. The common [plant](../../../simulation/src/river/worm.rs) implements reversible reductions as well as worm friction. The historical job key `worm` represents the wing actuator in either case.

| Name in results | Mechanism and assumptions |
| --- | --- |
| combined | Q16 worm with 3∶1 input, 60 teeth, 80% input efficiency |
| planet | 5 × 6 × 6 planetary stages and equal-ratio offset transfer. The active velocity loop retains integral current in the holding band and stays awake when enabled |
| dynamic | Same train with low-speed phase shorting and intermittent field-oriented control (FOC) under continuous permission |
| braked | Same train with a spring-applied 2.5 N·m output brake. The drive can sleep. Release consumes 1.5 W while awake including 20 ms wake time. Engagement on disable is immediate in this model |
| hybrid | 6∶1 planetary stage, axis transfer and 30-tooth Q16 worm wheel at 0.6 mm module |
| legacy | Inherited Q34 reference with the same pilot as the other five |

The [model](../../../../models/science/hull.sysml) assumes 94% per planetary stage, 96% through the transfer and the same efficiencies in reverse. The planetary train uses 94% of running efficiency at breakaway and 5 mrad total lash. The hybrid reflects that lash through the worm. The two worm references retain 3 mrad. Rotor drag, inertia and hull mass allowances remain fixed. These estimates omit stage-specific inertia, brake wear, engagement delay, heat rejection and any change in trim from a heavier drive.

The [S1 wing STEP](../../actuation/servo/cad/S1-Wing.step) has an output axis at +17 mm and the motor envelope at −10.5 mm. The 27.5 mm separation needs a transfer, such as two equal 18 mm pitch gears with an idler. The package screen assumes a 1.5 mm wall inside a 60 × 40 mm body. For the planetary designs it stacks three 5 mm stages, a 4 mm transfer and an optional 5 mm brake against 18 mm available. For worm designs it checks only worm outside diameter and wheel pitch radius. A positive clearance cannot establish fit. Check the right-angle drive path, tooth tips, bearings, bosses, couplings, stack tolerances and seal before machining.

The first 24 seeds repeat on the clear reach, crossing and two-contact scenes, and on the separate gated round trips. The second 24 seeds extend the upwind screen only. The fine case halves the hull step. The loss cases use 65% overall planetary efficiency or 20% greater worm friction. They bound different uncertainties. In `comparison.csv` the mean energies include interruptions. The release coil is already included in driver and battery energy. In-band energy counts enabled intervals within the shaft tolerance, including brief crossings. Backdrive travel counts motion assisted by the load without positive motor work. Sleeping or disabled travel is a separate quantity.

Use `bench.json` to distinguish loaded holding from time averaged over a sailing leg. The 10 s tests use 0.75 N·m in both directions, a quarter load, loss of permission, 5 N·m overload and a jam. The [replay](../../../../studies/sailing/transmissions.py) also removes permission during motion and after holding. It compares identical Q16 shaft demands and loads under a regulated bus. Common replay means exclude histories that trip any of the five contenders. The legacy reference can trip even on that subset. A friction lock has no structural failure limit in this plant. The overload trial tests slip logic only.

### How phase shorting works

The [DRV8313 bridge truth table](https://www.ti.com/lit/ds/symlink/drv8313.pdf) allows all three phases to connect to the low side while enabled. The [S1 interlock](../../actuation/servo/cad/S1/README.md) removes enable on loss of permission. This is a simulation option only. No firmware or fault-latch behavior on the prototype has changed.

FOC moves the shaft into the 3 mrad hold band. The bridge can then short the phases until measured error reaches 12 mrad or the current check fails. This keeps the electronics awake. A fresh corrective demand uses the same 500 ms progress test as other movements. The shaft can move inside the wider band. Shorting alone produces no steady torque at zero speed.

The short uses zero applied voltage in the rotating motor equations. Both the entering current magnitude and back EMF divided by path resistance must fit within 80% of the tighter current or output-torque allowance. The factor is a study assumption in `beatTrade.shortFraction`. The solver rechecks every inner step and uses FOC outside that envelope. A full-speed short would exceed the modeled limit. This guard uses simulated rotor state and cannot establish a safe switching transient, sensing latency or protection margin on a real bridge.

`shortS` counts time spent shorted. `shortHeatWh` accumulates winding and bridge conduction heat from circulating current separately from battery losses. The winding share heats the motor. No energy goes back into the pack. The `retention` section in `replay.json` repeats the loaded hold with progressively smaller electrical steps to check sensitivity to current decay.

### Power loss and recapture

Run these from the repository root in a fresh output directory.

```sh
uv run python -m projects.vessel.assembly.analysis.feather build/analysis/SC-01/feather-study
uv run python -m studies.sailing.feather build/analysis/SC-01/feather-study
```

Open `results.html` to select a cut and overlay the wing angle, incidence, force, torque or apparent wind. Open `sail.html` and choose **Upwind → Wing experiment** to run the six recapture settings. The native [experiment](feather.py) records the source hashes, solver revision, seed groups, issued templates and a selection record before starting independent checks.

The [native coast fixture](../../../simulation/src/river/feather.rs) advances the original intermittent planetary profile to 10 and 40 seconds on both courses. Each available state starts three independent ten-second branches. Both drives lose permission. The coupled drive retains its backlash, inertia and friction. An ideal clutch removes motor contact but keeps the wing inertia, shaft friction and travel stops. An ideal constraint holds the cut angle as a reference. The boat continues with the same wave, wind and polar model and the rudder can backdrive. The supervisor, electronics and damage evolution do not advance on these mechanical branches. No branch changes the donor trajectory.

Incidence is the smallest angle between the horizontal apparent wind at the rig and either direction of the chord. The diagnostic counts alignment only if incidence stays at or below 10° throughout the final two seconds. Missing wind gives an unknown result. Force is the mean magnitude over that same interval. The graph samples every 100 ms, while the scorer uses every hull step. Peaks at the ideal hard stops use the inner drive speed immediately before clamping. The calculation cannot predict contact force, rebound or bus overvoltage. The 10° band and durations are study inputs in [beatTrade](../../../../models/science/hull.sysml).

The [tuning grid](beat.py) crosses 8, 12 and 18 mrad drift thresholds with the original 240 ms response and a 90 ms near-target response. The extra speed tapers to zero by twice the threshold. The 3 mrad inner band, current ceilings, 500 ms protection and survey policy remain fixed. Among settings with useful samples and no collisions or exclusions, rank completed legs first, then lower net energy per useful reading. Training uses 6521–6544. The separate block 26521–26544 tests transfer, sensitivity to a 5 ms hull step, traffic and gated returns. No seed gives a measured reliability estimate.

The [physical procedure and capture contract](../../actuation/servo/analysis/backdrive.md) cover the measurements this study cannot supply. The digital traces are not instrument captures.

### Electrical choices

The [FIT1034](https://wiki.dfrobot.com/fit1034) stays on both axes for the gearbox comparison. Only the wing motor changes in the [Maxon EC45 251601](https://www.maxongroup.com/maxon/view/product/motor/ecmotor/ecflat/ecflat45/251601) and [Maxon EC32 339269](https://www.maxongroup.com/maxon/view/product/motor/ecmotor/ecflat/ecflat32/339269) screens. Both catalogue parts are marked against new designs. The 42.8 mm EC45 exceeds the housing's 40 mm outside width. The 32 mm EC32 needs mounting, encoder and coupling checks. Catalogue masses of 110 and 57 g are screening inputs. Both runs retain the I1 mass allocation and thermal assumptions.

The alternatives use half the terminal resistance and inductance with the [project peak-current convention](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/models/verification-system/worm-drive.sysml). I represent no-load current as constant drag without a second viscous term. The FIT1034 retains the earlier inertia and drag estimates. These conventions need dynamometer checks. Under the capped supply the EC32 trades speed for torque. The EC45's low inductance consumes current margin through switching ripple. Motor size alone cannot predict either result.

## Read the outputs

* `summary.json` identifies source hashes, runtime, executable, mode and per-leg outcomes. Read withheld rows alongside the executed cases. A finish can hide an undetected fault.
* Each fit has a `candidate.json` with the installation, signed mass changes, re-trimmed hull, geometry checks and configuration fingerprint. K1 and F1 comparison files bind the checked STEP artifacts. C1 uses the parent allowances. The calculation does not recover individual component masses or moments from a full solid assembly.
* `coverage.json` links actual SysML occurrences to Rust signals and challenges. The standard fit exercises SC-002, SC-004, SC-006, SC-009, SC-010, SC-019 and SC-020 through selected scenarios. The optional pump comparison targets SC-020. These links identify tests to inspect. They confer no verification credit.
* Mission folders include forecast probes, decisions and dispatched jobs. The result files include the integrated energy account in Wh. Add drives, services, communications, laboratory, pump, internal losses and rejected charge, then subtract gross solar generation to obtain net pack draw.
* The [equipment model](../../../simulation/src/river/integrated.rs) uses averaged FIT1034 drives, PD1 branch states and PS1 restart checks. The statistical N1 receiver maintains two tracks. A missed report ages the track. A vessel that never transmits remains invisible to AIS. Independent watch availability is a separate input.
* The F1 face sees local wave elevation, orbital velocity and hull rotation. Added resistance, two flood compartments, pump pickup and discharge are approximations. The HAB-01A response has three normalized channels. Quality and transfer checks distinguish recorded, rejected, buffered and uploaded observations. A synthetic record alone cannot satisfy the [lab credit calculation](../../../../models/science/wet-labs.sysml).

Before using these results for sizing, measure simultaneous drive current, shaft torque, pack sag, deck yield and branch recovery. Check mounting offsets and wave response on the loaded hull. Test detector and pump behavior independently of the radio and compare laboratory readings with a matched reference.
