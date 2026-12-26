"""Build M1 from the frozen NR-01 trial and N1-RF1. All geometry is in mm.

Run from the repository root as described in projects/vessel/rig/mast/cad/README.md. The
selection is an exported design snapshot, not a new sailing simulation.
"""

import hashlib
import json
import math
import subprocess
from pathlib import Path

import cadquery as cq
import numpy as np
import shapely
from shapely.geometry import Polygon, Point, box
import trimesh

D = Path("projects/vessel/rig/mast/cad")
B = Path("build/analysis/mast")
SELECTION = Path("projects/vessel/rig/mast/analysis/fixtures/upwind-selection.json")
BOARD = Path("projects/vessel/sensors/ais/cad/n1/Node_AIS.step")
DISPLAY = BOARD.with_suffix(".glb")


def digest(path):
    """Fingerprint an input or delivered artifact by its bytes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def populated_board(span):
    """Place the colored KiCad mesh in the same frame as the mechanical STEP."""
    solids = trimesh.load_scene(DISPLAY).dump()
    colors = np.vstack(
        [np.tile(m.visual.material.main_color, (len(m.vertices), 1)) for m in solids]
    )
    for m in solids:
        m.visual = trimesh.visual.ColorVisuals(mesh=m)
    pcb = trimesh.util.concatenate(solids)
    pcb.vertices *= [1000, -1000, -1000]
    pcb.vertices += [-25, -34, span / 2 + 82]
    pcb.visual.vertex_colors = colors
    return pcb


def spar(span, radius):
    """Export an editable tube and check its imported material volume."""
    commands = [
        {
            "command": "parameters.add",
            "params": {"name": "Span", "expression": "968 mm"},
        },
        {
            "command": "parameters.add",
            "params": {"name": "Outer", "expression": "22 mm"},
        },
        {
            "command": "parameters.add",
            "params": {"name": "Wall", "expression": "1.25 mm"},
        },
        {"command": "sketch.create", "params": {"plane": "XY", "name": "TubeSection"}},
        {
            "command": "sketch.circle.center",
            "params": {"center": "origin", "diameter": "Outer"},
        },
        {
            "command": "sketch.circle.center",
            "params": {"center": "origin", "diameter": "Outer - 2 * Wall"},
        },
        {"command": "sketch.solve", "params": {}},
        {"command": "sketch.finish", "params": {}},
        {
            "command": "solid.extrude",
            "params": {"name": "GlassSpar", "distance": "Span", "operation": "new"},
        },
    ]
    for command, value in zip(commands, (span, 2 * radius)):
        command["params"]["expression"] = f"{value:.7f} mm"
    step = B / "spar.step"
    result = B / "spar.json"
    subprocess.run(
        [
            "solidcraft-cli",
            "run",
            "-",
            "--quiet",
            "--results",
            "--save",
            B / "Spar.sc",
            "--out",
            step,
            "--json-out",
            result,
        ],
        input=json.dumps({"commands": commands}),
        text=True,
        check=True,
    )
    assert json.loads(result.read_text())[6]["dof"] == 0
    (D / "Spar.sc").write_bytes((B / "Spar.sc").read_bytes())
    tube = cq.importers.importStep(str(step)).val()
    assert math.isclose(
        tube.Volume(), math.pi * span * (radius**2 - (radius - 1.25) ** 2), rel_tol=1e-6
    )
    return tube


def prism(profile, z, height):
    """Extrude a single planar polygon with actual through openings."""
    assert profile.is_valid and profile.geom_type == "Polygon"

    def ring(r):
        return cq.Wire.makePolygon(
            [(x, y, z) for x, y in list(r.coords)[:-1]], close=True
        )

    return cq.Solid.extrudeLinear(
        ring(profile.exterior), [ring(r) for r in profile.interiors], (0, 0, height)
    )


def lead(points, r):
    """Sweep a circular section along the supplied axis, including bends."""
    pts = np.asarray(points)
    v = np.diff(pts, axis=0)
    v /= np.linalg.norm(v, axis=1)[:, None]
    rings = []
    for pt, n in zip(pts, np.vstack((v[0], v[:-1] + v[1:], v[-1]))):
        # Fixed section seam prevents a half-turn where the path straightens.
        direction = (1, 0, 0) if abs(v[0, 1]) > 0.9 else (0, 1, 0)
        plane = cq.Plane(tuple(pt), xDir=direction, normal=tuple(n))
        rings.append(cq.Workplane(plane).circle(r).val())
    return cq.Solid.makeLoft(rings, ruled=True)


def build():
    """Write STEP, viewing meshes, cable centerlines and geometry checks."""
    B.mkdir(exist_ok=True, parents=True)
    D.mkdir(exist_ok=True, parents=True)
    a = json.loads(SELECTION.read_text())
    assert a["id"] == 105 and a["config"]["identity"] == "NR-01"
    inputs = [
        "models/configurations/wing-search.sysml",
        "models/configurations/upwind.sysml",
        "models/analyses/structural-basis.sysml",
    ]
    for path in inputs:
        if digest(path) != a["sources"][path]:
            raise ValueError(f"Review changed model input {path}")
    manifest = json.loads((BOARD.parent / "manifest.json").read_text())
    for artifact in (BOARD, DISPLAY):
        if digest(artifact) != manifest[artifact.name]:
            raise ValueError(artifact)
    p = a["option"]["profiles"][0]
    assert not p["stress"] and p["version"] == 2
    area, ar = a["config"]["sail"], a["config"]["aspect"]
    span = 1000 * math.sqrt(area * ar)
    chord = 1000 * math.sqrt(area / ar)
    install = p["installation"]
    x, y = chord * install["pivot"], chord * install["shaftY"]
    radius = 1000 * a["inputs"]["shaftRadiusM"]
    # Ordered sizing exports from the pinned OpenSysML CLI, in SI.
    material = json.loads((D / "materials.json").read_text())
    for path, stamp in material["sources"].items():
        if digest(path) != stamp:
            raise ValueError(f"Re-export construction inputs for {path}")
    m = material["values"]
    wall, web = 1000 * m["foilPrintWall"], 1000 * m["hullPrintWall"]
    t = (
        1000
        * install["glass"]
        * (1 / m["glassDensity"] + m["resinGlassRatio"] / m["epoxyDensity"])
    )
    u, hi, lo = np.array(p["shape"]).T * chord
    assert abs((np.interp(x, u, hi) + np.interp(x, u, lo)) / 2 - y) < 0.01
    section = Polygon(list(zip(u, hi)) + list(zip(u[-2:0:-1], lo[-2:0:-1])))
    inside = section.buffer(-t, join_style="mitre")
    cavity = inside.buffer(-wall, join_style="mitre")
    parts = []
    asm = cq.Assembly(name="M1")

    def add(group, name, color, s):
        if not s.isValid() or s.Volume() <= 0:
            raise ValueError(name)
        asm.add(
            s,
            name=name,
            color=cq.Color(*[int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]),
        )
        parts.append((group, name, color, s))

    def block(group, name, col, center, size):
        add(group, name, col, cq.Workplane().box(*size).val().translate(center))

    holes = [(x, y, radius + 0.3), (190, -55, 3.5), (264, -55, 4)]

    def root(profile):
        for xx, yy, r in holes:
            profile = profile.difference(Point(xx, yy).buffer(r, quad_segs=16))
        return profile

    # Cap both ends within the trial envelope. Only the root has service holes.
    add("Skin", "Glass_epoxy", "#75c1d7", prism(section.difference(inside), 0, span))
    add("Skin", "Glass_root", "#75c1d7", prism(root(inside), 0, t))
    add("Skin", "Glass_tip", "#75c1d7", prism(inside, span - t, t))
    add(
        "Print",
        "PETG_wall",
        "#548dae",
        prism(inside.difference(cavity), t, span - 2 * t),
    )
    add("Print", "PETG_root", "#548dae", prism(root(cavity), t, wall))
    add("Print", "PETG_tip", "#548dae", prism(cavity, span - t - wall, wall))
    add(
        "Frame",
        "E_glass_spar",
        "#3f6576",
        spar(span - t - wall - 1, radius).translate((x, y, 0)),
    )
    stations = [120, 240, 360, 428, 520, 608, 728, 848]
    blank = cavity
    bays = cavity.buffer(-6, join_style="mitre")
    for i, z in enumerate(stations):
        rib = blank
        for left, right in [
            (18, 65),
            (111, 178),
            (225, 251),
            *(
                ([(275, 294), (326, 345)])
                if z in (120, 240, 728, 848)
                else [(275, 345)]
            ),
            (355, chord - 18),
        ]:
            window = (
                bays.intersection(box(left, -110, right, 25))
                .buffer(-4)
                .buffer(4, quad_segs=3)
            )
            rib = rib.difference(window)
        cuts = holes[:1]
        if z <= 360:
            cuts += holes[1:2]
        if z <= 728:
            cuts += holes[2:]
        cuts += [(78.71 if z < 484 else 83.79, -25, 2.2)]
        if z == 428:
            cuts += [(94, -37, 4)]
        if z == 848:
            cuts += [(264, -55, 2.4)]
        if z == 240:
            cuts += [(265, -43, 2.5)]
        for xx, yy, r in cuts:
            bore = Point(xx, yy).buffer(r, quad_segs=16)
            if not rib.contains(bore):
                raise ValueError((z, xx, yy))
            rib = rib.difference(bore)
        add("Web", f"PETG_rib_{i:02}", "#dfb87f", prism(rib, z, web))
        if z in (120, 240, 728, 848):
            assert rib.contains(box(297.5, -39.16, 322.5, -35.16))
        guide = cq.Workplane("XY").circle(2.15).circle(0.95).extrude(5).val()
        add(
            "Mounts",
            f"Eyelet_{i:02}",
            "#e5e6c3",
            guide.translate((78.71 if z < 484 else 83.79, -25, z + web / 2 - 2.5)),
        )
    # KiCad to wing coordinates. +Y on the PCB points to the wing tip.
    board = (
        cq.importers.importStep(str(BOARD))
        .val()
        .rotate((0, 0, 0), (1, 0, 0), 90)
        .translate((-25, -34, span / 2 + 82))
    )
    add("N1", "N1_RF1", "#087563", board)
    for xx in [73, 101]:
        block(
            "Mounts",
            f"N1_rail_{xx}",
            "#acbcc9",
            (xx, -33, (428 + web + 520) / 2),
            (3.6, 7, 520 - 428 - web),
        )
        block(
            "Mounts",
            f"N1_lip_{xx}",
            "#acbcc9",
            (xx + (3 if xx < 75 else -3), -33, 466),
            (2.4, 2, 38),
        )
    paths = {}

    def cable(group, name, color, pts, r):
        paths[name] = {"radius": r, "points": pts}
        add(group, name, color, lead(pts, r))

    for sign, xx, title in [(1, 83.79, "Upper"), (-1, 78.71, "Lower")]:
        pts = [(xx, -36.35, span / 2), (xx, -34, span / 2), (xx, -31, span / 2)]
        pts.extend(
            (xx, -31 + 6 * math.sin(q), span / 2 + sign * 6 * (1 - math.cos(q)))
            for q in np.linspace(0, math.pi / 2, 13)[1:]
        )
        pts.extend((xx, -25, span / 2 + sign * l) for l in np.linspace(9, 456, 50))
        cable("Dipole", title, "#ec832c", pts, 0.5)

    # A smooth offset between straight vertical runs. End slopes are vertical.
    def route(start, end):
        return [
            tuple(
                np.array(start)
                + (np.array(end) - start)
                * [v * v * (3 - 2 * v), v * v * (3 - 2 * v), v]
            )
            for v in np.linspace(0, 1, 19)
        ]

    block("N1", "GH_mate", "#f0ebda", (92.5, -37.0, 442), (6.5, 4, 7))
    cable(
        "Harness",
        "GH_four_wire",
        "#cf443e",
        [(92.5, -37, 438.5), (92.5, -37, 435)]
        + route((92.5, -37, 425), (190, -55, 370))
        + [(190, -55, z) for z in range(365, -32, -10)],
        1.55,
    )
    for name, w, h, z in [("LTE", 65, 32, 172), ("GNSS", 32, 32, 790)]:
        block("Aux", name + "_FR4", "#176767", (310, -40, z), (w, 1.6, h))
        block(
            "Aux", name + "_ground", "#d89742", (310, -39.18, z), (w - 2, 0.04, h - 2)
        )
        block("Aux", name + "_can", "#a4b3b9", (310, -44, z), (min(w - 4, 32), 6.4, 23))
        for dx in [-10, 10]:
            foot = (120 if name == "LTE" else 728) + web
            block(
                "Mounts",
                name + str(dx),
                "#809baf",
                (310 + dx, -37.16, (foot + z + 10) / 2),
                (5, 4, z + 10 - foot),
            )
    block("Aux", "GNSS_patch", "#d4b26b", (300, -42, 910), (34, 6, 32))
    block("Aux", "LTE_flex", "#cb904c", (302, -42, 288), (65, 0.25, 18))
    cable(
        "Harness",
        "GNSS_bus",
        "#3199c5",
        [(296, -40, 774)]
        + route((296, -40, 771), (262.5, -55, 742))
        + [(262.5, -55, z) for z in range(738, -37, -12)],
        1.65,
    )
    cable(
        "Harness",
        "LTE_bus",
        "#8658a8",
        [(284, -40, 156)]
        + route((284, -40, 153), (265.9, -55, 126))
        + [(265.9, -55, z) for z in range(121, -32, -8)],
        1.25,
    )
    cable(
        "Harness",
        "GNSS_coax",
        "#566476",
        [(302, -40, 806)]
        + route((302, -40, 809), (264, -55, 841))
        + [(264, -55, 845), (264, -55, 852)]
        + route((264, -55, 858), (300, -42, 891))
        + [(300, -42, 894)],
        0.95,
    )
    cable(
        "Harness",
        "LTE_coax",
        "#566476",
        [(284, -40, 188)]
        + route((284, -40, 191), (265, -43, 226))
        + [(265, -43, 231), (265, -43, 236), (265, -43, 245)]
        + route((265, -43, 251), (280, -42, 276))
        + [(280, -42, 279)],
        0.95,
    )

    for tag, z0, z1 in [("Patch", 848 + web, 910), ("Flex", 240 + web, 288)]:
        block(
            "Mounts",
            tag + "_post",
            "#809baf",
            (310, -37.5, (z0 + z1) / 2),
            (6, 3, z1 - z0),
        )
    block("Mounts", "Flex_bond", "#809baf", (310, -40.4375, 286), (6, 2.875, 4))
    core_parts = [s for g, _, _, s in parts if g in ("Print", "Web")]
    core = core_parts[0].fuse(*core_parts[1:]).clean()
    assert len(core.Solids()) == 1 and core.isValid()
    assert math.isclose(
        core.Volume(), sum(p.Volume() for p in core_parts), rel_tol=1e-7
    )
    core.exportStep(str(D / "PrintedCore.step"))
    print("Printed core", core.Volume(), flush=True)
    # Broad phase bounds, then exact solid intersections on candidate pairs.
    collisions = []
    for i, (group, name, _, body) in enumerate(parts):
        for g, n, _, other in parts[:i]:
            a1, b1 = body.BoundingBox(), other.BoundingBox()
            if any(
                getattr(a1, c + "min") >= getattr(b1, c + "max") - 1e-5
                or getattr(b1, c + "min") >= getattr(a1, c + "max") - 1e-5
                for c in "xyz"
            ):
                continue
            v = body.intersect(other).Volume()
            if abs(v) > 1e-5:
                collisions.append((name, n, v))
                print("Interference", collisions[-1], flush=True)
    print("Checks", len(parts), len(collisions), flush=True)
    if collisions:
        raise ValueError("Resolve nominal intersections before exporting the assembly")
    scene = trimesh.Scene()
    summary = []
    for group, name, color, s in parts:
        verts, faces = s.tessellate(0.055, 0.16)
        mesh = trimesh.Trimesh([v.toTuple() for v in verts], faces, process=False)
        mesh.visual.face_colors = trimesh.visual.color.hex_to_rgba(color)
        if name == "N1_RF1":
            colored = populated_board(span)
            assert np.allclose(mesh.bounds, colored.bounds, atol=0.01)
            mesh = colored
        scene.add_geometry(mesh, node_name=name, geom_name=name)
        summary.append(
            dict(
                group=group,
                name=name,
                color=color,
                volume_mm3=s.Volume(),
                bounds=mesh.bounds.tolist(),
            )
        )
    scene.export(str(D / "M1.glb"))
    asm.export(str(D / "M1.step"))
    for name, path in paths.items():
        pts = np.array(path["points"])
        path["polyline_mm"] = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
        if pts[-1, 2] < 0:
            # Interpolate the root crossing. This is the chord of the exit's
            # rotation arc relative to a stationary deck datum, not cable strain.
            k = np.where(pts[:, 2] < 0)[0][0]
            end = pts[k - 1] + (pts[k] - pts[k - 1]) * pts[k - 1, 2] / (
                pts[k - 1, 2] - pts[k, 2]
            )
            r = float(np.linalg.norm(end[:2] - [x, y]))
            path["exit_radius_mm"] = r
            path["exit_displacement_mm"] = {
                str(angle): 2 * r * math.sin(math.radians(angle) / 2)
                for angle in (45, 90, 180)
            }
    report = dict(
        model="M1",
        snapshot=a["signature"],
        mm=dict(
            span=span,
            chord=chord,
            sparCenter=[x, y],
            glass=t,
            printedWall=wall,
            web=web,
            ribs=stations,
        ),
        construction=material,
        substrate_grams={
            k: sum(s.Volume() for g, _, _, s in parts if g == k)
            * m["petgDensity"]
            / 1e6
            for k in ("Print", "Web")
        },
        parts=summary,
        paths=paths,
        overlaps_mm3=collisions,
        sha256={
            Path(f).as_posix(): digest(f)
            for f in [
                *inputs,
                SELECTION,
                BOARD,
                DISPLAY,
                D / "materials.json",
                Path(__file__).resolve().relative_to(Path.cwd()),
                D / "PrintedCore.step",
                D / "M1.step",
                D / "M1.glb",
            ]
        },
        cadquery=cq.__version__,
        solidcraft=subprocess.check_output(
            ["solidcraft-cli", "--version"], text=True
        ).strip(),
    )
    (D / "geometry.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    build()
