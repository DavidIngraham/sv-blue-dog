"""Package one completed centre grid as a local, read-only hull explorer."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

from tools.boat_analysis.geometry import science_hull as h
from tools.boat_analysis.sailing_loop import invoke

HERE = Path(__file__).parent


def voyages(run, parent):
    """Read the paired runs only when files and geometric inputs match the grid."""
    manifest = json.loads((run / "provenance.json").read_text())
    for name in ("candidate.json", "batch.json", "results.json"):
        if (
            hashlib.sha256((run / name).read_bytes()).hexdigest()
            != manifest["artifacts"][name]
        ):
            raise ValueError(f"Changed {name}")
    candidate = json.loads((run / "candidate.json").read_text())
    batch = json.loads((run / "batch.json").read_text())
    if (
        candidate["inputs"] != h.variant(parent["inputs"], candidate["index"])
        or candidate["native"] != parent["native"]
        or candidate["fingerprint"] != batch["config"]["loft"]["fingerprint"]
    ):
        raise ValueError("Voyage does not match the parent family")
    rows = json.loads((run / "results.json").read_text())
    outcomes = {}
    for row in rows:
        job = row["job"]
        if job["step_ms"] != 10 or job["seed"] != 6521:
            raise ValueError("Expected paired reference conditions")
        m = row["metrics"]
        outcomes[job["scenario"]["name"]] = dict(
            terminal=m["terminal"],
            time=m["time_ms"] / 1000,
            tilt=np.rad2deg(m["peak_tilt_rad"]),
        )
    return dict(
        index=candidate["index"],
        mass=candidate["geometry"]["massKg"],
        outcomes=outcomes,
    )


def package(run, target, comparison=None):
    """Verify the recorded grid and embed precomputed SI waterlines and outcomes."""
    manifest = json.loads((run / "provenance.json").read_text())
    for name in ("candidate.json", "grid.json"):
        if (
            hashlib.sha256((run / name).read_bytes()).hexdigest()
            != manifest["artifacts"][name]
        ):
            raise ValueError(f"Changed {name}")
    parent = json.loads((run / "candidate.json").read_text())
    if (
        parent["index"] != [0, 0, 0]
        or parent["native"]["driver"]
        != hashlib.sha256(Path(h.__file__).read_bytes()).hexdigest()
    ):
        raise ValueError("Expected current centre point")
    data = json.loads((run / "grid.json").read_text())
    for row in data:
        p = h.variant(parent["inputs"], row["index"])
        st = h.stations(h.dimensions(p))
        lines = PchipInterpolator(st[:, 0], st[:, 1:])
        wl = row["draftM"] + st[0, 0]
        z = np.unique(
            np.r_[
                np.linspace(st[0, 0], st[-1, 0], 80),
                wl,
                st[:, 0],
                st[0, 0] + p["ballastHeight"],
            ]
        )
        row.update(
            level=wl,
            profile=np.column_stack([z, lines(z)]).round(7).tolist(),
            stations=st[:, 0].round(7).tolist(),
            toe=st[0, 0] + p["ballastHeight"],
        )
    payload = dict(
        voyages=[voyages(path, parent) for path in (run, comparison)]
        if comparison
        else [],
        rows=data,
        key=parent["fingerprint"],
        xy=h.plan(np.linspace(0, 5, 65)).round(7).tolist(),
        p=parent["inputs"],
    )
    bundle = invoke(
        "./replay/node_modules/.bin/esbuild",
        "--bundle",
        "--minify",
        "--legal-comments=inline",
        data=(HERE / "viewer.js").read_bytes(),
    ).decode()
    template = (HERE / "viewer.html").read_text(encoding="utf8")
    target.write_text(
        template.replace("/*DATA*/", json.dumps(payload, allow_nan=False)).replace(
            "/*BUNDLE*/", bundle
        ),
        encoding="utf8",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    package(args.run, args.target, args.compare)
