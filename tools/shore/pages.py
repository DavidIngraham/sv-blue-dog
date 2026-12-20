"""Stage the single, relocatable GCS and its isolated public recording.

Run through tools.publishing.build, including on documentation-only builds.
Every input is an explicit package source or a freshly computed simulator
output. There is deliberately no service, journal, token or database argument.
An offline ZIP is written outside the publishing root for the CI artifact.
"""

import hashlib
import html
import json
import os
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path

from projects.shore.web import cartridge, geography
from . import experiments

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "projects/shore/web"
TOOLS = ROOT / "tools/shore"
PRIVATE = ROOT / "build/analysis/shore"
CESIUM = WEB / "node_modules/cesium"
# Only the canonical GCS document starts the product. Old bookmarks are
# transport pointers with no second application, script or launcher.
ALIASES = {
    "watch/index.html": "../fleet/?view=watch",
    "sail.html": "fleet/?experiment=h1",
    "solar.html": "fleet/?experiment=solar",
    "fleet/ops/index.html": "../?boats=3",
    "fleet/sim/index.html": "../?boats=3",
}
GUIDE = """Blue Dog · Fleet ground control station

Start a local HTTP server from this extracted folder. With Python 3 run
python -m http.server 8100 --bind 127.0.0.1

http://127.0.0.1:8100/fleet/           Recorded simulation, public fields only.
http://127.0.0.1:8100/fleet/?boats=3  Independent models and Rust station.
http://127.0.0.1:8100/fleet/?boats=3&profile=platform  Sealed blank, no lab.
Use a modern WebGL 2 browser. The station stores a per-tab local journal.
Open Simulation → Experiments or use /fleet/?experiment=h1 or /fleet/?experiment=solar.
Synthetic trials only. No field equipment or credentials are involved.
"""


def digest(path):
    """Hash exact served bytes including line endings."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(folder):
    """Return lexically ordered, relative paths without following symlinks."""
    for path in sorted(
        folder.rglob("*"), key=lambda p: p.relative_to(folder).as_posix()
    ):
        if path.is_symlink():
            raise ValueError(f"Refusing linked browser asset {path}")
        if path.is_file():
            yield path, path.relative_to(folder).as_posix()


def _copy(source, output, name):
    src = source / name
    if src.is_symlink() or not src.resolve().is_relative_to(source.resolve()):
        raise ValueError(f"Unexpected browser source: {src}")
    dest = output / name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def watch(fleet):
    """Record three synthetic tracks through the shared Rust publication boundary."""
    sample = fleet / "recording.json"
    subprocess.run(
        ["node", TOOLS / "watch.mjs", fleet, sample, PRIVATE / "watch-trial.json"],
        cwd=ROOT,
        check=True,
    )
    for name in ("ops/watch.js", "ops/terrain.js", "river.svg"):
        _copy(WEB, fleet, name)
    for name in ("LICENSE.md", "ThirdParty.json", "ThirdParty.extra.json"):
        _copy(CESIUM, fleet / "cesium", name)
    for category in ("Assets", "Workers", "Widgets", "ThirdParty"):
        base = CESIUM / "Build/Cesium" / category
        if base.is_symlink() or not base.is_dir():
            raise ValueError(f"Install the locked Cesium asset set, missing {category}")
        for _, name in inventory(base):
            _copy(base, fleet / "cesium" / category, name)
    geography.build(fleet / "geography")
    audit = json.loads((PRIVATE / "watch-trial.json").read_bytes())
    weather = html.escape(audit["profile"], quote=True)
    head = (
        f'<meta name="weather" content="{weather}">'
        f'<meta name="recording" content="{digest(sample)}">'
        '<meta name="blue-experiments" content="1">'
    )
    index = fleet / "index.html"
    index.write_text(
        index.read_text(encoding="utf8").replace("<head>", "<head>" + head, 1),
        encoding="utf8",
        newline="\n",
    )


def redirect(target):
    """Preserve only allowed fleet parameters on prior simulator bookmarks."""
    if target == "../?boats=3":
        return (
            b'<!doctype html><meta charset="utf-8"><title>Blue Dog</title>'
            b'<meta name="referrer" content="no-referrer">'
            b'<script src="../compat.js"></script>\n'
        )
    return (
        '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" '
        f'content="0;url={html.escape(target, quote=True)}"><title>Blue Dog</title>\n'
    ).encode()


def seal(folder):
    """Bind every delivered byte, including the compatibility aliases under Fleet."""
    return "".join(
        f"{digest(path)}  {name}\n"
        for path, name in inventory(folder)
        if name != "SHA256SUMS"
    ).encode()


def archive(site, destination):
    """Reproduce the Fleet directory and aliases with no other checkout content."""
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as z:

        def add(path, data):
            z.writestr(
                zipfile.ZipInfo(path, (1980, 1, 1, 0, 0, 0)),
                data,
                compress_type=zipfile.ZIP_DEFLATED,
            )

        add("README.txt", GUIDE)
        for path, name in inventory(site / "fleet"):
            add(f"fleet/{name}", path.read_bytes())
        for name in ALIASES:
            if not name.startswith("fleet/"):
                add(name, (site / name).read_bytes())


def verify(site, expected):
    """Verify every file, solver fingerprint and public-data boundary after staging."""
    fleet = site / "fleet"
    manifest = fleet / "SHA256SUMS"
    if digest(manifest) != expected["fleet"] or seal(fleet) != manifest.read_bytes():
        raise ValueError("Changed Fleet bundle")
    if set(name for _, name in inventory(site / "watch")) != {"index.html"}:
        raise ValueError("Watch is only a redirect")
    for name, target in ALIASES.items():
        if (site / name).read_bytes() != redirect(target):
            raise ValueError(f"Unexpected compatibility document: {name}")
    if (fleet / "compat.js").read_bytes() != (TOOLS / "compat.js").read_bytes():
        raise ValueError("Unexpected legacy routing code")
    # Exclude Cesium's vendored documentation and worker helpers. Blog
    # articles and in-article explanatory figures have their own checks.
    documents = {
        name
        for _, name in inventory(fleet)
        if name.endswith(".html") and not name.startswith("cesium/")
    }
    if documents != {"index.html", "ops/index.html", "sim/index.html"}:
        raise ValueError("Unexpected second GCS entry")
    template = (
        (WEB / "ops/index.html")
        .read_text(encoding="utf8")
        .replace('href="/"', 'href="../"')
        .replace("../", "./")
    )
    actual = (fleet / "index.html").read_text(encoding="utf8")
    if not actual.endswith(template.split("<head>", 1)[1]):
        raise ValueError("The public shell must use the shared operator source")
    for required in ("blue-station", "blue-experiments", "recording"):
        if f'<meta name="{required}"' not in actual:
            raise ValueError(f"Missing {required} marker")
    for name in (
        "ops/entry.js",
        "ops/watch.js",
        "ops/terrain.js",
        "sim/experiments.js",
        "sim/h1.json",
        "sim/solar.json",
    ):
        if not (fleet / name).is_file():
            raise ValueError(f"Missing shared GCS input {name}")
    # Keep the original single-boat proof available only as research source.
    current = site / "fleet/sim/host.js"
    if not current.is_file() or (current.parent / "sim.js").exists():
        raise ValueError("The browser simulation must use only the fleet host")
    launcher = (site / "fleet/ops/simulator.js").read_text(encoding="utf-8")
    if "../sim/host.js" not in launcher or "../sim/sim.js" in launcher:
        raise ValueError("Unexpected simulator entry point")
    if (
        digest(fleet / "recording.json") != expected["recording"]
        or expected["watch"] != expected["recording"]
    ):
        raise ValueError("Changed simulation recording")
    if digest(fleet / "blue_station.wasm") != expected["station"]:
        raise ValueError("Changed browser station executable")
    if any(
        (fleet / name).exists()
        for name in ("public.js", "map.js", "open.js", "recording.js", "live.jsx")
    ):
        raise ValueError("Unexpected disconnected product entry")
    # Entry selection, absence of API calls and tab storage on the public
    # branch are exercised by projects/shore/web/tests/pages.mjs.
    for path, name in inventory(site):
        if path.suffix.lower() in {
            ".pem",
            ".key",
            ".db",
            ".sqlite",
            ".sqlite3",
            ".p12",
            ".env",
        }:
            raise ValueError(f"Private infrastructure file under website: {name}")


def stage(site):
    """Compile the locked browser targets and publish a manifest for both profiles.

    Build both research inputs privately. Populate the publisher's staging
    directory with one shell and only the data used by its modes. Temporary
    transfer files sit in a private directory accessible to WSL on Windows.
    A missing dependency, unsigned path change or failed projection aborts the
    enclosing build before it replaces the prior site.
    """
    if site.resolve() == PRIVATE.resolve() or PRIVATE.resolve().is_relative_to(
        site.resolve()
    ):
        raise ValueError("Keep publication output distinct from temporary inputs")
    PRIVATE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pages-", dir=PRIVATE) as folder:
        scratch = Path(folder)
        cart = scratch / "cartridge.json"
        research = scratch / "research"
        experiments.fixtures(research)
        cartridge.cartridge(research / "solar.html", cart, include_platform=True)
        root = scratch.relative_to(ROOT).as_posix()
        # Keep caches, extracted service binaries and scientific inputs out
        # of the downloadable tree. Pass only relative paths across shells.
        prefix = ["wsl.exe", "-d", "Ubuntu-24.04", "--"] if os.name == "nt" else []
        subprocess.run(
            [
                *prefix,
                "env",
                f"BLUE_FLEET_INTERMEDIATES={root}/objects",
                "bash",
                "tools/shore/fleet.sh",
                f"{root}/cartridge.json",
                f"{root}/fleet",
                f"{root}/fleet.zip",
                "--public",
            ],
            cwd=ROOT,
            check=True,
        )
        public = scratch / "fleet"
        manifest = json.loads((public / "sim/cartridge.json").read_bytes())
        if manifest["wasm_sha256"] != json.loads(cart.read_bytes())["wasm_sha256"]:
            raise ValueError("Solar lab and public fleet use different solver binaries")
        watch(public)
        _copy(TOOLS, public, "compat.js")
        experiments.bundle(manifest, research, public / "sim")
        for name, target in ALIASES.items():
            path = scratch / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(redirect(target))
            if not name.startswith("fleet/"):
                _copy(scratch, site, name)
        (public / "SHA256SUMS").write_bytes(seal(public))
        shutil.copytree(public, site / "fleet")
        out = scratch / "river-demos.zip"
        archive(site, out)
        result = {
            "fleet": digest(site / "fleet/SHA256SUMS"),
            "watch": digest(public / "recording.json"),
            "station": digest(public / "blue_station.wasm"),
            "solver": manifest["wasm_sha256"],
            "recording": digest(public / "recording.json"),
            "chart": manifest["meta"]["sha256"],
            "assembly": manifest["index"],
            "archive": digest(out),
        }
        verify(site, result)
        for name in ("sail.html", "solar.html"):
            _copy(research, PRIVATE / "research", name)
        out.replace(PRIVATE / out.name)
        return result
