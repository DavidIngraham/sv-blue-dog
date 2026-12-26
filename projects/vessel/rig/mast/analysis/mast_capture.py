"""M1-C. Swept sheet ribs and seam-loaded board seats. Model coordinates in mm."""

from pathlib import Path
import json
from hashlib import sha256
import numpy as np
import manifold3d as mf
import trimesh
from shapely.geometry import Polygon, LineString, Point, box
from .mast_truss import prism, profiles, M as reference, MM, CX, CY
from copy import deepcopy

M = deepcopy(reference)

D = Path("projects/vessel/rig/mast/cad/capture")
B = Path("build/analysis/mast/capture")
# Stations measured from the bottom of the PETG, before glass.
cuts = {
    "A": [0, 198.8, 397.6, 465.6, 632.8, 800, 967.4],
    "B": [0, 171.8, 287.8, 455.2, 622.4, 789.8, 909.8, 967.4],
}
# X limits of each continuously zigzagging pair, plus span per crossing.
bays = {"A": [(9, 68, 90), (105, 184, 120)], "B": [(231, 258, 42), (348, 404, 86)]}
# Side, seam index, component, board X limits, edge Y limits, installed Z limits.
devices = [
    ("A", 3, "N1", 75, 99, -35.6, -34, 445.94, 485.94),
    ("B", 1, "LTE", 277.5, 342.5, -40.8, -39.16, 156, 188),
    ("B", 2, "Flex", 269.5, 334.5, -42.125, -41.875, 279, 297),
    ("B", 5, "GNSS", 294, 326, -40.8, -39.16, 774, 806),
    ("B", 6, "Patch", 283, 317, -45, -39, 894, 926),
]
W = 0.84
origin = MM["glass"]
paths = M["paths"]
paths["GH_four_wire"]["points"] = [
    [92.5, -37, 438.5],
    [92.5, -37, 402],
    [94, -37.28, 397],
    [98, -38.015, 395.2],
    [184, -53.892, 395.2],
    [188, -54.63, 394],
    [190, -55, 390],
    [190, -55, -25],
]
for key, start, end in [
    ("GNSS_bus", [301, -40, 774], [262.5, -55, 728]),
    ("LTE_bus", [284, -40, 156], [265.9, -55, 112]),
]:
    paths[key]["points"] = [
        start,
        [start[0], -45, start[2] - 9],
        [start[0], -51, start[2] - 17],
        end,
        [*end[:2], -30],
    ]


def brick(a, b):
    """Box from low and high corners."""
    return mf.Manifold.cube(np.subtract(b, a)).translate(a)


def xz(poly):
    """Span a planar XZ pattern across the chord depth."""
    return prism(poly, 160).transform([[1, 0, 0, 0], [0, 0, -1, 30], [0, 1, 0, 0]])


def yz(poly, x, w):
    """Extrude a YZ pocket side profile by w mm along X."""
    return prism(poly, w).transform([[0, 0, 1, x], [1, 0, 0, 0], [0, 1, 0, 0]])


def centers(side, z):
    """Installed X at a station measured from the PETG root."""
    for l, r, step in bays[side]:
        t = 1 - abs((z / step) % 2 - 1)
        yield l + t * (r - l)
        yield r - t * (r - l)


def ribs(side, a, h, core):
    """Two diagonal solid sheets cross in each bay and reverse at its edges."""
    sections = []
    for l, r, step in bays[side]:
        levels = [a, *[z for z in range(step, 968, step) if a < z < a + h], a + h]
        for sign in [-1, 1]:
            trace = [
                ((l + r) / 2 + sign * (r - l) * (0.5 - abs((z / step) % 2 - 1)), z - a)
                for z in levels
            ]
            sections.append(
                xz(
                    Polygon(
                        [(x - W / 2, z) for x, z in trace]
                        + [(x + W / 2, z) for x, z in reversed(trace)]
                    )
                )
            )
    stock = mf.Manifold.batch_boolean(sections, mf.OpType.Add) ^ core
    if side == "A" and a == cuts["A"][1]:
        slot = LineString([(101, -38.57), (186, -54.262)]).buffer(2.35)
        stock -= prism(slot, 6).translate([0, 0, h - 5.4])
    return stock


def seat(edge, direction, front, back, depth, h, top, core):
    """A seam channel with 0.3 mm edge play and a supported axial stop."""
    # Work in local u, positive into board. Seat captures 0.78 mm of edge.
    f = front - 0.30
    b = back + 0.30
    outside = f - 1
    u0, u1 = -1.5, 0.78
    if top:
        stop = h - depth - 0.35
        # Sloping gusset starts at the inner skin and reaches the stop from below.
        wedge = Polygon(
            [
                (outside, stop - 1.6),
                (25, stop - 1.6 - (25 - outside) / 0.74),
                (25, h),
                (outside, h),
            ]
        )
        block = yz(wedge, u0, u1 - u0) ^ brick([u0, -100, 0], [u1, 30, h])
        block -= brick([-0.3, f, stop], [2, b, h + 1])
    else:
        stop = depth + 0.35
        block = brick([u0, outside, 0], [u1, 25, stop + 3.6])
        opening = Polygon([(-0.3, -1), (2, -1), (2, stop + 3.45), (-0.3, stop)])
        block -= xz(opening) ^ brick([-2, f, -1], [3, b, h + 1])
    if direction < 0:
        block = block.mirror([1, 0, 0])
    return block.translate([edge, 0, 0]) ^ core


def part(side, i, rib_builder=ribs):
    """Return an oriented plate mesh plus installed viewer groups."""
    a, t = cuts[side][i : i + 2]
    tip = i == len(cuts[side]) - 2
    h = round(t - a, 2)
    shape = Polygon(profiles[side]["outline"])
    core = prism(shape.buffer(-0.20, join_style="mitre"), h)
    shell = prism(shape.difference(shape.buffer(-0.4, join_style="mitre")), h)
    groups = [("Skin", shell), ("X sheets", rib_builder(side, a, h, core))]
    bore = Point(CX, CY).buffer(11.3, quad_segs=48)
    if side == "A":
        frame = Point(CX, CY).buffer(12.14, quad_segs=48)
        for x in (CX - 9, CX + 9):
            frame = frame.union(box(x - 0.42, -120, x + 0.42, 25))
        groups.append(("Sleeve", prism(frame.difference(bore), h) ^ core))
    if i == 0 or tip:
        plate = shape
        if not tip:
            for hole in (bore, Point(190, -55).buffer(3.5), Point(264, -55).buffer(4)):
                plate = plate.difference(hole)
        groups.append(
            ("Closure", prism(plate, 0.4).translate([0, 0, h - 0.4 if tip else 0]))
        )
    for s, j, label, left, right, f, b, z0, z1 in devices:
        if s != side or i not in [j - 1, j]:
            continue
        upper = i == j - 1
        seam = cuts[s][j] + origin
        depth = seam - z0 if upper else z1 - seam
        for edge, sign in [(left, 1), (right, -1)]:
            # The tip prints upside down with the end floor on the bed.
            clip = seat(edge, sign, f, b, depth, h, upper or tip, core)
            if tip:
                clip = clip.mirror([0, 0, 1]).translate([0, 0, h])
            groups.append((label + " seat", clip))
    body = mf.Manifold.batch_boolean([p for _, p in groups], mf.OpType.Add)
    assert len(body.decompose()) == 1, (side, i, len(body.decompose()))
    visual = []
    for name, p in groups:
        mesh = p.to_mesh()
        visual.append(
            [
                name,
                mesh.vert_properties[:, :3].astype(float).round(4).tolist(),
                mesh.tri_verts.flatten().tolist(),
            ]
        )
    if tip:
        body = body.mirror([1, 0, 0]).mirror([0, 0, 1]).translate([0, 0, h])

    raw = body.to_mesh()
    mesh = trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)
    assert mesh.is_volume
    assert sum(c.volume > 0 for c in mesh.split()) == 1
    verify(
        body
        if not tip
        else body.mirror([1, 0, 0]).mirror([0, 0, 1]).translate([0, 0, h]),
        side,
        i,
        a + origin,
        t + origin,
    )
    return mesh, visual, body


def verify(body, side, i, z0, z1):
    """Check axial insertion envelopes and the installed cable bundle."""
    world = body.translate([0, 0, z0])
    for s, j, label, left, right, front, back, lo, hi in devices:
        if side != s or i not in (j - 1, j):
            continue
        boxes = [([left, front, lo], [right, back, hi])]
        if label == "N1":
            boxes += [
                ([76, -39.84, lo], [98, -35.6, hi]),
                ([89.25, -39, 438.5], [95.75, -35, 445.5]),
            ]
        if label in ("LTE", "GNSS"):
            boxes.extend(p["bounds"] for p in M["parts"] if p["name"] == label + "_can")
        for low, high in boxes:
            a, b = np.array(low, float) - 0.13, np.array(high, float) + 0.13
            if i == j - 1:
                b[2] = max(b[2], z1 + 1)
            else:
                a[2] = min(a[2], z0 - 1)
            assert (world ^ brick(a, b)).is_empty(), (side, i, label, low)
    for name, path in paths.items():
        pts = path["points"]
        sphere = mf.Manifold.sphere(path["radius"] + 0.16, 16)
        for p, q in zip(pts, pts[1:]):
            if max(p[2], q[2]) < z0 - 3 or min(p[2], q[2]) > z1 + 3:
                continue
            if (p[0] < 227) != (side == "A"):
                continue
            envelope = mf.Manifold.batch_hull(
                [sphere.translate(p), sphere.translate(q)]
            )
            assert (world ^ envelope).is_empty(), (side, i, name, p, q)


def main():
    """Save P1S solid masters and the source data for assembly and slice review."""
    D.mkdir(exist_ok=True, parents=True)
    B.mkdir(exist_ok=True, parents=True)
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
        bays=bays,
        devices=devices,
        paths=paths,
        parts={},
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
            Path("projects/vessel/rig/mast/analysis/mast_truss.py"),
        )
    }
    view = {}
    for side, levels in cuts.items():
        for i in range(len(levels) - 1):
            key = f"{side}{i + 1}"
            print(key, flush=True)
            m, view[key], body = part(side, i)
            if key in ("A3", "A4"):
                base = 42 if key == "A3" else 0
                sample = (
                    (body ^ brick([71, -44, base], [103, 15, base + 26]))
                    .translate([0, 0, -base])
                    .to_mesh()
                )
                sm = trimesh.Trimesh(
                    sample.vert_properties[:, :3], sample.tri_verts, process=False
                )
                assert sm.is_volume and sm.body_count == 1
                file = B / (key + "fit.stl")
                sm.export(file)
                doc["parts"][key + "fit"] = dict(
                    bounds=sm.bounds.tolist(),
                    grams=sm.volume * 0.00127,
                    sha256=sha256(file.read_bytes()).hexdigest(),
                )
            file = B / (key + ".stl")
            m.export(file)
            doc["parts"][key] = dict(
                bounds=m.bounds.tolist(),
                grams=m.volume * 0.00127,
                sha256=sha256(file.read_bytes()).hexdigest(),
            )
    for tag in ["open", "machine", "filament"]:
        (B / (tag + ".json")).write_bytes(
            (B.parent / "sheet" / (tag + ".json")).read_bytes()
        )
    cfg = json.loads((B / "open.json").read_text())
    cfg.update(wall_loops="6")
    (B / "solid.json").write_text(json.dumps(cfg))
    (D / "design.json").write_text(json.dumps(doc, indent=2))
    (B / "view.json").write_text(json.dumps(view))


if __name__ == "__main__":
    main()
