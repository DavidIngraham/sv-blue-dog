# N1 interrupted-update and receiver bench

The question is whether the mast node can return to fresh two-channel service after an interrupted trial and keep processing every radio buffer within 4.096 ms. The [boot service](../../../../../libraries/boot/README.md) and [receiver kernels](../firmware/README.md) are prototypes. This is a fixture contract and a planned hardware procedure. The rehearsal exercises message order and validation only.

## Prepare

Run the acquisition and ARM reproduction steps in the receiver notes. Run `uv run python -m projects.vessel.sensors.ais.analysis.bench` to rehearse without equipment. Logs under build/analysis/n1/bench-*.json distinguish rehearsals from fixture runs. Rehearsal measurements are invented protocol inputs with no engineering use.

The fixture must control a current-limited switched J2 supply, an isolated conducted signal source and an independent timing and power recorder. Check the [board and probe map](../cad/n1/README.md) first. Keep the transmitter disabled, disconnect antennas, verify attenuation and calibrate at the receiver input. Record input levels, cable and reference losses, supply instrumentation, firmware hashes, clock configuration, silicon cut and fixture calibration. Set limits at the fixture independently of the host. It must shut off stimulus and supply on command loss, timeout or interlock failure.

Preload the four little-endian signed 16-bit I/Q files from build/analysis/n1 into the fixture. Each has 125,000 complex pairs per second and a 161.9875 MHz center. Use a baseline running the lean decoder and a disposable signed trial with the same device context. Isolate receiver output from vessel control. Keep authorization, signing keys and power-cut triggers local to the test rig. No serial instrument was identified in the development workspace.

## Fixture protocol

For an implemented fixture, install pyserial in the bench environment and run `python -m projects.vessel.sensors.ais.analysis.bench --fixture-port PORT`. This addresses an independent test controller at 115200 baud, **never the N1 UART directly**. The [runner](bench.py) sends one JSON object per line with a unique id and op. Echo the id and return ok as a Boolean within 60 seconds. The fixture implements these exchanges.

| Operation | Fixture action and response fields |
|---|---|
| prepare | Confirm isolated, interlocked, tx_disabled and current_limited. Identify serial, fixture, calibration, baseline and candidate image digests and initial epoch. |
| cut | Start a fresh signed trial campaign. Cut at the requested phase before its operation completes. Disconnect the updating host, restore power and independently observe the running digest and fresh position after a new healthy heartbeat. Return phase, power_lost, host_disconnected, running, epoch and fresh_report. |
| capture | Replay the named file by sha256 and return its digest, running digest, exact buffers, overruns, max_latency_us, mean_current_mA, mean_voltage_V, mean_power_mW and frames. Each frame is a string containing channel number, space and lowercase payload hex. Preserve duplicates. |
| safe | Turn off stimulus and supply. Confirm rf_off and power_off. |

Trigger during slot erase, image programming, unconfirmed trial, selector body and incomplete selector seal. Reserve completed seal with lost acknowledgment for a separate test where the new version may legitimately be selected. A failed trial must restore the baseline locally with a new epoch, no stale reports and no newly granted trial time.

Use the actual buffer-complete event as the timing origin. Include interrupt delay, sample ordering, filtering, decoding, queueing and release of buffer ownership. Run the noise, overlap, +2 kHz and simultaneous long-frame cases. The runner checks exact payload multiplicity, complete buffers and positive readings, rejecting overruns or latency at or above 4,096 microseconds. Average synchronous voltage times current at J2 and retain traces for comparison with the proposed 35 mW nominal and 50 mW budget. A complete script is not a power or sensitivity verdict.

Repeat under sustained traffic and noise, reversing the strong channel at 40, 50, 55, 57, 58, 59, 60, 65 and 72 dB gaps. Compare the nominal gain with a calibrated higher setting, then step the strong source up and down during the weak preamble and mid-frame. Inject A alone and look for checksum-valid copies on B during overload, then reverse the channels. Capture the raw rails and compare them with overload_windows. Check the actual sample alignment and gain settling against the [gain experiment](near_far.py). Replay conflicting timing decisions, verify that a conflict increments the per-channel counter without emitting either payload, and inject a gap during the 20-pair delivery delay. Log gain, clipping, overload recovery time, late buffers and the next correct payload on each channel. Compare to the dual Si4362 reference. Include the byte-swap path, sample gaps, UART congestion and other vessel radios. Preserve raw observations separately from model predictions. A real rig, calibrated stimulus, independent timing edges and physical results are still required.
