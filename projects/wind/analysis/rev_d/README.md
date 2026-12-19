# Rev D · cost of single-sided Economic assembly

The [bench and cost comparison](../../cad/W1D/README.md) defines the decision. The [W1C source configuration](../../../../models/configurations/ultrasonic-wind-w1c.sysml) supplies the geometry, carrier, capacitive load, unchanged parts and shared planning allowances through the pinned [native study](../rev_c/study.py). The [board variant](wind_circuit.py) changes only packaging and drive. No Rev C driver power, qualification or acoustic margin is assigned to D.

The [supplier snapshot](catalog.csv) has one row per confirmed part. Refresh the public product pages and check the index at https://jlcsearch.tscircuit.com/api/search?q=C155177 with each code in place of C155177. The estimate uses the returned USD price as a flat scenario and the supplier page for assembly class. Verify eligibility and part mapping before updating. Reconcile new feeder counts and price breaks with the saved comparison. The C board's unconfirmed RN12 stays a price proxy outside the D BOM.

## Reproduction

Use the repository root, the pinned OpenSysML installation, KiCad 10.0.8 with its libraries and Python, and a C++17 compiler on PATH. These commands replace the Rev D outputs only within the wind design. Run each step in order and stop on any failure. Review the schematic and board before distributing the local archive.

~~~powershell
$src = 'projects/wind/analysis/rev_d'
$out = 'build/analysis/ultrasonic-wind-d'
$dest = 'projects/wind/cad/W1D'
$bin = 'C:/Program Files/KiCad/10.0/bin'
$cli = "$bin/kicad-cli.exe"
uv run python -m tools.boat_analysis.cli prepare
uv run python -m projects.wind.analysis.rev_c.study
New-Item -ItemType Directory -Force -Path $out | Out-Null
g++ -O3 -std=c++17 "$src/../rev_b/wind_route.cpp" -o "$out/wind_route.exe"
& "$bin/python.exe" "$src/wind_board.py"
& "$bin/python.exe" "$src/wind_sheet.py"
& $cli sch erc --exit-code-violations -o "$dest/erc.rpt" "$dest/W1D_Wind.kicad_sch"
& $cli pcb drc --exit-code-violations --refill-zones --schematic-parity -o "$dest/drc.rpt" "$dest/W1D_Wind.kicad_pcb"
& $cli sch export netlist --format kicadxml -o "$out/W1.xml" "$dest/W1D_Wind.kicad_sch"
& $cli sch export pdf -o "$dest/W1-Schematic.pdf" "$dest/W1D_Wind.kicad_sch"
& $cli pcb render --width 1250 --height 1250 --zoom 0.93 --quality basic --background opaque --side top -o "$dest/W1-Front.png" "$dest/W1D_Wind.kicad_pcb"
& "$bin/python.exe" "$src/wind_check.py"
Copy-Item projects/wind/cad/W1C/W1-Frame.csv $dest
uv run python "$src/economy.py" $cli
uv run python "$src/wind_guide.py"
uv run python "$src/package_wind.py" $cli
~~~


Use the existing C frame table only while its order and geometry remain unchanged. The export compares connector coordinates and all inherited nets against C, verifies the physical terminals of every expanded network, then checks the KiCad positions and drill count. Run these steps serially. Keep the approved KiCad libraries available for rendering. The catalog, study and board data are local inputs. No tool submits an order.
