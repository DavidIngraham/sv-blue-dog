"""Run the project VSP environment once per distinct physical wing, independently of hardware choices."""

import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import os
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .. import sailing_loop as loop
from ..evidence.records import digest, input_path
from ..geometry.vessel import wing_section
from ..model.runtime import analysis_values
from ..model.install import REVISION
from .section import TRIAL

SEARCH = "BlueDogScienceSimulation::PanelGrid"
VSP = Path(__file__).resolve().parents[1] / "aerodynamics/vsp"


def plan():
    """Freeze the physical ordinates in VSP X/Z and the native study parameters."""
    w = analysis_values(SEARCH)
    s = analysis_values(TRIAL)
    from ..geometry.science_hull import baseline

    c = baseline()[0] | analysis_values(loop.CONFIG)
    panels = []
    if w["pivot"] != 0.5 or not np.isclose(
        w["neutralRad"], np.pi / 2, rtol=0, atol=1e-12
    ):
        raise ValueError("Crescent requires midchord and transverse neutral")
    for scale, thickness, radius in itertools.product(
        w["cambers"], w["thicknesses"], w["edgeRadii"]
    ):
        a, b = wing_section(scale, thickness, edge_radius=radius)
        if any(
            not np.array_equal(side[:, 1], side[::-1, 1])
            or not np.allclose(side[:, 0] + side[::-1, 0], 1, rtol=0, atol=1e-12)
            for side in (a, b)
        ):
            raise ValueError("Asymmetric crescent")
        panels.append(
            dict(
                points=np.column_stack((a, b[:, 1])).tolist(),
                scale=scale,
                thickness=thickness,
                edgeRadius=radius,
                area=c["sail"],
                aspect=c["aspect"],
                rho=c["air"],
                nu=s["nu"],
                speed=w["airspeed"],
            )
        )
    paths = [
        VSP / x
        for x in (
            "polar_grid.py",
            "reference_vsp.py",
            "vsp_runtime.py",
            "wing_panels.py",
            "uv.lock",
        )
    ]
    paths += [
        Path(__file__).resolve().parents[1] / "geometry/vessel.py",
        input_path("wing-geometry.json", purpose="reference"),
    ]
    return dict(
        panels=panels,
        settings=[list(x) for x in zip(w["meshes"], w["wakes"], strict=True)],
        sources={p.name: digest(p) for p in paths},
        runtime=REVISION,
    )


def solve(path, workers, *, study_plan=None):
    """Solve the native grid or an explicitly supplied study plan in a fresh tree."""
    path = path.resolve()
    path.mkdir(parents=True, exist_ok=False)
    p = plan() if study_plan is None else study_plan
    loop.write(path / "plan.json", p)
    count = min(workers, 4)

    def work(i):
        # Some Windows VSP builds use process-local scratch files in cwd.
        root = path / f"process-{i}"
        root.mkdir()
        time.sleep(3 * i)
        with (root / "job.log").open("wb") as log:
            subprocess.run(
                [
                    str(VSP / ".venv/Scripts/python.exe"),
                    "-m",
                    "tools.boat_analysis.aerodynamics.vsp.wing_panels",
                    str(path),
                    str(i),
                    str(count),
                ],
                cwd=root,
                env=dict(os.environ, PYTHONPATH=str(loop.ROOT)),
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        return json.loads((path / f"polars-{i}.json").read_text())

    with ThreadPoolExecutor(max_workers=count) as pool:
        chunks = list(pool.map(work, range(count)))
    return collect(path, p, chunks)


def collect(path, p, chunks):
    """Combine only complete matching VSP process results."""
    if len({chunk["solver"] for chunk in chunks}) != 1 or any(
        chunk["plan"] != p for chunk in chunks
    ):
        raise ValueError("Different VSP inputs across workers")
    result = dict(
        plan=p,
        solver=chunks[0]["solver"],
        rows=[r for chunk in chunks for r in chunk["rows"]],
    )
    validate(result, p)
    loop.write(path / "polars.json", result)
    return result


def validate(grid, expected):
    """Require a complete current grid. Both meshes must resolve both edges."""
    if grid["plan"] != expected:
        raise ValueError("Stale VSPAERO plan")
    keys = set()
    for r in grid["rows"]:
        k, l, b = r["index"], r["level"], r["reverseChord"]
        panel = expected["panels"][k]
        if (
            (k, l, b) in keys
            or [r["mesh"], r["wakeIterations"]] != expected["settings"][l]
            or r["aspect"] != panel["aspect"]
            or r["camberScale"] != panel["scale"]
            or not r["panel"]
            or r["tool"] != "OpenVSP 3.54.0"
        ):
            raise ValueError("Unmatched or duplicate thick sweep")
        v = r["values"]
        if (
            v["Alpha"] != list(range(-12, 17, 4))
            or min(v["CDiw"]) < 0
            or v["CLtot"][5] <= v["CLtot"][2]
            or any(len(x) != 8 or not np.all(np.isfinite(x)) for x in v.values())
        ):
            raise ValueError("Invalid polar")
        keys.add((k, l, b))
    if keys != set(
        itertools.product(range(len(expected["panels"])), range(2), (False, True))
    ):
        raise ValueError("Incomplete wing grid")


def read(path):
    """Reuse existing numerical evidence only with matching plan and file fingerprints."""
    grid = json.loads(path.read_text())
    validate(grid, plan())
    for r in grid["rows"]:
        root = path.parent / (
            "p%02d-%d-%d" % (r["index"], r["level"], r["reverseChord"])
        )
        raw = np.genfromtxt(root / "wing.polar", skip_header=2, names=True)
        points = np.asarray(grid["plan"]["panels"][r["index"]]["points"])
        if r["reverseChord"]:
            points = points[::-1].copy()
            points[:, 0] = 1 - points[:, 0]
        outline = np.vstack((points[::-1, :2], points[1:, [0, 2]]))
        if not np.allclose(
            np.loadtxt(root / "section.dat", skiprows=1), outline, atol=1e-10, rtol=0
        ) or any(
            not np.allclose(
                raw["AoA" if k == "Alpha" else k], values, atol=1e-10, rtol=0
            )
            for k, values in r["values"].items()
        ):
            raise ValueError(
                "Solver files disagree with the requested geometry or response"
            )
        if json.loads((root / "polar.json").read_text()) != r or any(
            hashlib.sha256((root / file).read_bytes()).hexdigest() != r[field]
            for file, field in [
                ("section.dat", "sectionSha256"),
                ("wing.vsp3", "vspSha256"),
            ]
        ):
            raise ValueError("Changed VSPAERO evidence")
    return grid
