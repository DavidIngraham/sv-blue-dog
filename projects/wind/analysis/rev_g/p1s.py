"""Prepare editable, single-object W1G projects and independently slice saved files."""

import json
import subprocess
import zipfile
from pathlib import Path
import sys
import trimesh
from .dfm import DEST, TMP, TOOLS, PARTS
from .masthead import digest

APP = Path("C:/Program Files/Bambu Studio/bambu-studio.exe")
NAMES = [
    "Coupon",
    "Nest",
    "Comb",
    "Gauge",
    "Seat",
    "Deck",
    "Plug",
    "Reflector",
    "Tip",
    "Core",
]


def profile(group, name):
    """Flatten the inheritance chain of an installed BBL profile."""
    root = APP.parent / "resources/profiles/BBL" / group
    data = {}
    while name:
        parent = json.loads((root / (name + ".json")).read_text(encoding="utf-8-sig"))
        name = parent.pop("inherits", None)
        data = parent | data
    return data


def run(log, *args):
    """Run Studio headlessly, retaining its output beside the local proof."""
    subprocess.run(
        [APP, *args],
        cwd=TMP,
        stdout=log,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW,
        check=True,
        timeout=240,
    )


def main(names):
    """Record mesh, editable project and time/material estimates per part."""
    machine = profile("machine", "Bambu Lab P1S 0.4 nozzle")
    machine["nozzle_volume_type"] = machine["default_nozzle_volume_type"]
    filament = profile("filament", "Bambu ASA @BBL X1C 0.4 nozzle")
    process = profile("process", "0.20mm Standard @BBL X1C")
    assert (
        machine["name"] in filament["compatible_printers"]
        and machine["name"] in process["compatible_printers"]
    )
    for label, data in (("machine", machine), ("filament", filament)):
        (TMP / (label + ".json")).write_text(json.dumps(data))
    path = DEST / "Slices.json"
    report = json.loads(path.read_text()) if names and path.exists() else {}
    for name in names or NAMES:
        assert name in NAMES
        src = TMP / (name + ".stl")
        dims = trimesh.load_mesh(src).extents
        assert max(dims) < 235
        large = name in ("Core", "Tip")
        settings = process | dict(
            curr_bed_type="Textured PEI Plate",
            wall_loops="4",
            top_shell_layers="6",
            bottom_shell_layers="6",
            brim_type="outer_only",
            brim_width="8" if large else "4",
            enable_support="0",
            layer_height="0.2" if large else "0.1",
            sparse_infill_density="15%" if large else "85%",
            sparse_infill_pattern="gyroid",
            wall_generator="arachne",
        )
        (TMP / "job.json").write_text(json.dumps(settings))
        job = DEST / (name + ".3mf")
        proof = TMP / (name + "-proof.3mf")
        with (TMP / (name + ".log")).open("wb") as log:
            run(
                log,
                "--load-settings",
                "machine.json;job.json",
                "--load-filaments",
                "filament.json",
                "--orient",
                "0",
                "--arrange",
                "1",
                "--export-3mf",
                job,
                src,
            )
            run(log, "--slice", "0", "--export-3mf", proof, job)
        with zipfile.ZipFile(job) as z:
            assert not any(f.endswith(".gcode") for f in z.namelist())
            cfg = json.loads(z.read("Metadata/project_settings.config"))
            assert (
                cfg["printer_settings_id"] == machine["name"]
                and cfg["filament_type"][0] == "ASA"
            )
        with zipfile.ZipFile(proof) as z:
            lines = (
                z.read("Metadata/plate_1.gcode").decode(errors="replace").splitlines()
            )
        for key, value in {
            "printer_model": "Bambu Lab P1S",
            "nozzle_diameter": "0.4",
            "nozzle_volume_type": "Standard",
            "filament_type": "ASA",
            "enable_support": "0",
            "layer_height": settings["layer_height"],
            "wall_loops": "4",
            "sparse_infill_density": settings["sparse_infill_density"],
        }.items():
            assert f"; {key} = {value}" in lines, (name, key)
        stats = [
            s
            for s in lines
            if s.startswith(
                (
                    "; total filament weight",
                    "; model printing time",
                    "; filament used [g]",
                    "; total estimated time",
                )
            )
        ]
        assert stats and any(s.startswith("G1 X") for s in lines)
        source = "Tooling" if name in TOOLS else "Stock" if name in PARTS else name
        report[name] = dict(
            qty=4 if name == "Gauge" else 1,
            mm=dims.round(3).tolist(),
            source=digest(DEST / (source + ".sc")),
            mesh=digest(src),
            project=digest(job),
            studio=digest(APP),
            stats=stats,
        )
        print(name, stats, flush=True)
        path.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
