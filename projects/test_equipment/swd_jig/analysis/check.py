"""Check Blue Dog SWD meshes against released pad centers and bundle the print kit.

Run with the project Python from the checkout root after tools/jlc_layout.py.
All dimensions are mm, with north positive Y in the jig.
"""

import argparse
from pathlib import Path
import hashlib
import json
from zipfile import ZipFile, ZIP_DEFLATED
import trimesh
import shapely as s
from shapely import Point
from shapely.affinity import scale, translate

ROOT = Path(__file__).resolve().parents[4]
CAD = ROOT / "projects/test_equipment/swd_jig/cad"


def read(name):
    """Require a single closed, consistently wound printable solid."""
    mesh = trimesh.load(CAD / f"SWD-{name}.stl")
    assert mesh.is_volume and mesh.body_count == 1
    return mesh


def section(mesh, z):
    """Build the material cross-section, keeping holes as voids."""
    lines = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z]).round(6)
    area = s.build_area(s.multilinestrings(s.linestrings(lines[:, :, :2])))
    assert area.is_valid and not area.is_empty
    return area


def verify(name, probe):
    """Test installed orientation, guide alignment, indexing and board clearance."""
    wind = name == "W1F"
    pcb = ROOT / (
        "projects/vessel/sensors/wind/cad/down/W1F_Wind.kicad_pcb"
        if wind
        else "projects/vessel/sensors/ais/cad/n1/Node_AIS.kicad_pcb"
    )
    report = json.loads(pcb.with_name("JLC-layout.json").read_text())
    assert hashlib.sha256(pcb.read_bytes()).hexdigest() == report["sha256"]
    assert all(v >= limit - 1e-5 for v, limit, _ in report["checks"].values())
    x, y = (11.1, 13.1) if wind else (0, -12.3)
    loc = [(11, -14), (-1.3, 17)] if wind else [(-3.21, 18), (-8.29, 18)]
    jig = read(name)
    assert tuple(jig.extents) == (54 if wind else 38, 54, 11)
    assert probe.bounds[1, 2] == 8
    for z in (1, 5.9, 6.1, 7.9):
        base = section(jig, z)
        # Rotate about X to put the print's flange on top at Z=8.
        pin = translate(scale(section(probe, 8 - z), 1, -1, origin=(0, 0)), x, y)
        assert base.distance(pin) > 0.14
        for i in range(6):
            center = Point(x + 1.27 * (i % 3 - 1), y + 0.635 * (2 * (i // 3) - 1))
            # 0.38 radius with a 0.01 STL chord tolerance.
            assert 0.3699 < pin.distance(center) < 0.381
        if z > 6:
            assert scale(pin, -1, -1, origin=(x, y)).intersection(base).area > 2
    for z in (0.1, 9.9):
        base = section(jig, z)
        for a, b in loc:
            assert base.distance(Point(a, b)) > (0.35 if wind else 0.61)
    rim = section(jig, 10.5)
    outline = Point(0, 0).buffer(20, quad_segs=180) if wind else s.box(-12, -20, 12, 20)
    assert outline.distance(rim) > 0.189
    print(name, "nominal geometry passed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Leave the print kit unchanged"
    )
    args = parser.parse_args()
    cartridge = read("Probe")
    for name in ("W1F", "N1"):
        verify(name, cartridge)
    if args.check:
        raise SystemExit(0)
    out = CAD / "SWD-kit.zip"
    with ZipFile(out, "w", ZIP_DEFLATED) as kit:
        for file in [
            CAD / "SWD.md",
            ROOT / "libraries/kicad/BlueDog.pretty/SWD_Pogo_6.kicad_mod",
            *[
                CAD / f"SWD-{part}.{ext}"
                for part in ("Probe", "W1F", "N1")
                for ext in ("sc", "stl")
            ],
        ]:
            kit.write(
                file,
                file.relative_to(CAD)
                if file.is_relative_to(CAD)
                else file.relative_to(ROOT / "libraries/kicad"),
            )
    with ZipFile(out) as kit:
        assert len(kit.namelist()) == 8 and kit.testzip() is None
    print(out)
