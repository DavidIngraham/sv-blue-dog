# Can the boat keep a usable fix and enough speed to steer?

I kept the [compact finalist](reach.md) on the same 80 m direct downwind leg. The boat is 1.20 m long with 530 mm beam, a 200 mm rudder span and a fixed 0.28 m² wing. The wing spans 840 mm and the mast is 165 mm ahead of midships. I kept the 0.18 m/s opposing current, staged departure, two wind sources, electrical limits and 150 s deadline. I compared the [yaw pilot](yaw.md) with the same pilot using a corrected antenna observation, a minimum predicted steering speed or both.

## Why were good position fixes being rejected?

The [integrated simulator](../../projects/simulation/src/river/sensors.rs) moves the satellite navigation antenna with the boat. The baseline [inertial filter](../../libraries/autonomy/src/navigation.rs) expects fixes at the center of gravity. The antenna on this loading is about 18 cm forward and 17 cm above that point. When the hull rolls or turns, even a stationary center can produce a significant reported velocity. The filter checks position and velocity together. It can reject the whole fix when the velocity disagrees, even with an accurate position.

On the original Koberg Beach departure with draw 621 the estimated horizontal position was about 0.54 m from the simulated center at 100.5 s. Satellite fix rejections continued as the error reached 3.06 m at 106.5 s. The navigation guard stopped the run at 106.6 s. Wind remained fresh.

In the [steerage experiment](../../models/configurations/gorge-waves.sysml) I bind the static antenna location relative to the loaded center before the first observation. The filter predicts antenna position and velocity using the estimated rotation and bias-corrected angular rate at capture. It accounts for the effects of orientation and gyro bias on that prediction when estimating uncertainty. Late measurements update the buffered capture, then the filter repeats the intervening steps. Initial alignment also corrects for the rotation of the displaced inertial sensor. Alignment during unknown translation or angular acceleration is still a source of error.

The correction uses the same installed geometry as the virtual instruments. It receives no actual boat motion, simulated sensor errors or future waves. The home check uses the center estimate without subtracting the antenna arm again. The radius and independent arrival score are unchanged. The original six-component rejection test, five-second maximum fix age and separate inertial and magnetic freshness checks still apply. The [packet tests](../../projects/simulation/tests/mems.rs) include rotation about a fixed center, delayed aids, loss and recovery of alignment, false fixes and expiry. The experimental installation applies to the integrated V2 simulator. Legacy packets and the regular navigation configuration keep their original interpretation.

## How I constrained steering speed

The [pilot](../../libraries/autonomy/src/stability.rs) projects the water-relative velocity along the bow using the chart current. Every 100 ms it checks each candidate over six steps for both perturbed winds, using the actuator reversal model and the joint drive limits. At or above 0.65 m/s it requires at least that speed on every step. Starting slower or moving backward, the required speed rises linearly from the current estimate to 0.65 m/s by the final step. The recorded deficit is the largest positive shortfall anywhere on either trajectory.

Yaw feasibility comes first. Within the yaw allowance, any candidate meeting the speed path takes precedence over one missing it. If none meet the path, speed shortfall, roll and heading costs decide between the remaining choices. Pursuing the smallest possible shortfall at all costs could lose a turn for a negligible increase in speed. If every candidate exceeds the yaw allowance, the smallest yaw excess still wins. Neither the forecast nor a valid fix grants permission to keep sailing after a supervisor stop.

This is a constraint on the predicted trajectory. A forecast can be infeasible even with a working drive. Actual speed can fall short even when a plan passes. The speed of the hull through the chart current is a proxy for steering authority. The rudder also needs local flow and immersion.

## What changed on the same departures?

I used full local Swell at 10 m/s on draws 621 and 734 to examine the two changes separately and to develop the fallback for infeasible plans. I kept the final settings fixed for the comparison. All 12 reruns of the original yaw pilot matched the prior stop, time, progress, peak heel and drive consumption exactly.

| Pilot | Finishes | Position RMS | Velocity RMS | Rejected fixes | Time below 0.65 m/s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Yaw pilot | 5/12 | 0.456 m | 0.191 m/s | 401 | 37.4% |
| Antenna correction | 5/12 | 0.109 m | 0.054 m/s | 0 | 36.1% |
| Speed constraint | 5/12 | 0.414 m | 0.182 m/s | 317 | 35.5% |
| Both | 5/12 | 0.105 m | 0.054 m/s | 0 | 39.3% |

Root-mean-square errors use the horizontal difference from the simulated center on valid samples. Position is extrapolated to the evaluation time. Velocity is the most recent estimate available to the pilot. Scoring uses the simulated state only after the step. These closed loops can run for different durations and visit different waves. Rejection counts include all fixes rejected through termination. The fraction of time below the speed target includes all recorded samples.

## Where could the pilot hold the course?

I counted only independently verified arrivals. My screen requires at least five of six sites on **each** draw. Wave heights are fractions of each site's local significant height, approximately 18 to 29 cm at 100%. Both components change in proportion with directions and periods held fixed. Light and moderate runs use the indicated absolute combined heights.

I used the earlier draws 407, 512, 621 and 734 for comparison with the previous work. Draws 853 and 962 were unused when I fixed the algorithm. On these new draws I ran both pilots at five settings, giving 60 departures per pilot. The table shows arrivals on the first and second new draws, followed by the measured fraction of time below 0.65 m/s.

| Wind and local wave height | Yaw pilot | Both changes | Low speed, yaw pilot | Low speed, both |
| --- | ---: | ---: | ---: | ---: |
| 10 m/s, 75% | 3 + 6 | 6 + 6 | 10.5% | 13.1% |
| 10 m/s, 81.25% | 5 + 4 | 5 + 4 | 25.2% | 24.2% |
| 10 m/s, 87.5% | 2 + 4 | 3 + 4 | 32.8% | 24.7% |
| 10 m/s, 100% | 1 + 2 | 3 + 4 | 41.5% | 38.5% |
| 12 m/s, 100% | 0 + 0 | 0 + 1 | 45.1% | 47.4% |

The combined pilot gained 15 arrivals and lost six on matched departures. Both finished the same 21 legs. Of nine original stops with no usable location for the drift check, four became finishes. Two ended in turn failures, two stopped at domain limits and one had a servo stop. The combined pilot had no stops for missing location. It still had five stale-input stops in all and eight turn failures, compared with 16 and four respectively for the yaw pilot.

Across those 60 departures the RMS horizontal position error fell from 0.467 to 0.111 m and the velocity error from 0.198 to 0.054 m/s. Valid samples accounted for 99.7% of each trajectory set. The yaw pilot rejected 1,008 fixes. The corrected pilot rejected none and the oldest accepted fix was 600 ms old. The tested instruments share the assumed installation geometry with the estimator. A real receiver could produce multipath errors, antenna flex, timing offsets or filtered velocities that fail this comparison.

The combined pilot missed the required speed path on 24.7% of active forecasts, rising to 40.9% at 12 m/s. Actual time below steering speed fell from 32.0% to 29.4% overall but rose at 12 m/s. The mean electrical draw of the drives was 0.834 W for the yaw pilot and 0.839 W with both changes. The largest heel with both changes reached 75.7°. Stopping times affect every comparison.

I ran 528 departures in the final comparison. Each main pilot ran 252, and the two isolated changes added 12 each. Across the 252 matched departures, finishes rose from 137 to 154 and stale stops with no usable location fell from 27 to zero. The mix gives more weight to the boundary cases and reuses phases across conditions. It does not represent the frequency of conditions on the river.

Across the six draws, the combined pilot finished 34 of 36 at 75% but missed the five-site minimum on draw 734. At 81.25% both pilots missed on draw 962. At 87.5% the combined pilot improved on the earlier pair but missed on the other four draws. These results do not establish a continuous extension. At 12 m/s in full Swell the combined pilot recorded 15 servo stops against six for the yaw pilot and one knockdown against none. This regression deserves a separate loaded drive replay. The stop codes alone cannot identify the mechanical cause.

| Wind and height | Draws | Yaw finishes | Both finishes | Draws meeting screen with both |
| --- | ---: | ---: | ---: | ---: |
| 4 m/s, 6 cm | 2 | 11/12 | 11/12 | 2/2 |
| 7 m/s, 14 cm | 2 | 11/12 | 12/12 | 2/2 |
| 8 m/s, 100% | 2 | 4/12 | 7/12 | 0/2 |
| 10 m/s, 62.5% | 2 | 12/12 | 11/12 | 2/2 |
| 10 m/s, 75% | 6 | 31/36 | 34/36 | 5/6 |
| 10 m/s, 81.25% | 6 | 30/36 | 30/36 | 5/6 |
| 10 m/s, 87.5% | 6 | 20/36 | 26/36 | 2/6 |
| 10 m/s, 100% | 6 | 14/36 | 21/36 | 1/6 |
| 10 m/s, 125% | 2 | 0/12 | 0/12 | 0/2 |
| 12 m/s, 100% | 6 | 4/36 | 2/36 | 0/6 |
| 12 m/s, 125% | 2 | 0/12 | 0/12 | 0/2 |

The sites are different environments and the height comparisons reuse phases. I would keep both changes experimental. I would instrument the next turn trials to separate low forward speed, blade emergence, servo protection and an inability to complete the requested change of heading. The direct navigation comparison supports correcting the antenna geometry. The isolated speed runs do not establish how much of the gain on new draws came from imposing the speed constraint.

## How to repeat the comparison

The [archive](steerage.json.gz) contains the live fit, source digests, OpenSysML revision, scenario digests, matched stops and scores. The [runner](steerage.mjs) checks the prior fit for consistency and uses the newly solved geometry for every departure. Both pilots run from the same binary. The [scorer](steerage_score.py) rejects incomplete or mixed runs and exports the individual records to CSV. This is a virtual comparison. The results do not qualify navigation integrity, available steering torque or a mission operating limit.

Start with the pinned prepared checkout, an empty study output directory and the Fleet bundle below. Build the release river target for wasm32-unknown-unknown and put the resulting binary at `build/analysis/steerage/candidate.wasm`. For partitioned execution use every zero-based worker index and the common worker count in place of the last two numbers.

```sh
FLEET=build/analysis/codesign/publication/fleet
OUT=build/analysis/steerage
uv run python -m studies.steering.steerage
node studies/steering/compact-check.mjs "$FLEET" "$OUT" steerage
for suite in factor repeat fresh screen; do
  node studies/steering/steerage.mjs "$FLEET" "$OUT" "$suite" 0 1
done
uv run python -m studies.steering.steerage_score
node studies/steering/steerage_report.mjs "$OUT/report"
```
