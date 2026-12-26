# N1 mast AIS receiver

**Selected for primary watch. Hardware qualification is open.** Use the [pilot build and production plan](production.md) with the [STM32WL33CCV6A](https://www.st.com/en/microcontrollers-microprocessors/stm32wl33cc.html) A suffix. The [two-channel simulation](../../analysis/single/README.md) showed severe weak-frame losses at large power differences. The dual Si4362 is the performance benchmark. The [portable receiver core](../../firmware/README.md) still needs board integration and hardware timing tests.

![Component view with the antenna at the top and the four-pin connector at the root](N1.png)

[KiCad 10 project ZIP](N1-KiCad.zip) · [Board](Node_AIS.kicad_pcb) · [Schematic](schematic.pdf) · [Front](Front.png) · [Rear](Back.png) · [3D GLB](Node_AIS.glb) · [Mechanical STEP](Node_AIS.step)

See the [M1 wing installation](../../../../rig/mast/cad/README.md) for the straight-wire fit, cradle, spar, rib openings and rotating cable exits.

The [JLC geometry report](JLC-layout.json) supplements [project rules](Node_AIS.kicad_dru). U1 is at the 0.40 mm Economy pitch and 0.15 mm different-net pad gap limits. Check the top mask webs and nine exposed-pad paste windows on U1 before assembly. Read 3V, IO and CK under their respective probe pads. The lower probe is GND. Local Node footprints preserve the electrical pad geometry and use the updated front legend.

## Mechanical and electrical interfaces

The PCB is 40 mm along the span, 24 mm wide and 1.6 mm thick. It uses 74% less laminate area than the 150 × 24 mm [F3](../foil/README.md). The radiator still needs its full span. Recheck the wing cradle for 1.6 mm material, strain relief and the mating housing. No mounting holes are provided.

With the component face visible and J1 up, solder the upper arm into the right UP hole (J1.1) and the lower arm into the left DN hole (J1.2). Both holes are plated, 1.35 mm diameter on 5.08 mm centers. Use 1 mm phosphor bronze with independent insulated supports. Start with straight arms cut long for trimming. Route the lower arm clear of the board and cable. Neither arm connects directly to board ground. The [ADT1-1+](https://www.minicircuits.com/WebStore/dashboardPdf?model=ADT1-1%2B) secondary uses pins 4/6, primary 3/1. D1 protects the board side only. Keep both wires internal to the wing.

J2 is a root-facing [JST GH SM04B-GHS-TB](https://s3.amazonaws.com/snapeda/datasheet/SM04B-GHS-TB%28LF%29%28SN%29-_JST_Sales.pdf#page=2) with GHR-04V-S mate. Pin 1 is the leftmost signal pad on the component face. Confirm continuity on the cable before connecting. This pinout is local to N1.

| J2 | Function | Host connection |
|---|---|---|
| 1 | +5 V input | Regulated 5 V |
| 2 | GND | Common return |
| 3 | Node TX, PA9 / USART1 | Host RX, 3.3 V logic |
| 4 | Node RX, PA8 / USART1 | Host TX, 3.3 V logic |

Use a short harness, keep UART pins undriven when unpowered and verify baud rate and framing with the firmware. J2 has no reverse-polarity protection or differential line driver. Test points TP1 through TP6 are 3.3 V reference, SWDIO (PA2), SWCLK (PA3), reset, boot (PA10) and ground. R1 holds boot low. Drive it high at reset only for the ROM loader. Use the [SWD1 jig and shared probe](../../../../../test_equipment/swd_jig/cad/SWD.md) with J2 supplying power before installing the antenna. Six rear contacts duplicate the front probes and have no paste.

## RF assumptions and bench tuning

On RF1, T1 and D1 feed the C16–R4–C17 antenna matching network. Fit only R4 (0 Ω) initially. It feeds a three-resonator preselector, optional shunt C4, series L4 and shunt C5. There is no external amplifier, splitter or transmit network. Keep both transmit outputs and the separate wake receiver disabled. The two 8.2 pF series capacitors block DC. The layout keeps the input pair over a copper clearance up to T1, with a ground plane beneath the single-ended filter. The remaining inner plane distributes 3.3 V. The rear carries short digital routes and ground fill.

ST gives **176 − j265 Ω at 169 MHz** at maximum receive gain in [DS14221](https://www.st.com/resource/en/datasheet/stm32wl33cc.pdf#page=48). Using this proxy at 162 MHz, the parallel admittance is about 1.74 + j2.62 mS. Another 3 pF adds roughly 3.05 mS of susceptance. The resulting parallel network is about 49 − j161 Ω. Series 160 nH adds about j163 Ω. This explains the initial L4/C5 fit. Parasitics, gain state and the frequency shift matter. C4 is open. ST's [169 MHz design](https://www.st.com/en/evaluation-tools/stdes-wl3c4eew.html) includes a transmit path. I could not retrieve its schematic archive. N1 uses a calculated receive match and the [MB2029 supply schematic](https://www.st.com/resource/en/schematic_pack/mb2029-lowband-b01-schematic.pdf#page=4) as a reference. Its low-band RF values are not used.

1. Power the board from a current-limited supply. Verify 3.3 V, internal regulator feedback, VCAP, reset and SWD before radio activation. Check L5/L6 peak current and effective capacitances. Trim the internal oscillator load for the chosen 48 MHz crystal. Measure reference drift over temperature.
2. Lift R4 with power off and use the split measurements below. Restore R4 and remove the coax before checking the whole receiver.
3. Test a 161.9875 MHz center and the 162 MHz control at 125 kcomplex samples/s. Inject simultaneous valid frames, reversing strong and weak channels. Compare decoded frame counts, buffer overruns and supply current against the dual reference. Include converter interference, active nearby radios, orientation and cable changes. Measure the proposed 35 mW nominal and 50 mW budget at J2 (7 and 10 mA respectively at 5 V). Neither is verified.

### RF1 probe map and matching procedure

Hold the [component side](Front.png) toward you with J1 above T1. Directly above R4, read the five exposed lands **GND · A · GND · B · GND** from left to right. The square lands are braid returns. The two rounded pads in that row are signals. Both rounded pads in the row above are ground. Check the RF1 marking before probing.

| Contact | Center in mm from upper left, right and down | Circuit with R4 removed |
|---|---|---|
| A, C16 pad 1 | 13.05, 7.15 | T1, both dipole arms and D1 |
| B, C17 pad 1 | 15.40, 7.15 | C1 through the preselector to the powered receiver |
| C4 pad 1, right | 14.875, 12.10 | Remove C3 to isolate L4, C5 and U1. C4 pad 2 is ground. Extra braid land at 11.12, 12.10. |

1. **Prepare the leads.** The shared kit uses two [Amphenol 135101-02-12.00](https://www.digikey.com/en/products/detail/amphenol-rf/135101-02-12-00/2003905) 50 Ω RG-174 cables. Confirm standard SMA female instrument ports. Cut each at the midpoint for four roughly 15 cm leads. Check center and shield continuity separately and reject shorts. Clamp the jacket to the fixture before soldering. Keep the stripped length short. Attach one center to A or B and braid to the neighboring square ground lands. Avoid bridging the other signal. Use one lead at a time and disconnect it before any rework. Never ground either J1 arm.
2. **Establish the reference plane.** Remove R4 with power off. Use the reflection port and open, short and 50 Ω load standards at the solder end with the same return geometry, or characterize and de-embed the fixture. Check against an independent known load after reconnecting. Record residual error, reference plane, instrument power, attenuation and cable routing. Calibration at the instrument alone includes the cut lead in the result.
3. **B before fitting arms.** Protect the analyzer from DC. Confirm source level at the board, start attenuated and keep TX disabled. Power the receiver at fixed gain. Sweep 150–175 MHz and save complex S11 at 161.975 and 162.025 MHz. Check stability with a change of stimulus level. Try C5 around 3 pF and L4 around 160 nH, leaving C4 open initially. If isolating the filter, restore C3 before checking B again. See [optional bench values](tuning.csv).
4. **A after fitting arms.** Switch off power, fit the supported dipole and repeat the sweep in the wing dry and wet. Choke the measurement lead and move it to check common-mode effects. Trim long straight arms equally in small steps only if resonance is low. A provisional target is S11 at or below −10 dB at both markers. Save the impedance before changing parts. If needed, use the measured complex impedances to select shunts at C16 and C17 and a series element at R4. Check the series part fits the resistor pads. A split sweep excludes the series element.
5. **Restore and compare.** Remove all leads, fit the recorded network, inspect and verify continuity appropriate to the fitted parts. Recheck using an isolated balanced fixture at J1 with arms disconnected, then by reception in the installed configuration. Compare calibrated frame recovery against the dual Si4362 benchmark. Return loss alone cannot establish antenna efficiency or sensitivity.

## Fabrication and home reflow

[Four-layer bare board](N1-bare.zip) · [Separate top stencil](N1-stencil.zip) · [BOM](N1-BOM.csv) · [Reflow placements](reflow.csv) · [Raw positions](positions.csv) · [ERC](erc.rpt) · [DRC and parity](drc.rpt) · [Checksums](manifest.json)

Use KiCad 10 stock libraries with the included Node libraries. The project ZIP is editable. The board ZIP contains four copper layers, masks, legends, profile and plated drill. The stencil is separate. Verify the stack and 0.14 mm clearance, 0.15 mm minimum trace, 0.30 mm via drills, QFN mask webs and JST cable overhang in the fabricator preview. The board has no controlled impedance sign-off. Confirm actual land compatibility and availability before ordering. The BOM contains candidate series and specifications, so it needs procurement review before automated assembly. Coordinates use KiCad's absolute origin in mm with negative Y.

For home reflow use a thin stencil (start at 0.10 mm) and check the 0.4 mm pitch U1 with magnification. Its 4.3 mm exposed pad has nine paste windows. Check pin 1 on U1, U2, T1, D1 and Y1. Confirm all 31 placements before heating. Inspect for bridges, supply shorts and exposed pad wetting. C4, C16 and C17 have no paste. Hand-fit J1 after reflow. No parts are fitted on the rear.

SH1 provides two rows of grounded lands for an optional [SolidCraft bridge](Bridge.sc) ([STEP](Bridge.step)). Its center is 12 mm from the left edge and 19 mm from the antenna edge, with 21.8 mm between wall centerlines. The 4.2 mm high roof is an open-ended experiment with 0.2 mm sheet and ten feet. Fit it after initial tests. It covers the boot pad and may alter tuning. Check bend allowances and tool access before forming. The unshielded model shows package envelopes and excludes cable, wires and this removable cover.

The [release check](../../analysis/node_release.py) compares the KiCad XML netlist against the pin contract, checks the exported profile and drill, matches paste to placements and packages the ZIPs. Run with `python -m projects.vessel.sensors.ais.analysis.node_release` after KiCad exports into `build/analysis/ais/node` (N1.xml, fab and paste) and the project folder (reports and positions.csv). Hardware and fabricator review remain open.
