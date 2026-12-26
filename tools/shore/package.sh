#!/usr/bin/env bash
# Build a relocatable single-host station. Data and signing keys stay outside it.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root"
if [[ $# -ne 1 && ( $# -ne 2 || "$2" != --demo ) ]]; then
  echo 'usage: bash tools/shore/package.sh NEW_DIRECTORY [--demo]' >&2; exit 2
fi
out=$1
if [ -z "$out" ] || [ -e "$out" ]; then echo 'choose a new directory for the bundle' >&2; exit 2; fi
web=projects/shore/web
cesium="$web/node_modules/cesium"
geo=build/analysis/shore/geography
for asset in "$cesium/Build/Cesium/index.js" "$geo"/{engine.js,imagery.jpg,relief.bin,region.json} \
             "$web"/{pose.js,pose-geometry.js,ops/telemetry-panel.js,ops/telemetry-panel.css}; do
  if [ ! -s "$asset" ]; then
    echo "Missing $asset. Check the station assets in projects/shore/README.md." >&2
    exit 2
  fi
done
if [ -f "$HOME/.cargo/env" ]; then source "$HOME/.cargo/env"; fi
export CARGO_TARGET_DIR=${CARGO_TARGET_DIR:-"$HOME/.cache/bluedog/shore-target"}
cargo build --locked --release --manifest-path projects/shore/backend/Cargo.toml
mkdir -p "$out/web/ops"
if [ "${2:-}" = --demo ]; then mkdir "$out/web/sim"; fi
install -m755 "$CARGO_TARGET_DIR/release/blue-shore" "$out/blue-shore"
# Use the same explicit inventory as the live source mount. Unexpected
# scripts or archived documents in the checkout cannot become public files.
"$out/blue-shore" web-files "${@:2}" | while IFS= read -r path; do
  if [[ -L "$web/$path" || ! -s "$web/$path" ]]; then
    echo "Invalid GCS asset: $path" >&2
    exit 2
  fi
  install -m644 "$web/$path" "$out/web/$path"
done
mkdir "$out/cesium" "$out/geography" "$out/brand" "$out/brand/ink"
install -m644 "$cesium"/Build/Cesium/{index.js,Cesium.js} "$out/cesium/"
install -m644 "$cesium"/{LICENSE.md,ThirdParty.json,ThirdParty.extra.json} "$out/cesium/"
cp -R "$cesium"/Build/Cesium/{Assets,Widgets,ThirdParty,Workers} "$out/cesium/"
install -m644 "$geo"/{region.json,imagery.jpg,relief.bin,engine.js} "$out/geography/"
install -m644 brand/{blue-dog-small-on-blue.svg,blue-dog.svg} "$out/brand/"
install -m644 brand/ink/{blue-dog-small-white.svg,blue-dog-wide-white.svg} "$out/brand/ink/"
install -m644 projects/shore/{API.md,README.md} "$out/"
install -m644 "$web/README.md" "$out/web/"
install -m644 projects/shore/deploy/blue-shore.service "$out/"
mkdir "$out/licenses"
python3 tools/shore/notices.py projects/shore/backend/Cargo.toml > "$out/licenses/rust-notices.txt"
if [ "${2:-}" = --demo ]; then
  install -m644 projects/simulation/replay/node_modules/three/LICENSE "$out/licenses/three-license.txt"
  python3 tools/shore/notices.py --target wasm32-unknown-unknown projects/simulation/Cargo.toml > "$out/licenses/solver-notices.txt"
fi
(cd "$out" && find API.md README.md blue-shore.service blue-shore web brand geography cesium licenses -type f -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum --quiet --check SHA256SUMS)
