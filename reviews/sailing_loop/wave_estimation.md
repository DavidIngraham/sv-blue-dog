# How much vertical motion can the boat predict?

[Trial profile](../../models/verification-system/wave-estimation.sysml) · [Observer](../../packages/sailing/src/wave.rs) · [Paired tests](../../packages/sailing/tests/wave.rs) · [V2 baseline](heave.md)

An accelerometer on the boat measures its response to wind, waves and turns. The useful question is how well the controller can recover the motion of the centre of gravity (CG), including the next half second. One boat's heave cannot identify the direction, phase or arrival time of an incoming wave train. The trial supplies no such forecast to navigation or safety.

**Keep this as an experiment.** For a five-second input the trial reduced the phase lead from 65° to 2.5°, but recovered only half the motion amplitude. A smaller estimate can make the economy controller judge conditions quiet too early. A second concern is the increase in apparent motion when the CG is stationary. Mission comparisons and independent motion records matter as much as phase.

## Reproduce

Run these from the project root with the [usual setup](../../README.md). Use a new output directory for each voyage.

```sh
uv run python -m tools.boat_analysis.cli sail rough --swell --navigation mems --policy economy --estimation-trial --replay --output build/analysis/sailing-loop/wave-trial
cd packages/sailing
cargo test --locked --test wave -- --nocapture
cargo build --locked --release --no-default-features --features board,economy,estimation-trial --bin u575 --target thumbv8m.main-none-eabihf
```

Omit `--estimation-trial` to retain the existing MEMS navigation and three-pole heave filter. The option also enables current inference and, on predictive and economy policies, the new traffic tracker. A paired closed-loop difference may therefore come from several changes. The wave tests isolate vertical motion using identical V2 packets for both controllers.

## What the observer knows

The [shared receiver](../../packages/sailing/src/observation.rs) accepts the established MEMS channels and their original delays. The navigation filter removes estimated gravity, bias and rotational motion at the instrument offset. Its upward CG acceleration drives the observer at the inertial capture time. There is no input for a known sea state or wave frequency. The independent [scorer](../../packages/sailing/src/river/heave.rs) compares the estimated displacement about a local mean with motion relative to the still-water CG level. Changes in static draft remain a source of error against that reference.

The baseline removes constant bias with a three-pole filter. At a five-second period it leads actual displacement by about 65 degrees in the analytic test. The alternative models several overlapping bands of motion. [Research on discrete-time heave filtering](https://www.sciencedirect.com/science/article/pii/S0029801823006248) motivates estimating a superposition of motions. [Foreman-Mackey and colleagues](https://arxiv.org/abs/1703.09710) describe the covariance of stochastic damped oscillators. The three bands and their parameters here are engineering assumptions for this boat.

For each mode let $z$ denote displacement, $v$ velocity and $f$ a random forcing acceleration. With angular frequency $\omega=2\pi/T$, damping ratio $\zeta$ and decay rate $\gamma=2\omega$,

$$
\dot z=v,\qquad \dot v=-\omega^2z-2\zeta\omega v+f,\qquad df=-\gamma f\,dt+\sqrt{q}\,dW.
$$

The compiled periods are 5.5, 2.5 and 1.1 seconds. The model exports the damping and stationary displacement deviations. The observer sets $q$ implicitly by solving for the stationary covariance $P_\infty$ at that deviation. It propagates the exact linear transition $F$ over each capture interval and adds process covariance $P_\infty-FP_\infty F^\mathsf{T}$. All cross-covariances are retained.

The acceleration observation is $\sum \dot v+b$, where $b$ is a residual bias with a random walk. A scalar Kalman update corrects all modes together. A separate state copies $\sum v$ and its covariance at the nominal 500 ms satellite navigation (GNSS) capture boundary. Further acceleration updates condition this state until the corresponding delayed vertical velocity arrives. Only a GNSS update accepted by navigation at the matching capture can correct it. The correction contributes to the next inertial readout. Missing or unmatched fixes provide no velocity correction. This avoids treating a delayed reading as a current one. Residual correlations with the navigation solution still require calibration.

The trial reports $\sum z$ and its conditional standard deviation. A second propagation over 500 ms, including future forcing uncertainty, gives the local response prediction. `encounter.at_ms` is the IMU capture, `through_ms` is the exact target time. Transport and scheduling consume part of that horizon before guidance sees the estimate. `period_s` labels the model component with the largest $z^2+(v/\omega)^2$ and carries no claim about a dominant incident sea period.

Six seconds of continuous motion data are required after acquisition. A gap above 100 ms, invalid observation, loss of navigation alignment or excessive tilt interrupts acquisition. The current heave expires after 150 ms. The [economy controller](../../packages/sailing/src/energy.rs) needs new valid samples to establish quiet conditions. The numerical prediction carries no actuator authority. Missing heave alone causes no new mission abort.

## What changed on identical observations?

The [paired test](../../packages/sailing/tests/wave.rs) prescribes 0.10 m sinusoidal displacement, simultaneous roll and pitch, the V2 sensor offset, triangular sensor noise and a 0.03 m/s² accelerometer bias along body up. It sends both receivers the same inertial, magnetic and satellite packets with 30, 100 and 200 ms delays respectively. Acquisition is excluded for the first 20 s. Root mean square (RMS) error uses every subsequent 20 Hz inertial capture in 84 s for the two shorter periods and 90 s otherwise. The mixed case uses separate noise and three off-grid components of 25, 41 and 16 mm at periods 5.90, 2.22 and 1.54 s. These analytic fixtures isolate vessel motion independently of the simulated sea.

| Input | Matched / available | RMS error, mm, baseline → trial | Gain, baseline → trial | Phase lead, degrees, baseline → trial | 500 ms RMS error, mm, hold → forecast |
|---|---:|---:|---:|---:|---:|
| 2.4 s | 1,680 / 1,680 | 38.85 → 25.98 | 0.944 → 0.787 | 32.45 → −11.14 | 88.72 → 33.91 |
| 2.8 s | 1,680 / 1,680 | 44.81 → 27.34 | 0.930 → 0.704 | 37.92 → −2.90 | 71.07 → 34.32 |
| 5.0 s | 1,800 / 1,800 | 69.79 → 38.84 | 0.807 → 0.506 | 65.04 → 2.45 | 48.45 → 44.54 |
| Mixed | 1,800 / 1,800 | 24.47 → 19.90 | — | — | 47.11 → 22.70 |

Gain and phase come from projection onto sine and cosine over whole cycles. Negative lead means lag. The forecast comparison holds the trial's latest displacement unchanged for half a second. Both present displacement and forecast fell within their respective two-standard-deviation intervals at all 6,960 captures. Such broad intervals on correlated, idealized samples leave uncertainty calibration open.

The separate zero-heave test keeps the rotations and noise. Before the disturbance the baseline and trial peak errors were 8 and 29 mm. A single 50 ms, 10 m/s² acceleration spike gave 222 and 154 mm peaks. The trial still reached 46 mm error in the window 8–10 s after the spike. A subsequent sustained 0.05 m/s² bias step gave 57 and 47 mm peaks, with 24 mm trial peak at 8–10 s. A 500 ms inertial outage then suppressed the prediction through reacquisition. These results argue for characterizing vibration and step response at the actual mounting point.

## Reading simulation evidence

`metrics.heave` compares matched CG positions. The [forecast scorer](../../packages/sailing/src/river/forecast.rs) records a prediction before observing its target. `metrics.forecast` reports RMS error against future CG position, the error from holding the current estimate, the count within two model standard deviations and the matched denominator. Unavailable and repeated estimates and predictions still pending at termination are separate. Coverage measures the observed fraction inside the interval. It is not a calibrated probability.

## Embedded cost and diagnostics

The [STM32 bench](../../packages/sailing/src/u575.rs) uses the same trial with the separate build feature. These are Cortex-M33 release links with Rust 1.99.0, target `thumbv8m.main-none-eabihf`. Flash counts the vector table, text and read-only data. Static RAM includes the controller, command mailbox and bench state.

| Build features | Flash bytes | Static RAM bytes | Visible direct-call stack estimate, bytes |
|---|---:|---:|---:|
| `board` | 108,944 | 16,332 | 9,384 |
| `board,economy` | 108,440 | 16,332 | 9,384 |
| `board,economy,estimation-trial` | 109,744 | 16,392 | 9,616 |

The earlier MEMS default build used 74,352 flash and 11,900 static RAM bytes. Even the current default reserves space and links code for the shared estimator family and its histories. That costs 34,592 flash and 4,432 static RAM bytes before selecting the trial. This study leaves that cost in place. The bench feature selects the observer at construction and adds a debugger readout. The default still uses the three-pole estimator.

The trial's static allocation includes 14,192 bytes for the controller. The longest visible direct path ran through the control loop, controller step, return guidance and trigonometric argument reduction. Its estimated 9,616 stack bytes are below the existing 16 KiB linker allowance. Indirect calls, interrupt stacking and measured high-water levels remain open. A 4 MHz clock offers 400,000 cycles per 100 ms grant. No processor timing or power measurement was made.

Read `BLUE_ESTIMATE` only with the debugger halted. Words 0–3 identify the layout version, grant time, validity bits (navigation 1, heave and prediction 2, current 4) and navigation sample time. Words 4–9 give heave time, displacement and deviation, prediction target time, displacement and deviation. Words 10–13 give current time, east and north velocity and deviation. Words 14–15 give the track count and capture alignment flag. Times are boot milliseconds. Real quantities use single-precision float bits in metres or metres per second. Unavailable fields have no physical meaning. The output is isolated from the command mailbox.

The 2026-12-13 focused build used the shared checkout based on `3fc05bf1ea4230164ba48e2dda79c2dee699fbcd` with local changes. All 59 Rust tests passed, including two checks of the revised traffic steering. The separate motion tests reproduced the original numbers. Local maps, disassembly, source and binary hashes and test output are in `build/analysis/sailing-loop/estimation-link-revised`. The earlier 57-test build before that steering change remains in `build/analysis/sailing-loop/estimation-link`. SHA-256 identifies the revised trial inputs and outputs below.

| Artifact | SHA-256 |
|---|---|
| SysML profile | `7cdf7843c5b9e21d798e88f3a9a742a863c6f0ec814e356c8265be583eab76c5` |
| Observer | `e22ace0c66346a1db4c3c34a7a1982158462e13e77941527dde64d718a2d8d51` |
| Paired test | `ff84db04e773021110be092fb948eb7b4fc7b4373d93a1cca1b79551a0a91f2d` |
| STM32 trial ELF | `6a767a40a7116c4c56325ed318b1932298ba9b32a1b347060e0b66432cef8e1c` |
| WebAssembly | `def159bd46b14870c541d5ba38206f65b0be9b86d2966bdccb476c4bab201738` |
| Linux host | `67dfa13899e4bbccc64bb137474f3c1863ad3de4371eb5f7cf4dbb26b81eff4a` |

## What evidence is missing?

Before operational use, collect synchronized inertial, GNSS and independent CG motion logs. Measure sensor alignment, delay and bias first. Fit modal periods, dispersion and residual noise on separate motion records, then hold out new turns, sea states and vessel loads to assess phase, amplitude, timing and interval coverage. No bench or simulated result establishes on-water uncertainty coverage.
