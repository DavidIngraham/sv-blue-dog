"""Open-bottom W1G fairing experiments. Lengths in mm in the masthead frame."""

from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Cut
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeThickSolid
from OCP.BRepGProp import BRepGProp
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Pnt
from OCP.collections import List_TopoDS_Shape as TopTools_ListOfShape
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeCone
from OCP.gp import gp_Ax2, gp_Dir, gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.StlAPI import StlAPI_Writer
import numpy as np
import trimesh
import sys
import json
from .dfm import variant, cli, TMP

WORK = TMP / "ribs"
SEAM = 26


def sub(s, kind):
    """Iterate subshapes of an OpenCascade topology type."""
    it = TopExp_Explorer(s, kind)
    while it.More():
        yield it.Current()
        it.Next()


def box(x, y, z, a, b, c):
    """Return a trimming solid between opposite corners."""
    return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), gp_Pnt(a, b, c)).Shape()


def read(path):
    """Read the complete STEP model in its native frame."""
    r = STEPControl_Reader()
    r.ReadFile(str(path))
    r.TransferRoots()
    return r.OneShape()


def vol(s):
    """Report volume in cubic mm and check the number of solids."""
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(s, g)
    print(
        "volume",
        round(g.Mass(), 2),
        "valid",
        BRepCheck_Analyzer(s).IsValid(),
        "solids",
        len(list(sub(s, TopAbs_SOLID))),
        flush=True,
    )


def hollow(s, t):
    """Offset the outer skin inward, removing the H1 root plane."""
    (solid,) = sub(s, TopAbs_SOLID)
    omit = TopTools_ListOfShape()
    for f in sub(solid, TopAbs_FACE):
        g = GProp_GProps()
        BRepGProp.SurfaceProperties_s(f, g)
        if abs(g.CentreOfMass().Z() + 62) < 1e-5:
            omit.Append(f)
    assert omit.Size() == 1
    make = BRepOffsetAPI_MakeThickSolid()
    make.MakeThickSolidByJoin(solid, omit, -t, 0.0001)
    print("shell", make.IsDone(), flush=True)
    return make.Shape()


def common(a, b):
    """Intersect two solids."""
    return BRepAlgoAPI_Common(a, b).Shape()


def cut(a, b):
    """Remove the second solid from the first."""
    return BRepAlgoAPI_Cut(a, b).Shape()


def ax(z, y=0):
    """Return a vertical tool axis."""
    return gp_Ax2(gp_Pnt(0, y, z), gp_Dir(0, 0, 1))


def cyl(r, y=0):
    """Make a cutter spanning the blend height."""
    return BRepPrimAPI_MakeCylinder(ax(-65, y), r, 65).Shape()


def wing(s, t, rib):
    """Leave swept webs meeting the centre webs at the two seam planes."""
    shell = hollow(s, t)
    vol(shell)
    void = cut(s, shell)
    vol(void)
    for radius in [np.hypot(310 - y, SEAM) for y in (-6, 6)]:
        web = cut(cyl(radius + rib / 2, 310), cyl(radius - rib / 2, 310))
        void = cut(void, web)
    return cut(s, void)


def center(s, t, rib):
    """Tie each seam to the spar sleeve and support the PCB pocket on a vault."""
    shell = hollow(s, t)
    vol(shell)
    void = cut(s, shell)
    vol(void)
    # Two 45-degree slopes converge below the bay floor.
    void = cut(void, cyl(12.55))
    void = cut(void, BRepPrimAPI_MakeCone(ax(-27.6), 12.5, 19.5, 7.5).Shape())
    void = common(void, BRepPrimAPI_MakeCone(ax(-63), 58, 16, 44).Shape())
    void = cut(void, box(-40, -40, -21.2, 40, 40, 0))
    for y in [-6, 6]:
        void = cut(void, box(-40, y - rib / 2, -65, 40, y + rib / 2, 0))
    void = cut(void, box(-rib / 2, -40, -65, rib / 2, 40, 0))
    s = cut(s, void)
    s = cut(s, BRepPrimAPI_MakeCylinder(ax(-20), 20.8, 20).Shape())
    return cut(s, cyl(11.3))


def save(shape, name, rot=0):
    """Write assembly STEP and a checked print mesh rotated in quarter turns about Y."""
    vol(shape)
    st = STEPControl_Writer()
    st.Transfer(shape, STEPControl_AsIs)
    st.Write(str(WORK / (name + ".step")))
    BRepMesh_IncrementalMesh(shape, 0.025, False, 0.15, True).Perform()
    w = StlAPI_Writer()
    w.ASCIIMode = False
    path = WORK / (name + ".stl")
    w.Write(shape, str(path))
    m = trimesh.load_mesh(path)
    if rot:
        m.apply_transform(
            trimesh.transformations.rotation_matrix(rot * np.pi / 2, [0, 1, 0])
        )
    m.apply_translation(-m.bounds[0])
    print(name, m.is_volume, m.body_count, m.volume, m.extents, flush=True)
    down = (m.face_normals[:, 2] < -0.72) & (m.triangles_center[:, 2] > 0.03)
    print("underside", m.area_faces[down].sum(), flush=True)
    m.export(path)
    assert m.is_volume and m.body_count == 1


def main():
    """Cut panels or a centre from the stock loft using the requested gauge."""
    WORK.mkdir(exist_ok=True, parents=True)
    ops = variant()
    script = WORK / "blank.json"
    script.write_text(
        json.dumps(
            dict(
                commands=ops[
                    : next(i for i, p in enumerate(ops) if p["command"] == "solid.loft")
                    + 1
                ]
            )
        )
    )
    cli("run", script, "--out", WORK / "blank.step")
    s = read(WORK / "blank.step")
    t = float(sys.argv[1])
    if "wing" in sys.argv:
        blank = common(s, box(SEAM + 0.1, -80, -65, 180, 80, 0))
        panel = wing(blank, t, t)
        prefix = {0.42: "Air", 0.46: "Fine", 0.84: ""}[t]
        save(panel, prefix + "Right", -1)
        tr = gp_Trsf()
        tr.SetMirror(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0)))
        save(BRepBuilderAPI_Transform(panel, tr, True).Shape(), prefix + "Left", 1)
    if "center" in sys.argv:
        blank = common(s, box(-SEAM + 0.1, -80, -65, SEAM - 0.1, 80, 0))
        save(center(blank, t, 0.5), "Web")


if __name__ == "__main__":
    main()
