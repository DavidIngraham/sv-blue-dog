# Can the wing damp roll and yaw on a direct downwind leg?

I kept the [compact finalist](reach.md) at 1.20 m long, 530 mm beam, 200 mm rudder span, 840 mm wing span and 165 mm mast station forward of midships. Its 0.28 m² wing rotates about the existing shaft. I wanted to change the force on that wing without changing its area or asking the boat to sail a longer course.

## How I controlled the load

The [study](../../models/configurations/gorge-waves.sysml) compares the earlier direct pilot with a continuous setting in the [host pilot](../../libraries/autonomy/src/stability.rs). The controller uses estimated apparent air velocity at the moving rig, estimated motion, chart current, shaft feedback and a short-lived correction from measured bending. It has no access to wave phase, actual immersed area or the simulated force used for scoring.

The pressure approximation resolves both longitudinal and transverse force. A force to port at the mast produces negative roll and positive yaw moments. If the boat is rolling in the positive direction and turning to port, that force helps the roll and hurts the heading. The pilot penalizes a predicted moment that reinforces either rate after accounting for desired heel and heading. The rudder shares the turning demand. A coupled force cannot independently cancel two arbitrary moments.

With wind arriving within about 40° of the stern and apparent speed above 5.525 m/s, the pilot estimates the next apparent bearing from the measured yaw rate. Two opposite shaft biases aim to limit the component of air velocity normal to the wing to 6.5 m/s. The bias fades toward the maximum forward thrust direction below 0.65 m/s of estimated forward speed through water. These are search targets. Actual speed can fall below the target, and actual pressure can exceed it.

The search starts on both sides of the apparent flow. It allows half a command interval of angular travel around each bias and refines the wing and helm in six decreasing steps down to 0.005 radians. The pilot compares the worse of two wind perturbations over six 100 ms steps, accounting for shaft travel, signed steering response, rudder immersion, hull resistance and the cost of losing speed. This is a bounded local search. Outside the aft-wind condition it uses the earlier predictive control law. The new setting does not replace ordinary navigation, emergency action, turn completion or the loss-of-wind rules.

I kept the drive limits of 5 W over the first step and 1.65 W over a held plan. These constrain forecasts. The simulator measures electrical work separately. I tested the optional mode with [low reserve, restart and loss of both wind sources](compact-check.mjs).

## What counts as control?

Each trial uses a supported departure, the corrected head and a diverse backup, an 80 m eastbound objective, a 0.18 m/s opposing current and the original 150-second limit. I count the simulator's verified finish. A provisional onboard arrival can precede a different final result. Earlier stops and the full elapsed time still count in the power and motion summaries.

Four development draws at six sites came from the earlier direct-course comparisons. I kept the selected controller fixed for two new draws at each site. My screen requires at least five of six arrivals on **each** new draw. This is an engineering comparison on a short leg. An admissible mission or a safe operating limit requires separate evidence. The sites are different environments, and the two draws provide little information on rare failures.

I held the local wave periods, directions, component-height ratio and current fixed as I varied wind and total significant height. Full Swell ranges from about 18 to 29 cm across the sites. I compared the two pilots at each site with the same seed and forcing. The 4 and 7 m/s comparisons instead use total heights of 6 and 14 cm. After the 75% and 100% results diverged I subdivided the height range at 10 m/s using the same two draws. Those extra height comparisons explore the transition without adding independent wave phases.

## What happened?

On the four development draws continuous feathering finished 14 of 24 versus 10 for the earlier pilot. Mean eastward progress rose from 56.9 to 65.2 m. The corresponding average of individual root-mean-square heel angles went from 15.1° to 15.7°. I used these runs for design, so the table below excludes them.

The two numbers in each pilot column are finishes out of six on the first and second new draw. All percentages scale the local Swell height, including both wave components.

| Wind and waves | Earlier pilot | Continuous | Both draws pass with continuous |
| --- | ---: | ---: | --- |
| 4 m/s, 6 cm | 6 + 6 | 6 + 6 | Yes |
| 7 m/s, 14 cm | 6 + 6 | 6 + 6 | Yes |
| 8 m/s, 100% | 2 + 3 | 2 + 4 | No |
| 10 m/s, 62.5% | 6 + 6 | 6 + 6 | Yes |
| 10 m/s, 75% | 6 + 4 | 6 + 5 | Yes |
| 10 m/s, 81.25% | 4 + 4 | 3 + 5 | No |
| 10 m/s, 87.5% | 5 + 5 | 4 + 6 | No |
| 10 m/s, 100% | 3 + 2 | 1 + 2 | No |
| 10 m/s, 125% | 0 + 0 | 0 + 0 | No |
| 12 m/s, 100% | 0 + 2 | 0 + 0 | No |
| 12 m/s, 125% | 0 + 0 | 0 + 0 | No |

At 75% height the two pilots shared nine arrivals. Continuous feathering added two and lost one. Mean progress increased from 67.3 to 74.4 m, average roll fell from 10.3° to 9.5° and time below steering speed fell from 19.8% to 13.3%. This is the strongest case for the new setting. The earlier pilot passed again at 87.5% after missing at 81.25%, so a smooth limiting wave height would be misleading.

At full height and 10 m/s the new pilot lost three arrivals and gained one. Four runs stopped during turns, three lost fresh observations, one left the operating domain and one recorded a knockdown. Mean progress fell from 56.9 to 43.4 m. Time moving backwards rose from 10.1% to 14.0%. The sail removed roll energy on average during active forecast samples, with mean roll power changing from +0.040 to −0.041 W, but yaw power rose from +0.160 to +0.248 W. That is consistent with the wing damping one axis while driving the other. It does not isolate the effect of the controller from its exposure to different parts of each wave train.

Across the 132 fresh departures per pilot, continuous feathering finished 74 and the earlier pilot 76. These cases share seeds across weather conditions. They do not represent an annual distribution or independent reliability observations. I would retain the earlier pilot for comparison and test a limit on predicted yaw energy during reversals before promoting the new setting. I cannot claim a general extension in wind or swell.

## Reproduction

The [trial archive](continuous.json.gz) contains the fixed configuration, source and binary fingerprints, paired rows and scores. Each departure retains its input digest. Compare the development and repeat groups separately. The [scorer](feather_score.py) checks pairing, solver and source identity and exports the per-departure CSV. The actuator energy calculation divides total simulated work by elapsed time. Mean roll weights each departure equally. Yaw, low speed and reverse motion weight recorded samples equally. Signed mechanical power uses the corresponding sail moment times body rate on eligible predictive samples. Negative power indicates that the sail removes rotational energy in that axis at those instants. Different stopping times and wave phases affect every comparison.

Use the pinned prepared checkout with the Fleet bundle in the path below. Build the release river target for wasm32-unknown-unknown and put it at `build/analysis/continuous/candidate.wasm`. Start with a clean output directory. For multiple workers partition each suite by replacing the final two numbers with every zero-based shard and the common shard count.

```sh
FLEET=build/analysis/codesign/publication/fleet
OUT=build/analysis/continuous
uv run python -m studies.steering.continuous
node studies/steering/compact-check.mjs "$FLEET" "$OUT" continuous
for suite in core repeat edge mild; do
  node studies/steering/continuous.mjs "$FLEET" "$OUT" "$suite" 0 1
done
uv run python -m studies.steering.feather_refine
uv run python -m studies.steering.feather_score
node studies/steering/feather_report.mjs "$OUT/report"
```
