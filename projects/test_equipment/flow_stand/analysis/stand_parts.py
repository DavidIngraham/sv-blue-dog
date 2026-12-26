"""Generate the FlowStand trial parts in mm and verify assembled solid clearances.

Run from repository root. The 200 mm square cassette has its inlet at Z=0.
The yaw disc sits on the floor, with its bottom at Z=0.
The two systems share no assembly datum. No strength or thermal claim.
"""

from pathlib import Path
import hashlib, json, math
from importlib.metadata import version

from manifold3d import Manifold as M, OpType
import trimesh

ROOT = Path(__file__).resolve().parents[4]
DEST = ROOT / "projects/test_equipment/flow_stand/cad"
OUT = DEST / "parts"
T = 4.4
BORE = 174
DIAL = 3.2
WHEEL = 130
INSERT = 4.0
FRONT = 80
BACK = 36


def tube(d, h, z=0, x=0, y=0):
    """Vertical solid cylinder, bottom at z."""
    return M.cylinder(h, d / 2, circular_segments=128 if d >= 40 else 48).translate(
        (x, y, z)
    )


def box(w, d, h, z=0, x=0, y=0):
    """Centred rectangular footprint with lower face z."""
    return M.cube([w, d, h]).translate((x - w / 2, y - d / 2, z))


def join(parts):
    """Union solid pieces sharing a print."""
    return M.batch_boolean(parts, OpType.Add)


def circle(r, n, phase=0):
    """Yield evenly spaced XY centres, starting at phase degrees."""
    for j in range(n):
        a = math.radians(phase + 360 * j / n)
        yield r * math.cos(a), r * math.sin(a)


def sleeve(h, phase):
    """Through pilots avoid a bridge inside each opposed insert column."""
    wall = tube(177.2, h) - tube(BORE, h + 2, -1)
    # Use short radial webs so each insert boss retains full wall.
    pieces = [wall]
    for j, (x, y) in enumerate(circle(95, 4, phase)):
        boss = tube(10, h, 0, x, y)
        web = box(7, 8, h, 0, 91.3).rotate((0, 0, phase + j * 90))
        pieces.extend([boss, web])
    part = join(pieces)
    for x, y in circle(95, 4, phase):
        part -= tube(INSERT, h + 2, -1, x, y)
    return part


def plate():
    """200 square flange with two sets of circular bolt holes."""
    solid = box(200, 200, T) - tube(BORE, T + 2, -1)
    for x, y in circle(95, 8):
        solid -= tube(3.5, T + 2, -1, x, y)
    return solid


def guard():
    """Two orthogonal 1.6 mm rib families. Print flat, no bridging."""
    ribs = []
    for k in range(-9, 10):
        ribs.extend([box(176, 1.6, 3.2, 0, 0, k * 9), box(1.6, 176, 3.2, 0, k * 9)])
    return (plate() ^ tube(200, T)) + (join(ribs) ^ tube(176, T))


def bridge(dx, dy):
    """Bolt pattern dimensions are centre spacings along board X,Y."""
    # Round the inside corners of each spoke window in the bed plane.
    cross = join([box(180, 16, T).rotate((0, 0, 45 + 90 * i)) for i in range(2)])
    voids = (tube(BORE, T) - cross - tube(42, T)).slice(1)
    windows = voids.offset(-5, circular_segments=48).offset(5, circular_segments=48)
    p = box(200, 200, T) - windows.simplify(0.015).extrude(T + 2).translate((0, 0, -1))
    for x, y in circle(95, 8):
        p -= tube(3.5, T + 2, -1, x, y)
    for x in [-dx / 2, dx / 2]:
        for y in [-dy / 2, dy / 2]:
            p -= tube(3.4, T + 2, -1, x, y)
    for x in (-87, 87):
        for y in (-87, 87):
            p -= tube(3.5, T + 2, -1, x, y)
    return p - tube(10, T + 2, -1)


def wheel():
    """Common hollow post with a 9 mm socket for the adjustable W1 ferrule."""
    disc = tube(WHEEL, DIAL)
    for x, y in circle(50, 12):
        disc -= tube(3.4, DIAL + 2, -1, x, y)
    # Planar notch marks the zero hole on positive Y.
    disc -= box(3, 8, 6, -1, 0, 64)
    p = disc + tube(16, 72 + DIAL)
    p += M.cylinder(9, 17, 8, circular_segments=96).translate((0, 0, DIAL))
    return p - tube(8, 80, -1) - tube(10.3, 10, DIAL + 63)


def saddle():
    """Calypso pedestal prints with its flat sensor landing on the bed."""
    p = tube(43, 4.4) + tube(23, 18.4)
    return p - tube(16.4, 15, 4.4) - tube(7, 20, -1)


def bar():
    """Tape the bar to a stiff backing. Index screw holes take M3 inserts."""
    p = box(124, 20, 8) - tube(10, 10, -1)
    for x in (-50, 50):
        p -= tube(INSERT, 10, -1, x, 0)
    return p


def coupon():
    """One small test print for inserts, screws, ferrule and post fit."""
    p = box(64, 24, 8)
    for x, d in [(-26, 3.4), (-16, 4), (-2, 10.3), (19, 16.4)]:
        p -= tube(d, 10, -1, x, 0)
    return p


def main():
    """Write STL, exact source identifiers and geometric checks for one variant."""
    OUT.mkdir(exist_ok=True, parents=True)
    parts = {
        "01-coupon": coupon(),
        "02-base": bar(),
        "03-wheel": wheel(),
        "04-saddle": saddle(),
        "05-grille": guard(),
        "06-inlet": sleeve(FRONT, 45),
        "07-outlet": sleeve(BACK, 0),
        "08-motor-16x16": bridge(16, 16),
        "08-motor-16x19": bridge(16, 19),
        "08-motor-19x19": bridge(19, 19),
    }
    report = {
        "source": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "versions": {k: version(k) for k in ("manifold3d", "trimesh", "numpy")},
        "parts": {},
    }
    for key, p in parts.items():
        m = p.to_mesh()
        mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)
        mesh.apply_translation(-mesh.bounds[0])
        path = OUT / (key + ".stl")
        mesh.export(path)
        verify = trimesh.load_mesh(path)
        assert (
            verify.is_volume and verify.body_count == 1 and max(verify.extents) <= 201
        ), key
        assert abs(verify.volume / p.volume() - 1) < 1e-4
        count = 2 if key == "05-grille" else 1
        report["parts"][key] = dict(
            quantity=count,
            bounds_mm=verify.extents.round(2).tolist(),
            solid_g=round(verify.volume * 0.00127, 2),
            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        print(key, report["parts"][key]["solid_g"])

    # Test nonzero volume, allowing coincident faces. A 152.4 mm disc swept
    # axially by 20 mm is a planning envelope, not actual motor geometry.
    def clear(a, b):
        assert (a ^ b).volume() < 0.0001

    for name, mid in parts.items():
        if not name.startswith("08"):
            continue
        stack = [
            (parts["05-grille"], 0),
            (parts["06-inlet"], T),
            (mid, T + FRONT),
            (parts["07-outlet"], 2 * T + FRONT),
            (parts["05-grille"], 2 * T + FRONT + BACK),
        ]
        shapes = [p.translate((0, 0, z)) for p, z in stack]
        for i, p in enumerate(shapes):
            for q in shapes[i + 1 :]:
                clear(p, q)
            clear(p, tube(152.4, 20, T + FRONT - 40))
        for phase, z in [(0, T + FRONT - 3.1), (45, 2 * T + FRONT)]:
            for x, y in circle(95, 4, phase):
                head = tube(5.6, 3.1, z, x, y)
                for p in shapes:
                    clear(p, head)
    saddle_installed = (
        parts["04-saddle"].rotate((180, 0, 0)).translate((0, 0, DIAL + 72 + 4.4))
    )
    clear(parts["03-wheel"], saddle_installed)
    for i in range(12):
        w = parts["03-wheel"].rotate((0, 0, 30 * i))
        for x in (-50, 50):
            clear(w, tube(3, 4, -0.1, x, 0))
    report["checks"] = dict(
        indexed_positions=12,
        fan_variants=3,
        prop_radial_clearance_mm=(BORE - 152.4) / 2,
        grille_open_fraction=round(
            1
            - (parts["05-grille"] ^ tube(BORE, T)).volume()
            / 3.2
            / (math.pi * (BORE / 2) ** 2),
            4,
        ),
    )
    (DEST / "geometry.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
