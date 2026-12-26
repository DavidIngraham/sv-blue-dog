# F3 • 150 × 24 mm folded AIS prototype

I would build F3 with **CP1 open** and compare it to [F2](../folded/README.md). Both have dual Si4362 receivers, a passive splitter, a direct STM32 connection and two optional shields. F3 shortens the PCB by 21 mm and the ground pours to 115.5 mm. The [simulation review](../../analysis/counterpoise.md) explains the gain, matching and cable uncertainties.

![F3 component face with the two cans fitted](F3.png)

[KiCad 10 project](Foil_AIS.kicad_pro) · [PCB](Foil_AIS.kicad_pcb) · [Schematic](schematic.pdf) · [3D assembly](Foil_AIS.glb) · [ERC](erc.rpt) · [All PCB rules](drc.rpt)

## Order file review

Use the [bare board ZIP](F3-bare.zip) for a two-layer, 0.8 mm FR4 prototype with 1 oz copper. Keep the [top stencil ZIP](F3-paste.zip) separate. Check the manufacturer's layer preview, stack, aperture reductions and plated holes. An order has not been submitted. Retain the parent symbol library, sibling wing and folded project libraries, and Root.pretty.

The [BOM](F3-BOM.csv) includes hand-fit parts. The [36-part reflow file](reflow.csv) uses KiCad's mm coordinates, orientation and board origin. Verify the fabricator's origin, pin 1 and rotation before using it for placement. The [raw positions](positions.csv) include tuning parts and J2. Do not substitute W1 coordinates or its 2.54 mm connector. The [manifest](SHA256.txt) identifies the review files.

1. Inspect stencil alignment and polarity before home reflow. Inspect exposed pad joints and check supply isolation before applying current-limited power.
2. Hand-fit two HA.10.A springs per AE1, bridging only the far ends as shown in the [folded assembly notes](../folded/README.md#spring-assembly-and-trial-tuning). Confirm the actual spring contacts and keep the 34 mm tip clear.
3. Fit a 2 × 10 right-angle 2 mm male header pointing toward the root. Check its 0.8 mm holes, tails, 4.7 mm overhang, mating socket and cable clearance. Use the [pin table](../wing/README.md#bench-host-and-cable) with a 2 mm breakout. The square pad on the right with the antenna up is +5 V. Connect a common ground and keep the Nucleo supply separate.
4. Leave L9 open for the initial impedance measurement. For an F3 trial with CP1 open, the simulated starting values are L9 75 nH, L7 390 nH and L8 470 nH. With the foil fitted the corresponding values are 100, 360 and 250 nH. These are hypotheses for the installed wing model. Check actual Q, self-resonance, tolerances and parasitics before population. Prefer a measured fit.
5. Treat SH1 and SH2 as optional grounded mechanical parts. Use the [cover models and fitting notes](../folded/README.md#root-and-shielding). Confirm actual clearances, including solder fillets. The cans should only contact the intended tabs. Assess bare, power-only, receiver-only and both covers.

## Optional return extension

![F3 with the trial copper foil extending below J2](F3-tail.png)

[3D with foil](F3-tail.glb) · [SolidCraft foil](CP1.sc) · [STEP](CP1.step) · [Full-scale cutting template](tab.svg) · [CP1 from below](root.png)

CP1 is a board-only 4 × 1.3 mm exposed ground land on the back under the ground end of J2. Cut a 65 mm long copper strip from 35 µm foil. The 3 mm neck overlaps the PCB by 1.25 mm and continues 6 mm beyond the edge before widening to 12 mm. The free length is 63.75 mm. The resulting assembly is approximately 214 mm long, essentially the length of F1. This option saves rigid board area but consumes wing space.

Solder the neck to CP1, inspect the adjacent J2 tails and verify continuity and isolation. Insulate the strip from the socket and spar, and support it in the wing so vibration cannot peel the land. The models omit insulation, strain relief and solder. Keep the harness path repeatable when comparing CP1 open and fitted.

## Recreate the exports

After the [field sweep](../../analysis/counterpoise.md#reproduce), run the following from the checkout root in PowerShell with KiCad 10 on PATH. Use fresh output directories for the Gerbers.

```powershell
$d = "projects/vessel/sensors/ais/cad/foil"
$t = "build/analysis/ais/folded"
$b = "$d/Foil_AIS.kicad_pcb"
$s = "$d/Foil_AIS.kicad_sch"
kicad-cli pcb drc --all-track-errors --severity-all --schematic-parity -o "$d/drc.rpt" $b
kicad-cli sch erc -o "$d/erc.rpt" $s
kicad-cli sch export netlist --format kicadxml -o "$t/F3.xml" $s
kicad-cli sch export netlist --format kicadxml -o "$t/F2.xml" projects/vessel/sensors/ais/cad/compact/Compact_AIS.kicad_sch
kicad-cli pcb export gerbers --check-zones -l F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o "$t/F3-fab/" $b
kicad-cli pcb export drill -o "$t/F3-fab/" $b
kicad-cli pcb export gerbers -l F.Paste -o "$t/F3-paste/" $b
kicad-cli pcb export pos --format csv --units mm --side front -o "$d/positions.csv" $b
.venv/Scripts/python -m projects.vessel.sensors.ais.analysis.foil_release
```
