# Render declared standard SysML interconnection views with the project runtime.
$ErrorActionPreference = "Stop"
$pin = Get-Content tools/boat_analysis/model/opensysml.json -Raw | ConvertFrom-Json
$exe = uv run python -c "from tools.boat_analysis.model.install import binary_path;print(binary_path())"
if ($LASTEXITCODE -or !$exe.Contains($pin.commit.Substring(0,9))) { throw "Check OpenSysML installation" }
$sources = Get-Content models/science/sources.json -Raw | ConvertFrom-Json | ForEach-Object {"models/$_"}
$folder = "projects/vessel/power/distribution/cad"
foreach ($name in "PowerDistribution","ServoPower") {
    $target = "$folder/$name"
    & $exe @sources -render "BlueDogScience::$name" -render-form dot -render-direction LR -render-style cameo -render-palette tol-light > "$target.dot"
    if ($LASTEXITCODE) { throw "Native view failed" }
    foreach ($format in "svg","png") {
        dot "-Gnodesep=0.18" "-Granksep=0.52" "-Gpad=0.16" "-Gdpi=144" "-T$format" "$target.dot" -o "$target.$format"
        if ($LASTEXITCODE) { throw "Graphviz failed" }
    }
}
