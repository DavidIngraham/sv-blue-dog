"""Build the isolated fleet application and its relocatable static archive.

Usage from a checkout with the two compiled Rust targets and a local vessel
cartridge. All served paths come from an explicit client asset list. Never
walk the server home, a map pin folder, the repository or a dependency tree.
"""

import argparse
import base64
import hashlib
import json
import zipfile
from pathlib import Path

from check_pose import check

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "projects/shore/web"
REPLAY = ROOT / "projects/simulation/replay"
OUT = ROOT / "build/analysis/shore"
FILES = (
    "base.css common.js display.js science.js station.js station-worker.js pose.js pose-geometry.js "
    "ops/entry.js ops/deck.js ops/watch.css "
    "ops/ops.js ops/telemetry-panel.js ops/telemetry-panel.css ops/fleet.js ops/service.js "
    "ops/deck.css ops/tasks.js ops/sailing.js ops/weather-archive.js ops/weather.js "
    "ops/plotter.js ops/plotter.css ops/chart.js ops/reach.js ops/simulator.js ops/workspace.js "
    "sim/host.js sim/link.js sim/vessel.js sim/solver.js sim/clock.js"
).split()
CSP = (
    "default-src 'self'; object-src 'none'; connect-src 'self'; script-src 'self' 'wasm-unsafe-eval'; "
    "style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; worker-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-src 'none'"
)
MARKER = '<meta name="blue-station" content="static">'


def digest(data):
    """Return the SHA-256 identity of one binary package input."""
    return hashlib.sha256(data).hexdigest()


def package(output, station, solver, cartridge, archive, *, public=False):
    """Validate geometry and WASM before writing a subpath-safe static bundle."""
    model, index = check(WEB / "pose-geometry.js", cartridge)
    data = json.loads(cartridge.read_bytes())
    wasm = solver.read_bytes()
    backend = station.read_bytes()
    if (
        not wasm.startswith(b"\0asm")
        or b"loiter" not in wasm
        or not backend.startswith(b"\0asm")
    ):
        raise ValueError("Build both fleet WASM targets first")
    if (
        len(data["jobs"]) != 6
        or digest(base64.b64decode(data["batch"]["regional"], validate=True))
        != data["meta"]["sha256"]
    ):
        raise ValueError("Expected six current starts on the verified BD02 cartridge")
    data.pop("review", None)
    data.update(wasm=base64.b64encode(wasm).decode(), wasm_sha256=digest(wasm))
    files = {key: (WEB / key).read_bytes() for key in FILES}
    for key in (
        "ink/blue-dog-small-white.svg",
        "blue-dog-small-on-blue.svg",
        "blue-dog.svg",
        "ink/blue-dog-wide-white.svg",
    ):
        files["brand/" + key] = (ROOT / "brand" / key).read_bytes()
    files["blue_station.wasm"] = backend
    notices = solver.with_name("rust-notices.txt")
    if notices.is_file():
        files["rust-notices.txt"] = notices.read_bytes()
    elif archive:
        raise ValueError("Build the release with tools/shore/fleet.sh for Rust notices")
    if not public:
        files["README.md"] = (WEB.parent / "README.md").read_bytes()
        files["web/README.md"] = (WEB / "README.md").read_bytes()
    files["sim/river.js"] = cartridge.with_name("river.js").read_bytes()
    files["sim/engine.js"] = (REPLAY / "engine.mjs").read_bytes()
    files["sim/cartridge.json"] = json.dumps(
        data, allow_nan=False, separators=(",", ":")
    ).encode()
    files["three-license.txt"] = (REPLAY / "node_modules/three/LICENSE").read_bytes()
    # The offline terrain worker uses a local Blob for Cesium. No scripts,
    # connections, fonts or imagery may be loaded from an external origin.
    csp = CSP.replace("worker-src 'self'", "worker-src 'self' blob:") if public else CSP
    policy = f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
    if public:
        edition = digest(
            backend + files["sim/cartridge.json"] + files["station-worker.js"]
        )
        policy += f'<meta name="blue-edition" content="{edition}">'
        if data.get("platform_sha256"):
            variant = cartridge.with_name("platform.json").read_bytes()
            if digest(variant) != data["platform_sha256"]:
                raise ValueError("Unmatched sealed-blank kit")
            blank = json.loads(variant)
            pose = blank.pop("pose")
            if (
                blank["index"] != index
                or pose["index"] != index
                or pose["model"] != "SC-01-PV2-960-BLANK"
                or blank["jobs"].keys() != data["jobs"].keys()
            ):
                raise ValueError("Blank geometry does not match this solver input")
            patch = json.dumps(pose, allow_nan=False, separators=(",", ":"))
            # Keep the private instrument independent of solver state and data.
            # It loads only the unchanging CAD groups, datum and new CG.
            files["pose-platform.js"] = (
                'import "./pose-geometry.js";\n'
                f"const {{keel,...meta}}={patch};\n"
                "const g=globalThis.poseGeometry;\n"
                'if(g.index!==meta.index)throw Error("Unmatched vessel CAD");\n'
                'const groups=g.groups.filter(([role])=>role!=="keel").concat(keel);\n'
                "globalThis.poseGeometry={...g,...meta,groups};\n"
            ).encode("utf8")
            files["sim/platform.json"] = variant
            files["sim/platform.js"] = (WEB / "sim/platform.js").read_bytes()
            policy += '<meta name="blue-platform" content="available">'
    template = (WEB / "ops/index.html").read_text(encoding="utf-8")
    if "<head>" not in template or MARKER in template:
        raise ValueError("Unexpected operator document")
    page = template.replace("<head>", "<head>" + MARKER + policy, 1).replace(
        'href="/"', 'href="../"'
    )
    if public:
        # Only one shipped shell. Pages adds the recording after exercising
        # the same compiled station and solver in an isolated process.
        files["index.html"] = page.replace("../", "./").encode()
    else:
        files["ops/index.html"] = files["sim/index.html"] = page.encode()
        files["index.html"] = (
            f'<!doctype html><html lang="en"><head><meta charset="utf-8">{policy}'
            '<title>Blue Dog</title><script src="./open.js"></script></head></html>'
        ).encode()
        files["open.js"] = (
            b'location.replace("./ops/"+location.search+location.hash);\n'
        )
    files["SHA256SUMS"] = "".join(
        f"{digest(v)}  {k}\n" for k, v in sorted(files.items())
    ).encode()

    # Refuse to blend another application into this server root. Existing
    # files from a prior build may be replaced, never unrelated content.
    if output.is_symlink():
        raise ValueError("Choose a real directory for the static application")
    out = output.resolve()
    if archive and (archive.is_symlink() or archive.resolve().is_relative_to(out)):
        raise ValueError("Keep the archive outside the static server root")
    if out.exists():
        for old in out.rglob("*"):
            if old.is_symlink() or (
                old.is_file() and old.relative_to(out).as_posix() not in files
            ):
                raise ValueError(f"Use a clean output directory. Unexpected path {old}")
    for key, value in files.items():
        dest = out / key
        dest.parent.mkdir(exist_ok=True, parents=True)
        if not dest.is_file() or dest.read_bytes() != value:
            dest.write_bytes(value)
    if archive:
        archive.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as z:
            for name, contents in sorted(files.items()):
                z.writestr(
                    zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0)),
                    contents,
                    compress_type=zipfile.ZIP_DEFLATED,
                )
    print(
        f"{out} Â· {model} Â· {len(files)} files Â· {sum(map(len, files.values()))} bytes"
    )
    print(
        f"CAD {index}\nStation {digest(backend)}\nSolver {digest(wasm)}\nManifest {digest(files['SHA256SUMS'])}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUT / "preview/fleet")
    parser.add_argument("--station", type=Path, default=OUT / "blue_station.wasm")
    parser.add_argument("--solver", type=Path, default=OUT / "fleet/river.wasm")
    parser.add_argument(
        "--cartridge", type=Path, default=OUT / "browser/cartridge.json"
    )
    parser.add_argument("--archive", type=Path)
    parser.add_argument(
        "--public",
        action="store_true",
        help="Issue an isolated three-vessel Pages edition",
    )
    opts = parser.parse_args()
    package(
        opts.output,
        opts.station,
        opts.solver,
        opts.cartridge,
        opts.archive,
        public=opts.public,
    )
