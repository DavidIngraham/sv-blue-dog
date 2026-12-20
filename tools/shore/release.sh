#!/usr/bin/env bash
# Create a deployment artifact from the exact directory tested locally.
# Operational data, browser-only WASM and the simulator stay outside it.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [[ "$(uname -s)" != Linux ]]; then echo 'Build on Linux' >&2; exit 2; fi
name="blue-shore-linux-$(uname -m)"
dest=${1:-build/analysis/shore/$name.tar.gz}
dir=$(mktemp -d "${TMPDIR:-/tmp}/blue-shore-release.XXXXXXXX")
bash tools/shore/package.sh "$dir/blue-shore"
python3 tools/shore/rehearse.py "$dir/blue-shore"
mkdir -p "$(dirname "$dest")"
tar -C "$dir" --sort=name --mtime="@0" --owner=0 --group=0 --numeric-owner -czf "$dest" blue-shore
mkdir "$dir/check"
tar -C "$dir/check" -xzf "$dest"
(cd "$dir/check/blue-shore" && sha256sum --quiet --check SHA256SUMS)
sha256sum "$dest" "$dir/blue-shore/blue-shore"
