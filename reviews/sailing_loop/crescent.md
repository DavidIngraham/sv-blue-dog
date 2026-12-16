# Does the same crescent sail on both tacks?

**13 December 2026 · NR-01 simulation experiment** · [SysML inputs](../../models/configurations/wing-search.sysml) · [Verification objective](../../models/verification-system/wing-search.sysml) · [Selection](crescent-selection.json) · [All trials](crescent-study.json) · [Historical comparison](crescent-baseline.json)

![Two plan views of one cambered wing and the matched navigation results](crescent-comparison.svg)

The [loaded speed experiment](upwind.md) rechecks the same physical trial against the live model. Use its selection for new voyages. The selection above preserves the original study fingerprint.

## What I constrained

The [earlier pivot experiment](wing.md) allowed unequal distances from the two edges to the shaft. For this experiment I require each face to reflect onto itself across midchord. The mean line can still bow to one side. The shaft goes through the mean line at exactly 0.5 chord. Its station on the hull stays 180 mm forward of midships, with the rudder 408 mm aft. I hold the 0.40 m² planform, 968 mm span and 413 mm chord fixed. The earlier layout and IC-01 sizing reference remain available for other studies.

[Zhu's Figure 3](https://research.chalmers.se/publication/543872/file/543872_Fulltext.pdf#page=18) illustrates the two orientations of a crescent. Blue Dog supplies its own geometry. The [section generator](../../tools/boat_analysis/geometry/vessel.py) averages the CAD mean and half-thickness at chord fractions u and 1 − u, then reflects one half exactly. Near each end, squared half-thickness tends to 2 r x, where x is distance from that end and r is nominal radius, both in chords. A smooth blend recovers the original scaled distribution by x = 0.08. The discretized endpoints and a fabricated edge can differ from this analytical limit.

I searched camber multipliers 0.5, 1 and 1.5, thickness multipliers 1.4 and 2, and matched radii of 0.7% and 1.2% chord. Each shape has three glass weights (200, 400 and 600 g/m²) and three drive ratings (0.75, 1.5 and 2.25 N·m). [BlueDogWingSearch](../../models/configurations/wing-search.sysml) owns these values and the reflection rule. The [search](../../tools/boat_analysis/optimization/wing.py) checks both skins, the force transformation and the shaft. The [Rust reader](../../packages/sailing/src/river/section.rs) rejects a shifted or unmatched v2 installation.

## What the wing can do in steady flow

I ran [OpenVSP and VSPAERO](../../tools/boat_analysis/aerodynamics/vsp/wing_panels.py) 3.54.0 with thick surfaces, from both directions at 5 m/s. The [48 sweeps](crescent-polars.json) provide 384 solutions from −12° to 16° in 4° steps. At each discretization the two ends gave identical total lift, wake drag and pitching moment in incoming-edge coordinates. In boat axes, mirrored bearings and trim give equal forward force, opposite side force and opposite shaft moment. The lever to the mean line still contributes torque even at midchord.

Changing mesh and wake settings together from 16 and 5 to 24 and 10 changed the coefficients within −4° to 8° by up to 0.04547 in lift, 0.00222 in wake drag and 0.00926 in moment. Eight profiles exceeded the earlier 0.03 lift sensitivity check. The simulator uses the finer result with [SectionTrial](../../models/configurations/sailing-loop.sysml) allowances for missing profile drag and model error. The low Reynolds number, separated flow, reversal and heel response still need measurements.

The static calculation searches incidence in 0.125° steps at ±45°, ±70° and ±115° apparent bearings, 5 and 8 m/s and two aerodynamic brackets. Demand is 1.5 × (absolute torque + 0.02 N·m friction). I checked clearance for an 11 mm radius shaft plus laminate, overhang, available trim and the nominal and adverse [wing margins](../../models/libraries/mechanics/structures.sysml). Of 108 combinations, 63 passed. All 45 excluded combinations failed adverse deflection, with some also failing nominal deflection or adverse stress. I kept the best static drive at each rating per shape and the lightest passing alternative, removing duplicates. All 33 shortlisted options could produce positive drive in 24 of 24 cases with the shaft indexed across the hull. With the original indexing the range was 12 to 16. This measures reachable trim at equilibrium.

## How the controller exchanges ends

The mechanical assumption is significant. I rotate the neutral setting by 90° for this installation and retain ±1.57 rad of encoder travel. With the old neutral, part of the required half turn lies outside those stops. The physical angle φ is π/2 plus encoder position in the new installation. A nonzero launch line is preserved modulo π within the stops. A zero launch starts at the respective neutral. I have yet to check deck clearance, indexing, fault position, drive speed or torque on real hardware.

In the [shared controller](../../packages/sailing/src/guidance.rs), apparent wind bearing a is positive from port. At steady moderate bearings φ = a − α from port and φ = π + a + α from starboard, with target incidence α = 0.115 rad (6.6°). At ±60° the encoder requests ∓36.6°. Flow along the actual chord determines which physical end leads. No table switch or instantaneous rotation follows a tack instruction.

The controller filters angles across the stern wrap, forecasts 0.45 s using measured yaw rate and holds its previous side within 0.15 rad of the bow. During a turn it starts the sweep through neutral early. It reduces incidence as the turn opens up or heel exceeds 0.38 rad. Astern both commands ease to neutral. Disabling output clears the trim memory. The longitudinal comparison uses the same yaw damping and wind correction, and the old sail-angle rule. This comparison includes the change in mechanical indexing and launch convention. The archived trial 413 also has different geometry and original steering.

A separate scorer uses true apparent flow at the rig only after the control decision. A 100 ms tick counts with control enabled, at least 1 m/s of horizontal apparent wind and a lateral component of at least one quarter of that speed. Twenty consecutive ticks on one side confirm it. At a change I score success if the appropriate end led at both confirmations. Disabling control clears the previous confirmation. These counts include weather-driven changes, can miss brief crossings and do not count independent completed maneuvers. A spinning boat can score well on exchanges and still fail its route.

## How I compared the boats

I screened sealed recovery across six heel and four locked physical wing angles, with heave and pitch free. I ranked the development cases by recovery, hazards, factored torque exceedances, finishes, coverage, eligible observations and requests for help. The three finalists were frozen before validation. The same seeds drive mirrored versions of straight sailing, upwind tacking, launch from rest, jibe, rough water, traffic crossing, stuck actuator and loss of satellite position. Each runs under two separate aerodynamic assumptions. Development used two seeds starting at 2³⁵ + 68239. Validation used six starting at 2³⁶ + 68239. These are repeated conditions across alternatives. Six seeds cannot establish field reliability.

See the [scoring rules](README.md) for terminal states, assistance and coverage. Each boat has 144 navigation runs and 48 injected faults. The cell score requires a motion-eligible observation in all six sampling cells. Identification, chemical quality and physical retrieval remain unverified.

## What changed on the river?

**Trial 105 is a diagnostic choice.** It tied trial 96 on 45 finishes, 45 complete sampling runs and 280 cells across 48 development routes. It had 1,930 eligible observations against 1,917. Both use 14.3% camber and 14.9% thickness, the largest values searched, with 200 g/m² dry glass and 2.25 N·m rated torque. Trial 105 has nominal 5.0 mm edge radii and trial 96 has 2.9 mm. The result does not establish an optimal radius or camber. In validation 96 also finished 138 times and had **more** complete sampling runs (137 vs 133). I kept the development choice fixed. The third finalist, 88, finished 136 and sampled all cells in 129.

| Same validation conditions | Finishes | All cells | Eligible / attempts | Requests | Mean cross-track RMS | Mean longest gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Archived 413, original control | 131 | 114 | 5,243 / 6,131 | 11 | 2.31 m | 103.7 s |
| 105, longitudinal and old trim | 131 | 108 | 4,461 / 5,333 | 12 | 2.41 m | 115.8 s |
| 105, exchange at 1.6 rad/s | 138 | 133 | 5,654 / 6,699 | 4 | 2.58 m | 95.3 s |
| 105, exchange at 0.25 rad/s | 103 | 98 | 3,018 / 7,582 | 19 | 4.64 m | 138.5 s |

I recomputed [413 on the new draws](crescent_cases.py) to distinguish the earlier installation from the same-wing test. Compared with longitudinal trim on 105, 29 paired routes gained all-cell coverage and four lost it. Thirteen gained a finish and six lost one. Mean cross-track error grew by 0.17 m. Gaps include the unobserved remainder of the scenario after an early finish or abort. The measured change in cell coverage includes the new neutral and revised incidence schedule.

Four exchange runs covered every cell and still failed to finish. Requiring **both** a finish and all cells gives 129 of 144 runs, compared with 106 for longitudinal trim, 112 for trial 413 and 98 at the lower rate. By seed the exchange counts were 21, 22, 23, 19, 22 and 22 out of 24. Longitudinal trim won the fourth seed with 21. These figures count rows with `terminal == "finish"` and `cells == total_cells` among the first 192 rows of each corresponding results file, excluding injected faults.

The exchange ran with the correct incoming edge on 121,040 of 121,041 eligible navigation ticks and on both sides of 183 of 183 confirmed changes. The corresponding longitudinal counts were 46,655 of 94,304 and 0 of 241. The exchange completed 171 commanded tacks and 24 jibes. It finished 68 and 70 of the 72 navigation cases in the two directions. The gain in jibe scenarios (14 to 24 finishes) outweighed a loss upwind (21 to 18). Three upwind cases ended on the domain guard, one exceeded the turn limit and two timed out. Tightening the upwind turns at measured drive speed is the next control question.

All 24 stuck drives and 24 lost fixes requested retrieval. The scored navigation runs had no near miss or collision, 8.13 m minimum traffic clearance, 12 rough-water deck contacts and 1,386 Wh minimum reserve above the threshold. The fixed power allowance makes reserve weak evidence about actuator endurance. At 0.25 rad/s there were 1,749 confirmed changes, yet no upwind finish, only seven crossing finishes and 17 servo alarms on navigation cases. The [SysML power calculation](crescent-stations.json) estimates 2.86 W moving at rated torque at that speed, versus 12.35 W at 1.6 rad/s. The peak factored demand on the fast drive was 1.72 N·m including injected faults. Drive saturation under external load still needs a measured torque, speed and current curve.

Across all 192 fast runs, 112,491 of 148,814 logged loads (75.6%) were fully inside the aerodynamic policy, against 5.2% for longitudinal trim. Another 14,538 used a blended response outside policy. Mesh sensitivity for 105 was 0.04124 in lift, 0.00087 in drag and 0.00802 in moment. I would instrument signed shaft torque, encoder position, apparent wind, heel and yaw rate on both edges, reserve independent runs for comparison and check the force residuals around reversal and stall.

## Why I would keep this in simulation

The 20.37 kg boat carries a 1.087 kg wing and 0.538 kg drive. The [structural assumptions](../../models/analyses/structural-basis.sysml) credit glass alone at 10 GPa stiffness and 50 MPa allowable stress. The estimated 0.248 mm laminate sees 25.1 MPa and 15.1 mm tip deflection at the 100 N tip load. With 70% properties and resin to glass mass ratio 1.2 instead of 1, stress margin is 36.9% and deflection margin is only **1.9%** against 2% span. Shaft fit has 19.6 mm remaining. This leaves wet fatigue, local skin stability, shaft, root, bearing and bond strength unresolved.

All 33 shortlisted boats restored roll in 24 sealed poses but lost pitch stability in eight, at ±150° heel. The other 30 mechanically admissible boats were not checked for recovery. Refining the hull mesh from 8 to 16 on the three finalists did not clear the screen. The locked 0°, 90°, 180° and 270° poses are independent hydrostatic probes, including angles outside normal commanded travel. The instability persists at the reachable 90° setting. A [one-degree pitch scan](crescent-stations.json) found additional stable roots near vertical at four poses. Moving the mast to midships or to the inherited aft station left eight unstable samples. A flooded wing restored roll at 16 poses. Retaining the full void as water restored roll at none. [Passive recovery](../../models/vehicle/requirements/environment.sysml) remains unverified. A powered-off, locked-wing release with a measured mass distribution would test both axes together.

Across the three finalists, halving the timestep from 10 to 5 ms preserved all 576 terminal states, collision flags, near-miss flags and cell counts. Five observation counts changed. The maximum absolute change in route RMS was 0.0066 m or less and in peak sampled torque 0.105 N·m or less. These are step sensitivities on this set of runs. The development and four validation batches cover 4,416 trajectories. The archived comparison adds 192.

Repeating validation with three workers instead of eight reproduced all 576 job and metric records exactly. Offline Chrome and native Rust agreed within 5 × 10⁻¹⁴ m across 267 frames of the exported satellite outage. Both requested retrieval. The opt-in STM32U575 link used 36,536 bytes of text, zero initialized data and 2,136 bytes of zero-initialized storage. Stack use, execution time on the board and hardware behavior remain unmeasured.

## Reproduce the comparison

Open the generated `sail.html` for job 6 to watch six tacks on a completed route, or job 4 for a retrieval request after three tacks in mirrored conditions. Select **Telemetry** to see the physical edge, section, measured shaft position and command. The replay clock can run at 10× and the slider revisits recorded frames.

Use the [project setup](../../README.md) and the Windows [VSP environment](../../tools/boat_analysis/aerodynamics/vsp/vsp_runtime.py) with OpenVSP 3.54.0. Use a fresh output folder. The allocation study flag retains the existing installation exception. It grants no qualification credit.

```sh
uv sync --locked --project tools/boat_analysis/aerodynamics/vsp
uv run python -m tools.boat_analysis.cli sail codesign --rig reviews/sailing_loop/rig-selection.json --allocation-study --seed 68239 --count 6 --step-ms 10 --workers 8 --output build/analysis/sailing-loop/exchange
uv run python -m reviews.sailing_loop.crescent_cases build/analysis/sailing-loop/exchange
uv run python -m reviews.sailing_loop.wing_cases build/analysis/sailing-loop/exchange
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/exchange/validation/batch.json --workers 3 --output build/analysis/sailing-loop/exchange-repeat
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/exchange/validation/batch.json --job-index 6 --browser --output build/analysis/sailing-loop/exchange-tack
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/exchange/validation/batch.json --job-index 4 --browser --output build/analysis/sailing-loop/exchange-abort
uv run python -m tools.boat_analysis.cli sail rough --wing reviews/sailing_loop/upwind-selection.json --browser --step-ms 10 --swell --output build/analysis/sailing-loop/exchange-live
node packages/sailing/replay/check.mjs build/analysis/sailing-loop/exchange-live
node reviews/sailing_loop/crescent-plot.mjs
```

For this run I solved the [grid](../../tools/boat_analysis/optimization/wing_grid.py) first with four workers and passed `--panels build/analysis/sailing-loop/crescent-panels/polars.json` to the same command. Reuse requires the complete raw files, geometry and fingerprints. Omitting that argument generates them from scratch. The chart reads the retained study and selection. See [regressions](../../tests/tooling/runtime/test_wing_search.py), [browser and board instructions](../../packages/sailing/README.md#running-a-complete-wing-installation) and [station checks](crescent-stations.json).
