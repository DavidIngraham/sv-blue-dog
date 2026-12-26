# Does limiting sail work in yaw keep the boat under control?

I tested a limit on how much energy the sail can add to a turn while the boat is trying to stay upright. I kept the [compact boat](reach.md) and its 0.28 m² wing fixed. The boat is 1.20 m long with a 530 mm beam, 200 mm rudder span, 840 mm wing span and the mast 165 mm ahead of midships. The objective is still to sail straight downwind. The pilot can rotate the existing wing and rudder.

## How the pilot chooses an angle

The [study settings](../../models/configurations/gorge-waves.sysml) apply to an optional [simulator pilot](../../libraries/autonomy/src/stability.rs). Every 100 ms it tests a 600 ms hold in two wind perturbations. It estimates sail moment about the body vertical axis using apparent flow, mast leverage and a fading correction from measured bending. Multiplying moment by body rotation rate gives power. Integrating only the positive part gives the energy the sail adds to the turn. Damping later in a plan earns no credit against earlier excitation.

I allowed 0.035 J per forecast plus the rotational energy shortfall between the present rate and the rate needed to close the heading error over the forecast, capped at 0.5 rad/s. The allowance resets at each prediction. The pilot checks the worse wind case first. Among feasible angles it compares heading, heel, steering speed and movement costs. If none pass, it reports the predicted work and allowance and selects the least excess among the angles tried. This local search cannot guarantee a bound on actual motion, cumulative energy or even the next sample.

The [previous pilot](continuous.md) could trade steering demand against wing load. In the new variant the heading controller supplies the helm request. The sign reverses below −0.15 m/s of estimated forward speed through water. The wing search includes both pressure biases, held and neutral positions, with four refinement steps. I limited aft-wind angles to ±0.40 rad and allowed wider travel across the wind to recover drive. Both axes still share 5 W for the initial step and 1.65 W averaged over the held prediction. The existing rules for stale inputs, jibes, reserve and arrival remain in force.

For each power-limited command the pilot estimates both shaft velocities from successive fresh status reports. It ignores duplicate captures and drops velocity history after a gap or loss of authority. Each shaft can coast, slow and take up clearance before changing direction. The [drive profile](../../projects/simulation/src/river/worm.rs) supplies the time constants, loaded rate, holding tolerance and backlash. Neither motor state nor true wave phase enters the forecast.

## Which comparisons count?

I used the same verified 80 m eastbound finish, 150 s deadline, 0.18 m/s opposing current, diverse wind sensing and six sites as in the prior comparison. The local Swell setting has significant height of roughly 18 to 29 cm depending on site. I scaled both wave components together, keeping periods, directions and current fixed. My screen requires **five of six arrivals on each draw**. A pair such as 6 + 4 misses it. A finish can include substantial heel or loss of headway.

I used four development draws to adjust the helm and wing search. At 10 m/s in full Swell the final variant finished 10 of 24, against 14 with continuous feathering and 10 with the earlier direct pilot. I then froze the settings. The comparison includes changes to helm and wing search, so it cannot attribute the difference to the energy limit or timing alone.

The height sweep uses draws 407 and 512. I reused the two reference columns from the [previous archive](continuous.json.gz) after checking configuration, weather, site and seed. I replayed all 12 prior departures on development draw 71 with the revised simulator and matched stop, time, eastward distance, peak heel and drive energy exactly. For draws 621 and 734 I reran all three pilots. Each weather cell reuses phases across pilots. Cases at different heights share seeds and the sites differ, so pooled finishes do not estimate mission reliability.

## Where did it work?

Each entry is the number of verified arrivals at six sites on the first draw plus the number on the second. The first block uses the earlier phases, the second uses 621 and 734.

| Wind and height | Direct | Continuous | Yaw limit |
| --- | ---: | ---: | ---: |
| 4 m/s, 6 cm | 6 + 6 | 6 + 6 | 5 + 6 |
| 7 m/s, 14 cm | 6 + 6 | 6 + 6 | 5 + 6 |
| 8 m/s, 100% | 2 + 3 | 2 + 4 | 2 + 2 |
| 10 m/s, 62.5% | 6 + 6 | 6 + 6 | 6 + 6 |
| 10 m/s, 75% | 6 + 4 | 6 + 5 | 4 + 6 |
| 10 m/s, 81.25% | 4 + 4 | 3 + 5 | 6 + 5 |
| 10 m/s, 87.5% | 5 + 5 | 4 + 6 | 3 + 3 |
| 10 m/s, 100% | 3 + 2 | 1 + 2 | 4 + 2 |
| 10 m/s, 125% | 0 + 0 | 0 + 0 | 0 + 0 |
| 12 m/s, 100% | 0 + 2 | 0 + 0 | 1 + 0 |
| 12 m/s, 125% | 0 + 0 | 0 + 0 | 0 + 0 |

| Fresh comparison | Direct | Continuous | Yaw limit |
| --- | ---: | ---: | ---: |
| 10 m/s, 75% | 6 + 5 | 6 + 6 | 6 + 6 |
| 10 m/s, 81.25% follow-up | 4 + 6 | 5 + 6 | 5 + 5 |
| 10 m/s, 87.5% | 4 + 4 | 4 + 4 | 5 + 3 |
| 10 m/s, 100% | 3 + 1 | 4 + 2 | 2 + 3 |
| 12 m/s, 100% | 0 + 1 | 2 + 2 | 1 + 2 |

Across the 132 departures per pilot in the height sweep the direct pilot finished 76, continuous feathering 74 and the yaw pilot 72. Both light and moderate losses for the yaw pilot were servo stops. The original four fresh comparisons gave 24, 30 and 28 finishes respectively in 48 departures per pilot. I added the [81.25% repeat](yaw_confirm.json.gz) after seeing its first result. Only the yaw pilot passed on all four draws at this height, with 21 of 24 finishes against 19 for continuous and 18 for direct. It missed the screen at 75% on draw 407 and at 87.5% on three draws. All three of its misses at 81.25% were stale stops at Koberg Beach. I see a repeatable gain at one setting, with no continuous extension of the envelope.

Across the four draws at full height the yaw pilot finished 11 of 24 at 10 m/s compared with nine for each reference. At 12 m/s it tied continuous feathering at four against three for direct control. The advantage at 10 m/s came from the earlier phases and disappeared on the fresh pair.

## Which predictions improved?

On the original four fresh comparisons I checked each predicted reversal with an available shaft reading exactly 100 ms later. I used the same power-limited target for both predictions. The immediate model slews at the loaded rate as soon as the command changes. The timing model predicts continued motion in the old direction first. These are samples on the same simulated trajectories, including multiple predictions during a reversal. They do not count independent mechanical events.

| Axis | Samples | Mean absolute error with immediate slew | With timing |
| --- | ---: | ---: | ---: |
| Wing | 10,980 | 4.29° | 2.12° |
| Helm | 8,435 | 2.89° | 1.19° |

At full height on the fresh draws, I compared the actual simulated sail moment times the body yaw rate while prediction was active. Negative work reduces the signed mean here. For the controller's allowance I counted positive work only. The low-speed fraction includes all recorded samples, including incomplete legs. Mean heel averages the root-mean-square angle of each leg equally.

| Full Swell | Mean sail power into yaw | Mean heel | Below 0.65 m/s | Mean drive power |
| --- | ---: | ---: | ---: | ---: |
| 10 m/s continuous | 0.153 W | 14.1° | 32.8% | 0.82 W |
| 10 m/s yaw limit | 0.088 W | 14.1° | 37.4% | 0.88 W |
| 12 m/s continuous | 0.268 W | 20.9° | 39.0% | 0.91 W |
| 12 m/s yaw limit | 0.028 W | 17.7° | 50.0% | 0.94 W |

Counting only positive contributions to yaw on these same samples, mean power fell from 0.459 to 0.355 W at 10 m/s and from 0.865 to 0.414 W at 12 m/s. At 10 and 12 m/s respectively, 20.8% and 21.9% of selected full-height forecasts exceeded the allowance even at the best angle tried. Less sail energy went into yaw, but the boat spent more time short of steering speed. At 12 m/s the sail still added 0.096 W to roll on average. The largest heel on those 12 yaw runs was 74.2°. No electrical trip occurred.

## Why did the boat stop?

At 10 m/s in fresh full Swell the yaw pilot recovered two continuous-pilot failures but lost three of its successes. Of seven misses, five stopped with stale inputs, one triggered a domain stop and one reported arrival without a verified finish. At Koberg Beach on both draws and at Mosier and Memaloose Island on draw 734 the wind was still fresh. The [navigation guard](../../libraries/autonomy/src/geography.rs) recorded reason 13, meaning it could not project drift from a valid location. Only the Eighteenmile Island stop had expired wind and reason 14. Across all nine fresh stale stops seven had reason 13 with fresh wind.

I would trace the fix and attitude timestamps at the four location failures and test whether the pilot can retain headway while reducing yaw work. I would leave all retrieval conditions in force. A shaft angle predicted accurately one step ahead does not establish when the actual rig produces an opposing moment.

## Reproduction

The [comparison archive](yaw.json.gz) retains input digests, configuration and runtime identities, paired departures, forecast counts and scores. The [scorer](yaw_score.py) checks completeness and pairing and writes a CSV. The [stale-stop replay](yaw_replay.mjs) checks job digest, outcome, time and progress again before saving the [final two seconds](yaw_stops.json.gz) of each relevant departure. These are virtual engineering comparisons. Actual loaded shaft delays, rig moments, wind availability and steering recovery still need physical measurements.

Use the prepared pinned checkout and Fleet bundle below. Build the release river binary for wasm32-unknown-unknown and place it at `build/analysis/yaw/candidate.wasm`. Start with a fresh study output directory. To partition a suite, replace the final two numbers by each zero-based worker index and a common worker count.

```sh
FLEET=build/analysis/codesign/publication/fleet
OUT=build/analysis/yaw
uv run python -m studies.steering.yaw
node studies/steering/compact-check.mjs "$FLEET" "$OUT" yaw
for suite in tune parity fresh screen; do
  node studies/steering/yaw.mjs "$FLEET" "$OUT" "$suite" 0 1
done
uv run python -m studies.steering.yaw_score
node studies/steering/yaw_replay.mjs "$FLEET" "$OUT"
node studies/steering/yaw_confirm.mjs "$FLEET" "$OUT" 0 1
node studies/steering/yaw_confirm.mjs "$FLEET" "$OUT" 1
node studies/steering/yaw_report.mjs "$OUT/report"
```
