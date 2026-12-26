"""Generate the removable PETG desk supports and single-piece inlet tile in mm."""

import json
import math
from hashlib import sha256
from pathlib import Path

import trimesh
from manifold3d import CrossSection, Manifold as M
from .stand_parts import DEST, OUT, box, tube, join, guard, sleeve, bridge, bar, wheel


def _beam(x1, y1, x2, y2, w, d):
    return (
        box(math.hypot(x2 - x1, y2 - y1), w, d)
        .rotate((0, 0, math.degrees(math.atan2(y2 - y1, x2 - x1))))
        .translate(((x1 + x2) / 2, (y1 + y2) / 2, 0))
    )


def trestle():
    """Print flat on the elevation. A 24 deep crossbar supports a card seam."""
    pieces = [box(188, 3, 24, 0, 0, 38.5)]
    for sign in (-1, 1):
        pieces.extend(
            [
                box(30, 3, 24, 0, sign * 79, 1.5),
                box(3, 38, 24, 0, sign * 91, 20),
                _beam(79 * sign, 2, 45 * sign, 38, 3, 24),
                _beam(91 * sign, 22, 79 * sign, 2, 3, 24),
            ]
        )
    return join(pieces)


def station():
    """Underfloor pedestal with 02's insert pattern and an open lead path."""
    # Print upside down, insert mouths on the bed.
    top = bar()
    for k in (-1, 1):
        top += box(24, 20, 36, 8, k * 49)
        top -= tube(4, 46, -1, k * 50)
    return top


def cheek(sign, drop=0):
    """Print on the outer face, X downstream, Y up, Z inwards. Mirror for opposite side."""
    # Fillet the truss in XY before adding the deeper toe and bolt lands.
    truss = join(
        [
            box(158, 8, 1, 0, 17, 4),
            box(12, 232 - drop, 1, 0, 6, 123 - drop / 2),
            _beam(6, 221 - drop, 50, 7, 11, 1),
            _beam(6, 137 - drop, -53, 7, 11, 1),
            _beam(6, 55 - drop / 2, 36, 84 - drop / 2, 8, 1),
        ]
    )
    outline = truss.slice(0.5)
    smooth = outline.offset(5, circular_segments=40).offset(-5, circular_segments=40)
    obj = smooth.simplify(0.015).extrude(15) + box(158, 8, 40, 0, 17, 4)
    if drop:
        # Clear the bottom edge of the motor flange above the upstream toe.
        obj -= box(63, 10, 26, 15, -31.5, 4)
    # Print depth grows toward the cassette. Taper the projecting bosses
    # from a wide footprint to the 16 mm backing block, with no shelves.
    for y in (57 - drop, 231 - drop):
        low = max(9, y - 32)
        high = min(239 - drop, y + 32)
        root = box(12, high - low, 1, 14, 6, (high + low) / 2)
        land = box(12, 16, 1, 39, 6, y)
        obj += (root + land).hull()
        # Round lower half plus two 45 degree roof faces. Axis along flow.
        bore = tube(3.8, 14).rotate((0, 90, 0))
        roof = (
            box(14, 1.9 * math.sqrt(2), 1.9 * math.sqrt(2), -1.9 / math.sqrt(2))
            .rotate((45, 0, 0))
            .translate((7, 0, 0))
        )
        obj -= (bore + roof).translate((-1, y, 31))
    return obj if sign == 1 else obj.mirror((1, 0, 0))


def backing():
    """Print the M3 insert axis vertically, mouth on the exposed top face."""
    return box(16, 16, 8) - tube(4, 10, -1)


def honeycomb():
    """One 198 square tile with a continuous rim and open axial hexagons."""
    pitch = 16
    openings = []
    for i in range(-9, 10):
        for j in range(-8, 9):
            x = i * pitch * math.sqrt(3) / 2
            y = (j + 0.5 * (i % 2)) * pitch
            if abs(x) > 99 or abs(y) > 99:
                continue
            openings.append(
                CrossSection.circle((pitch - 0.55) / math.sqrt(3), 6).translate((x, y))
            )
    outside = CrossSection.square((198, 198), True)
    inner = CrossSection.square((195, 195), True)
    voids = CrossSection.compose(openings) ^ inner
    section = outside - voids
    return section.extrude(36), round(voids.area() / 198**2, 4)


def roof_wheel():
    """Extend 03 by the roof and rail thickness. Clamp only the 10 mm ferrule."""
    disc = wheel() ^ box(140, 140, 60)
    top = disc + tube(16, 27.2, 60)
    top -= tube(8, 90, -1)
    top -= tube(10.2, 11, 78.2)
    # Four fingers. Keep the first part of each slit above the socket floor.
    for angle in (0, 90):
        top -= box(22, 1.2, 13, 75).rotate((0, 0, angle))
    # Two holes for a slack backup sling around the closed housing.
    for x in (-21, 21):
        top -= tube(3, 6, -1, x)
    return top


def roof_beam():
    """Span the 208 mm box. A continuous annular bearing surrounds the opening."""
    beam = (box(208, 32, 8) + tube(68, 8)) - tube(52, 10, -1)
    for x in (-50, 50):
        beam -= tube(4, 10, -1, x)
    return beam


def check_roof():
    """Check 4 mm roof/floor, 200 mm clear lane, 29 mm gap and twelve yaw positions."""
    roof = box(208, 400, 4, 204) - tube(54, 6, 203)
    beam = roof_beam().translate((0, 0, 208))
    # At zero yaw the post points down. The mounting face of the disc is 216 high.
    for angle in range(0, 360, 30):
        post = roof_wheel().rotate((180, 0, angle)).translate((0, 0, 219.2))
        for piece in (beam, roof, tube(10, 10, 131), tube(8, 90, 131)):
            assert (post ^ piece).volume() < 0.0001
        for x in (-50, 50):
            assert (post ^ tube(3, 8, 211.2, x)).volume() < 0.0001
    assert abs(216 - 75 - 51.5 + 14.5 - 104) < 1e-6


def main():
    """Export print-oriented parts and check the installed clearances against the cassette."""
    tile, open_fraction = honeycomb()
    parts = {
        "09-trestle": trestle(),
        "10-station": station(),
        "11-near": cheek(-1),
        "11-far": cheek(1),
        "12-honeycomb": tile,
        "13-backing": backing(),
        "14-roof-wheel": roof_wheel(),
        "15-roof-beam": roof_beam(),
        "16-near": cheek(-1, 40),
        "16-far": cheek(1, 40),
    }
    report = dict(
        source=sha256(Path(__file__).read_bytes()).hexdigest(),
        base=sha256((DEST / "geometry.json").read_bytes()).hexdigest(),
        open_fraction=open_fraction,
        parts={},
    )
    for key, p in parts.items():
        mesh = p.to_mesh()
        m = trimesh.Trimesh(
            vertices=mesh.vert_properties[:, :3], faces=mesh.tri_verts, process=False
        )
        m.apply_translation(-m.bounds[0])
        path = OUT / (key + ".stl")
        m.export(path)
        test = trimesh.load_mesh(path)
        assert test.is_volume and test.body_count == 1 and max(test.extents) <= 240
        assert abs(test.volume - p.volume()) < 0.01 * p.volume()
        report["parts"][key] = dict(
            bounds=test.extents.round(3).tolist(),
            sha256=sha256(path.read_bytes()).hexdigest(),
        )

    # World X=0 at the downstream bridge face. The cheek web starts at 103 from centre.
    def clear(a, b):
        assert (a ^ b).volume() < 0.0001

    check_roof()
    for drop in (0, 40):
        check_brackets(drop)
    installed = station().rotate((180, 0, 0)).translate((0, 0, 44))
    clear(installed, wheel().translate((0, 0, 44)))
    clear(installed, tube(8, 44))
    for x in (-50, 50):
        clear(installed, tube(3, 8, 39.2, x))
    report["checks"] = dict(
        fan_variants=3,
        axis_height_mm=144,
        roof_axis_mm=104,
        roof_index_positions=12,
        clamp_flat_mm=[30, 30],
        tile_depth_mm=36,
    )
    (DEST / "desk.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


def check_brackets(drop):
    """Exercise both hands at original or flat-floor axis height in desk coordinates."""

    def clear(a, b):
        assert (a ^ b).volume() < 0.0001

    def along(p, x):
        return p.rotate((0, 90, 0)).translate((x, 0, 144 - drop))

    for k in (-1, 1):
        c = (
            cheek(-1, drop).rotate((90, 0, 180)).translate((0, -118, 0))
            if k == 1
            else cheek(1, drop).rotate((90, 0, 0)).translate((0, 118, 0))
        )
        for part, x in [
            (guard(), -88.8),
            (sleeve(80, 45), -84.4),
            (sleeve(36, 0), 0),
            (guard(), 36),
            (tube(152.4, 20), -44.4),
        ]:
            clear(c, along(part, x))
        for dx, dy in [(16, 16), (16, 19), (19, 19)]:
            mid = along(bridge(dx, dy), -4.4)
            clear(c, mid)
            for y in (57 - drop, 231 - drop):
                screw = tube(3, 25).rotate((0, 90, 0)).translate((-4.4, -87 * k, y))
                boss = tube(8, 12).rotate((0, 90, 0)).translate((0, -87 * k, y))
                assert (c ^ boss).volume() > 415
                pad = backing().rotate((0, 90, 0)).translate((12, -87 * k, y))
                clear(c, pad)
                clear(pad, screw)
                clear(pad, along(sleeve(36, 0), 0))
                driver = tube(6, 100).rotate((0, 90, 0)).translate((-104.4, -87 * k, y))
                for p in (c, along(guard(), -88.8), along(sleeve(80, 45), -84.4)):
                    clear(p, driver)
                clear(c, screw)
                clear(mid, screw)
        clamp = box(30, 30, 65, 8, 77, -98 * k)
        clear(c, clamp)
        assert (c ^ box(30, 30, 8, 0, 77, -98 * k)).volume() > 7199


if __name__ == "__main__":
    main()
