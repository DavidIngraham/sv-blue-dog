"""Verify spiral returns in re-sliced Bambu projects and publish the reviewed 3MFs."""

from hashlib import sha256
import json
import re
from zipfile import ZipFile
import numpy as np
from shapely.geometry import LineString, Point
from .mast_spiral import B, D


def check(side, job, data, source=B, dest=D, prefix="M1V"):
    """Verify projected extrusion at both folds of each rib at sampled heights."""
    src = source / f"{prefix}-{side}-{job}.3mf"
    with ZipFile(src) as project:
        assert not any(i.endswith(".gcode") for i in project.namelist())
    with ZipFile(source / f"check-{side}-{job}.3mf") as z:
        cfg = json.loads(z.read("Metadata/project_settings.config"))
        assert cfg["spiral_mode"] == "1" and cfg["filament_type"] == ["PETG"]
        assert cfg["wall_loops"] == "1" and cfg["enable_support"] == "0"
        assert cfg["bottom_shell_layers"] == ("2" if job.endswith("-end") else "0")
        transform = re.findall(
            r'<item [^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode()
        )[0]
        rot = np.fromstring(transform, sep=" ").reshape(4, 3)
        g = z.read("Metadata/plate_1.gcode").decode()
        bounds = json.loads(z.read("Metadata/plate_1.json"))["bbox_all"]
    height = float(re.search(r"max_z_height: ([.0-9]+)", g)[1])
    lo, hi = np.array(data["bounds"]).reshape(2, 2)
    coords = np.array(
        re.findall(r"^G1 Z([.0-9]+) X([.0-9]+) Y([.0-9]+) E[.0-9]+", g, re.M), float
    )
    levels = [2, height / 2, height - 2]
    if "sweeps" in data:
        cycles = 1 if job == "test-open" else 6
        levels.extend(np.arange(1, cycles * 8) * height / (8 * cycles))
    worst = 0
    for z in levels:
        pts = coords[(coords[:, 0] > z - 0.22) & (coords[:, 0] < z + 0.22), 1:]
        xy = (pts - rot[3, :2]) @ rot[:2, :2].T
        center = (xy.min(axis=0) + xy.max(axis=0)) / 2
        line = LineString(
            (xy - center) * ([-1, 1] if job == "tip-end" else [1, 1]) + (lo + hi) / 2
        )
        if "sweeps" in data:
            idx = z / height * 8 * cycles
            slots = [
                np.array(r)[int(idx), 1:] * (1 - idx % 1)
                + np.array(r)[int(idx) + 1, 1:] * (idx % 1)
                for r in data["sweeps"]
            ]
        else:
            slots = data["slots"]
        for x, b, y1, y2, t in slots:
            for y in [y1 + 0.2, y2 - 0.2]:
                dist = line.distance(Point(x, y))
                worst = max(dist, worst)
                assert dist < (0.08 if "sweeps" in data else 0.06), (
                    side,
                    job,
                    z,
                    x,
                    y,
                    dist,
                )
    print("Max return offset", worst)
    dims = [bounds[2] - bounds[0], bounds[3] - bounds[1], height]
    assert max(dims) < 250
    print(src.name, dims)
    (dest / src.name).write_bytes(src.read_bytes())
    return dict(
        size_mm=dims,
        max_sample_offset_mm=worst,
        grams=float(re.search(r"total filament weight .*? : ([.0-9]+)", g)[1]),
        time=re.search(r"total estimated time: (.*)", g)[1],
        sha256=sha256(src.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    plan = json.loads((D / "sections.json").read_text())
    results = {
        f"{side}-{job}": check(side, job, plan[side])
        for side in "AB"
        for job in ("test-open", "full-open", "cap-end", "tip-end")
    }
    (D / "slices.json").write_text(json.dumps(results, indent=2))
