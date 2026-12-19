"""Slice the W1G shell coupons and finished parts on the local P1S profile."""

import json
import zipfile
import sys
import trimesh
from .socket import WORK
from .p1s import APP, profile, run
from .light import grams, digest


def plate(name):
    """Verify the reloaded project and count actual model extrusion without its brim."""
    panel = name.endswith(("Right", "Left"))
    mirror = name == "Mirror"
    skins = 6 if mirror else 3
    settings = dict(
        wall_loops="4" if mirror else "2",
        layer_height="0.1" if mirror else "0.16",
        sparse_infill_density="85%" if mirror else "10%",
        top_shell_layers=str(skins),
        bottom_shell_layers=str(skins),
    )
    process = profile("process", "0.20mm Standard @BBL X1C")
    process.update(
        curr_bed_type="Textured PEI Plate",
        brim_type="outer_only",
        brim_width="10" if panel else "5",
        enable_support="0",
        sparse_infill_pattern="gyroid",
        wall_generator="arachne",
        top_shell_thickness="0.6" if mirror else "0.48",
        bottom_shell_thickness="0",
        **settings,
    )
    proc = WORK / "shell-process.json"
    proc.write_text(json.dumps(process))
    src = WORK / (name + ".stl")
    job = WORK / (name + ".3mf")
    proof = WORK / (name + "-proof.3mf")
    with (WORK / (name + ".log")).open("wb") as log:
        run(
            log,
            "--load-settings",
            f"machine.json;{proc}",
            "--load-filaments",
            "filament.json",
            "--orient",
            "0",
            "--arrange",
            "1",
            "--export-3mf",
            job,
            src,
        )
        run(log, "--slice", "0", "--export-3mf", proof, job)
    with zipfile.ZipFile(proof) as z:
        lines = z.read("Metadata/plate_1.gcode").decode(errors="replace").splitlines()
    counts = [s for s in lines if s.startswith("; FEATURE: ")]
    assert counts and not any("Support" in s for s in counts)
    m = trimesh.load_mesh(src)
    assert m.is_volume and m.body_count == 1
    mass = grams(name, proof, settings)
    down = (m.face_normals[:, 2] < -0.72) & (m.triangles_center[:, 2] > 0.03)
    print(name, mass, flush=True)
    return dict(
        **mass,
        settings=settings,
        bridgeFeatures=sum("Bridge" in s for s in counts),
        steepAreaMm2=round(float(m.area_faces[down].sum()), 3),
        sizeMm=m.extents.round(3).tolist(),
        mesh=digest(src),
        job=digest(job),
        studio=digest(APP),
        time=next(s for s in lines if s.startswith("; model printing time")),
    )


def main(names):
    """Keep the comparison projects separate until reviewed."""
    for name in names:
        result = plate(name)
        (WORK / (name + "-slice.json")).write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    main(sys.argv[1:])
