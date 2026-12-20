"""Manage comparison inputs for the SC-01 immersion, air-flow and storm analyses.

Requires cadquery-ocp-novtk 7.9.3.1.1 at export time only. The K1 closed
displacement body encloses the chassis fit study. Do not sum solid volumes.
"""

import json
from hashlib import sha256
from pathlib import Path
from sysml_python import execution_session
from . import integrated as sim, pv2

OUT = sim.ROOT / "build/analysis/comparison-geometry"
STEP = OUT / "SC01.step"
CONTROL = Path(__file__).resolve().parent / "fixtures/sea"
MESH = CONTROL / "surface.json"
INDEX = CONTROL / "assembly.json"
RIGS = CONTROL / "load-cases.json"
SOURCES = [
    sim.CAD / "K1/K1.step",
    sim.CAD / "K1/K1-C1.step",
    pv2.CAD / "PV2.step",
    sim.TIP.with_suffix(".step"),
]


def check(p, array):
    """Check the fixed-loading control used by the two numerical quadratures.

    Preserve its original source digests. The independently versioned native
    assembly has its own mass and external surfaces. Never substitute it into
    this experiment without deriving new hydro and airflow tables.
    """
    index = json.loads(INDEX.read_text())
    if sim.hull_study.digest(MESH) != index["sha256"][MESH.name]:
        raise ValueError("SC-01 analysis mesh differs from its control")
    if index["runtime"] != sim.science.REVISION:
        raise ValueError("Review numerical control against the active runtime")
    if index["pv"] != array or any(p[k] != x for k, x in index["geometry"].items()):
        raise ValueError("SC01 assembly inconsistent with SysML")
    return index


def load_case(name):
    """Reconstruct an exact numerical test mesh using only changed motion groups."""
    case = json.loads(RIGS.read_bytes())[name]
    mesh = json.loads(MESH.read_bytes())
    mesh["face"] = case["face"]
    mesh["roots"].update(case["roots"])
    encoded = json.dumps(mesh, separators=(",", ":")).encode()
    if sha256(encoded).hexdigest() != case["index"]["sha256"]["surface.json"]:
        raise ValueError(f"Changed comparison geometry for {name}")
    return case["index"], mesh


def pack_controls(reference, short, storm):
    """Keep one set of triangles for shared surfaces across immersion cases.

    Inputs are the three reopened, separately weighed historical study outputs
    in millimetres. Used only when intentionally rebaselining all quadratures.
    """
    CONTROL.mkdir(parents=True, exist_ok=True)
    for dest in (INDEX, MESH):
        dest.write_bytes((reference / dest.name).read_bytes())
    original = json.loads(MESH.read_bytes())
    cases = {}
    for name, src in (("upwind", short), ("storm", storm)):
        mesh = json.loads((src / MESH.name).read_bytes())
        delta = {
            k: v for k, v in mesh["roots"].items() if v != original["roots"].get(k)
        }
        if not set(delta) <= {
            "Wing",
            "Spar",
            "W1G",
            "PortFloat",
            "StarboardFloat",
            "Saddles",
        }:
            raise ValueError("A fixed body changed between matched cases")
        cases[name] = dict(
            index=json.loads((src / INDEX.name).read_bytes()),
            face=mesh["face"],
            roots=delta,
        )
    RIGS.write_text(json.dumps(cases, separators=(",", ":")), encoding="utf8")
    for key in cases:
        load_case(key)


@execution_session()
def build(*, output=None, span_m=None, shoulders=None):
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

    folder = OUT if output is None else output
    if folder.resolve().is_relative_to(sim.CAD.resolve()):
        raise ValueError("Comparison outputs must stay outside the native CAD assembly")
    if (
        span_m is not None or shoulders is not None
    ) and folder.resolve() == OUT.resolve():
        raise ValueError("A trade must not replace the installed assembly")
    folder.mkdir(parents=True, exist_ok=True)
    step, mesh, index_path = [folder / f.name for f in (STEP, MESH, INDEX)]
    p = sim.solar.inputs()[0]
    model = sim.science.science_model()
    array = pv2.design(model)
    head = sim.wind_head(model)
    m, z = 1000 * p["mast"], 1000 * p["deck"]
    span = 1000 * (p["sail"] * p["aspect"]) ** 0.5
    if span_m is not None:
        chord = span / p["aspect"] / 1000
        if not 0.6 <= span_m <= span / 1000:
            raise ValueError("Unsupported spar length")
        span = 1000 * span_m
        p = p | dict(sail=chord * span_m, aspect=span_m / chord)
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
    if shoulders is not None:
        from .storm_cad import shoulder_roots

        groups.update(shoulder_roots(hull, p["beam"], shoulders))
    writer = STEPControl_Writer()
    for obj in groups.values():
        if writer.Transfer(obj, STEPControl_AsIs) != IFSelect_RetDone:
            raise ValueError("STEP transfer")
    if writer.Write(str(step)) != IFSelect_RetDone:
        raise ValueError(step)
    reader = read(step)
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
                # Project each laminate stack once. Only full carrier extents
                # participate in the comparison's shadow and clearance tests.
                if (
                    abs(u - x - array["sectionM"] * 1000) < 0.01
                    and abs(v - y - array["widthM"] * 1000) < 0.01
                ):
                    section = [x / 1000, y / 1000, u / 1000, v / 1000]
                    if section not in sections:
                        sections.append(section)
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
    mesh.write_text(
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
        sha256={f.name: sim.hull_study.digest(f) for f in [*SOURCES, step, mesh]},
    )
    if shoulders is not None:
        from .storm_cad import measure

        index["shoulders"] = measure(reader, list(groups), shoulders)
    sim.loop.write(index_path, index)
    print(limits)


if __name__ == "__main__":
    build()
