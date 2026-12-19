"""Mesh the exterior E2 problem in mm from selected SolidCraft STEP bodies."""

import gmsh as g
import json, sys, math, hashlib
from pathlib import Path

root = Path("build/analysis/ais/ethernet/fem")
cad = Path("projects/ais/cad/ethernet/E2/Left.step")


def build(case, scale):
    """Write MSH2 air and driven gap regions, preserving millimetre CAD coordinates."""
    root.mkdir(parents=True, exist_ok=True)
    assert case in ("dipole", "facets", "nine", "wide", "test")
    key = case + str(scale)
    g.initialize()
    g.option.setNumber("General.Terminal", 1)
    g.option.setNumber("General.Verbosity", 2)
    m = g.model
    o = m.occ
    if case in ("dipole", "test"):
        metals = [
            (3, o.addCylinder(60, -19, 20, 0, 430, 0, 2)),
            (3, o.addCylinder(60, -25, 20, 0, -430, 0, 2)),
        ]
        radius = 2
    else:
        o.importShapes(str(cad))
        o.synchronize()
        boxes = {i: o.getBoundingBox(3, i) for _, i in m.getEntities(3)}
        assert (
            len(boxes) == 243
            and abs(boxes[236][4] - 106.5) < 1
            and abs(boxes[241][2] + 280) < 0.1
        )
        keep = [214, 215, 232, 234, 235, 237, 238, 239, 240, 241]
        o.remove([(3, i) for i in boxes if i not in keep], recursive=True)
        shell = o.addBox(48, -140, -9, 100, 100, 40)
        turns = 9 if case == "nine" else 10
        rings = []
        for i in range(12 * turns + 1):
            a = math.tau * i / 12
            pts = []
            for j in range(6):
                b = math.tau * j / 6
                r = 10 + 0.5 * math.cos(b)
                pts.append(
                    o.addPoint(
                        60 + r * math.cos(a),
                        50 + 56 * i / (12 * turns) + 0.5 * math.sin(b),
                        20 + r * math.sin(a),
                    )
                )
            rings.append(
                o.addWire([o.addLine(u, v) for u, v in zip(pts, pts[1:] + pts[:1])])
            )
        keep.append(o.addThruSections(rings, makeRuled=True)[0][1])
        for xx, yy in [(60, 50), (70, 50), (70, 106), (60, 106)]:
            keep.append(o.addSphere(xx, yy, 20, 0.84))
        metals = o.fuse([(3, shell)], [(3, i) for i in keep])[0]
        print("metals", [(i, o.getBoundingBox(3, i)) for _, i in metals], flush=True)
        assert len(metals) == 2
        radius = 0.5
    gap = o.addCylinder(60, -25, 20, 0, 6, 0, radius)
    ball = o.addSphere(60, -22, 20, 1500 if case in ("wide", "test") else 950)
    air = o.cut([(3, ball)], metals + [(3, gap)], removeTool=False)[0]
    o.remove(metals, recursive=True)
    volumes, mapping = o.fragment(air, [(3, gap)])
    o.synchronize()
    gap = mapping[-1][0][1]
    air = [i for _, i in volumes if i != gap]
    assert len(air) == 1

    def group(dim, ids, num, name):
        m.addPhysicalGroup(dim, ids, num)
        m.setPhysicalName(dim, num, name)

    group(3, air, 1, "air")
    group(3, [gap], 2, "port")
    wall = []
    outer = []
    for _, i in m.getBoundary(volumes, oriented=False):
        (outer if o.getMass(2, i) > 1e6 else wall).append(i)
    assert len(outer) == 1
    group(2, wall, 3, "pec")
    group(2, outer, 4, "abc")
    g.option.setNumber("Mesh.MeshSizeMax", 135 * scale)
    g.option.setNumber("Mesh.MeshSizeMin", 0.55 * scale)
    g.option.setNumber("Mesh.MeshSizeFromCurvature", 6 / scale)
    g.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
    g.option.setNumber("Mesh.Algorithm3D", 10)
    g.option.setNumber("General.NumThreads", 4)
    f = m.mesh.field
    field = f.add("MathEval")
    f.setString(field, "F", f"{scale}*(1+0.45*Sqrt((x-60)^2+(z-20)^2+(y-50)^2))")
    if case in ("dipole", "test"):
        f.setString(
            field,
            "F",
            f"{scale}*(3+0.52*Sqrt((x-60)^2+(z-20)^2+Max(0,Abs(y+22)-433)^2))",
        )
    else:
        f.setString(
            field,
            "F",
            f"{scale}*Min(1.75+0.5*Sqrt((x-142)^2+(z-20)^2+Max(0,Abs(y-60)-100)^2),1.75+0.5*Sqrt((x-142)^2+(y-160)^2+Max(0,Abs(z+130)-150)^2),1.25+0.55*Sqrt((x-60)^2+(z-20)^2+Max(0,Abs(y-45)-70)^2))",
        )
    f.setAsBackgroundMesh(field)
    m.mesh.generate(3)
    g.option.setNumber("Mesh.MshFileVersion", 2.2)
    g.write(str(root / (key + ".msh")))
    info = dict(
        case=case,
        scale=scale,
        gmsh=g.__version__,
        step=hashlib.sha256(cad.read_bytes()).hexdigest(),
        nodes=len(m.mesh.getNodes()[0]),
        tetra=len(m.mesh.getElements(3)[1][0]),
        gapRadius=radius,
    )
    print(info)
    (root / (key + ".json")).write_text(json.dumps(info))
    g.finalize()


if __name__ == "__main__":
    build(sys.argv[1], float(sys.argv[2]))
