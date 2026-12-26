#!/usr/bin/env bash
# Build an isolated 36-second maneuver sensitivity from the archived pilot's sources.
# Run at repository root under Linux or WSL. No edits to the working controller.
set -eu
root="$PWD"
out="$root/build/analysis/timing"
mkdir -p "$out"
trial=$(mktemp -d "$out/turn-XXXXXX")
cp -R projects/simulation/src "$trial/"
uv run python -c 'from pathlib import Path; import sys; from studies.steering.voyages import copy_host_manifest; copy_host_manifest(Path(sys.argv[1]).resolve())' "$trial"
cd "$trial"
test "$(grep -c 'if now - t > 18000 {' src/guidance.rs)" = 1
sed -i 's/if now - t > 18000 {/if now - t > 36000 {/' src/guidance.rs
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$HOME/bd-turn-window}"
cargo build --locked --offline --release --bin river --target wasm32-unknown-unknown
cp "$CARGO_TARGET_DIR/wasm32-unknown-unknown/release/river.wasm" "$out/turn36.wasm"
sha256sum src/guidance.rs "$out/turn36.wasm"
