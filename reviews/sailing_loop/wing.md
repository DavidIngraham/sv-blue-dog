# Can the wing fit, drive and recover on the same boat?

**12 December 2026 · Archived NR-01 pivot experiment.** No shortlisted wing passed sealed recovery. The [trial 413 record](wing-selection.json) retains the original assumptions. See the [reversible crescent study](crescent.md) for the active search, matched comparison with 413 and current browser command.

![Trial section, shaft, free-pitch check and drive-rate comparison](wing-comparison.svg)

## What changed when I installed the shaft?

The [earlier camber comparison](section.md) held thickness and mass fixed and rotated the wing about a point on the straight chord. A shaft there would cut into the skin. With an assumed 11 mm radius, the two controls missed by 0.6 and 37.8 mm. The new search places the shaft halfway between the skins at the chosen chord station. Trial 413 places the axis at midchord, 39.5 mm to starboard of the straight line between the tips, and leaves 19.3 mm to the laminate. In the wing frame the shaft adds a torque of chord times signed lateral offset in chord units times axial force. Both the static search and the [Rust plant](../../packages/sailing/src/river/section.rs) use this term.

The [SysML study](../../models/configurations/wing-search.sysml) starts from the [forward rig](rig.md), 18 cm ahead of midships, with the rudder 40.8 cm aft and keel at midships. It retains a rectangular 0.40 m² wing with 968 mm span and 413 mm chord. The [Python search](../../tools/boat_analysis/optimization/wing.py) varies these inputs together.

| Variable | Values |
| --- | --- |
| Mean line relative to the archived CAD section | 0.5, 1, 1.5 times camber |
| Thickness relative to CAD | 1.4, 2 times |
| Mean line sampled at x + h x (1 − x), x from aft edge | h = 0, 0.4 |
| Shaft station from aft edge at zero trim | 38%, 40%, 47.62%, 50%, 52.38%, 60%, 62% |
| Dry glass per unit skin area | 200, 400, 600 g/m² |
| Shaft rating | 0.75, 1.5, 2.25 N·m |

The 756 installations exclude the two straight-chord controls. Trial 413 has 9.6% camber, 14.9% thickness, unchanged mean-line station, a 50% pivot, 400 g/m² glass and a 2.25 N·m drive. The wing weighs 1.407 kg, the drive 0.538 kg and the loaded boat 20.69 kg in the mass model. The [browser](../../packages/sailing/README.md#running-a-complete-wing-installation) uses the same profile points and shaft. The simulation carries the computed mass and centre of gravity at zero trim and holds the radii of gyration fixed. Static recovery recomputes the mass distribution at each locked trim.

## Why start at midchord?

The 4.8% camber section bends towards one side. Its front and back halves are very nearly mirror images. The greatest difference between corresponding skin samples when I exchange the ends is 0.22 mm across a 413 mm chord. The position of the mast along the hull is a different question from where its shaft intersects that chord.

A 62% shaft is 38% from one incoming edge and 62% from the other. Relative to midchord it gives the normal force a 49.6 mm change in lever arm. At 5 N that changes shaft torque by about 0.25 N·m before including the much smaller change in lateral offset. With reversible flow the longer arm switches ends. A centered shaft removes this geometric preference. The aerodynamic centre can still move with angle of attack, so the drive must still carry torque.

I tested three reflected pairs around exact midchord. Both static rankings resolve force coefficients to one part per million and mass to one milligram for ties. A remaining tie goes to the smaller offset. The physical limits use the unrounded values. The matched comparison holds profile, drive and reinforcement fixed across the seven stations. I record both directions separately before pooling them.

![Paired finishes, coverage and factored shaft demand at seven pivot stations](wing-pivots.svg)

Trial 157 puts the 4.8% camber wing on midchord. Trial 184 uses the same wing with its shaft at 62%. All seven positions gave the same static drive scores with 400 g/m² glass and a 1.5 N·m drive. In the sailing runs midchord reduced peak factored demand from 1.551 to 1.361 N·m. It gave four more runs with full sampling coverage and two fewer finishes. The shaft at 52.38% chord finished four more than midchord with the same full coverage count and a peak of 1.378 N·m. These are paired results on six seeds. They give little reason to favor the large offset.

I repeated the seven positions on the leading 9.6% camber wing with a 2.25 N·m drive. Midchord had the smallest peak factored load (1.582 N·m) and most runs with all cells (112). The reflected 38% and 62% layouts are geometrically paired, but the controller's stops and trim schedule favor one incoming edge. Trial 413 met the reverse edge first on 125,227 of 133,908 sampled ticks. Mirroring the river does not exchange which end of the airfoil leads. I would measure both shaft loads and wind direction with both edges deliberately presented.

## What the air loads support

[Zhu, Figure 3](https://research.chalmers.se/publication/543872/file/543872_Fulltext.pdf#page=18) motivates testing which edge meets the flow. I used [OpenVSP's analysis API](https://openvsp.org/api_docs/latest/group___analysis.html) and [thick surfaces](https://openvsp.org/blogs/announcements/2025/07/19/openvsp-3-45-0-released) in OpenVSP 3.54.0. The [driver](../../tools/boat_analysis/aerodynamics/vsp/wing_panels.py) closes both end ordinates and solves each of 12 profiles from both edges at two mesh and wake settings (16 and 5, 24 and 10). An open seam that produced no usable wake was excluded. The [48 retained sweeps](wing-polars.json) contain 384 points at 5 m/s from −12° to 16° by 4°. I scale the inviscid coefficients with dynamic pressure and use the finer grid for simulation.

The response uses total lift, wake-induced drag and pitching moment about midchord. Some surface drag estimates were negative. I kept those in the raw record and used wake drag plus the independent profile allowance from [SectionTrial](../../models/configurations/sailing-loop.sysml). Across −4° through 8°, maximum absolute changes between the two settings were 0.03055 in lift coefficient, 0.00747 in induced drag coefficient and 0.00725 in moment coefficient. For trial 413 they were 0.02542, 0.00192 and 0.00546. Two profiles exceeded the earlier 0.03 lift sensitivity check. The sweep cannot establish convergence, stall or viscous drag.

I scanned incidence at 0.125° increments for apparent wind at ±45°, ±70° and ±115°, at 5 and 8 m/s with two [aerodynamic brackets](../../models/analyses/aerodynamic-policy.sysml). I applied the lift limits, Reynolds number floor of 60,000, ±1.57 rad stops and a maximum demand of 1.5 × (absolute torque + 0.02 N·m friction) within each drive rating. A reachable setting can still produce negative drive. Trial 413 produced forward force in 12 of 24 cases. The best count across the grid was 16. Free rotation gave trial 413 all 24, a hypothetical travel change that needs a separate maneuver and fault analysis.

## What carries the load?

The [structural basis](../../models/analyses/structural-basis.sysml) explicitly marks the material inputs unqualified. The [SysML margins](../../models/libraries/mechanics/structures.sysml) credit glass alone for bending. Nominal elastic modulus is 10 GPa, allowable stress 50 MPa and resin to dry glass mass ratio 1. The adverse construction uses a 0.7 property multiplier and a 1.2 ratio. The 100 N tip proof case dominates the bounded aerodynamic load of 10.93 N on trial 413. Its nominal 0.496 mm laminate gives 14.1 MPa bending stress and 9.94 mm deflection against 2% span (19.4 mm). Stress and deflection margins are 72% and 49%, falling to 64% and 35% in the adverse case.

I checked wing strength, deformation, packing and handling for both constructions, shaft clearance, end overhang and reachable trim. **323 of 756** passed this initial screen. The criteria omit root and bearing detail, bond strength, shaft strength, torsion, local buckling, impact and wet fatigue. The [structural requirements](../../models/vehicle/requirements/structure.sysml) still need qualified wet, jointed material tests and physical proof loads.

## What prevents selection?

For each surviving profile I retained the option with the most positive cases, then best worst-case drive, mean drive and lowest mass, plus the lightest option. That gave **20 distinct boats**. The other 303 remain unchecked for recovery. The [hydrostatic solver](../../tools/boat_analysis/model/hydrostatic_mesh.py) balances heave and pitch in fresh water at six heel angles and four locked wing angles. A pass needs restoring roll torque and a stable pitch equilibrium at every sample. All 20 restored roll in all 24 poses. All 20 lost pitch stability at ±150° at every trim. Refining hull resolution from 8 to 16 preserved this result for all three finalists.

[Moving the mast](wing-stations.json) to midships or 17.8 cm aft left the same eight unstable samples on trial 413. A uniformly flooded wing restored roll in 16 poses and had stable pitch in 24. With the full void retained as water, none restored roll and 16 had stable pitch. These are static sensitivity cases. I would map additional pitch roots and make instrumented releases on both sides with the wing locked, including loss of power. Passive recovery remains open under [N-051](../../models/vehicle/requirements/environment.sysml).

![Signed pitch torque in the eight failed poses with a detail of the near-vertical equilibria](wing-pitch.svg)

The ordinary calculation chooses the equilibrium closest to zero pitch. Its coarse angular brackets can miss pairs of roots. In a [second check](wing_cases.py) I balanced displacement at each degree from −85° through 85° in the eight failed poses. All eight had an unstable crossing at 23° to 26° bow down. At 90° and 270° wing trim, all four poses also had a stable pitch crossing between 76° and 78° bow up. A neighboring unstable crossing lies farther towards vertical. The new crossings leave the nearest equilibrium unchanged. Finer features between samples remain possible. Roll is held fixed, so these results cannot predict a resting attitude after free release.

## Paired sailing results

I ranked the development runs by recovery, hazards, finishes, then useful sampling and requests for help. No design passed recovery. The three leading diagnostic cases and two controls were frozen before validation. Each had six navigation scenarios and two faults mirrored across the track, two aerodynamic brackets and common random seeds. The line controller saw only its sensor inputs. Two development seeds starting at 2³⁵ + 57243 gave 1,408 trajectories across 22 installations. Six held-out seeds starting at 2³⁶ + 57243 gave 960 per comparison, with separate slower-drive and smaller-step repeats. The two matched pivot groups add 12 installations beyond these five, or 2,304 more voyages, for a total of 6,592. I reused the original held-out scenarios for this diagnostic comparison. An independent assessment of any decision informed by these results needs fresh conditions.

| Trial | Finishes / 144 | All six cells / 144 | Eligible / attempted | Factored torque over rating / 192 |
| --- | ---: | ---: | ---: | ---: |
| 413 | 123 | 112 | 4,923 / 5,997 | 0 |
| 157 | 121 | 112 | 4,900 / 5,956 | 0 |
| 224 | 120 | 111 | 4,832 / 5,874 | 0 |
| 189, shaft interference | 122 | 107 | 4,166 / 5,098 | 2 |
| 694, shaft interference | 124 | 102 | 4,248 / 5,284 | 61 |

Trial 413 had 18 navigation retrieval requests, three timeouts, 3.16 m mean root-mean-square cross-track error, 9.35 m minimum traffic clearance and 1,386 Wh minimum reserve. No collision or near miss occurred. All 48 fault cases ended awaiting the team. The [scoring rules](README.md) count eligible observations. No chemistry, pickup or prolonged independent deployment was demonstrated. Halving the step from 10 to 5 ms changed two terminal outcomes, four cell counts and 29 eligible counts in 960 paired runs. Collision and near-miss classifications were unchanged.

The raw sampled peak of 1.034 N·m becomes 1.582 N·m with friction and the design factor. The drive model assumes it can hold against overload. At the sizing rate of 0.25 rad/s, trial 413 finished 54 runs, covered all cells in 44 and requested help in 90. The [native drive power calculation](wing-stations.json) estimates 2.86 W moving at rated torque there and 12.35 W at 1.6 rad/s. Mission reserve still uses the fixed electrical allowance. These figures need a measured torque-speed-current curve and observed servo lag before retuning fault detection.

Only 9,002 of 133,908 samples at 100 ms were fully within the aerodynamic limits, including 20° heel. Another 46,272 blended the response with the approximate force law. The rest used the approximation alone. I would log synchronized apparent wind, trim, body motion, shaft torque, motor current and both edge orientations across stall and reversal. Fit force and moment to a subset and check residuals by edge, Reynolds number and heel on held-out runs. A useful controller goal is to raise six-cell coverage at the measured rate without increasing clearance violations, false retrievals or factored overloads.

## Reproduce the trial

These commands document the original seven-position search and require that revision. The current search fixes the shaft at midchord and rejects the old selection as a new installation. For the supported entry point see [the current reproduction steps](crescent.md#reproduce-the-comparison).

```sh
uv sync --locked --project tools/boat_analysis/aerodynamics/vsp
uv run python -m tools.boat_analysis.cli sail codesign --rig reviews/sailing_loop/rig-selection.json --allocation-study --seed 57243 --count 6 --workers 8 --step-ms 10 --output build/analysis/sailing-loop/pivot
uv run python -m reviews.sailing_loop.wing_cases build/analysis/sailing-loop/pivot
uv run python -m tools.boat_analysis.cli sail rough --wing reviews/sailing_loop/wing-selection.json --browser --step-ms 10 --swell --output build/analysis/sailing-loop/pivot-live
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/pivot/validation/batch.json --workers 3 --output build/analysis/sailing-loop/pivot-repeat
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/pivot/validation/batch.json --job-index 208 --browser --output build/analysis/sailing-loop/pivot-center
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/pivot/pivots/batch.json --job-index 2128 --browser --output build/analysis/sailing-loop/pivot-offset
node reviews/sailing_loop/wing-plot.mjs
node reviews/sailing_loop/wing-pivots.mjs
```

For this run I solved the grid separately. Following Windows scratch-file conflicts I completed the remaining partitions in isolated directories and joined them after checking the plans and solver hashes. I used `--panels build/analysis/sailing-loop/panels/polars.json` on the search command. Reuse requires the adjacent raw solver outputs. The review copy of the grid is for inspection. The [study record](wing-study.json) includes the source and runtime identities, mesh changes, exclusions, development results, failures, refined recovery samples, validation scores and batch hashes. The [verification objective](../../models/verification-system/wing-search.sysml) remains inconclusive. See the [focused checks](../../tests/tooling/runtime/test_wing_search.py).

Repeating validation with three workers instead of eight reproduced all 960 jobs and metric records exactly. Host timing varied. Run `node packages/sailing/replay/check.mjs build/analysis/sailing-loop/pivot-live` with Chrome for the offline browser check, then pass that folder's `exported.json` to `sail --repeat` with `--replay`. The browser and native trajectories agreed to within 10⁻¹³ m over 267 frames and both ended awaiting retrieval.
