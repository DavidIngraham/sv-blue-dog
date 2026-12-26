# SC-01 departure control study

25 December 2026. Exploratory simulation for the [Gorge wave configuration](../../models/configurations/gorge-waves.sysml). Can fresh rig wind, a supported launch and coordinated sail and rudder commands prevent an early withdrawal? I used the loaded 960 mm boat unless stated otherwise. Each isolated trial targets 80 m east and ends at a terminal event or 60 s. The simulator scores arrival with its usual tolerance.

## Prediction through jibes

The [isolated pilot](../../libraries/autonomy/src/stability.rs) now uses the same clear-traffic, fresh-observation and drive permission checks in Sail and Jibe. Heading, maneuver timing and the recovery latch remain with the existing controller. The pilot forecasts changes in yaw rate from the gyro and rudder motion. It estimates the heeling moment of a turn from forward ground speed, yaw rate, installed mass and keel depth. The missing water-relative velocity and wave slope matter most during slow and reversing turns.

I used the same 60 site and mode combinations, 44 sensitivity starts, 12 short-rig trials and 12 fault schedules as before. I used the six combined starts to develop the pilot. One alternative that favored forward thrust during slow turns produced earlier tilt stops. Another that penalized wing movement more heavily lost the Memaloose finish. The first jibe pilot finished only two of ten matched development starts at Hood River Bridge against six with the earlier pilot. The high-wind traces showed large opposing targets before the previous corrections had settled.

I reduced the angular acceleration contribution to helm demand and penalized large wing and rudder deviations as the ratio of estimated aerodynamic moment per radian to restoring stiffness rises. I used the ten starts to develop this response. The final comparison reserves a third draw at each of the five settings. These five trials share a seed across conditions and cannot measure a success probability.

| Loaded Swell, compensated W1G with all additions | Earlier east (m) | Jibe pilot east (m) | Jibe pilot outcome | Enabled jibe samples with prediction |
| --- | ---: | ---: | --- | ---: |
| Hood River Bridge | 1.2 | -0.4 | Turn | 181 |
| Koberg Beach | 6.0 | 51.8 | Limit | 207 |
| Eighteenmile Island | 34.3 | 33.0 | Domain | 4 |
| Mosier | 5.2 | 6.3 | Turn | 181 |
| Memaloose Island | 41.9 | 76.9 | Finish | 6 |
| Lyle Sandbar | 6.9 | 6.8 | Domain | 0 |

The pilot issued predictions during all 579 enabled jibe samples. The six starts lasted 174.9 s in total compared with 99.5 s previously. Total displacement rose 83% from 95.5 to 174.5 m. Net energy drawn rose from 0.13 to 0.25 Wh across the six runs. The fraction of enabled samples with a rudder angle of at least 0.5 radians in magnitude rose from 231/977 to 457/1,732. The pilot spent more time stalled in turns. The firmware-head version advanced 111.0 m against 83.7 m previously, without finishing. Ideal wind with the predictive pilot and no balance finished once. Adding the balance lost that finish.

All three common wind outages before launch prevented permission. After release the two staggered wind outages stopped each pilot on stale input. The overlapping inertial gap ended in Safety twice and Stale once. Changing trim changes when the mast load clears the noise threshold. One firmware run produced a trace-only proposal. The driver checks that proposals have sufficient load and no grant, and exercises both outcomes.

### Forecast errors on the same trajectories

For each applied prediction with a full 0.6 s of future samples, I scored the maximum absolute roll at the next six 100 ms samples. The score uses the actual closed-loop trajectory. The pilot can revise its commands five times before that interval ends. The command search still uses its two adverse wind perturbations. For display the pilot blends the peak predicted at a held target with a damped rate estimate near level. It keeps the full prediction as heel or angular rates rise. The revised diagnostic and the held-target forecast can therefore be compared on identical trajectories.

I measured the fraction of the blade underwater from the simulator's weighted strips, before ventilation and fouling, 0.3 s after each forecast. These values enter the scorer only. I compared the revised estimate against the earlier flat-water projection on the same navigation estimates. The values below are mean absolute errors. Heel is in degrees and wet area in percentage points.

| Windows | Count | Held target heel | Revised heel | Flat water area | Revised area |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 1,697 | 5.99 | 4.77 | 4.89 | 5.17 |
| Jibe | 565 | 5.86 | 5.69 | 10.75 | 10.32 |
| Sail | 1,132 | 6.65 | 4.31 | 1.97 | 2.60 |
| Actual heel at least 30 degrees | 324 | 8.79 | 8.92 | 13.57 | 12.81 |
| Actual wet area below 95% | 171 | 8.74 | 8.38 | 40.63 | 40.52 |

**Large errors remain.** At Eighteenmile a prediction of 27.6 degrees preceded 71.2 degrees of heel. In 63 windows the measured blade was less than half submerged. The revised estimate predicted some exposure (below 95% wet) in 20 of those, against ten earlier. Across all windows the revised estimate also generated 117 such indications when at least 95% of the blade was wet, up from 56. These diagnostic thresholds give an error breakdown only. Overlapping windows are correlated and termination removes forecasts without a full future interval. I would measure local water level, relative flow and blade force together during turns.

## Wind and swell sensitivity

Of the 16 original wind and wave combinations, the combined pilot finished six against four previously. It kept all four earlier finishes. The two new finishes at 10 m/s following wind, combined significant height 0.25 m and 2 s incoming period were at 0 and 45 degrees to the eastbound route. At 0 degrees elapsed time was 46.5 s and peak heel 12.7 degrees. At 45 degrees they were 45.7 s and 16.1 degrees. None of these six finishes required a jibe. I cannot attribute the gains to the mode change alone. At 90 degrees the boat reached 41.3 m before failing its turn. Neither the 0.40 m nor the 0.60 m following case finished. Total east displacement in these 16 starts went from 486.1 to 624.7 m. The six additional sealed-platform starts produced no finishes.

The unreleased 720 mm installation finished none of its six combined runs. The best reached 57.9 m by the recording limit. Four others reached the tilt boundary, one stopped with a servo fault. That kit changes geometry, loading, wave response and drive inertia together.

### Matched conditions at Hood River Bridge

The table counts the 80 m arrivals in three draws per condition, with the same boat, sensor suite, launch and 60 s cutoff. The incoming period applies to the swell component. The significant height combines the local wind sea and swell. The three draws share forcing histories across conditions. Draws 37 and 41 informed the control changes. Draw 53 ran after the final command law was frozen.

| Following wind | Combined height | Incoming period | Revised finishes | Revised outcome on draw 53 |
| ---: | ---: | ---: | ---: | --- |
| 10 m/s | 0.25 m | 2 s | 1/3 | Recording ended at 73.8 m |
| 10 m/s | 0.35 m | 4 s | 0/3 | Servo |
| 13 m/s | 0.10 m | 2 s | 3/3 | Finish |
| 15 m/s | 0.10 m | 2 s | 3/3 | Finish |
| 16 m/s | 0.10 m | 2 s | 1/3 | Tilt |

Both pilots finished six of the ten development starts. On the reserved draw the earlier pilot finished three of five and the revised pilot finished two. The difference was the 10 m/s, 0.25 m case. The revised pilot reached 73.8 m by the cutoff and received no finish. Across all 15, the earlier pilot finished nine and the revised pilot finished eight. Both returned the same finish count at every other setting.

A single 16 m/s finish alongside two tilt stops at the same setting makes it a candidate for more testing. The 13 and 15 m/s results apply only to this small following sea. A crossing wave or loss of steering can change the outcome.

## Earlier matched Swell starts

I used the same site, initial conditions and seed within each comparison. A change in motion or sensor use can change later samples. The distances below sum east displacement at the end of **six** runs. They include time on the carriage and drift. They do not measure speed or distance under drive permission.

| Sensor and pilot | East sum (m) | Outcome across six sites |
| --- | ---: | --- |
| Compensated W1G | 53.5 | 6 stale |
| Ideal rig wind | 72.8 | 4 tilt, 2 turn |
| Ideal with launch support | 52.7 | 4 tilt, 1 turn, 1 stale |
| Ideal with launch and prediction | 83.3 | 5 tilt, 1 servo |
| Same with balance | 163.2 | 5 tilt, 1 finish |
| Compensated with launch and prediction | 43.5 | 5 stale, 1 tilt |
| Compensated with backup only | 50.8 | 3 tilt, 3 turn |
| Compensated with all additions | 95.5 | 5 tilt, 1 turn |
| Firmware W1G | 9.4 | 3 tilt, 3 stale |
| Firmware with all additions | 83.7 | 6 tilt |

Only the ideal head with all additions finished, at Memaloose Island. The one finish dominates the distance change when adding the balance. Firmware alone gained drive permission at three sites. With all additions it gained permission at all six. Tilt means the supervisor reported Domain, which includes excessive pitch. Stale can refer to any required input.

## What the comparisons isolate

- **Reference** supplies the apparent vector at the rig without acoustic rejection. The usual observation timing and motion correction still matter.
- **Launch support** assumes an ideal level moving carriage with a centered shaft until permission or a two-second timeout. Release forces are unknown.
- **Backup** substitutes a noisy two-axis reading for a missing or rejected primary. It has its own misses but shares motion inputs and common wind outages. It cannot detect every believable biased primary.
- **Balance** uses a delayed, noisy proxy for sail torque, assuming gravity and inertia have already been removed. The independent roll observer remains diagnostic. A real mast installation has yet to demonstrate that separation.
- **Prediction** compares nine wing and four helm requests over six 100 ms steps using two wind perturbations. Its reduced motion model approximates rudder immersion from pitch. The supervisor retains control of drive permission. Once wind expires any load-based suggestion remains in the trace only.

## Earlier forecast coverage

I replayed the six compensated, combined starts through the Fleet adapter. For each applied forecast I compared predicted peak heel with the maximum absolute roll over the next six 100 ms samples. Commands could change during that time. The 677 complete, overlapping windows gave site mean absolute errors from 2.4 to 6.8 degrees. Those averages miss two different problems.

- At the start of the last 0.6 s before stopping, **five boats were in Jibe**, a turn that moves the wind across the stern. That version changed targets only during ordinary sailing. Four of those five reached the tilt boundary and one failed to complete the turn. This timing alone cannot establish why the turn failed.
- At Lyle Sandbar the pilot was still predicting. It forecast 43.2 degrees and the hull reached 65.9 degrees. At Koberg Beach the last applied prediction before the turn was 24.0 degrees and the following 0.6 s reached 56.2 degrees.

The missing intervals motivated testing prediction during the maneuver.

## Earlier sensitivity and failure checks

Of 16 matched wind and wave pairs, four combined departures finished and zero standard departures finished. All four were following conditions at Hood River Bridge. With 0.10 m combined significant height and a 2 s incoming period the combined pilot finished at 10 and 13 m/s and hit the tilt boundary at 16 m/s. At 10 m/s it also finished with 0.10 m at 1 s and 0.25 m at 4 s. The 0.25 m, 2 s case ran to 60 s without finishing. A 0.25 m, 1 s input exceeds the wave model's steepness limit and was excluded. The final three pairs also vary site and gusts.

Six more pairs removed the lab. None finished. Another six pairs used the unreleased 720 mm storm installation with shoulders. No run finished and one combined run lasted to 60 s. The installed loading and hydrodynamics also change, so this comparison cannot identify the effect of wing area alone.

At Hood River Bridge, each of three pilots faced four fault schedules. Common wind loss at launch prevented permission. After release, an early loss stopped the pilot, a later loss produced an unapplied proposal, and a loss overlapping an inertial measurement gap ended in Safety or Stale. The driver checks permissions at 100 ms intervals. These checks complement controller tests and cannot exclude shorter transients.

I would compare predicted and measured roll, yaw and blade immersion at the first turn, then reserve fresh seeds for repeated departures and return legs. The current screen gives no probability of success, validated operating envelope or authority to launch.

## Replay

Build the Fleet study and run the following from the repository root in PowerShell 7. The [driver](stability.mjs) records each input hash, sampled peak and RMS heel, east displacement, drive permission, alternate captures, rudder saturation, predictive samples, end time, remaining and net energy, and stop reason. The [report](stability_report.mjs) checks the driver fingerprint and common solver, runtime and trial profile before rendering.

```powershell
$o = "build/analysis/jibe-replay"
$prior = "build/analysis/stability"
New-Item -ItemType Directory -Force -Path $o | Out-Null
uv run python -m tools.boat_analysis.cli prepare
uv run python -m tools.publishing.build --output "$o/publication"
foreach ($suite in "paired","screen") {
    Copy-Item "$prior/$suite.json" "$o/earlier-$suite.json"
}
foreach ($suite in "paired","screen","rig","faults","boundary") {
    node studies/steering/stability.mjs "$o/publication/fleet" $suite > "$o/$suite.json"
    if ($LASTEXITCODE -ne 0) { throw $suite }
}
node studies/steering/stability.mjs "$o/publication/fleet" boundary "$prior/candidate.wasm" > "$o/previous.json"
if ($LASTEXITCODE -ne 0) { throw "Earlier pilot failed" }
node studies/steering/stability_forecast.mjs "$o/publication/fleet" $o
if ($LASTEXITCODE -ne 0) { throw "Forecast replay failed" }
node studies/steering/stability_report.mjs $o
```

For this comparison the [driver](stability.mjs) SHA-256 prefix is `37f5ef74a7152a1b`, the [forecast replay](stability_forecast.mjs) is `cb39eb320737374b` and the revised solver is `daa57fa4fb31f25d`. I used the existing Fleet jobs (`82d2752c5569e92a`, platform `303bbea1f54651f3`) and the rebuilt WebAssembly solver. The new documentation in the model describes the same configured inputs. For all fifteen boundary pairs the report checks exact job hashes across solvers. For the earlier screen and six-site results it checks the site, configuration, seed, forcing and setup, plus the unchanged control outcomes. The replay above needs the earlier results and solver in the indicated directory. Use the corresponding names from the review bundle if working without the original build directory.

The original runs used the prepared Swell jobs and a separately built candidate solver and trial profile. SHA-256 prefixes identify the job cartridge `16c893715355facf`, sealed platform `4de4ac7985ef2d3e`, engine `c2f80ec69202b2d6`, solver `54f6f929c2eba47c` and driver `436b5d52fde5d040`. OpenSysML revision `df402e904b2d227aef4718b908adcf3630241706`. A rebuilt cartridge also packages the trial configuration. The [forecast replay](stability_forecast.mjs) normally requires exact job hashes. When comparing the original runs with the new Fleet build I also passed the original Fleet directory as a third argument. This checks the old cartridge hash and allows only the enclosing model fingerprint to differ in a comparison copy. The replay cartridge SHA-256 begins with `82d2752c5569e92a` and the forecast driver with `ef1ef8a83d2229f0`. The replay uses the complete new job and checks the solver, trial profile, time, displacement, count of active forecasts and terminal event.
