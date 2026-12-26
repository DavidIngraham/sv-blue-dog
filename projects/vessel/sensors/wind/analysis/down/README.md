# Rev F magnetic fallback

Start with the [wind-only build](../../cad/down/README.md). The new code imports the Rev E placement, routing, drawing and costing functions and redirects outputs to W1F. The clock and data pins are reserved for software I²C to avoid changing mux timing or assignments. The [wind firmware and waveform study](../../firmware/README.md) leave the optional compass inactive.

During migration the only study input is the saved Rev E wind projection at build/analysis/ultrasonic-wind-e/study.json. Its SHA-256 is pinned in wind_circuit.py. Keep the original Rev E placement, board, BOM, frame, catalog and masthead fit record available. Do not regenerate the projection for this workflow. The pin check compares the exported XML against both the full new definition and the saved Rev E PCB.

## Local reproduction

Run from the repository root with KiCad 10 and its libraries, g++ and the project Python environment with Matplotlib, Shapely and trimesh. Stop on failure. This replaces the local Rev F outputs. A different annealing result requires reviewing placement before routing. The board generator checks the positions of R1 and C94 before exchanging their equal courtyards.

~~~powershell
$e = 'projects/vessel/sensors/wind/analysis/layout'
$f = 'projects/vessel/sensors/wind/analysis/down'
$o = 'build/analysis/ultrasonic-wind-f'
$d = 'projects/vessel/sensors/wind/cad/down'
$b = 'C:/Program Files/KiCad/10.0/bin'
$k = "$b/kicad-cli.exe"
New-Item -ItemType Directory -Force $o | Out-Null
$env:KICAD_CONFIG_HOME = "$pwd/$o/config"
$env:W1E_REPLAY = '0'
g++ -O3 -std=c++17 "$e/pack.cpp" -o "$o/pack.exe"
g++ -O3 -std=c++17 "$e/wind_route.cpp" -o "$o/relax.exe"
g++ -O3 -std=c++17 "$f/spacing.cpp" -o "$o/refine.exe"
& "$b/python.exe" "$f/board.py" --seed
Copy-Item "$o/routes.in" "$o/seed.in" -Force
Copy-Item "$o/refined.out" "$o/seed.out" -Force
g++ -O3 -std=c++17 "$f/reflow.cpp" -o "$o/relax.exe"
& "$b/python.exe" "$f/board.py"
Copy-Item "$d/W1F_Wind.kicad_pcb" "$o/pre-clean.kicad_pcb" -Force
& "$b/python.exe" "$f/finish.py" export
.venv/Scripts/python.exe "$f/clean.py"
& "$b/python.exe" "$f/finish.py" apply
& "$b/python.exe" "$f/sheet.py"
& $k sch export netlist --format kicadxml -o "$o/W1.xml" "$d/W1F_Wind.kicad_sch"
& $k sch export pdf -o "$d/W1-Schematic.pdf" "$d/W1F_Wind.kicad_sch"
& "$b/python.exe" "$f/verify.py" $k
& $k pcb render --width 1550 --height 1550 --zoom 0.92 --quality high --background opaque --side top -o "$d/W1-Front.png" "$d/W1F_Wind.kicad_pcb"
.venv/Scripts/python.exe "$f/review.py" $k
& $k pcb render --width 1550 --height 1550 --zoom 0.92 --quality high --background opaque --side bottom -o "$d/W1-Rear.png" "$d/W1F_Wind.kicad_pcb"
.venv/Scripts/python.exe "$f/locator.py"
.venv/Scripts/python.exe "$f/bypass.py"
& "$b/python.exe" "$f/verify.py" $k
& "$b/python.exe" "$f/fabrication.py"
.venv/Scripts/python.exe tools/jlc_layout.py "$b/python.exe" "$d/W1F_Wind.kicad_pcb"
.venv/Scripts/python.exe "$f/review.py" $k --package
~~~

The final three refinement passes penalize selected transmit and receive centerlines within 0.55 mm on the same layer. This is a placement preference for routing, with all normal copper rules still enforced. The separate geometry report counts lengths within 0.50 mm. Inspect the rendered sheet, DNP group, fitted board and all local reports. The review script measures the mesh against the saved cavity dimensions and reports nearby routed traces as a bench diagnostic. It does not recompute the SolidCraft assembly. The package step checks the archived project after extraction. No supplier upload is involved.



Repeat the export audit after generating the proximity and bypass tables so the estimate hashes cover the final reports. The seed run recovers the first Rev F layout before bypass changes. Reflow uses that solution as a starting point and renegotiates changed nets. The release audit uses the saved Assembly-options.csv public listing snapshot. To refresh, store the visible text of each catalog page as supplier-Cnumber.txt in the work directory and pass --catalog to fabrication.py before rebuilding the estimates. Live stock and the actual assembly preview require a separate supplier check.
