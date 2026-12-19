# W1 Rev D · JLCPCB Economic assembly candidate

16 December 2026 · Single-sided population · Four copper layers · Bench evaluation

Rev D keeps the 60 mm circular board, 12 wire holes, 47 probes, four adjacent reflected paths and two concurrent receive channels. The changes target JLCPCB assembly fees. Rev C already fits all components on one side. It remains the hand-assembly reference.

## Review and quote files

Open [the editable project](W1D_Wind.kicad_pro), [schematic](W1-Schematic.pdf), [top view](W1-Front.png) and [bench map](W1-Bench.pdf). The [assembly BOM](W1-BOM.csv) includes the external connections. For a budgetary quote use these three files separately.

* [Bare board Gerbers and drill](JLC-Gerbers.zip) specify four copper layers, both masks and legends, top paste and a round profile.
* [JLC BOM](JLC-BOM.csv) maps 26 catalog codes to 104 placements. A code selects a specific part. Preserve the 0.1% gain ratios and C0G/NP0 filter capacitors.
* [JLC placement file](JLC-CPL.csv) uses millimetres with the same absolute origin as the plots. The board center is (130, −105). All placements are Top. Angles are counterclockwise from KiCad library zero. The [assembly drawing coordinates](Placement.csv) use the bounding square's upper left and positive Y down.

Request a single design, 1.6 mm FR-4, standard four-layer stack, green mask, lead-free HASL and Economic top SMT. The [capability table](https://jlcpcb.com/capabilities/pcb-assembly-capabilities) covers this size, layer count and 0.5 mm minimum lead pitch. Confirm round-board handling, breakaways, edge access, stack, hole sizes and any finish surcharge in the actual quote. No panel rails have been added. Keep all wire pads, test points and the bottom free of paste. Hand-wire the four floating transducer pairs and pigtail after assembly.

Review each populated position against the [pin-one offsets](Pin-one.csv). In the top view with A up, U6 pin 1 is at lower right. Check U1, all selectors, SOIC, supply devices and all twelve diode packages. See [JLC placement guidance](https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2). KiCad and supplier zero rotations can differ. No supplier placement preview, stock reservation or DFM acceptance has occurred.

## How the cost changes

The [comparison](Cost-comparison.csv) uses the same price basis for both designs. All figures are USD per assembled board including the inherited $8 bare-board allowance. The last column adds $46.88 for the four elements, housing, harness and mount, then 20% contingency.

| Quantity | C Economic | D Economic | Saving per board | D complete head |
|---:|---:|---:|---:|---:|
| 2 | 46.05 | 38.54 | 7.51 | 102.51 |
| 5 | 30.24 | 26.42 | 3.82 | 87.96 |
| 10 | 24.97 | 22.38 | 2.59 | 83.11 |
| 20 | 21.52 | 20.36 | 1.16 | 80.69 |
| 30 | 20.64 | 19.69 | 0.96 | 79.88 |

At five units the board lot falls from $151.22 to $132.10. The hypothetical Rev C hand build at the same indexed component prices costs $17.54 per board excluding labor, tools, paste, procurement minimums and rework. Rev D adds $8.88 per board over that floor. The original $99.42 Rev C full-head budget used a separate retail and allowance basket. Its difference from $87.96 cannot be attributed to the redesign alone.

* Replacing seven isolated networks with 28 Basic resistors removes four Extended codes and restores individual port isolation. The [cost lines](Cost-lines.csv) show $9.54 of components on C and $9.81 on D. C's unconfirmed 47 kΩ RN12 uses a same-family price proxy only. Do not substitute the proxy resistance.
* [JLC's fee schedule](https://jlcpcb.com/help/article/pcb-assembly-price) gives $8.18 setup, $1.53 stencil, $3.07 per paid feeder and $0.0016 per joint. At 10 paid types D has $40.41 fixed per lot and 333 joints, versus $52.69 and 326 joints on C. The estimate assumes one X-ray charge for C's WSON per board at $1.64 through ten units and $0.82 thereafter through 30. Without that charge the five-board saving drops to $2.18 each.
* The [catalog snapshot](Catalog.csv) uses JLC's public product pages for Economic eligibility and conservative Basic/Extended classes. Unit prices are indicative [JLCSearch](https://jlcsearch.tscircuit.com/) index values retrieved on 16 December, held flat across quantities. Unknown stock is unresolved. The index flags C7502687 as preferred, while its public page showed Extended. If JLC waives that feeder, subtract $3.07 per lot from both assemblies. See [Preferred Extended terms](https://jlcpcb.com/help/article/pcb-assembly-faqs).
* These figures exclude shipping, tax, duties, attrition, excess boards, optional confirmation, fixture charges and promotions. For a quoted bare-board lot, replace $8 with lot cost divided by the quantity assembled. At five units a $1 change in PCB price changes the complete head by $1.20. The [estimate record](Estimate.json) identifies baseline, rates, runtime and input hashes.

## Electrical risk and first measurements

Two enabled gates of the [SN74AHCT126PWR](https://www.ti.com/lit/ds/symlink/sn74ahct126.pdf) replace the WSON driver. Each gate drives a separate line, with no paralleled outputs. The 5 V supply uses R2 and C30. The former V33 driver bypass C31 is removed. RUN enables both outputs, with R60 holding them off during reset. The two unused gates have grounded enables and inputs and open outputs.

Each active leg has 330 Ω before U7 and 470 Ω after it. An ideal 10.5 V differential reversal into two 1%-low 800 Ω arms gives 6.63 mA, below the 8 mA recommended output current. That calculation excludes selector and trace capacitance ahead of the 470 Ω resistors, ringing and piezo resonance. A 2.2 nF capacitor model at 40 kHz predicts 1.47 dB less fundamental voltage than C. It does not establish acoustic amplitude. Verify edge current, logic levels, overshoot, recovery and temperature. The buffer lacks the original driver's protection. Avoid partial power and never drive its inputs with R2 open. Keep RUN and PWM low between shots and measure sleep current. The Rev C power estimate does not apply directly.

1. Use regulated 5 V on J1.1 and ground on J1.2 with 3.3 V UART on pins 3 and 4. Measure whole-head energy at R1. Verify the external stage and PA4 reference before capture. R3 measures the switched external stage only.
2. Compare quiet, PWM with RUN low, and 2.2 nF dummy loads. Probe OUTP/M at the U6 side of R26/R27 and TXP/M at TP47/48. Check for leakage on both live receivers. Never ground a piezo terminal.
3. Follow the [frame schedule](W1-Frame.csv). Set addresses with RUN, TEN, SEL and SEL2 low. Select both neighbors, establish drive and capture both channels through the full burst. Disable the driver and selectors before changing addresses. Compare swapped and sequential records.
4. Compare mounted elements without the reflector, then 25 and 29 mm gaps. Look for both arrivals shifting about 20.65 µs despite the 200 µs burst overlapping nominal arrival. Check for clipping, wet or weak returns and quiet-air skew against C. Accept the buffer only after checking both channels and measuring input energy at 1 Hz.

[Connectivity audit](Checks.json) · [ERC](erc.rpt) · [DRC and parity](drc.rpt) · [Contact coordinates](Pads.csv). These checks cover the digital design files. This is a quote and bench candidate with no fabrication release or installed qualification.
