"""Stress the SC-01 free-trim result near branch changes and at other mast angles.

Run after righting.py. Angles are numerical probes, not selected control states.
Use the same signed-volume model but bracket every sign change on a dense pitch
grid instead of continuing a root from the last roll. Search for unrestrained
equilibria with the wing rotated around its assumed centre pivot.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from . import righting


def roots(body, target, cg, roll):
    """Return all bracketed pitch roots in (-90,90) degrees, including unstable ones."""
    s, c = np.sin(np.deg2rad(roll)), np.cos(np.deg2rad(roll))

    def point(t):
        a, b = np.cos(t), np.sin(t)
        wet, lo, hi = body.plane(np.array([-b, a * s, a * c]))
        h = brentq(lambda z: wet(z) - target, lo, hi, xtol=1e-11)
        _, moment = wet(h, True)
        arm = moment / target - cg
        return arm @ np.array([a, b * s, b * c]), arm[2] * s - arm[1] * c

    def residual(t):
        return point(t)[0]

    grid = np.deg2rad(np.linspace(-89.999, 89.999, 361))
    values = np.array([residual(t) for t in grid])
    rows = []
    for i in np.flatnonzero(np.diff(values >= 0)):
        t = brentq(residual, grid[i], grid[i + 1])
        rows.append(
            dict(
                pitchDeg=np.rad2deg(t), pitchStable=bool(values[i] < 0), gzM=point(t)[1]
            )
        )
    return rows


def run(folder):
    """Verify sealed-wing sweep inputs and return branch and shaft-angle sensitivities."""

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    source = folder / "candidate.json"
    data = json.loads(source.read_text())
    previous = folder.parent / "righting.json"
    report = json.loads(previous.read_text())
    if (
        sha(source) != report["candidateSha"]
        or sha(Path(righting.__file__)) != report["driver"]
        or report["fingerprint"] != data["fingerprint"]
    ):
        raise ValueError("Run the righting study for this configuration first")
    p = data["inputs"]
    state = report["meshes"]["6"]["main-vented"]
    cg = np.array(state["cgM"])
    target = state["massKg"] / p["waterDensity"]
    results = dict(
        fingerprint=data["fingerprint"],
        runtime=report["runtime"],
        rightingSha=sha(previous),
        driver=sha(Path(__file__)),
        angles={},
        pitch={},
    )
    for n in (3, 6):
        pieces = righting.surfaces(data, n)
        dry = [pieces["intact"]]
        damaged = [pieces[k] for k in ("bow", "stern", "keel")]
        if n == 6:
            for name, base, angles in (
                ("main-vented", damaged, (140, 150, 156, 158, 160, 170, 180)),
                (
                    "main-sealed",
                    damaged + [pieces["wing"]],
                    (120, 122, 123, 124, 126, 135, 150, 180),
                ),
                (
                    "intact-sealed",
                    dry + [pieces["wing"]],
                    (120, 122, 123, 124, 126, 135, 150, 180),
                ),
            ):
                body = righting.Body(*base)
                out = results["pitch"][name] = {}
                for a in angles:
                    out[a] = roots(body, target, cg, a)
                print(
                    name,
                    [
                        (a, sum(q["pitchStable"] for q in rows))
                        for a, rows in out.items()
                    ],
                    flush=True,
                )
        sweep = results["angles"][n] = {}
        pivot = np.array([p["mast"], 0, 0])
        for angle in (30, 60, 90):
            c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
            wing = (pieces["wing"] - pivot) @ np.array(
                [[c, s, 0], [-s, c, 0], [0, 0, 1]]
            ) + pivot
            for load, base in (("intact", dry), ("main", damaged)):
                key = f"{load}-{angle}"
                seeds = (
                    righting.starts()
                    if n == 3
                    else [row["up"] for row in results["angles"][3][key]]
                )
                sweep[key] = righting.equilibria(
                    righting.Body(*base, wing), target, cg, seeds
                )
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    report = run(folder)
    (folder.parent / "branches.json").write_text(
        json.dumps(report, indent=2, allow_nan=False)
    )
