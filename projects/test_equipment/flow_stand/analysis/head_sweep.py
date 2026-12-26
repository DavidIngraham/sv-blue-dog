"""Half-duct viscous CFD and virtual yaw sweeps for the short, inverted roof stand."""

import json
import subprocess
from pathlib import Path
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "build/analysis/flowstand/air"
CAD = ROOT / "projects/vessel/sensors/wind/cad"
FIT = json.loads((CAD / "W1E/W1E-Fit.json").read_text())["settings"]["29"]["bounds"]


def grid(h):
    """Return cell edges in mm, positive half width and vertical up from the gap centre."""

    def wing(limit, inner):
        x = list(np.arange(round(inner / h) + 1) * h)
        step = h
        while x[-1] + 1.6 * step < limit:
            step *= 1.22
            x.append(x[-1] + step)
        x.append(limit)
        return np.array(x)

    def both(a, b):
        return np.r_[-a[:0:-1], b]

    return (
        both(wing(200, 27), wing(200, 39)),
        wing(100, 25),
        both(wing(100, 39), wing(100, 28)),
    )


def geometry(model, h):
    """Fill external solids from the bench envelope, sealing internal electronics."""
    edges = grid(h)
    x, y, z = np.ix_(*[(a[1:] + a[:-1]) / 2 for a in edges])
    r = np.hypot(x, y)
    mask = np.zeros(tuple(len(a) - 1 for a in edges), bool)

    def cylinder(d, lo, hi):
        mask[:] |= (r <= d / 2) & (z >= lo) & (z < hi)

    if model == "w1f":
        for name in (
            "Face carrier",
            "Upper shell",
            "Seal bead",
            "Service cover",
            "Center mast",
            "Reflector",
            "Slide guide",
            "Friction washer",
            "Mount ferrule",
            "Setting fork",
        ):
            a, b = FIT[name]
            cylinder(b[0] - a[0], -b[2] - 14.5, -a[2] - 14.5)
        cylinder(16, 28, 100)
        mask[:] |= (z >= 94) & (r <= 17 - (100 - z))
    elif model != "empty":
        gap, post = map(float, model.split("-"))
        if gap not in (8, 10, 12) or post not in (7, 9, 11):
            raise ValueError("outside Mini geometry sweep")
        top = 11 + gap / 2
        cylinder(post, -gap / 2, gap / 2)
        cylinder(43, gap / 2, top)
        cylinder(43, top - 47, -gap / 2)
        cylinder(42, top, top + 3.2)
        cylinder(27, top, top + 62)
        mask[:] |= (
            (z >= top + 62) & (z < top + 70) & (r <= 13.5 + (z - top - 62) * 0.9375)
        )
        cylinder(42, top + 70, 100)
    return edges, mask


def run(job):
    """Run one speed and geometry in a dedicated directory, keeping diagnostics."""
    model, u, h, sweeps = job
    if u <= 0 or h <= 0 or sweeps not in (5, 6, 7):
        raise ValueError("invalid flow case")
    prefix = OUT / f"head_{model}_{u:g}_{h:g}_{sweeps}"
    edges, mask = geometry(model, h)
    with open(str(prefix) + ".in", "wb") as f:
        np.asarray(mask.shape, "i4").tofile(f)
        for a in edges:
            np.diff(a).astype("f4").tofile(f)
        mask.astype("u1").tofile(f)
    dt = 0.18 * h
    blend = 0.55 if sweeps == 7 or u >= 1 else 0.2
    args = [
        str(OUT / "head_v3.exe"),
        str(prefix) + ".in",
        str(prefix) + ".bin",
        str(u),
        str(dt),
        str(sweeps),
        str(blend),
    ]
    r = subprocess.run(args, capture_output=True, text=True)
    print(job, mask.shape, r.returncode, r.stdout.strip(), flush=True)
    r.check_returncode()
    Path(str(prefix) + ".log").write_text(r.stdout)


def study():
    """Yield nominal, geometry, control and discretization jobs, with speed in m/s."""
    yield ("empty", 0.2, 1.5, 5)
    for m in ("w1f", "10-9"):
        for u in (0.1, 0.2, 0.5, 1, 2):
            yield (m, u, 1, 7)
            if u < 1:
                yield (m, u, 1, 6)
            if u in (0.2, 1):
                yield (m, u, 1.5, 5)
        yield (m, 1, 0.8, 7)
    for m in ("8-7", "8-11", "12-7", "12-11"):
        for u in (0.2, 1):
            yield (m, u, 1, 6)


if __name__ == "__main__":
    jobs = (
        list(study())
        if sys.argv[1:] == ["--all"]
        else [
            (m, float(u), float(sys.argv[1]), int(sys.argv[2]))
            for m in sys.argv[3].split(",")
            for u in sys.argv[4:]
        ]
    )
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(run, jobs))
