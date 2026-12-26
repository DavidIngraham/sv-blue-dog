#!/usr/bin/env bash
# Link the regular and chart-mailbox U575ZI fixtures, never flash a device.
set -euo pipefail
cd "$(dirname "$0")/../.."
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/target}"
out=${BLUE_PERIPHERAL_OUT:-build/analysis/peripheral}
mkdir -p "$out"
manifest=projects/simulation/Cargo.toml
target=thumbv8m.main-none-eabihf
cargo test --manifest-path "$manifest" --locked --no-default-features --test board_clock
for spec in board/u575 region-bench/u575-region; do
    kind=${spec%/*}
    name=${spec#*/}
    cargo rustc --manifest-path "$manifest" --locked --release --no-default-features \
        --features "$kind" --bin u575 --target "$target" \
        -- -Lprojects/simulation -Ctarget-cpu=cortex-m33 -Clink-arg=-Tlink.x
    elf="$CARGO_TARGET_DIR/$target/release/u575"
    arm-none-eabi-size "$elf"
    arm-none-eabi-objcopy -O binary "$elf" "$out/$name.bin"
    arm-none-eabi-nm "$elf" > "$out/$name.sym"
done
