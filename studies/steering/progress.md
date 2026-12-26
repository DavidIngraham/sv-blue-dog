# How much control remains during a slow turn?

A slow arrival, a loss of steering and a recovery request are different outcomes. I measured the boat while it was sailing and kept the independently verified arrival as a separate observation.

## What changed

The [clock study](time-limits.md) showed that some turns would complete given another few seconds. I compared the [antenna-corrected pilot with a steering-speed target](steerage.md) against the same pilot with one change to its turn clock. Both could sail for up to 300 seconds. That limit ends the recording and gives an open outcome if the leg is still underway. The 900-second chart duration, 80 m eastward objective, arrival checks, reserve and drive limits stayed in force.

At the first 100 ms update after 18 seconds, the [experimental pilot](../../libraries/autonomy/src/stability.rs) compares absolute heading error with the error four seconds earlier. Both angles use the shortest distance around the compass. A reduction of at least 0.08 rad (4.6°) earns up to four seconds. Every renewal requires a further reduction. Crossing the target while sliding backward still cannot settle an upwind turn when the settling check applies. The original start time never changes. Even steady improvement cannot extend the turn beyond 36 seconds.

The pilot needs an uninterrupted history, valid navigation and wind observations, a timely empty traffic scan and a charted outbound leg. Existing [guidance and command checks](../../libraries/autonomy/src/lib.rs) still take priority. The [chart guard](../../libraries/autonomy/src/geography.rs) checks the drift projection, prospective track and return budget before dispatch. Missing data, an unsafe track, a drive fault or inadequate reserve can withdraw authority. The progress rule supplies no extra power. It cannot authorize an earlier rejected departure or postpone a home approach. The embedded pilot keeps its ordinary clock.

## What the four measures mean

The [study configuration](../../models/configurations/gorge-waves.sysml) supplies the trial bands. They are hypotheses for comparing pilots. None is an accepted requirement for the boat. The [independent measurements](performance.mjs) use simulated truth at the start of each 100 ms interval and stop at the first recorded event. The controller only sees its estimates.

- **Controllability** measures seconds and percentage of observed time with the boat released, control enabled, heading error below 0.23 rad (13.2°), forward water speed at least 0.65 m/s and absolute heel at most 0.35 rad (20.1°). The heading reference is the actual command, including maneuvers. This moderate heel band is a proxy for attitude margin. It cannot establish self-righting ability.
- **Productivity** uses summed net eastward metres divided by summed elapsed seconds, including launch and current. I also report mean displacement per departure and drive joules divided by net eastward metres. A nonpositive denominator gives no energy ratio. These are the wing and helm loads only. They exclude science, hotel loads and solar generation.
- **Recoverability** starts after one sustained second of joint control. A full second outside that state starts an episode at the first lost interval. Recovery requires a full second back inside. Duration includes that confirming second. Short oscillations do not create extra episodes. I count unresolved episodes at the stop, boats never acquiring control and the median of completed recoveries separately. This measures recovery during all maneuvers and disturbances. It cannot isolate wave causation.
- **Safety** keeps physical knockdowns, drive faults, losses of wind or navigation observations and supervisor interventions separate. I count the first sample reporting a simulated tilt above 1.1 rad as a knockdown, even if the batch engine reports it later. The same sample can also contain a controller fault. Stops count that departure once. An intervention counts a latched fault or loss of authority. No rescue is simulated. Observation gaps begin after first acquisition and include stale terminal reports.

Pooling by elapsed time weights long legs more heavily. An early fault can leave a deceptively high time fraction or speed. Read those results together with distance and stops. A finish can occur with an unresolved control episode. Repeated episodes on one boat and the same wave draw across sites do not provide independent estimates of reliability.

## What changed at the boundary

I would keep the progress clock experimental. Across 312 matched departures, 24 extensions on 23 legs produced eight completed turns. Five of those boats arrived. Two later stopped for servo faults and another needed a second extension and stopped. The pilot turned 143 of 542 extra seconds into time under control. Mean distance increased by 0.84 m, while speed made good fell slightly and drive energy per metre increased. The recovered share rose from 81.6% to 82.5%, with a median of 11.3 seconds under both policies. The pilots never established joint control on 18 and 16 legs respectively.

| Pilot | Control s / observed s | In control | East m/s | Mean east m | Drive J/m | Recovered | Median s | Stops | Open | Arrived |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original, fixed | 10036.6 / 17990.5 | 55.8% | 0.831 | 59.3 | 0.937 | 387/468 | 11.1 | 90 | 0 | 162 |
| Original, progress | 10065.9 / 18136.0 | 55.5% | 0.828 | 59.6 | 0.945 | 391/470 | 11.1 | 88 | 0 | 164 |
| New, fixed | 1950.7 / 3935.2 | 49.6% | 0.875 | 57.4 | 0.987 | 82/107 | 11.9 | 27 | 0 | 33 |
| New, progress | 2064.0 / 4331.5 | 47.7% | 0.842 | 60.8 | 1.040 | 96/120 | 11.8 | 24 | 0 | 36 |
| All, fixed | 11987.3 / 21925.7 | 54.7% | 0.839 | 59.0 | 0.947 | 469/575 | 11.3 | 117 | 0 | 195 |
| All, progress | 12129.9 / 22467.5 | 54.0% | 0.831 | 59.8 | 0.964 | 487/590 | 11.3 | 112 | 0 | 200 |

I counted 26 knockdowns with either pilot. Supervisor interventions fell from 101 to 96, including 46 to 39 turn stops and 21 to 23 servo faults. The new pilot recorded 22 drive stalls, 24 legs with a wind gap or stale wind and no recorded navigation losses. It stopped for stale observations 23 times. I count each leg once in the stop column even where a knockdown and a supervisor fault overlap. The 300-second window left no open legs.

| Wind and waves | Legs | In control | East m/s | Mean east m | Drive J/m | Recovered | Median s | Stops | Knockdowns |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 m/s, 6 cm | 12 | 99.8% | 0.57 | 74.0 | 0.56 | — | — | 1 | 0 |
| 7 m/s, 14 cm | 12 | 96.4% | 1.06 | 77.0 | 0.53 | 6/6 | 3.9 | 0 | 0 |
| 8 m/s, full | 12 | 41.2% | 0.58 | 58.1 | 1.36 | 44/49 | 11.3 | 4 | 1 |
| 10 m/s, 62.5% | 12 | 88.9% | 1.47 | 76.5 | 0.46 | 8/8 | 7.8 | 1 | 0 |
| 10 m/s, 75% | 48 | 69.8% | 1.15 | 75.5 | 0.65 | 76/80 | 10.3 | 2 | 0 |
| 10 m/s, 81.25% | 48 | 58.0% | 0.98 | 69.4 | 0.82 | 81/94 | 10.7 | 8 | 1 |
| 10 m/s, 87.5% | 48 | 49.1% | 0.84 | 68.9 | 1.02 | 118/131 | 11.9 | 10 | 0 |
| 10 m/s, full | 48 | 42.1% | 0.74 | 60.7 | 1.18 | 106/128 | 11.6 | 20 | 5 |
| 10 m/s, 125% | 12 | 16.2% | 0.36 | 32.3 | 2.62 | 17/23 | 23.8 | 10 | 4 |
| 12 m/s, full | 48 | 28.9% | 0.65 | 30.8 | 1.55 | 25/58 | 13.8 | 44 | 10 |
| 12 m/s, 125% | 12 | 19.9% | 0.47 | 15.9 | 2.20 | 6/13 | 10.1 | 12 | 5 |

At 10 m/s and 75% height the boat arrived on 46 of 48 legs, with at least five at six sites on each of eight draws. Both stops followed lost wind observations. At 81.25% this fell to 40 arrivals with three on the weakest draw. At full local height, five of 48 legs ended in knockdowns. At 12 m/s and full height I recorded 17 servo faults and ten knockdowns in 48 departures. No additional boats arrived at 12 m/s. I would use 75% as a repeatable simulation reference while keeping the operating envelope unchanged.

The strongest diagnostic is the gap between heel and heading. In full waves at 10 m/s, the boat was within the heel band for 83.3% of the time and above steering speed for 63.6%. It tracked the heading for only 43.5%. At the last tick before the fixed clock stopped a turn, 33 of 46 boats were below 0.65 m/s. Median forward speed was 0.38 m/s. That association motivates measuring useful rudder flow and yaw response before the timeout. It does not identify the cause of slow steering.

Across the original 252 departures, I found 22 simulated knockdowns by checking the first plant event. In one 12 m/s Koberg Beach run the tilt crossed 1.1 rad at 5.16 seconds, between the 100 ms samples. The earlier log recorded a domain stop at 91.9 seconds. This changes when I stop measuring the leg and what hazard I report. The fixed-clock arrival total still matches the previous 300-second comparison.

The progress rule did allow a 22.3-second tack and an 18.6-second jibe at Hood River Bridge to finish on the original draws. Both boats arrived. Two other completed turns, at 12 m/s, ended in later servo stops. The earlier [unconditional 36-second experiment](time-limits.md) reached 168 arrivals on those draws. A boat that must first turn away from its target or regain water flow can miss the progress test. The extra arrivals with the unconditional clock do not establish that it is safe to wait.

## Configuration and reproduction

The live [Gorge model](../../models/configurations/gorge-waves.sysml) supplies the 1.20 m length constraint, 0.53 m beam, 0.28 m² fixed wing, 0.84 m span, shaft 0.165 m forward of midships and 0.20 m rudder span. The [setup](progress.py) re-solves the installed geometry. The [runner](progress.mjs) checks it against the archived fit and holds forcing, 0.18 m/s opposing current and initialization constant within each pair.

I reused 252 departures from the earlier study and added two wave draws (1073 and 1184) at each of six sites for five conditions. At 10 m/s those were 75%, 81.25%, 87.5% and full local significant wave height. I also repeated 12 m/s at full height. Both wave components scale together. Changing wind alone holds the waves constant. These are controlled comparisons. The mix does not estimate how often weather occurs at the sites.

The [scorer](progress_score.py) checks input fingerprints, the set of pairs, event times and the extended recordings in the earlier study. A shared trajectory is valid only if the pilot never reaches a turn decision. The runner separately executes every decision, every new draw and a rotating site per original draw. The [compressed archive](progress.json.gz) identifies shared records and includes source digests, the model revision, configuration, per-leg measurements, individual recovery durations and scores. The CSV and interactive comparison are generated locally.

Use the pinned prepared checkout and the same Fleet cartridge and engine as the steering study. Build the locked release river binary for wasm32-unknown-unknown with the host features. Place it in a fresh study directory as shown below. The last two runner arguments are the zero-based partition and number of partitions. Complete every partition before scoring.

```sh
FLEET=build/analysis/codesign/publication/fleet
OUT=build/analysis/progress
uv run python -m tools.boat_analysis.cli prepare
uv run python -m studies.steering.progress
(cd projects/simulation && cargo build --locked --release --bin river --target wasm32-unknown-unknown --target-dir ../../build/analysis/progress/target)
cp "$OUT/target/wasm32-unknown-unknown/release/river.wasm" "$OUT/candidate.wasm"
node studies/steering/compact-check.mjs "$FLEET" "$OUT" progress
node --test studies/steering/performance.test.mjs
uv run python -m tools.testing tests/tooling/analysis/test_swell_progress.py
node studies/steering/progress.mjs "$FLEET" "$OUT" paired 0 1
uv run python -m studies.steering.progress_score
node studies/steering/progress_report.mjs "$OUT/report"
```
