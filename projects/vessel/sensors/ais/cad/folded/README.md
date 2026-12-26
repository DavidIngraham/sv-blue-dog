# Wing AIS • straight and folded prototypes

The [150 mm F3](../foil/README.md) is the shortest routed spring assembly. Compare it against F2 first. W2 tests the long printed radiator. F1 keeps W2's ground length to help separate the effect of shortening the return conductor from changing the antenna. The [installed comparison](../../analysis/counterpoise.md) adds the harness, shields and wing to the initial bench estimates below. All layouts are 24 mm wide on 0.8 mm board stock. The lengths exclude the projecting plug and harness.

| Layout | PCB length | Ground pour length | KiCad 10 and views | Engineering exports |
| --- | ---: | ---: | --- | --- |
| W2 printed | 590 mm | 179.5 mm | [Project](../straight/Straight_AIS.kicad_pro) · [PDF](../straight/schematic.pdf) · [Render](../straight/W2.png) · [3D](../straight/Straight_AIS.glb) | [PCB](../straight/W2-fab.zip) · [Stencil](../straight/W2-paste.zip) |
| F1 folded control | 214 mm | 179.5 mm | [Project](Folded_AIS.kicad_pro) · [PDF](schematic.pdf) · [Render](F1.png) · [3D](Folded_AIS.glb) | [PCB](F1-fab.zip) · [Stencil](F1-paste.zip) |
| F2 folded compact | 171 mm | 136.5 mm | [Project](../compact/Compact_AIS.kicad_pro) · [PDF](../compact/schematic.pdf) · [Render](../compact/F2.png) · [3D](../compact/Compact_AIS.glb) | [PCB](../compact/F2-fab.zip) · [Stencil](../compact/F2-paste.zip) |
| F3 with optional foil | 150 mm | 115.5 mm | [Project](../foil/Foil_AIS.kicad_pro) · [PDF](../foil/schematic.pdf) · [Render](../foil/F3.png) · [3D](../foil/Foil_AIS.glb) | [PCB](../foil/F3-bare.zip) · [Stencil](../foil/F3-paste.zip) |

![F2 with both shields fitted](../compact/F2.png)

Keep the sibling project directories and the parent symbol library together. Each folder has KiCad ERC and DRC reports. All enabled rules, connectivity and schematic parity passed with no ignored PCB checks. The [W1 files](../wing/README.md) retain their original vertical header. Do not use W1 placements or cable unmodified for these boards. Each new top stencil covers the same 36 reflow parts. Hand fit the tuning components, springs where applicable, connector and optional shields. Check sample dimensions and fabricator limits before ordering.

## Root and shielding

![Downward J2](../compact/root.png)

J2 is a 2 × 10 right-angle male header, **2.00 mm pitch**, on the component face. It mates toward the root. Square pad 1 at the right when viewed from above with the antenna up is +5 V. Preserve the [W1 pin numbers and Nucleo mapping](../wing/README.md#bench-host-and-cable) with a 2 mm female to 2.54 mm breakout. Verify pin 1 and continuity before power. The KiCad generic model spans 20 mm across, 6.4 mm tail to top and projects 4.7 mm past the edge. Confirm the selected part's 0.8 mm finished hole compatibility, body setback, socket engagement and cable clearance. The final harness can affect the antenna.

![Receiver and converter covers](../compact/shields.png)

**SH1** covers both radios and crystals. **SH2** covers the buck converter, inductor and local capacitors. The passive splitter, antenna, match and test pads remain accessible. These are custom board-only mechanical parts with grounded solder tabs and nearby stitching vias. They are absent from the schematic BOM. The [receiver cover](../wing/models/Shield_RX.sc) is 22.1 × 34.2 × 3.6 mm, the [power cover](../wing/models/Shield_PS.sc) 16.2 × 10.2 × 3.2 mm. The concept uses 0.2 mm tin-plated sheet with 1.5 mm feet and 0.65 mm relief over masked traces. The [receiver STEP](../wing/models/Shield_RX.step) and [power STEP](../wing/models/Shield_PS.step) show ideal corners. Obtain bend allowance, seam and forming tolerances before making tooling. Verify tab seating, solder access, electrical clearance, lid deflection and temperature on hardware.

Test bare, SH2 only, SH1 only and both. At fixed input level record both channels' decoding rate and noise with the converter loaded, then with LTE and ELRS active. Recheck antenna impedance in each state. No shielding attenuation or sensitivity improvement is credited. A cover cannot eliminate interference entering through the antenna.

## Spring assembly and trial tuning

F1 and F2 use **two HA.10.A parts per AE1**. Follow [Taoglas layout A, pages 11–19](https://cdn.taoglas.com/datasheets/HA.10.A.pdf#page=11). The far ends join on an isolated copper bridge. Only near pad 1 feeds L9. Near pad 2 stays open. The springs span 25 mm between land centers and sit 9 mm apart. Keep the first 34 mm free of ground and nearby metal. The [SolidCraft spring](HA10.sc) illustrates the envelope and winding. Check an actual sample before relying on terminal geometry.

| Trial | L9 series | L7 series | L8 shunt | Both channels, weaker threshold |
| --- | --- | --- | --- | --- |
| W2 | No site | 470 nH | **6.8 pF C0G capacitor** | −111.5 dBm for the straight wire approximation |
| F1 and F2 starting point | 200 nH | 330 nH | 180 nH | −110.4 to −109.3 dBm assuming 0 dBi |
| Folded example at −10 dBi | Same | Same | Same | −100.4 to −99.3 dBm |

The L8 capacitor is a deliberate 0603 substitution on W2. All values are bench trials. At 161.975 and 162.025 MHz, the straight trial improves the simulated weaker channel by 0.78 dB over 470 nH series and 82 nH shunt. In the two unshifted folded fits, the trial improves by about 1.2 dB over a 220 + 270 nH series pair with L8 open. With a −5 MHz shift that advantage can disappear.

![Simulated input match and sensitivity versus gain](comparison.png)

The [calculation](../../analysis/folded.py) checks all four netlists against the same passive receiver. The [results and source hashes](../../analysis/folded-results.json) use W1 for the straight geometry and F1 for the shared folded electrical model. The straight NEC2 model uses a 400 mm arm and nominal 180 mm return. It omits board dielectric, the half-millimeter ground setback and the connector. The 6 mm segmentation check changes the threshold by about 0.03 dB. A nearby parallel conductor can overwhelm the nominal advantage in the [mast stress cases](../../analysis/mast.md).

The folded model fits 12 approximate readings from the [Taoglas evaluation board curve](https://cdn.taoglas.com/datasheets/HA.10.A.pdf#page=6) with 0.58 dB RMS error. Two impedance solutions reproduce the same magnitude. I removed an assumed 490 nH reference network with Q of 45 and constrained the residual inductance to be nonnegative. I tested both branches at −5, 0 and +5 MHz shifts. Neither board's installed gain or frequency shift is known. The model cannot resolve the difference between F1 and F2, the wing structure, cable currents or shield coupling. These six cases are sensitivity checks, not confidence bounds. The folded antenna needs approximately **+1.2 to +2.3 dBi** of gain before matching in the receiving direction to equal the straight estimate.

I swept 148 straight and 6,327 folded combinations into the loaded receiver. The straight choice optimizes the weaker channel. The folded choice minimizes the largest loss against separate tuning of each case. Coil self-resonance assumptions follow the [0603HP table](https://www.coilcraft.com/getmedia/624a615f-2f4d-4200-95a6-61764a49bbc8/0603hp.pdf#page=2) with a separate 700 MHz assumption for 470 nH. In 4,096 independent uniform ±5% component trials the nominal 95th percentile penalties were 0.57 dB straight and 0.23 dB folded on the first branch. Changing coil Q from 25 to 80 moves the estimate by roughly 1.5 dB. Use actual part data and measurements to finalize values.

## Repeat and tune on the wing

Follow the [mast study setup](../../analysis/mast.md#reproduction), including the same IC-01 snapshot and exclusion of the unrelated simulator regression fixture. From the repository root run the following in PowerShell with KiCad 10 on PATH.

```powershell
$t = "build/analysis/ais/folded"
New-Item -ItemType Directory -Force $t
curl.exe -fsSL https://cdn.taoglas.com/datasheets/HA.10.A.pdf -o "$t/HA.pdf"
$boards = @{W1="wing/Wing_AIS"; W2="straight/Straight_AIS"; F1="folded/Folded_AIS"; F2="compact/Compact_AIS"}
foreach ($id in $boards.Keys) {
  kicad-cli sch export netlist --format kicadxml -o "$t/$id.xml" ("projects/vessel/sensors/ais/cad/"+$boards[$id]+".kicad_sch")
}
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.folded
```

Remove L7 on W2 or L9 on the folded boards. Calibrate the analyzer to the antenna side of the open site with the feed fixture de-embedded. Measure complex impedance in the wing with the final harness, dry and wet. Enter measured resistance and reactance in ohms in AIS 1 then AIS 2 order. This synthetic example only exercises the command.

```powershell
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.folded --measured F2 --ohms 30 -556 30 -555
```

The five candidates use negative L8 values for capacitance in pF. Compare their installed match and actual packet reception against a fixed reference antenna before choosing the shorter board.

