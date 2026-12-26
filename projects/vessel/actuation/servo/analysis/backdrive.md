# S1 wing backdrive test record

**Status — planned, no hardware data.** This procedure supports the [power-loss study](../../../assembly/analysis/integrated.md#power-loss-and-recapture). It confers no authority to energize an actuator. The [S1 motion inhibit](../cad/S1/README.md) remains in force. The [firmware module](../firmware/README.md) cannot supervise a test. Do not infer safe currents, permissible impact loads or a safe power-loss angle from simulation.

## Equipment and prerequisites

Identify the board revision, FIT1034 winding, encoder and output sensor, gearbox build and lubrication, loaded inertia, firmware revision and harness. Record the fixture drawing, calibrated instrument IDs and uncertainties, date, operator, supply and sink behavior and ambient temperature. Use an independently instrumented output encoder and torque transducer, three bidirectional phase probes, bus voltage and current acquisition, a winding temperature sensor and an instrumented compliant catcher. Capture the physical enable and permission signals separately, plus evidence of actual phase connection. A software command alone cannot establish a short.

Before loaded testing, resolve the [S1 brake bank, sensing and latch checks](../cad/S1/README.md#local-brake-and-energy-capture). Establish documented fixture-specific continuous and transient limits, overspeed and energy aborts, guarding and an independent means to remove drive and fixture energy. See [machine guarding](https://www.osha.gov/machine-guarding) and the [DRV8313 logic and protection behavior](https://www.ti.com/lit/ds/symlink/drv8313.pdf). The board resistor can absorb electrical energy but cannot hold the output. Secure the rotor and isolate sources before changing couplings. Do not use an uncontrolled collision with the travel stop as a test.

## Measurement matrix for a future released fixture

1. With the bridge isolated, establish sign conventions, encoder zero, load cell zero, lash, breakaway torque and running drag in both directions. Measure the free wing separately from the coupled assembly. Preserve low-speed data near reversal.
2. After independent authorization, compare continuous field-oriented control, intermittent correction and the mechanical reference under matched initial angle, rate, temperature and signed torque. Start unloaded. The simulated quarter and full 0.75 N·m loads and 1.45 rad/s speed are comparison points only where independently permitted. Record a stationary hold, then a separate moving case in both directions.
3. Capture exactly one falling permission edge per trace. Retain pre-trigger samples, actual bridge-disable latency, first shaft excursion, maximum speed, bus rise, phase currents, temperature and any catcher force. Record power interruption separately from permission loss. Do not restore permission in that run. Treat motion beyond fixture limits, re-enable, unexpected current, overheating or instrument saturation as stop conditions. Keep interrupted and missing cases visible.
4. Compare the raw switching captures against calibrated peak limits and the averaged trace against the same simulated initial state. Repeat with independent builds and a range of friction conditions before making a hardware decision. A missed sample, clipping, a catcher intervention or unknown torque makes the corresponding unrestricted trajectory inconclusive.

## Offline capture and reduction

```sh
uv run python -m projects.vessel.actuation.servo.analysis.backdrive build/analysis/SC-01/s1-dropout --prepare
uv run python -m projects.vessel.actuation.servo.analysis.backdrive build/analysis/SC-01/s1-dropout
```

Prepare a new directory per capture. Complete the blank metadata with the configuration and calibration references, UTC timestamp, SHA-256 of the retained original capture, maximum permitted interval in seconds and evidence kind (`physical` or `synthetic`). Retain the untouched instrument files separately. The reducer fingerprints its inputs but cannot authenticate instruments or the supplied original capture hash.

Use a common monotonic clock in seconds. Digital columns are 0 or 1. Angles are unwrapped output radians, speed is signed rad/s, positive torque increases angle, and positive bus current drains the source. Record SI units as named in the CSV header. Synchronize slow channels and document interpolation and bandwidth. Keep fast captures for switching peaks, enable sequencing and clipping checks. A slow log cannot bound those peaks.

Run the second command after recording. Review output JSON alongside raw waveforms. The first sampled low permission marks the cut. Drift is relative to the last pre-cut position. Sampled phase peaks and any post-cut enable or short are review flags. No result grants hardware acceptance or changes mission policy.
