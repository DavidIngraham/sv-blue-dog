# Install the hash-checked Windows openEMS release into the ignored analysis directory.
# Run from the checkout root. Requires uv and PowerShell 7.
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$folder = "build/analysis/ais/em"
New-Item -ItemType Directory -Force $folder | Out-Null
$archive = "$folder/ems.zip"
if (!(Test-Path $archive)) {
    curl.exe -fsSL https://github.com/thliebig/openEMS-Project/releases/download/v0.37.0/openEMS_x64_v0.37.0_msvc.zip -o $archive
}
if ((Get-FileHash $archive).Hash -ne "e4f14fd6e9be7d0c1fd9c244768c21c1c2b62b8aa81f08253ebf6e06040cda5a") {
    throw "Unexpected openEMS archive"
}
Expand-Archive $archive "$folder/dist" -Force
$env:CSXCAD_INSTALL_PATH = (Resolve-Path "$folder/dist/openEMS").Path
$python = "$folder/venv/Scripts/python.exe"
if (!(Test-Path $python)) {
    uv venv --python 3.13 "$folder/venv"
}
uv pip install --python $python numpy==2.5.5 scipy==1.18.1 h5py==3.16.0 matplotlib==3.11.2
uv pip install --python $python --no-index --find-links "$env:CSXCAD_INSTALL_PATH/python" openEMS==0.37.0 CSXCAD==0.7.0
& $python -c "import openEMS, CSXCAD; print(openEMS.__version__)"

