# Rust readiness for SC-01 sea trials

[Integrated approval plan](README.md) · [Web and simulator evidence](web-baseline.md) · [Fleet implementation evidence](../fleet_gcs/implementation.md)

**Software disposition.** The [VC1 integration bench](../../projects/hull/firmware/README.md) is the tenth first-party Rust package. It joins the existing controller, actual peripheral codecs, synchronized dry S1 readback, native edge and station while physically unable to release torque. On the fixed 40 m east fixture I obtained one inhibited sailing proposal followed by a signed stop, a durable local receipt and matching private feedback. The [authority below](#original-planning-baseline) remains unchanged. No water trial, continuous unattended deployment or hardware timing credit follows from this result.

## Current software evidence

The [inhibited station rehearsal](rehearsal.py) launches fresh Rust processes in temporary directories, with separate operator, telemetry and control roles. Its clocks, inputs and outcomes are deliberately separate.

The table preserves the recorded run. To repeat the chart case with the [current command interfaces](../../models/science/command-boundary.sysml), the rehearsal builds the server's Rust unit-test executable and invokes only `chart_station` on loopback. Its test clock starts at 1,800,000,000 UTC seconds so the original chart remains in scope. The disposable process uses field login and device routes with fresh keys. The ordinary server has no test clock entry point. The hosted browser demonstration has no device enrollment. The rehearsal reports the test executable digest separately from the ordinary station and inhibited controller.

| Path | Evidence | Unresolved boundary |
|---|---|---|
| Production-mode service, no connected charts or sensors | Five private records plus five duplicate deliveries. HOLD applied, an ABORT for the previous boot was rejected, a new ABORT applied and a short HOLD applied. Four terminal receipts remained after retries. Independent station and controller restarts retained the inhibition. No fix went public. | Loopback only. Test credentials, file-backed control records and missing observations do not exercise a gateway or real protection circuits. |
| Isolated demonstration service | A previously reviewed 2,254,064 B BD02 chart reached the actual edge in verified dock chunks. A synthetic V2 receiver at 45.715° N, 121.494° W and a signed objective 40 m east produced a `Sail` proposal of +0.639 and −0.061 rad in controller wing and rudder coordinates. HOLD forced `Retrieve`, suppressed both requests and prevented a repeated objective from rearming. Only the initial synthetic fix was eligible for the demo public track. | A predefined origin, a reviewed synthetic time window and a single outbound grant. No completed voyage, GNSS lever-arm calibration, real gauge data or established return. |
| Regional controller | [Fresh chart, stop, reset and update tests](../../projects/hull/firmware/tests/signed.rs) use a 0.4628206 m loaded draft, 16 W planning estimate and 70.1568 Wh reserve from the [checked profile](../../projects/hull/firmware/src/trial.rs). Missing, stale or replaced reader, wrong datum, short media, missing stage bound and interrupted trial keep steering inhibited. A previous grant cannot select the uncharted test fixture. | No connected media driver or trusted on-device epoch, clock, provisioning, field boot or signed firmware acceptance. |
| Peripheral and supervisor interfaces | [Safety tests](../../projects/hull/firmware/tests/safety.rs) cover the PS1 loaded dwell and third failed start, both S1 axes, trips and an inter-grant voltage dip, W1 timing, calibration, disagreement, AIS loss, invalid watch, leak input, deadline and retained first failure. A healthy supply after repeated restarts cannot clear an earlier trip. | PS1 is a single-bank software screen. Node time mappings and an independent watch are supplied. No real relay, wet calibration, navigation-light feedback, shaft sensor or independent shutoff was available. |

The onboard deadline starts when the complete signed command is present. An edge decision alone is insufficient. The [bridge](../../projects/hull/firmware/src/bridge.rs) checks that the inhibited controller records the matching task, boot and sequence and puts its report in the durable outbound journal within the same grant and 1 s. One exercised LoRa exchange used 357 command bytes, a 92-byte decision, a 529-byte status and return acknowledgment. Framing raised the total to **1,442 bytes** and the illustrative radio time to **2.437 s**. An operator cannot interpret the 1 s onboard check as delivery over that link. The grants are half-open. A 25 s grant remains eligible at +24 s and fails at +25 s or +26 s. Reset at +27 s and replay at +28 s cannot restore it. The operator may retransmit a prior receipt after expiry without a second action.

The [clock checks](../../projects/sailing/src/board_time.rs) accelerated the empty portions of a 90-day schedule and exercised every tick around the 32-bit millisecond rollover. The expected 77,760,000 due times reached 7,776,000,000 ms, low word 3,481,032,704. [Short grants](../../projects/hull/firmware/tests/endurance.rs) beginning at 5,100, 4,294,967,271 and 7,776,000,000 ms retained 50 ms acquisition age. Replayed or wrong-boot observations, expired challenges and duplicate S1 apex samples lost eligibility. This checks time arithmetic and local fault response without claiming 90 days of execution.

The [private service contract](../../projects/shore/edge/src/service.rs) retains distinct commissioning, observation, due, intervention, labor and cost fields. It excludes false qualification and impossible window histories. First loss keeps its own boot and monotonic timestamp through the [restart journal](../../projects/hull/firmware/src/state.rs). A delayed report cannot substitute shore receipt time for that event. The blank platform cannot claim science windows or a science service date. [SC-033–037](../../models/science/endurance.sysml) still require physical service evidence. No software fixture counts as an eligible science deployment, a completed window, a saved visit or a field reliability observation.

## Executable and resource boundary

The locked root workspace built six packages, including the inhibited integration package, on Rust 1.99.0. The [build matrix](../../tools/peripherals/build.sh) produced N1 WL33 and S1 G431 target libraries, boot selector libraries for WL33 and U575, the W1 G431CB standalone bench image, one isolated Thumb N1 kernel and the dry VC1 replay. Separate sailing links use the [U575ZI SRAM1 layout](../../projects/sailing/memory.x). No other MCU inherits that memory assumption. The two linked mailbox checks and the VC1 image run from their own vector tables. Data here are bytes.

| Bench program | Linked text | Static RAM | Observed stack | Executed paths |
|---|---:|---:|---:|---|
| U575ZI debugger mailbox | 125,728 | 17,188 | 7,648 | Discard old grant, zero epoch and missing key. Drain 32 records across wrapping indices. On record 33, reject without consuming overwritten data. Timer low word 4,294,967,280 → 84 → 184 → 284 ms. A separate 201 ms pause latches retrieval. |
| U575ZI regional debugger mailbox | 179,888 | 113,296 | 33,456 | No grant after absent or wrong approval, 63 of 64 header bytes or a 10 ms read timeout across clock wrap. Repeating the grant cannot clear the failure. |
| U575ZI VC1 dry replay | 208,280 | 15,792 | 26,840 | Two grants match native Rust, including measured shaft gaps, a 3.7535 m/s synthetic wind estimate on the first grant and loss of both requests on the next. |
| W1 G431CB | 29,720 | 19,608 | Unknown | Link only. No inference about installed quiet current, acoustic validity or energy. |
| N1 Thumb decoder | 5,496 | Receiver supplied externally | Unknown | Emulation entry point, synchronous callback returns immediately. |
| N1 Thumb receiver and queue | 9,464 | Receiver and four queue slots supplied externally | Unknown | Two-channel producer, actual Embassy channel and a memory-backed writer. No WL33 initialization, DMA or UART. |

Each U575ZI link reserves at least 49,152 stack bytes in 196,608 bytes of SRAM1. [Watermark and SP observations](../../tools/peripherals/u575_image.py) exclude unseen branches, valid full chart load on target, exception stacking, nested IRQs and physical memory latency. Text sizes above use Arm binutils. Raw programmed files can include padding.

The [N1 linked queue check](../../tools/peripherals/queue_probe.py) compares both AIS radio channels against the C receiver on 15 synthetic input records. Both byte orders and aligned and odd buffer addresses on the long record bring the count to 18 runs, 178 half-buffers of 512 IQ pairs and 32 delivered reports. Every channel, sample number and payload matched. The independent wire check also verified escaping, epoch, sequence, fault flags and checksum.

| Peak instructions per half-buffer | Prior layout | Selected layout |
|---|---:|---:|
| [Decoder only](rust/n1-prior-layout.json) | 145,910 | 139,586 |
| [Receive, encode and enqueue](rust/n1-queued-control.json) | 149,144 | 142,406 |
| Same producer plus the separate ready writer | 150,103 | **143,365** |

The [original eight traces](rust/n1-control.json) reached 147,993 instructions before the inner-loop work. Even the improved decoder's 2.73% margin disappeared when I charged the first complete path. The two long reports closed together, using 116 serial bytes. Moving hot counters ahead of large buffers in [private Rust structs](../../projects/ais/firmware/src/lib.rs) put them within short Thumb addressing offsets. On that half-buffer, the demodulator fell from 53,223 to 47,304 instructions. The producer saved at least 6,648 instructions on **every** matched half. I retained the original checksum and signal processing. The queue test image grew by 112 bytes.

The selected path has 6,635 instructions (4.42%) left against the unchanged exclusive 150,000 screen. The 959 writer instructions include both reports and a final empty poll. A separately triggered health message used up to 1,103 producer and 428 writer instructions after the capture. These counts exclude task wakeups, interrupt entry, flash waits, concurrent memory access, blocked serial writes and the actual radio. A missed half or queue fault revokes continuity. Before relying on AIS, measure the **4.096 ms deadline** on the fitted WL33 with both channels active, worst-case escaping, simultaneous health traffic, UART backpressure and forced reset. Independent watch remains necessary.

## W1G wet head and stale observations

The [dry compatibility check](wet-bench.md) replays the attempted measurements at their original times across eight frozen science and blank-platform intervals. Of 246 solutions accepted by the simulation, six would fail the diagnostic reader's raw disagreement check before the onboard compensation. A silent head retained an older valid observation through its existing age limit. Delivering a bad frame instead inhibited both dry shaft requests 600 ms earlier in the tested sequence. The [test](../../projects/hull/firmware/tests/wetting.rs) deliberately leaves both rules in place. It cannot predict the actual head's signal refit without measured waveforms.

## Laboratory switching and interruption

The [inhibited laboratory clock replay](duty.md) compares the scheduled accessory power in the endurance budget with the continuously enabled laboratory in the healthy sailing plant. It also tests a disabled accessory, the sealed blank, interrupted immersion, an excluded leg and lost ingress visibility. A scheduled power interval alone carries no scientific credit.

## Shared gateway

The [162 matched cases](../../projects/shore/edge/tests/capacity.rs) replay twelve [captured simulator packet shapes](rust/loraburst.jsonl). Each synthetic vessel acquires at 7.5 s, with the host asking for service no more often than 1.5 s. The test serializes both directions on one half-duplex channel, checks actual frames independently, and applies 1,536 wire bytes per 5 s per vessel plus the same aggregate budget. Every changed emergency and signed command has priority. The selected scheduler next promotes current observations when the confirmed capture reaches 15 s, oldest waiting request first within each class. Older records remain queued and cannot refresh a current report.

The [lossless status encoding](../../projects/shore/edge/src/radio/compact.rs) reduced the 872–904 byte fixtures to 133–162 bytes before the two frame headers. It round-trips the original event without reducing precision. The original 1,024-byte limit remains in force. Missing fields stay missing. No signing, source, freshness, boot, sequence or authority checks move into compression.

| Vessels | Routine, max interval | Changed alarms and HOLD, max interval | Mixed, max sensor age | Mixed records pending after 300 s |
|---:|---:|---:|---:|---:|
| 3 | 7.500 s | 8.563 s | 10.336 s | 0 |
| 6 | 13.006 s | 14.922 s | 16.852 s | 0 |
| 7 | 14.172 s | 21.862 s | 23.368 s | 10 |
| 8 | 14.758 s | 18.862 s | 21.842 s | 51 |
| 9 | 15.093 s | 18.411 s | 24.949 s | 91 |
| 12 | 20.093 s | **32.296 s** | 36.779 s | **219** |

Each row loses every tenth reverse acknowledgment. The mixed case raises a helm fault and recovery request on every third vessel from 60 to 180 s, with a signed HOLD at 60 s. All four commands succeeded at twelve vessels, but one interval exceeded 30 s. Even without those losses, the twelve-vessel mixed case missed once at 30.302 s. Same traffic with no promotion reached 45.415 s. Pacing transmissions at 15 s while retaining all observations reached 38.043 s. Breaking ties by oldest confirmed time left the 32.296 s overrun and increased the queue. Retain the simpler priority order.

**A single gateway cannot carry this complete twelve-vessel history.** Even an error-free transaction for every record needs at least 125,200 bytes for routine traffic or 127,844 for mixed traffic against 92,160 in sixty ideal windows. This excludes initial history. Six drained the tested mixed schedule, seven left ten and eight had a residual even without losses. Six is an observed case, not an approved capacity. A peer disconnected for 135 s and retrying after return exceeded 120 s of age. The remaining eleven saw a maximum gap of 19.024 s. This is a software congestion challenge, not a coverage or RF availability test.

[The 24-hour outage](../../projects/shore/edge/tests/capacity/day.rs) journals twelve vessels across two boot epochs with one unqualified science record every 300 s. Its 141,696 offline records became 141,792 after 120.302 s of shared LoRa while current traffic continued. Twelve lost acknowledgments left the worst new-status interval at 19.610 s and the oldest current capture at 22.934 s. Separate simulated 40,000 B/s Cat-M connections drained the backlog in 357 s, including 185 additional lost replies. The receiver counted 142,476 unique records and recognized 7,458 repeats. Provision a bulk drain and separately qualify persistent space, lifespan, energy, RF coverage and network contention. Queue growth remains visible on LoRa.

## Repeat and inspect

The [retained host and Thumb results](rust/results.json) bind the tested images, exact IQ stimuli, clock and public projection checks, 24-hour journal and LF-normalized hashes of 193 inputs. The separate [five-minute cases](rust/gateway.json) include all individual late intervals as counts, peak age, queue size, direction-specific wire usage and per-vessel delivered counts. The [capture script](radio-capture.mjs) produced the packet shapes with a simulated Light launch, sailing WASM `8043a65dda3c0079eb48462c7727e20f7d891b0056f6da7d928a89c30b3e80f0`, cartridge `82f2103ec027fbf25d7453b30250032979faaaaa938e694146419dc36b5107e1` and vessel adapter `22f9724a0b7819364a4524363b6b2c39cd67e3cf24b88ec87ee8ea54bacaddba`. Subsequent synthetic arrivals use those fixed records for packet accounting only.

The root package pass ran 44 tests, including the retained C comparisons, plus two sailing clock tests and 25 edge tests including both capacity exercises. Sixteen current cartridge, PS1 and VC1 checks passed separately. The [current structural replay](../../projects/servo/tests/test_cartridges.py) recomputed all 120 gear fields across five rig cases and two load levels from [the current structural screen](../../projects/hull/cad/SC01/structural.json) `acf3399a…` and native brittle ratio 3.0. All values were identical here to [the locked drive comparison](../../projects/servo/cad/Drive-Checks.json), which retains the exact original structural identity `5be6ab2a…`. Its historical installed and steering comparisons are not reruns against the new controller.

The production-mode process recorded 4.622, 3.916 and 4.609 ms to commit the three accepted stop observations. On the separate synthetic route, the host recorded 2.804 ms to decode the objective, verify it, prepare the route, run the controller and queue status, then 0.564 ms for the stop. Timings vary by machine and scheduling. Neither case includes a physical sensor, shaft, real-time preemption or radio latency.

To repeat on Linux, start with the prepared model, N1 fixtures from the [peripheral guide](../../tools/peripherals/README.md) and the required Arm targets. Use a clean output directory. The [collector](rust_evidence.py) refuses changed inputs or stale binary reports. Review the new outputs before retaining any separate evidence. Do not replace the original N1 comparison controls.

```sh
set -eo pipefail
export CARGO_TARGET_DIR="$PWD/build/analysis/sea-trials/target"
export BLUE_PERIPHERAL_OUT="$PWD/build/analysis/sea-trials/rust"
export BLUE_GATEWAY_REPORT="$BLUE_PERIPHERAL_OUT/gateway.json"
export BLUE_DAY_REPORT="$BLUE_PERIPHERAL_OUT/day-gateway.json"
export BLUE_WET_REPORT="$BLUE_PERIPHERAL_OUT/wet.json"
export BLUE_DUTY_REPORT="$BLUE_PERIPHERAL_OUT/duty.json"
uv run --locked python -m reviews.sea_trials.duty
uv run --locked python -m reviews.sea_trials.rust_evidence begin
{ bash tools/peripherals/check.sh && bash tools/peripherals/mailbox.sh && bash tools/peripherals/queue.sh; } 2>&1 | tee "$BLUE_PERIPHERAL_OUT/peripherals.log"
for probe in vc1_probe u575_probe probe queue_probe; do
    uv run --no-project --with unicorn==2.1.4 python -m "tools.peripherals.$probe" --kernels "$BLUE_PERIPHERAL_OUT"
done
cargo test --release --locked --manifest-path projects/shore/edge/Cargo.toml -- --include-ignored --test-threads=1
cargo build --locked -p blue-vc1-bench --release --features host --bin vc1-station
cargo build --locked --manifest-path projects/shore/server/Cargo.toml
python3 -m reviews.sea_trials.rehearsal "$CARGO_TARGET_DIR/debug/blue-shore" "$CARGO_TARGET_DIR/release/vc1-station" 2>&1 | tee "$BLUE_PERIPHERAL_OUT/rehearsal.log"
uv run --locked python -m reviews.sea_trials.rust_evidence collect
uv run --locked python -m pytest -q projects/servo/tests/test_cartridges.py projects/hull/tests/test_vc1.py projects/power_supervisor/tests/test_power_supervisor.py
```

### Supplementary sailing lint audit

The root workspace and the independent sailing crate have different lint scopes. The [workspace check](../../tools/peripherals/check.sh) ran `cargo fmt --all -- --check` and `cargo clippy --locked --workspace --all-targets --features host -- -D warnings`. The separate sailing format check also passed. The supplemental Clippy audit below used Rust 1.99.0 and the [frozen controller inputs](first-freeze.json). It is distinct from the root crate checks and firmware image links.

Use `cargo clippy --manifest-path projects/sailing/Cargo.toml --locked --message-format=json` with each option set. The following counts refer to the Clippy identifiers in those JSON messages. Each binary run repeats the same library diagnostics.

| Option set | Warnings in this target | Denied by default |
|---|---|---|
| `--no-default-features --lib` | 12 total. `chunks_exact_to_as_chunks` 7, `manual_is_multiple_of` 2, `needless_range_loop` 2, `too_many_arguments` 1 | None |
| `--release --bin river` | 39 additional. `manual_is_multiple_of` 29, `too_many_arguments` 7, `unnecessary_unwrap` 2, `collapsible_if` 1 | `clippy::approx_constant` at [displacement.rs line 1309](../../projects/sailing/src/river/displacement.rs#L1309) |
| `--release --no-default-features --features board --target thumbv8m.main-none-eabihf --bin u575` | No additional warnings | `clippy::never_loop` at [u575.rs line 49](../../projects/sailing/src/u575.rs#L49) |
| Same U575 command with `--features region-bench` | No additional warnings | Same `clippy::never_loop` |

These three supplemental binary lint runs **did not pass**. The generated displacement coordinate `0.318` is an SI geometry input. Substituting 1/π would move it. Review how to emit generated measurements at the next geometry refresh. The U575 panic handler loops around a diverging undefined-instruction trap. Review that redundant loop with the panic, reset and watchdog behavior before the next configuration freeze. No frozen measurement, controller source or lint policy was changed to clear this audit.

## Next controlled bench work

The sequence below identifies the engineering owner for each missing input or driver. It requires separately approved hardware, an agreed board revision, documented pin and clock assignments and independent physical isolation. Keep physical outputs inhibited. Stop at the first unexplained enable, gap accepted as fresh, undetected overwrite or repeated effect.

| Order and owner | Present substitute | Next measurement or decision |
|---|---|---|
| 1 · Power and supervisor hardware | PS1 single-bank readings and a simulated lease | Establish the actual bank monitor, isolation circuit and independent watchdog. Record the loaded release, droop, sensor loss, stuck controller, three failed starts and retained latch through loss of supply. Confirm no reset can energize a drive. |
| 2 · VC1 firmware and navigation | Debugger mailbox, synthetic sensor times and external chart reader | Confirm processor, GNSS, IMU, heading sensor, real-time clock, power-loss journal and chart storage. Measure source and arrival times, antenna arm, storage faults, missed deadlines, interrupt nesting and stack at both cold start and maximum input rate. Verify every loss causes inhibition without uncharted fallback. |
| 3 · Peripheral firmware and instrumentation | W1 shot fixtures, N1 delivered bytes and S1 inhibited exchanges | Compare wind timing and error on the installed W1G. Measure the dual-channel AIS limit above. On both S1 axes verify independent shaft angle, phase order, synchronized current and temperature sampling, trip and local disable before considering an actuated test. Keep independent traffic coverage. |
| 4 · Hull and science instrumentation | Leak flags, private service observations and synthetic sample windows | Define and test ingress contacts and actual navigation-light feedback. Establish lab timing, calibration, consumption, service triggers, labor and first-loss records. A blank kit cannot supply these observations. Missing flotation and recovery evidence stays open. |
| 5 · Radio, boot and station integration | Host journal, modeled links and disposable identities | Confirm bounded local storage, SARA and gateway drivers, signed provisioning and protected per-board restart. Replay simultaneous emergencies, transfer interruption and backlog on an isolated fixture. Measure event ages, energy and actual receipt timing. Do not rely on a single LoRa gateway to recover the twelve-vessel history. |

These sessions test interfaces. They cannot establish completion of a voyage, the service interval of a science deployment or permission to launch.

## Original planning baseline

**Decision for approval · 19 December 2026.** The following is the original read-only snapshot before implementing the checks above. It used existing sources, local build reports and retained trial records. It did not rerun builds, touch the station database, transmit, flash or test hardware.

The active [SC-01 mission, `BlueDogScience::mission.limits`](../../models/science/mission.sysml#L12) says “Identify users, site and product before fixing depth, position, timing, accuracy, allowable gaps, affordability or duration. No water trial or unattended operation is authorized.” This includes a crewed, supervised or tethered water trial. A planned tethered flotation procedure in V-SC-019 is a proposed verification method. A controlled software replay is possible now. Physical bench work and a supervised launch require their own conditions, evidence and authorization.

**Configuration and method.** The [mission](../../models/science/mission.sysml), [32 science objectives](../../models/science/requirements.sysml), [station and peripheral trials](../../models/science/updates.sysml) and [Gorge configuration](../../models/science/hull.sysml) are the primary references. I checked OpenSysML MCP workspace and document symbols against this checkout’s `models` directory. It reported v0.13.0. The running executable was in `.tools/stock-v0.13.0-df402e904`, corresponding to [pin df402e904b2d227aef4718b908adcf3630241706](../../tools/boat_analysis/model/opensysml.json) and the local Python dependency. No mismatch found. The working tree includes uncommitted work. Earlier results describe the tested inputs, not an immutable release of this checkout.

## What actually runs

Nine first-party Cargo packages appear in the checkout. Five share the [peripheral workspace](../../Cargo.toml). Sailing and the three shore crates have separate manifests. **A target library, a benchmark executable, a vector-bearing bench image and a connected vessel are four different levels of evidence.**

| Package and allocation | Existing implementation and prior software evidence | Missing for the vessel |
|---|---|---|
| [blue-sailing](../../projects/sailing/Cargo.toml), VC1 | The [controller](../../projects/sailing/src/lib.rs) shares `Platform` and `execute_chart` across native, WebAssembly and bare-metal configurations. The `river` host supplies the virtual sensors and plant. Prior suite recorded 118 passes. [u575](../../projects/sailing/src/u575.rs) is a 4 MHz reset-clock STM32U575ZI bench mailbox. The region build previously linked 181,256 bytes text and 113,288 bytes static RAM. | Replace debugger-fed BLUE_IO and [BLUE_CHART](../../projects/sailing/src/region_bench.rs) with bounded physical interfaces, verified clock, recovery journal, watchdog and trusted mission activation. Confirm actual VC1 board, pins, memory and peripherals. No connected actuator drivers. No demonstrated board port of the hosted goal lifecycle. |
| [blue-wind](../../projects/wind/firmware/src/main.rs), W1 | Standalone G431CB Embassy bench image, paired ADC/DMA, timer and USART, DSP, diagnostics and host replay. Recorded 29,720 bytes text and 19,608 bytes static RAM. | Production slot and startup, installed W1G calibration and wake timing, shot-to-VC1 clock alignment, losses, sensor power and wet validation. Commands 7/23 expose four reciprocal paths for bench diagnostics only. Invalid vectors stay invalid. |
| [blue-s1](../../projects/servo/firmware/README.md), wing and helm | G431CB current loop, thermal and fault latches, [TIM1 inhibit](../../projects/servo/firmware/src/tim1.rs) and model-derived profile. Target library only. | Two identified axis configurations, startup, pins, carrier-synchronous shunts, bus voltage, temperature, AS5600 and independent shaft feedback, bounded host command framing, watchdog, local enable handshake and hard stop. No autonomous torque release. |
| [blue-n1](../../projects/ais/firmware/README.md), AIS receiver | WL33 target library, receive-only DSP, link framing, health and Embassy queue. `n1-kernel` is a 4,708-byte Thumb emulator fixture. Peak previously observed 147,993 of 150,000 instructions per 512 IQ pairs, excluding interrupts and queue service. | ST radio configuration, both-channel acquisition, DMA ownership, clock, UART, heartbeat and independent timeout, restart epoch, bootable image and real VC1 contact fusion. Instruction counts cannot certify wall time, radio range or non-AIS watch. |
| [blue-boot](../../libraries/boot/README.md), maintenance | Signed selection, bounded transfer, activation and rollback with U575RI and WL33 bindings. Host torn-write and reset fixtures. Library only. | Protected first stage, final partitions, immutable trust roots, independent local supervisor, reset/handoff, WL33 vendor flash hooks, per-board support including G431, actual recovery and inventory of all fitted images. |
| [peripheral-checks](../../tools/peripherals/README.md), host only | Differential C oracles and Rust replay. Prior peripheral check log recorded 19 tests. S1 includes 100,000 generated inputs. | Preserve as independent comparison. No firmware authority or target timing evidence. |
| [blue-edge](../../projects/shore/edge/Cargo.toml), delivery | SQLite journal, signed tasks, radio framing, transfer and recovery exercise. Prior 13 edge tests passed. [Radio selection](../../projects/shore/edge/src/radio.rs) shared with the browser. | This is a host library. Disabling SQLite does not produce an MCU endpoint. Missing bounded onboard and gateway stores, rolling epoch, RTC, rotary data interface, SARA-R510S-01B and independent local LoRa hardware drivers. |
| [blue-station](../../projects/shore/station/src/application.rs), fleet decisions | Same Rust runs behind native service and in a static worker. Scoped review, conflict checks, persistent object revisions, replay, status, science summary and preflight exercised through a [paired 12-vessel trace](../../projects/shore/server/tests/fleet.py). | Browser identities are synthetic. The [simulated vessel](../../projects/shore/web/sim/vessel.js) integrates status and task handling. Move any required onboard behavior to a bounded vessel path and compare receipts and guidance independently. |
| [blue-shore](../../projects/shore/server/Cargo.toml), shore | Native Axum/SQLite service, role and device scopes, approval, signing, transfer receipts, public projections and corrections. Temporary local and proxy-origin rehearsals passed. [Local profiles](../../projects/shore/README.md) separate static exercise, hosted demo and field mode. | No demonstrated real gateway, production infrastructure, fleet provisioning, load or hardware path. No claim about current remote deployment or retained live records from this inspection. |

**Missing board-level components.** [PS1](../../projects/power_supervisor/cad/README.md) has a partial always-on schematic, no layout or Rust package. PD1 distributes power. An independent physical inhibit, local disconnect and reset path must remain effective with VC1 frozen. No production navigation stack for real GNSS, IMU and magnetic sensor buses, wet-lab controller, leak-contact acquisition, navigation signals or qualified perception host was found. The simulated light indicator and the service LED cannot establish prescribed signaling. Optional propulsion and dock charging receive no credit.

**First-party C disposition.** W1 `board.c` and `wind.c`, N1 `receiver.c` and `link.c`, S1 `s1.c` and `tim1.c`, and boot `boot.c`, `service.c` and `stm32.c` have corresponding Rust candidates. Keep [C replay, tests and host parity](../../tools/peripherals/src/lib.rs), the hull sensor replay and independent numerical controls. The earlier S1 and N1 C modules also required an external board application. The flow-stand C++ firmware is shop equipment. No case for deleting those references or claiming the missing integrations were delivered by the port.

## Limits to measure

The SC requirements govern this candidate. Other vehicle requirements below are challenge, derivative or subsystem checks to carry into a trial plan when applicable. Do not treat the IC-01, NR-01, powered recovery or endurance qualifications as automatically granted to SC-01. Explicit quantitative acceptance for the selected reach and science product is still open.

| Trace | Quantitative check or decision | Baseline and gap |
|---|---|---|
| [M-001/002](../../models/vehicle/requirements/mission.sysml), [Q-101–103 and L-101–104](../../models/vehicle/requirements/performance.sysml) | Separate Gorge challenge from Bingen around buoy 16 and back, sailing unassisted with no servicing or external charging. No fixed minimum speed, duration or nonnegative daily energy requirement. Compare elapsed legs, maneuvers and holds with the qualified duration for that configuration. | Require accepted loaded sailing evidence. The 0.90 voyage reliability goal at 95% confidence and corresponding failure-rate budget are provisional study objectives. No credible voyage exposure or accepted hardware failure rates exist here. A future SC-01 ecological campaign needs its own targets. |
| SC-001–006, 013, 016, [AdmitSortie and AcceptWindow](../../models/science/mission.sysml#L506) | Reviewed reach, non-AIS watch, recovery, health, operator and finite bounds all required. Usable energy strictly exceeds segment plus return plus a positive reserve before each optional leg. Unknown or equal fails. No credit for future sun, unconfirmed dock or unfitted motor. Count a scheduled product window at most once after matching and quality checks. | [Trial budget](../../models/science/budget.sysml) uses provisional 14 days, four 300 s windows/day, 70% usable and 20% of usable reserved. These are sensitivities. Station report counts cannot adjudicate multi-boat campaign credit. A matched reference, valid depth and calibration are missing. |
| SC-006, 021–027 | Hood River Bridge–Lyle BD02 simulation reference 77, revision 1, synthetic validity 1800000000–1800086400 UTC. Geographic trial examples use 0.20 m clearance, 0.18 m motion and 900 s. Reject missing, stale, incompatible inputs. No sounder assumed. | External chart image 2,254,064 bytes. [Reader](../../projects/sailing/src/region.rs) and planner need real storage, bounded cold reads, stage authority, independent signed activation and route readmission. No qualified live gauge. Installed revision can differ from the active solver image. |
| [Firmware contract](../../models/vehicle/architecture/firmware.sysml), VC1 | Current software grants every 100 ms, takes at most 32 packets, inhibits at 100 ms elapsed and expires commands at 150 ms. Preserve capture, arrival, clock, epoch, SI units and frame. | [V2 virtual inputs](../../projects/sailing/README.md) include 20 Hz IMU, 2 Hz GNSS, 5 Hz magnetic and wind, 10 Hz status and 2 Hz scan. Sensor clocks, FIFO overflow, grant latency, interrupt nesting, stack and board power remain unmeasured. |
| SC-007–009, 019–020, [PS1 bench](../../models/vehicle/architecture/power-supervisor.sysml) | Bench-only weakest cell 2.90/3.10 V trip/release, bus release 12.40 V, 5 s continuously loaded, three attempts, 100 ms poll, 300 ms age. Reset cannot restore permission. Confirmed ingress suspends sampling and requests retrieval. | No validated battery thresholds. No pump fitted. Check lost state, bad sensor, outage during alarm and persistent reset isolation. Physical flotation without power and a retrieval team remain necessary. |
| [S1 profile](../../projects/servo/firmware/profile.h), [current cartridges](../../projects/servo/cad/README.md) | FIT1034 2804 only. 80 MHz timer, 25 kHz carrier, ±0.45 A command, 0.46 A sampled, 0.55 A phase peak and 0.40 A RMS trips. Derate at 50 °C, inhibit below 0 °C or at 60 °C. Wing 182.776 and helm 99.021 motor turns per output turn. | Previous 180/60 ratios are controls. Wing mesh reverses direction. Confirm signed axes, phase order, ADC aperture, torque, thermal and zero-power drift under load. Keep stall and thermal protection active. |
| [E-009, E-146–152](../../models/vehicle/requirements/wind.sysml) | Deliver within 1 s. Speed error ≤ greater of 0.5 m/s or 5%, direction error ≤5°. Invalidate after 2 s, exclude from trim and degrade within 1 s. | Compare [sonic estimator](../../projects/sailing/src/sonic.rs) with real acquisition times. Host and bench data do not establish installed flow, mast motion, fouling or endurance. |
| [AIS-01–04](../../models/vehicle/requirements/ais.sysml), [S-101–109](../../models/vehicle/requirements/safety.sysml) | If AIS is used, simultaneous receive-only 161.975 and 162.025 MHz. Types 1, 2, 3, 18, 19. Assess traffic and boundaries at least once per second, act within 2 s. After assessment invalid for more than 5 s record fault within 1 s. | Synthetic scans and receiver captures are separate. Challenge gaps, queue loss and stale fixes. RF latency allocation, independent traffic coverage, classification and detection probability remain open. |
| SC-010, 029, [E-120–124, E-153–155](../../models/vehicle/requirements/operation.sysml) | On a functioning link deliver current records every ≤30 s, including during backlog. Test 24 h autonomous outage, current first on reconnect and ascending retained sequences. Compare low-power LTE with equal delivered workload at pack input. | [Mixed solver probe](../../projects/shore/web/tests/gateway.mjs) covered 9 s offline then 81 s LoRa, maximum age 16 s, science delay 24 s. It cannot establish 24 h behavior. Challenge timestamp disorder versus sequence order, unlimited retries and real gateway contention. |
| SC-030/032, [C-101/102](../../models/vehicle/requirements/mission.sysml), [C-201–211](../../models/vehicle/requirements/communications.sysml), S-110–115 | Stale after 120 s except 600 s on explicit low energy without emergency or powered recovery. Reject unauthorized, replayed or >30 s commands. Apply accepted abort/mode and acknowledge onboard within 1 s of complete receipt. Enqueue acknowledgment that cycle when linked. External mission or steering control disqualifies a qualifying attempt. | Separate delivery, permission, controller commitment and actual feedback. A 1.5 s simulated poll cannot prove the 1 s onboard deadline. Powered recovery only requires zero thrust within another second after 5 s of remote loss. Physical local motor isolation within 1 s and deliberate local reset remain open. |
| SC-011/029/031, [update policy](../../models/science/updates.sysml) | Small approved updates ≤1,024 bytes on local radio. Complete maps/images use dock or cellular. Trial ranges 16,384 bytes, artifact cap 16 MiB. Never infer activation, motion or chart admission from receipt. | No physical chain of trust demonstrated. Test interrupted staging, independent authorization, activation expiry, reset, failed trial, rollback and confirmation for every supported installed image. |

**Most consequential replay.** The [three retained return trials](../fleet_gcs/return-trials.json) used the 25.592 kg SC-01-PV2-960 fit, seed 4201, a target 40 m east, 20 m radius and five seconds continuous dwell. Three entered return and **zero reached home**. Installed conditions produced a nearest sampled estimate of 5.14 m against the 3 m gate, then stale navigation at 262.6 s and recovery-team wait at 277.6 s. Flat and light-flat runs hit domain and turn faults. Across 9,385 samples the direct-objective control matched the loiter path. Investigate navigation freshness, progress, tacking and the protected return before changing station UI or widening limits. One seed cannot estimate fleet reliability.

## Eight hours after approval

One elapsed schedule. Keep preparation, Rust builds, shared tests and publishing serial. Do independent source and fixture work while a separate owner is using a build slot. Preserve baseline inputs, hash the changed source and outputs, keep new checks beside each package and put temporary results under `build/analysis/sea-trials`.

| Time | Priority and deliverable | Exit evidence or stop |
|---|---|---|
| 00:00–00:35 | Freeze exact worktree, lockfiles, compiler, candidate, sources, paired seeds and approved limits. Reproduce the direct control, inventory board features and sizes. | Preserve a per-target report and red failures. An optional prior strict sailing Clippy pass recorded 12 style errors. Separate those from runtime regressions. |
| 00:35–02:00 | P0. Exercise the actual no-std control cycle with a deterministic clock, sensor packets and retained state. Separate board-facing goal acceptance from browser orchestration. Add a bounded output-disabled transport harness, explicit epoch and independent reset cases. | Prove no stale, missing, future, duplicated, wrong-boot, unreviewed or overrun input can rearm. Record grant-to-output counters. Stop the affected hardware binding at any missing pin or clock fact. |
| 02:00–03:20 | P0. Trace the three home failures at control cadence. Isolate navigation rejection, stale wind, maneuver and energy guards. Try one evidence-backed controller correction against unchanged controls. | Compare closest approach, valid dwell, terminal mode, energy margin and control timing. Keep protection, geometry, reference, gate, motion and integrity limits fixed. Report an unresolved failure if no safe change improves the result. |
| 03:20–04:45 | P0. Build host-replay adapters for PS1 status, S1 feedback/latches, W1 capture quality and N1 loss. Inject brownout, failed journal, stuck shunt, missing shaft, clock rollover, jam, sensor disagreement, leak and dropped heartbeat in combination. | Show latched inhibition and explicit missing data after restart. Never substitute a simulated measurement for unknown hardware. Do not generate a permissive pin map or flashable release from this exercise. |
| 04:45–06:00 | P1. Drive a virtual 24 h outage through durable transport and controller test doubles with current and retained traffic, duplicate records, mixed links, replayed assignments and interrupted update. | Compare sequence, identity, time ordering, authority, bounded memory and current deadlines. Separate a virtual-clock communications test from 24 h of physical autonomy or a long solver run. Stop declaring parity at the first mismatched disposition. |
| 06:00–07:10 | P1. Run the board feature matrix, C differential checks, reset fixtures, authenticated HTTP/worker comparison and fault-focused tests. Compare matched trajectories across host and browser. | Keep target libraries distinct from linked images. Separate static memory from stack, instruction counts from worst-case timing, and synthetic credentials from field authority. |
| 07:10–08:00 | Reproduce changed outcomes, reconcile the existing requirements and dated assessment, render affected articles if changed and issue a residual-risk ledger. | Hand off evidence paths, command lines, pass/fail counts and owner decisions. No ship, field-readiness, external release or success claim without its own evidence. |

**Commands to run after approval.** These are existing entry points. Use a disposable Linux/WSL environment with the pinned tools, Cargo targets and project prerequisites. Run model preparation after model/runtime/dependency changes. The peripheral probe needs the [N1 source fixtures](../../projects/ais/firmware/README.md). Run the board build inside the sailing package to load its [target linker settings](../../projects/sailing/.cargo/config.toml). Run the Node probes only with a current locally packaged [static fleet](../../projects/shore/README.md) and retain the solver and cartridge digests.

```sh
uv run --locked python -m tools.boat_analysis.cli prepare
uv run --locked python -m pytest -q tests/tooling/runtime/test_science.py projects/power_supervisor/tests projects/servo/tests
export CARGO_TARGET_DIR="$PWD/build/analysis/sea-trials/target"
bash tools/peripherals/check.sh
uv run --no-project --with unicorn==2.1.4 python -m tools.peripherals.probe
cargo test --locked --manifest-path projects/sailing/Cargo.toml
cargo check --locked --manifest-path projects/sailing/Cargo.toml --no-default-features --lib
mkdir -p build/analysis/sailing-loop
(cd projects/sailing && cargo build --locked --release --no-default-features --features region-bench --bin u575 --target thumbv8m.main-none-eabihf)
arm-none-eabi-size "$CARGO_TARGET_DIR/thumbv8m.main-none-eabihf/release/u575"
cargo test --locked --manifest-path projects/shore/edge/Cargo.toml
cargo build --locked --manifest-path projects/shore/server/Cargo.toml
cargo build --locked --release --target wasm32-unknown-unknown --manifest-path projects/shore/station/Cargo.toml
python3 projects/shore/server/tests/fleet.py "$CARGO_TARGET_DIR/debug/blue-shore" "$CARGO_TARGET_DIR/wasm32-unknown-unknown/release/blue_station.wasm"
python3 projects/shore/server/tests/smoke.py "$CARGO_TARGET_DIR/debug/blue-shore"
node projects/shore/web/tests/gateway.mjs
for case_name in installed flat light-flat; do
  node projects/shore/web/tests/voyage.mjs build/analysis/shore/preview/fleet "$case_name" --compare
done
```

**Stop conditions.** An unintended enable, broken abort, stale input admitted as current, duplicated credit, persistent-state rollback, scope leak, unsafe chart acceptance or lost authority after reset blocks the affected claim. Preserve the failing trace and continue independent tests. A missing board or lab result stays open. No threshold relaxation, physical drive, radio transmission, real activation, cloud change or water work is included. The attainable result is reproducible software evidence and a prioritized controlled-bench plan.
