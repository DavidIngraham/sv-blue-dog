# Can a track survive a missed scan through the turn back?

This opt-in study compares the existing two-track predictor with a bounded
multi-contact filter on NR-01-W105. The [model](../../models/verification-system/contact-estimation.sysml)
ties both to the [passing study](predictive.md), S-101 tracking, S-102 risk
updates and S-103 command timing. The same controller and scan transport run
in the native simulator, WebAssembly and STM32 bench image. The experiment
does not grant operating permission.

## What the boat knows

A scan every 500 ms carries up to two tuples of range, bearing from east
toward north, and relative east and north velocities. Units are metres,
radians and m/s. The controller receives boot capture and arrival times.
The simulator retains actor identity, radius, trajectory, visibility and
which detector returns are false. It reports class-specific misses using the
[same detector](../../packages/sailing/src/river/sensors.rs) for each actor,
with independent random streams. Physical detections occupy slots first.
A false return can fill one remaining slot. A complete reversal of tuple
order tests association without changing the sensed values.

A declared sensor outage means the instrument cannot support its scan.
The service tracks this separately from whether it produced a well-formed
message. The V2 adapter maps either failure to an invalid scan. The existing
supervisor withholds startup or requests retrieval once armed. A missing
packet ages out under the existing 1.5 s freshness rule. A fresh, usable
empty scan advances the tracker without introducing a new hit. Hidden
occlusion or undiagnosed blindness can still look like empty water.
These experiments cannot establish the coverage required by S-001.

## Association and steering

[The tracker](../../packages/sailing/src/tracker.rs) uses estimated own
position and ground velocity at capture. It projects each return into east
and north coordinates. Each axis has a position and velocity state with a
2 × 2 covariance. Over `t` seconds, position advances by `v t` and covariance
propagates with the same linear transition plus continuous white acceleration
noise. Its covariance increment has entries `q [t³/3, t²/2, t]` in position,
cross and velocity order. The provisional process intensity is
0.0016 (m/s)²/s.

For each axis the initial position variance adds the larger estimated
horizontal own-position variance to the larger of `0.6²` and
`(range × 0.025)²`. Velocity uses `0.06²` plus the own-velocity variance.
The assumed observation errors bracket the nominal triangular detector noise.
This diagonal approximation ignores common navigation bias and correlations
between scans. Each candidate pairing uses the squared four-component
innovation weighted by its inverse covariance. Above 18.47 the pairing is
excluded. At most 21 feasible assignments remain, including misses. The
tracker first maximizes gated matches, then minimizes squared innovation plus
log covariance determinant jointly across the scan. It updates each assigned
state once with scalar Kalman corrections. Local identifiers have meaning
only within this controller instance.

This follows the bounded filtering and assignment approach illustrated by
[Bewley et al.](https://arxiv.org/abs/1602.00763). The two-return contract
makes exact enumeration inexpensive. [Joint probabilistic data association](https://www.mdpi.com/1424-8220/18/1/269)
would retain competing assignments and could estimate clutter and detection
rates. Our single best assignment can commit to the wrong vessel in a close
crossing. Testing with surveyed trajectories and independent labels is the
next step before justifying that extra complexity.

The bank holds four tracks. A new return can displace an unconfirmed track.
A single hit expires after 3.5 s unless the observed eastward speed is at
least 1.3 m/s. Faster or corroborated tracks expire after 8.5 s. A miss
propagates the last posterior without changing the last hit time. Missing
capture history prevents an update. The unchanged raw range and velocity
guard can still initiate avoidance immediately, even with no free slot.

[Passing and route return](../../packages/sailing/src/predictive.rs) use the
projected spread on the 28 s maneuver horizon. A conservative per-axis
dispersion estimate at future time `t` is
`sqrt((σ_position + t σ_velocity)² + q t³ / 3)`.
The candidate subtracts twice this value from the closest mean approach
over each supported segment, using the largest dispersion in that segment.
Support ends when the current track would expire with no further reports.
For a 3.5 s contact seen 300 ms ago this leaves 3.2 s. Beyond that instant
the planner still checks the raw and estimated mean paths for the full
28 s, including the return. It assigns no confidence to that extrapolation.
The raw guard can initiate a turn on the first hit. An assigned return
cannot count as a second vessel. Distinct tracks arriving on successive
scans can cause a revision. When the triggering track expires, the
controller can replan against remaining hazards. Expiry never certifies a
clear route. A candidate outside the operating domain cannot outrank a
feasible trajectory with negative signed clearance.
[Tengesdal, Brekke and Johansen](https://torarnj.folk.ntnu.no/TTengesdal_2020_On_collision_risk_assessment_for_autonomous_ships_using_scenario_based_mpc.pdf)
discuss uncertain obstacle motion in scenario-based maritime control.
This implementation uses a deterministic sensitivity margin. It does not
predict intent, compute calibrated collision probabilities or replace the
independent abort limits.

## How to reproduce the comparison

Run from the repository root in the prepared environment. Choose a fresh
output directory for each run.

```sh
uv run python -m reviews.sailing_loop.contact_estimation --workers 8 --output build/analysis/sailing-loop/contact-corrected
uv run python -m reviews.sailing_loop.contact_estimation --workers 8 --confirmation --output build/analysis/sailing-loop/contact-confirmation
uv run python -m tools.boat_analysis.cli sail crossing --estimation-trial --traffic-file reviews/sailing_loop/contact-crossing.json --swell --policy economy --drive-rate 1.45 --step-ms 10 --browser
```

Replace `--browser` with `--replay` for the traced native run. In the trial
browser, open Telemetry to inspect the estimated heave forecast, current,
leeway, local track positions, dispersion and age. Plot marks for scenario
truth are separate from the estimated track rings. A new scenario preset
removes the original secondary traffic fixture.

The [driver](contact_estimation.py) pairs the same MEMS, weather, traffic,
wing and economy policy. Four seed draws cross two aerodynamic brackets
and two mirror directions for each of nine scenes. Reversing packet order
reuses the same scene. These are dependent comparisons. The combined switch
also changes the heave estimate available to economy control. The comparison
therefore measures the integrated trial. Noisy measurements can differ after
the two boats diverge.

Use `index.json` to find the paired indices in `batch.json` and `results.json`.
`summary.json` reports every case separately. `provenance.json` records
the model and code fingerprints, build, seed and artifact hashes.
The [tests](../../tests/tooling/runtime/test_contact_estimation.py) reconstruct
scoring from the trace. The controller never receives `contact_audit`, a
post-dispatch record of which physical actor, if any, generated each tuple.

- A swap occurs when a local track receives a return from a different
  physical actor. An identity change occurs when the same actor receives
  a different local ID within 8.5 s. Reacquisition can cause the latter.
- A false track-grant counts an active track whose latest assigned return
  was clutter. Confirmed false occupancy counts the subset with at least
  two hits. Injected false returns are counted separately.
- Position and speed vector errors use that last assigned vessel at the
  actual control grant. Drift through misses stays in the score. Each active
  keyed track contributes once per grant, including duplicate tracks on the
  same vessel. The two-sigma count uses Euclidean error and the largest
  axis dispersion. It is an empirical diagnostic.
- Coverage counts each vessel within the detector range scale at most once
  per grant. A valid empty scan supplies no identification credit. Report
  simultaneous tracking, return to the sampling strip, sampling loss, retrieval,
  collision and near misses separately. The swept collision check uses both
  real actor radii throughout the simulation including post-request drift.
- A forecast match uses displacement of the hull's centre of gravity at
  exactly 500 ms after the estimator capture. Compare against holding the
  current displacement at issue. Missing, repeated and still-pending values
  contribute no numerical error. The estimate describes hull response. It
  cannot identify incident free-surface height by itself.

## What the matched runs show

In a diagnostic pair, the trial turned to +0.90 rad at 0.8 s. A solitary
report projected an 8.3 m closest approach in 23.9 s. A 7.7 m uncertainty
margin had been extended almost seven times beyond the 3.5 s tentative
track lifetime. At 1.3 s the other vessel arrived in a separate scan.
The original simultaneous-return test missed that change. The reference
instead turned to −0.90 rad at 1.3 s. This divergence preceded the first
available heave estimate. On these four diagnostic draws, limiting the
uncertainty interval and reconsidering distinct tracks reduced crossing
near misses from ten to zero out of sixteen. The reference recorded three.
The diagnostic and confirmation cohorts stay separate.

The table uses the four new confirmation draws starting at seed 2199023272583.
Each entry counts voyages out of sixteen, reference → integrated trial.
All 16 voyages in each row sampled the complete strip with each controller.
No collision occurred in the five cases below.

| Confirmation case | Finishes | Near misses | Contact position RMS, m | Drive power, W |
| --- | ---: | ---: | ---: | ---: |
| Two vessels crossing | 16 → 16 | 4 → 3 | 0.476 → 0.371 | 1.032 → 1.314 |
| Four seconds of occlusion | 16 → 16 | 5 → 3 | 0.482 → 0.380 | 1.043 → 1.321 |
| 900 ms transport | 16 → 16 | 4 → 4 | 0.506 → 0.386 | 2.049 → 2.067 |
| Overtaken while another vessel crosses | 16 → 16 | 16 → 16 | 0.538 → 0.419 | 0.887 → 1.134 |
| False return probability 0.45 per scan, no actors | 12 → 3 | 0 → 0 | No real targets | 2.118 → 2.279 |

Reversing tuple order reproduced the crossing outcomes. The trial tracked
21,966 of 22,526 in-range vessel-grants against 21,947 of 22,459.
Four identity changes occurred against eight. No wrong-vessel assignment
was observed. The two-sigma envelope contained 21,607 of 22,264 matched
position errors. Velocity error rose from 0.035 to 0.041 m/s. Host time
averaged 7.74 and 10.00 µs per control grant during the crossing batch.
This includes simulation scheduling effects and supplies no board deadline
evidence.

The two failures involving sensor health resulted in retrieval requests
in all 16 cases for both arms. Silent blindness caused 16 collisions in
16 attempts for each. During overtaking, minimum swept clearance rose from
0.04 to 1.43 m. Every pass still entered the near-miss envelope. In heavy
clutter, confirmed false occupancy grew from 7,229 to 15,445 track-grants.
A complete strip masked 13 trial timeouts. I would keep the trial optional,
measure how often false detections recur near the same bearing, and test
an explicit track-existence estimate against these failures before using
it for navigation.
