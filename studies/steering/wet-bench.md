# Wind immediately before a missed passage

**Question.** Would the readings used by the corrected sailing estimator survive the W1 diagnostic connection to the vessel computer? Could a dry test detect the first loss of usable wind and show what happened to the two shaft requests?

I replayed eight short intervals from the [frozen solver](first-freeze.json) without changing the steering rules or the sensor profile. This [capture](wet-control.json) covers a 40 m target east of the Hood River Bridge start with dispatch at 8 s. Each science case has a matching blank-platform case. Clocks start at the launch trial origin. The first pair ends at 9.5 s and the others at 12 s. The [extraction](wet_control.py) checks the original trace around dispatch. [Rust assertions](../../projects/vessel/avionics/controller/firmware/tests/wetting.rs) exercise the real command parser, diagnostic decoder, VC1 receiver and a separate no-output control series. The inputs contain **simulated** transit delays and path velocities. No measured echo, analog waveform, water film, radio transfer, energy or board timing is available.

## What can pass?

The [installed-head model](../../models/analyses/installed-head-trial.sysml) identifies a proposed diagnostic for W1G. On the board, commands 2/18 return a conventional combined vector. Commands 7/23 request the extra path data in the normal or swapped receiver order. Both pairs use the [same measurement operation](../../projects/vessel/sensors/wind/firmware/src/main.rs). An error returns the 32-byte header with zeroed vector fields and no diagnostic payload. The [signal processor](../../projects/vessel/sensors/wind/firmware/src/dsp.rs) can refit interfering echoes after disagreement. That operation needs raw signals. An injected decoder challenge cannot recover what the refit would do.

I constructed a best-case 60-byte diagnostic for each recorded set of four paths with both receiver orders, success asserted, valid checksums and an exact clock map. That tests **necessary** interface conditions. It cannot authorize a packet that the model rejected. A real head may suppress a candidate or produce different fitted values. The [reader](../../projects/vessel/sensors/wind/firmware/src/wire.rs) checks signed velocities in m/s, reciprocal spread and peak delay in µs, valid status and the 0.40 m/s maximum difference between parallel paths. Its two combined header components are averages of the first and last pair respectively. With means u and v, the local head-plane horizontal vector is `[(u+v)/√2, (v−u)/√2]`. The test verifies this transformation, recomputes spread and peak from eight delays and checks both arrival time and preserved first-shot time. None of these vectors is a meteorological wind direction.

The ordered path pairs are AC, DB, AD and CB, with shot order A, C, B, D and two receiver channels. Recorded delays are grouped by reciprocal pair, forward then reverse. The [simulation](../../projects/simulation/src/river/integrated.rs) applies atmospheric shear to the true wind, adds body translation and rotation at the mast, rotates to the wing frame, projects through the local airflow model and adds echo error. In corrected mode it postpones the disagreement check. The [estimator](../../libraries/autonomy/src/sonic.rs) uses attitude, shaft rate, the path model and angular timing to compare residuals after compensation. The diagnostic reader sees the **raw** disagreement earlier. A frame can meet the residual check but fail the wire check.

| Conditions | Fit | Attempts | Modeled head passed | Also wire eligible | Solver accepted | Accepted and wire eligible |
|---|---|---:|---:|---:|---:|---:|
| Nominal 4201 | Science | 29 | 26 | 24 | 23 | 23 |
| Nominal 4201 | Blank | 29 | 26 | 23 | 23 | 22 |
| Nominal 4203 | Science | 35 | 35 | 35 | 33 | 33 |
| Nominal 4203 | Blank | 35 | 35 | 35 | 33 | 33 |
| Nominal 4204 | Science | 37 | 37 | 33 | 34 | 30 |
| Nominal 4204 | Blank | 37 | 37 | 37 | 35 | 35 |
| Calm 4201 | Science | 34 | 34 | 33 | 32 | 31 |
| Calm 4201 | Blank | 35 | 35 | 35 | 33 | 33 |
| Total | Both | 271 | 265 | 255 | 246 | 240 |

The last two columns use the solver's accepted capture time at the following 100 ms grant. Six final attempts have no following grant in the retained interval. Their outcome is unknown. The two acceptance columns are separate tests of the same observations. **Six** solver solutions do not pass the diagnostic reader. Four were in nominal science 4204, starting at 4.2 s. One occurred in nominal blank 4201 at 9.4 s and one in calm science 4201 at 11.2 s. None of those counts proves wetting was the sole cause.

- Nominal 4201 retained the 7.4 s capture on both fits. At 7.8 s both saw 0.3125 µs spread above the 0.28 µs bound. At 8.2 s the science fit failed again, while the blank passed the model’s first stage but had 0.520 m/s raw disagreement. At 8.4 s both first-stage results passed with 0.25 µs spread yet had about 1.04 m/s raw disagreement. Neither became a fresh solution.
- Wind became unavailable on the 8.5 s grant. Both solver records regained a valid estimate at 9.5 s from a 9.4 s capture and remained in retrieval. Five consecutive captures failed the combined head and wire checks in science and six in blank. The blank's apparent recovery would still fail the diagnostic test. No later recovery is observed in that interval.
- Holding the **same attempt times** and retaining only recorded solutions also passing the wire would introduce an additional unavailable interval from 8.3 to 8.7 s in science 4204. There is no closed-loop trajectory claim in this subtraction. Removing an observation can change retries, heading, exposure and subsequent captures.

The separate [wave and diagnostic matrix](navigation.md) and [paired sensitivity](passive.json) rerun the controller with a simulated raw disagreement gate before compensation. In the dry-calm comparison no case out of 120 completed with that gate, versus 111 under the corrected model. This is a sensitivity to one necessary measurement condition. It cannot reproduce every bit of the head firmware, its echo refit or the wire. Reducing wetting alone cannot be assumed to fix the raw-frame disagreement. The [104-trajectory decomposition](path-effects.json) points to differences between the assumed flow at paired paths. Compare synchronized physical shot and refit evidence before selecting a correction location or changing either limit.

## Timing and energy

The [pinned trial binding](head-fit.json) and [generated clock constants](../../projects/simulation/src/river/head_schedule.rs) specify a 200 ms minimum separation and at most three attempts in a rolling 1,000 ms. The test checks each capture window independently, including failed attempts. A fourth at 999 ms fails the limit. At 1,000 ms the oldest slot rolls out. Count head commands, including rejected samples, independently of successful reports or controller restarts.

| Quantity | Bound used in this screen |
|---|---|
| Command and reply | 3 and 60 bytes, ten bits per byte. The model allows 5.46875 ms total serial time. |
| First and final shot | 2.1 and 11.1 ms after the W1 start timestamp. The last ADC block needs another 1.024 ms. |
| Diagnostic at the maximum allowed DSP count | 480,000 cycles at the assumed 80 MHz. The first possible complete reply is 23.329 ms from the W1 timestamp, excluding entry delay. Relative to the first shot this is 21.229 ms, so the test rejects 21 ms and accepts 22 ms in this exact millisecond fixture. |
| Planning budget | 0.5 ms wake + 14 ms acquisition + 6 ms processing + modeled serial time = 25.96875 ms. The remaining 74.03125 ms before 100 ms is shared by unmodeled wake, bridge, scheduling and delivery delays. |
| Freshness | The VC1 decoder accepted the valid test diagnostic at 100, 300 and 1,000 ms age. It rejected 1,001 and 1,100 ms, repeats and wrong boots. Loss of calibration or invalid time also removes eligibility. |
| Head planning power | 1.38825775 mJ per attempted diagnostic, plus 0.150 mW modeled idle. At the cap this totals 4.31477325 mW against 5 mW. The 0.060 W vessel provision is a separate planning allowance. Neither wake nor idle was measured. |

By the first 4201 loss, 26 attempts cost 36.095 mJ in the model, including rejected shots. An actual rejected exchange may be shorter. Prove that on a current trace before taking credit.

## Inhibited VC1 path

The independent dry rig uses stationary navigation, a verified test supply, a synthetic earlier good frame at 7.05 s and the retained science 4201 paths at 7.4 s delivered at 7.5 s. A no-output [VC1 bench](../../projects/vessel/avionics/controller/firmware/README.md) assembles the real packets, calls the sailing controller and checks both diagnostic axis requests. It has no armed motor outputs. Its time origin is translated to align the grants. It does not reproduce the boat's trajectory.

| Injection after the good frame | Last grant with dry requests | First Retrieve grant |
|---|---:|---:|
| No further usable frame arrives | 8.4 s | 8.5 s |
| A 32-byte DISAGREE header arrives after the 7.8 s attempt | 7.8 s | 7.9 s |
| Corrupt checksum or replay of the last success | 7.8 s | 7.9 s |
| New reading absent and a 300 ms old supply sample supplied | 7.8 s | 7.9 s |

Silence retained only the original time of the last valid estimate up to the existing limit. The bench explicitly treats a delivered bad packet as loss of integrity. The solver may omit an unusable observation entirely. **This distinction changes request timing by 600 ms here.** In all five injections the requests disappeared, the first loss persisted and boot 2 could not rearm. A later good acoustic return in the separately recorded solver did not clear the retrieval latch.

## Repeat and qualify

Run `cargo test --release --locked -p blue-vc1-bench --features host --test wetting` at the repository root. To collect the JSON observations set `BLUE_WET_REPORT` to an absolute writable file in an existing analysis directory. The [combined collector](rust_evidence.py) checks the model, firmware, source, solver and evidence identities. See `wet_diagnostics` in the [retained results](rust/results.json) and the [full command sequence](rust-baseline.md#repeat-and-inspect). The standalone test reads the fixed capture and needs no physical devices.

For a separately approved isolated rig, use the actual mast, loom and rotary connection. Use a dry reference, a controlled wetting episode, drainage and recovery at fixed air conditions. Repeat across mast angles and controlled motion at matched airflow. Record independent airflow and attitude references with their uncertainty. Keep motor power isolated. Do not extrapolate acoustic recovery into authority to resume a mission.

1. Record configuration, unit, calibration revision and validity, command, controller boot, head boot, serial, clock map, drift bound and observed transport ordering. Keep the original capture clock through retries and interruptions.
2. Record the wake trigger, command completion, first launch, all four shot times, ADC completion and missing samples, processing cycles, status bits, both checksums, edge pairs, peak, spread, direct and refitted signals, shaft, attitude, receiver time, solution time and decision grant. Retain raw ADC data when possible. A missing response, an error header and a failed onboard inversion are different observations.
3. Measure idle and wake current, supply voltage, rail age, and integrated energy per attempt and in each rolling window. Test lost, corrupted and delayed replies, a stale supply, a reset during an outstanding response, and persistent wetting. Keep the original rolling budget through the interruption.
4. Record first rejected attempt, last accepted capture, first unavailable grant, last shaft request, retrieval latch, recovery of fresh estimates, and any physical intervention with separate timestamps. Check status, first-loss journal and both output inhibits after restart. Stop at an unexplained permission, clock ambiguity, unbounded retry, stale value presented as current or request after inhibition.

Before commissioning, compare command-to-wire and wire-to-decision distributions, quality flags and physical wind error against [the wind requirements](../../models/vehicle/requirements/wind.sysml). The priorities are synchronized wet-head waveforms and a decision on how diagnostic rejection differs from missing data. The frozen trial score and both rejection rules remain unchanged.
