"""Extract in-gap field maps and reciprocal path proxies from the roof-lane CFD."""

import json
import hashlib
from pathlib import Path
import scipy
import sys
import numpy as np
from scipy.interpolate import RegularGridInterpolator
from .head_sweep import OUT, CAD, ROOT, geometry

SPEEDS = [0.1, 0.2, 0.5, 1.0, 2.0]
YAW = np.arange(0, 91, 5)


def rays(angle, radius, gap, count=50):
    """Four neighbouring V paths, two for each axis, in lane mm."""
    theta = np.radians(angle)
    axes = np.array([[np.cos(theta), np.sin(theta)], [-np.sin(theta), np.cos(theta)]])
    dirs = axes.repeat(2, axis=0)
    cross = (
        np.roll(axes, 1, axis=0).repeat(2, axis=0) * np.array([1, -1, 1, -1])[:, None]
    )
    span = radius * np.sqrt(2)
    t = (np.arange(2 * count) + 0.5) / count - 1
    xy = (dirs[:, None, :] * t[None, :, None] + cross[:, None, :]) * (span / 2)
    # Both sensor bodies are inverted. Faces are below the reflector.
    z = gap * (0.5 - abs(t))
    xyz = np.concatenate(
        (xy, np.broadcast_to(z[None, :, None], xy.shape[:2] + (1,))), axis=-1
    )
    return axes, dirs, xyz, span, t


def signal(sample, angle, radius, gap):
    """First-order line integral of velocity along each ray, in units of inlet speed."""
    axes, dirs, xyz, span, t = rays(angle, radius, gap)
    vel = sample(xyz)
    horizontal = (vel[:, :, :2] * dirs[:, None, :]).sum(axis=-1)
    vertical = -vel[:, :, 2] * np.sign(t)[None, :] * 2 * gap / span
    pairs = (horizontal + vertical).mean(axis=1).reshape(2, 2)
    vec = pairs.mean(axis=1) @ axes
    return [
        float(np.linalg.norm(vec)),
        float(np.degrees(np.arctan2(vec[1], vec[0]))),
        float(abs(pairs[:, 1] - pairs[:, 0]).max()),
    ]


def read(model, speed, h=1.0, sweeps=6, radius=15, maps=False):
    """Check the input solid and return means, sample arrays and convergence indicators."""
    edges, mask = geometry(model, h)
    prefix = OUT / f"head_{model}_{speed:g}_{h:g}_{sweeps}"
    raw = Path(str(prefix) + ".in").read_bytes()
    assert (
        raw
        == np.asarray(mask.shape, "i4").tobytes()
        + b"".join(np.diff(a).astype("f4").tobytes() for a in edges)
        + mask.astype("u1").tobytes()
    )
    data = np.fromfile(str(prefix) + ".bin", dtype="f4").reshape(2, *mask.shape, 3)
    if not np.isfinite(data).all():
        raise ValueError("unstable field")
    diag = np.loadtxt(str(prefix) + ".log")
    assert diag.shape == (2, 3) and np.max(abs(diag[:, 0] - 1)) < 0.02
    gap = 29 if model in ("empty", "w1f") else float(model.split("-")[0])
    coords = [(a[1:] + a[:-1]) / 2 for a in edges]
    coords[1] = np.r_[-coords[1][::-1], coords[1]]

    def interpolator(v):
        return RegularGridInterpolator(
            coords, np.concatenate((v[:, ::-1] * [1, -1, 1], v), axis=1)
        )

    def sweep(sample):
        return np.array([signal(sample, a, radius, gap) for a in YAW])

    sample = interpolator(data.mean(axis=0))
    results = sweep(sample)
    drift = abs(sweep(interpolator(data[0])) - sweep(interpolator(data[1]))).max(axis=0)
    # Uniform sampling across the same unobstructed 8–16 mm mid-gap annulus.
    a, b = np.mgrid[-16:16.1:0.5, -16:16.1:0.5]
    positions = np.stack([a, b, np.zeros_like(a)], axis=-1)
    annulus = sample(positions[(np.hypot(a, b) >= 8) & (np.hypot(a, b) <= 16)])
    row = dict(
        model=model,
        speed=speed,
        cell=h,
        radius=radius,
        gap=gap,
        diagnostics=diag.tolist(),
        pressure_sweeps=sweeps,
        upwind=0.55 if sweeps == 7 or speed >= 1 else 0.2,
        mean_axial=float(annulus[:, 0].mean()),
        spatial_sd=float(annulus[:, 0].std()),
        input_hash=hashlib.sha256(raw).hexdigest(),
        output_hash=hashlib.sha256(data.tobytes()).hexdigest(),
        rays=results.round(6).tolist(),
        window_delta=drift.tolist(),
        max_speed=float(abs(data).max()),
    )
    if maps:
        solids = RegularGridInterpolator(
            coords, np.concatenate((mask[:, ::-1], mask), axis=1), method="nearest"
        )
        field = {}
        for key in ("plan", "section", "offset"):
            x, b = np.meshgrid(np.arange(-50, 81), np.arange(45, -46, -1))
            a = np.zeros_like(x, dtype=float)
            if key == "offset":
                a += radius / np.sqrt(2)
            plane = np.stack((x, b, a) if key == "plan" else (x, a, b), axis=2)
            velocity = sample(plane)[:, :, [0, 1 if key == "plan" else 2]]
            velocity[solids(plane) > 0.5] = -9
            field[key] = np.rint(velocity * 1000).astype(int).tolist()
        row["field"] = field
    return row


def main():
    """Validate the nominal and sensitivity cases and write a self-contained viewer."""
    from projects.vessel.sensors.wind.analysis.down.firmware_inputs import load, REVISION

    profile = load()
    assert (
        abs(profile["gapM"] - 0.029) < 1e-9
        and abs(profile["mountingCircleM"] - 0.030) < 1e-9
    )
    empty = read("empty", 0.2, 1.5, 5)
    assert np.allclose(empty["rays"], [1, 0, 0], atol=1e-4)
    for angle in YAW:
        assert np.allclose(
            signal(lambda p: np.broadcast_to([1, 0, 0], p.shape), angle, 15, 10),
            [1, 0, 0],
            atol=1e-8,
        )
    heads = ("w1f", "10-9")
    main = [[read(m, u, 1, 7, maps=True) for m in heads] for u in SPEEDS]
    test = [[read(m, u) for u in (0.2, 1)] for m in ("8-7", "8-11", "12-7", "12-11")]
    cases = dict(main=main, test=test, speeds=SPEEDS, yaw=YAW.tolist(), control=empty)
    here = Path(__file__).parent
    dest = ROOT / "projects/test_equipment/flow_stand/cad"
    html = (here / "head_flow.html").read_text(encoding="utf8")
    viewer = html.replace(
        "__DATA__", json.dumps(cases, separators=(",", ":"), allow_nan=False)
    )
    for pair in main:
        for row in pair:
            del row["field"]
    cases.update(
        fine=[read(m, 1, 0.8, 7) for m in heads],
        coarse=[read(m, u, 1.5, 5) for m in heads for u in (0.2, 1)],
        scheme=[read(m, u) for m in heads for u in SPEEDS[:3]],
        radius=[read("10-9", u, 1, 7, radius=r) for r in (12, 17) for u in (0.2, 1)],
        runtime=REVISION,
        python=sys.version,
        numpy=np.__version__,
        scipy=scipy.__version__,
    )
    paths = [
        here / name
        for name in (
            "head_flow.cpp",
            "head_sweep.py",
            "head_report.py",
            "head_flow.html",
        )
    ]
    paths += [
        ROOT / "projects/vessel/sensors/wind/analysis/down/firmware_inputs.py",
        CAD / "W1E/W1E-Fit.json",
        CAD / "W1E/W1E-29.step",
        ROOT / "build/analysis/w1f/profile.json",
        ROOT / "projects/vessel/sensors/wind/firmware/wind.c",
        here / "stand_swap.py",
        here / "stand_desk.py",
    ]
    cases["sha256"] = {
        p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
    }
    cases["source_pdf_sha256"] = {
        "68427": "2bad38b51d9333cc62d564e6b96f8afc646cb838eb65c34a9889c666a101c08e",
        "68779": "3bfaa0f6563682bd781b25a20f427247202f9ba96468aac09ac9ac1c9e2e93c5",
    }
    cases["local_binaries"] = {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in OUT.glob("head*.exe")
    }
    cases["viewer_sha256"] = hashlib.sha256(viewer.encode()).hexdigest()
    (dest / "Head-flow.html").write_bytes(viewer.encode())
    (dest / "Head-flow.json").write_text(
        json.dumps(cases, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
