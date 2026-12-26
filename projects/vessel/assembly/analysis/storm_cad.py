"""Fit low-profile detachable flotation to the unchanged SC-01 hull and PV2.

Values in the model are SI. The exchange assembly uses millimetres. CAD
operations are isolated here so numerical jobs need no geometry package.
"""

from math import pi

NAMES = ("PortFloat", "StarboardFloat", "Saddles")


def shoulder_roots(hull, beam, params):
    """Make two closed flotation bodies and conformal saddle envelopes.

    Subtract actual hull and foam surfaces for a dry zero-gap fit. Installation
    bond, draining joint, locking hardware and seam details remain unresolved.
    """
    from OCP.BRep import BRep_Builder
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepBuilderAPI import BRepBuilderAPI_GTransform
    from OCP.BRepPrimAPI import (
        BRepPrimAPI_MakeCylinder,
        BRepPrimAPI_MakeSphere,
        BRepPrimAPI_MakeBox,
    )
    from OCP.TopoDS import TopoDS_Compound
    from OCP.gp import gp_Pnt, gp_Ax2, gp_Dir, gp_GTrsf, gp_Mat, gp_XYZ

    x, r, h, l, toe, gap, inner, spacing, length, height = [
        params[k] * 1000
        for k in (
            "centerXM",
            "radiusM",
            "verticalM",
            "straightM",
            "toeM",
            "shellGapM",
            "inboardM",
            "spacingM",
            "padLengthM",
            "padHeightM",
        )
    ]
    y = beam * 500 + gap + r
    z = toe + h
    if min(r, h, l) <= 0 or gap <= 0 or inner >= beam * 500 or height >= 2 * h:
        raise ValueError("Unsupported flotation interface")
    builder = BRep_Builder()
    pads = TopoDS_Compound()
    builder.MakeCompound(pads)
    bodies = {}
    for i, sign in enumerate((1, -1)):
        axis = gp_Ax2(gp_Pnt(x - l / 2, sign * y, z), gp_Dir(1, 0, 0))
        tube = BRepPrimAPI_MakeCylinder(axis, r, l).Shape()
        for end in [x - l / 2, x + l / 2]:
            cap = BRepPrimAPI_MakeSphere(gp_Pnt(end, sign * y, z), r).Shape()
            tube = BRepAlgoAPI_Fuse(tube, cap).Shape()
        if r != h:
            flatten = gp_GTrsf(
                gp_Mat(1, 0, 0, 0, 1, 0, 0, 0, h / r), gp_XYZ(0, 0, z * (1 - h / r))
            )
            tube = BRepBuilderAPI_GTransform(tube, flatten, True).Shape()
        bodies[NAMES[i]] = tube
        for station in (x - spacing / 2, x + spacing / 2):
            jig = BRepPrimAPI_MakeBox(
                gp_Pnt(station - length / 2, sign * inner, z - height / 2),
                gp_Pnt(station + length / 2, sign * y, z + height / 2),
            ).Shape()
            pad = BRepAlgoAPI_Cut(BRepAlgoAPI_Cut(jig, hull).Shape(), tube).Shape()
            builder.Add(pads, pad)
    bodies[NAMES[2]] = pads
    return bodies


def measure(reader, names, params):
    """Check reopened solids, material volume and dimensions used by the solver."""
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.GProp import GProp_GProps
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopAbs import TopAbs_SOLID

    r = params["radiusM"]
    cylinder = pi * r * params["verticalM"] * (params["straightM"] + 4 * r / 3)
    totals = {}
    for key in NAMES:
        obj = reader.Shape(names.index(key) + 1)
        count = 0
        solids = TopExp_Explorer(obj, TopAbs_SOLID)
        while solids.More():
            s = solids.Current()
            if not BRepCheck_Analyzer(s).IsValid():
                raise ValueError(f"Invalid {key} solid")
            count += 1
            solids.Next()
        if count != (4 if key == "Saddles" else 1):
            raise ValueError(f"{key} yielded {count} solids")
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(obj, props, 1.0e-7)
        vol = props.Mass() * 1e-9
        if vol <= 0 or (key != "Saddles" and abs(vol - cylinder) > 1e-4 * cylinder):
            raise ValueError(
                f"{key} volume {vol} m3 incompatible with expected {cylinder} m3"
            )
        totals[key] = dict(
            volumeM3=vol, solids=count, centerMm=list(props.CentreOfMass().Coord())
        )
    return dict(
        parameters=params,
        measurements=totals,
        addedKg=2 * cylinder * params["foamDensity"] + params["mountKg"],
    )
