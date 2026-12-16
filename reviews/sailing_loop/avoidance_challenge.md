# Why do upwind traffic encounters end in retrieval?

**13 December 2026 · Virtual evidence** · [Frozen metrics and event samples](avoidance_challenge.json) · [Scenario driver](avoidance_challenge.py) · [Wing and control configuration](upwind.md)

In the 1.45 rad/s reference, the boat reacts to traffic promptly but often commits to a passing course that conflicts with its predicted operating boundary. A [host experiment](#passing-heading-experiment) kept more room to resume sampling and avoided four contacts with drifting debris. Overtaking and head-on encounters remain unresolved.

## Separate sensing, steering and available water

The reference [upwind study](upwind-pairs.json) supplied 48 upwind intercepts and 48 crossing runs. All 96 original metric records reproduced exactly. I kept the same twelve weather seeds (137439042703 through 137439042714), two sides and two aerodynamic assumptions for each family below. These are matched draws. Their frequencies carry no estimate of real encounter rates.

* All 48 upwind intercepts issued an avoidance command at the control grant that received the first nonempty scan, 0.5–2.5 s after launch. These are **first reports** including potential false observations. Their timing does not establish the response to every qualifying hazard.
* The initial commanded headings had absolute angles of 1.65–1.98 rad from the eastbound route. [Avoidance](../../packages/sailing/src/guidance.rs) added a fixed turn to the current heading. The [controller](../../packages/sailing/src/lib.rs) held that course for at least 11.5 s at the 500 ms scan delay.
* In all 38 boundary aborts the estimated cross-track position was still only 5.62–11.76 m from the route at the request. The estimated lateral speed reached 1.12–1.29 m/s. Projecting the current lateral velocity for 60 s put the boat 78.00–84.59 m off course, beyond the 78 m guard. All commanded headings pointed farther outward. The guard revoked authority at 5.6–11.7 s. The corresponding estimated roll and pitch magnitudes were below 0.05 rad.
* Job 0 shows the mechanism. The first report arrives at 2.0 s. The controller orders 1.74 rad. At 8.7 s the estimate is 8.25 m across the route with 1.16 m/s lateral velocity. The forecast reaches 78.07 m, triggering retrieval.
* With the actor removed, 47 of 48 finished despite 22 runs with false reports that triggered avoidance. Keeping the actor and suppressing its detections gave 18 collisions and 30 near misses. Blind controls retain healthy scan delivery, false positives, all physical geometry and the same noise. No blind upwind run entered avoidance in its first 15 s.

## What improved and what broke?

All cells means at least one eligible sample in each of six route cells, including incomplete voyages. A finish can still include a near pass. Gap is mean longest time without an eligible reading over the entire scheduled window including any unused tail. Each table row covers 48 runs. Near means positive swept hull clearance below the provisional 5 m reporting threshold. Contact includes zero clearance. A request is a team retrieval request.

| Upwind trial | Finish | Requests | All cells | Gap, s | Near | Contact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original intercept | 3 | 38 | 7 | 293 | 0 | 0 |
| No actor | 47 | 1 | 47 | 124 | 0 | 0 |
| Blind | 30 | 0 | 30 | 183 | 30 | 18 |
| Visibility 0.96 instead of 0.65 | 3 | 38 | 7 | 293 | 0 | 0 |
| Report delay 300 ms instead of 500 ms | 4 | 39 | 8 | 299 | 0 | 0 |
| Remove 0.12 m swell | 4 | 39 | 7 | 298 | 0 | 0 |
| All three changes | 4 | 40 | 8 | 305 | 0 | 0 |
| Lose scan delivery at 2 s | 0 | 48 | 0 | 358 | 1 | 0 |
| Lose GNSS and jam wing at 2 s | 0 | 48 | 0 | 357 | 0 | 0 |
| Actor starts 12 m farther across | 3 | 40 | 7 | 294 | 0 | 0 |
| Kayak class and smaller radius | 3 | 40 | 7 | 294 | 0 | 0 |

The three weather and sensor changes together yielded just one more finish. The remaining 47 comprised 39 boundary requests, one failed turn and seven timeouts. Removing swell changes both wave excitation and [detection probability](../../packages/sailing/src/river/sensors.rs). In the combined GNSS and actuator fault 19 runs latched a tracking fault first and 29 latched stale navigation first. In the scan-loss control all 48 revoked authority. Job 431 illustrates the residual risk. There was no nonempty report, retrieval was requested at 3.1 s and the drifting vessel came within 3.38 m at 15.8 s. The simulation follows a request for at most 15 s. It cannot establish subsequent recovery.

| Across-wind trial | Finish | Requests | All cells | Gap, s | Near | Contact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original crossing | 48 | 0 | 48 | 85 | 0 | 0 |
| Blind crossing | 47 | 0 | 48 | 91 | 48 | 0 |
| Head-on | 48 | 0 | 46 | 80 | 16 | 0 |
| Other boat overtakes | 48 | 0 | 48 | 83 | 44 | 0 |
| Drifting debris | 44 | 0 | 44 | 81 | 0 | 4 |
| Oblique crossing | 48 | 0 | 46 | 82 | 0 | 0 |
| Departing boat | 47 | 0 | 48 | 91 | 0 | 0 |

The closest head-on pass left 3.77 m. During overtaking the minimum fell to 0.14 m. These geometries need a check that avoidance increases separation, including when the other vessel approaches from astern. Jobs 762, 763, 766 and 767 all hit drifting debris after an initial avoidance turn, a return to sailing at 14.1–15.1 s and a second avoidance heading on the opposite side at 17–18 s. All contacts occurred in avoidance mode at 27.45–30.12 s. The most recent nonempty scan preceded contact by 0.12–1.8 s. Check predicted separation along the rejoining trajectory before releasing the first maneuver.

## Passing heading experiment

The [opt-in proposal](../../packages/sailing/src/guidance.rs) changes the initial course only after the common closest-approach assessment reports a threat. It applies to a single observation with the upwind controller on the eastbound study route. The [supervisor](../../packages/sailing/src/lib.rs) retains the avoidance hold, projected boundary, retrieval and actuator guards. It uses estimated motion and the received scan. The controller receives no class, identity, true location or predicted path from the simulator.

* On an upwind leg already turning away from the wind, continue to a broad reach at 2.42 rad off the estimated wind if the proposed turn would end closer to the wind. This keeps the turn direction and trades forward progress for less sustained lateral speed. The experiment limits this change to initial wind angles above 0.45 rad on the side of the turn.
* On a reach within 0.55 rad of the route direction, propagate the reported contact through observation delay. If it is ahead, moving below 0.45 m/s over ground and more than 4.5 m to one side, steer 0.35 rad away from that side of the route. This reduces the tendency to steer back toward a slow obstruction after a course correction. It does not provide persistent identity or encounter tracking.

The [paired comparison](passing-trial.json) used the same 864 jobs as the reference. These are development cases used to choose the proposal. The results need independent encounter geometries and seeds.

| Outcome | Earlier control | Experimental |
|---|---:|---:|
| Upwind intercept finishes | 3 / 48 | 25 / 48 |
| Upwind intercepts sampling all cells | 7 / 48 | 36 / 48 |
| Upwind minimum clearance | 5.41 m | 8.32 m |
| Upwind retrieval requests | 38 | 1 |
| Upwind mean longest gap | 293 s | 112 s |
| Ordinary crossings finished | 48 / 48 | 48 / 48 |
| Drifting debris contacts | 4 | 0 |
| Head-on near misses | 16 | 16 |
| Overtaking near misses | 44 | 44 |

The experiment clears the drifting debris by at least 5.68 m. It adds no paired collision, near miss or exclusion event in these cases. Both fault groups retain 48 retrieval requests each. With detection disabled the upwind control still has 18 collisions. Of the 23 unfinished upwind intercepts, 22 time out and one triggers the boundary guard. All three earlier finishes fail under the proposal, and three runs lose a previously sampled location. Without an actor, finishes fall from 47 to 46. No deployment change is justified. A broader turn alone gave 26 upwind finishes but left the debris collisions. I rejected a more aggressive head-on turn after it introduced a collision.

I would next evaluate the closest approach through the entire turn and the return to the sampling strip, and keep a passing decision across short gaps in observations. The [existing assessment cadence and response obligations](../../models/vehicle/requirements/safety.sysml) still apply. This trial supplies virtual evidence for the [loop check](../../models/verification-system/sailing-loop.sysml). No alteration to the operational envelope or permission to sail in poor visibility follows.

## Fresh weather and shifted tracks

I froze both binaries, then ran a [second comparison](avoidance_holdout.py) with [retained results](avoidance_holdout.json). Each of ten cases combines eight new seeds, two directions and two aerodynamic assumptions. These are new phase and sensor draws within the same weather family. I also moved the approaching boat from 24 m to 21 m off the route and, in a separate case, moved the debris 2 m farther along the route.

* Upwind, the experiment finished 14 of 32 times versus one, with 19 complete sampling strips versus three. Sixteen experimental runs timed out and two requested retrieval. Four lost a previously sampled location. Minimum clearance rose above 5 m in all 32, but bringing the intercept closer produced one near miss.
* Both controllers finished all 32 ordinary crossing runs and retained every cell. The experimental course avoided both collisions and all three near misses with the shifted debris. One previously sampled location was lost in one run.
* Both controllers collided three times in 32 overtaking cases, with 26 near misses each. Both had 13 near misses head-on. Each retained all 32 retrieval requests in each fault group. The experiment added no paired hazard across the 320 jobs. Safe passage is unresolved even when the boat requests retrieval.

## Reproduction

Use the original [loaded study and paired audit](upwind.md#power-and-reproducibility) under `build/analysis/sailing-loop/loaded` and its release executable. The [driver](avoidance_challenge.py) checks the archived batch, results and baseline binary fingerprints. Run it once with the original executable. The optional candidate uses the same jobs under a different executable path. Use a fresh tag for each experiment. Run from the project root.

```sh
uv run python -m reviews.sailing_loop.avoidance_challenge
uv run python -m reviews.sailing_loop.avoidance_challenge --binary build/analysis/sailing-loop/reach-trial/target/release/river --tag passing
uv run python -m reviews.sailing_loop.avoidance_holdout
uv run python -m reviews.sailing_loop.compare_trials
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/avoidance-challenge/baseline/batch.json --job-index 762 --browser
```

Before running the second command, build from `packages/sailing` in Linux or WSL with `cargo build --locked --release --bin river --features encounter-trial --target-dir ../../build/analysis/sailing-loop/reach-trial/target`. The trial is host-only. The default native runner, browser and board retain their existing policy. The standard native rebuild matched the archived binary hash exactly. The [offline comparison](compare_trials.py) writes `build/analysis/sailing-loop/avoidance-challenge/compare.html`. It checks the full metrics for the displayed runs before extracting the first 35 seconds of motion.

Each tag under `build/analysis/sailing-loop/avoidance-challenge` gets a batch, exact scenario index, raw results and summary. The browser command above shows the original steering. Indices 0–95 preserve original order. The remaining groups start at 96 and advance by 48 in table order, skipping the two original rows. Actor position, radius, class and velocity belong to the simulator. The only contact data passed to the controller are the existing timestamped [scan fields](../../models/verification-system/sailing-loop.sysml). The experimental actor geometries and timings are declared in `variants` in metres and seconds. Each is an illustrative constant ground velocity, with one physical target.

For the events in the [record](avoidance_challenge.json), replay the original intercept jobs with tracing and a 12 s output horizon. Verify first avoidance and retrieval timestamps against full jobs. Read the first received channel 4 packet with positive count, the first Avoid command and the estimate at the first Retrieve command. For the separate example events keep the full horizon, verify all metrics, record mode transitions and the frame of least horizontal separation. The Rust scorer uses continuous swept segments for reported clearance, so a 100 ms frame time is only approximate. The summary retains eligible counts, gaps, energy, reserve, cross-track error and worst clearances. A new hazard is flagged per matched job and type. A lost request on a fault needs separate review from a safely completed nominal mission.

These cases exercise the [S-001 and S-002](../../models/vehicle/requirements/mission.sysml) traffic and boundary responsibilities and [S-101 through S-107](../../models/vehicle/requirements/safety.sysml) observation and response objectives. They do not qualify them. Reviewed class margins, recorded day and night encounters, AIS, multi-actor behavior, surveyed polygons and measurements of post-abort drift are still needed. Keep the 60 s prediction, independent fault responses and prohibition on privileged contact data throughout controller experiments.
