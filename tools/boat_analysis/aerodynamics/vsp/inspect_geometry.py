"""Inspect original STEP geometry without relying on SolidWorks session state."""

import hashlib
import json
import subprocess
from pathlib import Path
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID

ROOT = Path(__file__).resolve().parents[4]


def reference_step():
    """Recover the original measured STEP input and verify its archived digest."""
    from tools.boat_analysis.evidence.records import BASELINE, baseline_record

    record = baseline_record("wing-geometry.json")
    revision = json.loads((BASELINE / "manifest.json").read_bytes())["sourceRevision"]
    content = subprocess.check_output(
        ["git", "show", revision + ":" + record["source"]], cwd=ROOT
    )
    if hashlib.sha256(content).hexdigest() != record["sha256"]:
        raise ValueError("Wrong reference wing for this acquisition")
    path = ROOT / "build/analysis/vsp-reference/SweptCrescentWing.STEP"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def load_shape(path):
    """Read a STEP file into an OpenCascade shape, rejecting unsuccessful imports."""
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone:
        raise ValueError("Cannot read STEP")
    reader.TransferRoots()
    return reader.OneShape()


def properties(shape):
    """Return CAD bounds, signed volume, surface area, and volume centroid in millimetre units."""
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box)
    volume = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, volume)
    surface = GProp_GProps()
    BRepGProp.SurfaceProperties_s(shape, surface)
    c = volume.CentreOfMass()
    return {
        "bounds_mm": list(box.Get()),
        "signed_volume_mm3": volume.Mass(),
        "surface_mm2": surface.Mass(),
        "volume_centroid_mm": [c.X(), c.Y(), c.Z()],
    }


if __name__ == "__main__":
    path = reference_step()
    shape = load_shape(path)
    solids = []
    it = TopExp_Explorer(shape, TopAbs_SOLID)
    while it.More():
        solids.append(properties(it.Current()))
        it.Next()
    print(
        json.dumps(
            {
                "source": str(path.relative_to(ROOT)),
                "overall": properties(shape),
                "solids": solids,
            },
            indent=2,
        )
    )
