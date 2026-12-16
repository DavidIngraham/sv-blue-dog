# Where to put the wing on NR-01

**12 December 2026 · Conditional simulation evidence.** I would test an adjustable mount centred on midships and extending 18 cm forward. The existing 17.8 cm aft location is a useful control. A mast 6 cm aft also worked well. These trials give no basis for claiming a novel optimum in the aft half.

## Reproduce the comparison

From the prepared checkout, use the [sailing setup](../../packages/sailing/README.md) and a fresh output directory for each command.

```sh
uv run python -m tools.boat_analysis.cli sail optimize --seed 19241 --allocation-study --workers 8 --step-ms 10 --count 6 --output build/analysis/sailing-loop/rig-paired
uv run python -m tools.boat_analysis.cli sail rough --swell --rig build/analysis/sailing-loop/rig-paired/selection.json --browser --step-ms 10 --output build/analysis/sailing-loop/rig-browser
node packages/sailing/replay/check.mjs build/analysis/sailing-loop/rig-browser
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/rig-browser/exported.json
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/rig-paired/fine/batch.json --workers 3
```

The [retained selection](rig-selection.json) can replace the generated selection file. The [study record](rig-study.json) preserves grid, scores, model inputs and fingerprints. The five generated stage directories contain ordered batch, row and score files. Execution time and per-grant host timings can change. On the study host 11,024 jobs took about 173 seconds including file output with eight workers. The browser runs one job at a time. The search stays native.

Use **Trial setup → Rig layout** to launch the frozen trial or the reference, or move the mast alone in 6 cm increments. **Telemetry** shows hull stations from midships, positive forward. The reference mass centre sits 2.62 cm aft. In the trial it moves to 0.52 cm forward. Both have a midships keel. The trial moves the rudder axis from 50.4 to 40.8 cm aft and the pivot from 52.38% to 62% along the wing chord. These are model coordinates. Fittings, bearings and access to the hatch need a separate installation check.

## What changed the answer

The [archived sizing search](../../evidence/runs/2026-10-13-srr-frontier/srr-frontier.json) kept the passage seed unchanged. The [general search](../../tools/boat_analysis/optimization/frontier.py) now distinguishes feasible iterates from improved, converged alternatives. It retains user starts, adds independent mast starts, uses the same interpolation-aware differences for objective and constraint gradients and records whether the retained point is the solver's terminal point. With no supplied vector the design guess uses the live IC-01 dimensions projected onto the reference bounds and hull cap. The historical 2 m starting hull is outside the 1.2 m cap. Operating guesses still come from the archive. The projected guess has no installed-design status. No new full-design optimum is claimed.

The [layout search](../../tools/boat_analysis/optimization/rig.py) asks a different question on the NR-01 hull. [RigTrial](../../models/configurations/sailing-loop.sysml) supplies the grid and equipment inputs. [RigCheck](../../models/verification-system/sailing-loop.sysml) defines the comparison. The fixed-equipment budget admits a study. Whole-vessel installation, structural margins, free trim and the mission energy balance have no new acceptance evidence.

1. Enumerate 11 mast stations from −20% to +30% of hull length, three keel stations, three pivots and three rudder arms. Reject 18 of 297 combinations where a chord overhangs the end of the hull. Evaluate the remaining 279 plus NR-01 on seven tasks and mirrored starts, 3,920 runs. Apparent wind, gusts and sensor noise remain active in flat water.
2. Compare the top six, best at each station, every mast-only layout and the reference, deduplicated to 24 layouts. Four seeds cover two current and wind regimes on both sides with directional JONSWAP water. Cross each with pressure displacement scales 0.65, 1, 1.35 and nominal versus 0.75 wing force with 1.25 hull drag. These 4,032 runs use the line controller. Each stage has equal weight. Rank by fewer cases with hazards, more finishes, more distinct eligible cells per run, less time at high rudder angle, lower root mean square rudder angle and finally shorter duration with failures charged the full horizon. This is a study preference. The safety screen covers collisions, shore contact, near misses below 5 m, exclusion, invalid model state, empty battery, false finish and sampled hinge torque above 1.5 N m.
3. Freeze trial-204 before validation. The earlier pilot favoured a mast 36 cm forward with one challenge realization. Its poorer unsteered behaviour and unstable ranking motivated the wider development set. The final run uses fresh seeds throughout. Compare with NR-01, the same mast alone, midships, far forward and the leading aft layout. An extra 36 runs hold achieved angles for two seconds before scan arrival, with zero grants. From zero yaw the forward trial turns about 4.5–4.9° on opposite reaches, versus 0.2–0.5° for NR-01. This measures initial drift, not asymptotic stability.
4. Use six untouched seeds starting at 2³³ + 19241, alternating sides, shifted weather and fault onset, all six parameter combinations and 14 scenarios. That gives 3,024 runs across six designs. Compare the same cases on each design, including a check for newly introduced hazards. Blind crossings are negative controls. Collision is worse than a positive near clearance. The [common random numbers method](https://doi.org/10.1287/mnsc.38.6.884) motivates matched draws. Different trajectories still give different observations. Six seeds reused across cases do not yield hundreds of independent field trials.

## Navigation outcomes

![With only the mast moved, steering demand is lowest around midships and completed transects peak forward of it.](rig-sweep.svg)

The figure uses the 168 challenge runs per station used during selection. Regenerate it with `node reviews/sailing_loop/rig-plot.mjs`. The following table uses the separate validation seeds.

Each row covers 288 attempts across eight scenarios. A finish requires a controller declaration within 4 m of the goal. Every eligible cell contains at least one in-bounds observation passing the motion and deck screen. The six cells cover the 55 m line. Complete coverage and finishing are separate events. High rudder is the fraction of enabled grants at or above 0.45 rad magnitude.

| Mast and appendages | Finishes | All cells | Cells of 1,728 | High rudder | RMS rudder, rad |
| --- | ---: | ---: | ---: | ---: | ---: |
| NR-01, −17.8 cm | 202 | 189 | 1,506 | 17.9% | 0.233 |
| −6 cm only | 264 | 236 | 1,634 | 7.1% | 0.155 |
| Midships only | 272 | 240 | 1,636 | 5.7% | 0.143 |
| +18 cm only | 267 | 238 | 1,615 | 7.7% | 0.178 |
| +18 cm with selected pivot and rudder | 267 | 246 | 1,628 | 12.5% | 0.207 |
| +36 cm only | 257 | 232 | 1,611 | 13.9% | 0.230 |

Across the six seed blocks the reference finished 44, 41, 44, 14, 21 and 38 of 48. The frozen trial finished 48, 48, 48, 39, 41 and 43. By pressure scale in ascending order, nominal finishes were 29/33/37 versus 44/44/43 of 48. With weaker drive and higher drag the corresponding counts were 32/35/36 versus 46/46/44. The ranking depends on the metric. Midships uses less helm and finishes more often. The trial covers all six cells more often but loses jibes, 25/36 versus 30/36 on the reference. Moving the mast alone accounts for most of the improvement.

The reference produced 85 retrieval requests and one timeout. The trial produced 17 requests and four timeouts. Turn faults fell from 70 to zero while servo discrepancy faults rose from three to eleven without an injected jam. Domain faults fell from twelve to six. The next controller study should examine those jibes and timing of discrepancy detection before changing any safety threshold.

Mean run-level cross-track RMS fell from 3.98 to 3.30 m. Eligible instants rose from 8,392/10,813 to 10,047/12,045. Mean longest gap including unused horizon fell from 137 to 125 s. Mean consumption rose from 0.615 to 0.696 Wh. Minimum reserve margins exceeded 1,385 Wh in these short navigation cases. An early abort saves energy and loses coverage. There is no accepted chemistry, guaranteed return or persistent campaign credit.

## Boundaries and checks

Both designs had zero collisions or near misses in 36 detected crossing scenarios, with minimum envelope clearance 8.84 and 8.80 m respectively. Without detection each had 18 collisions and 18 near misses. All 180 injected fault runs per design requested team recovery. Maximum post-request drift over the whole comparison for the pair was about 23.1 m. The injected reserve case starts 0.035 Wh above the floor and ends about 0.096 Wh below it during the hold. Retrieval success remains unknown.

Twelve additional 5 ms comparisons against 10 ms preserved terminal event and time. Maximum endpoint change was 4.15 mm or less. Repeating all twelve at three workers reproduced the ordered jobs and metrics. Offline Chrome switched trial, reference and midships, then exported a dropout run. Native replay reproduced its stale-fix request and 267 frame positions within 0.01 m. These checks cover software reproducibility and selected numerical cases.

Mass is conserved by translating the zero-trim wing and its drive, keel with ballast, rudder and its drive. The radii of gyration remain fixed. The simplified waterplane is recentered at the updated mass centre, which omits trim changes of a real fixed hull. The [plant](../../packages/sailing/src/river/plant.rs) adds a signed moment about the mast using the moving pressure arm from [Li et al.](https://doi.org/10.1017/jfm.2022.89). Thin-plate data cannot calibrate this wing. Sampled torque screens loads at 10 Hz without enforcing a motor torque curve. There were 19 trial and 21 reference navigation runs with deck contact. The water model cannot resolve breaking or flooding.

The [Maribot Vane experiments and recommendations](https://www.diva-portal.org/smash/get/diva2%3A1145351/FULLTEXT01.pdf#page=45) support adjusting mast location and measuring lateral resistance. Measure signed wing force and moment at several trims on both tacks, tow for leeway and rudder response, then compare release yaw, restart and jibe logs on independent days. Preserve measured mass distribution, speed through water, apparent wind, heel, steering angle, current draw and timestamps. Until those measurements exist, keep the trial as an alternative to NR-01.

## Independent crossing swell

An additional paired batch uses the same executable, six different seeds, nominal pressure displacement and both force brackets. It adds a 0.12 m, 5 s crossing swell. Run these from the repository root.

```sh
uv run python -m tools.boat_analysis.cli sail batch --seed 31177 --held-out --step-ms 10 --count 6 --workers 8 --bracket --swell --output build/analysis/sailing-loop/swell-reference
uv run python -m tools.boat_analysis.cli sail batch --seed 31177 --held-out --step-ms 10 --count 6 --workers 8 --bracket --swell --rig reviews/sailing_loop/rig-selection.json --output build/analysis/sailing-loop/swell-trial
```

Of 96 navigation attempts per controller and layout, the line follower went from 73 finishes and 67 complete cell sets to 84 and 74. The two-leg planner went from 68 and 70 to 85 and 76. No navigation run had a collision, near miss or sampled torque exceedance. Across the two controllers the trial recorded 20 deck contacts versus 19 for NR-01. These runs check sensitivity to a different controller and wave combination. They give no validated weather probabilities.
