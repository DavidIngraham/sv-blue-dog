"""Package validated W1G meshes, CAD, print records and the two-seam root guide."""

import json
from pathlib import Path
import shutil
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.TopAbs import TopAbs_SOLID, TopAbs_FACE
from .ribcad import read, sub, common
from .socket import OUT, WORK
from .masthead import FIT, PCB, digest
from .ribaudit import audit
from .template import main as template


def assembly():
    """Combine the three reloaded solids and 16 stock interfaces in assembly coordinates."""
    writer = STEPControl_Writer()
    solids = []
    areas = []
    for name in ("AirLeft", "Web", "AirRight", "Upper"):
        piece = read(OUT / (name + ".step"))
        bodies = list(sub(piece, TopAbs_SOLID))
        assert len(bodies) == (16 if name == "Upper" else 1)
        for b in bodies:
            assert BRepCheck_Analyzer(b).IsValid(), name
            writer.Transfer(b, STEPControl_AsIs)
            solids.append(b)
        if name.startswith("Air"):
            for face in sub(piece, TopAbs_FACE):
                props = GProp_GProps()
                BRepGProp.SurfaceProperties_s(face, props)
                if (
                    abs(abs(props.CentreOfMass().X()) - 26.1) < 1e-4
                    and props.Mass() > 1000
                ):
                    areas.append(props.Mass())
    assert len(areas) == 2
    # Side panels clear everything except the reflector in horizontal projection.
    # Their highest edges are below Z=-21 while the mirror starts at Z=29.
    for other in solids[3:]:
        assert not list(sub(common(solids[1], other), TopAbs_SOLID))
    target = OUT / "W1G-Ribbed.step"
    writer.Write(str(target))
    assert len(list(sub(read(target), TopAbs_SOLID))) == 19
    return areas


def main():
    """Check print and assembly artefacts against the per-part proof hashes."""
    record = {"runtime": json.loads(FIT.read_text())["runtime"], "parts": {}}
    template(OUT, True)
    for name in ("AirLeft", "AirRight", "Web", "Mirror"):
        data = json.loads((WORK / (name + "-slice.json")).read_text())
        job = WORK / (name + ".3mf")
        assert data["job"] == digest(job)
        assert data["mesh"] == digest(WORK / (name + ".stl"))
        data["webCheck"] = audit(name)
        shutil.copyfile(job, OUT / job.name)
        if name != "Mirror":
            shutil.copyfile(WORK / (name + ".step"), OUT / (name + ".step"))
        record["parts"][name] = data
    record["bondFacesMm2"] = assembly()
    record["shellG"] = sum(
        row["modelG"] for name, row in record["parts"].items() if name != "Mirror"
    )
    record["socketCheck"] = json.loads((WORK / "socket-check.json").read_text())
    record["sha256"] = {
        p.name: digest(p)
        for p in [
            FIT,
            PCB,
            *OUT.glob("*.step"),
            *OUT.glob("*.sc"),
            *Path(__file__).parent.glob("rib*.py"),
            Path(__file__).with_name("socket.py"),
            Path(__file__).with_name("template.py"),
        ]
    }
    (OUT / "Review.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
