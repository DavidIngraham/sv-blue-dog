"""Build spiral-mode masters for the M1-V trial, in mm, from the M1 envelope."""

import json
from pathlib import Path
import numpy as np
from shapely.geometry import Point, Polygon, box, LineString
import shapely
import trimesh

B = Path("build/analysis/mast/spiral")
D = Path("projects/vessel/rig/mast/cad/spiral")
BBL = Path("C:/Program Files/Bambu Studio/resources/profiles/BBL")


def profile(kind, name):
    """Flatten local Bambu Studio profile inheritance."""
    cfg = json.loads((BBL / kind / (name + ".json")).read_text(encoding="utf8"))
    base = profile(kind, cfg.pop("inherits")) if "inherits" in cfg else {}
    return base | cfg


def solid(poly, height):
    """Triangulate the solid mandrel. The slicer generates the actual walls."""
    ring = list(poly.exterior.coords)[:-1]
    faces = []
    for t in shapely.constrained_delaunay_triangles(poly).geoms:
        ids = [
            ring.index(pt)
            for pt in list(shapely.orient_polygons(t).exterior.coords)[:-1]
        ]
        faces.extend([ids[::-1], [i + len(ring) for i in ids]])
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        faces.extend([[i, j, j + len(ring)], [i, j + len(ring), i + len(ring)]])
    m = trimesh.Trimesh([[x, y, z] for z in (0, height) for x, y in ring], faces)
    assert m.is_volume
    return m


def main():
    """Reserve M1 wiring corridors and generate one spiral contour per plate."""
    B.mkdir(exist_ok=True, parents=True)
    D.mkdir(exist_ok=True, parents=True)
    m = json.loads((D.parent / "geometry.json").read_text())
    a = json.loads(Path("projects/vessel/rig/mast/analysis/fixtures/upwind-selection.json").read_text())
    assert a["signature"] == m["snapshot"]
    mm = m["mm"]
    u, hi, lo = np.array(a["option"]["profiles"][0]["shape"]).T * mm["chord"]
    outer = Polygon(list(zip(u, hi)) + list(zip(u[-2:0:-1], lo[-2:0:-1]))).buffer(
        -mm["glass"], join_style="mitre"
    )
    split = 227
    paths = m["paths"]
    h = round((mm["span"] - 2 * mm["glass"]) / 5 / 0.2) * 0.2
    assert abs(5 * h - (mm["span"] - 2 * mm["glass"])) < 0.5
    for kind, name in [
        ("machine", "Bambu Lab P1S 0.4 nozzle"),
        ("filament", "Generic PETG"),
        ("process", "0.20mm Standard @BBL X1C"),
    ]:
        cfg = profile(kind, name)
        if kind == "machine":
            cfg.update(nozzle_volume_type=["Standard"])
        if kind == "process":
            cfg.update(
                curr_bed_type="Textured PEI Plate",
                spiral_mode="1",
                wall_loops="1",
                sparse_infill_density="0%",
                top_shell_layers="0",
                bottom_shell_layers="0",
                bottom_shell_thickness="0",
                enable_support="0",
                line_width="0.4",
                outer_wall_line_width="0.4",
                initial_layer_line_width="0.4",
                brim_width="5",
                brim_type="outer_only",
                slice_closing_radius="0",
                resolution="0.005",
                elefant_foot_compensation="0",
                outer_wall_speed="45",
            )
            for tag, layers in [("end", "2"), ("open", "0")]:
                (B / (tag + ".json")).write_text(
                    json.dumps(cfg | {"bottom_shell_layers": layers})
                )
        else:
            (B / (kind + ".json")).write_text(json.dumps(cfg))
    plan = {}
    for side, x0, x1, xs in [
        ("A", 0, split, [16, 34, 52, 68, 106, 126, 146, 166, 183, 194.3, 220]),
        ("B", split, mm["chord"], [241, 255, 348, 364, 380, 396]),
    ]:
        shape = outer.intersection(box(x0, -120, x1, 25))
        slots = []
        for x in xs:
            bottom, top = shape.intersection(LineString([(x, -120), (x, 25)])).bounds[
                1::2
            ]
            mid = (bottom + top) / 2
            gap = 0.77
            if 106 <= x <= 183:
                points = np.array(paths["GH_four_wire"]["points"])
                mid = np.interp(x, points[:, 0], points[:, 1])
                gap = 7
            if x == 194.3:
                gap = 7
            if x == 255:
                gap = 24
            for l, r in [(-120, mid - gap / 2), (mid + gap / 2, 25)]:
                shape = shape.difference(box(x - 0.01, l, x + 0.01, r))
            slots.append([x, bottom, mid - gap / 2, mid + gap / 2, top])
        shape = shapely.orient_polygons(shape)
        assert shape.is_valid and not shape.interiors
        assert shape.buffer(-0.2).geom_type == "Polygon"
        for name, path in paths.items():
            axis = LineString([pt[:2] for pt in path["points"]])
            if x0 < axis.centroid.x < x1:
                assert shape.buffer(-0.4).contains(axis.buffer(path["radius"])), name
        for x, y, radius in [(*mm["sparCenter"], 11.3), (190, -55, 3.5), (264, -55, 4)]:
            if x0 < x < x1:
                assert shape.boundary.distance(Point(x, y)) > radius + 0.4
        mesh = solid(shape, h)
        mesh.apply_translation([-mesh.bounds[0][0], -mesh.bounds[0][1], 0])
        for tag, height in [
            ("full", h),
            ("cap", h + 0.2),
            ("test", 12),
            ("tip", h + 0.2),
        ]:
            trial = mesh.copy()
            trial.apply_scale([1, 1, height / h])
            if tag == "tip":
                trial.apply_scale([-1, 1, 1])
                trial.apply_translation([mesh.extents[0], 0, 0])
                assert trial.is_volume
            trial.export(B / f"{side}-{tag}.stl")
        plan[side] = dict(
            slots=slots,
            outline=list(shape.exterior.coords),
            bounds=shape.bounds,
            height=h,
            end_height=h + 0.2,
        )
    (D / "sections.json").write_text(json.dumps(plan, indent=2))


if __name__ == "__main__":
    main()
