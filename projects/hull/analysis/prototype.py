"""Build the SC-01 fit assembly and tessellate reopened STEP roots in hull millimetres.

Requires cadquery-ocp-novtk 7.9.3.1.1 at export time only. The K1 closed
displacement body encloses the chassis fit study. Do not sum solid volumes.
"""

import json
from sysml_python import execution_session
from . import integrated as sim, pv2

OUT = sim.CAD / "SC01"
STEP = OUT / "SC01.step"
MESH = OUT / "surface.json"
INDEX = OUT / "assembly.json"
SOURCES = [
    sim.CAD / "K1/K1.step",
    sim.CAD / "K1/K1-C1.step",
    pv2.CAD / "PV2.step",
    sim.TIP.with_suffix(".step"),
]


def check(p, array):
    """Fail on stale STEP, surface, dimensions or component revisions before use."""
    index = json.loads(INDEX.read_text())
    for file in [*SOURCES, STEP, MESH]:
        if sim.hull_study.digest(file) != index["sha256"][file.name]:
            raise ValueError(f"Re-export SC01 for {file.name}")
    if index["pv"] != array or any(p[k] != x for k, x in index["geometry"].items()):
        raise ValueError("SC01 assembly inconsistent with SysML")
    return index


@execution_session()
def build():
    """Author neutral-position moving bodies and preserve each root as one motion group."""
    from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.BRepBuilderAPI import (
        BRepBuilderAPI_MakePolygon,
        BRepBuilderAPI_MakeFace,
        BRepBuilderAPI_Transform,
    )
    from OCP.BRepPrimAPI import (
        BRepPrimAPI_MakePrism,
        BRepPrimAPI_MakeBox,
        BRepPrimAPI_MakeCylinder,
    )
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
    from OCP.gp import gp_Pnt, gp_Vec, gp_Trsf, gp_Ax2, gp_Dir
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SOLID
    from OCP.TopoDS import TopoDS
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.TopLoc import TopLoc_Location
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    def read(file):
        r = STEPControl_Reader()
        if r.ReadFile(str(file)) != IFSelect_RetDone or not r.TransferRoots():
            raise ValueError(file)
        return r

    def bounds(obj):
        b = Bnd_Box()
        BRepBndLib.AddOptimal_s(obj, b)
        return [round(v, 4) for v in b.Get()]

    OUT.mkdir(exist_ok=True)
    p = sim.solar.inputs()[0]
    model = sim.science.science_model()
    array = pv2.design(model)
    head = sim.wind_head(model)
    m, z = 1000 * p["mast"], 1000 * p["deck"]
    span = 1000 * (p["sail"] * p["aspect"]) ** 0.5
    top = z + span
    axis = -1000 * p["arm"]
    depth = -1000 * p["depth"]
    chord = 1000 * p["rudder"] / p["rudderSpan"]
    blade = BRepPrimAPI_MakeBox(
        gp_Pnt(axis - chord / 2, -6, depth - 1000 * p["rudderSpan"]),
        chord,
        12,
        1000 * p["rudderSpan"],
    ).Shape()

    def tube(x, h, r, length):
        return BRepPrimAPI_MakeCylinder(
            gp_Ax2(gp_Pnt(x, 0, h), gp_Dir(0, 0, 1)), r, length
        ).Shape()

    outline = BRepBuilderAPI_MakePolygon()
    points = head["stations"][0]["points"]
    for x, y in [(x, a) for x, a, b in points] + [
        (x, b) for x, a, b in reversed(points[1:-1])
    ]:
        outline.Add(gp_Pnt(m + x, y, z + 6))
    outline.Close()
    wing = BRepPrimAPI_MakePrism(
        BRepBuilderAPI_MakeFace(outline.Wire()).Face(), gp_Vec(0, 0, span - 6)
    ).Shape()
    wing = BRepAlgoAPI_Cut(wing, tube(m, z, 11.2, span + 2)).Shape()
    shaft = BRepAlgoAPI_Cut(
        tube(m, z - 6, 11, span - 18), tube(m, z - 7, 9.75, span - 16)
    ).Shape()
    hull, frame, pv, tip = [read(f).OneShape() for f in SOURCES]
    faces = top + head["dimensions"]["windBlendM"] + head["dimensions"]["windPlateM"]
    move = gp_Trsf()
    move.SetTranslation(gp_Vec(m, 0, faces))
    tip = BRepBuilderAPI_Transform(tip, move, True).Shape()
    groups = dict(
        K1=hull,
        Chassis=frame,
        PV2=pv,
        Wing=wing,
        Spar=shaft,
        W1G=tip,
        Rudder=blade,
        Stock=tube(axis, depth, 5, -depth),
    )
    writer = STEPControl_Writer()
    for obj in groups.values():
        if writer.Transfer(obj, STEPControl_AsIs) != IFSelect_RetDone:
            raise ValueError("STEP transfer")
    if writer.Write(str(STEP)) != IFSelect_RetDone:
        raise ValueError(STEP)
    reader = read(STEP)
    if reader.NbShapes() != len(groups):
        raise ValueError("Assembly roots")
    meshes = {}
    limits = {}
    sections = []
    for i, (name, obj) in enumerate(groups.items(), 1):
        shape = reader.Shape(i)
        limits[name] = bounds(shape)
        if (
            max(abs(x - y) for x, y in zip(limits[name], bounds(obj), strict=True))
            > 0.01
        ):
            raise ValueError(name)
        if name == "PV2":
            solids = TopExp_Explorer(shape, TopAbs_SOLID)
            while solids.More():
                x, y, _, u, v, _ = bounds(solids.Current())
                sections.append([x / 1000, y / 1000, u / 1000, v / 1000])
                solids.Next()
            if len(sections) != array["parallelStrings"]:
                raise ValueError("PV roots")
        BRepMesh_IncrementalMesh(shape, 0.14, False, 0.24, False)
        fs = TopExp_Explorer(shape, TopAbs_FACE)
        vertices = []
        indices = []
        while fs.More():
            face = TopoDS.Face_s(fs.Current())
            loc = TopLoc_Location()
            t = BRep_Tool.Triangulation_s(face, loc)
            start = len(vertices) // 3 - 1
            for j in range(1, t.NbNodes() + 1):
                pt = t.Node(j).Transformed(loc.Transformation())
                vertices.extend(round(100 * v) for v in pt.Coord())
            for j in range(1, t.NbTriangles() + 1):
                a, b, c = t.Triangle(j).Get()
                if face.Orientation() == TopAbs_REVERSED:
                    b, c = c, b
                indices.extend([start + a, start + b, start + c])
            fs.Next()
        if not indices:
            raise ValueError(name)
        meshes[name] = [vertices, indices]
    MESH.write_text(
        json.dumps(
            dict(roots=meshes, mast=[m, 0, z], helm=[axis, 0, depth], face=faces),
            separators=(",", ":"),
        )
    )
    index = dict(
        runtime=sim.science.REVISION,
        geometry={
            k: p[k]
            for k in "length beam depth span mast deck sail aspect arm rudder rudderSpan".split()
        },
        pv=array,
        sections=sections,
        boundsMm=limits,
        sha256={f.name: sim.hull_study.digest(f) for f in [*SOURCES, STEP, MESH]},
    )
    sim.loop.write(INDEX, index)
    print(limits)


if __name__ == "__main__":
    build()
