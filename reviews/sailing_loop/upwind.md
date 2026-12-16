# How fast does the reversible wing need to turn?

**13 December 2026 · NR-01 virtual experiment** · [Configuration](../../models/configurations/upwind.sysml) · [Verification objective](../../models/verification-system/upwind.sysml) · [Trial 105](upwind-selection.json) · [Rate study](upwind-study.json) · [Fresh draws](upwind-followup.json)

I would bench-test **1.45 rad/s at the wing shaft under load** (83.1°/s) if every previously sampled location matters. I would also test **0.60 rad/s** (34.4°/s) as a slower option. The first tested speed to meet the aggregate screen was 0.55 rad/s. At 0.60 every route type retained at least the reference count of runs covering every cell. Checking individual locations in each matched run is stricter. All tested speeds struggled with a separate low-visibility upwind intercept. No rate here qualifies the boat for traffic or establishes an installed motor specification.

![First tack at three speeds](upwind-turn.svg)

## Why a slow but working drive fails

In the paired example (seed 4294973817), the wing starts near +1 rad. At 16.0 s the 0.25 rad/s case calls for −1.12 rad but the shaft is still at +0.87. A 1.7 rad exchange alone takes at least 6.8 s at this rate, compared with 2.83 s at 0.60 and 1.17 s at 1.45. The bow swings from about +0.5 to −1.1 rad in two seconds. At 17 s the slow wing produces about 12 N of **backward** force in the separated-flow approximation. That magnitude is uncertain. The important result is the timing of the force reversal.

The two slower cases briefly have reverse flow at the hull. Rudder authority changes with local water flow. At 18 s the 0.60 rad/s shaft has reached −0.53 rad and the wing generates forward force. The slow shaft is at +0.41 rad and the boat keeps turning. By 20 s the slow hull points 157° clockwise from east. A heading crossing alone can count a turn while the boat is still spinning. The revised controller requests retrieval at 32.2 s after exceeding the 18 s maneuver limit. The 0.60 case completes five tacks, reaches the goal in 181.1 s and samples all six cells. At 1.45 the shaft crosses neutral by 16.5 s, the boat retains forward speed through this turn and finishes in 175.7 s with all six cells. The example includes the optional deck panels.

The [shared controller](../../packages/sailing/src/lib.rs) uses the [timed crescent law](../../packages/sailing/src/guidance.rs) on upwind legs, with wind from within 1.15 rad of the route direction. It points 0.77 rad off estimated wind, allows 0.8 m for lateral carry and avoids repeated changes of tack close to the endpoint. It predicts the apparent wind using measured yaw rate and 0.48–0.557 s of lead. The steady incidence target stays 0.115 rad. Reaches retain the existing crescent trim. A tack must settle within 0.23 rad, below 0.36 rad/s absolute yaw rate and above 0.15 m/s forward ground velocity. Ground velocity is measured, water-relative speed is available only in diagnostics.

A persistent shaft error over 0.22 rad must show directed encoder progress within 3.5 s, using half a second of configured travel bounded to 0.05–0.18 rad. The rudder watchdog is independent. A closest-approach alert still interrupts immediately. For an upwind avoidance course inside 0.65 rad of the wind the controller finishes the turn on the requested side at a sailable angle. A solitary report can clear after at least three seconds and six successive empty scans. Gaps over 500 ms, a full scan of latency or corroboration retain the ordinary 11.5 s hold with extensions. Three empty scans allowed two near misses during development. The longer rule was fixed before the reported validation. No truth contacts, future waves or true velocity enter this policy.

## Speed and coverage

![Upwind speed and battery comparisons](upwind-comparison.svg)

The [driver](upwind.py) re-evaluates the [symmetric midchord trial](crescent.md) against the live configuration, checking the stored panel plan, coefficients and installed geometry, loads and mass before use. The same 2.25 N·m rating, friction, travel and non-backdriving hold apply at every speed. Only the loaded rate bound and feedback policy vary. The plant checks signed resisting torque and can block rotation. It does not model a falling motor torque curve or bus sag. The inherited sealed pitch check still fails.

The screen uses 12 seeds starting at 137438991655, both lateral directions and two aerodynamic brackets. Forty-five of 48 finished at 0.55, against 35 at 0.50. The two brackets represent model uncertainty, not weather probabilities. I froze that nomination and tested 20 further seeds starting at 137439030575. The 55 m upwind route has 360 s, 5.15 m/s opposing wind component, 0.10 m/s opposing current, signed crosswind and cross-current, 0.045 m significant local wave height, a 2.4 s peak period and gusts. Other routes have their own conditions. The [scenario definitions](../../tools/boat_analysis/sailing_loop.py) and the [paired generator](../../tools/boat_analysis/optimization/section.py) set the initial state and observation process.

A finish needs an estimated range within 3 m and true range within 4 m. A false finish or timeout is a failure. Each scheduled 2 s observation needs authority, a dry deck, position inside the 12 m half-strip and route, tilt within 0.15 rad and vertical acceleration within 1 m/s². Each 10 m cell including the short last cell needs at least one eligible observation. No water chemistry is accepted here. Navigation counts straight, rest, jibe, rough, crossing and upwind, with failures included. The aggregate screen requires 72 of 80 upwind finishes, no loss in full coverage, combined finish and coverage, or crossing finishes relative to the earlier 1.6 rad/s controller. It rejects new paired hazards and requires all fault responses. A near miss means positive swept clearance below 5 m.

| Policy and rate (rad/s) | Upwind / 80 | Upwind by bracket / 40 | All cells / 480 | Both / 480 | Crossings finished / 80 |
|---|---:|---:|---:|---:|---:|
| Earlier 1.60 | 58 | 35, 23 | 430 | 421 | 80 |
| Earlier 0.25 | 0 | 0, 0 | 302 | 302 | 22 |
| Earlier 0.55 | 32 | 32, 0 | 419 | 395 | 80 |
| Revised 0.25 | 0 | 0, 0 | 338 | 336 | 55 |
| Revised 0.50 | 58 | 40, 18 | 424 | 419 | 80 |
| Revised 0.55 | 78 | 40, 38 | 443 | 441 | 80 |
| Revised 0.60 | 78 | 40, 38 | 444 | 443 | 80 |
| Revised 0.85 | 75 | 40, 35 | 440 | 436 | 80 |
| Revised 1.15 | 73 | 40, 33 | 437 | 434 | 80 |
| Revised 1.45 | 80 | 40, 40 | 443 | 443 | 80 |
| Revised 1.60 | 80 | 40, 40 | 443 | 443 | 80 |

At 0.25 the earlier control produced 60 upwind timeouts, 13 tracking aborts and seven boundary aborts. All 80 revised runs at that speed aborted on a failed turn. At 0.60 only two upwind runs timed out. Across navigation the revised controller finished 478 of 480, recorded 19,559 eligible observations in 22,529 attempts and covered 2,844 of 2,880 cells. The earlier fast controller finished 458, recorded 19,132 in 22,600 attempts and covered 2,820 cells. Mean route RMS cross-track error went from 2.65 to 2.63 m (8.24 to 7.97 m upwind). Mean longest gap including the unused tail of the scheduled window went from 94.1 to 93.6 s. Some individual runs lose samples. Rough-water eligibility fell from 1,449 to 1,435 even as full-coverage runs rose from 49 to 51. All 80 jams and 80 lost fixes at 0.60 requested retrieval. The simulator observes up to 15 s of drift after a request. Team arrival is untested.

### Independent follow-up

I added a stricter route-by-route full coverage comparison after seeing one lost crossing cell at 0.55. The [follow-up](upwind_check.py) picks the lowest tested speed meeting that comparison, then uses 48 new seeds starting at 137439058473 for each of the following rows.

| Policy | Upwind finished / 192 | All cells upwind | Upwind by bracket / 96 | Crossing finishes / 192 | Closest crossing |
|---|---:|---:|---:|---:|---:|
| Earlier 1.60 | 142 | 160 | 86, 56 | 190 | 8.12 m |
| Revised 0.55 | 179 | 188 | 94, 85 | 190 | 8.26 m |
| Revised 0.60 | 182 | 190 | 95, 87 | 190 | 8.21 m |

Every crossing in this follow-up sampled every cell. No collision, near miss or new paired hazard occurred. The ten missed upwind finishes at 0.60 were nine timeouts and one turn abort. The adverse bracket barely clears 90%. Resampling the 48 weather seeds as whole groups gives approximate 95% percentile intervals of 89.1–96.9% at 0.55 and 91.1–97.9% at 0.60. For each row use Python random.Random(43115), 20,000 draws of 48 with replacement from its retained bySeed counts, sum each draw divided by 192 and take sorted ranks 500 and 19,500. This reflects finite seed variation within one synthetic weather family. The three-finish difference does not establish superiority. No interpolation or monotonic speed guarantee is warranted.

### Does every previously sampled cell survive?

I compared cell identities within each matched run in a separate [audit](upwind_pairs.py) with [retained results](upwind-pairs.json). In the first 480 navigation runs, 0.60 gained locations in 18 runs and lost one or more in three rough-water runs. Only 1.45 and 1.60 of the **confirmed** speeds retained every location and every finish without new hazards. I repeated the comparison across all six route types for the same 48 follow-up seeds. The 192 upwind and 192 crossing cases overlap the previous table. For the reference and 0.60, all 768 repeated metrics matched.

| Policy | Upwind / 192 | Full strip / 1,152 | Runs losing a cell | Eligible readings | Mean Wh per upwind attempt | Peak navigation bus W |
|---|---:|---:|---:|---:|---:|---:|
| Earlier 1.60 | 142 | 1,034 | — | 45,870 | 2.297 | 40.40 |
| Revised 0.60 | 182 | 1,066 | 22 | 47,442 | 2.319 | 38.24 |
| Revised 1.45 | 189 | 1,066 | 0 | 46,219 | 2.154 | 38.87 |
| Revised 1.60 | 190 | 1,065 | 1 | 45,782 | 2.108 | 39.30 |

At 1.45 the wing completed 96 and 93 of the 96 upwind runs per bracket. All 192 covered every cell. All 192 ordinary crossing runs retained all cells, with 190 finishes, no near misses or collisions and 8.12 m minimum clearance. The mean longest scheduled gap across navigation was 95.4 s versus 93.8 s for the reference and 92.4 s at 0.60. The tail after an early finish counts toward the gap. Preserving locations does not guarantee the same number of readings or the same time between them. In the original 480 runs, 1.45 yielded 18,956 eligible readings versus 19,132 for the fast reference.

The faster drive spent 3.1% of upwind elapsed time at its limit. Mean upwind bus power was 29.21 W including 1.13 W wing, 0.99 W rudder and 5.62 W compute. Battery demand was 32.48 W over 239 s per attempt. Maximum logged shaft moment was 1.11 N·m upwind and 1.35 N·m across navigation. Verify simultaneous speed and torque, including transients and hot operation. No motor was resized between trials. The speed grid leaves the region between 1.15 and 1.45 incompletely tested and the isolated loss at 1.60 illustrates why a minimum speed alone is a poor specification.

### Where the recommendation breaks down

At 1.45 all 48 degraded crossing runs succeeded. In the combined upwind intercept only three finished, with 38 boundary aborts and seven timeouts. Minimum clearance was 5.41 m. Seven covered all cells, but two runs lost a location against the paired reference. No tested option demonstrated both 90% completion and preserved coverage under this combined stress.

Twelve separate seeds starting at 137439042703 add a 0.12 m, 5 s swell, visibility factor 0.65 and 500 ms detection latency. On the crossing route 0.60 finished 47 of 48 versus 48 for the reference. Both sampled all cells on all 48. On an upwind intercept the moving vessel starts 8 m along the reach and 24 m across it. It travels across the initial leg at 1 m/s. At 0.60 just one finished, 39 requested retrieval on a boundary projection and eight timed out. Three covered all cells. The reference finished none, covered all cells three times and requested 37 retrievals. Neither had a collision or near miss. Minimum clearance fell from 6.51 to 5.43 m. A fixed avoidance heading can carry the vessel toward the edge of its 60 s projected operating envelope. I would test multiple passing courses with a check for room to rejoin the strip before expanding the operating claim. The 90% result excludes this combined stress.

## Power and reproducibility

The [component meter](../../packages/sailing/src/river/power.rs) replaces the fixed actuator allowance for new JONSWAP trips. Every integration step uses the achieved midpoint speed and shaft moment. Wing work uses absolute load plus friction times absolute rate divided by 0.32. The rudder uses normal force times mean chord times a 0.25 hinge fraction plus friction. Each driver costs 0.10 W. A moving motor adds 1 W at or above 0.01 rad/s. Stationary rudder holding costs 0.5 W per N·m. The wing assumes a locking drive. Blocked motion with demand charges a rated torque-times-rate proxy plus overhead. There is no regeneration. Measure stall current before relying on that estimate.

One companion draws 5 W at its rail, 10 W in avoidance, through 90% conversion. Cameras and perception I/O add 6.56 W at the bus and other services including the MCU add 4.93 W. The enabled payload adds 10 W. Disabled load has the NR-01 hold floor before harvest. Net bus power charges or discharges the battery at 90% efficiency with charge-rate and capacity limits and 0.02 W self loss. The status transport supplies energy to the unchanged reserve guard. Simulator CPU and GPU work incur no vessel load. These are equipment hypotheses.

At 0.60 upwind, mean bus demand was 29.09 W including wing 1.11 W, rudder 0.89 W and compute 5.61 W. Battery draw averaged 32.34 W and 2.33 Wh per attempt. The wing spent 6.4% of elapsed time at its speed limit. Peak sampled shaft moment was 1.13 N·m and 85.6% of logged aerodynamic samples were within the section model limits. Across navigation the maximum bus load was 37.36 W and minimum margin above the protected 54.25 Wh was 1,385.73 Wh. These are short runs starting at 1,443.23 Wh.

NR-01 has no panels. The derivative borrows 0.05 m² of cells and 0.20 W electronics without changing mass or granting installation credit. Two level 0.50 × 0.05 m strips start 0.08 m either side of centreline, centred longitudinally at midships. Every 100 ms, rotate the sun into the hull frame, project irradiance by the deck cosine, then test 128 equal-area rays against the actual rotating section extruded over the span and the mast. A night or back-facing panel gives zero. Combined conversion is 17%. The sun is held fixed per short run. Diffuse light, clouds, waves washing the deck, bypass diodes, string mismatch and other fittings remain open.

On 80 paired mixed runs at 0.60, 600 W/m² direct normal sunlight from the south at 45° gave 3.595 W unobstructed and 2.423 W after shadows. Battery draw fell from 31.95 to 29.47 W. At 0.55 the corresponding output was 2.422 W, falling to 0.701 W at 12° and zero at night. Measure synchronized bus and rail currents, shaft angle, torque and speed, panel current and irradiance on both tacks. Fit losses and motor demand on one set of maneuvers and check Wh, thermal duty and shadow timing on separate logs before a long campaign.

At 0.55 all 80 repeat metrics matched across 12 and three workers. Halving the integration step from 10 to 5 ms changed no terminal, cell count, near miss or collision in those 80, but changed three eligible counts. Maximum battery difference was 0.0051 Wh. At 0.60 the matching refinement changed one eligible count and no other listed outcome. [Core tests](../../packages/sailing/tests/upwind.rs) and [integration checks](../../tests/tooling/runtime/test_upwind.py) cover packet ordering, jams, reserve, power balance, charge limits and shadows. The opt-in STM32U575 bench build at 0.85 rad/s linked with 36,760 bytes of text, zero initialized data and 2,136 bytes of BSS. Stack headroom, deadlines and current have not been measured on hardware. Default deployment is unchanged.

Run from the prepared repository root using fresh output directories. The report stores the native revision, configuration, hashes of inputs and binary, seed starts and output fingerprints. Rebuild the physical selection if any bound source changes.

```sh
uv run python -m reviews.sailing_loop.upwind build/analysis/sailing-loop/loaded --workers 12
uv run python -m reviews.sailing_loop.upwind_check build/analysis/sailing-loop/loaded
uv run python -m reviews.sailing_loop.upwind_pairs build/analysis/sailing-loop/loaded
uv run python -m tools.boat_analysis.cli sail beat --policy upwind --drive-rate 1.45 --step-ms 10 --seed 6521 --held-out --solar --browser --output build/analysis/sailing-loop/fast-live
uv run python -m tools.boat_analysis.cli sail beat --policy upwind --drive-rate 0.25 --step-ms 10 --seed 6521 --held-out --solar --output build/analysis/sailing-loop/power-slow
uv run python -m tools.boat_analysis.cli sail beat --policy upwind --drive-rate 0.60 --step-ms 10 --seed 6521 --held-out --solar --output build/analysis/sailing-loop/power-run
uv run python -m tools.boat_analysis.cli sail beat --policy upwind --drive-rate 0.60 --step-ms 10 --seed 6521 --held-out --solar --browser --output build/analysis/sailing-loop/power-live
uv run python -m tools.boat_analysis.cli sail beat --policy upwind --drive-rate 1.45 --step-ms 10 --seed 6521 --held-out --solar --output build/analysis/sailing-loop/fast-run
node reviews/sailing_loop/upwind-plot.mjs build/analysis/sailing-loop/power-slow build/analysis/sailing-loop/power-run build/analysis/sailing-loop/fast-run
```

Open the [browser controls and build instructions](../../packages/sailing/README.md). For a particular study row use `sail --repeat build/analysis/sailing-loop/loaded/upwind-0.6/batch.json --job-index 4 --browser`. The figures read the retained summaries and the three native example traces.
