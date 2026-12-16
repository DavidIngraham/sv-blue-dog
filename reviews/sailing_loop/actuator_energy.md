# Can the boat trim less often and still sample the same places?

13 December 2026 · NR-01, trial 105 · [Screen](../../models/verification-system/actuator-energy.sysml) · [Paired evidence](actuator-control.json) · [Before the startup guard](actuator-return.json) · [First approach](actuator-first.json) · [Before the return change](actuator-energy.json)

**Keep this controller opt-in.** On 720 previously unused cases the wing and rudder averaged 0.9964 W together, down from 2.1421 W. That leaves less than 4 mW below the target. Neither controller collided in this set. Ordinary sailing met the sampling and completion goals. In traffic, three upwind runs lost locations and only 39 of 48 finished. Both policies struggled with the lower-lift, higher-drag wing model.

![Combined average drive power by route in the reserved set](actuator-energy.svg)

## Decision evidence

Each row compares predictive control with the same navigator plus energy-aware actuation. Counts include unsuccessful attempts. Full coverage means at least one motion-eligible reading in each of the six along-route cells. Lost locations counts paired runs missing any previously sampled cell, including runs that were already incomplete.

| Block | Pairs | Drives W | Upwind finishes | Full coverage | Lost locations |
|---|---:|---:|---:|---:|---:|
| Standard routes | 1,152 | 2.147 → 0.970 | 190 → 192 of 192 | 1,058 → 1,074 | 2 |
| Additional routes used in development | 384 | 2.147 → 0.996 | 60 → 63 of 64 | 347 → 355 | 0 |
| First navigation check | 480 | 2.150 → 0.974 | 77 → 80 of 80 | 438 → 447 | 1 |
| First encounter check | 240 | 2.125 → 0.958 | 37 → 44 of 48 | 237 → 238 | 0 |
| Second navigation check | 480 | 2.143 → 0.950 | 78 → 78 of 80 | 437 → 443 | 0 |
| Second encounter check | 240 | 2.132 → 0.982 | 38 → 44 of 48 | 233 → 238 | 0 |
| Reserved standard routes | 480 | 2.1472 → 0.9945 | 72 → 77 of 80 | 433 → 443 | 0 |
| Reserved traffic, 300 ms reports | 240 | 2.1339 → 0.9996 | 36 → 39 of 48 | 239 → 237 | 3 |

Only the last two rows were unused during development. Together they give 116 of 128 upwind finishes (90.6%) against 108 (84.4%). Full coverage improved from 672 to 680 runs. Eligible readings went from 30,962 to 30,951. This artificial mix can hide lost locations and poor returns through traffic. I would not use the pooled result to accept the controller.

### Ordinary sailing

For context the [earlier timed-trim controller](upwind.md) used 2.136 W across the original 1,152 routes. It finished 189 of 192 upwind legs and covered every cell in 1,066 runs, with 46,219 eligible readings. Energy-aware predictive control finished 192 upwind legs and covered all cells in 1,074 runs, with 46,068 eligible readings. It lost locations in 12 pairs against this older reference. The route and seed order match `loaded/pairs/upwind-1.45.json` through row 1,151. This comparison changes both navigation and actuation.

On the reserved 480 runs the wing averaged 0.505 W and the rudder 0.489 W. Wing motion fell from 90.2% to 32.4% of elapsed time. Equipment demand fell from 29.34 to 28.19 W and battery draw from 32.62 to 31.35 W. Peak equipment demand barely changed at 39.1 versus 38.9 W. Rough water still required 2.451 W for the drives. Mean cross-track root-mean-square error fell from 2.42 to 2.36 m. The smallest battery margin above reserve was 1,386 Wh, over short runs from a nearly full bank.

Eligibility rose from 19,276 of 22,143 attempts to 19,368 of 22,009. On upwind legs alone the trials ended 6.8 s sooner on average. They yielded 8,563 eligible readings instead of 8,624. The fraction eligible rose from 86.4% to 88.2%. The mean longest gap up to the end of each upwind attempt fell from 10.58 to 10.03 s. The fixed-horizon metric includes time after early arrival. On that measure the gap rose from 114.2 to 119.8 s. A short passage cannot establish a useful revisit schedule or the quality of sampled water.

In the earlier navigation blocks the lost locations came from downwind jobs 204 and 205 of `navigation` and 276 of `check`. All three finished at exactly 50 s, losing the last two-second sampling opportunity. The next controller should explicitly account for time to the next reading while approaching the final cell. Counting a sample after control has ended would change the eligibility rule.

### Encounters and faults

The reserved encounters include 48 each of crossing traffic, a vessel overtaking Blue Dog, head-on traffic, drifting debris and an upwind intercept. Neither controller collided. Both logged the same 27 near misses under 5 m, including 26 during overtaking and one head-on. Minimum clearance went from 2.70 to 2.67 m. All 24 nominal upwind intercepts finished with each policy. With the adverse wing coefficients, finishes improved from 12 to 15 of 24. One turn failed and eight attempts ran out of time. Jobs 7 and 21 missed the last cell. Job 17 requested retrieval and sampled only the first. Replay these zero-based indices from `passing-economy-batch.json` and `passing-predictive-batch.json`.

The low-visibility study with 500 ms delivery reverts to predictive commands. For example, the 48 development intercepts still consume 2.156 W and finish 42 times. With no detections the same 18 blind upwind controls still collide. A 500 ms fallback cannot compensate for undetected traffic. On the separate 64 deliberate fault jobs, all 48 requests for retrieval from lost GNSS, lost scans and interacting failures were preserved. Of 16 simulated wing jams on a reach, five requested retrieval and eleven still finished. The reference finished all 16. The actuator watchdog can miss a jam if the requested change stays small. Across the fault block five runs lost previously sampled cells. Continuing on a jammed wing gives no assurance of control. I would bench-test motor current, holding load and encoder progress under small commands before crediting any energy saving.

## How the controller spends energy

The [shared controller](../../packages/sailing/src/lib.rs) first computes its normal heading, wing angle and rudder angle from delivered measurements. The [energy stage](../../packages/sailing/src/energy.rs) changes position setpoints. It has no access to the simulated contact list, actuator loads, wave phases or battery meter. The wing keeps its symmetric section, midchord shaft and timed exchange of leading edges.

- During steady sailing I smooth the position requests. A change smaller than 0.033 rad on the wing or 0.046 rad on the helm can wait. I allow 1.2 s between small moves and release the hold at 0.10 rad of filtered error. Larger steps or tracking errors bypass shaping on that axis.
- A brief command leads each small move, then holds the predicted position. For a 100 ms command interval and an assumed first-order servo with time constant τ, the lead factor is 1 / (1 − exp(−0.1 / τ)). The two factors are 2.35 and 1.77 for nominal 180 and 120 ms time constants. The lead is limited to 0.15 rad relative to the target and clipped at the physical stops. The original position controller still determines how fast the shaft actually moves. Jitter or loaded dynamics can make the predicted settling position wrong.
- Tacks and jibes bypass the dwell. They retain full travel, reject small repeated commands and use a separate tack steering gain. With sustained high helm and little yaw on the old tack I temporarily ease the wing to help release the bow. The 18 s turn timeout stays in force. On a run I reduce the rudder response to yaw rate. On the last few metres of a fast approach I ease the wing to leave more opportunity for the scheduled final reading. The sampling clock, six cells and finish tests remain unchanged.
- The stage requires a regular 100 ms schedule and at least 0.85 rad/s of configured loaded travel. A sharp change in estimated heave restores normal tracking. The first height after a gap establishes a reference. I keep normal tracking during initial acquisition for 40 ticks, one 3.5 s track lifetime plus a scan. A disturbance requires 323 quiet ticks, or 80 in the return setting where turning itself can excite heave. Avoidance and boundary commands bypass shaping. Disabled outputs clear it. If delivery takes a full 500 ms scan period or the latest capture is at least 1 s old, the controller returns immediately to predictive control. A stale stream still triggers the independent safety guard.
- After at least 40 consecutive avoidance commands with a currently corroborated track the controller keeps a return setting until the stage clears. A single report can trigger avoidance. A track needs observations from at least two distinct scans to qualify for the trim change. The setting applies during ordinary close-hauled sailing. It changes nominal steady wing incidence from 0.110 to 0.130 rad, just under the 8° upper bound of the section study. Measured incidence can still leave that range. I let small rudder requests accumulate to 0.065 rad to reduce travel as the boat regains steering speed. Any new avoidance command still takes priority.

## What the comparison tests

The [model objective](../../models/verification-system/actuator-energy.sysml) uses an upper limit of 1 W and the [upwind completion goal](../../models/configurations/upwind.sysml). I divide total wing plus rudder bus Wh by the sum of elapsed hours, including unfinished runs. Of 480 reserved navigation attempts, 105 individually exceeded 1 W, including four upwind runs. Grouping the same runs by weather seed gives 0.930 to 1.279 W. Five of 20 seeds exceeded 1 W. The traffic set ranged from 0.913 to 1.091 W with five of 12 seeds above 1 W. These are ranges of simulated draws, with no allowance for bias in the electrical model. I keep traffic challenges and deliberate failures separate from routine navigation. The [meter](../../packages/sailing/src/river/power.rs) still charges 0.10 W per driver, 1 W per moving motor at or above 0.01 rad/s, work against load at 32% transmission efficiency, and the original holding and jam allowances. A fixed 10 W payload allowance applies while sailing is enabled. None of these runs uses solar.

In an earlier trial of the energy stage, two completely blind approaches that had only 0.10 and 0.18 m of clearance made contact. The lower-power approach changed the trajectory before the boat received any evidence of an obstacle. I retained full reference control for late reports. A blind sensor can still send punctual empty reports. Neither policy can infer safe water from that alone.

Across all 6,416 pairs in the 14 blocks the final controller added no contact, near miss or exclusion entry. The blocks include development cases, repeated scenarios and deliberately blinded sensors. They cannot be treated as independent trials of field safety. For all 14 blocks, including the negative controls, see the per-scenario hazard counts and indices in [the results](actuator-control.json).

I used the original 1,152 routes, 384 extra navigation attempts and a first check of 480 navigation and 240 traffic cases for development. Before the return change, four upwind traffic pairs lost locations and only 37 of 48 finished. Two ran out of time and two requested retrieval after a failed turn. The first height estimate also triggered a false rough-water response on some launches, costing up to 30 s of extra tracking. The [earlier results](actuator-energy.json) retain these cases. Compare jobs 5, 7, 27 and 37 in the two `timely-economy-batch.json` runs, numbered from zero.

Further checks exposed two distinct risks. In navigation job 341 of the 384 extra cases, false alerts enabled stronger trim before a tack timed out. In head-on job 177 of the [second encounter set](actuator-return.json), energy-aware control first changed steering at 2.5 s. The first report came at 3.8 s. At closest approach the gap had fallen from 5.037 to 4.984 m. I reinstated full tracking during acquisition and required corroboration for persistent return trim. The alert logic and the 5 m near-miss threshold stayed fixed. With the guard, job 341 finished with all six cells, and job 177 matched the reference at 5.037 m.

For the final independent test I reserved another 20 weather seeds. Each has six routes, mirrored lateral conditions and two wing coefficient sets. A further 12 seeds exercise crossings, overtaking, head-on traffic, drifting debris and upwind intercepts with regular delivery. The [predictive study](predictive.md) supplies the other paired encounter blocks. The comparisons use [trial 105](predictive-selection.json), 1.45 rad/s loaded speed and 10 ms physics steps. Different runs sharing the same weather seed are correlated.


## Numerical checks and limits

Repeating 24 cases serially reproduced every deterministic metric. Reducing the physics step from 10 to 5 ms preserved all terminal states and cell identities and introduced no new hazard. Seven eligible counts changed. The largest difference in battery use was 0.0915 Wh on an upwind run that lasted 10.3 s longer. For the upwind time gaps above I take the largest successive difference in `[0, *samples_ms, time_ms]` for each job in `ordinary-*-results.json` and average over upwind attempts.

I also ran the command below with `--solar`, first natively and then in offline Chrome. Both completed four tacks, exchanged the leading edge four times, sampled all six cells and cleared the route without a near miss. Native execution took 160.9 simulated seconds with 75 eligible readings, 0.823 W for the drives and 1.283 Wh from the battery. The browser took 160.2 s with 76, 0.831 W and 1.278 Wh. Mode selections first differed at 98.8 s. Solar output in the native run was 0.100 Wh compared with 0.161 Wh before shadow. This separate check earns no credit toward the power target. Use one runtime for paired results. For an exact playback, replay the saved native trace instead of resimulating its job on another platform.

Only 74.8% of the logged aerodynamic samples on reserved navigation routes were inside the section model's support limits, versus 78.8% with predictive control. On the reserved upwind intercepts this fraction fell from 88.1% to 71.1%. The improved completion depends on uncertain wing loads. The downwind case relies heavily on the separated-flow approximation. Current draw, shaft response and those loads remain assumptions. I would measure step response, running current, friction, holding current and torque at several battery voltages and temperatures. Fit those parameters before replaying separate logs of tacks, jibes, traffic avoidance and jams. Compare measured Wh and peak current by mode. Keep the 0.35 W long-duration sizing input separate pending a full duty-cycle study.

## Reproduction

```sh
uv run python -m tools.boat_analysis.cli prepare
uv run python -m reviews.sailing_loop.actuator_energy --workers 14
uv run python -m reviews.sailing_loop.actuator_chart build/analysis/sailing-loop/energy-control/summary.json
uv run python -m tools.boat_analysis.cli sail beat --policy economy --drive-rate 1.45 --held-out --step-ms 10 --solar --browser
```

The [driver](actuator_energy.py) takes an unused output directory with `--out` and emits paired inputs, results, per-case indices and a summary. A normal rerun builds both policies from the same tree. For this review I reused the earlier predictive rows only after checking their file digests and matching the complete ordered inputs, configuration and scheduler. I ran both policies from the final release runner on the two independent blocks. The [record](actuator-control.json) includes the runtime revision, source fingerprints, settings and job-level regression indices. The [chart](actuator_chart.py) uses the independent navigation results.

The bench images linked with 51,712 bytes of text for `board,predictive` and 51,744 for `board,economy`, both with zero initialized data and 2,136 bytes of BSS. Both include the shared control code. The difference between those images does not isolate the cost of the filter. Stack headroom, current draw, wear and the 100 ms deadline need hardware measurements. The default firmware configuration is unchanged.
