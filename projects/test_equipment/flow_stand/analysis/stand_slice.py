"""Make neutral P1S projects and independently slice each into ignored proof files."""

from pathlib import Path
import json
import re
import subprocess
import sys
import zipfile
from hashlib import sha256

ROOT = Path(__file__).resolve().parents[4]
CAD = ROOT / "projects/test_equipment/flow_stand/cad"
BASE = ROOT / "build/analysis/mast/crossing"
OUT = ROOT / "build/analysis/flowstand"
APP = Path("C:/Program Files/Bambu Studio/bambu-studio.exe")


DUCT = ("20-spreader", "21-frame", "22-grid")


def main(only=(), trial=None):
    """Slice P1S PETG projects. Trial (gyroid %, walls, skin layers) writes only to build."""
    OUT.mkdir(parents=True, exist_ok=True)
    target = CAD
    if trial:
        assert set(only) == set(DUCT)
        target = OUT / ("trial-" + "-".join(map(str, trial)))
    (target / "projects").mkdir(exist_ok=True, parents=True)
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
    report = (
        json.loads((CAD / "slicing.json").read_text()) if only and not trial else {}
    )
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
        if name in ("12-honeycomb", "22-grid"):
            profile.update(
                wall_generator="arachne", brim_type="no_brim", brim_width="0"
            )
        if name in DUCT:
            # Keep the 1 mm minimum top thickness, including over sparse fill.
            density, walls, skins = trial or (10, 2, 3)
            profile.update(
                sparse_infill_density=f"{density}%",
                wall_loops=str(walls),
                top_shell_layers=str(skins),
                bottom_shell_layers=str(skins),
            )
        (OUT / "trial.json").write_text(json.dumps(profile))
        job = target / "projects" / (name + ".3mf")
        work = target if trial else OUT
        proof = work / ("proof-" + name + ".3mf")
        with (work / (name + ".log")).open("wb") as log:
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
        (target / "slicing.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:] == ["--compare"]:
        for trial in [(25, 4, 5), (10, 4, 5), (10, 3, 3), (10, 2, 3), (5, 2, 3)]:
            print(trial, flush=True)
            main(DUCT, trial)
    else:
        main(sys.argv[1:])
