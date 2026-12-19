# W1 Rev B engineering checks

The [bench design](../../cad/W1B/README.md) defines the bring-up sequence. The [configuration](../../../../models/configurations/ultrasonic-wind-w1b.sysml) fixes the firing order and candidate inputs. The [native analyses](../../../../models/analyses/ultrasonic-wind-w1b.sysml) check timing reconstruction, trial clearance, frame accounting and cost. The physical installation and the Rev A baseline remain separate.

## Interpreting the comparison

The four-shot concurrent case records eight directed waveforms. The eight-shot control holds both amplifiers powered, selects one receiver and retains the same acquisition current increment, startup, processing and UART allowances. The extra slots and driver charge account for the estimated 0.85 mW difference at 1 Hz. Compare these cases on the same fixture. Rev A’s estimate includes four repeats of each direction and different hardware.

Relative to a diameter path on the same circle, the adjacent chord gives 0.707 times the timing sensitivity. Averaging two paths can recover the ideal noise penalty only with equal independent errors. Measure the covariance of parallel estimates, same-shot differences and reversed paths. Inspect the raw waveforms for clipping and multiple arrivals before assigning weights. E-009, E-146 and wind endurance qualification still require installed evidence. No Calypso internal processing assumptions enter this design.

## Reproduction

Use the repository root, the pinned OpenSysML installation, KiCad 10.0.8 with its libraries and Python, and a C++17 compiler on PATH. These commands replace the Rev B outputs only within the wind design. Run each step in order and stop on any failure. Review the schematic and board before distributing the local archive.

~~~powershell
$src = 'projects/wind/analysis/rev_b'
$out = 'build/analysis/ultrasonic-wind-b'
$dest = 'projects/wind/cad/W1B'
$bin = 'C:/Program Files/KiCad/10.0/bin'
$cli = "$bin/kicad-cli.exe"
uv run python -m tools.boat_analysis.cli prepare
uv run python -m projects.wind.analysis.rev_b.study
g++ -O3 -std=c++17 "$src/wind_route.cpp" -o "$out/wind_route.exe"
& "$bin/python.exe" "$src/wind_board.py"
& "$bin/python.exe" "$src/wind_sheet.py"
& $cli sch erc --exit-code-violations -o "$dest/erc.rpt" "$dest/W1B_Wind.kicad_sch"
& $cli pcb drc --exit-code-violations --refill-zones --schematic-parity -o "$dest/drc.rpt" "$dest/W1B_Wind.kicad_pcb"
& $cli sch export netlist --format kicadxml -o "$out/W1.xml" "$dest/W1B_Wind.kicad_sch"
& $cli sch export pdf -o "$dest/W1-Schematic.pdf" "$dest/W1B_Wind.kicad_sch"
& $cli pcb render --width 1250 --height 1250 --zoom 0.93 --quality basic --background opaque --side top -o "$dest/W1-Front.png" "$dest/W1B_Wind.kicad_pcb"
& "$bin/python.exe" "$src/wind_check.py"
uv run python "$src/fixture.py"
uv run python "$src/wind_guide.py"
uv run python "$src/package_wind.py" $cli
~~~

The study records the native binary revision, executable digest, model hash, source fingerprints and driver digest. The audit compares every numbered board land and schematic net against the pin contract, then checks selected paths independently. Check W1.xml under the analysis output when comparing revisions. The archive contains the editable project and reports, while the exported XML stays with the study.
