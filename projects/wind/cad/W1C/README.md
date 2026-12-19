# W1 Rev C · four-shot masthead wind sensor

16 December 2026 · Bench design · KiCad 10

Open [W1C_Wind.kicad_pro](W1C_Wind.kicad_pro) with its local libraries. Start with the [schematic](W1-Schematic.pdf), [probe and rework maps](W1-Bench.pdf), [board view](W1-Front.png), [fixture geometry](W1-Geometry.pdf) and [selector schedule](W1-Frame.csv). The [assembly BOM](W1-BOM.csv), [placement](Placement.csv) and [contact coordinates](Pads.csv) describe the 60 mm, four-layer board. Read coordinates from the top, A at noon, with the origin at the upper left of the bounding square.

## What to assemble

The board carries 82 surface-mount packages and 47 bare probe lands. The leaded LQFP48 replaces the Rev B QFN. Individual resistors and capacitors are 0603 or larger. Use paste and controlled reflow for U6, a 2 mm WSON with an underside ground pad. Inspect that joint before fitting the wire harness. Keep the underside accessible. Check capacitor bias, array land dimensions, clearances and the actual fabricator's stack and drill limits before ordering.

Seven isolated four-resistor arrays replace 28 placements. Each package has pairs 1–8, 2–7, 3–6 and 4–5. RN30 and RN40 serve A and C. RN34 and RN44 serve B and D. Removing a drive or tap array disables both ports in that group. Use external dummy connections for individual isolation. RN12 biases both selector outputs on both channels. Check coupling within each array.

The [470 Ω drive array](https://www.digikey.com/en/products/detail/yageo/YC164-FR-07470RL/5952731) reduces the idealized reversal peak to 59.24 mW per element at 5.25 V with both arms 1% low. The earlier 330 Ω proposal exceeded 62.5 mW even at 5 V. Check actual ringing, pulse ratings, package dissipation, temperature derating and acoustic amplitude before accepting the change.

## Power and capture

1. With power removed, check rails, orientation and continuity. J1 carries regulated 5 V, return, head TX and head RX in order. Use 3.3 V logic. Keep both leads of each transducer floating. Never feed power from SWD or a serial adapter.
2. Begin with RUN, TEN, SEL and SEL2 low. Leave the bridge inputs low. Use R1 for total energy, R2 for bridge VM and R3 for the external analog supply including its switch. Replace one link at a time with a current shunt while unpowered. R7 connects V33 to VDDA and VREF+. Internal PGA and DAC current bypasses R3.
3. Enable the external stage, establish the buffered PA4 DAC reference near half supply, and confirm settling at TP14 and TP44. Check startup and shutdown for clamp injection, especially with AV33 off. Connect the internal ×8 gain networks to VINM0 on PA3 and PA5. Confirm the reference can drive both networks. Check headroom and offset before applying full bursts.
4. U3A feeds PA1 through G1, visible at TP12 and TP13. U3B feeds PB14 through G12 at TP42 and TP43. Select OPAMP1 VINP0 and OPAMP2 VINP1. Internal routing targets ADC1 IN13 and ADC2 IN16. TP15 and TP45 expose PA2 and PA6 only in external diagnostic mode. They cannot monitor internal ADC routing simultaneously.
5. Use a common trigger, simultaneous conversions and paired DMA records. The target is 1 MS/s per channel for 1,024 samples including the burst. Verify clocking, settling, first conversions and overrun behavior on the fitted silicon. Latch the addresses with selectors disabled. Enable the two neighbors and TX path before starting the burst. Stop drive and disable selectors before readdressing. Never select the transmitting port on either receiver.

## Evidence still needed

Compare quiet capture, PWM with U6 asleep, then driven 2.2 nF dummy loads. Repeat with mounted elements without the reflector. Install it at 25 mm, then move to 29 mm. At 343 m/s the estimated 167.48 µs arrival falls inside the 200 µs burst. Look for a 20.65 µs delay on **both** channels while electrical coupling stays fixed. Preserve unclipped raw records, marker and bridge waveforms. Compare sequential, concurrent and swapped assignments for skew and correlated errors. Test reversed flow, wet faces, post wake and energy over whole 1 Hz frames.

The [planning costs](W1-Plan.csv) total $99.42 with 20% contingency. The 1.28 mW concurrent and 2.04 mW sequential figures are estimates. The [audit](Checks.json), [ERC](erc.rpt) and [DRC](drc.rpt) cover connectivity and layout. Firmware, manufacturing release, acoustic performance, sealing and installed qualification remain open.

## Mechanical fit study

Open the [SolidCraft model](W1-Head.sc), [STEP export](W1-Head.step) or [body measurements](W1-Fit.json). A faces +Y, C faces +X and Z points toward the lid. The 15 separate solids represent a fixture. The nominal envelope is 66 mm diameter by 50 mm high. Changing gap from 25 to 29 mm lowers the reflector and extends the tube, adding 4 mm to overall height. The flat faces remain fixed.

I assumed 9 mm transducer bodies, 1 mm radial isolator walls, a 4 mm cable bore, 1.6 mm board and a removable 2 mm lid. Both configurations have 6 mm for lead routing over the transducer backs and 4.4 mm above the bare board. The 12 wire holes follow the KiCad contact centers, including the offset of J4. The rim supports the underside outside a 29 mm radius. Inspect actual lead bend radii, solder fillets, component heights, fit tolerance and tool access. The model omits copper, components, wires, strain relief, retainers, fasteners and sealing details. The post length change represents two fixture settings. A physical adjustment mechanism remains open.
