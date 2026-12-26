"""Compare cell wakes in the short roof lane. Outputs are workshop sensitivity cases."""

from pathlib import Path
import json
import subprocess
import sys
import numpy as np
import scipy
import shapely
import trimesh
from scipy.ndimage import convolve
from .air_field import OUT, CAD, digest, metrics
from .bypass import plate_field
from projects.vessel.sensors.wind.analysis.down.firmware_inputs import ROOT, REVISION, load

BASE = Path(__file__).parent
SPEEDS = (0.1, 0.2, 0.3, 0.5)
DEPTHS = (22, 36)
PITCH = 16.0
STATION = 206.0
NU = 15.0  # mm2/s


def cases():
    """Return the slot refinement, time-step and incidence sweep in solver input order."""
    return {
        "core": [(32, d, u, 0.02, 0.065, 2.5) for u in SPEEDS for d in DEPTHS],
        "fine": [
            (64, d, u, 0.02, 0.065, 2.05) for u in (0.1, 0.2, 0.5) for d in DEPTHS
        ],
        "sensitivity": [
            (32, d, u, v, m, 2.5)
            for u in (0.1, 0.2, 0.5)
            for d in DEPTHS
            for v, m in [(0, 0.065), (0.005, 0.065), (0.02, 0.045)]
        ]
        + [(32, 0, 0.2, 0.02, 0.065, 2.5)],
    }


def slot(line):
    """Reduce two successive station averages across a periodic 16 mm slot."""
    a = np.fromstring(line, sep=" ")
    n, d, speed, draft, u, transits, square = a[:7]
    if not np.isfinite(a).all() or len(a) != 7 + 4 * n:
        raise ValueError("invalid slot output")
    x, y, ax, lat = a[7:].reshape(4, -1)
    flow = np.stack([ax, lat, lat * 0], axis=1)[None, :, :]
    if abs(ax.mean() - 1) > 0.02 or ax.min() <= 0:
        raise ValueError("check compressibility or reverse flow")
    return tuple(a[:6]), dict(
        n=int(n),
        depth=int(d),
        speed=speed,
        draft=draft,
        lattice_speed=u,
        transits=transits,
        mean_ratio=ax.mean(),
        **metrics(flow),
        mean_yaw_deg=np.degrees(np.arctan2(lat.mean(), ax.mean())),
        window_change_pct=100 * np.max(np.hypot(ax - x, lat - y)),
        fluctuation_pct=100 * np.sqrt(max(0, square - np.mean(ax * ax + lat * lat))),
        profile=(ax / ax.mean()).tolist(),
    )


def hex_wake(n, speed, depth, profile, mix=1.0):
    """Parabolized axial momentum in a periodic hex pair, then free viscous diffusion.

    Axial advection is frozen at section mean speed. Renormalization via a
    uniform pressure increment holds volume flux inside the cells. No crosswind.
    """
    if speed <= 0 or depth not in DEPTHS or mix <= 0:
        raise ValueError("outside study")
    nx = 2 * round(n * np.sqrt(3) / 2)
    dx, dy = PITCH * np.sqrt(3) / nx, PITCH / n
    x, y = np.mgrid[:nx, :n]
    x = (x + 0.5) * dx
    y = (y + 0.5) * dy

    def radius(a, b):
        return np.maximum(b, (np.sqrt(3) * a + b) / 2)

    a = np.abs(x - PITCH * np.sqrt(3) / 2)
    b = np.abs(y - PITCH / 2)
    fluid = (
        np.minimum(radius(a, b), radius(PITCH * np.sqrt(3) / 2 - a, PITCH / 2 - b))
        < (PITCH - 0.55) / 2
    )
    porosity = fluid.mean()
    dtmax = 0.45 / (NU * (dx**-2 + dy**-2))
    residence = depth * porosity / (speed * 1000)
    steps = int(np.ceil(residence / dtmax))
    kernel = np.array(
        [[0, dx**-2, 0], [dy**-2, -2 * (dx**-2 + dy**-2), dy**-2], [0, dx**-2, 0]]
    ) * (NU * residence / steps)
    v = fluid / porosity
    for _ in range(steps):
        v += convolve(v, kernel, mode="wrap")
        v[~fluid] = 0
        v[fluid] += (1 - v.mean()) / porosity
    k2 = (
        np.fft.fftfreq(nx, dx)[:, None] ** 2 + np.fft.fftfreq(n, dy)[None, :] ** 2
    ) * (2 * np.pi) ** 2
    f = np.fft.fft2(v) * np.exp(-NU * mix * k2 * (STATION - depth) / (1000 * speed))
    wake = np.fft.ifft2(f).real
    assert abs(wake.mean() - 1) < 1e-10 and wake.min() > 0
    # W1F has two straight legs with equal vertical excursion. Printed X is
    # vertical. Freeze the wake axially across the head, vary lateral phase.
    kz = np.fft.fftfreq(nx, dx)[:, None]
    ky = np.fft.fftfreq(n, dy)[None, :]
    span = 1000 * profile["mountingCircleM"] / np.sqrt(2)
    gap = 1000 * profile["gapM"]
    ray = {}
    for angle in range(0, 90, 15):
        half = span * np.sin(np.radians(angle)) / 2
        transfer = 0
        for sign in (-1, 1):
            cycles = kz * gap + sign * ky * half
            transfer += 0.5 * np.exp(1j * np.pi * cycles) * np.sinc(cycles)
        avg = np.fft.ifft2(f * transfer).real
        ray[str(angle)] = 100 * np.max(abs(avg - 1))
        assert abs(avg.mean() - 1) < 1e-9
    return dict(
        n=n,
        speed=speed,
        depth=depth,
        mix=mix,
        porosity=porosity,
        peak_pct=100 * np.max(abs(wake - 1)),
        rms_pct=100 * wake.std(),
        reflected_path_peak_pct=ray,
    )


def blocked(path, z):
    """Union odd-parity STL section interiors in mm relative to the bed centre."""
    obj = trimesh.load_mesh(path)
    assert obj.is_volume and obj.body_count == 1
    curves = obj.section([0, 0, 1], [0, 0, z]).discrete
    return shapely.build_area(
        shapely.MultiLineString([c[:, :2] - obj.bounds.mean(0)[:2] for c in curves])
    )


def main():
    """Run or audit the slot batches and record hashes with the comparison."""
    profile = load()
    paths = [
        Path(__file__),
        BASE / "cell_flow.cpp",
        BASE / "air_field.py",
        BASE / "bypass.py",
        BASE / "stand_light.py",
        BASE / "stand_desk.py",
        BASE / "stand_plate.py",
        BASE / "stand_parts.py",
        ROOT / "build/analysis/w1f/profile.json",
    ]
    paths.extend([CAD / "plate.json", CAD / "Light/parts.json", CAD / "geometry.json"])
    for manifest, folder in [
        ("plate.json", "parts"),
        ("Light/parts.json", "Light"),
        ("geometry.json", "parts"),
    ]:
        data = json.loads((CAD / manifest).read_text())
        for name, part in data.get("parts", data).items():
            if name[:2] not in ("05", "06", "07", "20", "21", "22"):
                continue
            path = CAD / folder / (name + ".stl")
            if digest(path) != part["sha256"]:
                raise ValueError(f"stale {path}")
            paths.append(path)
    exe = OUT / "cell_reg.exe"
    paths.append(exe)
    reuse = "--reuse" in sys.argv
    if reuse:
        previous = json.loads((OUT / "light.json").read_text())["hashes"]
        for p in [exe, BASE / "cell_flow.cpp", *(OUT / (k + ".txt") for k in cases())]:
            if digest(p) != previous[str(p.resolve().relative_to(ROOT))]:
                raise ValueError(f"changed slot inputs or outputs: {p}")
    result = dict(
        runtime=REVISION,
        python=sys.version,
        numpy=np.__version__,
        scipy=scipy.__version__,
        shapely=shapely.__version__,
        trimesh=trimesh.__version__,
        gap_m=profile["gapM"],
        mount_m=profile["mountingCircleM"],
        slots=[],
        hex=[],
        plate=[],
    )
    bore = shapely.Point(0, 0).buffer(87, quad_segs=32)
    ref = blocked(CAD / "parts/05-grille.stl", 1.5) & bore
    for name in ("06-front", "07-rear"):
        now = blocked(CAD / "Light" / f"{name}.stl", 1.5) & bore
        assert (ref ^ now).area < 0.1
    result["guard_open"] = 1 - ref.area / bore.area
    aperture = shapely.box(-100, -100, 100, 100)
    for folder, depth in [("Light", 22), ("parts", 36)]:
        ports = aperture - blocked(CAD / folder / "20-spreader.stl", 0.4)
        assert len(ports.geoms) == 4 and abs(ports.area - 6400) < 0.01
        grid = trimesh.load_mesh(CAD / folder / "22-grid.stl")
        assert abs(grid.extents[2] - depth) < 1e-5
    for label, jobs in cases().items():
        path = OUT / (label + ".txt")
        if not reuse:
            with path.open("w") as stream:
                subprocess.run(
                    [exe],
                    input="".join(" ".join(map(str, j)) + "\n" for j in jobs),
                    text=True,
                    stdout=stream,
                    check=True,
                )
        paths.append(path)
        rows = dict(slot(line) for line in path.read_text().splitlines())
        if set(rows) != set(jobs):
            raise ValueError(f"wrong cases in {label}")
        result["slots"].extend(rows[j] for j in jobs)
    control = result["slots"][-1]
    assert control["depth"] == 0 and control["peak_pct"] < 1e-4
    assert abs(control["mean_yaw_deg"] - np.degrees(np.arctan(0.1))) < 1e-4
    for speed in SPEEDS:
        for depth in DEPTHS:
            for n, mix in [(64, 1.0), (96, 1.0), (128, 1.0), (96, 2.0)]:
                result["hex"].append(hex_wake(n, speed, depth, profile, mix))
    for skew in (0, 0.1, 0.2):
        for t in (0.76, 1.2):
            flow = plate_field(skew, 12, 300 + t)
            assert np.max(abs(flow - plate_field(skew, 6, 300 + t))) < 1e-8
            flow[:, :, 0] += 1
            result["plate"].append(dict(skew=skew, thickness=t, **metrics(flow)))
    result["hashes"] = {str(p.resolve().relative_to(ROOT)): digest(p) for p in paths}
    (OUT / "light.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
