# How much camber can the trial rig use?

**12 December 2026 · Numerical sensitivity study.** I would test the 4.8% camber section first with the present controller. I would keep the 14.3% section for a second bench experiment with different trim angles. The ranking reverses when I allow the wing to present the other edge to the wind. No section delivers forward force in all 24 static conditions under the present command limits.

![Profiles in the browser at equal scales, rotation axis and accessible trim angles](section-comparison.svg)

## What the shapes mean

The chord is the line joining the two ends of the profile. Camber is the greatest distance between that line and the midpoint of the skins, divided by chord. A symmetric section can have substantial thickness and zero camber. The browser's original symmetric approximation is 46.3 mm thick. Its force law has no shape-specific data.

The [sizing design](../../models/configurations/ic01.sysml) inherited by NR-01 uses 1.5 times the CAD camber and twice its thickness. The sizing search can vary those dimensions. The [mast study](rig.md) held the section model fixed. This separate search uses its [forward layout](rig-selection.json), 0.4 m² wing, aspect ratio 2.342, 413.3 mm chord, 62% pivot and **fixed** mass, inertia, span and thickness. A 150 mm span station from the archived CAD supplies the outline. I use the [existing geometry adapter](../../tools/boat_analysis/geometry/vessel.py) to scale it to 61.7 mm maximum thickness. The rendering extrudes this section over a rectangular planform.

The [archived VSPAERO grid](../../docs/sail-trade.md#aspect-ratio-camber-and-chord-direction) estimates finite-wing loads for the original thickness. It supports interpolation across aspect ratio, incidence and camber scales 0.5, 1 and 1.5. Using those trends at double thickness, different Reynolds numbers and reversed flow is a substantial assumption. No fresh flow solution, thickness optimization or measured polar is claimed. [Zhu's crescent-wing study, Figure 3](https://research.chalmers.se/publication/543872/file/543872_Fulltext.pdf#page=18) motivates testing which physical edge meets the flow on each tack. It supplies no coefficients for this boat.

## Search and physics

[SectionTrial](../../models/configurations/sailing-loop.sysml) supplies the settings under the existing [aerodynamic scope and sizing decision](../../models/vehicle/decisions/design.sysml). [SectionCheck](../../models/verification-system/sailing-loop.sysml) defines the comparison. The [Python search](../../tools/boat_analysis/optimization/section.py) varies camber scale from 0.5 through 1.5 by 0.1. Each section faces ±45°, ±70° and ±115° apparent wind at 5 and 8 m/s, upright, under each of two [aerodynamic assumptions](../../models/analyses/aerodynamic-policy.sysml). The 24 conditions are a design grid, with no probability weights. The objective is forward force at fixed apparent wind, before accounting for leeway, hull resistance or rudder effort.

I scan both physical edges over −4° to +8° incidence, first by 0.5° then by 0.125°. Apply the Reynolds floor of 60,000 and the lift limit for each bracket. Require 1.5 × (absolute aerodynamic torque + 0.02 N m friction) ≤ 1.5 N m. Reject end overhang and report missing trims separately. Choose the greatest drive in each condition. Rank by number with positive drive, available trims, worst drive coefficient and mean drive coefficient in that order. The coefficient divides forward force by dynamic pressure times wing area. Retain a diagnostic leader even on a failed all-positive screen. Both grid spacings select 0.5 at the modeled stops.

| Camber scale | Bend | Local axis margin | Positive at ±1.57 rad | Worst coefficient | Worst with free rotation |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 19.8 mm | +11.0 mm | 14/24 | −0.087 | +0.108 |
| 1.0 | 39.5 mm | −7.6 mm | 12/24 | −0.358 | +0.140 |
| 1.5 | 59.3 mm | −26.3 mm | 12/24 | −0.706 | +0.149 |

All 11 sections have reachable screened trims in every condition. Every scale above 0.5 produces positive drive in only 12. At 5 m/s in the sizing bracket, scale 0.5 gives +1.28 N at +45° and −0.39 N at −45°. At −45° the best free setting gives +1.30 N with the opposite edge leading. Across all 264 cases the best free settings lie between +37° and +143° counterclockwise from the bow, all at the +8° incidence boundary. Every section then has positive drive in 24/24. Scale 1.5 leads by worst coefficient. The [plot check](section-plot.mjs) verifies those static settings fit inside the same travel centred at +90°. This leaves open what happens during tacks, jibes, loss of power and feathering. The simulated controller still limits commands relative to zero.

The local margin is the smaller signed distance along the normal to the chord at the pivot. Negative means the axis is outside the skin and a support arrangement is necessary. Even +11 mm leaves little room for a spar, skin and bearings. The visual supports are illustrative. I would check the full swept envelope, bearing geometry, mass balance, drive loads and capsize recovery on an adjustable mock-up.

## Independent dynamic challenge

I froze the three section choices before running six navigation cases (straight, beating, starting from rest, jibing, rough water and crossing traffic) and two faults (stuck wing and lost position). The line controller, trial layout, shifted weather, 10 ms step and JONSWAP wind sea are shared. Cross six fresh seeds starting at 2³⁴ + 40127 with both initial sides and both aerodynamic assumptions. This gives 192 runs per section and 576 total. Matched inputs reduce variation between designs. The repeated seeds do not constitute 576 independent observations of the river.

| Scale | Finishes / 144 | All six eligible cells | Eligible / attempts | Mean RMS route error | Smallest traffic clearance | Sampled peak shaft torque |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.5 | 129 | 111 | 4,418 / 5,338 | 3.38 m | 4.24 m | 0.86 N m |
| 1.0 | 128 | 105 | 4,341 / 5,263 | 3.41 m | 4.41 m | 1.03 N m |
| 1.5 | 128 | 98 | 4,336 / 5,227 | 3.44 m | 4.43 m | 1.31 N m |

Each section had two near misses below 5 m and zero collisions. Scale 0.5 had 14 navigation retrieval requests and a timeout. Each other section had 16 requests. All 48 fault runs per section ended awaiting retrieval. No pickup or chemical measurement was demonstrated. The torque column is sampled raw torque, separate from the factored steady screen. See the [mission scoring definitions](README.md).

Only **6,267 of 120,340** logged 100 ms samples at scale 0.5 met the attached-flow policy. Another 45,215 blended the table with the symmetric proxy. The remainder used the proxy alone. The normal [controller](../../packages/sailing/src/guidance.rs) requests an offset of 0.25 rad (14.3°) in much of its range, beyond the positive incidence bound. This challenge measures how the existing controller interacts with an uncertain model. It provides weak grounds for comparing real airfoils. I would measure both-edge lift, total drag and shaft torque on the actual thickness at representative speeds, including separation and reversal. Then compare a trim schedule that explicitly chooses the incoming edge against this baseline using fresh cases.

### Sensitivity to the simulation step

In the 10 ms comparison, 90 paired navigation cases covered all six cells with either 0.5 or 1.5 camber scale, 21 only at 0.5, eight only at 1.5 and 25 with neither. Both near misses occurred on the same crossing seed under two coefficient assumptions. The [5 ms repeat](section-refinement.json) preserved every terminal, fault, near-miss and collision classification. One intermediate-camber rough-water run went from six eligible cells to five. Eligible sample counts changed in 17 runs. The median endpoint shift was 1.3 mm. The largest was 4.23 m during a beat ending 1.9 s earlier. These endpoints use each run's own stop time. The scores are fairly stable here, with no general trajectory convergence claim.

## Reproduction and limits

Use a prepared checkout and the [local build prerequisites](../../packages/sailing/README.md). Each CLI output needs a fresh directory.

```sh
uv run python -m tools.boat_analysis.cli sail airfoil --rig reviews/sailing_loop/rig-selection.json --allocation-study --seed 40127 --count 6 --step-ms 10 --workers 8 --output build/analysis/sailing-loop/wing-study
node reviews/sailing_loop/section-plot.mjs build/analysis/sailing-loop/wing-study
uv run python -m tools.boat_analysis.cli sail airfoil --rig reviews/sailing_loop/rig-selection.json --allocation-study --seed 40127 --count 6 --step-ms 5 --workers 8 --output build/analysis/sailing-loop/wing-fine
node reviews/sailing_loop/section-refine.mjs build/analysis/sailing-loop/wing-study build/analysis/sailing-loop/wing-fine
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/wing-study/batch.json --workers 3
uv run python -m tools.boat_analysis.cli sail rough --rig reviews/sailing_loop/rig-selection.json --camber 0.5 --swell --browser --step-ms 10 --output build/analysis/sailing-loop/wing-live
node packages/sailing/replay/check.mjs build/analysis/sailing-loop/wing-live
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/wing-live/exported.json --replay
```

The [study record](section-study.json) retains all static settings, the comparison, configuration, installation scope, runtime, executable and source and artifact fingerprints. The allocation flag permits a study with unresolved installation evidence. The [software tests](../../tests/tooling/runtime/test_sailing_loop.py) compare signs, forces, moments, coordinates and WebAssembly output. Repeating with three workers reproduced all 576 jobs, metrics and traces. The browser check switched sections, exported a position-loss case and matched the native outcome, section counts and positions within 10⁻¹² m over 267 frames. The physical verification objective remains open.
