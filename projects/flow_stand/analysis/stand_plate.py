"""Flat prints for the FlowStand restriction plate and inlet frame, in mm."""

from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from .stand_parts import DEST, OUT, box


def guides(z):
    """Two outer fences with a 3 mm lead-in. Nothing wraps under the desk or over the lid."""
    from .stand_parts import M

    a = box(190, 3, 9, z, 0, 106.5)
    a += M.hull_points(
        [
            (x, y, h + z)
            for x in (-95, 95)
            for h, w in ((9, 105), (12, 106.5))
            for y in (w, 108)
        ]
    )
    return a + a.mirror((0, 1, 0))


def inlet(grid=False):
    """Positive X points down. The integrated tile starts on the bed with the frame."""
    from .stand_desk import honeycomb

    bore = 198 if grid else 200
    ring = box(212, 216, 6, 0, -2) - box(bore, bore, 8, -1)
    ring += guides(6)
    if grid:
        tile, fraction = honeycomb()
        ring += tile
    carton = box(208, 208, 400, 6) - box(200, 200, 402, 5)
    for envelope in (carton, box(208, 208, 12, 6, -204), box(10, 250, 80, 0, 109)):
        assert (ring ^ envelope).volume() < 1e-5
    if not grid:
        assert (ring ^ box(200, 200, 60, -1)).volume() < 1e-5
    m = ring.to_mesh()
    mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)
    mesh.apply_translation(-mesh.bounds[0])
    path = OUT / ("22-grid.stl" if grid else "21-frame.stl")
    mesh.export(path)
    test = trimesh.load_mesh(path)
    assert test.is_volume and test.body_count == 1
    assert np.allclose(test.extents, [212, 216, 36 if grid else 18])
    for z in (0.1, 5.9, 6.1, 14.9, 17.9, 35.9) if grid else (0.1, 5.9, 6.1, 14.9, 17.9):
        loops = test.section([0, 0, 1], [0, 0, z]).discrete
        bounds = sorted([*p.min(0)[:2], *p.max(0)[:2]] for p in loops)
        inset = max(0, z - 15) * 0.5
        if grid:
            expected = 198**2 * (1 - fraction)
            if z < 6:
                expected += 212 * 216 - 198**2
            elif z < 18:
                expected += 380 * (3 - inset)
            assert abs(ring.slice(z).area() - expected) < 3
            if z >= 6 and z < 18:
                bounds = [b for b in bounds if b[1] < 5 or b[3] > 211]
            else:
                continue
        target = (
            [[0, 0, 212, 216], [8, 8, 208, 208]]
            if z < 6
            else [[13, 0, 203, 3 - inset], [13, 213 + inset, 203, 216]]
        )
        assert np.allclose(bounds, target)
    return dict(
        bounds=test.extents.tolist(),
        sha256=sha256(path.read_bytes()).hexdigest(),
        open_fraction=round(fraction * 198**2 / 200**2, 4) if grid else 1,
        tab_gap_mm=210,
        entry_mm=213,
        desk_clearance_mm=0,
    )


def main():
    """Export a side-guided flange and check the air paths on the reloaded STL."""
    name = "20-spreader"
    plate = box(208, 216, 1.2) + guides(1.2)
    rim = box(196, 196, 4, 1.2) - box(192, 192, 6, 0)
    plate += rim + box(194, 2, 4, 1.2) + box(2, 194, 4, 1.2)
    centres = [(x, y) for x in (-50, 50) for y in (-50, 50)]
    for x, y in centres:
        plate -= box(40, 40, 8, -1, x, y)
    # The lip seats in the existing spacer. The free flange rests on its end.
    spacer = box(208, 208, 94, 1.2) - box(200, 200, 96, 0)
    # Check the rim, guides and two layers of nominal seam allowance.
    assert (plate ^ (box(209, 209, 94, 1.2) - box(199, 199, 96, 0))).volume() < 1e-5
    assert (plate ^ spacer).volume() < 1e-5
    m = plate.to_mesh()
    mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)
    path = OUT / (name + ".stl")
    mesh.apply_translation(-mesh.bounds[0])
    mesh.export(path)
    test = trimesh.load_mesh(path)
    assert test.is_volume and test.body_count == 1 and test.euler_number == -6
    assert np.allclose(test.extents, [208, 216, 13.2])
    for z in (0.1, 0.6, 1.1):
        section = test.section([0, 0, 1], [0, 0, z])
        loops = section.discrete
        assert len(loops) == 5
        for x, y in centres:
            bounds = [[x + 84, y + 88], [x + 124, y + 128]]
            assert (
                sum(np.allclose([p.min(0)[:2], p.max(0)[:2]], bounds) for p in loops)
                == 1
            )
    assert abs(plate.slice(0.6).area() - (208 * 216 - 4 * 40**2)) < 1e-5
    report = dict(
        source=sha256(Path(__file__).read_bytes()).hexdigest(),
        tile_source=sha256(
            Path(__file__).with_name("stand_desk.py").read_bytes()
        ).hexdigest(),
        base=sha256((DEST / "geometry.json").read_bytes()).hexdigest(),
        openings_mm=40,
        spacer_mm=94,
        lane_exit_frame_mm=6,
        centres_mm=centres,
        open_fraction=4 * 40**2 / 200**2,
        parts={
            "21-frame": inlet(),
            "22-grid": inlet(True),
            name: dict(
                bounds=test.extents.round(3).tolist(),
                sha256=sha256(path.read_bytes()).hexdigest(),
            ),
        },
    )
    (DEST / "plate.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
