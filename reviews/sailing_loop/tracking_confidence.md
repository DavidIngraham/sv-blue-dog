# Does an uncertain contact justify a sustained diversion?

The [guarded tracker](../../models/verification-system/tracking-confidence.sysml)
is an optional V2 alternative on NR-01-W105. The [earlier trial](contact_estimation.md)
improved estimated positions but spent too long avoiding clutter and still
passed close to overtaking vessels. The question here is whether *only*
changing contact treatment can improve mission continuity and clearance.
The paired [driver](tracking_confidence.py) keeps the same MEMS filter,
baseline trim input, economy policy, actuator, sampling rule and safety veto.

## What supports a track

The [controller](../../packages/sailing/src/tracker.rs) retains the previous
global one-to-one assignment and covariance update. Each local track now
also carries conditional existence odds. The motivation is the recursion
for joint existence and association in [Mušicki, Evans and Stanković](https://doi.org/10.1109/9.293185)
and the missed-detection plus measurement likelihood in [Ristic et al.](https://ba-ngu.vo-au.com/vo/RVVF_Bernoulli_TSP13.pdf).
To bound execution, the prototype updates existence using one chosen match.
It omits alternate associations, correlations and a learned clutter map.

The assumed initial existence probability is 0.20. Write `G = 18.47`
for the squared gate limit, `d²` for the squared innovation weighted by
its inverse covariance, `λ = 0.50` for the expected clutter count in this
gate, and `p = 0.50` for an assumed detection probability per scan.
A 4-D ellipsoid of squared radius G has volume proportional to G².
Multiplying by the Gaussian density at the innovation cancels its covariance
determinant, yielding `G² exp(−d²/2) / 8`. The conditional likelihood ratio
against diffuse clutter is this quantity divided by λ. Multiply odds by
`min(4, 1 − p + p × ratio)` on a match and by `1 − p` on a healthy miss.
Clamp odds to [1/64, 64] and report probability as odds / (1 + odds).
Correlated observations motivate the cap. At least three consistent hits
are needed for the 0.75 sustained evidence threshold. A saturated two-return
packet cannot provide evidence of a miss. Invalid, duplicate, unaligned and
absent scans do not change odds. Track aging and sensor freshness remain
independent. Once a track reaches the threshold it remains protected through
its normal coast even if subsequent misses reduce its live odds. The assumed
probabilities need calibration against labeled
real detections, false clusters, detection gaps and measured sensor coverage.

## What changes the heading

[Passing](../../packages/sailing/src/predictive.rs) retains immediate raw
checks, including when capture-time motion is unavailable or association
failed. The guarded comparison revisits weak distant reports at each scan.
Within 8 m plus the supported dispersion margin, on an overtaking approach,
or for a conflict with closest approach in the next 8.5 s, a single return
still suffices. The check uses both current motion and a proposed return
toward the strip. It defers a weak distant report only while scan spacing
is at most 500 ms, delivery age below 500 ms and own motion aligned.
The controller first requires a complete 8.5 s acquisition window from a
timely report, restarting on a coverage or timing gap or after more than
8.5 s without reports. A vessel can therefore trigger immediate action even
when all previous scans were empty.
The 28 s prediction compares candidate two-leg paths against all reports
including deferred ones. Delaying action remains a risk when the next scan
misses or a target accelerates. Time to closest approach gives no guarantee
of enough maneuvering time.

An overtaker astern in the eastbound reach can force an escape toward the
wind. A nominal 1.22 rad change with wind coming from 1.65 rad leaves only
0.43 rad to the wind. That course risks losing steerage. The guarded option
clips the heading on the same side of the wind to the established 0.77 rad
pointing limit before scoring the maneuver and return. This is a sailing
constraint on the existing planner. Its velocity approximation still omits
individual polar and actuator transients.

[Tengesdal, Brekke and Johansen](https://torarnj.folk.ntnu.no/TTengesdal_2020_On_collision_risk_assessment_for_autonomous_ships_using_scenario_based_mpc.pdf)
evaluate collision probabilities under uncertain target motion using
simulation as well as tracking. Blue Dog uses a bounded dispersion margin
on a constant-velocity hypothesis. The existence number on the dashboard
cannot be read as the probability of collision or of passing safely.

The [integration checks](../../tests/tooling/runtime/test_tracking_confidence.py)
compare the compiled inputs against the native SysML profile, isolate
tracking selectors and retain silent-blind and scan-loss controls. The
simulator alone holds actor labels and radii. Swept clearance subtracts
actor radius and half hull length, including during return and after a
retrieval request. A false track-grant is one local estimate at one control
grant whose latest assignment was clutter. The supported subset uses the
reference two-hit rule or guarded evidence threshold. Neither count measures
steering time. Report the fraction of elapsed time commanded to avoid and
the longest consecutive string of avoidance grants separately.

## Development check

The first development pass deferred some low-evidence crossings during
acquisition. In one run the turn began at 2.3 s instead of 0.8 s and the
boat collided at 23.83 s. Two further collisions at 15.18 and 16.03 s
occurred **after** scan loss and a 7.6 s retrieval request. The full initial
acquisition window and continuing protection of established tracks removed
all three in the second pass. The regression checks retain the exact seeds
and include drift after retrieval. The initial and corrected development
runs used the same four seeds starting at 4398046565583. Under severe
clutter alone the corrected run finished 7/16 against 1/16, but lost a
sample location on one paired voyage. Treat this as development evidence.

## Fresh confirmation

Four disjoint draws starting at seed 8796093076687 cross two wind mirrors
and two aerodynamic brackets for 16 voyages per arm in each case. These
are 224 paired scenarios, 448 voyages, with repeated environmental inputs
across the different stress cases. Each arrow compares trial → guarded,
holding wave and current at baseline. A near miss has positive swept
clearance below 5 m. Power is summed wing and rudder electrical work divided
by elapsed simulation time including failures.

| Case | Finishes | Collisions | Near misses | Worst clearance, m | Drive power, W |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two crossing vessels | 16 → 16 | 0 → 0 | 1 → 0 | 4.99 → 5.46 | 1.09 → 1.08 |
| Four-second occlusion | 16 → 16 | 0 → 0 | 0 → 0 | 5.25 → 5.46 | 1.06 → 1.05 |
| 900 ms transport | 16 → 16 | 0 → 0 | 3 → 3 | 4.59 → 4.59 | 2.09 → 2.09 |
| Clutter alone, 0.45 per scan | 0 → 4 | 0 → 0 | 0 → 0 | No actor | 2.24 → 2.17 |
| Both crossing vessels with 0.45 clutter | 3 → 7 | 1 → 0 | 9 → 7 | Contact → 1.47 | 2.23 → 2.13 |
| Overtaker plus crossing vessel | 16 → 16 | 0 → 0 | 16 → 16 | 1.42 → 2.53 | 0.86 → 0.87 |
| Same with 0.25 clutter | 1 → 9 | 2 → 2 | 14 → 14 | Contact in both | 2.27 → 1.83 |
| Overtaker alone, opposite side | 16 → 16 | 0 → 0 | 16 → 16 | 1.15 → 1.15 | 0.82 → 0.82 |
| Overtaker alone, 0.5 m offset | 16 → 16 | 0 → 0 | 16 → 16 | 0.42 → 0.82 | 0.83 → 0.85 |
| Overtaker alone, 1.65 m/s at 1 m offset | 16 → 16 | 0 → 0 | 16 → 16 | 1.00 → 2.38 | 0.86 → 0.90 |
| Overtaker alone, 2.5 m/s at 2 m offset | 16 → 16 | 0 → 0 | 16 → 16 | 1.17 → 1.13 | 0.78 → 0.78 |

All overtakers start 12 m behind. The ordinary speed and offset are 2 m/s
and 1.5 m. Reported blindness and missing scans each triggered retrieval
16/16 in both arms with no collision during the simulated drift interval.
Silent blindness produced 16/16 collisions in each arm. There were no new
collisions, but the combined crossing and clutter case introduced three
new near-miss flags. One replaced a collision. Two previously clear passes
fell from 5.93 to 4.52 m and from 5.22 to 4.98 m. The paired hazard screen
therefore fails.

Both collisions in the guarded arm occurred under command on seed
8796093076687 with the same positive offset, once per aerodynamic bracket.
In the nominal trace a false report at 0.3 s triggered a +0.90 rad turn.
The first detection of the overtaker came at 3.8 s. The proposed heading
switched to −0.86 rad and back to +1.22 rad at 5.8 s. The hull still had
negative lateral velocity just before contact at 7.32 s. The acquisition
window had not elapsed. Reducing long holds cannot resolve this case.
The next test should vary stern coverage and first-detection time while
comparing measured turn response against the planner's velocity proxy.
Keep the option experimental.

In clutter alone, the fraction of simulated time spent avoiding fell from
95.9% to 79.1%. The longest continuous avoidance fell from 124.5 s to
39.5 s. Supported false occupancy fell from 15,561 track-grants to zero.
The guarded tracker still held 14,617 repeated-hit false track-grants.
Immediate raw reactions and newly acquired or close reports can keep the
boat off course without ever passing the evidence threshold.

No paired voyage lost a previously sampled location. With the overtaker,
crossing traffic and clutter, 10 → 14 voyages covered all six locations,
but only 1 → 9 finished. Eligible samples were 690/1,056 → 624/777
attempts. Faster termination changes the number of opportunities. The
longest planned gap, including the tail to the 150 s horizon, reached
144 s in both arms. For clutter alone, eligible samples were 938/1,216 →
855/1,113 and the worst gap grew from 56 to 66 s. The worst simulated
reserve margin across all cases was above 1,387 Wh for both arms. This
short exercise cannot establish endurance or adequate scientific revisit
time.

## Reproduce

Run after the normal model preparation. Use fresh output directories.

```powershell
uv run python -m reviews.sailing_loop.tracking_confidence --output build/analysis/sailing-loop/tracking-development
uv run python -m reviews.sailing_loop.tracking_confidence --confirmation --output build/analysis/sailing-loop/tracking-confirmation
uv run python -m tools.testing tests/tooling/runtime/test_tracking_confidence.py
```

For the complete browser demonstration, keep the forecast in observation
mode, show the trial current estimate and activate guarded tracking.
The second vessel and the four-second occlusion are specified in
[the traffic file](contact-crossing.json). In **Trial setup** choose the
baseline or trial tracker for comparison. A policy without prediction
disables this choice. **Telemetry** shows local track coordinates, age,
uncertainty and the assumed existence probability. Orange dots are the
scenario actors. They appear only in simulator diagnostics.

On demonstration seed 6521, both native and offline browser runs finished
in 66.0 s with 32 eligible samples in 34 opportunities across all six cells.
The first and last avoidance grants were at 0.8 and 16.2 s. The closest
swept clearances were 8.59 and 8.65 m. Both produced 661 grants and 2,904
packets. Native repeat reproduced the job, metrics and trace exactly.
Browser and native command modes and timestamps agreed but floating-point
setpoints differed by up to 0.0000017 rad. Compare the numerical values
across platforms, keeping exact command hashes for repeat within a build.

```powershell
uv run python -m tools.boat_analysis.cli sail crossing --wave-estimator monitor --tracking-estimator guarded --current-estimator trial --traffic-file reviews/sailing_loop/contact-crossing.json --swell --policy economy --drive-rate 1.45 --step-ms 10 --browser --output build/analysis/sailing-loop/tracking-live
uv run python -m tools.boat_analysis.cli sail crossing --wave-estimator monitor --tracking-estimator guarded --current-estimator trial --traffic-file reviews/sailing_loop/contact-crossing.json --swell --policy economy --drive-rate 1.45 --step-ms 10 --replay --output build/analysis/sailing-loop/tracking-replay
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/tracking-replay/batch.json --output build/analysis/sailing-loop/tracking-repeat
```
