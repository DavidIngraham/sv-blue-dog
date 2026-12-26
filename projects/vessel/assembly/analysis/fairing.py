"""Bundle the SolidCraft mesh and H1 waterlines for an offline F1 design review."""

import argparse
import hashlib
import json
from pathlib import Path
import numpy as np

from tools.boat_analysis.geometry import science_hull as hull, fairing
from tools.boat_analysis.sailing_loop import invoke


def package(folder):
    """Load the matching export and embed the viewer and its data in a single file."""
    data = json.loads((folder / "comparison.json").read_text())
    p, provenance = hull.baseline()
    if (
        provenance != data["provenance"]
        or hashlib.sha256(Path(fairing.__file__).read_bytes()).hexdigest()
        != data["driver"]
    ):
        raise ValueError("Regenerate F1 against the current parent and driver")
    path = folder / "F1-C1.obj"
    if hashlib.sha256(path.read_bytes()).hexdigest() != data["artifacts"][path.name]:
        raise ValueError("Changed F1 assembly mesh")
    mesh = path.read_text()
    if mesh.count("\no ") != data["designs"]["F1-C1"]["bodies"]:
        raise ValueError("Unexpected body inventory")
    info = dict(
        mesh=mesh,
        rings=hull.stations(hull.dimensions(p)).tolist(),
        curve=hull.plan(np.linspace(0, 5, 61)).tolist(),
        d=data["dimensionsMm"],
    )
    viewer = Path(__file__).with_suffix(".js")
    bundle = invoke(
        "./replay/node_modules/.bin/esbuild",
        "--bundle",
        "--minify",
        "--legal-comments=inline",
        data=viewer.read_bytes(),
    ).decode()
    (folder / "Explore.html").write_text(
        viewer.with_suffix(".html")
        .read_text(encoding="utf8")
        .replace("/*DATA*/", json.dumps(info, allow_nan=False))
        .replace("/*JS*/", bundle),
        encoding="utf8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    package(parser.parse_args().folder)
