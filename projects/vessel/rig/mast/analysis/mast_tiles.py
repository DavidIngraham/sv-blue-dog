"""Split M1's assembled PETG substrate into candidate desktop print jobs."""

from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import cadquery as cq
import trimesh

D = Path("projects/vessel/rig/mast/cad")


def main():
    """Check STEP, clip around the spar, and verify exported millimetre STLs."""
    model = json.loads((D / "geometry.json").read_text())
    source = D / "PrintedCore.step"
    fingerprint = sha256(source.read_bytes()).hexdigest()
    assert fingerprint == model["sha256"][source.as_posix()]
    core = cq.importers.importStep(str(source)).val()
    assert len(core.Solids()) == 1 and core.isValid()
    mm = model["mm"]
    half = mm["chord"] / 2
    n = math.ceil(mm["span"] / (1000 * model["construction"]["values"]["printTile"]))
    h = mm["span"] / n
    jobs = []
    dest = BytesIO()
    with ZipFile(dest, "w", ZIP_DEFLATED) as z:
        for i in range(n):
            for j, side in enumerate(("A", "B")):
                label = f"{side}{i + 1}"
                clip = cq.Solid.makeBox(half, 150, h, (half * j, -120, i * h))
                part = core.intersect(clip)
                assert part.isValid() and len(part.Solids()) == 1, label
                vs, fs = part.tessellate(0.005, 0.12)
                mesh = trimesh.Trimesh([v.toTuple() for v in vs], fs, process=True)
                payload = mesh.export(file_type="stl")
                check = trimesh.load_mesh(BytesIO(payload), file_type="stl")
                assert check.is_volume and check.body_count == 1, label
                assert math.isclose(part.Volume(), check.volume, rel_tol=1e-4), label
                assert max(check.extents) < 250, label
                jobs.append(
                    dict(
                        id=label,
                        bounds_mm=check.bounds.tolist(),
                        size_mm=check.extents.tolist(),
                        volume_mm3=part.Volume(),
                        stl_sha256=sha256(payload).hexdigest(),
                    )
                )
                z.writestr(label + ".stl", payload)
                print(label, check.extents, flush=True)
        assert math.isclose(
            core.Volume(), sum(p["volume_mm3"] for p in jobs), rel_tol=1e-6
        )
        report = dict(
            source_sha256=fingerprint,
            units="mm",
            frame="Assembly coordinates. Butt seams. Check orientation, supports, brim, job clearance and fit before printing.",
            jobs=jobs,
        )
        z.writestr("jobs.json", json.dumps(report, indent=2))
    (D / "PrintTiles.zip").write_bytes(dest.getvalue())


if __name__ == "__main__":
    main()
