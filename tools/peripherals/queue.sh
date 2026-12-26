#!/usr/bin/env bash
# Build the additional no-board receive producer and Embassy queue measurement.
set -euo pipefail
cd "$(dirname "$0")/../.."
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/target}"
out=${BLUE_PERIPHERAL_OUT:-build/analysis/peripheral}
mkdir -p "$out"
target=thumbv6m-none-eabi
args=(--locked --release -p blue-n1 --features probe --target "$target" --bin n1-queued)
cargo clippy "${args[@]}" -- -D warnings
cargo rustc "${args[@]}" -- -C link-arg=-Tprojects/vessel/sensors/ais/firmware/queued.x
elf="$CARGO_TARGET_DIR/$target/release/n1-queued"
arm-none-eabi-size "$elf"
arm-none-eabi-objcopy -O binary "$elf" "$out/n1-queued.bin"
arm-none-eabi-nm "$elf" > "$out/n1-queued.sym"
arm-none-eabi-nm --defined-only --size-sort --print-size "$elf" > "$out/n1-queued.map"
