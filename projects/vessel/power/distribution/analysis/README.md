# PD1 Rev D review snapshot

The editable master is in [projects/vessel/power/distribution/cad](../cad/README.md). The generators recreate the Rev D study and overwrite design files. Work in a copy to preserve subsequent KiCad changes. Use KiCad 10.0.8 with its Windows libraries and Python, a C++17 GCC toolchain and the repository Python environment. All coordinates are millimetres. Run from the repository root.

```powershell
$k = 'C:/Program Files/KiCad/10.0/bin'
$cli = "$k/kicad-cli.exe"
$p = 'projects/vessel/power/distribution/analysis'
$d = 'projects/vessel/power/distribution/cad'
$b = 'build/analysis/pd1'
$a = "$b/12S8P/projects/vessel/power/distribution/cad"
New-Item -ItemType Directory -Force $b
uv run python "$p/schematic.py"
& "$k/python.exe" "$p/board.py"
Copy-Item "$p/boost.txt" $b
g++ -std=c++17 -O3 -static "libraries/kicad/route.cpp" -o "$b/route.exe"
Push-Location $b
./route.exe
Pop-Location
& "$k/python.exe" "$p/board.py" --routed
& "$k/python.exe" "$p/alternate.py"
foreach ($f in $d,$a) {
    $m = if ($f -eq $d) {'PD1'} else {'12S8P'}
    $report = if ($f -eq $d) {""} else {"alt-"}
    & $cli sch erc "$f/PD1.kicad_sch" --exit-code-violations -o "$b/${report}erc.rpt"
    & $cli pcb drc "$f/PD1.kicad_pcb" --schematic-parity --refill-zones --save-board --exit-code-violations -o "$b/${report}drc.rpt"
    & $cli sch export netlist --format kicadxml -o "$b/$m.xml" "$f/PD1.kicad_sch"
    & $cli sch export pdf "$f/PD1.kicad_sch" -o "$f/PD1.pdf"
    foreach ($face in "top","bottom") {
        & $cli pcb render --side $face --use-board-stackup-colors --zoom .91 --width 1220 --height 1220 --background opaque -o "$f/$face.png" "$f/PD1.kicad_pcb"
    }
    & $cli pcb export pdf --layers F.Fab,Edge.Cuts --crossout-DNP-footprints-on-fab-layers --mode-single -o "$f/Assembly.pdf" "$f/PD1.kicad_pcb"
}
& $cli sch export netlist --format kicadxml -o "$b/PS1.xml" projects/vessel/power/supervisor/cad/PS1.kicad_sch
uv run python "$p/check.py"
uv run python "$p/cost.py"
Copy-Item "$d/*-cost.csv" $a
& "$k/python.exe" "$p/preview.py"
& ./projects/vessel/power/distribution/analysis/views.ps1

# Start from the maintained S1 KiCad placement and local libraries.
$s = "projects/vessel/actuation/servo/cad/S1"
& "$k/python.exe" "projects/vessel/actuation/servo/analysis/servo.py"
Copy-Item "projects/vessel/actuation/servo/analysis/servo-boost.txt" "$b/servo/boost.txt"
g++ -DSERVO -std=c++17 -O3 -static "libraries/kicad/route.cpp" -o "$b/servo/servo.exe"
Push-Location "$b/servo"
./servo.exe
Pop-Location
& "$k/python.exe" "projects/vessel/actuation/servo/analysis/servo.py" --routed
& $cli sch erc "$s/S1_Servo.kicad_sch" --exit-code-violations -o "$s/erc.rpt"
& $cli pcb drc "$s/S1_Servo.kicad_pcb" --schematic-parity --refill-zones --save-board --exit-code-violations -o "$s/drc.rpt"
& $cli sch export netlist --format kicadxml -o "$b/S1.xml" "$s/S1_Servo.kicad_sch"
& $cli sch export pdf "$s/S1_Servo.kicad_sch" -o "$s/S1-Schematic.pdf"
foreach ($face in "top","bottom") {
    & $cli pcb render --side $face --use-board-stackup-colors --zoom .93 --width 1320 --height 850 --background opaque -o "$s/S1-$face.png" "$s/S1_Servo.kicad_pcb"
}
& "$k/python.exe" "projects/vessel/actuation/servo/analysis/servo_check.py"
uv run python -m projects.vessel.power.distribution.analysis.quiescent
uv run python -m projects.vessel.actuation.servo.analysis.fit1034
uv run python "$p/package.py"
```

The placement source is [compact.csv](compact.csv). Each reference overrides the draft coordinates in circuit.py. Prices are a dated snapshot in cost.py. Refresh catalogue values and fabrication allowances before purchasing. The PD1 router assumes a 94 × 100 mm outline and two dedicated return layers. Its searches may narrow traces. Inspect every power path after routing. Stop for missing connections, unresolved checks or a nonzero command exit. The pin check compares shared PS1 pad equivalence classes, excluding the changed connectors. The two native assembly exports must have identical connectivity. Link tests flip one fitted or omitted reference at a time, including each blocking channel. To compare revisions, preserve the Rev C PD1.kicad_pcb and both KiCad XML exports (PD1.xml and 12S8P.xml) under build/analysis/pd1/revc before regeneration. Then run the KiCad Python interpreter on projects/vessel/power/distribution/analysis/compare.py. It checks the allowed pin changes, net naming and solar population flags against the Rev C snapshot. These checks do not test analog behavior, vendor models, physical assemblies or firmware.

## Actuator estimates

Run the quiescent review after all three XML exports. It reads the two PD1 assemblies and S1 alongside the [native SC-01 states](../../../../../models/science/budget.sysml). The output in build/analysis/pd1/rev-d-idle.json includes configuration, source and runtime provenance. Re-export XML after any schematic edit. A mismatch in a checked component must fail the review. The [S1 profile](../../../actuation/servo/cad/S1/README.md) records limits and measurements still needed. A 1 mA nominal and 5 mA higher bridge current are proxies from the [24 V DRV8313 test](https://www.ti.com/lit/ds/symlink/drv8313.pdf). The [buck bias](https://www.ti.com/lit/ds/symlink/tps560430.pdf) is the PFM non-switching figure. The [LMV339](https://www.ti.com/lit/ds/symlink/lmv339.pdf) screen uses 25 °C limits. The reference has four input loads. Use these estimates to plan measurements, never to authorize motion.

The S1 D.3 rear brake uses the maintained KiCad placement. The router takes rear pad positions from the board and checks both sides. The [native view](../cad/ServoPower.svg) shows the brake on switched VM. The numerical review includes an ideal relay response to a rectangular constant-power input, integrating capacitor energy between switching events. The stress sweep separates the isolated local pair of capacitors from the connected three-board bus. Finite response times and effective capacitances are sensitivities. Neither the ideal switch nor the omitted TVS predicts actual peak voltage. Recheck input slew, closed-loop stability, resistor pulse ratings, wiring inductance and temperature physically.
