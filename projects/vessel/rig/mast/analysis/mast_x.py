"""Make X-fold P1S masters from the same trial 105 section as M1-V. Units are mm."""

import json
from pathlib import Path
import numpy as np
import shapely
from shapely.geometry import Polygon, box, LineString, Point
import trimesh
from .mast_spiral import solid, B as base, D as straight

B = base.parent / "cross"
D = straight.parent / "x"


def cutter(rows, lower):
    """Closed sweep of a slot from one skin to its inner return."""
    v = []
    f = []
    for z, x, b, y1, y2, t in rows:
        l, r = (-120, y1) if lower else (y2, 25)
        k = len(v)
        v.extend(
            [(x - 0.01, l, z), (x + 0.01, l, z), (x + 0.01, r, z), (x - 0.01, r, z)]
        )
        if k:
            for i in range(4):
                a = k + i
                c = k + (i + 1) % 4
                f.extend([(a - 4, c - 4, c), (a - 4, c, a)])
    f.extend([(0, 2, 1), (0, 3, 2), (k, k + 1, k + 2), (k, k + 2, k + 3)])
    return trimesh.Trimesh(v, f)


def main():
    """Generate registered end pairs, repeated middle and one-period coupons."""
    B.mkdir(exist_ok=True, parents=True)
    D.mkdir(exist_ok=True, parents=True)
    for file in ("open", "end", "machine", "filament"):
        (B / (file + ".json")).write_bytes((base / (file + ".json")).read_bytes())
    m = json.loads((D.parent / "geometry.json").read_text())
    a = json.loads(Path("projects/vessel/rig/mast/analysis/fixtures/upwind-selection.json").read_text())
    assert a["signature"] == m["snapshot"]
    mm = m["mm"]
    u, hi, lo = np.array(a["option"]["profiles"][0]["shape"]).T * mm["chord"]
    outer = Polygon(list(zip(u, hi)) + list(zip(u[-2:0:-1], lo[-2:0:-1]))).buffer(
        -mm["glass"], join_style="mitre"
    )
    plan = json.loads((straight / "sections.json").read_text())
    wires = np.array(m["paths"]["GH_four_wire"]["points"])
    for side, groups, rails in [
        ("A", [[14, 30, 46, 62], [114, 130, 146, 162, 178]], [194.3, 220]),
        ("B", [[351, 367, 383, 399]], [241, 255]),
    ]:
        data = plan[side]
        shape = shapely.orient_polygons(
            outer.intersection(
                box(0, -120, 227, 25)
                if side == "A"
                else box(227, -120, mm["chord"], 25)
            )
        )
        tracks = [
            (x, (-1) ** i * 8.0) for group in groups for i, x in enumerate(group)
        ] + [(x, 0) for x in rails]

        def section(x):
            b, t = shape.intersection(LineString([(x, -120), (x, 25)])).bounds[1::2]
            mid, gap = (b + t) / 2, 0.77
            if 105 <= x <= 186.1:
                mid, gap = np.interp(x, wires[:, 0], wires[:, 1]), 7
            if x == 194.3:
                gap = 7
            if x == 255:
                gap = 24
            return [x, b, mid - gap / 2, mid + gap / 2, t]

        sweeps = []
        for x, amp in tracks:
            rows = []
            for j in range(49):
                phase = 1 - abs((j + 2) % 8 - 4) / 2
                rows.append([j / 48, *section(x + amp * phase)])
            sweeps.append(rows)
            for r, s in zip(rows, rows[1:]):
                for p, q in [(2, 3), (5, 4)]:
                    region = LineString(
                        [(r[1], r[q]), (s[1], s[q]), (s[1], s[p]), (r[1], r[p])]
                    ).convex_hull
                    for key, path in m["paths"].items():
                        assert (
                            region.distance(
                                LineString([pt[:2] for pt in path["points"]])
                            )
                            > path["radius"] + 0.41
                        ), key
                    for cx, cy, rad in [
                        (*mm["sparCenter"], 11.3),
                        (190, -55, 3.5),
                        (264, -55, 4),
                    ]:
                        assert region.distance(Point(cx, cy)) > rad + 0.41
        data.pop("slots")
        data.update(outline=list(shape.exterior.coords), sweeps=sweeps)
        for tag, h in [
            ("test", 32.2),
            ("full", data["height"]),
            ("cap", data["end_height"]),
        ]:
            cuts = []
            for rows in sweeps:
                arr = np.array(rows[:9] if tag == "test" else rows)
                arr[:, 0] *= h / arr[-1, 0]
                arr[0, 0] = -0.001
                arr[-1, 0] += 0.001
                cuts.extend([cutter(arr, True), cutter(arr, False)])
            part = trimesh.boolean.difference(
                [solid(shape, h), trimesh.util.concatenate(cuts)], engine="manifold"
            )
            assert part.is_volume and part.body_count == 1
            part.apply_translation(-part.bounds[0])
            part.export(B / f"{side}-{tag}.stl")
            if tag == "cap":
                part.apply_scale([-1, 1, 1])
                part.apply_translation([part.extents[0], 0, 0])
                assert part.is_volume
                part.export(B / f"{side}-tip.stl")
    (D / "sections.json").write_text(json.dumps(plan))


if __name__ == "__main__":
    import sys

    if "--check" in sys.argv:
        from .mast_spiral_check import check

        data = json.loads((D / "sections.json").read_text())
        results = {
            f"{side}-{job}": check(side, job, data[side], B, D, "M1X")
            for side in "AB"
            for job in ("test-open", "full-open", "cap-end", "tip-end")
        }
        (D / "slices.json").write_text(json.dumps(results, indent=2))
    else:
        main()
