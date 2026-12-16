"""M1-D geometric screening against M1-C and sampled P1S extrusion checks."""

import json
from hashlib import sha256
from functools import lru_cache
import sys
from zipfile import ZipFile
import shapely as sh
from .mast_truss_check import paths
import numpy as np
from shapely.geometry import LineString, Polygon
import trimesh
from .mast_capture import centers
from .mast_capture_check import check
from .mast_cross import B, D, cuts, CX, CY, profiles

if __name__ == "__main__" and "--light" in sys.argv:
    B, D = B.parent / "light", D.parent / "light"

design = json.loads((D / "design.json").read_text())


def web_probe(name, shape, z):
    """Probe both skins and the remaining solid sheet centerlines in each slice."""
    perimeter = shape.buffer(-0.2).exterior
    targets = [
        list(perimeter.interpolate(d).coords[0])
        for d in np.arange(0, perimeter.length, 3)
    ]
    for row in design["sheets"][name[:2]]:
        x = row["x"] + row["rate"] * z
        if not 7 < x < 407 or not shape.bounds[0] + 0.6 < x < shape.bounds[2] - 0.6:
            continue
        axis = shape.intersection(LineString([(x, -120), (x, 25)]))
        low, high = axis.bounds[1::2]
        line = LineString([(low, z), (high, z)])
        for opening in row["opening"]:
            line = line.difference(Polygon(opening))
        for part in getattr(line, "geoms", [line]):
            if part.is_empty:
                continue
            for y in np.arange(part.bounds[0] + 1, part.bounds[2] - 1, 2):
                if np.hypot(x - CX, y - CY) > 12.5:
                    targets.append([x, y])
    return targets


@lru_cache(maxsize=32)
def triangles(folder, key):
    """Return assembly-oriented triangle endpoints and heights, with checksum check."""
    p = B.parent / folder / (key + ".stl")
    doc = json.loads((D.parent / folder / "design.json").read_text())
    assert sha256(p.read_bytes()).hexdigest() == doc["parts"][key]["sha256"]
    m = trimesh.load_mesh(p)
    assert m.is_volume
    bounds = cuts[key[0]]
    i = int(key[1]) - 1
    if i == len(bounds) - 2:
        m.apply_scale([-1, 1, -1])
        m.apply_translation([0, 0, bounds[i + 1] - bounds[i]])
    tri = m.triangles
    return tri, tri[:, :, 2].min(1), tri[:, :, 2].max(1), m.volume


def section(folder, key, z):
    """Integrate area and first and second moments about X by oriented contour sums."""
    return section_moments(triangles(folder, key), z)


def section_moments(mesh_data, z):
    """Integrate the signed contour of a Z slice in a supplied triangle cache."""
    tri, lo, hi, _ = mesh_data
    strip = tri[(lo < z) & (hi > z)]
    after = np.roll(strip, -1, axis=1)

    def points(select):
        p = strip[select]
        delta = after[select] - p
        return p[:, :2] + (z - p[:, 2:3]) * delta[:, :2] / delta[:, 2:3]

    up = points((strip[:, :, 2] < z) & (after[:, :, 2] > z))
    down = points((strip[:, :, 2] > z) & (after[:, :, 2] < z))
    assert len(up) == len(strip) == len(down)
    assert np.max(abs((up - down).sum(0))) < 1e-4
    x, y = up.T
    u, v = down.T
    wedge = x * v - u * y
    vals = np.array(
        [
            wedge.sum() / 2,
            (wedge * (y + v)).sum() / 6,
            (wedge * (y * y + y * v + v * v)).sum() / 12,
        ]
    )
    return vals * np.sign(vals[0])


def compare(folder):
    """Compare identical horizontal sections. Assume perfectly bonded tile joints."""
    areas = []
    moments = []
    gaps = []
    volume = 0
    for side, levels in cuts.items():
        volume += sum(
            triangles(folder, side + str(i + 1))[-1] for i in range(len(levels) - 1)
        )
    for z in np.arange(0.837, 967, 1):
        total = np.zeros(3)
        for side, levels in cuts.items():
            i = int(np.searchsorted(levels, z)) - 1
            key = side + str(i + 1)
            total += section(folder, key, z - levels[i])
            bounds = Polygon(profiles[side]["outline"]).bounds[::2]
            xx = list(bounds)
            if side == "A":
                xx.extend([CX - 9, CX + 9])
            if folder == "capture":
                xx.extend(centers(side, z))
            else:
                for row in design["sheets"][key]:
                    x = row["x"] + row["rate"] * (z - levels[i])
                    if max(7, bounds[0]) < x < min(407, bounds[1]):
                        xx.append(x)
            gaps.append(max(np.diff(sorted(xx))))
        area, first, second = total
        areas.append(area)
        moments.append(second - first**2 / area)
    # Integrate the two solid end floors separately from the open span.
    floors = sum(
        0.4 * section(folder, side + str(i), offset)[0]
        for side, levels in cuts.items()
        for i, offset in [(1, 0.2), (len(levels) - 1, levels[-1] - levels[-2] - 0.2)]
    )
    integral = floors + np.mean(areas) * 966.6
    assert abs(integral / volume - 1) < 0.01, (integral, volume)
    return dict(
        cad_volume_mm3=volume,
        mean_area_mm2=np.mean(areas),
        min_Ix_mm4=min(moments),
        mean_Ix_mm4=np.mean(moments),
        max_pitch_mm=max(gaps),
        stations=len(areas),
    )


def roof_checks(key):
    """Check previous-layer extrusion proximity at roof mergers and closure heights."""
    side = key[0]
    i = int(key[1]) - 1
    a, t = cuts[side][i : i + 2]
    with ZipFile(B / f"proof-{key}.3mf") as z:
        layers = z.read("Metadata/plate_1.gcode").decode().split("; CHANGE_LAYER")[1:]
    levels = set()
    for z in {"A4": [21.6], "A4fit": [21.6], "B5": [160.8]}.get(key, []):
        levels.update(range(round(z / 0.2) - 2, round(z / 0.2) + 4))
    for row in design["sheets"][key[:2]]:
        for loop in row["opening"]:
            zz = np.array(loop)[:-1, 1]
            if key == "A3fit":
                zz -= 42
            if i == len(cuts[side]) - 2:
                zz = t - a - zz
            for z in zz[
                (zz > np.roll(zz, 1)) & (zz > np.roll(zz, -1))
                | (zz < np.roll(zz, 1)) & (zz < np.roll(zz, -1))
            ]:
                levels.update(range(round(z / 0.2) - 2, round(z / 0.2) + 4))
    levels.update(i for i, l in enumerate(layers) if "Overhang wall" in l)
    worst = (0.0, 0)
    samples = 0

    @lru_cache(maxsize=4)
    def deposited(j):
        segments = sh.get_parts(paths(layers[j]))
        return sh.multilinestrings(segments[sh.length(segments) > 1e-6])

    for j in sorted(levels):
        if 0 < j < len(layers):
            curr = sh.get_coordinates(sh.segmentize(deposited(j), 0.16))
            prev = sh.STRtree(sh.get_parts(deposited(j - 1)))
            _, dist = prev.query_nearest(
                sh.points(curr), return_distance=True, all_matches=False
            )
            worst = max(worst, (float(max(dist)), j + 1))
            samples += 1
    print(key, samples, worst, flush=True)
    return dict(samples=samples, max_center_distance_mm=worst[0], layer=worst[1])


if __name__ == "__main__":
    if "--roof" in sys.argv:
        results = {name: roof_checks(name) for name in design["parts"]}
        (D / "roofs.json").write_text(json.dumps(results, indent=2))
    elif "--geometry" in sys.argv:
        result = {folder: compare(folder) for folder in ("capture", "crossing")}
        print(result)
        (D / "comparison.json").write_text(json.dumps(result, indent=2))
    else:
        results = {
            name: check(
                name, row, B, D, "M1L" if D.name == "light" else "M1D", web_probe
            )
            for name, row in design["parts"].items()
        }
        (D / "slices.json").write_text(json.dumps(results, indent=2))
