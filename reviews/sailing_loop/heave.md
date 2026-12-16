# Can acceleration reveal how the research boat moves?

[Navigation model](../../models/verification-system/mems-navigation.sysml) · [Heave contract](../../models/verification-system/heave-estimation.sysml) · [Rust estimator](../../packages/sailing/src/navigation.rs) · [Paired study](mems_navigation.py)

## Reproduce the comparison

Use the [sailing package setup](../../packages/sailing/README.md) and run from the repository root. Choose fresh output directories. Omit `--browser` for an entirely native run.

```sh
uv run python -m tools.boat_analysis.cli sail rough --swell --seed 324841 --browser --output build/analysis/mems-live
uv run python -m tools.boat_analysis.cli sail rough --swell --seed 324841 --output build/analysis/mems-rough
uv run python -m tools.boat_analysis.cli sail --repeat build/analysis/mems-rough/batch.json --output build/analysis/mems-check
uv run python -m tools.boat_analysis.cli sail straight --imu-gap-ms 8000 200 --output build/analysis/mems-gap
uv run python -m tools.boat_analysis.cli sail rough --navigation legacy --swell --seed 324841 --output build/analysis/v1-rough
uv run python -m reviews.sailing_loop.mems_navigation --workers 6 --output build/analysis/mems-pairs
uv run python -m tools.testing tests/tooling/runtime/test_mems_navigation.py tests/tooling/runtime/test_sailing_loop.py
```

New native and browser voyages use `--navigation mems`. The original searches, `wing-feedback` actuator comparison and archived wave mode retain V1 by default. A saved job with no navigation field keeps the original V1 transport. The current V1 path includes the new heave filter and timing checks. Keep historical results with their original source fingerprints. A native repeat checks every job, metric and trace against adjacent results and fails on any difference. Use `--browser --repeat ... --job-index N` to inspect one saved JONSWAP input with the current software.

## What the sensors supply

The [shared installation](../../models/configurations/installation-shared.sysml) names a BMI088 inertial unit, IST8310 magnetometer and MAX-M10S satellite receiver. The virtual instruments use these as design references. Their actual mounting, magnetic environment, latency, calibration and noise spectra require measurements. A microelectromechanical sensor (MEMS) measures angular rate or specific force. The platform delivers a vector in physical units after scaling and conditioning.

| Packet V2 | Frequency and transport delay | Values in order |
|---|---|---|
| Inertial, channel 1 | 20 Hz, 30 ms | Angular rate in rad/s then specific force in m/s², each forward, left, up |
| Magnetic, channel 5 | 5 Hz, 100 ms | Magnetic field in µT, forward, left, up |
| Satellite navigation, channel 0 | 2 Hz, 200 ms | East and north position, east and north velocity, up position, up velocity in m and m/s |

The receiver checks version, boot epoch, sequence and capture and delivery times in milliseconds. The world frame is east, north, up. Reversing body Y and Z converts the forward-right-down simulation interface to the internal forward-left-up frame. The [sensor adapter](../../packages/sailing/src/river/mems.rs) offsets the inertial unit 8 cm forward and 4 cm up from the centre of gravity (CG). V2 evaluates loads at capture. V1 uses the preceding integration midpoint for vertical acceleration, retaining a half-step timing approximation. With body-to-world rotation $R$, lever arm $r$, angular rate $\omega$ and gravity vector $g$ pointing down, its ideal specific force is

$$
f = R^T(a_{CG}-g) + \dot\omega \times r + \omega \times (\omega \times r).
$$

The simulated [BMI088](https://www.bosch-sensortec.com/en/products/motion-sensors/imus/bmi088) uses 16-bit quantization at ±3 g and ±2,000°/s. The [IST8310 data sheet, §4.4](https://prod-parts-data.s3.amazonaws.com/iST8310/datasheet/1_IST8310Datasheet3DMagneticSensors.pdf#page=10) gives 0.3 µT per count and ranges of ±1,600 µT in X and Y and ±2,500 µT in Z. Saturation marks a packet invalid. The field [5, 18, −48] µT in world axes is synthetic. The satellite position refers directly to CG. The study omits antenna motion relative to CG and multipath.

`BlueDogMemsNavigation::Inputs` supplies the job’s sensor parameters. Independent seeded triangular disturbances model residual white noise, initial accelerometer and gyro bias and drifting offsets. For example, the acceleration white-noise half width is 0.08 m/s² and starting bias half width is 0.04 m/s² at unit scenario noise. Bosch quotes typical lifetime zero offsets of ±20 mg and ±1°/s. The smaller simulated bias assumes prior calibration. The selected residuals need logs after mounting, filtering and rate conversion. Manufacturer noise densities alone cannot establish those residuals.

## What navigation estimates

The extended Kalman filter propagates position, velocity, quaternion orientation and two bias vectors from the inertial packets. It removes the estimated lever-arm terms, rotates specific force into world axes and restores gravity. A 15 × 15 covariance tracks the coupled errors, including three small orientation errors in body axes. The [local rotation error formulation](https://arxiv.org/abs/1711.02508) explains how a right-multiplied quaternion correction and covariance reset work. The filter tests magnetic magnitude and normalized innovation before using aiding data. Eight inertial samples support correction at a delayed observation’s capture time and replay toward the present. An unmatched sample cannot correct the present as if just observed.

`BlueDogMemsNavigation::Filter` records the firmware assumptions. The regression checks them against the compiled `trace.filter_profile`. The sensor error realizations remain private to the simulator. The V1 alternative receives noisy solved angles and vertical acceleration already corrected for gravity at CG. The two observation suites differ, so the comparison tests the complete navigation paths. It cannot isolate the benefit of the filter algorithm.

## Why a usable estimate can lead the hull

[Heave](../../packages/sailing/src/observation.rs) is the upward displacement of CG about its local mean. A separate causal filter uses each new accepted vertical acceleration once. The earlier damped integrator obeyed $\ddot h+1.2\dot h+0.6h=a_z$, so a steady 0.03 m/s² offset created a false 5 cm displacement. The trial transfer from acceleration to displacement is $H(s)=s/(s+0.5)^3$. Three leaky integrations use the trapezoidal rule with actual capture intervals. The zero at zero frequency removes sustained bias after a transient. Long-period motion is attenuated and can appear early. [Richter and colleagues](https://doi.org/10.3182/20140824-6-ZA-1003.00111) discuss the importance of phase error for real-time heave estimation.

Run `cargo test --locked heave -- --nocapture` in `packages/sailing`. The synthetic comparison uses 10 cm sinusoidal motion, independent roll and pitch, a 0.03 m/s² acceleration offset and 20 Hz input. The settled response at 2.4 s period has amplitude 9.45 cm and phase lead 32.4°. At 5 s it has amplitude 8.02 cm and lead 65.1°. A 0.05 m/s² bias step leaves the trial more than 1 cm from zero as late as 11.6 s after the step. A single 10 m/s² spike can extend that excursion to 15.35 s, compared with 5.7 s for the earlier filter. The 1 cm band describes that test alone.

Six seconds of continuous input permit a heave readout. A capture gap over 100 ms restarts acquisition. An estimate expires after 150 ms. Invalid inertial data, excessive tilt or loss of alignment also interrupt acquisition. The [economy controller](../../packages/sailing/src/energy.rs) needs new valid readings before reducing corrections. Unavailable heave alone carries no new mission-abort rule. Timing and frequency response preclude treating heave alone as a wave-arrival forecast.

## How to read the scores

- `metrics.guidance_error` compares both paths at each control grant using the estimate available to steering. It includes latency and any position extrapolation. A held but usable state contributes again if steering consumes it again.
- `metrics.navigation` compares only MEMS states at their matched inertial capture times. It reports angular errors in radians, including the shortest rotation between orientations.
- `metrics.heave` version 2 compares each distinct usable estimate at its exact capture with world CG height minus the configured still-water CG height. A shift in mean draft remains in the residual. `heave_rmse_m` aliases the synchronized root mean square error. Older unversioned figures used grant-time truth after a fixed wait and cannot be pooled with these.
- A grant without a usable estimate remains in the availability counts. A repeated capture or missing exact truth cannot generate a new synchronized comparison. Errors are absent with zero matches. The study pools squared errors by matched sample count.

The [paired study](mems_navigation.py) binds the same NR-01-W105 wing, 1.45 rad/s actuator, economy policy, energy model and 10 ms integration step to both paths. It assigns independent weather seeds starting at 274877972785. Each draw crosses two mirror directions and both aerodynamic assumptions. Twenty ordinary draws include rough water, twelve traffic draws combine reduced visibility and swell, and four fault draws cover jam, lost fixes, missed scans and simultaneous failures. Counts include early exits. Seed counts describe the independent weather draws, while mirrored and paired cases share conditions. Drives use total bus energy divided by total elapsed time. A retrieval request is not a recovery demonstration.

Use `index.json` to find the paired indices in `batch.json`, `results.json` for all observations, `summary.json` for case and bracket breakdowns, and `provenance.json` for the model, source, binary and artifact fingerprints. Before selecting instruments, synchronize a surveyed motion reference with raw packets over quiet water, turns and waves, then repeat with powered drives and magnetic interference. Separate calibration from validation records and test loss, reset and reacquisition on the installed controller.

## Held-out results on NR-01-W105

Both software paths used the same energy-aware policy. The figures below are simulated. The control-time error compares the two navigation paths as steering saw them. The heave error compares each to the hull at the estimate’s own capture time. RMS means root mean square.

| Result | Ordinary V1 | Ordinary MEMS | Traffic V1 | Traffic MEMS |
|---|---:|---:|---:|---:|
| Reached finish | 479/480 | 480/480 | 230/240 | 233/240 |
| Upwind finishes | 79/80 | 80/80 | 38/48 | 41/48 |
| All sampling locations | 445 | 445 | 237 | 238 |
| Eligible instants / scheduled | 18,939/21,465 | 19,132/21,650 | 11,764/13,390 | 11,847/13,420 |
| Mean longest gap including remaining horizon (s) | 97.94 | 97.15 | 84.60 | 84.33 |
| Combined drive demand (W) | 1.0208 | 1.0133 | 0.9876 | 0.9768 |
| Upwind drive demand (W) | 0.8876 | 0.8883 | 0.9728 | 0.9677 |
| Minimum reserve margin (Wh) | 1,386.10 | 1,385.95 | 1,385.80 | 1,385.80 |
| Mean per-run cross-track RMS (m) | 2.35 | 2.35 | 4.98 | 5.00 |
| Grant-time horizontal position RMS (cm) | 22.0 | 10.5 | 22.0 | 10.0 |
| Grant-time horizontal velocity RMS (cm/s) | 6.74 | 4.01 | 7.38 | 3.95 |
| Grant-time yaw RMS (degrees) | 0.430 | 0.601 | 0.553 | 0.651 |
| Heave RMS (mm) | 16.0 | 16.1 | 31.8 | 32.0 |
| Matched heave samples / grants | 395,335/424,615 | 397,878/428,268 | 250,732/265,372 | 250,607/265,827 |
| Closest vessel clearance (m) | 6.25 | 6.57 | 2.85 | 2.85 |
| Passes within 5 m | 0 | 0 | 22 | 21 |

The primary path roughly halved horizontal error and increased yaw error at the steering interface. At matching inertial capture times, MEMS three-dimensional position RMS was 18.3 cm on ordinary routes and 18.0 cm in traffic. Orientation RMS was 0.506° and 0.453° respectively. There were 427,158 and 265,247 valid matched navigation estimates. No synchronized comparison lacked exact truth or reused a capture.

**Sampling and drive demand.** All eight ordinary runs that lost previously visited cells occurred in rough water. The primary path visited all cells on 45/80 rough runs versus 46/80 for V1. Rough-water heave RMS rose from 38.8 to 40.9 mm, and the primary drives averaged 2.42 W there. Across all ordinary cases 48 pairs had longer gaps. Across traffic cases no location was lost and 25 pairs had longer gaps. Availability at a modeled instant does not demonstrate a valid water sample.

**Traffic.** Neither arm collided. Every close approach occurred when the other boat overtook Blue Dog. On difficult upwind intercepts the primary path completed all 24 nominal wing cases and 17 of 24 adverse cases. All seven timeouts were in the adverse bracket. This leaves 85.4% overall on that encounter, below 90%. About 75% of ordinary and 73% of traffic control instants used the directly supported aerodynamic regime. The remainder used blended or extrapolated behavior.

**Faults.** Both arms requested retrieval in 48/48 loss-of-input runs and 5/16 jams. In one matched jam the primary path lost a request and in another it gained one. Eleven jams per arm ended in a finish without a request. The primary path lost previously visited cells in two jam cases. Fault runs are excluded from route power averages. Combined actuation averaged 4.07 W with V1 and 4.12 W with MEMS in this separate block. Heave coverage fell from 20,441/24,345 V1 grants to 15,527/24,391 MEMS grants because the inertial solution depends on valid aiding. Errors computed on these different subsets are not evidence of improved fault tolerance.

## Software cost and provenance

On the host, control calls averaged 0.79 µs with V1 and 5.97 µs with MEMS on ordinary routes. Traffic calls averaged 0.92 and 6.43 µs respectively. The model still charges the same compute-power assumption. Measure installed CPU duty and current before attributing any electrical saving to navigation.

In the original MEMS comparison on 13 December 2026, the [STM32U575 bench](../../packages/sailing/src/u575.rs) linked 74,352 bytes of vector table, text and read-only data for the default fixture and 75,216 bytes with economy enabled. Each used 11,900 bytes of static RAM, including 9,760 bytes for the controller. The longest direct call path inspected in that economy disassembly used approximately 8,176 stack bytes. The [build with selectable estimates](wave_estimation.md) has a larger footprint even with the experimental option disabled. Direct call paths omit interrupt and indirect-call headroom. Neither stack high-water level nor the 100 ms control deadline has been measured on hardware. A 4 MHz bench clock would give 400,000 cycles per grant.

The local run used Rust 1.99.0 on x86-64 Linux and OpenSysML revision `df402e904b2d227aef4718b908adcf3630241706`. The batch SHA-256 was `36d7166606e6548f1bd4faf104762dde8b58513f1734ae4344c7f492855c7653`. The release runner SHA-256 was `97bf56c05cc0583c776954e0cec30c1c75b305dade34b80eb7830227884c03c2`. Two runs produced identical jobs and metrics for all 1,568 attempts. Host timing varies by run and is excluded from deterministic replay checks.
