# W1 Wind • Revision A

A 50 mm, four-layer instrument board for the Blue Dog masthead experiment. The question for this board is whether the reflected arrival stays distinguishable from transmitter leakage and ringing while the complete head operates at 1 Hz. Physical evidence is still open. The wired Calypso remains the installation reference.

Open [W1_Wind.kicad_pro](W1_Wind.kicad_pro) in KiCad 10 with both library tables and the Wind libraries beside it. The project includes [W1_Wind.kicad_sch](W1_Wind.kicad_sch) and [W1_Wind.kicad_pcb](W1_Wind.kicad_pcb). Keep a copy before regenerating from the repository.

**At the bench** use [W1-Bench.pdf](W1-Bench.pdf) for the probe and rework maps and [W1-Schematic.pdf](W1-Schematic.pdf) for the circuit. [Pads.csv](Pads.csv) lists probe, resistor and wire lands. [Placement.csv](Placement.csv) uses the same front view, with X right and Y down from the upper-left corner of the enclosing 50 mm square. [W1-BOM.csv](W1-BOM.csv) lists the initial population and off-board loads.

![Component face of the W1 wind board with north up](W1-Front.png)

## Assembly and host connection

The upper face carries 101 SMD parts, including 0402 passives, and 37 exposed 1 mm probe pads. All wire holes are 0.8 mm plated. Hold the board by its rim in the bench fixture, leaving the outer pads clear. The transducers sit independently in compliant 20° seats. Connect each with a short twisted pair from below, retaining both leads clear of the housing, reflector and other cans. Confirm insulation, beam clocking and relative polarity for every element. The square land is P. The board has no mounting holes, on-board socket, reverse-polarity protection or outdoor cable protection. Validate strain relief, enclosure clearance and ingress protection before mast use.

With N at the top, J1 is at lower right. Wire left to right as marked **5 / G / T / R** for regulated 5 V, ground, head TX and head RX. Use 3.3 V UART levels, crossed to the host at 115200 baud. Do not drive UART or debug pins while unpowered. TP34–38 at upper right are ground, SWCLK, SWDIO, NRST and target voltage sense. Use individual probes or a fixture built from the pad coordinates. These pads are neither an evenly pitched connector nor a power input.

The stack is front signal, ground, 3.3 V, rear signal on nominal 1.6 mm FR-4. Minimum track and clearance are 0.15 mm. Vias use a 0.55 mm land and 0.30 mm drill. Review annular rings, mask webs, via tenting, exposed-pad stencil windows, component courtyards and wire fit with the intended process. The stock KiCad render uses nominal body proxies for U1 and U6–U9. Pad geometry comes from the specified UFQFPN and DSG footprints. The render excludes flying leads, mechanical seats and piezos.

## Safe startup and acquisition

1. Power off for every change. Check polarity and shorts, verify R1–R3 are 0 Ω and start with a current-limited regulated supply. The 50 mA input peak is an estimate. Check for current limiting during inrush before interpreting resets.
2. Start with a 2.2 nF C0G dummy across each J2–J5 pair. This represents static capacitance only. Check TP2 and TP3 near 5 V and TP4 and TP5 near 3.3 V. TP6 should discharge when PB0 is low. Allow TP20 to settle after cold start. The 1 MΩ divider and 100 nF capacitor alone have a 50 ms time constant. A 2 ms frame wake assumes established bias. Check the first frame separately.
3. Firmware must initialize PWM, RUN_E/W/N/S, SEL and AFE_EN low. Run PA8 and PA7 from TIM1 only during excitation. With all drivers asleep, turn on PB0, check TP6 and verify the TP14 reference settles near 1.65 V. Validate the nominal 2 ms allowance. Disable PA6 while changing PA5/PA4, then enable PA6 on a sleeping receiver. Never select the driven channel.
4. Wake only the opposite bridge for at least 100 µs before driving. Trigger on TP18 or TP19 for the physical input edge. Use TP17 as a firmware marker on PB1 after checking its skew. Emit eight 40 kHz cycles, then force both inputs low for coast and deassert RUN. Disable SEL before removing analog power. Verify guard time from measured decay. This package contains no firmware.
5. Capture with pretrigger and at least the full 3 ms slot on the scope. The planned ADC record is 1,024 samples at 1 MS/s beginning at transmit. Inspect the first 200 µs without blanking. A 175 µs flight time overlaps drive. It also excludes transducer and analog delay. Retain saturated and failed acquisitions.

## Feedthrough and waveform measurements

Use low-capacitance differential probing or matched high-impedance channels referenced to a nearby G pad. Deskew the channels and note probe loading. **Never attach the ground clip to a piezo lead or bridge output.** Both leads switch. At each port, pad 1 of its 330 Ω resistors is the bridge side. P and M are after these resistors. The numbered A/B pair is after the 1 kΩ taps at the protected mux inputs.

| Port | U2 address PA5 PA4 | Enable | Driver | Disconnect drive | Disconnect receive tap | Protected A / B | Ground |
|---|---|---|---|---|---|---|---|
| E · J2 | 00 | PA9 | U6 | R30, R31 | R40, R41 | TP21, TP22 | TP30 |
| W · J3 | 01 | PA10 | U7 | R32, R33 | R42, R43 | TP23, TP24 | TP31 |
| N · J4 | 10 | PA11 | U8 | R34, R35 | R44, R45 | TP25, TP26 | TP32 |
| S · J5 | 11 | PA12 | U9 | R36, R37 | R46, R47 | TP27, TP28 | TP33 |

Start with **E transmitting to W**. Fix the gain, cable routing, trigger, timebase and probes. Repeat with both directions reversed and with the N/S pair. Restore lifted pairs between independent comparisons.

| Change one condition at a time | What to inspect |
|---|---|
| All bridges asleep, then toggle PWM with all RUN pins low | Compare TP17–19 with TP12 and TP15. A coherent burst here implicates digital coupling. |
| Enable U6 into the dummy, select W | Establish the electrical baseline at TP23/24, TP9/10 and TP12/13/15. Compare TP6 and TP14 for supply or reference movement. |
| Lift R40 and R41 on E, retaining the dummy | A reduction suggests a contribution through the transmitter's receive taps. The changed load can also change edge shape. Verify J2 differential drive. |
| Restore E taps, then lift R32 and R33 on W | Compare measured input and gain with the sleeping receiver bridge disconnected. Disable all attempts to transmit on W during this test. |
| Fit piezos, block the path, then remove and reinstall the reflector | Separate structural and direct coupling from the reflected arrival. Blocking alone changes the acoustic boundary. |
| Increase gap from 24 to 28 mm at fixed 36 mm spacing | At 343 m/s the ideal echo moves later by about 19 µs. Look for this movement in the waveform envelope as well as phase. A stationary switching artifact should stay locked to the drive. Repeat wet. |

For a small-signal check, remove both transducers on the test axis, lift the receiver's drive pair and use a floating, AC-coupled differential source at its P/M lands. Keep bridges disabled. Verify TP20 and mux common mode first. Start with a few mV peak-to-peak at 40 kHz as **measured across TP10 minus TP9**. Avoid 50 Ω termination. Never inject into a powered-down chain. Watch all rails and stay within component limits.

| Observe | Expected behavior to check |
|---|---|
| TP9 / TP10, return TP11 | Selected A and B. U3A inverts A, so compare B minus A with TP12. |
| TP12 | First-stage output, about 8.1 V/V at 40 kHz from the measured mux differential under ideal matched component assumptions. |
| TP13 | Second-stage output, about 9.7 V/V relative to TP12. A 5 mVpp differential sine at the mux predicts about 0.39 Vpp here. |
| TP14 and TP15, return TP16 | Inspect buffered reference and actual PA0 after the 47 Ω / 1 nF network. Compare the ADC record with the scope. |

These are ideal sinusoidal checks from the RC ratios. Source impedance, diode and mux capacitance, finite bandwidth, loading, mismatch and saturation affect a burst. Confirm the input clamp excursions during impacts and rail sequencing. The BAS70-04 parts alone do not guarantee the mux or amplifier ratings.

## Power measurements

Remove only the link under test and fit a series current instrument or a known shunt directly on its two lands. Sense differentially at the shunt itself. The named pads identify the nets and do not form Kelvin connections. Keep supply leads short and verify voltage on the load side. A 1 Ω starting shunt drops 50 mV at the provisional peak. Use a separate low-current range for sleep and check for range-switch transients.

| Link | Upstream / downstream | Meaning |
|---|---|---|
| R1 | TP1 / TP2 | Entire head, including MCU, LDO, mux, VM and analog. Measure the input at J1 for the power budget. |
| R2 | TP2 / TP3 | VM and its reservoir capacitor. Driver VCC and PWM logic remain on the 3.3 V system. |
| R3 | TP4 / TP5 | Input of U5, including the switch and the complete gated receive chain. TP6 is the output. |

Remove the debugger and check for UART backfeed. Integrate simultaneous connector voltage and current over whole one-second periods including sleep, capacitor recharge, UART and retries. Report cold start, steady dry operation, wet retries, idle current and peak separately. Compare R1 with the provisional 5 mW allocation at 1 Hz. R2 and R3 are diagnostic subsets of R1. The earlier 1.68 mW and $95.33 estimates remain unverified. The $8 allowance for passives and clamps now covers 91 parts and needs a small-batch quote.

## Verification boundary

[erc.rpt](erc.rpt), [drc.rpt](drc.rpt) and [Checks.json](Checks.json) record checks of the KiCad design and native configuration identity. They do not establish signal-to-noise ratio, stability, power, acoustic accuracy or masthead performance. The board still needs fabrication review and bench testing.

Pin and package references include [STM32L432KC](https://www.st.com/resource/en/datasheet/stm32l432kc.pdf), [DRV8210P](https://www.ti.com/lit/ds/symlink/drv8210p.pdf), [TMUX1209](https://www.ti.com/lit/ds/symlink/tmux1209.pdf), [TLV9064](https://www.ti.com/lit/ds/symlink/tlv9064.pdf), [TPS7A02](https://www.ti.com/lit/ds/symlink/tps7a02.pdf), [TPS22919](https://www.ti.com/lit/ds/symlink/tps22919.pdf), [BAS70-04](https://assets.nexperia.com/documents/data-sheet/BAS70-04.pdf) and [ABS07](https://abracon.com/parametric/crystals/ABS07-32.768KHZ-7-T). The local footprint library uses [KiCad library assets](https://www.kicad.org/libraries/license/) with project-specific probe and wire lands and STEP model references.

The stock land patterns in Wind.pretty are from the KiCad Libraries team, distributed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with the KiCad design exception. The two adjusted model references described above also use this library license.
