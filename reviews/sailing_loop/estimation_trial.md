# What the boat can infer while sailing

Can the existing navigation sensors, mast wind and traffic returns support better estimates without fitting a water-speed instrument? The [combined NR-01-W105 trial](../../models/verification-system/current-estimation.sysml) uses common Rust code in the simulator and STM32 bench build. The comparison runs on the host, with the same V2 observation boundary in both arms. The [primary navigation path](heave.md) remains the default.

## What changes in the trial

- [Wave response](wave_estimation.md) uses a bank of three damped modes to estimate the hull's motion and predict displacement 500 ms after the latest inertial capture. The economy controller sees the new estimate of present heave. The prediction is logged only.
- [Traffic tracking](contact_estimation.md) associates timestamped returns with up to four tracks. The predictive controller uses estimated motion at capture and the uncertainty in a passing maneuver. A second, dedicated experiment separates vessel crossings and different kinds of lost visibility.
- [Current and leeway](../../packages/sailing/src/current.rs) use the same navigation states and apparent wind. These are diagnostic outputs. Neither modifies steering, trim, actuator authority or the sampling screen.

This comparison tests a combination. It cannot attribute a route change to one replacement in isolation. The simulator keeps true actor identities, wave coefficients, current setting and boat pose private. It uses those values to generate noisy inputs and score results. The controller receives sensor packets. No image processing runs here.

## Why a straight run is insufficient

A satellite velocity gives motion over ground. Many water velocities and through-water boat speeds can explain that same vector. On changing headings, the part of ground velocity across the hull can constrain the current. [Compere, Adkins and Krishnan](https://www.mdpi.com/2504-446X/7/9/564) use turns to estimate wind in aircraft. Their velocity geometry is useful here, although sailboat speed varies strongly through a tack. Projecting onto the normal eliminates the unknown forward speed at each instant. [Richardson's ship-drift analysis](https://www2.whoi.edu/staff/prichardson/wp-content/uploads/sites/75/2018/11/Richardson-1997-dsr-shipdrift-error.pdf#page=1) illustrates the remaining ambiguity between a real current and sideways motion through the water. Neither study supplies a calibration for Blue Dog.

For measured yaw $\psi$ define the horizontal port normal $n=(-\sin\psi,\cos\psi)$. Let $v$ be estimated east and north velocity over ground. The trial fits constant current $c$ in m/s and a single lateral-slip coefficient $k$ in m/s over a sliding window,

$$
n_i^T v_i = n_i^T c - k\sin(\alpha_i) + e_i .
$$

The apparent wind angle $\alpha$ is the measured incoming direction from the bow towards port. It sets a signed proxy for sideways loading. Apparent speed in m/s is a separate low-wind check. Using a direction alone ignores sail angle, heel, waves and speed-dependent foil response. A weak assumed prior of $0.06\pm0.12$ m/s regularizes $k$. Even a large heading change may leave the wind contribution confounded with current. This is a conditional fit. Dynamics and an independent flow measurement could resolve some of that ambiguity.

The [compiled review settings](../../models/verification-system/current-estimation.sysml) define the following guards.

1. Each 100 ms control grant considers a new navigation capture no more than 150 ms old and a fresh wind packet. Wind normally arrives 100 ms after capture at 5 Hz. The latest available wind can be older than the navigation state. Wind speed below 0.5 m/s, invalid navigation or wind, or an excessive navigation gap discards history. The fit skips ground speeds below 0.25 m/s and turns faster than 0.20 rad/s.
2. Retain at most 64 observations spaced at least 500 ms apart and less than 32 seconds old. Require 12 or more and a smaller eigenvalue at least 10% of the trace of the weighted two-dimensional normal matrix before using the prior. A single heading or its exact reciprocal fails this check.
3. Weight projected velocity by the inverse of the sum of projected horizontal velocity variance, speed squared times the local yaw-error variance approximation and a $(0.12\,\mathrm{m/s})^2$ floor. Solve the normal equations by eliminating $k$. Reject fits above 0.20 m/s weighted root mean square residual or 0.35 m/s estimated current error scale. A projected innovation above 0.45 m/s discards the fit. Changes along the bow may be invisible. The window can retain pre-change samples when a slow change stays below this gate.
4. Estimate through-water velocity as $v-c$. Require at least 0.25 m/s forward motion. Leeway is the angle of this velocity measured from the bow, positive to port. Suppress it when the conditional angular uncertainty exceeds 0.40 rad. A readout expires 150 ms after its navigation capture, and an old fit cannot support a new readout indefinitely.

The reported current scale is the square root of the marginal covariance trace, inflated when weighted residuals exceed expectation and with a 0.06 m/s floor added in quadrature. The leeway scale divides the combined projected velocity and current scale by through-water speed. This omits important correlations, including reuse of the same navigation fixes. Counts inside twice these scales describe the sample, without assigning a confidence probability.

## Measurement and reproduction

The [paired driver](estimation_trial.py) uses the economy policy, 1.45 rad/s loaded shaft, 10 ms plant step and synthetic electrical loads on both arms. Every selected job has the same V2 sensor model and the same instrumentation. The sole input change is the **estimation_trial** switch. Case-specific controller actions can later change the sensor inputs. The paired jobs reuse a realization of the weather and the observation noise process. They need not follow identical trajectories.

Run from the project root into a fresh directory.

```sh
uv run python -m reviews.sailing_loop.estimation_trial --workers 6 --output build/analysis/sailing-loop/estimation-pairs
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/estimation-pairs/batch.json --output build/analysis/sailing-loop/estimation-repeat
uv run python -m reviews.sailing_loop.current_trace --study build/analysis/sailing-loop/estimation-pairs --output build/analysis/sailing-loop/estimation-current
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/sailing-loop/estimation-current/batch.json --replay --output build/analysis/sailing-loop/estimation-current-replay
```

The batch, reference/candidate indices, ordered observations, summary and source hashes are separate JSON files. Use `--small` for separate development seeds. `sail --browser --repeat path/to/batch.json --job-index N` runs one zero-based job in the browser. The [integration tests](../../tests/tooling/runtime/test_estimation_trial.py) compare the three compiled profiles with their native model values. Run `cargo test --locked current` from `packages/sailing` for controlled velocity triangles, a held-out heading, an abrupt cross-current change and reacquisition, poor excitation, invalid observations and timestamp checks.

The [upwind diagnostic](current_trace.py) replays zero-based job 9, the first ordinary upwind trial. It checks the saved input, executable and exact headless metrics before plotting heading, east and north flow, and signed leeway. Open `current.png` or `current.svg` in the diagnostic directory and `replay.html` in the replay directory. A blank interval on the plot means the estimator withheld that value.

The [scorer](../../packages/sailing/src/river/current.rs) compares a distinct readout with mean current and the centre of gravity's velocity through mean water at the exact inertial capture. It counts leeway separately when the true forward speed permits a meaningful angle. A missing estimate supplies no zero or hit. Forecasts use the real hull displacement at the stated future time, compared with holding the latest displacement from the same grant. Predictions whose targets lie after termination are counted as pending. All root mean square errors pool squared residuals by matched count. The independent weather draws, mirrored headings and alternative coefficient assumptions are separate dimensions. Neither adjacent control grants nor mirrored routes are independent experiments.

## Reserved route comparison

**Keep the trial optional.** The six ordinary cases use 20 reserved weather draws starting at seed 549755988911. Five traffic cases use 12 draws starting 100 higher, adding swell and reduced visibility. Four faults use four draws starting 200 higher. Each draw crosses both mirrored headings and both aerodynamic assumptions. Eight negative controls use another seed. They remove current, gusts, waves and false returns and keep sensor noise. Four of them also remove wind and launch speed.

| Group and arm | Finished | All cells | Eligible / attempts | Collisions / near misses | Drives W | Heave RMS mm | Host µs/grant |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All baseline | 717 | 693 | 31837/36541 | 1/35 | 1.112 | 22.6 | 6.4 |
| All trial | 715 | 697 | 31734/36712 | 0/37 | 1.492 | 21.3 | 7.7 |
| Ordinary baseline | 479 | 446 | 19336/22019 | 0/0 | 1.046 | 16.4 | 6.0 |
| Ordinary trial | 476 | 447 | 19250/22053 | 0/0 | 1.498 | 20.4 | 7.3 |
| Traffic baseline | 230 | 237 | 11724/13272 | 1/35 | 0.970 | 30.6 | 7.0 |
| Traffic trial | 228 | 239 | 11706/13429 | 0/37 | 1.248 | 22.8 | 8.5 |
| Faults baseline | 8 | 10 | 777/1250 | 0/0 | 3.826 | 9.7 | 5.7 |
| Faults trial | 11 | 11 | 778/1230 | 0/0 | 4.075 | 18.3 | 6.7 |
| Controls baseline | 4 | 4 | 399/408 | 0/0 | 0.422 | 6.6 | 4.8 |
| Controls trial | 4 | 4 | 399/408 | 0/0 | 0.422 | 18.4 | 5.3 |

The first two rows pool 784 routes per arm, excluding controls. Each ordinary arm has 480 routes, traffic 240 and faults 64. Eligible readings pass a synthetic motion and location screen only. A near miss has positive swept clearance below 5 m. The host average includes the control call with packet handling. It cannot establish the 100 ms board deadline.

- Ordinary upwind completion fell from 79 to 76 of 80. With nominal wing coefficients both completed 40 of 40. With adverse coefficients the trial completed 36 of 40, timed out three times and requested retrieval once after a turn fault. Drives averaged 0.919 → 1.515 W on those 80 routes. Heave RMS increased from 8.7 to 18.0 mm there but fell from 41.8 to 33.6 mm in rough water.
- Upwind intercept completion fell from 39 to 36 of 48, entirely in the adverse wing bracket (15 → 12 of 24). In traffic job 1351, the trial passed drifting debris by 9.07 m where its paired baseline collided. Three new near misses occurred when overtaken. Minimum trial clearance across traffic was 0.35 m. The worsening passes and separate sensor outages rule out a safety claim.
- Six previously sampled locations were lost across four matched routes, including two ordinary upwind routes, one rough route and an upwind intercept. The total number of full strips increased by four. In 186 pairs the trial had fewer eligible readings and 170 had a longer observation gap. Mean longest gap including the unused tail increased from 94.80 to 94.85 s, and mean cross-track RMS rose from 3.11 to 3.17 m. Minimum simulated reserve margin stayed above 1,385 Wh on these short jobs.
- Both arms requested retrieval in all 48 input-loss cases. Only five of 16 isolated stuck wings prompted a trial request versus eight for the baseline. The extra finishes under this fault cannot demonstrate safe recovery. A retrieval request never certifies arrival of a rescue team.

## How often did the boat have a usable estimate?

The time column gives the earliest and median first release in seconds since launch among jobs with at least one estimate. Every grant counts, including those before the first fit and during faults. A dash means no comparison.

| Condition | Runs with current | Matched / grants | Current RMS m/s | Leeway matches | Leeway RMS | First release s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All routes | 417/784 | 163,543 / 726,593 (22.5%) | 0.119 | 162,686 | 6.7° | 6.7 / 14.7 |
| Ordinary | 167/480 | 77,606 / 436,419 (17.8%) | 0.118 | 77,081 | 7.4° | 7.4 / 19.8 |
| Upwind | 80/80 | 59,801 / 194,243 (30.8%) | 0.121 | 59,278 | 8.3° | 19.5 / 23.6 |
| Ordinary crossing | 80/80 | 17,281 / 52,119 (33.2%) | 0.105 | 17,281 | 2.2° | 7.4 / 13.8 |
| Jibe | 2/80 | 142 / 41,558 (0.3%) | 0.046 | 142 | 1.3° | 45.6 / 45.6 |
| Start from rest | 2/80 | 61 / 51,241 (0.1%) | 0.160 | 61 | 3.6° | 49.4 / 50.8 |
| Rough water | 2/80 | 227 / 49,949 (0.5%) | 0.215 | 225 | 5.4° | 39.5 / 42.3 |
| Straight | 1/80 | 94 / 47,309 (0.2%) | 0.156 | 94 | 4.5° | 47.3 / 47.3 |
| Traffic | 240/240 | 85,756 / 266,082 (32.2%) | 0.121 | 85,424 | 6.1° | 6.7 / 11.3 |
| Crossing with swell | 48/48 | 10,976 / 31,174 (35.2%) | 0.110 | 10,976 | 2.5° | 6.9 / 13.0 |
| Drifting debris | 48/48 | 8,319 / 36,263 (22.9%) | 0.126 | 8,315 | 5.2° | 6.7 / 24.4 |
| Head-on | 48/48 | 10,514 / 33,459 (31.4%) | 0.112 | 10,514 | 3.9° | 6.9 / 19.4 |
| Upwind intercept | 48/48 | 43,465 / 132,117 (32.9%) | 0.129 | 43,137 | 7.7° | 7.6 / 9.4 |
| Overtaken | 48/48 | 12,482 / 33,069 (37.7%) | 0.103 | 12,482 | 3.3° | 7.5 / 9.4 |
| Faults | 10/64 | 181 / 24,092 (0.8%) | 0.077 | 181 | 4.2° | 24.0 / 27.3 |
| Combined faults | 0/16 | 0 / 5,072 (0.0%) | — | 0 | — | — |
| Lost fixes | 0/16 | 0 / 5,072 (0.0%) | — | 0 | — | — |
| Lost scans | 7/16 | 123 / 4,512 (2.7%) | 0.077 | 123 | 4.5° | 24.0 / 26.8 |
| Stuck wing | 3/16 | 58 / 9,436 (0.6%) | 0.077 | 58 | 3.4° | 59.3 / 66.2 |
| Controls | 0/8 | 0 / 8,043 (0.0%) | — | 0 | — | — |
| No wind, at rest | 0/4 | 0 / 6,004 (0.0%) | — | 0 | — | — |
| Zero current, straight | 0/4 | 0 / 2,039 (0.0%) | — | 0 | — | — |

Navigation was 50 ms old at most on matched readings. The newest supporting fit was at most 450 ms old. Its oldest observation could be 31.95 s old. Of 726,593 grants, 563,050 yielded no estimate and none duplicated or lacked matching current truth. In 115 cases a leeway estimate was available while the simulated forward speed was too low to score it. Those values are excluded from the leeway RMS only.

The sole ordinary straight job with a readout, number 773, actually turned after false returns. It started avoiding at 22.8 s and deviated 6.12 m from the line. The negative controls produced no spurious readout. In the [upwind diagnostic](current_trace.py), six tacks yielded 739 matched readings across 1,912 grants. The first appeared at 21.7 s. A real westward component of 0.10 m/s in the simulation was often estimated around 0.20 m/s westward. The vector RMS was 0.105 m/s and leeway RMS 6.3°. A solution surviving the guards can still be biased.

## Can displacement be predicted?

| Group | Forecast matches / grants | Unavailable | Pending | Hold RMS mm | Forecast RMS mm | Forecast within 2σ | Current within 2σ | Leeway within 2σ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 668,279 / 726,593 | 54,554 | 3,760 | 37.6 | 23.2 | 99.8% | 99.6% | 99.9% |
| Ordinary | 403,649 / 436,419 | 30,370 | 2,400 | 41.7 | 22.9 | 99.7% | 99.5% | 99.8% |
| Traffic | 249,562 / 266,082 | 15,320 | 1,200 | 30.5 | 24.0 | 100.0% | 99.6% | 100.0% |
| Faults | 15,068 / 24,092 | 8,864 | 160 | 24.0 | 17.1 | 100.0% | 100.0% | 100.0% |

All 668,279 comparisons use the same future target for the forecast and the frozen displacement. The remaining 54,554 unavailable grants include the six-second acquisition period and failures. Another 3,760 targets fell beyond termination. The high fractions inside twice the reported scales indicate broad intervals on correlated samples. They provide no guarantee of field coverage.

The 13 December 2026 comparison used OpenSysML `df402e904b2d227aef4718b908adcf3630241706`, rustc 1.99.0 and the revised host release identified in the [bench report](wave_estimation.md). SHA-256 of `batch.json` was `7172f640e56d2121c50217b6cf9587e77c9a62cdbc2d8841d149e587417fbbba`. The local `provenance.json` hash was `6f4ac27c5b5f0154cf2e5f9191948c650c90b306fbe75f8f3879a1dc130128e9`. Host timings vary across repeats.

## Traffic outside the ordinary route set

The separate [two-actor check](contact_estimation.md) includes a development set and an independent 144-pair confirmation. In development the tracker projected uncertainty beyond its supported lifetime, making some maneuvers worse. The confirmed application bounds this uncertainty projection by remaining track support and retains the 28 s nominal conflict check. The combined route study uses this version.

On 16 fresh dual crossings, position error fell from 0.476 to 0.371 m root mean square and passes within 5 m fell from four to three. Velocity error rose from 0.035 to 0.041 m/s and the drives averaged 1.314 W versus 1.032 W. All 16 passes from astern still came within 5 m. Under severe clutter only three runs finished against twelve for the baseline. Both arms requested retrieval on all 16 reported outages, yet collided in all 16 cases of undiagnosed blindness. These are distinct challenges to the sensor assumptions and the controller. They cannot be pooled into a river collision rate.

## What the comparisons establish

The [model](../../models/verification-system/current-estimation.sysml) ties the experimental package to the existing navigation profile and the trial 105 installation. Rebuilding an old job today exercises the current application with old inputs. The earlier [V1 wing comparison](wing_feedback.md) and [V2 navigation study](heave.md) retain their own builds, settings, seeds and evidence. An adjacent recorded result still triggers exact repeat checks on jobs, metrics and traces. Never silently replace the historical record after an application change.

The [bench comparison](wave_estimation.md) reports the selected STM32U575 build at 109,744 bytes of vector table, code and read-only data, 16,392 bytes of static RAM, and 9,616 bytes on the longest direct call path inspected. The economy build with this trial disabled used 108,440 bytes, 16,332 bytes and 9,384 bytes respectively. The shared runtime also increases the default build's footprint. The original economy build in the earlier navigation study used 75,216 bytes of flash and 11,900 bytes of static RAM. Interrupts, stack high-water marks, cycle counts and real electrical consumption require measurement. Average drive demand is wing and rudder energy divided by elapsed time. The simulated electronics load does not charge extra for the experimental computations.

I would keep the current fit out of route control and measured water-quality records. The physical check needs an independent time-aligned current or water-velocity instrument, hull attitude, rates, mast apparent wind and satellite velocity. Compare both tacks and several speeds at the same place, then repeat on a different day. Fit the lateral term and residual scales on separate passes. Test spatial gradients, accelerating flows and long unexcited reaches before proposing a threshold for use. The river simulator sets uniform steady current during each voyage. Only the controlled input tests exercise changing current.
