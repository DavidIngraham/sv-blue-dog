#!/usr/bin/env bash
# Compile only the two memory-only WASM entry points, with independent Rust
# graphs. Use the current verified sailing viewer inputs, never service data.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ -f "$HOME/.cargo/env" ]; then source "$HOME/.cargo/env"; fi
export CARGO_TARGET_DIR=${BLUE_FLEET_TARGET:-${CARGO_TARGET_DIR:-"$HOME/.cache/bluedog/fleet-target"}}
base=${BLUE_FLEET_INTERMEDIATES:-build/analysis/shore/fleet}
mkdir -p "$base"
cargo build --locked --manifest-path projects/shore/station/Cargo.toml --release --target wasm32-unknown-unknown
install -m644 "$CARGO_TARGET_DIR/wasm32-unknown-unknown/release/blue_station.wasm" "$base/"
if [[ "${4:-}" == "--public" ]]; then
  # Solar Studio just built this target from the locked sailing crate.
  # Pages requires byte equality with the lab's embedded solver.
  install -m644 "build/analysis/sailing-loop/target/wasm32-unknown-unknown/release/river.wasm" "$base/"
else
  cargo build --locked --manifest-path projects/simulation/Cargo.toml --bin river --release --target wasm32-unknown-unknown
  install -m644 "$CARGO_TARGET_DIR/wasm32-unknown-unknown/release/river.wasm" "$base/"
fi
python3 tools/shore/notices.py --target wasm32-unknown-unknown projects/shore/station/Cargo.toml projects/simulation/Cargo.toml > "$base/rust-notices.txt"
python3 tools/shore/static.py --station "$base/blue_station.wasm" --solver "$base/river.wasm" \
  --cartridge "${1:-build/analysis/shore/browser/cartridge.json}" \
  --output "${2:-build/analysis/shore/preview/fleet}" --archive "${3:-build/analysis/shore/fleet.zip}" \
  "${@:4}"
