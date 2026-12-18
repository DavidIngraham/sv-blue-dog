"""Make neutral P1S projects and independently slice each into ignored proof files."""

from pathlib import Path
import json
import re
import subprocess
import sys
import zipfile
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[3]
CAD = ROOT / "cad/wind/FlowStand"
BASE = ROOT / "build/analysis/mast/crossing"
OUT = ROOT / "build/analysis/flowstand"
APP = Path("C:/Program Files/Bambu Studio/bambu-studio.exe")


def main(only=()):
    """Reuse the local M1-D P1S/Generic PETG profiles, changing shell settings."""
    OUT.mkdir(parents=True, exist_ok=True)
    (CAD / "projects").mkdir(exist_ok=True)
    for name in ("machine", "filament"):
        (OUT / f"{name}.json").write_bytes((BASE / f"{name}.json").read_bytes())
    settings = json.loads((BASE / "solid.json").read_text())
    settings.update(
        wall_loops="4",
        sparse_infill_density="25%",
        sparse_infill_pattern="gyroid",
        top_shell_layers="5",
        bottom_shell_layers="5",
        brim_width="4",
        brim_type="outer_only",
    )
    (OUT / "trial.json").write_text(json.dumps(settings))
    report = json.loads((CAD / "slicing.json").read_text()) if only else {}
    assert set(only) <= {f.stem for f in (CAD / "parts").glob("*.stl")}
    for src in sorted((CAD / "parts").glob("*.stl")):
        name = src.stem
        if only and name not in only:
            continue
        profile = settings.copy()
        if name.startswith(("08-", "11-", "16-")):
            profile.update(wall_loops="6", sparse_infill_density="40%")
        if name == "13-backing":
            # Fill the small insert carrier with perimeters around its pilot.
            profile.update(wall_loops="12")
        if name == "12-honeycomb":
            profile.update(
                wall_generator="arachne", brim_type="no_brim", brim_width="0"
            )
        (OUT / "trial.json").write_text(json.dumps(profile))
        job = CAD / "projects" / (name + ".3mf")
        proof = OUT / ("proof-" + name + ".3mf")
        with (OUT / (name + ".log")).open("wb") as log:
            for args in [
                [
                    "--load-settings",
                    "machine.json;trial.json",
                    "--load-filaments",
                    "filament.json",
                    "--orient",
                    "0",
                    "--arrange",
                    "1",
                    "--export-3mf",
                    str(job),
                    str(src),
                ],
                ["--slice", "0", "--export-3mf", str(proof), str(job)],
            ]:
                subprocess.run(
                    [APP, *args],
                    cwd=OUT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    check=True,
                    timeout=180,
                )
        with zipfile.ZipFile(job) as z:
            assert not any(f.endswith(".gcode") for f in z.namelist())
        with zipfile.ZipFile(proof) as z:
            g = z.read("Metadata/plate_1.gcode").decode(errors="replace")
        stats = [
            line
            for line in g.splitlines()
            if re.search(
                r"^; (model printing time|total filament weight|filament used \[g\]|total estimated time)",
                line,
            )
        ]
        report[name] = dict(
            stl=sha256(src.read_bytes()).hexdigest(),
            project=sha256(job.read_bytes()).hexdigest(),
            stats=stats,
        )
        print(name, stats, flush=True)
        (CAD / "slicing.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
