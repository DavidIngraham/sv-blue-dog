# W1 Rev E • compact bench design

Start with the [design review](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/wind/cad/W1E/README.md). The geometry and purchasing screen uses the compact wind configuration and the inherited Rev C timing and cost inputs. The [screen](screen.py) uses the existing D estimates before layout. The [assembly estimate](economy.py) replaces these with the actual E population. The saved model hash identifies the wind snapshot before the wider migration. Defer project preparation and model refresh during migration.

Prices in [the local table](catalog.csv) are flat USD index observations from [JLCSearch](https://jlcsearch.tscircuit.com/api/search?q=C1525) queried by code. The final column links each JLC product for assembly class and package review. Preserve the conservative paid classification of C7502687 until quoted. An unknown stock count needs review.

## Reproduction

Use the repository root, the pinned OpenSysML installation, KiCad 10.0.8 with its libraries and Python, and a C++17 compiler on PATH. These commands replace the Rev E outputs only within the wind design. Run each step in order and stop on any failure. Review the schematic and board before distributing the local archive.

~~~powershell
$src = 'projects/vessel/sensors/wind/analysis/layout'
$out = 'build/analysis/ultrasonic-wind-e'
$dest = 'projects/vessel/sensors/wind/cad/basis/W1E'
$bin = 'C:/Program Files/KiCad/10.0/bin'
$cli = "$bin/kicad-cli.exe"
uv run python -m projects.vessel.sensors.wind.analysis.layout.study
New-Item -ItemType Directory -Force -Path $out | Out-Null
uv run python "$src/screen.py"
uv run python "$src/geometry.py"
g++ -O3 -std=c++17 "$src/pack.cpp" -o "$out/pack.exe"
g++ -O3 -std=c++17 "$src/wind_route.cpp" -o "$out/relax.exe"
g++ -O3 -std=c++17 "$src/refine.cpp" -o "$out/refine.exe"
& "$bin/python.exe" "$src/wind_board.py"
& "$bin/python.exe" "$src/wind_sheet.py"
& $cli sch erc --exit-code-violations -o "$dest/erc.rpt" "$dest/W1E_Wind.kicad_sch"
& $cli pcb drc --exit-code-violations --refill-zones --schematic-parity -o "$dest/drc.rpt" "$dest/W1E_Wind.kicad_pcb"
& $cli sch export netlist --format kicadxml -o "$out/W1.xml" "$dest/W1E_Wind.kicad_sch"
& $cli sch export pdf -o "$dest/W1-Schematic.pdf" "$dest/W1E_Wind.kicad_sch"
& $cli pcb render --width 1250 --height 1250 --zoom 0.93 --quality basic --background opaque --side top -o "$dest/W1-Front.png" "$dest/W1E_Wind.kicad_pcb"
& "$bin/python.exe" "$src/wind_check.py"
Copy-Item projects/vessel/sensors/wind/cad/basis/W1D/W1-Frame.csv $dest
& "$bin/python.exe" "$src/routing.py"
uv run python "$src/economy.py" $cli
uv run python "$src/wind_guide.py"
uv run python "$src/package_wind.py" $cli
~~~


The placement search uses fixed wire contacts, soft component targets and courtyard clearance. The router negotiates shared space between nets, then the refinement pass attempts shorter trees with fewer vias. The two inner layers carry ground and 3.3 V. Run a fresh route after changing constraints. The W1E_REPLAY environment switch is for reusing an identical cached routing input during cosmetic edits only. Keep it unset on regeneration. W1E_SNAPSHOT_SHA256 can pin an exact saved study file during offline PCB work. This mode skips live model freshness checks and keeps the original provenance. Leave it unset for a fresh model run. Toolchain and floating point differences may change the route. Always repeat DRC and net comparisons.

The audit compares pad numbers, nets and values against the saved Rev D PCB, verifies both paths and all exposed probes, and checks for drill overlap with paste. The placement check confirms top-only CPL coordinates and pin-one offsets. The final script extracts the ZIP and checks the enclosed project with its local libraries. No supplier upload or production release occurs.

## Mechanical checks

Keep the [SolidCraft design](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/wind/cad/W1E/W1E-Head.sc) with the release candidate. Activate each row, measure all bodies, inspect bore topology and run interference on all solids before refreshing the recorded bounds, hole centers, counts and STEP exports. Return to 29 mm before saving. The records describe a particular board hash. Run `python projects/vessel/sensors/wind/analysis/layout/mechanical.py` in the project environment to cross-check the files, or append the KiCad CLI path to remeasure the populated mesh first. The optional path needs installed KiCad STEP libraries. Use `section.py` for the drawing. These file checks do not rerun the SolidCraft kernel.

### Fixed masthead variant

The [fixed variant](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/wind/cad/W1E/Masthead.md) uses separate SolidCraft configurations with different tie and sleeve lengths. Keep the adjustable bench assembly for displacement trials. Run `python projects/vessel/sensors/wind/analysis/layout/masthead.py` before packaging. It checks the saved kernel records against the native configurations, KiCad hole positions, board hash and STEP contents, and generates the section and angular comparison. Recollect measurements and interference results in SolidCraft after any CAD change. The geometry study uses the saved Rev E dimensions and acoustic assumptions during migration.
