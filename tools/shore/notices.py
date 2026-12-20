"""Collect third-party Rust notices for the native or WASM station package.

Build first. Use the selected Cargo target and its cached, locked dependencies.
Emit package names, upstream projects and author-provided license files only.
"""

import argparse
import json
from pathlib import Path
import subprocess


def dependencies(manifest, target):
    """Return cached registry dependencies selected for this host or WASM target."""
    cmd = [
        "cargo",
        "metadata",
        "--locked",
        "--offline",
        "--format-version",
        "1",
        "--manifest-path",
        manifest,
    ]
    if not target:
        details = subprocess.check_output(["rustc", "-vV"], text=True)
        target = next(
            row.split()[-1] for row in details.splitlines() if row.startswith("host:")
        )
    cmd += ["--filter-platform", target]
    info = json.loads(subprocess.check_output(cmd))
    for package in info["packages"]:
        if (package.get("source") or "").startswith("registry+"):
            yield package


def notices(manifests, target):
    """Deduplicate the license texts and retain the package references for each."""
    packages = {}
    for manifest in manifests:
        for p in dependencies(manifest, target):
            packages[p["name"], p["version"]] = p
    texts = {}
    lines = ["Rust package notices", ""]
    for (name, version), p in sorted(packages.items()):
        key = f"{name} {version}"
        origin = f"https://crates.io/crates/{name}/{version}"
        lines.append(f"{key}    {p['license'] or 'See source'}    {origin}")
        root = Path(p["manifest_path"]).parent
        for path in sorted(root.iterdir()):
            if not path.name.upper().startswith(("LICENSE", "COPYING", "NOTICE")):
                continue
            if path.is_file() and not path.is_symlink():
                data = path.read_text(encoding="utf-8", errors="replace").strip()
                if data:
                    texts.setdefault(data, set()).add(key)
    if not packages or not texts:
        raise ValueError("Cargo packages or source license files missing")
    for data, names in texts.items():
        lines.extend(("", "Applies to " + ", ".join(sorted(names)), "", data))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target")
    parser.add_argument("manifests", nargs="+")
    args = parser.parse_args()
    print(notices(args.manifests, args.target), end="")
