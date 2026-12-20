#!/usr/bin/env bash
# Native tests compile historical C only in the host-only parity package.
set -euo pipefail
cd "$(dirname "$0")/../.."
rustc -Vv
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets --features host -- -D warnings
cargo test --locked --workspace --release --features host
cargo build --locked --release -p blue-n1 -p blue-wind --features host
LINT_TARGETS=1 bash tools/peripherals/build.sh
out=${BLUE_PERIPHERAL_OUT:-build/analysis/peripheral}
cargo run --locked --release -p blue-vc1-bench --features host --bin vc1-trace > "$out/vc1.jsonl"
