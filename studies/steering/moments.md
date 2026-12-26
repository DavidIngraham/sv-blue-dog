# Can the pilot predict the turning moment before the rudder loses its grip?

A late rudder can look like a bad estimate of the water flowing past it. Both can leave the boat turning too slowly. The [early-warning trial](assist.md#did-earlier-warning-help) compared the turn request with the simulated load several control updates later. That included the effect of changes in target, the power shared between the drives and the movement of the boat. I wanted to separate those effects before changing the controller again.

## What I held fixed

The [study configuration](../../models/configurations/gorge-waves.sysml) extends the same fixed-wing experiment. The 1.20 m boat has a 0.53 m beam, a 0.20 m rudder span and a 0.28 m² wing. The shaft is 165 mm forward of midships. The rig, drive limits, 0.18 m/s opposing current, local two-component wave spectra and 80 m downwind leg are common to each pair. The pilot uses a direct course, a 0.65 m/s steering reference, a 600 ms forecast and a 100 ms control interval. Checks for traffic, reserve, chart clearance, observation age, yaw work and steering speed remain enabled. The [progress clock and four measures](progress.md#what-the-four-measures-mean) apply through 300 s or the first stop. A turn can earn time after 18 seconds up to 36 seconds. No physical test or operating permission follows from this study.

## Separating the loads

At each assisted update I took the command after power allocation. Both predictors saw the same navigation and wind estimates, shaft observations and issued targets. For this comparison they used the central wind estimate. The pilot still selected commands under both wind perturbations. The [simulator](../../projects/simulation/src/river/main.rs) copied the body, sea state and both loaded drives. On this branch the targets stayed fixed. The drives still had to move under load. The branch used the pack voltage and weed contact at dispatch and continued updating drive limits and sea exposure. It did not extend a live command or feed any future observations to the pilot.

I compared signed turning moments about the center of gravity at 100 and 600 ms. Positive is to port. For each axis I recorded the following differences in newton-metres.

| Quantity | Comparison |
| --- | --- |
| Load prediction error | Predicted moment versus simulated load at the predicted shaft angle on the held boat. Includes errors in wind, boat motion and blade immersion. |
| Shaft prediction error | Simulated load at the predicted angle versus the load at the achieved angle on that same boat. |
| Held forecast error | Prediction versus the achieved load with targets held. The first two signed errors add to this difference. Their absolute values can partly cancel. |
| Effect of drive delay | Load at the commanded target versus the achieved load on the same boat. This measures the importance of the delay even if the pilot predicted it correctly. |
| Effect of subsequent commands | Live load versus held load. Includes any difference in the resulting motion, exposure and supply over the interval. |

I changed the angles only for the instantaneous load evaluations. This holds the rest of the boat state and flow history fixed. It does not represent sailing with infinitely fast drives. Checkpoints after the observed stop are omitted. The windows overlap, so a thousand predictions in one turn do not establish reliability over a thousand departures.

## What changed in the pilot

The [wing forecast](../../libraries/autonomy/src/stability/moments.rs) uses a static map of the installed wing. I sampled the two directions of flow around the chord at two-degree intervals using the installed section polar and the pressure reference speed of 6.5 m/s. The map stores the two force components in the shaft frame and the moment about the shaft. The pilot rotates the force into the hull frame, scales with wind speed squared and adds the moment of the force about the center of gravity. The map assumes upright steady flow. The simulated plant also represents changes in attachment, local wind and exposure. Shared aerodynamic assumptions limit the independence of this comparison.

The rudder forecast includes sideways motion and the velocity at the center of the immersed blade arising from roll, pitch and yaw. It estimates signed lift and drag with a finite lift limit. Water orbital motion, shear, ventilation and the distribution of flow over the span remain uncertain. The shaft predictor now updates the position loop every 10 ms within each 100 ms outer step, including on reversals. The motion forecast estimates the change in yaw acceleration relative to the measured turn, avoiding a second application of the initial rudder load.

I first ran both forecasts on the [early-warning pilot](assist.md) without changing its commands. The first 120 departures repeated the known boundary cases, and two additional draws (1739 and 1850) supplied 60 more. These runs informed the design. They are separate from the final comparison. The first local flow model got the direction of the rudder moment right more often, but its 100 ms magnitude estimates became worse. The stern can begin moving in response to the very force being predicted. I added an implicit midpoint correction using the linearized yaw damping of the blade, the wetted fraction and the fitted yaw inertia. This reduces the predicted response most at high speed and low inertia.

On the 180 preliminary departures, 39,021 requests reached 100 ms and 38,815 reached 600 ms. The first rudder estimate raised direction agreement from 63.8% to 83.7% at 100 ms, while error rose from 1.16 to 1.35 N·m. The larger error was concentrated in updates without a detected rudder reversal. At 600 ms the simulated wing load differed by 0.63 N·m on average between continued updates and held commands. The effect of the residual target-to-shaft displacement was 0.07 N·m. Drive delay is most important early in the prediction.

## How I tested the revision

I compared the full forecast with the progress-aware pilot on 492 paired departures. The comparison uses 432 previous cases and 60 fresh cases. I reran the full forecast on all 492, and the control on the 60 fresh cases and one rotating site for each of the 72 prior condition and phase combinations. I checked those 72 against the retained control records. The other 360 controls retain their own provenance. I kept both predictions running side by side at the new pilot's assistance requests on the fresh draws, 1961 and 2072. These are different trajectories from the initial 180. I compare paired forecasts within each study. The difference between studies cannot isolate the midpoint correction by itself.

The full version uses the revised shaft timing and yaw forecast in routine candidate selection wherever assistance is permitted. I also tested a restricted version. It uses the same new forecast to check for a shortfall but retains the prior command selection when there is none. I tested that restriction on the same 120 boundary departures as the earlier warning study and replayed 20 of the full pilot's runs to check the switch. The restricted version is a follow-up on known cases. Only the full version has the broader comparison and fresh draws.

## Does the revised prediction help?

On the fresh draws 10,745 requests reached 100 ms and 10,690 reached 600 ms. Each entry is a mean absolute moment difference in N·m. The last column shows how often each predictor got the direction of the held load right. The previous model here is the earlier forecast evaluated on the same funded command as the new model.

| Axis and horizon | Previous error | Revised error | Revised load error | Revised shaft error | Delay effect | Later updates | Direction agreement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Wing, 100 ms | 0.662 | 0.425 | 0.411 | 0.158 | 0.436 | 0.000 | 69.7% / 88.4% |
| Rudder, 100 ms | 0.845 | 0.665 | 0.667 | 0.037 | 0.098 | 0.000 | 57.9% / 76.8% |
| Wing, 600 ms | 0.791 | 0.699 | 0.688 | 0.041 | 0.049 | 0.569 | 68.0% / 76.9% |
| Rudder, 600 ms | 1.090 | 0.919 | 0.917 | 0.028 | 0.037 | 0.166 | 57.1% / 65.7% |

The held and continuing trajectories agreed at the first checkpoint. On inferred wing reversals, the delay effect at 100 ms reached 0.526 N·m against 0.400 N·m on other commands. The new shaft model itself was slightly less accurate at that point. Its mean absolute angle error was 0.031 rad for the wing and 0.030 rad for the rudder, up from 0.029 and 0.028 rad. At 600 ms it improved to 0.0075 and 0.0198 rad from 0.0078 and 0.0250 rad. By then the load estimate dominates the error on both axes. Reversals still matter, but increasing motor speed alone would leave most of that error unresolved.

With normal updates continuing through 600 ms, wing error fell from 0.857 to 0.780 N·m and rudder error from 1.105 to 0.932 N·m on those same predictions. A correct prediction about the sign of an achieved load does not mean the boat is turning as requested. Across the full grid, the actual wing moment at the time of a predicted steering shortfall pointed in the requested direction on 61.1% of observable requests.

There is a second limitation. On only 63.2% of the 88,339 requests did the selected wing forecast itself have the same sign as the requested help at the critical instant. The request is calculated on the funded guidance path. The reported wing prediction is from the selected trajectory and the wind branch with the larger residual at that instant. The controller can prioritize yaw work, steering speed and heel. A reversed sign does not prove a better feasible command was available.

At Hood River Bridge in full waves at 10 m/s on draw 1406, the boat had 0.67 m/s of forward flow at 26.2 s. The predicted shortfall 100 ms ahead called for 1.86 N·m to port. The selected wing forecast was 2.02 N·m to starboard. The full pilot later had a knockdown at 73.2 s. The earlier warning pilot arrived at 96.4 s in this case. This single command is a useful point to examine competing constraints, but the trajectories differ throughout the turn.

## How much water can the pilot handle?

Across the 492 departures the revised pilot held control for 47.2% of observed time against 52.4% with the progress-aware pilot. Time within the heading band fell from 53.5% to 48.6%, time above steering speed from 71.3% to 66.5% and time within the heel band from 85.6% to 83.4%. Eastward velocity fell from 0.845 to 0.761 m/s, with drive energy increasing from 0.974 to 1.081 J/m. Recovery after sustained losses changed from 83.3% to 83.8%, with median recovery time rising from 11.65 to 12.2 s.

Turn stops fell from 71 to 62. Supervisor interventions rose from 148 to 149, including a decrease in servo faults from 32 to 30 and an increase in stale observations from 28 to 36. The revised pilot avoided 24 knockdowns and introduced 42. It gained 54 arrivals and lost 69, taking the total from 321 to 306. There were no open legs. Earlier stops can shorten exposure to later faults.

The 60 fresh departures gave a more favorable result. Arrivals rose from 39 to 46, turn stops fell from 11 to four, recovery rose from 84.7% to 88.2%, and both pilots had five knockdowns. Even here control time fell from 49.7% to 47.4% and eastward velocity from 0.862 to 0.830 m/s. The mixture of sites and wave phases affects these comparisons. The test distribution does not estimate weather probabilities.

Each cell gives the progress-aware pilot first and the revised forecast second. The improved draws column counts wave phases where the six sites together spent a greater fraction of recorded time in control. Wave percentages apply to both components of the local significant wave height. A dash means no recovery opportunity.

| Wind and waves | Legs each | In control | Improved draws | East m/s | Drive J/m | Recovered | Knockdowns | Arrivals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 m/s, 6 cm | 12 | 99.8% / 99.6% | 1/2 | 0.57 / 0.57 | 0.56 / 0.55 | — / 100.0% | 0 / 0 | 11 / 11 |
| 7 m/s, 14 cm | 12 | 96.4% / 96.8% | 2/2 | 1.06 / 1.06 | 0.53 / 0.58 | 100.0% / 100.0% | 0 / 0 | 12 / 12 |
| 8 m/s, full | 12 | 41.2% / 45.1% | 1/2 | 0.58 / 0.59 | 1.36 / 1.37 | 89.8% / 90.9% | 1 / 1 | 8 / 8 |
| 10 m/s, 62.5% | 12 | 88.9% / 81.4% | 0/2 | 1.47 / 1.33 | 0.46 / 0.60 | 100.0% / 100.0% | 0 / 0 | 11 / 12 |
| 10 m/s, 75% | 84 | 72.7% / 67.8% | 5/14 | 1.20 / 1.13 | 0.62 / 0.72 | 95.2% / 94.0% | 0 / 2 | 81 / 79 |
| 10 m/s, 81.25% | 84 | 61.3% / 52.8% | 4/14 | 1.03 / 0.90 | 0.76 / 0.92 | 90.2% / 91.7% | 1 / 2 | 72 / 73 |
| 10 m/s, 87.5% | 84 | 50.6% / 46.6% | 4/14 | 0.86 / 0.80 | 0.98 / 1.05 | 90.2% / 89.4% | 1 / 6 | 66 / 61 |
| 10 m/s, full | 84 | 39.3% / 34.0% | 5/14 | 0.69 / 0.60 | 1.28 / 1.45 | 82.9% / 81.5% | 8 / 10 | 47 / 41 |
| 10 m/s, 125% | 12 | 16.2% / 14.1% | 1/2 | 0.36 / 0.29 | 2.62 / 3.12 | 73.9% / 64.0% | 4 / 6 | 2 / 0 |
| 12 m/s, full | 84 | 26.4% / 21.0% | 1/14 | 0.61 / 0.49 | 1.68 / 1.79 | 53.5% / 60.1% | 19 / 24 | 11 / 9 |
| 12 m/s, 125% | 12 | 19.9% / 10.2% | 0/2 | 0.47 / 0.28 | 2.20 / 3.37 | 46.2% / 46.2% | 5 / 6 | 0 / 0 |

At 10 m/s and 75% waves the revised pilot met the earlier five-of-six arrival screen on every draw. It also introduced two knockdowns. At 81.25% it gained one arrival but lost 8.5 percentage points of control time. At 12 m/s in full waves the revised pilot improved control time on just one of 14 draws. I would keep 75% as a reference for comparison with the progress-aware pilot. This is not a safety limit for the physical boat.

## Does the new model belong in routine steering?

| Pilot on 120 common departures | In control | East m/s | Drive J/m | Recovered | Turn stops | Servo faults | Knockdowns | Arrivals |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Progress-aware | 49.5% | 0.874 | 0.989 | 84.5% | 21 | 6 | 8 | 82 |
| Earlier warning | 48.6% | 0.849 | 0.968 | 84.3% | 12 | 11 | 10 | 82 |
| Full forecast | 44.6% | 0.784 | 1.096 | 83.5% | 20 | 11 | 14 | 71 |
| Shortfalls only | 49.5% | 0.870 | 0.942 | 81.6% | 19 | 9 | 8 | 77 |

Restricting the new forecast to updates with a steering shortfall recovered nearly five percentage points of control time compared with using it throughout. Drive energy per metre fell about 5% below the progress-aware pilot. Recovery and arrival counts were lower. All three experimental selectors remain simulation options. I would keep the original pilot as the reference.

I would next test whether the controller ranks two neighboring wing settings correctly when it must trade heading, heel and thrust. Compare the difference in delivered yaw impulse and roll over the next command interval, then over the full horizon, holding the initial state fixed. A smaller average error in absolute moment can still lead to a worse command. The [physical plan](../../docs/validation-plan.md) also needs measured local blade flow, wing loads, shaft motion and independent timing.

## Reproduction and limits

The [compressed evidence](moments.json.gz) includes the measured pairs, checkpoint sums by axis and inferred reversal, the separate exploratory replay, the restricted comparison, the installed configuration and tool revisions. In the source snapshots the full comparison is the base. The initial and turn-only sections replace only files that differ. Hashes cover the model, scoring code, solver, Fleet inputs, trial runner and changing pilot sources. Local CSV export contains the paired study. No telemetry from the held branch is an observation available to the pilot.

Run from the repository root with the [early-warning study](assist.md#evidence-and-reproduction) Fleet cartridge. Use a clean trial output directory and preserve the original evidence before rerunning. The two selectors are now in the same solver. To reconstruct the historical preliminary replay independently, restore the initial source overlay on the captured full source in a separate checkout and run the original driver with phase `audit`. The commands below use that retained replay with its own provenance. A fresh execution may change source digests and the last bits of the recomputed fit.

```sh
uv run python -m tools.boat_analysis.cli prepare
FLEET=build/analysis/codesign/publication/fleet
OUT=build/analysis/moments
uv run python -m studies.steering.moments
(cd projects/simulation && cargo build --locked --release --bin river --target wasm32-unknown-unknown)
cp build/analysis/sailing-loop/target/wasm32-unknown-unknown/release/river.wasm "$OUT/candidate.wasm"
cp "$OUT/candidate.wasm" "$OUT/gated.wasm"
cp studies/steering/moments.json.gz "$OUT/retained.json.gz"
node studies/steering/compact-check.mjs "$FLEET" "$OUT" assist
node studies/steering/compact-check.mjs "$FLEET" "$OUT" assist --turn-only
node --test studies/steering/performance.test.mjs
uv run python -m tools.testing tests/tooling/analysis/test_swell_progress.py tests/tooling/analysis/test_swell_assist.py tests/tooling/analysis/test_swell_moments.py
node studies/steering/assist.mjs "$FLEET" "$OUT" paired 0 1
node studies/steering/assist.mjs "$FLEET" "$OUT" gated 0 1
uv run python -m studies.steering.moment_score --initial "$OUT/retained.json.gz"
node studies/steering/assist_report.mjs "$OUT/report" --moments
```

For partitions replace the last two arguments of each trial command with the zero-based partition number and count. The recorded full experiment used 12 partitions and the turn-only comparison used four. Score only after all partitions have finished. The scorer checks build identity, coverage, repeated measurements, finite differences and checkpoint order before writing the archive.
