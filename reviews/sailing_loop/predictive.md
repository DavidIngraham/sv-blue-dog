# Will the boat rejoin its sampling strip after a pass?

13 December 2026 · [Study objective](../../models/verification-system/predictive-passing.sysml) · [NR-01 trial 105](predictive-selection.json) · [Paired results](predictive-results.json) · [Driver](predictive.py)

**The candidate remains experimental.** I would test the stern sensor and the adverse upwind turns before using this controller on a river. In the development intercept the boat went from 3 to 42 finishes in 48 attempts. It sampled all six cells in all 48, including the six timeouts. That is 87.5% completion, below the 90% target.

![Paired upwind and overtaking tracks with eligible readings and closest approaches](predictive-return.svg)

In [two traced examples](predictive-return.json), the first alert and the first avoidance command shared a control tick. Upwind, the fixed turn led to a retrieval request. The candidate passed with 6.30 m between modeled envelopes, took its first eligible reading under resumed guidance at 22 s and finished at 206.9 s. A boat approaching from astern went undetected until 8 s. Reference steering made contact at 12.01 s. The candidate cleared it by only 1.42 m, resumed eligible sampling by 16 s and reached the finish at 67.9 s. That narrow escape counts as a near miss.

## How does the turn depend on the return?

The [shared Rust policy](../../packages/sailing/src/predictive.rs) begins with the same closest-approach alert as the [timed trim reference](upwind.md). I borrowed the idea of comparing bounded course sequences from [Eriksen and colleagues](https://onlinelibrary.wiley.com/doi/10.1002/rob.21900). The motion approximation, thresholds, costs and four heading choices below are my hypotheses for this short eastbound reach. This implementation has no throttle authority or general navigation-rule classifier.

* On each new scan the controller advances measured relative displacement by relative velocity times transport age, then adds estimated boat position. Adding estimated ground velocity gives an approximate contact velocity. Own velocity can have changed since capture. At most two tracks persist. A greedy one-to-one match gates on distance plus one second of velocity discrepancy below 5 m. A match weights the previous position by 0.52 and previous velocity by 0.78. An isolated track expires after 3.5 s without another report, extended to 8.5 s for a fast eastbound report or a confirmed track. Repeated control ticks cannot confirm a track.
* The alert tests a closing center distance below 8 m over 28 s, also responding inside 5 m. The search considers four headings for 6, 12 or 18 s followed by a course back toward the route. Approaching from astern favors turning away from the observed side. A crossing favors passing behind. Upwind it can bear away to 2.42 rad from the estimated wind or point close to it. A slower observed contact also permits a reach at 1.22 rad.
* For each simulated second, velocity moves 38% of the way to a heading-dependent estimate. Close-hauled east and signed north components are 0.30 and ±0.78 m/s. Otherwise use a 1 m/s heading vector plus a westward 0.12 m/s approximation. The predictor minimizes center distance **within** each second along straight segments. A trial leaving the lateral limit receives a penalty. The cost is the shortfall below 9 m plus 0.6 per heading rank and 0.02 per outward second. The six-degree-of-freedom simulator independently scores the resulting commands and swept hull clearance.
* The controller keeps the selected side and checks the immediate return on each scan. After at least one second it can release at 8.5 m predicted center separation, or above 5 m with all tracks receding and no alert. A faster vessel sweeping the stern delays convergence. These are center distances in the predictor. The scorer measures clearance **between envelopes**. After an avoidance turn, the [upwind law](../../packages/sailing/src/guidance.rs) adds up to 0.10 rad to its 0.77 rad pointing angle as speed rises above 0.45 m/s. Pointing higher again at low speed helps the boat regain the route. Steady wing incidence remains 0.115 rad. A development trial at 0.16 rad finished all 48 intercepts but relied heavily on the aerodynamic approximation outside the supported range. I rejected that setting.
* A distant second report can affect route clearance immediately. To reverse a committed pass through established traffic, both contacts must be corroborated or the unconfirmed one must be close (under 8 m) or urgent (predicted conflict within 2 s). In the first 16-seed extension a spurious second return at 5 s caused a head-on collision and a crossing near miss on the same seed. With this guard the cases cleared by 7.43 and 7.81 m and covered all cells. I count that block as development evidence and use another seed block for confirmation.

The [supervisor](../../packages/sailing/src/lib.rs) retains the independent 60 s boundary forecast, stale-scan, reserve, actuator and deadline checks. No camera labels, contact classes, radii, future positions or truth velocities enter control. Safety and tracking remain open against S-001, S-002 and S-101 through S-107. The simulated scan can carry two reports, but each physical scene here contains at most one moving target. A track timeout cannot establish real-world clearance.

## Matched trials

All jobs use the reversible midchord installation at 1.45 rad/s, 10 ms plant steps and the existing component power model with solar disabled. Every seed is paired across mirrors and two aerodynamic sets. The four results sharing a seed are correlated. The delayed intercept adds swell, visibility factor 0.65 and 500 ms latency. The same [probabilistic sensor](../../packages/sailing/src/river/sensors.rs) includes misses, noise and false positives. The [first traffic experiment](avoidance_challenge.md) describes the other geometries. The 864 development jobs include 48 blind upwind controls and 48 blind crossings.

A finish requires the controller to reach its 3 m estimate threshold and truth to be within 4 m. The deadline is 360 s upwind and 150 s in the overtaking and crossing cases. Retrieval includes up to 15 s of subsequent drift. A near miss is positive swept envelope clearance below 5 m. Contacts have nonpositive clearance. Eligible observations require enabled control, a dry deck, position inside the 55 m by 24 m strip and motion within the configured limits. Each of six along-route cells needs at least one eligible observation. Eligibility gives no credit for water-quality validation. The gap metric includes the unused end of the planned horizon even after an early finish.

The table counts the same upwind intercept geometry in each block. All candidate finishes also covered every cell. No paired loss of a cell occurred in these intercepts.

| Weather block | Fixed-turn finishes | Predictive finishes | Predictive full strip | Predictive finishes with adverse wing coefficients |
|---|---:|---:|---:|---:|
| Development, 12 seeds | 3/48 | 42/48 | 48/48 | 18/24 |
| Retained comparison, 8 seeds | 1/32 | 24/32 | 29/32 | 8/16 |
| Extension, 16 seeds | 6/64 | 52/64 | 59/64 | 20/32 |
| Independent confirmation, 12 seeds | 1/48 | 37/48 | 42/48 | 13/24 |

The last block uses new draws after the second-report guard was fixed. Its 11 upwind timeouts all used the adverse wing coefficients. All 24 nominal runs finished. The candidate made 5,272 eligible observations in 6,768 attempts. Mean longest gap fell from 327 to 92 s and mean root-mean-square lateral error from 12.71 to 8.07 m. The reference requested retrieval 46 times, the candidate zero. The longer missions consumed more battery energy, 2.55 Wh per attempt versus 0.46 Wh, leaving at least 1,385 Wh above reserve on this short run. The closest predictive intercept left 6.15 m. I would measure drive through a tack and time to regain forward speed before increasing the wing rate or relaxing the route objective.

| Overtaking block | Reference contacts | Predictive contacts | Near misses, reference → predictive | Minimum predictive clearance | Predictive full strip |
|---|---:|---:|---:|---:|---:|
| Development | 0/48 | 0/48 | 44 → 35 | 3.48 m | 48/48 |
| Retained | 3/32 | 0/32 | 26 → 20 | 1.42 m | 32/32 |
| Extension | 1/64 | 0/64 | 60 → 35 | 2.67 m | 64/64 |
| Confirmation | 2/48 | 0/48 | 37 → 27 | 2.86 m | 46/48 |

Across these blocks the candidate finished all 192 overtaking runs. **Six contacts became near misses.** The per-type comparison flags these as new near events because the two categories are exclusive. The two confirmation runs that lost a previously sampled location both missed the short final cell from 50 to 55 m. The controller can reach its finish threshold before another two-second sampling opportunity. The last block also completed all 48 head-on and all 48 crossing runs with every cell and at least 5 m clearance.

## What still fails?

* Across the separate 1,152 ordinary navigation runs, the candidate finished 1,150 against 1,137. It finished 190/192 ordinary upwind runs and sampled every cell in all 192. All 192 ordinary crossings finished with every cell. Mean root-mean-square lateral error fell from 2.73 to 2.40 m.
* Full-strip coverage across those six route types fell from 1,066 to 1,058, even though finishes with all cells rose from 1,051 to 1,056. Eligible observations fell from 46,219 to 45,776. Fifteen voyages lost a previously sampled cell, ten in rough water, four in jibes and one on departure from rest. All had false reports and no physical traffic. The mean longest gap rose from 95.44 to 96.29 s. Other paired losses included one late intercept, three shifted debris cases and one no-actor control. **The overall coverage objective remains open.**
* Both policies collided in 18 of 48 deliberately blind upwind runs. All 144 scan-loss runs and 144 combined-fault runs across the first three traffic blocks requested retrieval under predictive control. Drift after that request could still bring a contact within 5 m. No field success probability follows from these synthetic outcomes.

## Reproduction and verification

Run from the Blue Dog root after model preparation. The [selection](predictive-selection.json) identifies the physical installation and source fingerprints. The paired driver accepts an empty output path. Use a new directory if the named one already holds a study.

```sh
uv run python -m reviews.sailing_loop.predictive --selection reviews/sailing_loop/predictive-selection.json --out build/analysis/sailing-loop/passing-review
uv run python -m reviews.sailing_loop.predictive --selection reviews/sailing_loop/predictive-selection.json --check
uv run python -m reviews.sailing_loop.predictive_return
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/passing-review/retained/predictive-batch.json --job-index 131 --browser
```

The [first pass](predictive-first.json) and [revised record](predictive-results.json) preserve different runner hashes. For the recorded run I read the frozen original job sets with their byte checks and reused reference rows after comparing every job and configuration. The confirmation runs used the revised binary for both policies. The check against the live model reproduced every paired input and verified the result file hashes. The commands above regenerate both sides directly. The `fresh` extension starts at 2³⁷ + 630513, the `confirmation` block at 2³⁷ + 916331. Each folder includes ordered inputs, index, native results and timing. The [return plot driver](predictive_return.py) checks traced metrics against the recorded rows before plotting. The [Rust tests](../../packages/sailing/tests/predictive.rs) exercise missed observations, mirrored approach, stale transport and independent vetoes. The [integration test](../../tests/tooling/runtime/test_upwind.py) replays the second-report cases and the three retained overtaking contacts.

Twelve selected replays on one worker reproduced all deterministic metrics. Reducing the step from 10 to 5 ms preserved terminal states, cell identities, retrievals, contacts and near-miss flags. Eligible counts changed in two, maximum absolute energy change 0.0154 Wh. In the offline browser, retained case 131 matched the native mission outcome, eligibility, clearance flags and edge exchanges across a 680-frame export. The largest recorded host control tick across the predictive batches was 23.4 ms, including operating-system scheduling. The 100 ms deadline needs separate measurement on the target, including sensor traffic and other tasks. The [STM32 bench build](../../packages/sailing/README.md#predictive-passing-and-return) changes no deployment or startup authority.
