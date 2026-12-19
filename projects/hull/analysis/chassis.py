"""Make an offline assembly review from the checked CAD mesh and H1 stations."""

import argparse
import hashlib
import json
from pathlib import Path
from tools.boat_analysis.sailing_loop import invoke
from tools.boat_analysis.geometry.science_hull import plan
import numpy as np


def package(folder):
    """Verify the matching export files and bundle the C1 fit display beside the run."""
    manifest = json.loads((folder / "provenance.json").read_text())
    for name in ("candidate.json", "chassis.json", "C1-fit.obj"):
        if (
            hashlib.sha256((folder / name).read_bytes()).hexdigest()
            != manifest["artifacts"][name]
        ):
            raise ValueError(f"Modified chassis review input {name}")
    data = json.loads((folder / "candidate.json").read_text())
    audit = json.loads((folder / "chassis.json").read_text())
    assets = dict(
        info=audit,
        p=data["chassis"],
        rings=data["geometry"]["stationsM"],
        curve=plan(np.linspace(0, 5, 81)).tolist(),
        mesh=(folder / "C1-fit.obj").read_text(),
        id=data["fingerprint"],
    )
    viewer = Path(__file__).with_name("chassis.js")
    bundle = invoke(
        "./replay/node_modules/.bin/esbuild",
        "--bundle",
        "--minify",
        "--legal-comments=inline",
        data=viewer.read_bytes(),
    ).decode()
    template = viewer.with_suffix(".html").read_text(encoding="utf8")
    (folder.parent / "Chassis.html").write_text(
        template.replace("/*DATA*/", json.dumps(assets, allow_nan=False)).replace(
            "/*JS*/", bundle
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    package(parser.parse_args().folder)
