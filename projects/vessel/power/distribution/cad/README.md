# PD1 · H1 deck charging and distribution

18 December 2026 · SC-01 Rev D · **Engineering review only. Keep cells, panels and actuators disconnected.** The [KiCad 10 project](PD1.kicad_pro) integrates the [PS1 hardware interlock](../../supervisor/cad/README.md), local controller, one shared solar tracker and charger, conversion and protected distribution. The 94 × 100 mm six-layer board is a bench layout. Hull fit, firmware, charge settings and load capacity remain open.

Open the [seven-page schematic](PD1.pdf), [board](PD1.kicad_pcb), [assembly drawing](Assembly.pdf), [top](top.png), [bottom](bottom.png) and [population matrix](Population.csv). Placement coordinates use millimetres from the upper left, positive down. The matrix lists nets in pin order. A dash marks an intentional open. The repository project defaults to [8S4P solar](PD1-8S4P.zip). The alternate project in the [12S8P archive](PD1-12S8P.zip) changes assembly flags on identical copper. Each project has its own placement list and schematic crosses. See the [reproduction notes](../analysis/README.md).

![Front and rear KiCad renders](Preview.png)

## H1 power architecture

The [native interconnection view](PowerDistribution.svg) comes from [BlueDogScience::PowerDistribution](../../../../../models/science/mission.sysml). The [S1 power view](ServoPower.svg) applies separately to wing and helm. Each rail represents supply and return. Small squares show boundary ports. The blue source references identify the same protected pack.

![PD1 power distribution](PowerDistribution.png)

| From | Control and protection | Destination |
| --- | --- | --- |
| J10 and J11 | Four paired or eight independent paths, J12 cut, one BQ25756E, F20 | BANK, also connected to the protected pack at J1 |
| BANK | U1 TPS62177 always on while energized | PS1 supervision, controller, journal and interlock |
| BANK | U40 enabled by HOST_EN or RADIO_EN through D42/D43. Separate Q42 and Q44 branches | J42 VC1 and J44 rotating mast, shared 5 V / 2 A |
| BANK | U41 and Q43 follow NAV_EN | J43 navigation, nominal 3.3 V |
| BANK | F50 and Q50 follow LOGIC_EN | AXIS_4S at J51 and J52 pin 1, S1 logic buck |
| AXIS_4S | F52, PS1 latched Q52 and external J50 interruption | VM at J51 and J52 pin 3, S1 bridge |
| BANK | F41, Q41 and J40 external interruption | J41 optional ESC |
| BANK | F51, LAB_EN at Q51, isolated U51 and F53 | J53 laboratory, 12 V and floating return |

**Direct 4S means 10–16.8 V at the source.** U50 is removed. Each [S1](../../../actuation/servo/cad/S1/README.md) regulates its logic supply locally. Verify that the controller senses bus voltage and limits phase current. Start with VM open. Inspect profiles, encoder validity and permissions before closing the hardware path. Require a fresh ARM edge after a fault. Removal of logic authority must not rely on the motor slowing down.

**Prototype restrictions.** D59 and S1 D1 are SMBJ18A pulse suppressors. They cannot dissipate sustained braking. With the BMS refusing charge or J50 open, capture simultaneous backdrive energy and bus rise on a current-limited emulator. Verify reverse conduction through Q50/Q52 body diodes, stop opening under load and loss of logic power. The nominal 29.2 V clamp at rated pulse leaves little margin to 30 V switches. Verify actual wiring overshoot, stressed parts and any need for active dissipation before powered motion. The H1 simulation uses a different motor from the S1 bench population.

## Placement and cost

| KiCad measurement | Rev C | Rev D |
| --- | ---: | ---: |
| Outline | 100 × 100 mm | 94 × 100 mm |
| M3 centres | 90 × 90 mm | 84 × 90 mm |
| Copper layers | 6 | 6 |
| Track length excluding pours and barrels | 5,227 mm | 5,382 mm |
| Through vias including stitching | 566 | 599 |
| Fitted parts, paired / independent | 247 / 267 | 262 / 282 |

The two repeated buck layouts occupy the space released by U50 beside the isolated module. The perimeter still has 18 connectors. The J42–44 shells and U51 courtyard approach the right edge and the bottom row sets the other dimension. This routed candidate saves 6% of Rev C area. Further reduction would require another placement or connector study. Check the revised mounts, lid and cable bends on an actual fixture. Some connector and module bodies are absent from the render. Confirm the 1.6 mm stack, filled and capped vias, blue mask and ENIG finish with the fabricator.

USD per assembled PD1 assuming five usable boards of one population. See the [parts and sources](Parts-cost.csv) and [assembly scenarios](Assembly-cost.csv).

| Cost | 8S4P | 12S8P |
| --- | ---: | ---: |
| U40, U41, U51 | 29.07 | 29.07 |
| Other parts including inductors and filtering | 114.85 | 133.04 |
| Procurement reserve | 7.01 | 8.10 |
| Bare PCB | 12.00 | 12.00 |
| Setup, feeders, SMT, inspection and manual completion | 61.84 | 61.96 |
| **Base per board** | **224.76** | **244.17** |
| Low to high per board | 180.43–320.96 | 197.02–345.52 |
| Five boards before rounding | 1,123.80 | 1,220.85 |

The [two TI regulators](https://www.digikey.com/en/products/detail/texas-instruments/TPS62932DRLR/16186271) plus the [RECOM lab module](https://www.digikey.com/en/products/detail/recom-power/REC15E-2412SZ/9598229) replace $169.78 of modules. The actual Rev D cost model uses 79 feeder loads, 81 manual pins, $2.25 per power inductor and 30 minutes of manual labour at $45/hour. [Assembly fees](https://jlcpcb.com/help/article/pcb-assembly-price) and [bare-board starting prices](https://jlcpcb.com/resources/multiple-layer-pcb) are planning inputs. The range varies sourcing, reserve, labour and fabrication. Totals use unrounded amounts. No supplier quote, S1 boards, firmware, functional test, new braking hardware, deck laminates, harness, pack, shipping, tax or duty is included.

## Conversion and idle current

Both [TPS62932s](https://www.ti.com/lit/ds/symlink/tps62932.pdf) use the floating RT selection for 500 kHz, 10 nF soft start, 100 nF bootstrap, 10 µH [SRP6060FA-100M](https://www.digikey.com/en/products/detail/bourns-inc/SRP6060FA-100M/9351136) candidates and two 22 µF outputs each. Feedback targets 5.000 and 3.296 V. Verify stable startup, bias-adjusted capacitance, light-load ripple and aggregate overload. PS1 stays on U1 when service power is off.

* U40 and U41 together draw a typical 4 µA in shutdown or 24 µA enabled without switching. These figures exclude dividers, control paths and consumers. Check EN leakage, especially the internal pull-ups during MCU reset.
* With R501 at 47 kΩ and R521 at 22 kΩ the two enabled gates draw 307 µA at 14.4 V under ideal 10 V clamps, or 1.48 Wh over 14 days. Pull-ups are unchanged. Verify slower turn-on, inrush, release, zener knee and VGS under load. Bank, axis, VM and ESC telemetry now use 300 kΩ over 33 kΩ. Ratio is unchanged from 200 kΩ over 22 kΩ. Verify ADC acquisition and leakage at 29.7 kΩ source impedance. R2/R3 and BANK telemetry draw 95 µA together at nominal pack voltage.
* At 14.4 V the [S1 D.3 profiles and stop screen](../../../actuation/servo/cad/S1/README.md) give 7.37 mW for two sleeping axes plus their feed, and 177.87 mW for both enabled before motor loads. These are partial estimates inside the 1 W allocation. Both rails are shared. Keep the local inhibit on an idle axis while its neighbour moves. Verify simultaneous braking into a non-receptive pack before use. Each S1 now has a local pulse load downstream of J50. Test each alone because the lower threshold can take both axes. The selected FIT1034 uses direct 10–16.8 V through S1. Its controller limits the effective voltage command to 16 V and reserves the common shunt sampling interval. Verify actual peak currents and thermal response.
* The [REC15E-2412SZ](https://recom-power.com/pdf/Econoline/REC15E-Z.pdf) supplies 1.25 A maximum. Q51 removes primary power outside lab windows. Check startup at the low pack limit, F51 margin, actual peak demand, fault interruption and telemetry backfeed. CTRL and TRIM are intentionally open.

These [calculation inputs](../analysis/quiescent.py) describe individual paths. No idle credit has been applied to the mission budget.

## Assembly selection

The battery stays 4S8P in both cases. Select only one complete solar population with everything disconnected. J10 is port and J11 starboard. Each takes four positive/negative pairs in order from pin 1. Pins 2 and 6 return to ground. Pins 4 and 8 must reach ground only through the selected circuit. The laminates need independent leads and bypass protection per four cells. D100–107 protect whole zones and cannot substitute for internal bypasses on twelve-cell zones.

| Solar option | R111/113/115/117 | R121/123/125/127 | F100/102/104/106 | F101/103/105/107 | Fitted |
| --- | --- | --- | --- | --- | ---: |
| 32 catalog strips, 4 cells per zone, 8S4P | Fit | Omit | Omit | Fit | 262 |
| 96 custom strips, 12 cells per zone, 12S8P | Omit | Fit | Fit | Fit | 282 |

**8S4P only** — also omit U, Q, C and R at each of 100, 102, 104 and 106. Keep D100–107 installed in both variants. The 12S8P build needs all eight complete blocking channels. Converting an assembled board requires rework. Use the correct placement list from the start.

Fitting both links shorts a zone. A complete tap branch in paired mode exposes a midpoint to the combiner. Inspect every strap and test continuity before attaching any source. Up to eight [LTC4412](https://www.analog.com/media/en/technical-documentation/data-sheets/ltc4412.pdf) channels steer current into PV_SUM. Four conduct in the paired build. Verify dark current and reverse isolation with an unpowered input. J12 breaks the combined output only. The deck side remains live in sunlight.

## Harness and controls

| Interface | Connections in pin order and design intent |
| --- | --- |
| J1 | BANK, BANK, GND, GND from a separately fused, disconnectable, BMS-protected pack. The BQ76922 stays in the pack. |
| J12, J40, J50 | Each has two source contacts then two downstream contacts. Use external rated interruption for PV, ESC and motor power respectively. Keep both motion loops open during bring-up. ESC_EN is independent of the drive latch. Require physical stop on both loops. |
| J20, J32 | Pack NTC and ground at J20. Pack SCL, SDA, alert, active-high PACK_PERMIT and ground at J32. Require compatible 3.3 V signalling, powered-off isolation and a separate fail-low permission source. |
| J3 | LOCAL_RUN, HEART, RAIL_OK, OWNER_OK, MOTION_OK, ground. HEART is shared with J31. Use a single driver. Provide independent physical run status. |
| J30, J31 | J30 carries AON reference, SWDIO, ground, reset, SWCLK and boot. J31 carries PD1 TX, RX, ground and host heartbeat. Prevent external back-power. |
| J41 | Two interrupted ESC supply pins followed by two returns. Check motor transients and regeneration before connecting an ESC. |
| J42–44 | Output then ground. Host and mast share U40's 5 V, 2 A budget. NAV3 uses U41 at 3.3 V. The two 1.5 A branch fuses allow aggregate overload. |
| J51–52 | Wing and helm each get AXIS_4S, ground, interrupted VM, ground. F50 is common to logic and motion. Verify combined stall and startup. |
| J53 | Fused 12 V lab and isolated return from U51. Maintain separation at the payload and telemetry boundary. Functional isolation only. |

The [TPS62177](https://www.ti.com/lit/ds/symlink/tps62177.pdf) feeds the always-on domain. U3 watches the [STM32U575](https://www.st.com/resource/en/datasheet/stm32u575ri.pdf) scan and U7 monitors host heartbeat. U4–U6 require permits and a fresh rising ARM edge. Test missing heartbeat at startup, watchdog grace, simultaneous brownout and permit loss, stuck-high ARM and reset recovery. Firmware must withhold PS1_OK until observations are fresh. U31 holds the SPI journal. Measure sleep draw with every load command low.

## Charge and layout review

U21 requires CHG_REQ and PACK_PERMIT. Q14 controls the opposing PV switches and Q24 pulls CE low. These actions share one enable. Before asserting it, demonstrate that the [BQ25756E](https://www.ti.com/lit/ds/symlink/bq25756e.pdf) is accessible and safe with PV disconnected, including its reset defaults. If initialization needs PV first, separate the controls before release. Keep reverse mode off. Enable and verify MPPT explicitly. Firmware is absent.

R215/R216 target roughly 16.3 V nominal. R200/R214 and R201/R213 target about 4.5 A input and 2 A charge respectively. These are sizing estimates. Verify programming ranges, sense tolerances, battery limits, TS response, startup and termination into emulators first. R201 measures charger output including vessel load. Use independent pack current for battery decisions. F20 connects the charger to BANK, so removing the pack does not guarantee a dead bus.

F.Cu and B.Cu carry signals and power, In1 and In4 provide returns with a cutout at the isolated output. In2 and In3 carry routes and the BANK and PV_SUM pours respectively. R202–205 take the sense lines directly from the shunt lands. Review switching loops, sense noise, gate drive, trace necks and via currents against the chosen stack-up. Specify filled, capped vias under U20. Check land patterns, pin one, actual part suffixes, fuse interruption, thermal limits and effective capacitance before ordering. Verify low gate-voltage conduction especially on NAV3. Verify the complete transient envelope at the module and both S1 inputs.

KiCad 10.0.8 reported zero ERC and DRC violations, unconnected pads or parity discrepancies for both populations. The XML check compared 951 pins, including connectivity among 95 shared PS1 pins, and rejected 48 individual link, fuse and branch population errors per variant. The schematic identifies source pins at the pack and regulator output. Several IC supply pins remain passive. ERC cannot establish proper rail sequencing or correct vendor pin assignments. No hardware, energy or 14-day deployment qualification follows from these checks.

## What fits the deck?

Preserve two 600 × 90 mm passive laminates. Split each into four zones along the boat. Route both ends of each isolated zone to configuration links on PD1. Label the pairs P1–P4 and S1–S4 aft to forward. The [native design](../../../../../models/science/solar.sysml) uses nominal dimensions in metres.

| Item | Quantity for one boat | Source and open condition |
| --- | ---: | --- |
| 125 mm Ne3 back-contact silicon, one-sixth cuts | 32 good strips | [LinkSolar catalogue and variant prices](https://linksolar.net/products/sunpower-solar-cells-125mm-cut). Select the ordinary sixth-cut ten-original-cell pack, 60 pieces for US$57.68 listed before shipping and tax. Confirm variant stock and matched current. |
| Higher-voltage alternative | 96 matched custom cuts | [Custom cutting service](https://linksolar.net/blogs/guide/sunpower-ibc-solar-cell-custom-cut-service). Request 125 × 6.25 mm, or an electrically equivalent section, with working contacts. Dimensions, yield, cost and encapsulation await confirmation. |
| Charge controller | 1 × BQ25756ERRVR | [TI data sheet](https://www.ti.com/lit/ds/symlink/bq25756e.pdf), 36-pin VQFN. Include external bridge, inductor, shunts, filters, protection and thermal sensing in PD1's parts and area budget. [Evaluation hardware](https://www.ti.com/tool/BQ25756EEVM) for bring-up only. |

A zone is 150 × 90 mm. Lay the 125 mm dimension fore and aft. Four nominal 20.8 mm strips with three 0.5 mm gaps occupy 84.7 mm, leaving 2.65 mm per long edge and 12.5 mm at each end. Bare silicon totals about 35 g using the vendor mass. That excludes wiring, cover, substrate, encapsulant and PD1. Edge pieces may have clipped corners. Sort on measured current, inspect contacts and reject cracked or shaded outliers. Do not assume the residual width can seal a marine laminate. The [supplier inquiry](supplier-inquiry.md) requests the missing tolerances and test evidence.

## Which connections work?

Here S counts series cells per string and P counts parallel strings. The [cell replay](../../../assembly/analysis/deck_cells.py) uses actual nominal rectangles in the [H1 weather experiment](../../../assembly/analysis/solar.md), one bypass per four cells, a 0.35 V bypass drop and a 0.05 V reverse-blocking allowance per conducting string. It maximizes power at discrete bypass voltages inside the controller's 4.2–36 V operating range. Results below use 16 × 4 rays per cell, one tracker, and the original conversion, load and controller allowances. The two-tracker case separates sides.

| Cut and links | Nominal array at peak | Available summer Wh/day | Summer starts above reserve / 276 | With 25% less production | All starts / 1,083 |
| --- | --- | ---: | ---: | ---: | ---: |
| Sixth, 4S8P | 2.5 V | −0.96 | 0 | 0 | 0 |
| Sixth, 8S4P | 5 V, 20.16 W | 72.04 | 276 | 265 | 580 |
| Sixth, 16S2P | 10 V, 20.16 W | 58.77 | 271 | 204 | 476 |
| Sixth, 16S2P, two trackers | 10 V, 20.16 W | 64.85 | 276 | 236 | 515 |
| Custom, 12S8P | 7.5 V, estimated 18.17 W | 73.10 | 276 | 265 | 578 |

**Bench first.** Put zones 1 and 2 in series, and 3 and 4 in series on each side. Parallel the four protected strings. The eight zones then have four independent current paths. One shaded zone can suppress its neighbour. A 15% voltage reduction gives 5 × 0.85 − 0.05 = 4.20 V at the converter, with zero margin for additional drops, tolerances or a higher programmed floor. The replay accepts equality at that boundary. It offers no startup assurance. Below the floor the discrete model gives no peak credit, even if a real panel might still deliver some power away from its peak. The negative entry is the assumed electronics draw.

**Preferred if manufacturable.** Twelve narrow strips per zone leave 4.75 mm at each long edge with 0.5 mm gaps. The eight separately protected strings can share one tracker. After the same voltage reduction and blocking loss, the full string gives 6.325 V. One group bypassed gives only 3.85 V in that stress case. Area scaling assumes intact electrode paths and unchanged current density. Require measured curves before choosing the cut. A second tracker added no summer coverage in either preferred topology. Under a 25% output loss both designs missed eleven starts. The idealized 21.6 W comparison cannot qualify either installation.

## What goes on PD1?

1. **Sources.** Use passive encapsulated bypass protection across each four-cell group. Route floating zone pairs through a service isolation boundary. Use keyed, de-energized configuration links followed by per-string fault protection and reverse blocking before combining. Dimension from measured cold open-circuit voltage, short-circuit current and backfeed from every other string. No common negative ahead of series links. Keep illuminated source terminals touch-safe.
2. **Conversion.** One shared maximum power point tracker drives the charge converter. Use the [TI reference topology](https://www.ti.com/product/BQ25756E) with four external switches, Kelvin current sensing, an inductor and local capacitors. Verify low-voltage gate drive and start, charge current measurement under vessel load, thermal rise in the sealed core, radio interference and the PS1 supply under a converter fault. Include losses of every string and link. Do not infer component ratings from the roughly 4 A array operating current.
3. **Battery boundary.** Connect through the protected pack path, preserving pack isolation, the BQ76922 and independent local drive interruption. The [P45B data sheet](https://www.molicel.com/wp-content/uploads/INR21700P45B_1.4_Product-Data-Sheet-of-INR-21700-P45B-80109.pdf) gives 4.2 V per cell. A 16.8 V stack ceiling does not guarantee each cell is in range. Resolve tolerance, derating, taper, temperature and termination against actual cell and net battery current, including simultaneous loads. No submerged charging. Verify the PV stage cannot energize a disconnected battery connector or boot the loads across an open disconnect.
4. **Control.** Hold active-low CE inactive in hardware through startup and faults. Require independent isolation because CE can be disabled in configuration. Keep bypass and reverse off. The local supervisor must verify limits and enable MPPT over I²C after reset. MPPT defaults off. Check both hardware undervoltage and programmed sweep floors, loading and watchdog resets. VC1 receives timestamped validity, voltage, current and faults. Lost permission or stale pack status inhibits charge. No load or motion permission follows from sunlight.
5. **Acceptance.** Sweep real curves hot, cold, under moving shade and with a failed bypass or open string. Record available and delivered Wh, dark draw, peak temperatures and battery current through termination. Challenge pack removal under illumination, brownout, missing temperature, protection trips, failed isolation and PS1 reset. Prove local separation and fresh readiness before reconnecting. Keep the battery-only reserve calculation until evidence supports an installed configuration.

Run `uv run python -m projects.vessel.assembly.analysis.deck_cells` to write `build/analysis/h1-solar/deck-cells.json` with model, driver, weather and runtime fingerprints. The 8 × 2 grid gave 71.54 and 72.94 Wh/day for the paired catalog and independent custom cases. Refinement changed neither nominal summer count. The simulator omits startup hysteresis, actual I–V curves, charge taper and laminate damage.
