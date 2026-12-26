"""Generate one-spool FlowStand trial geometry in mm. The fan is for unpowered fitting."""

from hashlib import sha256
import json
import trimesh

from .stand_parts import BACK, FRONT, DEST, T, box, circle, guard, sleeve, tube
from .stand_desk import honeycomb
from .stand_plate import guides

LIGHT = DEST / "Light"


def capped(length, phase):
    """Stand the grille on the bed and grow the shell and four insert bosses on it."""
    # Preserve the full rib lattice. Carry the axial columns down to the bed.
    face = guard() ^ tube(180, T)
    for x, y in circle(95, 4, phase):
        face += tube(10, T, 0, x, y)
    wall = sleeve(length + T, phase)
    body = face + wall
    # Leave only the inner end of each insert pilot accessible.
    for x, y in circle(95, 4, phase):
        assert (body ^ tube(3.99, 12, length + T - 12, x, y)).volume() < 1e-5
    for x, y in circle(95, 4, 45 - phase):
        assert (body ^ tube(8, length + T, 0, x, y)).volume() < 1e-5
    assert (body ^ tube(173.9, length, T)).volume() < 1e-5
    return body


def tabs(z):
    """Keep four flared corner guides, leaving the middle free for tape."""
    return guides(z) - box(118, 240, 16, z)


def frame(grid):
    """Retain the six mm shoulder, with optional 22 mm grid and 16 mm cell pitch."""
    bore = 198 if grid else 200
    ring = box(212, 216, 6, 0, -2) - box(bore, bore, 8, -1)
    ring += tabs(6)
    if grid:
        tile, fraction = honeycomb()
        tile = tile ^ box(200, 200, 22)
        ring += tile
        assert abs(tile.volume() / (22 * 198**2) - (1 - fraction)) < 0.0001
    card = box(208, 208, 50, 6) - box(200, 200, 52, 5)
    assert (ring ^ card).volume() < 1e-5
    return ring


def spreader():
    """Three layers at 0.20 + 2 x 0.28 with original port pattern and spacer fit."""
    z = 0.76
    p = box(208, 216, z) + tabs(z)
    p += box(196, 196, 4, z) - box(192, 192, 6, 0)
    p += box(194, 2, 4, z) + box(2, 194, 4, z)
    for x in (-50, 50):
        for y in (-50, 50):
            p -= box(40, 40, 9, -1, x, y)
    assert abs(p.slice(0.4).area() - (208 * 216 - 6400)) < 1e-4
    assert (p ^ (box(209, 209, 94, z) - box(199, 199, 96, 0))).volume() < 1e-5
    return p


def generate():
    """Save only new parts and verify exported meshes before arranging the project."""
    LIGHT.mkdir(exist_ok=True)
    records = {}
    for name, solid in {
        "06-front": capped(FRONT, 45),
        "07-rear": capped(BACK, 0),
        "20-spreader": spreader(),
        "21-frame": frame(False),
        "22-grid": frame(True),
    }.items():
        m = solid.to_mesh()
        mesh = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)
        mesh.apply_translation(-mesh.bounds[0])
        path = LIGHT / (name + ".stl")
        mesh.export(path)
        check = trimesh.load_mesh(path)
        assert check.is_volume and check.body_count == 1 and max(check.extents) < 230, (
            name
        )
        assert abs(check.volume / solid.volume() - 1) < 0.0001
        records[name] = dict(
            bounds=check.extents.round(3).tolist(),
            sha256=sha256(path.read_bytes()).hexdigest(),
        )
    (LIGHT / "parts.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    generate()
