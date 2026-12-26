"""Resolve a bounded W1G incidence screen on the exported prototype surface.

Run as a module with g++ on PATH. Dimensions in mm, velocities per unit wind.
The fixed lattice viscosity gives a diameter Reynolds number of about 145.
This is a distortion sensitivity model, not a full-scale turbulence solution.
"""

import json
import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

CAD = Path(__file__).resolve().parent / "fixtures/sea/surface.json"
OUT = Path("build/analysis/head")
LUT = Path("libraries/autonomy/src/head_table.rs")
SOURCE = Path(__file__).with_suffix(".cpp")


def mask(step, gap):
    """Signed vertical ray crossings include overlapping oriented solids."""
    cad = json.loads(CAD.read_bytes())
    origin = np.array([*cad["mast"][:2], cad["face"]])
    start = np.array([-90.0, -90.0, -85.0]) + [0.0023, 0.0017, 0.001]
    shape = np.ceil([180 / step, 180 / step, 180 / step]).astype(int) + 1
    count = np.zeros(shape, dtype=np.int16)
    for key in ["Wing", "W1G"]:
        v, i = cad["roots"][key]
        v = np.reshape(v, (-1, 3)) / 100 - origin
        v[:, 2] += np.clip(v[:, 2] / 29, 0, 1) * (gap - 29)
        v = (v - start) / step
        for a, b, c in v[np.reshape(i, (-1, 3))]:
            d = b - a
            e = c - a
            det = d[0] * e[1] - d[1] * e[0]
            if abs(det) < 1e-10:
                continue
            lo = np.maximum(np.ceil(np.minimum(np.minimum(a, b), c)), 0).astype(int)
            hi = np.minimum(np.maximum(np.maximum(a, b), c) + 1, shape).astype(int)
            if (lo[:2] >= hi[:2]).any() or hi[2] < 0:
                continue
            x, y = np.mgrid[lo[0] : hi[0], lo[1] : hi[1]]
            l = ((x - a[0]) * e[1] - (y - a[1]) * e[0]) / det
            r = ((y - a[1]) * d[0] - (x - a[0]) * d[1]) / det
            valid = (l >= 0) & (r >= 0) & (l + r < 1)
            h = np.clip(np.ceil(a[2] + l * d[2] + r * e[2]), 0, shape[2] - 1).astype(
                int
            )
            count[x[valid], y[valid], h[valid]] += int(np.sign(det))
    solid = (count[:, :, ::-1].cumsum(2)[:, :, ::-1] > 0).T.copy()
    solid[:-1] = solid[1:]
    solid[-1] = False
    # Preserve thin reflector underside even if it falls between layers.
    disk = solid[round((gap - start[2]) / step)]
    y, x = np.indices(disk.shape)
    disk[(x * step + start[0]) ** 2 + (y * step + start[1]) ** 2 < 28**2] = True
    mid = solid[round((gap / 2 - start[2]) / step)]
    if not 0 < mid.sum() < 16:
        raise ValueError("Expected only the post between faces and reflector")
    return start, solid


def trial(args):
    """Mean and unsteadiness along both legs of four reciprocal diagonals."""
    yaw, inc, dx, gap, empty = args
    path = OUT / ("-".join(map(str, args)) + ".json")
    start, solid = grids[dx, gap]
    a, b = np.radians([yaw, inc])
    wind = np.array([np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)])
    steps = 270 if empty else int(170 / (0.065 * dx))
    tau = 0.5 + 3 * 0.065 * 56 / dx / 145
    cmd = [str(OUT / "flow.exe"), *map(str, (*solid.shape[::-1], steps, tau, *wind))]
    raw = subprocess.run(
        cmd, input=(solid & (not empty)).tobytes(), capture_output=True, check=True
    )
    field = np.frombuffer(raw.stdout, dtype=np.float32).reshape(8, *solid.shape, 3)
    if not np.isfinite(field).all() or abs(field).max() > 6:
        raise ValueError(args)
    # Direction of pairs is (+x,-y) twice, then (+x,+y) twice.
    east, north = np.eye(3)[:2] * 15
    samples = []
    for p, q in [(north, east), (-east, -north), (-north, east), (-east, north)]:
        u = (np.arange(48) + 0.5) / 48
        pos = p + u[:, None] * (q - p)
        pos[:, 2] = gap * (1 - abs(2 * u - 1))
        tangent = np.broadcast_to(q - p, pos.shape).copy()
        tangent[:, 2] = np.sign(0.5 - u) * 2 * gap
        tangent /= np.linalg.norm(q - p)
        idx = ((pos - start) / dx).T[::-1]
        samples.append(
            [
                np.mean(
                    sum(
                        tangent[:, i] * map_coordinates(f[..., i], idx, order=1)
                        for i in range(3)
                    )
                )
                for f in field
            ]
        )
    pair = np.array(samples)
    row = dict(
        case=args,
        steps=steps,
        tau=tau,
        pair=pair.mean(1).tolist(),
        rms=pair.std(1).tolist(),
        peak=float(abs(field).max()),
    )
    path.write_text(json.dumps(row))
    print(args, np.round(row["pair"], 3), flush=True)
    return row


def build():
    """Generate Rust constants and retain solver settings and grid checks."""
    OUT.mkdir(exist_ok=True, parents=True)
    subprocess.run(
        [
            "g++",
            "-std=c++17",
            "-O3",
            "-march=native",
            "-ffast-math",
            str(SOURCE),
            "-o",
            str(OUT / "flow.exe"),
        ],
        check=True,
    )
    cases = [(0, 0, 2.5, 29, True)] + [
        (y, i, 2.5, 29, False) for i in (0, -20, 20) for y in range(0, 360, 30)
    ]
    cases += [
        (y, 0, dx, g, False)
        for dx, g in [(2.5, 28), (2.5, 30), (1.875, 29)]
        for y in (0, 90)
    ]
    for _, _, dx, g, _ in cases:
        if (dx, g) not in grids:
            grids[dx, g] = mask(dx, g)
    with ThreadPoolExecutor(max_workers=5) as pool:
        rows = list(pool.map(trial, cases))
    np.testing.assert_allclose(rows[0]["pair"], np.sqrt(0.5), atol=0.001)
    info = {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in [CAD, SOURCE, Path(__file__)]
    }
    Path(__file__).with_name("head_flow.json").write_text(
        json.dumps(dict(inputs=info, rows=rows), indent=2) + "\n"
    )
    values = [[round(x, 6) for x in r["pair"] + r["rms"]] for r in rows[1:37]]
    LUT.write_text(
        "// Generated by projects.vessel.assembly.analysis.head_flow, incidence 0, -20, +20 deg.\n#[rustfmt::skip]\npub const HEAD:[[f32;8];36]=[\n"
        + "".join(f"    {v},\n" for v in values)
        + "];\n"
    )


grids = {}
if __name__ == "__main__":
    build()
