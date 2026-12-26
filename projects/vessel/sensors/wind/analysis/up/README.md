# Rebuild the W1G layout and wing tip

Use the repository root, PowerShell 7, the prepared project environment, g++ with C++17, KiCad 10 with its bundled Python and standard models, and SolidCraft. The W1F board, schematic and library are inputs only. The W1G native files and reports are replaced. Run the steps serially and stop if a tool fails. Do not order from the old W1F fabrication files.

## Layout

The shared Rev E packer and router use the WIND_G option to keep the local supply components near the original placement and negotiate around the central harness. The rear SWD sites have separate layer flags. The front-only Rev F spacing pass skips fixture trees. The router can take many minutes. For a local artwork edit only, pass --reuse to board.py after a successful route in the same directory. It checks that the input pad and job lists are identical.

~~~powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$g = 'projects/vessel/sensors/wind/analysis/up'
$d = 'projects/vessel/sensors/wind/cad/up'
$w = 'build/analysis/W1G/stem'
$b = 'C:/Program Files/KiCad/10.0/bin'
$k = "$b/kicad-cli.exe"
$pcb = "$d/W1G_Wind.kicad_pcb"
New-Item -ItemType Directory -Force $w | Out-Null
$env:KICAD_CONFIG_HOME = "$pwd/$w/config"
g++ -O3 -std=c++17 -DWIND_G "$g/../rev_e/pack.cpp" -o "$w/pack.exe"
g++ -O3 -std=c++17 -DWIND_G "$g/../rev_e/wind_route.cpp" -o "$w/route.exe"
g++ -O3 -std=c++17 "$g/../rev_f/spacing.cpp" -o "$w/refine.exe"
& "$b/python.exe" "$g/board.py"
uv run python -m projects.vessel.sensors.wind.analysis.up.smooth
& "$b/python.exe" "$g/board.py" --finish
~~~

## Checks and CAD

For a verified layout, start here. Compare every numbered terminal, footprint, drill, population option and value against Rev F, including the optional compass. Verify that both inner pours are present. Check schematic parity and the refill, inspect the rendered board and review the bypass paths and receive exposure. The area calculation concerns horizontal flow over the transition only.

~~~powershell
& "$b/python.exe" "$g/board.py" --verify
& $k sch erc --exit-code-violations -o "$d/erc.rpt" "$d/W1G_Wind.kicad_sch"
& $k pcb drc --refill-zones --schematic-parity --exit-code-violations -o "$d/drc.rpt" $pcb
uv run python -m tools.jlc_layout "$b/python.exe" $pcb
& $k pcb render --width 1550 --height 1550 --zoom 0.92 --quality high --background opaque --side top -o "$d/W1-Front.png" $pcb
& $k pcb render --width 1550 --height 1550 --zoom 0.92 --quality high --background opaque --side bottom -o "$d/W1-Rear.png" $pcb
uv run python -m projects.vessel.sensors.wind.analysis.up.review $k
uv run python -m projects.vessel.sensors.wind.analysis.up.masthead
uv run python -m projects.vessel.sensors.wind.analysis.up.sections
~~~

The KiCad package export represents library models. Confirm the purchased lead dimensions and actual assembly against the [fit notes](../../cad/up/README.md). The separate reflector, headed post and insert STEP files are extracted from the native assembly. The section check samples 121 horizontal cuts through the exported loft and uses only exterior spline faces.
