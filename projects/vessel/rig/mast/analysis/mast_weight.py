"""Rebuild integral X sheets with identical seam fixtures and compare installed print moments."""

from pathlib import Path
import json
import sys
from hashlib import sha256
import numpy as np
import trimesh
from . import mast_cross as cad
from .mast_cross_check import section_moments
from .mast_capture import part, cuts

from .mast_truss import M

B = Path("build/analysis/mast/weight")
D = Path("projects/vessel/rig/mast/cad/weight")
density = M["construction"]["values"]["petgDensity"]


def score(name, folder, design, make=False):
    """Combine 13 installed parts including tip rotations. Exclude brims and samples."""
    kg = []
    cg = []
    zs = np.arange(0.837, 967.0, 1.0)
    total = np.zeros((len(zs), 3))
    for side, levels in cuts.items():
        for i, (low, high) in enumerate(zip(levels, levels[1:])):
            key = f"{side}{i + 1}"
            file = folder / (key + ".stl")
            if make:
                mesh, _, _ = part(side, i, cad.ribs)
                mesh.export(file)
            else:
                assert (
                    sha256(file.read_bytes()).hexdigest()
                    == design["parts"][key]["sha256"]
                )
            m = trimesh.load_mesh(file)
            assert m.is_volume, key
            if i == len(levels) - 2:
                m.apply_scale([-1, 1, -1])
                m.apply_translation([0, 0, high - low])
            cg.append(m.center_mass + [0, 0, low + cad.origin])
            kg.append(m.volume * density / 1e9)
            tri = m.triangles
            cache = tri, tri[:, :, 2].min(1), tri[:, :, 2].max(1), m.volume
            for j in np.where((zs > low) & (zs < high))[0]:
                total[j] += section_moments(cache, zs[j] - low)
    area, first, second = total.T
    inertia = second - first**2 / area
    return dict(
        name=name,
        kg=sum(kg),
        center_mm=np.average(cg, axis=0, weights=kg).tolist(),
        meanIx=np.mean(inertia),
        minIx=np.min(inertia),
        tileKg=kg,
        centers=np.array(cg).tolist(),
    )


def configure(n, width):
    """Set the same rib slope for a whole number of pitches within 400 mm."""
    cad.PITCH = 400 / n
    cad.STEP = 608 / n
    cad.RATE = cad.PITCH / cad.STEP
    cad.W = width
    cad.report.clear()
    cad.examples.clear()


def main():
    """Save geometric candidates in a private build folder. Preserve existing print masters."""
    B.mkdir(exist_ok=True, parents=True)
    D.mkdir(exist_ok=True, parents=True)
    results = {}
    for folder in ("capture", "crossing"):
        model = json.loads((D.parent / folder / "design.json").read_text())
        results[folder] = score(folder, B.parent / folder, model)
    for n in [8, 7, 6, 9]:
        for width in [0.44, 0.60, 0.84]:
            if n == 8 and width == 0.84:
                continue
            name = f"n{n}w{round(width * 100)}"
            configure(n, width)
            root = B / name
            root.mkdir(exist_ok=True)
            try:
                row = score(name, root, None, True)
                row.update(pitch=cad.PITCH, width=width, n=n)
                print(name, round(row["kg"], 3), int(row["minIx"]), flush=True)
            except AssertionError as err:
                print(name, "rejected", str(err), flush=True)
                row = dict(rejected=str(err))
            results[name] = row
            (D / "sweep.json").write_text(json.dumps(results, indent=2))


def candidate():
    """Rebuild the thin-wall trial without modifying M1-D or its slicer projects."""
    configure(8, 0.44)
    cad.D = D.parent / "light"
    cad.B = B.parent / "light"
    cad.main()
    design = json.loads((cad.D / "design.json").read_text())
    design.update(
        width=cad.W,
        sources=design["sources"]
        | {
            str(Path(__file__).relative_to(Path.cwd())): sha256(
                Path(__file__).read_bytes()
            ).hexdigest()
        },
    )
    (cad.D / "design.json").write_text(json.dumps(design, indent=2))
    assert all(
        (cad.B / f"{k}.stl").read_bytes() == (B / "n8w44" / f"{k}.stl").read_bytes()
        for k in design["parts"]
        if "fit" not in k
    )


if __name__ == "__main__":
    if "--candidate" in sys.argv:
        candidate()
    else:
        main()
