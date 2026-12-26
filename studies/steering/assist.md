# Can the wing make up for a weak rudder?

On an 80 m downwind leg a wave can lift the stern while a turn bleeds off speed. Both changes reduce the moment available from the rudder. A transverse force at the wing, ahead of the center of gravity, can supply some of the missing turning moment. That same force rolls the boat and costs power to set up. I wanted to know whether the boat could use it early enough to keep steering.

## Comparison

I retained the [progress-aware pilot](progress.md) as the control in both experiments. The 1.20 m boat has a 0.53 m beam, a 0.20 m rudder span and a fixed 0.28 m² wing on a shaft 165 mm forward of midships. The six sites use their own local wave spectra and an opposing current of 0.18 m/s. Percentages scale both wave components together. An 18-second turn check can grant more time up to 36 seconds. The 300-second recording window, chart, reserve, drive limits, independent finish check and first knockdown event all stay fixed.

The [study settings](../../models/configurations/gorge-waves.sysml) are experimental. The [controller](../../libraries/autonomy/src/lib.rs) only permits this use of the wing on a charted outbound route with a valid command grant, a timely clear traffic scan, a current heave estimate and usable navigation and wind observations. This includes tacks, which previously used the ordinary maneuver schedule. A request does not change the guidance target, turn clock, avoidance, manual helm, recovery or inhibit state. The embedded controller and default simulation retain their earlier behavior.

### How much turning moment is missing?

The [predictor](../../libraries/autonomy/src/stability.rs) first projects the guidance command after applying the power budget. At each 100 ms step over 600 ms it predicts the achieved helm angle from the measured shaft motion, reversal delay and backlash. It estimates the immersed fraction from heave, pitch, roll and the installed blade geometry, allowing time for rewetting. It signs steering response by the direction of water flow. Backing with the same rudder angle can push the wrong way.

The pilot estimates the yaw moment needed to move toward the target turn rate and subtracts the rudder contribution. The turn rate request is limited to 0.5 rad/s. The empirical rudder response uses the existing gain of 5.5 rad/s² per radian at 0.85 m/s, scaled by yaw inertia, immersed fraction and signed speed squared. This is an estimate of steering authority. Wave orbital velocity, ventilation and the local angle of attack can change the actual load.

When the heading error exceeds the capture band and the rudder falls short, the pilot checks whether the effective flow has dropped below the 0.65 m/s reference or the helm is still working the wrong way at the horizon. It uses the largest signed shortfall across both wind forecasts to score alternative wing settings. The wing moment comes from side force times the longitudinal lever arm. The score penalizes residual turning error and excessive help most strongly near the predicted loss. The pilot still prefers compliance with the yaw work and steering speed constraints, checks heel and thrust, and accounts for the power shared by both actuators. A request can leave the wing where it is.

### What changed in the second forecast?

The first experiment triggered frequently during helm reversals at ample speed. I tested a narrower trigger with a different flow estimate. It projects the measured velocity into the future heading and adds only the deceleration beyond the nominal thrust and drag prediction. The correction is bounded by the study uncertainty setting and decays over 0.45 s. Missing, repeated, reversed or widely separated navigation times cannot supply a speed trend. The pilot checks the lower immersion estimate from the existing uncertainty in stern motion. A late reversal alone no longer triggers assistance when the forecast retains sufficient steering flow. These changes were tested together, so they cannot be separated from this comparison.

## How to read the results

The [same four measures](progress.md#what-the-four-measures-mean) apply throughout. Time in control requires authority, heading tracking, steering speed and bounded heel together. Velocity made good includes current and launch time. Drive energy per net eastward metre excludes instruments and solar generation. Recoveries count sustained losses after acquisition and require one second back in control. A knockdown and a supervisor fault can occur together. Each stopped leg counts once.

The [runner](assist.mjs) also compares each request with the simulated wing moment at its forecast time. A matching sign means the wing is turning the right way for that earlier request. It can still supply too little or too much moment. The controller may issue new commands before the comparison time. Overlapping requests are correlated. Predictions beyond the recorded stop have no outcome. Simulated truth is used only for scoring.

### First comparison across the grid

I tested 372 pairs. The assisted pilot gained 35 arrivals and lost 39, for a change from 242 to 238. On the new 60 alone it gained three and lost six. The new pilot held control for 53.5% of observed time against 53.5% with the progress pilot. Eastward speed changed from 0.840 to 0.836 m/s, average progress from 60.3 to 59.9 m and drive energy from 0.965 to 0.934 J/m. Recovery shifted from 583 of 706 episodes to 575 of 700, with median recovery time increasing from 11.5 to 12.6 seconds.

The pilot cut turn stops from 50 to 42. Servo faults rose from 26 to 28. Supervisor interventions fell from 112 to 108, yet knockdowns rose from 30 to 38. It prevented knockdowns in 15 matched cases and introduced 23 others. A shorter record can hide exposure to later faults. Neither pilot had any open legs.

Each cell below gives the progress-aware pilot first and the assisted pilot second. The control and recovery percentages have different denominators. A dash denotes no observed recovery opportunities.

| Wind and waves | Legs | Control | East m/s | Drive J/m | Recovered | Stops | Knockdowns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 m/s, 6 cm | 12 | 99.8% / 99.8% | 0.57 / 0.57 | 0.56 / 0.56 | — / — | 1 / 1 | 0 / 0 |
| 7 m/s, 14 cm | 12 | 96.4% / 94.7% | 1.06 / 1.04 | 0.53 / 0.54 | 100.0% / 83.3% | 0 / 0 | 0 / 0 |
| 8 m/s, full | 12 | 41.2% / 39.7% | 0.58 / 0.53 | 1.36 / 1.51 | 89.8% / 90.9% | 4 / 2 | 1 / 0 |
| 10 m/s, 62.5% | 12 | 88.9% / 93.0% | 1.47 / 1.50 | 0.46 / 0.45 | 100.0% / 100.0% | 1 / 0 | 0 / 0 |
| 10 m/s, 75% | 60 | 71.5% / 73.6% | 1.19 / 1.22 | 0.63 / 0.62 | 94.7% / 93.5% | 2 / 4 | 0 / 1 |
| 10 m/s, 81.25% | 60 | 58.8% / 60.6% | 0.99 / 1.02 | 0.81 / 0.78 | 88.0% / 89.5% | 9 / 8 | 1 / 1 |
| 10 m/s, 87.5% | 60 | 50.1% / 51.2% | 0.85 / 0.87 | 0.99 / 0.94 | 89.9% / 91.6% | 12 / 10 | 0 / 2 |
| 10 m/s, full | 60 | 41.5% / 36.4% | 0.72 / 0.65 | 1.22 / 1.31 | 81.8% / 80.3% | 26 / 33 | 6 / 10 |
| 10 m/s, 125% | 12 | 16.2% / 21.2% | 0.36 / 0.42 | 2.62 / 2.01 | 73.9% / 57.9% | 10 / 12 | 4 / 8 |
| 12 m/s, full | 60 | 27.6% / 28.6% | 0.62 / 0.64 | 1.62 / 1.42 | 49.4% / 55.6% | 53 / 53 | 13 / 10 |
| 12 m/s, 125% | 12 | 19.9% / 14.6% | 0.47 / 0.39 | 2.20 / 2.28 | 46.2% / 57.1% | 12 / 11 | 5 / 6 |

The pilot requested assistance on 86,258 updates across 357 legs. Of these updates, 24,189 occurred while forward water speed was still at least 0.65 m/s. Of 246 first requests above that speed, just three actually predicted speed below it. A wrong-way helm can trigger the request even if speed stays high. The first forecast asked for help in routine sailing as well as turns.

Of 85,835 requests observed to their comparison time, 55.1% had a simulated wing moment in the direction of the shortfall. The mean absolute differences were 5.4 percentage points of blade immersion, 2.45 N·m of rudder moment and 0.69 N·m of wing moment. These discrepancies include command changes after the original forecast. In particular, the rudder estimate used to request help assumes the original guidance command while actual travel depends on the power shared with the selected wing target. The mean absolute requested shortfall was 2.75 N·m.

### Did earlier warning help?

I compared the revised trigger on 60 of the same boundary cases and 60 additional cases with unused wave phases. The revised pilot had 3,034 requests while the boat was still at or above the steering speed, spread across 99 legs. It predicted reduced flow on every one. Of 26,644 total requests, 365 had predicted forward speed above the reference but insufficient immersed area to retain steering authority at that speed. The simulated wing moment pointed in the requested direction for 59.1% of 26,575 observable comparisons.

| Draws | Pilot | Control | East m/s | Drive J/m | Recovered | Knockdowns | Arrivals |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Repeated | Progress | 50.8% | 0.890 | 0.972 | 82.8% | 4 | 42/60 |
| Repeated | First assist | 52.4% | 0.897 | 0.912 | 80.2% | 6 | 39/60 |
| Repeated | Revised | 50.5% | 0.879 | 0.927 | 85.2% | 6 | 40/60 |
| Unused | Progress | 48.3% | 0.859 | 1.006 | 86.2% | 4 | 40/60 |
| Unused | Revised | 46.8% | 0.821 | 1.009 | 83.5% | 4 | 42/60 |

The two pilots each arrived 82 times in 120 legs. The revised pilot gained 13 arrivals and lost 13. Turn stops fell from 21 to 12 while servo faults rose from six to 11, including ten reported stalls with assistance. Wind losses rose from three to four. The revised pilot avoided six knockdowns and introduced eight. The four measures do not support extending the operating envelope.

| Wind and waves | Legs | Control | East m/s | Drive J/m | Recovered | Stops | Knockdowns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 m/s, 75% | 24 | 78.0% / 78.9% | 1.30 / 1.31 | 0.58 / 0.56 | 93.3% / 97.2% | 1 / 0 | 0 / 0 |
| 10 m/s, 81.25% | 24 | 63.8% / 57.0% | 1.08 / 0.96 | 0.72 / 0.81 | 95.7% / 92.7% | 2 / 2 | 0 / 1 |
| 10 m/s, 87.5% | 24 | 53.2% / 54.8% | 0.91 / 0.93 | 0.93 / 0.88 | 90.4% / 87.2% | 5 / 5 | 1 / 1 |
| 10 m/s, full | 24 | 37.8% / 36.5% | 0.66 / 0.65 | 1.32 / 1.32 | 83.6% / 84.0% | 11 / 10 | 2 / 3 |
| 12 m/s, full | 24 | 22.6% / 19.7% | 0.54 / 0.48 | 1.94 / 1.92 | 64.0% / 59.5% | 19 / 21 | 5 / 5 |

At 10 m/s and 75% waves, all 24 revised legs arrived with no knockdowns. At 81.25% both pilots met the earlier five-of-six arrival screen on these four draws, yet the revised pilot spent less time in control and had a knockdown. At 12 m/s in full waves its control time fell to 19.7% and only three of 24 arrived. I would continue using 75% for repeatable comparisons. These studies cannot establish a safe operating limit.

At Hood River Bridge in full local waves at 10 m/s, the revised controller recovered two previously stopped departures. Draw 1295 ended at 26.6 seconds in a knockdown under the progress pilot. The revised boat arrived at 151.8 seconds, just beyond the old observation window. On draw 1406, the prior pilot stopped a turn at 74.9 seconds. At 28.9 seconds the revised boat still had 0.89 m/s of forward flow. Looking 0.6 seconds ahead, its adverse forecast was 0.14 m/s with 75% blade immersion. The requested wing contribution was about −0.99 N·m and the selected forecast supplied −0.33 N·m, both turning toward starboard. It arrived at 96.4 seconds. A whole trajectory changed, so the arrival cannot be credited to that single command.

I would keep both versions optional. The next [physical check](../../docs/validation-plan.md) should separate an incorrect load prediction from a correct command delivered late. Measure the actual local inflow and rudder torque during low-speed turns and wing reversals. Compare the wing moment with its estimate first over a held command and then under normal repeated updates. A trial can expose limits of this controller without qualifying the physical boat.

## Evidence and reproduction

The [first archive](assist.json.gz) and [flow archive](assist_flow.json.gz) retain their model revision, installation, source digests, individual inputs, measurements and recorded events. Each includes snapshots of the changing model file, pilot and runner. The [scorer](assist_score.py) checks fingerprints, rejects duplicate or missing pairs, separates new draws and checks every independently rerun control against its archived endpoint and time history summaries.

I reran the first assisted pilot on all 312 previous cases, replayed one rotating control site per condition and draw (52 checks), and ran both pilots on 60 unused cases (1295 and 1406). The second experiment reused those 60 conditions with ten rotating baseline checks. It ran both pilots on another 60 unused cases (1517 and 1628). The boundary settings are 10 m/s at 75%, 81.25%, 87.5% and 100% of local significant wave height, plus 12 m/s at full height. The ten original and subsequent wave draws on the main boundary grid do not represent a probability distribution of weather along the river.

Use the pinned toolchain and the prepared Fleet cartridge from the progress experiment. Run from the repository root in a fresh output directory for each study. The first archive is input to the follow-up. For partitioned runs replace the last two runner arguments with a zero-based index and partition count. Finish every partition before scoring.

```sh
uv run python -m tools.boat_analysis.cli prepare
FLEET=build/analysis/codesign/publication/fleet
(cd projects/simulation && cargo build --locked --release --bin river --target wasm32-unknown-unknown --target-dir ../../build/analysis/assist-target)
node --test studies/steering/performance.test.mjs
uv run python -m tools.testing tests/tooling/analysis/test_swell_progress.py tests/tooling/analysis/test_swell_assist.py
for study in assist assist_flow; do
  OUT=build/analysis/assist
  option=""
  if [ "$study" = assist_flow ]; then
    OUT=build/analysis/assist-flow
    option=--flow
  fi
  uv run python -m "studies.steering.$study"
  cp build/analysis/assist-target/wasm32-unknown-unknown/release/river.wasm "$OUT/candidate.wasm"
  node studies/steering/compact-check.mjs "$FLEET" "$OUT" assist
  node studies/steering/assist.mjs "$FLEET" "$OUT" paired 0 1
  uv run python -m studies.steering.assist_score $option
  node studies/steering/assist_report.mjs "$OUT/report" $option
done
```
