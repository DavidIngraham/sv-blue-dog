"""Package only the data and instruments used by the GCS Simulation dock.

The offline H1 and installed regression fixtures remain outside Pages.
Extract both from fresh, independent builds. Share identical solver, chart,
CAD and sensor bytes with the fleet only after checking equality. No private
page, boot script or embedded web application is sent to a visitor.
"""

import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
REPLAY = ROOT / "projects/simulation/replay"
PANEL = ROOT / "projects/shore/web/sim"
FIELDS = frozenset(
    "batch coverage gorge reaches baselineRig stations sections wingStudy pivot presets "
    "swell provenance installedScenes installedWiring".split()
)


def read_data(path):
    """Decode the single JSON record embedded in the private simulation fixture."""
    doc = path.read_text(encoding="utf-8")
    marker = 'id="data">'
    if doc.count(marker) != 1:
        raise ValueError(f"Unexpected research record in {path}")
    return json.loads(doc.split(marker, 1)[1].split("</script>", 1)[0])


def shared(data, fleet, tool):
    """Validate shared inputs and return a standalone, auditable experiment delta."""
    if (
        data["wasm"] != fleet["wasm"]
        or data["windHead"] != fleet["renderer"]["windHead"]
    ):
        raise ValueError(
            "Fleet and experiment use different solver or wind-head inputs"
        )
    keep = {k: v for k, v in data.items() if k in FIELDS}
    if tool == "solar":
        wiring = keep["installedWiring"] = data["installedWiring"].copy()
        keep["batch"] = data["batch"].copy()
        for key in ("production", "atlas", "array"):
            if wiring.pop(key) != fleet["renderer"][key]:
                raise ValueError(f"Fleet and installed experiment differ at {key}")
        if keep["batch"].pop("regional") != fleet["batch"]["regional"]:
            raise ValueError("Mismatched regional chart in installed experiment")
    elif tool != "h1" or not keep["coverage"]:
        raise ValueError("Missing H1 coverage and probe inputs")
    return json.dumps(keep, separators=(",", ":"), allow_nan=False).encode("utf-8")


def fixtures(directory):
    """Generate self-contained regression inputs, kept outside the public tree."""
    from projects.vessel.assembly.analysis import studio, solar_studio

    for module, name in ((studio, "sail"), (solar_studio, "solar")):
        folder = directory / name
        folder.mkdir(parents=True)
        if module is studio:
            module.build(folder, blog_home="index.html")
        else:
            module.build(folder)
        shutil.copyfile(folder / "sail.html", directory / (name + ".html"))


def bundle(fleet, directory, out):
    """Compile a lazy GCS module, its style, dependencies and profile-specific data."""
    for key, name in (("h1", "sail"), ("solar", "solar")):
        data = read_data(directory / (name + ".html"))
        (out / (key + ".json")).write_bytes(shared(data, fleet, key))
    prefix = ["wsl.exe", "-d", "Ubuntu-24.04", "--"] if os.name == "nt" else []
    body = subprocess.run(
        [
            *prefix,
            "./node_modules/.bin/esbuild",
            "../../shore/web/sim/experiments.jsx",
            "--bundle",
            "--format=esm",
            "--alias:react=./node_modules/react",
            "--alias:react-dom=./node_modules/react-dom",
            "--external:./river.js",
            "--minify",
            "--legal-comments=inline",
        ],
        cwd=REPLAY,
        check=True,
        stdout=subprocess.PIPE,
    ).stdout
    if b"mountExperiments" not in body or b"blue-dog-mark" in body:
        raise ValueError("Expected only the integrated GCS instrumentation entry")
    (out / "experiments.js").write_bytes(body)
    shutil.copyfile(PANEL / "experiments.css", out / "experiments.css")
    for dep in ("react", "react-dom", "scheduler"):
        shutil.copyfile(
            REPLAY / "node_modules" / dep / "LICENSE", out / (dep + "-license.txt")
        )
