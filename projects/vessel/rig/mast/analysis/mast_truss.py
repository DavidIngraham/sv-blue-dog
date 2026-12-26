"""PETG wings with integral X trusses (M1-T) or solid sheet ribs (M1-S). All lengths in mm."""

import json
import sys
from pathlib import Path
from hashlib import sha256
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, LineString, Point, box
import manifold3d as mf
import trimesh

SHEET = "--sheet" in sys.argv
VARIANT = "sheet" if SHEET else "truss"
LAYOUT = "medium" if SHEET else "close"
D = Path("projects/vessel/rig/mast/cad") / VARIANT
B = Path("build/analysis/mast") / VARIANT
M = json.loads((D.parent / "geometry.json").read_text())
MM = M["mm"]
CX, CY = MM["sparCenter"]
R = 11.3
W = 0.84 if SHEET else 0.44
H = 193.4
LAYOUTS = {
    "sparse": [[44, 104, 158], [254, 302, 357]],
    "medium": [[35, 68, 113, 156], [254, 302, 348, 381]],
    "close": [[31, 68, 108, 148, 184], [254, 286, 317, 348, 382]],
}


def prism(poly, h):
    """Extrude a perforated polygon, preserving hole winding."""
    p = sh.orient_polygons(poly)
    return mf.CrossSection(
        [np.array(r.coords)[:-1] for r in [p.exterior, *p.interiors]]
    ).extrude(h)


def truss(lo, hi, h, foot):
    """Build a YZ web. Every leg rises from the bed or a continuous edge."""
    depth = hi - lo
    n = max(1, int(H * 0.65 / depth))
    pitch = H / n
    ribs = [box(lo, 0, lo + 2, h), box(hi - 2, 0, hi, h)]
    if foot:
        ribs.append(box(lo, 0, hi, 0.4))
    for i in range(n):
        z = i * pitch
        if z >= h:
            break
        for a, b in [(lo, hi), (hi, lo)]:
            ribs.append(
                LineString([(a, z), (b, z + pitch)]).buffer(1.1, cap_style="square")
            )
    return sh.union_all(ribs).intersection(box(lo, 0, hi, h)).simplify(0.001)


def intervals(x, lo, hi):
    """Leave insertion paths for wiring and both auxiliary board envelopes."""
    if 100 < x < 190:
        pts = np.array(M["paths"]["GH_four_wire"]["points"])
        y = np.interp(x, pts[:, 0], pts[:, 1])
        return [(lo, y - 4), (y + 4, hi)]
    if 268 < x < 345:
        return [(lo, -52), (-36, hi)]
    return [(lo, hi)]


def build(side, xs, h, skin, kind, components=None):
    """Assemble connected solids and check full-height equipment keep-outs."""
    shape = Polygon(profiles[side]["outline"])
    shell = shape.difference(shape.buffer(-skin, join_style="mitre"))
    bore = Point(CX, CY).buffer(R, quad_segs=48)
    frame = None
    ties = []
    if side == "A":
        center = Point(CX, CY)
        frame = center.buffer(R + 0.84, quad_segs=48)
        for x in (CX - 9, CX + 9):
            frame = frame.union(box(x - 0.42, -120, x + 0.42, 25))
            ties.append(x)
        frame = frame.intersection(shape.buffer(-skin * 0.5)).difference(bore)
    holes = [bore, Point(190, -55).buffer(3.5), Point(264, -55).buffer(4)]
    keep = [
        LineString([p[:2] for p in v["points"]]).buffer(v["radius"])
        for v in M["paths"].values()
    ]
    keep.extend(
        box(*p["bounds"][0][:2], *p["bounds"][1][:2])
        for p in M["parts"]
        if p["group"] in ("N1", "Aux")
    )
    parts = [prism(shell, h)]
    if frame is not None:
        parts.append(prism(frame, h))
    footprint = [shell] + ([frame] if frame is not None else [])
    widths = []
    for x in xs:
        l = LineString([(x, -120), (x, 25)])
        low, high = shape.intersection(l).bounds[1::2]
        for lo, hi in intervals(x, low + 0.21, high - 0.21):
            if SHEET:
                # Clip to the curved perimeter so the broad roots stay within the skin.
                bottom = -120 if lo < low + 1 else lo
                top = 25 if hi > high - 1 else hi
                rib = box(x - W / 2, bottom, x + W / 2, top).intersection(
                    shape.buffer(-skin / 2, join_style="mitre")
                )
                assert rib.geom_type == "Polygon" and rib.intersection(shell).area > 0
                parts.append(prism(rib, h))
                footprint.append(rib)
                widths.append([x, lo, hi])
                continue
            p = truss(lo, hi, h, kind in ("test", "full"))
            assert p.geom_type == "Polygon" and p.is_valid
            w = prism(p, W).transform(
                [[0, 0, 1, x - W / 2], [1, 0, 0, 0], [0, 1, 0, 0]]
            )
            parts.append(w)
            footprint.append(box(x - W / 2, lo, x + W / 2, hi))
            widths.append([x, lo, hi])
    stock = sh.union_all(footprint)
    assert stock.geom_type == "Polygon"  # All foot strips meet the shell at bed level.
    assert all(stock.disjoint(k) for k in keep)
    if kind in ("cap", "tip"):
        plate = shape
        if kind == "cap":
            for hole in holes:
                plate = plate.difference(hole)
        parts.append(prism(plate, 0.4))
    if components is not None:
        for k, part in enumerate(parts):
            end = k == len(parts) - 1 and kind in ("cap", "tip")
            name = (
                "Skin"
                if k == 0
                else "Closure"
                if end
                else "Sleeve"
                if side == "A" and k == 1
                else "Sheet"
                if SHEET
                else "Truss"
            )
            if kind == "tip":
                part = part.mirror([0, 0, 1]).translate([0, 0, h])
            raw = part.to_mesh()
            components.append(
                [
                    name,
                    raw.vert_properties[:, :3].astype(float).round(4).tolist(),
                    raw.tri_verts.flatten().tolist(),
                ]
            )
    body = mf.Manifold.batch_boolean(parts, mf.OpType.Add)
    if kind == "tip":
        body = body.mirror([1, 0, 0])
    raw = body.to_mesh()
    mesh = trimesh.Trimesh(raw.vert_properties[:, :3], raw.tri_verts, process=False)
    assert mesh.is_volume and mesh.body_count == 1
    xx = sorted([shape.bounds[0], *xs, *ties, shape.bounds[2]])
    # Measure curved unsupported lengths along both faces between web stations.
    segments = []
    for x1, x2 in zip(xx, xx[1:]):
        for seg in sh.get_parts(
            shape.exterior.intersection(box(x1 + 0.00001, -120, x2 - 0.00001, 25))
        ):
            if seg.bounds[2] - seg.bounds[0] > 0.01:
                segments.append(seg.length)
    return mesh, dict(
        max_arc=max(segments),
        grams=mesh.volume * M["construction"]["values"]["petgDensity"] / 1e6,
        max_bay_x=max(np.diff(xx)),
        webs=widths,
        skin=skin,
    )


def main():
    """Compare printed material and bay size, then export one trial configuration."""
    B.mkdir(exist_ok=True, parents=True)
    D.mkdir(exist_ok=True, parents=True)
    assert (
        M["snapshot"]
        == json.loads(Path("projects/vessel/rig/mast/analysis/fixtures/upwind-selection.json").read_text())[
            "signature"
        ]
    )
    assert abs(5 * H + 0.4 + 2 * MM["glass"] - MM["span"]) < 0.1
    plan = {}
    for layout, xs in LAYOUTS.items():
        for skin in [0.4, 0.8]:
            rows = [
                build(side, positions, H, skin, "full")[1]
                for side, positions in zip("AB", xs)
            ]
            plan[layout + str(skin)] = [
                sum(r["grams"] for r in rows),
                max(r["max_bay_x"] for r in rows),
                max(r["max_arc"] for r in rows),
            ]
    print(plan)
    out = dict(
        screen_units=[
            "grams per middle pair",
            "maximum chord gap mm",
            "maximum surface bay mm",
        ],
        sources={
            str(p): sha256(p.read_bytes()).hexdigest()
            for p in [
                D.parent / "geometry.json",
                D.parent / "x/sections.json",
                Path(__file__).relative_to(Path.cwd()),
            ]
        },
        snapshot=M["snapshot"],
        runtime=M["construction"]["revision"],
        screen=plan,
        layout=LAYOUT,
        web_mm=W,
        parts={},
    )
    for side, xs in zip("AB", LAYOUTS[LAYOUT]):
        for tag, h in [("test", 50), ("full", H), ("cap", H + 0.2), ("tip", H + 0.2)]:
            mesh, row = build(side, xs, h, 0.4, tag)
            file = B / f"{side}-{tag}.stl"
            mesh.export(file)
            row.update(
                bounds=mesh.bounds.tolist(),
                sha256=sha256(file.read_bytes()).hexdigest(),
            )
            out["parts"][file.stem] = row
    (D / "design.json").write_text(json.dumps(out, indent=2))
    for tag in ("machine", "filament", "open", "end"):
        cfg = json.loads((B.parent / "cross" / (tag + ".json")).read_text())
        if tag in ("open", "end"):
            cfg.update(
                spiral_mode="0",
                wall_generator="arachne",
                wall_loops="2",
                top_shell_layers="2",
                bottom_shell_layers="2",
                inner_wall_speed=["45", "45"],
                outer_wall_speed="40",
                sparse_infill_density="0%",
                enable_support="0",
                inner_wall_line_width="0.42",
                seam_position="aligned",
                brim_width="5",
                brim_type="outer_only",
            )
        (B / (tag + ".json")).write_text(json.dumps(cfg))


profiles = json.loads((D.parent / "x/sections.json").read_text())
if __name__ == "__main__":
    main()
