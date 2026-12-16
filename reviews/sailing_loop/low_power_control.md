# Which steering corrections earn their energy?

The [estimator comparison](estimator_effects.md) identified rough-water steering as a large consumer. The [W105 control experiment](../../models/verification-system/low-power-control.sysml) uses the reference MEMS navigation, three-pole heave input and existing economy pilot. The [controller](../../packages/sailing/src/lib.rs) accepts two additional settings. Each preserves the simulator and STM32 observation interface. Omitting the setting preserves the reference.

## Damped steering

The reference resets its quiet-water timer for a change in estimated height above 26 mm in 100 ms. Damped steering retains this test and the wait. During a disturbed interval the [command filter](../../packages/sailing/src/energy.rs) can suppress small changes independently of the quiet-water trim offsets. Eligible grants require valid navigation, consecutive fresh heave samples, an on-time empty scan, ordinary sailing, more than 10 m remaining along the route, and a configured wing rate of at least 0.85 rad/s. The magnitude limits on estimated roll, pitch, heading error and yaw rate are 0.30 rad, 0.32 rad, 0.22 rad and 0.22 rad/s. Apparent wind must be at least 0.5 m/s and more than 0.45 rad from the bow.

Fast yaw motion drives rudder activity. On eligible grants, damped steering reduces the coefficient on measured yaw rate from 1.13 to 0.63 seconds while retaining heading feedback. The maximum adjustment is 0.11 rad at the eligibility limit. Turn handling, wing edge exchange, safety vetoes, boundary steering and retrieval remain independent.

For each axis, let $u$ be the requested position after this correction, $f$ the filtered demand and $h$ the settled target, all in encoder radians. Each 100 ms grant advances $f$ by $g(u-f)$. During disturbed intervals the wing and helm gains are 0.40 and 0.90. For a demand error of at least 0.14 rad on the wing or 0.17 rad on the helm relative to either the target or the encoder, the controller immediately follows $u$ and resets that axis.

Small differences between $f$ and $h$ leave the motor at $h$. A correction requires 0.040 rad on the wing or 0.055 rad on the rudder, increasing to 0.10 rad during the first eleven grants following a pulse. When released, the pilot uses the reference bounded lead pulse for one grant. The model represents each loaded actuator near its target as a first-order lag with time constant $\tau$. A step $s$ produces $s(1-e^{-0.1/\tau})$ travel in 100 ms without saturation. The pilot therefore scales the desired travel by approximately 2.35 on the wing and 1.77 on the rudder, limits the step to 0.15 rad and the physical travel range, then advances $h$ using the bounded step. The encoder remains independent. Saturated speeds, backlash and load-dependent time constants can invalidate this prediction.

## Adaptive steering and course reuse

Adaptive steering adds new hold bands of 0.045 and 0.047 rad with gains of 0.24 and 0.86 during steady reaches and runs, after the standard trim corrections. It preserves the reference quiet close-haul commands. On stable reaches and runs the [route function](../../packages/sailing/src/guidance.rs) may reuse the last course for up to four intervening grants. It requires an empty timely scan, valid navigation and heave, adequate wind, and the same heading and motion limits as the damped controller. It recomputes for a 0.04 rad wind change, 0.18 m lateral shift, 2 m corridor margin, proximity to the no-go zone or the final 16 m of the approach. The supervisor, contact logic, new observations, wing trim and heading feedback still run every grant. Close hauling and turns remain on their normal schedule.

## Why retain the pulse?

The first development design filtered small commands and held them without a one-grant lead. Fewer changed commands looked promising. But in a development set with simulated contacts, the rudder on straight runs moved for 76% of elapsed time against 33% in the reference. It drew current throughout the slow tail of each correction. Two traffic routes also failed to finish. Restoring the lead pulse while keeping slow rudder filtering still lost four paired sample locations on eight rough runs in the traffic-free setup. The revised experiment responds faster to **sustained** rudder corrections. This is why motor travel, moving time, current and route outcomes must accompany command counts.

## Development results on the revised electrical model

**Lower average steering power did not lower total battery withdrawal.** The damped pilot saved 0.024 Wh at the drives over the 40 ordinary routes, but added 9.5 seconds of operation. Other loads continued to run. Total modeled battery use increased by 0.053 Wh. Energy per eligible reading improved slightly. These short trials cannot establish endurance or accepted science yield.

| Ordinary voyages, 40 per arm | Reference | Damped | Adaptive |
|---|---:|---:|---:|
| Wing + rudder mean W | 0.255 + 0.326 | 0.253 + 0.303 | 0.252 + 0.308 |
| Both drives mean W | 0.580 | 0.556 | 0.560 |
| Drives plus state electronics W | 0.843 | 0.819 | 0.823 |
| Elapsed seconds | 3,681.5 | 3,691.0 | 3,695.0 |
| Whole-vessel battery Wh | 31.397 | 31.450 | 31.489 |
| Eligible readings / attempts | 1,616 / 1,861 | 1,629 / 1,866 | 1,635 / 1,868 |
| Battery mWh per eligible reading | 19.43 | 19.31 | 19.26 |
| Finishes with all locations | 37 | 38 | 39 |
| Mean cross-track RMS error, m | 2.37 | 2.39 | 2.40 |
| Route calculations / metered grants | 32,898 / 36,815 | 32,993 / 36,910 | 23,684 / 36,950 |

Each arm finished all 40 ordinary voyages, including eight upwind. None lost a paired eligible location. The minimum simulated reserve margin was 1,386.5 Wh. The adaptive pilot removed 28% of route calculations but saved only about 0.004 mW in estimated processor power. Reducing planner calls alone offers little energy leverage under these assumptions.

| Rough subset, eight per arm | Reference | Damped | Adaptive |
|---|---:|---:|---:|
| Both drives mean W | 1.349 | 1.152 | 1.154 |
| Simultaneous drive peak W | 5.94 | 7.39 | 7.02 |
| Wing / rudder moving, % of elapsed time | 95 / 97 | 70 / 68 | 71 / 68 |
| Wing / rudder command changes | 4,830 / 4,818 | 2,635 / 3,230 | 2,661 / 3,260 |
| Wing / rudder command travel, rad per second | 0.280 / 0.549 | 0.300 / 0.552 | 0.303 / 0.560 |
| Physical wing / rudder travel, rad per second | 0.191 / 0.452 | 0.188 / 0.379 | 0.189 / 0.381 |
| Estimated rudder winding loss W | 0.529 | 0.400 | 0.400 |
| Eligible readings / attempts | 145 / 247 | 158 / 252 | 162 / 253 |

Average power divides integrated energy by total elapsed exposure. Command travel sums absolute position setpoint changes, including the pulse and return to the settled target. The measured-in-simulation travel sums actual actuator motion. The damped pilot cut average rough-water drive demand by 14.6%, mostly through the rudder. It **raised** peak demand by 24%. The drivers and supply still have to handle those simultaneous peaks.

All three arms separately finished 20 of 20 traffic checks, with a minimum signed clearance of 5.26 m and no scored hazard. These checks retain the existing observations and carry no evidence about the cost or effectiveness of real traffic sensing. Each arm requested retrieval in 15 of 16 faults, while one stuck-wing voyage finished. The maximum simulated drive peak across faults reached 11.44 W on adaptive steering. Neither a virtual finish with a jam nor a retrieval request establishes recoverability.

## Run locally

From the repository root, use the [sailing setup](../../packages/sailing/README.md) and a fresh output directory. These selectors change the shared pilot independently of the meter. Pass `--dynamic-power` to use the revised electrical model. Use `--browser` for an interactive run.

```sh
uv run python -m tools.boat_analysis.cli sail rough --policy economy --low-power-control damped --dynamic-power --drive-rate 1.45 --step-ms 10 --output build/analysis/damped-rough
uv run python -m tools.boat_analysis.cli sail beat --policy economy --low-power-control adaptive --dynamic-power --drive-rate 1.45 --step-ms 10 --swell --browser --output build/analysis/adaptive-beat
uv run python -m reviews.sailing_loop.low_power_control --output build/analysis/control-development
```

The [development comparison](low_power_control.py) uses two ordinary weather seeds, one traffic seed and one fault seed. Each route combines mirrored headings and coefficient brackets. The 40 ordinary voyages per arm exclude actors and false alarms. The 20 traffic runs and 16 faults per arm remain separate. The program records the complete jobs, controller assignments, measurements, summaries, source and artifact hashes and build identity. In the inherited scoring convention, `lostCells` counts routes with at least one paired loss. Use `lostCellIDs` to inspect the specific locations. These draws informed controller design. Use the separate [held-out power comparison](state_power.py) to assess the resulting policies.

## What to measure on a board

The [bench](../../packages/sailing/src/u575.rs) already advances `MILLIS` from SysTick every 1 ms, including while waiting for the next 100 ms grant with `wfi`. That creates roughly 1,000 tick interrupts per second even when course reuse works. `BLUE_IO.serial` counts published commands. The issue time in the command and the existing deadline fault are too coarse to establish processor or interrupt headroom.

Host counters distinguish due packets, including invalid observations, from the extra inertial propagation steps actually performed to apply delayed aiding. Planning counts a route calculation and control counts a feedback call. An eligible damped grant can still release either axis. `metrics.effects` covers every executed grant including termination. The [meter](../../packages/sailing/src/river/dynamic.rs) charges grants with a subsequent interval of physical time. This excludes a final grant exactly at termination. The assumed cycles per event and run/sleep currents need calibration. Replayed magnetic corrections, contact workload, mode checks and wake overhead can make the approximation optimistic.

The [processor model](../../models/verification-system/state-power.sysml) illustrates why the mean load can be misleading. For a grant with two new inertial packets, six repeated inertial propagation steps, one satellite fix, one magnetic observation, two other packets, planning and feedback, the assumed work is 361,000 cycles. That is 90.25 ms at 4 MHz. Two extra propagations would take it over 100 ms. The meter models backlog and energy. It does not delay packets or void commands on a predicted overrun.

An optional `bench-timing` build samples the existing 4 MHz SysTick countdown on each side of `execute`, including queue drain, estimator, delayed observation replay, control and dispatch. It uses no additional timer and changes no mailbox fields. Read the separate eight 32-bit words at `BLUE_TIMING` with the CPU halted after the run. They give format version, grant count, last and maximum execution cycles, last and maximum cycles from scheduled release to dispatch, count of responses at or above 400,000 cycles and count of unavailable measurements. A missing timestamp sets both last values to the unsigned maximum after three unsuccessful reads. Execution time includes interrupts and timestamp overhead. The estimate assumes normal interrupt delivery, no lost wraps or mid-run debugger stops. Optional readout work after dispatch affects future release latency. These diagnostics have no authority over the pilot.

For a future powered bench test, replay the same time-stamped V2 observations for steady legs, turns, delayed fixes coincident with magnetic updates, dropouts and maximum supported queue loads. Record dispatch latency, deadline faults and peak stack use. Measure supply voltage and current at the source and each rail, including disabled drivers, the 1 ms wakes, tracking under load, reversals, holding and stalled travel. Align readings with encoder motion, commanded angles and the dispatch serial number. Integrate instantaneous voltage times current, compare peak and mean demand with predicted values, then validate revised constants on new sequences. A successful link or a computed cycle estimate cannot establish real-time performance.

To link the instrumented adaptive fixture locally, run the following from `packages/sailing`. Use policy word 0 on this bench configuration. Only the `board` feature is required for the baseline fixture. Add one of `economy`, `damped` or `adaptive` for the corresponding W105 pilot. Omit `bench-timing` for the ordinary link.

```sh
cargo build --locked --release --no-default-features --features board,adaptive,bench-timing --bin u575 --target thumbv8m.main-none-eabihf
```

## Build checks

All 70 host Rust tests passed. The [transport test](../../packages/sailing/tests/low_power.rs) exercises asynchronous navigation replay, a late scan, compulsory feedback through route reuse, independent heave monitoring and a failed inertial observation. Unit checks cover pulse travel limits, large steps and encoder lag, interrupted height measurements, roll limits and course expiry. Rust 1.99.0 linked the following STM32U575ZI bench fixtures with the original 2 MiB flash and 192 KiB SRAM1 map.

| Link | Flash bytes | Static RAM bytes | Estimated direct-call stack bytes |
|---|---:|---:|---:|
| Base board | 116,680 | 16,404 | 9,448 |
| Economy | 115,856 | 16,404 | 9,448 |
| Damped | 115,880 | 16,404 | 9,448 |
| Adaptive | 115,880 | 16,404 | 9,448 |
| Adaptive with timing | 116,336 | 16,440 | 9,456 |

Flash counts loaded sections, excluding alignment gaps. Static RAM excludes stack. Relative to the [prior estimator links](estimator_effects.md), the base board pays another 4,144 flash and 32 static RAM bytes for the shared implementation. The largest direct path in the release disassembly runs through control, passing, guidance and trigonometric argument reduction. The original 16 KiB stack allowance remains. The estimate excludes indirect calls and interrupts. Neither stack high-water level nor timing was measured on a board.

Local artifacts are in `build/analysis/sailing-loop/low-power-link` and `build/analysis/sailing-loop/low-power-development-final`. They include the maps, disassembly, section sizes, test log, input fingerprints and complete development results. The native runner SHA-256 is `df4e1d95fe31979c71fdd34cb5a9415471d29eb2ff2ada68e41b1397ffea63b9`. The 704,228-byte WebAssembly module has SHA-256 `2e21d3b6eb1d7e9256e20e527cdfbce64bd754892c7fed8817d98c3650524823`. The instrumented adaptive STM32 ELF has SHA-256 `c4adced8a3c42c7ce08885c90cf3c52099ebcad64fc6696b1eb0f01f95a1913f`. No hardware was flashed.
