# PS1 | Bank power supervisor

**Rev A · engineering prototype · 16 December 2026**

PS1 keeps watch when the vessel controller has no power. It can start the controller, refuse a load request and remove drive permission. Mission control stays on the vessel controller. Each bank has its own PS1 circuit, local return, wake source, watchdog and journal. A common schematic or firmware fault can affect both copies.

The [KiCad sheet](PS1.kicad_sch) covers the always-on supply, voltage detector, external watchdog and drive interlock. The [parts list](PS1-BOM.csv) covers this sheet only. The controller, host heartbeat detector, input protection, switched outputs, service selector and local disconnect are external design interfaces. No board layout or physical qualification exists.

![Power, watchdog and drive paths for one PS1 island](PS1.svg)

## What stays alive?

Use this order from source to load. The BQ76922 and its pack protection remain inside the battery assembly. A removable local disconnect separates the protected pack from distribution. A fused, transient-limited branch feeds J1. The supervisor cannot close that disconnect or bypass the pack protection. Disconnecting all sources also removes PS1 power. After a pack cutoff, a local wake or approved charger path must operate independently of PS1.

| Branch | Startup and failure behavior |
| --- | --- |
| Protected 4S input | The 4S32P main bank supplies one island. IC-01 adds a separate island on the 4S4P recovery bank. No common power or unisolated return between banks. |
| Always on | The 3.3 V supply runs PS1 logic, sensing and retained state while connected. Do not power the vessel controller, modem or motor from it. |
| Host and navigation | Start from a limited local bootstrap path after a qualified input test. No request from an unpowered host is needed. Hold drive disabled until fresh control state returns. |
| Observation and services | Start essential sensing, signaling and communication in stages. Preserve required Gorge camera coverage. Only the selected bank may feed shared services. |
| Actuator logic and drive | Verify logic and angle feedback before power enable. A separate local isolation path directly interrupts motor power. The local reset is deliberate and independent of PS1. |
| Optional loads | Apply existing energy, survival and recovery permissions. Batch logs and OTA yield to required service. |

Reserve **20 mW at the bank input** as a PS1 standby design target. At 14.4 V that is 1.39 mA, or 0.48 Wh per day. This leaves 30 mW of IC-01’s provisional 50 mW standby allocation for the remaining support circuitry. Measure it together with interface loads and wake cycles. Account for the upstream battery monitor separately. No reduction in the existing energy budget is claimed.

## How does the hardware remove permission?

U1 uses the [TPS62177](https://www.ti.com/lit/ds/symlink/tps62177.pdf) fixed 3.3 V buck. L1 is 10 µH, with 22 µF nominal output capacitance. Check effective capacitance under bias, inductor saturation, input surge clamps, return layout and the exposed pad before layout release. SLEEP follows the output. Verify startup at the actual logic load.

U2 is a [TPS3808G01](https://www.ti.com/lit/ds/symlink/tps3808.pdf). R2 and R3 sense the protected input. At 0.405 V nominal, the 267 kΩ and 10 kΩ divider gives a falling edge at **11.2185 V**. Combining ±2% threshold, ±0.1% resistors and ±25 nA sense current gives roughly 10.97–11.47 V before external leakage, drift or wiring drop. CT open gives about 20 ms of release delay. This hardware delay cannot satisfy the loaded restart test by itself.

U3 is a [TPS3431](https://www.ti.com/lit/ds/symlink/tps3431.pdf). SET1 and EN are high and CWD is open. A failed scan must stop generating falling edges. The 1.36–1.84 s timeout pulls RESET_N low, as does loss of U1 power-good. This clears U6 through U4 and U5 and resets the supervisor through J2. Keep the reset node open drain. The watchdog cannot meet the one-second local motor isolation deadline.

| Connector | Contract |
| --- | --- |
| J1 | 1 protected bank input, 2 local return. Bench supply only until input protection and fuse coordination are proven. |
| J2 | 1 AON 3.3 V out, 2 RESET_N to controller reset, 3 BUS_OK to interrupt, 4 KICK from PS1, 5 local return. No power injection from a debugger. |
| J3 pins 1–3 | LOCAL_RUN from the latched local isolation loop, HOST_OK from an independent host heartbeat detector, RAIL_OK from the branch power-good chain. |
| J3 pins 4–6 | OWNER_OK from exclusive ownership logic, MOTION_OK from vessel safety, PS1_OK from local qualification. All are bank-local active highs with default pull-downs. |
| J3 pins 7–9 | ARM rising edge from PS1, DRIVE_EN logic output, local return. The receiving switch needs a local pull-down and off-state protection when either end is unpowered. |

The [dual Schmitt AND](https://www.ti.com/lit/ds/symlink/sn74hcs21.pdf) and [combining gate](https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf) drive the asynchronous clear of the [D flip-flop](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf). Loss of any permit clears Q. Returning all permits leaves Q low until a new ARM rising edge. Keep ARM low across boot, reset and every fault. Check clear recovery time, input glitches and logic behavior during slow supply ramps with a dummy load. The external disconnect must still interrupt a stuck-high output.

## How does PS1 start and recover?

The [SysML bench configuration](../../../../../models/vehicle/architecture/power-supervisor.sysml) supplies provisional test stimuli. Use a current-limited emulator. These values neither program cell protection nor authorize operation of a real battery.

| Step | Decision and retained state |
| --- | --- |
| 1. Reset | Keep drive and discretionary enables low. Restore the newest valid journal and local selector state. Unknown identity, invalid counters or ambiguous isolation block operational restart. |
| 2. Qualify | Read all four series groups, pack status and bus. Trip at 2.90 V minimum group or the bus falling edge. To recover, apply an independently switched, current-limited representative test load. Require at least 3.10 V per group and 12.40 V on the bus for five continuous seconds. Reset elapsed time on any gap, dip, reset or isolation. |
| 3. Start one branch | Persist an in-progress attempt before enabling. Verify output voltage and power-good under the new load. Hold a failed branch off. A reset with an uncommitted attempt counts as a failure once. Three failed starts lock automatic restart pending local inspection. No counter clearing by cycling power. |
| 4. Restore control | Validate journal, controller state, observations and prior inhibits. Require current authority and a new ARM edge. Voltage recovery alone cannot clear low energy, abort or motor restrictions. |
| 5. Update PS1 | With motion isolated, stage a signed image locally, verify it, then trial one bank at a time. Keep a known-good local path through host and radio loss. Test interrupted bootloader replacement as well as application rollback. |

Use an [STM32U575RI](https://www.st.com/resource/en/datasheet/stm32u575ri.pdf) with dual flash banks and a separate SPI journal. Use two journal slots with generation, pack identity, branch, failed starts, pending attempt, service state, update epoch, CRC and final commit marker. Keep the prior valid slot until readback. A trial must not refresh its deadline on reset. Boot selector independence, update key storage and watchdog service during flash operations still require proof.

The local BQ76922 interface uses I²C and ALERT. Verify actual CRC configuration and provide powered-off isolation against backfeed. If cell data is stale, invalidate the permit even if the aggregate bus looks healthy. The [monitor](https://www.ti.com/lit/ds/symlink/bq76922.pdf) keeps independent protection. PS1 never writes protection thresholds in operation.

## How do the controllers share authority?

Use a bank-local 3.3 V UART at 115200 baud, 8N1. Isolate cross-bank status and never connect local UART returns between packs. PS1 publishes a new challenge every 100 ms with the current boot epoch and branch state. Accept only the latest challenge, once, from the selected local controller with an increasing sequence. Reject negative elapsed time and expire the lease at 300 ms since the last accepted response. A bad frame cannot renew it. Retire the epoch before counter wrap. Re-establish ownership explicitly after reset.

Use COBS framing with a zero delimiter, little-endian integers and CRC-32C over the decoded body. Proposed request fields are version u8, type u8, boot epoch u32, challenge u32, sequence u32, domain u8 and enable u8. Append the CRC as u32. Use domain codes 0–6 in model order, version 1, request type 1, enable 0 or 1. A report uses type 2, the same epoch and challenge, then branch, status bits and fault code as single bytes, sensed mV, minimum group mV, bus mV and sample age ms as u16, failed starts and mode as u8, then an eight-byte provisioned pack ID and CRC. Status bits 0–3 mean valid, commanded, power-good and inhibited. Reject unknown versions or reserved bits. Freeze the mode and reason dictionary before implementation. CRC detects corruption and provides no authentication. Never accept UART as sole activation or motion authority.

IC-01 uses a single external break-before-make arbiter for the shared radio, records and signals. Open the old feed, verify independent off feedback and reverse blocking, wait the validated dead interval and close only the sole qualified selection. Loss of selector health or conflicting claims inhibits both. A stuck feed prevents takeover. Size service hold-up from measured load and break time. Verify that data lines cannot backfeed a dead bank. NR-01 has no recovery-bank path.

## What has to pass on the bench?

| Injection | Required observation |
| --- | --- |
| Sweep protected input down and up with all four groups simulated | Record group minimum, J1, J2 power, RESET_N, BUS_OK and DRIVE_EN. Check actual thresholds, representative load and interrupted dwell. |
| Drop each permit, hold ARM high, then restore the permit | DRIVE_EN stays low until a new authorized edge. Repeat with all connectors unplugged individually, stuck inputs, ramps and short glitches. |
| Halt PS1, halt the host separately, replay a heartbeat | Oscilloscope traces distinguish U3 reset, host timeout and request expiry. A timer running alone cannot service the watchdog. |
| Open local isolation with controller frozen and drive enable forced high | The independent power path removes motor power within one second. Reset or reconnection cannot rearm it. |
| Interrupt every journal write and restart stage | Preserve the previous valid record, debit each interrupted attempt once and retain lockout through reset. |
| Command both service feeds or simulate a welded feed | Record both branch currents and shared rail voltage. No cross-charge, overlap or false takeover. Record any missed service deadline. |
| Interrupt OTA during erase, selection and trial | Recover locally with drive off, no LTE and no functioning host. Prove one bank at a time. |
| Exchange either battery | Verify de-energized service boundary with all other sources present, local release, seal, identity and controlled return within the existing 30-minute target. |

Open before hardware release: branch limits, surge and fuse coordination, thermal and salt-water tests, input conditioning, host timeout implementation, fault-tolerant drive cutoff, representative test load, standby measurements and complete update recovery. The sheet is suitable for design review and logic bench planning only.
