# Run from the repository root after setup_em.ps1, with NEC2C as in mast.py.
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$folder = "build/analysis/ais/ethernet"
$em = "build/analysis/ais/em"
$env:CSXCAD_INSTALL_PATH = (Resolve-Path "$em/dist/openEMS").Path
$interpreter = "$em/venv/Scripts/python.exe"
New-Item -ItemType Directory -Force $folder | Out-Null
$groups = Get-Content "projects/ethernet_ais/cad/rf-sweep.json" -Raw | ConvertFrom-Json -AsHashtable
foreach ($group in $groups.Keys) {
    $log = "$folder/$group.log"
    Set-Content $log "" -Encoding utf8
    foreach ($case in $groups[$group]) {
        Add-Content $log ("CASE " + ($case -join " "))
        & $interpreter -u projects/ethernet_ais/analysis/enclosure_fdtd.py @case *>> $log
    }
}
& $interpreter projects/ethernet_ais/analysis/enclosure_cuts.py
& $interpreter projects/ethernet_ais/analysis/enclosure_nec.py
wsl.exe -d Ubuntu-24.04 --exec bash -c 'set -e;cd build/analysis/ais/ethernet/nec;for f in *.nec;do ../../mast/solver/usr/bin/nec2c -i"$f" -o"${f%.nec}.out";done'
& .venv/Scripts/python.exe -m projects.ethernet_ais.analysis.enclosure_rf

