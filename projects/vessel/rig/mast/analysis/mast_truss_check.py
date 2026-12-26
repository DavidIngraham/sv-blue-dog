"""Inspect ordinary-layer P1S toolpaths against M1-T structural centerlines."""

from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json, re, sys
import numpy as np
import shapely as sh
from shapely.geometry import Polygon

SHEET = "--sheet" in sys.argv
VARIANT = "sheet" if SHEET else "truss"
PREFIX = "M1S" if SHEET else "M1T"
B = Path("build/analysis/mast") / VARIANT
D = Path("projects/vessel/rig/mast/cad") / VARIANT
moves = re.compile(
    r"^G([123]) X([-.0-9]+) Y([-.0-9]+)(?: I([-.0-9]+) J([-.0-9]+))?(?: E([-.0-9]+))?",
    re.M,
)


def paths(layer):
    """Reconstruct positive XY extrusion, subdividing circular moves in radians."""
    p = None
    lines = []
    for cmd, x, y, i, j, e in moves.findall(layer):
        q = complex(float(x), float(y))
        if p is not None and e and float(e) > 0:
            if i:
                c = p + complex(float(i), float(j))
                a = np.angle((q - c) / (p - c))
                if cmd == "2" and a > 0:
                    a -= 2 * np.pi
                if cmd == "3" and a < 0:
                    a += 2 * np.pi
                n = max(1, int(abs(a) * abs(p - c) ** 0.5 * 4) + 1)
                for k in range(1, n):
                    r = c + (p - c) * np.exp(1j * a / (n - k + 1))
                    lines.append([p, r])
                    p = r
            lines.append([p, q])
        p = q
    a = np.array(lines)
    return sh.multilinestrings(sh.linestrings(np.stack([a.real, a.imag], axis=-1)))


def check(name, row, profile):
    """Look for lost truss legs, shell and spar on sampled interior layers."""
    src = B / f"{PREFIX}-{name}.3mf"
    with ZipFile(src) as f:
        assert not any(i.endswith(".gcode") for i in f.namelist())
    with ZipFile(B / f"check-{name}.3mf") as f:
        cfg = json.loads(f.read("Metadata/project_settings.config"))
        assert (
            cfg["enable_support"] == "0"
            and cfg["spiral_mode"] == "0"
            and cfg["filament_type"] == ["PETG"]
        )
        assert cfg["wall_generator"] == "arachne" and cfg["wall_loops"] == "2"
        g = f.read("Metadata/plate_1.gcode").decode()
        bounds = json.loads(f.read("Metadata/plate_1.json"))["bbox_all"]
        rot = np.fromstring(
            re.findall(
                r'<item [^>]*transform="([^"]+)"', f.read("3D/3dmodel.model").decode()
            )[0],
            sep=" ",
        ).reshape(4, 3)
    features = sorted(set(re.findall("; FEATURE: (.*)", g)))
    assert not any(("support" in k.lower() or "bridge" in k.lower()) for k in features)
    layers = g.split("; CHANGE_LAYER")[1:]
    h = len(layers) * 0.2
    dims = [bounds[2] - bounds[0], bounds[3] - bounds[1], h]
    assert max(dims) <= 250 and abs(h - row["bounds"][1][2]) < 0.01
    center = np.mean(row["bounds"], axis=0)[:2]
    sign = -1 if "tip" in name else 1
    line = Polygon(profile["outline"]).buffer(-0.2).exterior
    skin = [list(line.interpolate(d).coords[0]) for d in np.arange(0, line.length, 3)]
    if name[0] == "A":
        skin.extend(
            [
                [206.637 + 11.72 * np.cos(t), -59.254 + 11.72 * np.sin(t)]
                for t in np.arange(0, 6.28, 0.2)
            ]
        )
    worst = 0
    count = 0
    for layer in layers[:2] + layers[4:-2:15]:
        z = float(re.search(r"Z_HEIGHT: ([.0-9]+)", layer)[1]) - 0.1
        targets = skin.copy()
        for x, lo, hi in row["webs"]:
            if SHEET:
                # Probe both wall passes through the sheet, excluding junctions.
                if z < 0.4 and name.endswith("-end"):
                    continue
                targets.extend(
                    [
                        [x + dx, y]
                        for dx in (-0.21, 0.21)
                        for y in np.arange(lo + 1, hi - 1, 1)
                    ]
                )
                continue
            if z < 0.4:
                targets.extend([[x, y] for y in np.arange(lo + 0.5, hi - 0.5, 0.4)])
                continue
            depth = hi - lo
            pitch = 193.4 / max(1, int(193.4 * 0.65 / depth))
            dy = np.clip(
                (z % pitch) / pitch * depth, 1, depth - 1
            )  # Probe the chord center at leg ends.
            targets.extend([[x, lo + dy], [x, hi - dy], [x, lo + 1], [x, hi - 1]])
        xy = (np.array(targets) * [sign, 1] - center) @ rot[:2, :2] + rot[3, :2]
        toolpath = paths(layer)
        xy -= np.array(cfg["extruder_offset"][0].split("x"), float)
        dist = sh.distance(sh.points(xy), toolpath)
        if SHEET and len(targets) > len(skin):
            assert max(dist[len(skin) :]) < 0.15, (
                name,
                z,
                targets[np.argmax(dist)],
                max(dist),
            )
        worst = max(worst, float(max(dist)))
        count += 1
        assert max(dist) < 0.25, (name, z, targets[np.argmax(dist)], max(dist))
    print(name, features, dims, worst, flush=True)
    (D / src.name).write_bytes(src.read_bytes())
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
    design = json.loads((D / "design.json").read_text())
    profiles = json.loads((D.parent / "x/sections.json").read_text())
    result = {}
    for side in "AB":
        for job in ["test-open", "full-open", "cap-end", "tip-end"]:
            key = side + "-" + job
            result[key] = check(
                key, design["parts"][key.rsplit("-", 1)[0]], profiles[side]
            )
    (D / "slices.json").write_text(json.dumps(result, indent=2))
