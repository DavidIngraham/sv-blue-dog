#!/usr/bin/env bash
# Build Rust peripheral candidates without flashing or running any target.
set -euo pipefail
cd "$(dirname "$0")/../.."
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/target}"
out=${BLUE_PERIPHERAL_OUT:-build/analysis/peripheral}
mkdir -p "$out"
build() {
    local package=$1 feature=$2 target=$3
    shift 3
    local opts=(--locked --release --package "$package" --features "$feature" --target "$target" "$@")
    if [[ "${LINT_TARGETS:-0}" = 1 ]]; then
        cargo clippy "${opts[@]}" -- -D warnings
    fi
    cargo build "${opts[@]}"
}
m0=thumbv6m-none-eabi
m4=thumbv7em-none-eabihf
m33=thumbv8m.main-none-eabihf
build blue-n1 wl33 "$m0" --lib
build blue-boot wl33 "$m0" --lib
build blue-boot u575 "$m33" --lib
build blue-s1 g431 "$m4" --lib
build blue-wind g431 "$m4" --bin w1
vc1=(--locked --release -p blue-vc1-bench --features u575 --target "$m33" --bin vc1-dry)
if [[ "${LINT_TARGETS:-0}" = 1 ]]; then
    cargo clippy "${vc1[@]}" -- -D warnings
fi
# Same 192 KiB SRAM1 and 48 KiB stack reservation as the U575ZI mailbox.
cargo rustc "${vc1[@]}" -- -Lprojects/simulation -Ctarget-cpu=cortex-m33 -Clink-arg=-Tlink.x
cargo rustc --locked --release -p blue-n1 --features probe --target "$m0" --bin n1-kernel \
    -- -C link-arg=-Tprojects/vessel/sensors/ais/firmware/kernel.x
for spec in "$m0/n1-kernel" "$m4/w1" "$m33/vc1-dry"; do
    name="${spec#*/}"
    elf="$CARGO_TARGET_DIR/${spec%/*}/release/$name"
    arm-none-eabi-size "$elf"
    arm-none-eabi-objcopy -O binary "$elf" "$out/$name.bin"
    arm-none-eabi-nm "$elf" > "$out/$name.sym"
done
# N1 is an emulation kernel. VC1 has vectors for an isolated replay only.
sha256sum Cargo.lock "$out/w1.bin" "$out/n1-kernel.bin" "$out/vc1-dry.bin" > "$out/firmware.sha256"
