# How much wing can the compact hull carry?

I want enough sail to make progress in light air without losing steering in a following sea. This is a simulated design screen. The experimental controller runs in the host simulator. The installed SC-01 fit, production pilot and operating permissions remain unchanged.

## What varies?

The [study definition](../../models/configurations/gorge-waves.sysml) extends the [compact comparison](compact.md). All alternatives share a 1.20 m length, a stock 460 mm aft of the origin and 1.259 mm nominal swept clearance before tolerances. I used three beams from the previous search, two blade spans at constant rudder area and nine rigs. That gives 54 discrete alternatives.

| Variable | Values |
| --- | --- |
| Beam | 430, 505, 530 mm |
| Rudder span | 200, 280 mm |
| Wing span | 720, 840, 960 mm |
| Wing area | 0.24, 0.28, 0.32 m² respectively |
| Mast station | 45, 105, 165 mm forward of midships |

The reference aerodynamic force acts on the shaft at half span above the deck. The section model also produces a pitching moment about the shaft. Moving the shaft moves the force reference and changes yaw leverage. It does not fix the center of pressure at every incidence. Changing area here also changes height, aspect ratio and mass. The 720 mm version is a compact derivative without the storm shoulder.

I transferred changes in mass and diagonal inertia to the installed ledger using a uniform blade at constant chord, a fixed head mass and a drive moving with the shaft. Shaft inertia scales with span. I solved free trim, initial restoring stiffness and the righting arm at 20 degrees for every rig and beam. The grouped hull cells displaced mass within 0.15% of the static solution. These assumptions leave bearing loads, internal packaging, mast support, local flows, wiring and build tolerances open. Damping, resistance and the steering mass carry over from the earlier comparison.

## What can the controller see?

The [pilot](../../libraries/autonomy/src/stability.rs) estimates forward speed from observed ground velocity and chart current. It evaluates normal pressure and profile drag against two apparent wind perturbations. Predicted hull resistance opposes signed speed. Rudder response depends on how much blade remains wet and on signed speed squared. The pilot penalizes braking and loss of steering speed. An early warning uses heel, roll rate, yaw rate, yaw acceleration and relative wind angle. It adds the option to feather at the anticipated wind angle, keep the current shaft angle or reduce side force while retaining thrust. A warning alone does not establish that the wing unloaded in time.

In the [restart and wind-loss check](compact-check.mjs) I also replayed the installed reference for up to 30 seconds without the outage. At 48 warning samples the hull was still below 12 degrees of heel. At 23 of those samples the requested shaft angle reduced the instantaneous normal-pressure side-force estimate relative to holding the measured angle. This checks the command path. Actual drive delay and the next wave still matter.

Every 100 ms the pilot compares candidate angles subject to the same rate, reserve, 5 W first-step and 1.65 W held-plan limits. It predicts six steps. Stale wind cannot authorize a new correction. In the optional reach mode the [guidance loop](../../libraries/autonomy/src/lib.rs) can choose a heading 20 degrees either side of downwind, holding that side until the projected cross-track error calls for a turn. The ordinary turn timer, survey adjustments, chart guard, recovery and power supervisor remain active. The final 12 m revert to the ordinary planner after any active turn.

## How did I compare them?

Each boat attempted the same 80 m eastbound departure at Mosier and Lyle Sandbar with a 0.18 m/s opposing current and the constrained pilot with reach guidance. I used the same site seed across boats and wind conditions. Light and moderate cases scale both wave component heights together to a combined significant height of 0.06 or 0.14 m, keeping local periods and directions. The 10 m/s case uses the regional Swell preset unchanged. These are constructed combinations. Changing wind and waves together does not isolate their individual effects.

I count the first terminal event through 150 seconds, including startup, with a separate 60-second snapshot. A timeout is an incomplete leg. A turn stop means the maneuver did not settle within the existing allowance. The two-site ranking maximizes arrivals in the weakest wind group first, then total arrivals, six-input energy windows, mean eastward distance and finally lower average root-mean-square roll. That order is a screening choice. A boat can rank first while missing the energy target.

For the [energy replay](../../docs/energy.md), I kept the scheduled route and charged duration-weighted drive power across all attempts, including failures. Each stepped panel layout uses the candidate shaft position and wing envelope, both tacks and 8 by 2 rays per cell. The weather replay and leg simulations are separate. A short downwind run cannot demonstrate the full out-and-back duty schedule.

## Results

Of 324 departures, 183 finished. Splitting the results by wing size shows why a single success percentage conceals the trade. Each cell contains 36 departures.

| Area | 4 m/s | 7 m/s | 10 m/s Swell |
| --- | ---: | ---: | ---: |
| 0.24 m² | 0 | 36 | 12 |
| 0.28 m² | 15 | 36 | 10 |
| 0.32 m² | 35 | 35 | 4 |

In light air, 57 of the 58 misses reached the time limit and one encountered a servo stop. In Swell the 82 misses broke down into 55 incomplete turns, 18 domain stops, five stale observations, two servo stops and two timeouts. The sole moderate-wind miss was an incomplete turn.

The 45, 105 and 165 mm stations produced 3, 11 and 12 Swell arrivals respectively, with the same number of attempts at each station. The corresponding light-wind counts were 13, 17 and 20. With only two site draws per design the small difference between the last two positions is weak evidence for moving the mast another 60 mm. The 530 mm beam gave 13 Swell arrivals versus seven and six on the 430 and 505 mm beams.

Six designs finished five times, none all six. Three 530 mm designs with the forward shaft tied on 665 energy windows. The 200 mm rudder with the 0.28 m² wing led on mean progress at 76.74 m, less than a metre ahead of its 0.32 m² counterpart at 76.05 m. The smaller wing finished both Swell departures but only one light-air crossing. All five arrivals came after the original 60-second snapshot. The time allowance matters.

For the leading configuration, six panel inputs yielded 68.40 Wh/day after charger costs against 65.95 Wh/day scheduled demand. Twelve inputs cleared 675 energy windows. The target is 975 of 1,083. A 16 by 4 ray check on the 430 mm beam with the intermediate wing and the 530 mm beam with the largest wing, both with the original mast station, changed mean six-input yield by about 0.02 Wh/day each.

## Does the result repeat?

I changed the seed at all six sites, keeping the draw paired across boats and planners. The two leading hulls share the same geometry except for the wing. I also included the earlier 530 mm reference with a deep rudder and a 430 mm alternative. The previous pilot is paired on the reference only. Direct keeps the new thrust and unloading logic with the optional reach disabled.

| Beam / rudder (mm) | Area (m²) | Station (mm) | Pilot | 4 m/s | 7 m/s | Swell | Energy windows |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 530 / 280 | 0.32 | 105 | Previous | 6 | 6 | 0 | 654 |
| 530 / 280 | 0.32 | 105 | Direct | 6 | 6 | 1 | 655 |
| 530 / 280 | 0.32 | 105 | Reach | 6 | 6 | 0 | 652 |
| 430 / 280 | 0.28 | 105 | Direct | 6 | 6 | 0 | 640 |
| 430 / 280 | 0.28 | 105 | Reach | 3 | 6 | 0 | 639 |
| 530 / 200 | 0.28 | 165 | Direct | 5 | 6 | 3 | 665 |
| 530 / 200 | 0.28 | 165 | Reach | 2 | 6 | 0 | 665 |
| 530 / 200 | 0.32 | 165 | Direct | 5 | 6 | 1 | 665 |
| 530 / 200 | 0.32 | 165 | Reach | 6 | 6 | 0 | 665 |

Each wind column has six attempts per row. Across the four paired designs, direct guidance finished 51 of 72 legs and reaching finished 41 of 72. The Swell count was five versus zero. On the 0.28 m² finalist the three missed direct Swell runs ended in one domain stop, one unfinished turn and one timeout. I would carry this geometry into tests with direct guidance. The matched reference comparison gained just one arrival with the new thrust and unloading logic. There is too little evidence to assign the improvement on the finalist to controller changes alone.

The next useful test is to charge each proposed jibe for its expected time without useful thrust and compare predicted arrival along both routes. I would vary wind and wave height independently and repeat across more wave phases before selecting fixed sail area or accepting a wind limit.

## Reproduction

Use the prepared pinned environment and the Fleet bundle under `build/analysis/codesign/publication/fleet`. Build the release river WebAssembly target from `projects/simulation` and copy the binary to `build/analysis/reach/candidate.wasm`. The [archive](reach.json.gz) retains the model configuration, detailed job digests, solver and engine fingerprints, terminal observations and scores. The following commands run serially. The two numbers after the study name select a zero-based shard and shard count. Use every shard exactly once in a clean output directory.

```sh
FLEET=build/analysis/codesign/publication/fleet
OUT=build/analysis/reach
uv run python -m studies.steering.reach prepare
uv run python -m studies.steering.reach solar
node studies/steering/compact-check.mjs "$FLEET" "$OUT" reach
node studies/steering/reach.mjs "$FLEET" "$OUT" screen 0 1
uv run python -m studies.steering.reach_score
node studies/steering/reach.mjs "$FLEET" "$OUT" old 0 1 B530R280S960X105
node studies/steering/reach.mjs "$FLEET" "$OUT" reference 0 1 B530R280S960X105
node studies/steering/reach.mjs "$FLEET" "$OUT" middle 0 1 B430R280S840X105
node studies/steering/reach.mjs "$FLEET" "$OUT" holdout 0 1 B530R200S840X165 B530R200S960X165
uv run python -m studies.steering.reach_score final
node studies/steering/reach_report.mjs "$OUT/report"
```
