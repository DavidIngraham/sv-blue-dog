"""Check P1S toolpaths of solid X sheets and edge seats in M1-C."""

from hashlib import sha256
import json, re
from zipfile import ZipFile
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, LineString
from .mast_capture import B, D, profiles, centers, cuts, devices, origin
from .mast_truss_check import paths


def check(name, row, build=B, dest=D, prefix="M1C", web_probe=None):
    """Verify slicer mode, plate bounds and sampled positive extrusions in print coordinates."""
    src = build / f"{prefix}-{name}-solid.3mf"
    with ZipFile(src) as f:
        assert not any(i.endswith(".gcode") for i in f.namelist())
    with ZipFile(build / f"proof-{name}.3mf") as f:
        cfg = json.loads(f.read("Metadata/project_settings.config"))
        assert (
            cfg["enable_support"] == "0"
            and cfg["spiral_mode"] == "0"
            and cfg["filament_type"] == ["PETG"]
        )
        assert cfg["wall_generator"] == "arachne" and cfg["wall_loops"] == "6"
        g = f.read("Metadata/plate_1.gcode").decode()
        bounds = json.loads(f.read("Metadata/plate_1.json"))["bbox_all"]
        rot = np.fromstring(
            re.findall(
                r'<item [^>]*transform="([^"]+)"', f.read("3D/3dmodel.model").decode()
            )[0],
            sep=" ",
        ).reshape(4, 3)
    features = sorted(set(re.findall("; FEATURE: (.*)", g)))
    assert not any(
        ("support" in k.lower() or "bridge" in k.lower() or "floating" in k.lower())
        for k in features
    )
    layers = g.split("; CHANGE_LAYER")[1:]
    h = len(layers) * 0.2
    dims = [bounds[2] - bounds[0], bounds[3] - bounds[1], h]
    assert max(dims) <= 250 and abs(h - row["bounds"][1][2]) < 0.01
    center = np.mean(row["bounds"], axis=0)[:2]
    side = name[0]
    idx = int(name[1]) - 1
    a, t = cuts[side][idx : idx + 2]
    tip = idx == len(cuts[side]) - 2
    sign = -1 if tip else 1
    fit = name.endswith("fit")
    shape = Polygon(profiles[side]["outline"])
    line = shape.buffer(-0.2).exterior
    worst = count = 0
    for layer in layers[3:-1:15] + [layers[-2]]:
        z = float(re.search(r"Z_HEIGHT: ([.0-9]+)", layer)[1]) - 0.1
        global_z = t - z if tip else a + z + (42 if name == "A3fit" else 0)
        targets = []
        if web_probe is not None:
            targets.extend(web_probe(name, shape, global_z - a))
        elif not fit:
            targets.extend(
                [
                    list(line.interpolate(d).coords[0])
                    for d in np.arange(0, line.length, 3)
                ]
            )
            for x in centers(side, global_z):
                low, high = shape.intersection(LineString([(x, -120), (x, 25)])).bounds[
                    1::2
                ]
                for y in np.arange(low + 1, high - 1, 2):
                    if (
                        name == "A2"
                        and x > 100
                        and z > h - 5.6
                        and abs(y + 38.57 + (x - 101) * 0.1846) < 2.9
                    ):
                        continue
                    targets.append([x, y])
        for s, j, label, left, right, front, back, lo, hi in devices:
            if s != side or not lo + 0.5 < global_z + origin < hi - 0.5:
                continue
            for edge, direction in [(left, 1), (right, -1)]:
                targets.extend(
                    [
                        [edge - 0.9 * direction, (front + back) / 2],
                        [edge, front - 0.8],
                        [edge, back + 0.8],
                    ]
                )
        if not targets:
            continue
        xy = (np.array(targets) * [sign, 1] - center) @ rot[:2, :2] + rot[3, :2]
        toolpath = paths(layer)
        xy -= np.array(cfg["extruder_offset"][0].split("x"), float)
        dist = sh.distance(sh.points(xy), toolpath)
        worst = max(worst, float(max(dist)))
        count += 1
        assert max(dist) < 0.34, (name, z, targets[np.argmax(dist)], max(dist))
    print(name, features, dims, worst, flush=True)
    (dest / src.name).write_bytes(src.read_bytes())
    return dict(
        size_mm=dims,
        grams=float(re.search(r"total filament weight .*? : ([.0-9]+)", g)[1]),
        time=re.search(r"total estimated time: (.*)", g)[1],
        features=features,
        sampled_layers=count,
        max_offset_mm=worst,
        sha256=sha256(src.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    rows = json.loads((D / "design.json").read_text())["parts"]
    results = {name: check(name, row) for name, row in rows.items()}
    (D / "slices.json").write_text(json.dumps(results, indent=2))
