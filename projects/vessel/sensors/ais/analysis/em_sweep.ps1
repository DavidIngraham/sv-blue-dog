# Run after setup_em.ps1 and the IC-01 wing and mast exports.
# Store diagnostics separately so the field convergence test is auditable.
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$em = "build/analysis/ais/em"
$env:CSXCAD_INSTALL_PATH = (Resolve-Path "$em/dist/openEMS").Path
$python = "$em/venv/Scripts/python.exe"
function Invoke-FieldSample([string]$Module, [string]$Case, [string]$Name) {
    $fields = $Case.Split(" ")
    $log = "$em/$Name.log"
    & $python -u -m "projects.vessel.sensors.ais.analysis.$Module" @fields *> $log
    if (!(Select-String -Path $log -SimpleMatch "end-criteria of" -Quiet)) {
        throw "Time-domain decay check failed for $log"
    }
}
foreach ($step in 12,9,6) {
    Invoke-FieldSample em_control "$step" "control-$step"
}
foreach ($case in @(
    "ref-160.1",
    "board-171",
    "foil-130",
    "board-171 --wet",
    "foil-130 --wet",
    "board-171 --bare",
    "foil-100 --bare",
    "board-171 --pitch 3",
    "foil-130 --pitch 3",
    "foil-130 --pitch 3 --wet",
    "board-171 --pitch 3 --wet",
    "ref-160.1 --pitch 3",
    "board-214",
    "separate-100",
    "separate-100 --wet",
    "wire-130",
    "foil-100 --bare --wet",
    "foil-130 --bare",
    "wire-130 --wet",
    "wire-130 --pitch 3",
    "wire-130 --pitch 3 --wet",
    "separate-100 --pitch 3",
    "separate-100 --pitch 3 --wet",
    "board-214 --wet",
    "foil-100 --pitch 3 --bare",
    "foil-100 --pitch 3 --bare --wet",
    "board-171 --bare --wet",
    "foil-130 --bare --wet"
)) {
    $name = switch ($case) {
        "ref-160.1" {"reference"}
        "board-171" {"base-dry"}
        default {$case.Replace(" ","_")}
    }
    Invoke-FieldSample em_wing $case $name
}
foreach ($case in @(
    "--pitch 4",
    "--pitch 4 --wet",
    "--pitch 3",
    "--pitch 3 --wet",
    "--open",
    "--open --wet",
    "--bare",
    "--open --pitch 3",
    "--open --pitch 3 --wet"
)) {
    Invoke-FieldSample em_foil $case ("F3"+$case.Replace(" ","_"))
}
foreach ($module in "em_grid","em_compare","em_figure","em_transfer","em_evidence") {
    & $python -m "projects.vessel.sensors.ais.analysis.$module"
}

