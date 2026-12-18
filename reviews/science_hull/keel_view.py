"""Package a local three-dimensional review from verified SolidCraft meshes."""

import argparse
import json
from pathlib import Path
import numpy as np
import trimesh
from tools.boat_analysis.sailing_loop import invoke
from .keel import digest


def package(folder):
    """Verify mesh ordering against the native body inventory, then embed indexed faces."""
    data = json.loads((folder / "comparison.json").read_text())
    items = []
    for case in ("K1", "K1-frame", "K0", "K2"):
        path = folder / (case + ".obj")
        if digest(path) != data["sha256"][path.name]:
            raise ValueError("Changed CAD mesh")
        names = [s[2:] for s in path.read_text().splitlines() if s.startswith("o ")]
        scene = trimesh.load_scene(path, group_material=False)
        record = data["cad"][case]
        for name, mesh in zip(reversed(names), scene.geometry.values(), strict=True):
            group = next(k for k, v in record["groups"].items() if name in v)
            if case == "K1-frame" and group not in ("core", "socket", "web"):
                continue
            if case in ("K2", "K0") and group != "blade":
                continue
            if not np.isclose(mesh.volume, record["mm3"][name], rtol=0.04):
                raise ValueError("Wrong part " + name)
            mesh.merge_vertices(merge_norm=True)
            items.append(
                dict(
                    name=name,
                    case=case,
                    group=group,
                    v=mesh.vertices.round(4).ravel().tolist(),
                    f=mesh.faces.ravel().tolist(),
                )
            )
    viewer = Path(__file__).with_name("keel.js")
    js = invoke(
        "./replay/node_modules/.bin/esbuild",
        "--bundle",
        "--minify",
        "--legal-comments=inline",
        data=viewer.read_bytes(),
    ).decode()
    source = json.dumps(
        dict(items=items, d=data["dimensionsMmAndSI"]),
        separators=(",", ":"),
        allow_nan=False,
    )
    body = viewer.with_suffix(".html").read_text(encoding="utf8")
    (folder / "Explore.html").write_text(
        body.replace("/*DATA*/", source).replace("/*JS*/", js), encoding="utf8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    package(parser.parse_args().folder)
