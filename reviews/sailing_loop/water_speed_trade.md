# Would a water-speed log earn its place?

For repeated transects in Bonneville Pool, the useful outcome is a visit at the intended place and time with a usable water sample and a fixed reference. My comparison assumes manual servicing and recharge. It asks when measuring boat speed through water could improve a decision between sailing and electric assistance enough to justify the load and cleaning trips.

This is a **host-only sensitivity**. The [experimental profile](../../models/verification-system/water-speed-trade.sysml) references the [undocked hybrid study](../../models/configurations/persistent-monitoring.sysml), the [NR-01-W105 test article](../../models/verification-system/wing-feedback.sysml) and the [existing current estimator](../../models/verification-system/current-estimation.sysml). The simulated boat is still sail-only. The motor, water log and forecast decisions are offline hypotheses. The fixed station provides a science comparison, never a hidden flow correction. The 1 km transect, 150 m half-width and six-hour revisit are inherited numerical examples. No river route, service interval, equipment choice or approved observation criterion follows.

**Pilot decision.** I would borrow a two-axis instrument for a local calibration exercise. The scalar log increased availability but did worse than the unaided fit when all methods reported. The vector log was much more accurate when clean. Its 60 Wh/day continuous reference load exceeds the 25.5 Wh/day illustrative motor saving on retained arrivals at the middle sailing speed. A permanently mounted water log needs an actual low-power operating schedule and an observed service interval.

## What the two hardware references imply

I included a paddlewheel because it is a lower purchase-cost way to test how much information a single forward speed measurement buys. Subtracting it from satellite speed along the heading constrains the current along that axis. It leaves lateral flow and sideways hull motion entangled. A second axis tests whether separating those two motions is worth the extra cost. The comparison assumes neither package is installed or inherently more economical to power.

| Reference package | Usable-speed assumption | Electrical basis | Indicative US price |
| --- | --- | --- | --- |
| [DST810 Gen2 paddlewheel](https://www.airmarweb.com/uploads/brochures/DST810.pdf#page=2) | Starts near 0.3 kn (0.154 m/s), linear from 0.6 kn (0.309 m/s). Compare calibrated forward motion only at or above the latter. | Less than 200 mA supply current. At an assumed 12 V that bounds the whole multisensor at 2.4 W. | [Raymarine E70667 plastic housing, $363.99](https://defender.com/en_us/raymarine-dst810-gen-2-thru-hull-smart-transducer-e70667) |
| [DX900+ ST electromagnetic log](https://www.airmarweb.com/uploads/brochures/DX900-Multilog-Sensor.pdf#page=2) | Forward and transverse. 0.01 kn display increment. Listed accuracy ±0.1 kn (0.0514 m/s) below 10 kn. No verified freshwater minimum speed. | ST brochure average 2.5 W for the 0183 version. | [Airmar 44-215-1-01, $1,416.40](https://www.imarineusa.com/Airmar44-215-1-01.aspx) |

Prices were displayed on 13 December 2026. Wiring, power conversion, external gateway, freight, fabrication, spare inserts and installation labor remain unknown. Airmar's transmission power rating for depth does not measure continuous supply demand. A simple speed-only log could draw less than the paddlewheel package. The [DX900+ product description](https://www.airmar.com/Product/DX900P-2000) and ST brochure describe substantial through-hull hardware. A roughly 1 kg package would already be about 5% of the simulated 20.37 kg boat. A 51 mm penetration needs a separate sealing, immersion, trim and recovery review. No mass, drag or leak changes are included here.

The [paddlewheel instructions](https://defender.com/assets/pdf/airmar/doc-116-d-17-435-01-1-18-1.pdf#page=5) describe fouling that can slow or jam the wheel. The [electromagnetic manual](https://d3fyi2ud8f6h0p.cloudfront.net/userfiles/documents/d/doc%20116-d-17-626-01-1-6-1.pdf#page=21) also calls for electrode cleaning. No moving parts eliminates a mechanical jam mechanism, while the electrodes remain exposed. The manufacturer warns against coating their active surfaces. I could not establish a minimum conductivity or verified low-speed performance for this site. The vector reference assumes the sensor works in this water. A tow check in local freshwater comes before selection.

## What was measured in replay

The [driver](water_speed_trade.py) generates fresh Rust traces on the W105 economy configuration using the original heave and tracking paths and the diagnostic current fit. Two model weather seeds, mirrored wind and current, both wing coefficient sets and five conditions give 40 trajectories. Straight, upwind, launch from rest, rough water and loss of satellite position cover conditions where the inference may be unavailable. The same motion and random draws drive every log comparison. Changing a meter cannot change these trajectories.

1. At 5 Hz the simulator-side adapter transforms mean water-relative velocity at the centre of gravity (CG) to a point 0.10 m forward and 0.06 m below it using angular rate crossed with that offset. It subtracts local wave orbital motion using the [Rust wave field](../../packages/sailing/src/river/world.rs) amplitudes, directions, frequencies and phases stored in the trace. Every reconstructed elevation at CG must agree within $10^{-9}$ m. A dry sensing point produces no return. The model omits flow distortion at the hull, aeration and propeller wash.
2. Apply 1° residual yaw misalignment, independent 0.02 m/s Gaussian noise per axis and 200 ms delivery delay. The vector output is rounded to 0.01 kn. These noise and timing choices are hypotheses. A listed accuracy or a display increment does not define a noise distribution. The paddlewheel suppresses low or reverse forward speeds. The vector log optimistically reports down to zero.
3. Interpolate the recorded V2 orientation, body rate and satellite-aided velocity to the log capture time, using only estimates available before delivery. Correct for the mounting offset. Recover the unmeasured vertical component by assuming zero mean vertical water velocity. The scalar comparison assumes zero lateral boat velocity at CG. This is a source of error and cannot establish leeway. The vector calculation can resolve lateral slip. Average inferred east and north flow over the last five seconds. Require a reading no more than 500 ms old, discard old history after a longer gap and withhold outputs during invalid navigation.
4. At the same five-second grants compare the unaided [Rust inference](../../packages/sailing/src/current.rs) with each log estimate. Count all sampled epochs including outages. Report errors over available estimates and also the intersection where all three reported. The reported leeway error uses horizontal forward speeds of at least 0.25 m/s in the simulated reference. Samples and nearby grants are correlated.

The sensor adapter alone sees hull state, wave and flow truth to construct readings. Navigation and the sensor measurements supply the fit. Only the scoring pass compares with mean flow and true signed leeway. The sensitivity cases use +8% gain and 5° yaw, omission of the log-to-navigation offset correction, a 30% under-read, and ten seconds without returns every 30 seconds. A separate oscillating-flow challenge adds a 60 s sinusoid with east/north amplitudes −0.22/+0.14 m/s to the water at a fixed recorded trajectory. It tests inference lag. The boat's forces are not recomputed under that challenge.

## What one decision can change

At each eligible grant, imagine deciding whether to start a new 1 km leg in either direction. Sailing speed hypotheses are 0.35, 0.50 and 0.65 m/s through water. The decision uses the estimated cross-current to steer into the flow and projects speed along the leg. If the cross-current exceeds authority or projected progress is below the study's 0.30 m/s threshold, choose the electric alternative at 0.8 m/s. No thrust is added to a sail force. With a missing current estimate, compare choosing motor and holding the line under sail, both with zero assumed cross-flow. Missing navigation permits neither and remains in the planned denominator.

The scoring pass freezes the commanded velocity and actual flow at the decision instant. It checks whether arrival falls within six hours and 150 m to either side, counts slow progress separately, and charges motor time up to the horizon. Absolute time error is available for a forecast with arrival inside the horizon, including off-line arrivals. An unavailable estimate has no arrival forecast. These are many alternative **single-leg opportunities**, not consecutive runs, independent river visits, a qualified safety fallback or an endurance forecast. A closed-loop controller would also observe ground-track error and could correct its course, trim or speed en route. The present test intentionally isolates the information available at departure and can overstate the benefit of a log. No water-quality acceptance, sample depth, time alongside a station or availability of the paired fixed reference is inferred.

## Sensor comparison on 40 trajectories

The clean log has 18,087 possible capture times. At the assumed mounting position the synthetic point remained submerged at all of them. Of those captures, 929 fell below the 0.3 kn start threshold and 1,378 below the 0.6 kn linear threshold, including 1,177 out of 9,393 upwind. The latter count includes the former. A real installation needs a low-speed tow calibration near these cutoffs. Pitch and heel, reverse motion, disturbed inflow and current shear remain important uncertainties.

| Condition | Method | Current available | Vector RMS m/s | Common epochs and RMS m/s | Leeway epochs and RMS |
| --- | --- | ---: | ---: | ---: | ---: |
| Clean | unaided | 103 / 700 | 0.137 | 102 at 0.136 | 101 at 9.1° |
| Clean | paddle | 631 / 700 | 0.107 | 102 at 0.154 | — |
| Clean | vector | 676 / 700 | 0.024 | 102 at 0.023 | 633 at 2.1° |
| Gain and yaw | paddle | 632 / 700 | 0.127 | 102 at 0.162 | — |
| Gain and yaw | vector | 676 / 700 | 0.104 | 102 at 0.083 | 633 at 5.1° |
| Offset omitted | paddle | 631 / 700 | 0.107 | 102 at 0.154 | — |
| Offset omitted | vector | 676 / 700 | 0.025 | 102 at 0.023 | 633 at 2.1° |
| Under-read | paddle | 616 / 700 | 0.280 | 98 at 0.252 | — |
| Under-read | vector | 676 / 700 | 0.251 | 98 at 0.201 | 630 at 3.8° |
| Log outage | paddle | 448 / 700 | 0.106 | 64 at 0.156 | — |
| Log outage | vector | 477 / 700 | 0.024 | 64 at 0.022 | 450 at 2.2° |
| Varying flow | unaided | 103 / 700 | 0.229 | 101 at 0.227 | 101 at 15.9° |
| Varying flow | paddle | 634 / 700 | 0.162 | 101 at 0.206 | — |
| Varying flow | vector | 676 / 700 | 0.053 | 101 at 0.057 | 638 at 3.5° |

The same three estimators saw 700 opportunities including 24 without navigation. Only the upwind cases produced unaided estimates. All 89 straight-line epochs had scalar and vector solutions, with RMS current errors of 0.035 and 0.025 m/s respectively. On the 102 epochs with all methods available, the paddlewheel struggled with lateral slip and was worse than unaided inference. Its wider coverage makes the all-available error look better. A one-axis reading supplies no direct leeway. Leeway error counts vary separately by usable speed.

Omitting correction for the 0.10 m forward and 0.06 m vertical offset between the log and navigation velocity reference changed the clean vector RMS from 0.024 to 0.025 m/s. These traces assume navigation reports velocity at CG. Measure the actual satellite antenna and log offsets in hull coordinates before using that small difference to dismiss mounting error. A 5° yaw offset combined with an 8% gain error increased vector error more than fourfold. Under a 30% under-read the vector meter was worse than unaided inference. The outage challenge withheld 5,612 captures, dropping vector availability to 477 epochs. The same motion and estimator suffice as the unaided reference except under the variable-flow perturbation.

## What the visit and energy screen shows

Take the 0.50 m/s sailing assumption. The 700 decision times are overlapping forecasts from 40 trajectories. Two directions at each time make 1,400 hypothetical legs in each row, of which 48 cannot launch because navigation is invalid. Each opportunity is weighted equally. Longer motion traces therefore contribute more opportunities. Time error is the mean absolute forecast error in seconds on the stated subset. Motor energy is bus Wh per **planned** opportunity before the sensor charge. It can be low for a policy that misses the objective.

| Missing-flow choice | Method | Assisted | On time and inside | Gained / lost vs unaided | Forecasts | Time error s | Motor Wh |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| assist | unaided | 1232 | 1338 | 0 / 0 | 206 | 339 | 6.50 |
| sail | unaided | 86 | 765 | 0 / 0 | 206 | 339 | 0.50 |
| assist | paddle | 284 | 984 | 10 / 364 | 1262 | 216 | 1.61 |
| sail | paddle | 194 | 939 | 355 / 181 | 1262 | 216 | 1.15 |
| assist | vector | 7 | 1345 | 14 / 7 | 1352 | 66 | 0.04 |
| sail | vector | 7 | 1345 | 580 / 0 | 1352 | 66 | 0.04 |

With motor as the fallback, the raw difference for the clean vector case was 6.45 Wh per opportunity. Four such departures would give 25.81 Wh/day. But a missed visit can look cheap. The [paired check](water_speed_retained.py) credits a reduction only when **both** approaches arrive in the window and charges extra motor energy on every opportunity. The denominator still includes all 1,400 planned legs.

| Missing-flow choice | Vector and unaided both arrive | Credited motor Wh/day | Break-even continuous W | Maximum hours/day at 2.5 W | Net Wh/day at 6 h | Net Wh/day at 24 h |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Assist | 1,331 | 25.51 | 1.063 | 10.20 | +10.51 | −34.49 |
| Sail | 765 | 1.71 | 0.071 | 0.69 | −13.29 | −58.29 |

Positive net values are conditional savings at the equipment bus. These hour limits assume observations remain available at every decision despite switching the log off between uses. Warm-up, opportunity timing and any conversion loads can erase that margin. A low-power intermittent log merits a measured trial. The clean vector case lost seven previously possible arrivals against the assist fallback. The paddlewheel kept 974 and lost 364. I would account for those losses separately even if an instrument met its energy target.

Changing sailing speed from 0.35 to 0.65 m/s, the clean vector comparison with the motor fallback saved 2.50 to 5.99 Wh per opportunity at those endpoints. The middle speed gave larger savings than either endpoint. Under the sail fallback at 0.35 m/s, the vector option used 3.50 Wh more per opportunity and reached 1,352 windows against 499. That is an energy cost for added visits.

The following rows pair counts inside the time and lateral limits with motor Wh per planned opportunity. They use the original 0.50 m/s assumption and motor fallback throughout.

| Condition | Unaided count / Wh | Paddlewheel count / Wh | Vector count / Wh |
| --- | ---: | ---: | ---: |
| Gain and yaw | 1338 / 6.50 | 1305 / 4.23 | 909 / 2.25 |
| Offset omitted | 1338 / 6.50 | 983 / 1.60 | 1346 / 0.04 |
| Under-read | 1338 / 6.50 | 643 / 0.97 | 676 / 0.10 |
| Log outage | 1338 / 6.50 | 1089 / 3.16 | 1347 / 2.12 |
| Varying flow | 809 / 6.86 | 630 / 3.29 | 1320 / 2.53 |

Most concerning is the gain and alignment case. The vector log still reports often, yet the number of usable arrivals falls to 909 from 1,345 when clean. Silent calibration error can cost more opportunities than an announced outage. A biased log can make a poor choice look efficient. I would monitor cross-track residuals against independent position fixes and flag changes in bias after turns or servicing before trusting the output.

## Energy and service break-even

At the inherited synthetic motor curve $P=40u^3$ with $u$ in m/s, 0.8 m/s draws 20.48 W at the equipment bus. Using a 90% discharge efficiency, the battery must supply the bus energy divided by 0.9. A two-hour measurement day is a power sensitivity only. The estimation comparison assumes the log has been on over the whole observation window. Duty cycling may remove useful data.

| Powered hours/day | Paddlewheel Wh/day, ceiling | Vector Wh/day, average | Motor minutes/day to offset each |
| ---: | ---: | ---: | ---: |
| 2 | 4.8 | 5.0 | 14.1 / 14.6 |
| 6 | 14.4 | 15.0 | 42.2 / 43.9 |
| 24 | 57.6 | 60.0 | 168.8 / 175.8 |

The corresponding full-day battery costs are 64.0 and 66.7 Wh. Neither number includes interfaces, cleaning, calibration or the effect of installation on hull resistance. For any power budget, the break-even sensor load is $P_{log}=20.48m/(60h)$ W, where $m$ is motor minutes actually avoided per day and $h$ is powered hours per day. Avoiding 15 motor minutes/day allows 0.213 W continuously or 0.853 W for six hours. With four launches per day and continuous logging the meter must save 14.4 or 15.0 Wh per launch to offset those reference loads. A log that enables a missed visit can still have scientific value even if it increases energy demand.

The following 28-day sensitivity combines cleaning with planned manual charge and service visits. Each such service resets the cleaning clock. The last day includes pickup. Insert extra visits only if an assumed maximum cleaning interval would otherwise be exceeded. No interval here represents observed fouling or sufficient battery endurance.

| Routine interval | Planned visits | Extra if clean daily | Extra if clean every 3 days | Extra if clean weekly |
| --- | ---: | ---: | ---: | ---: |
| 1 day | 28 | 0 | 0 | 0 |
| 3 days | 10 | 18 | 0 | 0 |
| 7 days | 4 | 24 | 8 | 0 |

For a weekly service plan, even a three-day cleaning requirement would triple the trip count. Record technician time, travel and concurrent work with the payload before assigning dollars. A fixed reference station may have its own visits. It receives no maintenance credit here.

## Reproduce

Run from the project root into a new directory.

```sh
uv run python -m tools.testing tests/tooling/runtime/test_water_speed_trade.py
uv run python -m reviews.sailing_loop.water_speed_trade --output build/analysis/sailing-loop/water-speed
uv run python -m reviews.sailing_loop.water_speed_retained build/analysis/sailing-loop/water-speed
```

The study saves the exact V2 jobs, compressed Rust traces and simulated log packets by index, the per-epoch decisions and scores, and a summary with explicit input/output fingerprints. Run `sail --browser --repeat build/analysis/sailing-loop/water-speed/batch.json --job-index 0` to inspect a source trajectory. Only offline replay adds a water log. [Regression checks](../../tests/tooling/runtime/test_water_speed_trade.py) exercise range, immersion, latency, stale data, lever correction, side slip, lost visits, service and CLI compatibility.

The 13 December 2026 run used OpenSysML `df402e904b2d227aef4718b908adcf3630241706` and the locked host release. Raw SHA-256 for the host executable is `20e5d49d551b79d3de237c69cc9e75a053ab75c0ebadf34a1bf9e3a5ad723516` and for the manifest is `c57db54ef1914a12088e16b8fbf4a27614b04f57bee4e2c1d4f9a76132d51d31`. The project’s LF-normalized digest inside the manifest gives `c6098bb944b2375de47d18fc200ab78aaf36ae6c9ae4cf89460f7bae29375e64` for the same executable and `098480988664567fbf555f3ed078ab746a7adddcbee381557e34b4876d87d69b` for the batch. The final command verifies the observation and summary digests, cross-checks gains and losses and emits the secondary results and their parent and script hashes without overwriting the original records.
