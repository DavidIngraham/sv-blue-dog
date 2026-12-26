"""M1-D continuous sheet lattice. Dimensions in mm in the M1 section frame."""

from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import manifold3d as mf
import shapely as sh
from shapely.geometry import Polygon, box
import trimesh
from .mast_capture import (
    M,
    MM,
    CX,
    CY,
    W,
    cuts,
    paths,
    devices,
    origin,
    part,
    profiles,
    xz,
    yz,
    prism,
    Point,
)

D = Path("projects/vessel/rig/mast/cad/crossing")
B = Path("build/analysis/mast/crossing")
PITCH = 50.0
STEP = 76.0
RATE = PITCH / STEP
LIMITS = (7.0, 407.0)
report = {}
examples = {}


def tracks(side, a, h):
    """Return X intercept at print-section base and signed dx/dz for both families."""
    left, right = (7, 227) if side == "A" else (227, 407)
    for rate in (-RATE, RATE):
        for n in range(-14, 24):
            x = LIMITS[0] + n * PITCH + rate * a
            if (
                max(x, x + rate * h) > left - W / 2
                and min(x, x + rate * h) < right + W / 2
            ):
                yield x, rate


def relief(y0, y1, z0, z1, h, tip):
    """Only close a blind opening with a sloped roof. Z is local to the tile."""
    if tip:
        z0, z1 = h - z1, h - z0
    z0 = max(-1, z0)
    z1 = min(h + 1, z1)
    roof = z1 + (y1 - y0) / 1.16
    vertices = [(y0, z0), (y1, z0), (y1, z1), ((y0 + y1) / 2, roof), (y0, z1)]
    return Polygon([(y, h - z if tip else z) for y, z in vertices])


def clearances(side, a, h, x, rate):
    """Project only intercepted hardware and swept leads into this sheet's YZ plane."""
    board = []
    for s, j, label, l, r, f, b, lo, hi in devices:
        if side != s or not a <= cuts[s][j] <= a + h + 0.00001:
            continue
        board.append((label, l, r, f, b, lo, hi))
        if label == "N1":
            board.extend(
                [
                    (label, 76, 98, -39.84, -35.6, lo, hi),
                    ("JST", 89.25, 95.75, -39, -35, 438.5, 445.5),
                ]
            )
        if label in ("LTE", "GNSS"):
            low, high = next(
                p["bounds"] for p in M["parts"] if p["name"] == label + "_can"
            )
            board.append((label, low[0], high[0], low[1], high[1], low[2], high[2]))
    tip = abs(a + h - cuts[side][-1]) < 0.01
    bottom = a + origin
    for label, l, r, f, b, lo, hi in board:
        z0, z1 = sorted(((l - 0.45 - W / 2 - x) / rate, (r + 0.45 + W / 2 - x) / rate))
        z0 = max(z0, lo - bottom - 0.45)
        z1 = min(z1, hi - bottom + 0.45)
        if z1 > max(0, z0) and z0 < h:
            yield label, relief(f - 0.45, b + 0.45, z0, z1, h, tip)
    for name, path in paths.items():
        pts = np.array(path["points"], float)
        if (pts[0, 0] < 227) != (side == "A"):
            continue
        pts[:, 2] -= bottom
        margin = path["radius"] + 0.6
        band = margin * np.hypot(1, rate) + W / 2
        for p, q in zip(pts, pts[1:]):
            if min(p[2], q[2]) > h + margin or max(p[2], q[2]) < -margin:
                continue
            d = p[0] - x - rate * p[2]
            delta = q[0] - x - rate * q[2] - d
            if abs(delta) < 1e-8:
                if abs(d) > band:
                    continue
                u, v = 0, 1
            else:
                u, v = sorted(((-band - d) / delta, (band - d) / delta))
                u, v = max(u, 0), min(v, 1)
                if u > v:
                    continue
            m = p + (q - p) * u
            n = p + (q - p) * v
            y0, y1 = sorted([m[1], n[1]])
            z0, z1 = sorted([m[2], n[2]])
            if z0 - margin > h or z1 + margin < 0:
                continue
            top = z1 + margin
            if name == "GH_four_wire" and a == cuts["A"][1] and top > h - 5:
                top = h + 1
            yield name, relief(y0 - margin, y1 + margin, z0 - margin, top, h, tip)


def single_peak(poly, tip):
    """Close intersecting roofs from the two outside edges without starting an island."""
    direction = -1 if tip else 1
    points = np.asarray(poly.exterior.coords)
    y, z = points.T
    a = max(direction * z + y / 0.58)
    b = max(direction * z - y / 0.58)
    apex = ((a - b) * 0.29, direction * (a + b) / 2)
    # Only add wedges over upward-facing edges. Leave the lower boundary intact.
    ring = sh.orient_polygons(poly).exterior.coords
    faces = [poly]
    for start, end in zip(ring, ring[1:]):
        if direction * (end[0] - start[0]) < 0:
            wedge = Polygon([start, end, apex])
            if wedge.area > 1e-7:
                faces.append(wedge)
    return Polygon(sh.union_all(faces).simplify(0.002).exterior)


def ribs(side, a, h, core):
    """Clip each solid sheet to the skin and clear only local intersections."""
    key = side + str(cuts[side].index(a) + 1)
    rows = []
    solids = []
    width = LIMITS[1] - LIMITS[0] + W
    stock = core ^ mf.Manifold.cube([width, 160, h]).translate(
        [LIMITS[0] - W / 2, -120, 0]
    )
    if side == "A":
        stock -= prism(Point(CX, CY).buffer(11.72, quad_segs=48), h)
    for x, slope in tracks(side, a, h):
        end = x + slope * h
        rib = (
            xz(
                Polygon(
                    [(x - W / 2, 0), (x + W / 2, 0), (end + W / 2, h), (end - W / 2, h)]
                )
            )
            ^ stock
        )
        if rib.is_empty():
            continue
        raw = rib.volume()
        holes = list(clearances(side, a, h, x, slope))
        outlines = []
        if holes:
            void = sh.union_all([p for _, p in holes]).simplify(0.002)
            for poly in sh.get_parts(void):
                if poly.area < 0.00001:
                    continue
                tip = abs(a + h - cuts[side][-1]) < 0.01
                roof = np.array(poly.exterior.coords)[:-1, 1]
                if tip:
                    roof = h - roof
                peaks = roof[(roof > np.roll(roof, 1)) & (roof > np.roll(roof, -1))]
                if len(peaks) > 1 and min(peaks) < h:
                    poly = single_peak(poly, tip)
                rib -= yz(poly, -10, 450)
                outlines.append(list(poly.exterior.coords))
        if (key == "B1" and abs(x - 207) < 0.1 and slope > 0) or (
            key == "A4" and abs(x - 100.68) < 0.1 and slope < 0
        ):
            face = rib.to_mesh()
            examples[key] = [
                "Example",
                face.vert_properties[:, :3].astype(float).round(4).tolist(),
                face.tri_verts.flatten().tolist(),
            ]
        solids.append(rib)
        rows.append(
            dict(
                x=x,
                rate=slope,
                opening=outlines,
                targets=sorted(set(k for k, _ in holes)),
                gross=raw,
                removed=raw - rib.volume(),
            )
        )
    report[key] = rows
    return mf.Manifold.batch_boolean(solids, mf.OpType.Add)


def main():
    """Build master solids, installed scene and reproducible comparison data."""
    B.mkdir(exist_ok=True, parents=True)
    D.mkdir(exist_ok=True, parents=True)
    assert (
        json.loads(Path("projects/vessel/rig/mast/analysis/fixtures/upwind-selection.json").read_text())[
            "signature"
        ]
        == M["snapshot"]
    )
    doc = dict(
        snapshot=M["snapshot"],
        runtime=M["construction"]["revision"],
        cuts=cuts,
        devices=devices,
        paths=paths,
        parts={},
        pitch=PITCH,
        step=STEP,
        sheets=report,
    )
    for path in paths.values():
        path["polyline_mm"] = float(
            np.linalg.norm(np.diff(path["points"], axis=0), axis=1).sum()
        )
    doc["sources"] = {
        str(p): sha256(p.read_bytes()).hexdigest()
        for p in (
            D.parent / "geometry.json",
            D.parent / "x/sections.json",
            Path("projects/vessel/rig/mast/analysis/mast_capture.py"),
            Path("projects/vessel/rig/mast/analysis/mast_cross.py"),
            Path("projects/vessel/rig/mast/analysis/mast_truss.py"),
        )
    }
    view = {}

    def export(key, m):
        file = B / (key + ".stl")
        m.export(file)
        assert trimesh.load_mesh(file).is_volume, key
        doc["parts"][key] = dict(
            bounds=m.bounds.tolist(),
            grams=m.volume * M["construction"]["values"]["petgDensity"] / 1e6,
            sha256=sha256(file.read_bytes()).hexdigest(),
        )

    for s, levels in cuts.items():
        for i in range(len(levels) - 1):
            key = f"{s}{i + 1}"
            print(key, flush=True)
            m, view[key], body = part(s, i, ribs)
            if key in examples:
                view[key].append(examples[key])
            export(key, m)
            if key in ("A3", "A4"):
                base = 42 if key == "A3" else 0
                sample = (
                    (
                        body
                        ^ mf.Manifold.cube([230, 140, 26]).translate([-1, -110, base])
                    )
                    .translate([0, 0, -base])
                    .to_mesh()
                )
                sm = trimesh.Trimesh(
                    sample.vert_properties[:, :3], sample.tri_verts, process=False
                )
                assert sm.is_volume
                export(key + "fit", sm)
    for tag in ("solid", "machine", "filament"):
        (B / (tag + ".json")).write_bytes(
            (B.parent / "capture" / (tag + ".json")).read_bytes()
        )
    (D / "design.json").write_text(json.dumps(doc, indent=2))
    (B / "view.json").write_text(json.dumps(view))


if __name__ == "__main__":
    main()
