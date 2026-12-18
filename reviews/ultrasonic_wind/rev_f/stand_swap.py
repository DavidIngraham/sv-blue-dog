"""Interchangeable inverted Portable Mini carrier, checked against roof beam 15.

All distances in mm. Case envelope from the Calypso Portable Mini manual,
sections 3.1 and 3.8, https://www.calypsoinstruments.com/web/content/68427 .
Actual socket depth, gap centre, screw and suspension strength remain unknown.
"""

from hashlib import sha256
from pathlib import Path
import json

import trimesh
from manifold3d import Manifold as M

from .stand_parts import DEST, OUT, DIAL, tube, wheel, box
from .stand_desk import roof_beam

SHIMS = (1, 2, 4, 8)


def wheel17():
    """Use 14's clocking and seat with a through bore for screw and driver."""
    p = wheel() ^ box(150, 150, DIAL)
    for sign in (-1, 1):
        p -= tube(3.5, 6, -1, 0, 16 * sign)
        p -= tube(3, 6, -1, 23.5 * sign, 0)
    return p - tube(22, 6, -1)


def stem18():
    """Print tripod seat down. Vertical pilots on the accessible upper flange."""
    p = tube(42, 3.2) + tube(27, 80)
    p += M.cylinder(8, 13.5, 21, circular_segments=96).translate((0, 0, 62))
    p += tube(42, 10, 70)
    p -= tube(7, 5, -1)
    p -= tube(22, 78, 3.2)
    for sign in (-1, 1):
        p -= tube(4, 10, 71, 0, sign * 16)
    return p


def shim(h):
    """A spacer between 17 and 18 changes drop while preserving tripod engagement."""
    p = tube(42, h) - tube(22, h + 2, -1)
    for sign in (-1, 1):
        p -= tube(3.5, h + 2, -1, 0, sign * 16)
    return p


def clear(a, b):
    """Fail for unintended solid interference, allowing coincident faces."""
    assert (a ^ b).volume() < 0.0001


def check():
    """Check yaw, all spacer combinations and the insertion envelope."""
    rail = roof_beam().translate((0, 0, 208))
    lid = box(208, 400, 4, 204) - tube(54, 6, 203)
    for angle in range(0, 360, 30):
        disc = wheel17().rotate((0, 0, angle)).translate((0, 0, 216))
        clear(rail, disc)
        for sign in (-1, 1):
            clear(disc, tube(3, 8, 211.2, 50 * sign))
    for total in range(16):
        seat = 216 - 80 - total
        stem = stem18().translate((0, 0, seat))
        pieces = [stem, wheel17().translate((0, 0, 216))]
        z = seat + 80
        for h in SHIMS:
            if h & total:
                pieces.append(shim(h).translate((0, 0, z)))
                z += h
        assert z == 216
        for i, p in enumerate(pieces):
            for other in pieces[i + 1 :]:
                clear(p, other)
            for sign in (-1, 1):
                clear(p, tube(3, total + 8, 211.2 - total, 0, 16 * sign))
            clear(p, tube(6.35, 3.2, seat))
            clear(p, tube(20, 100, seat + 3.2))
        # A cylinder enclosing the Mini, flange, screws and restrained sling
        # sweeps through the entire opening, independent of yaw.
        sweep = tube(50, 220, seat - 47)
        clear(sweep, lid)
        clear(sweep, rail)
        assert seat - 47 > 4 and seat - (32 - total) == 104


def main():
    """Export and independently reload bed-oriented solids and save fingerprints."""
    check()
    shapes = {"17-mini-wheel": wheel17(), "18-tripod": stem18()}
    shapes.update({f"19-shim-{h}": shim(h) for h in SHIMS})
    rpt = dict(
        source=sha256(Path(__file__).read_bytes()).hexdigest(),
        base=sha256((DEST / "desk.json").read_bytes()).hexdigest(),
        positions=12,
        shim_combinations=16,
        diameter_limit_mm=50,
        parts={},
    )
    for name, solid in shapes.items():
        m = solid.to_mesh()
        mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)
        mesh.apply_translation(-mesh.bounds[0])
        path = OUT / (name + ".stl")
        mesh.export(path)
        test = trimesh.load_mesh(path)
        assert test.is_volume and test.body_count == 1 and max(test.extents) < 131
        assert abs(test.volume - solid.volume()) < 0.001 * solid.volume()
        rpt["parts"][name] = dict(
            bounds=test.extents.round(3).tolist(),
            sha256=sha256(path.read_bytes()).hexdigest(),
        )
    (DEST / "swap.json").write_text(json.dumps(rpt, indent=2) + "\n")
    print("Checked Mini carrier and spacer stacks")


if __name__ == "__main__":
    main()
