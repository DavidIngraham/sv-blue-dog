"""Steady 3D empty-lane potential flow for the cardboard wind comparator.

Coordinates in mm, x=0 at the contraction exit, z=0 a symmetry plane.
The finite-volume potential has arbitrary offset and mm units for unit lane speed.
This isolates geometric pressure-driven distortions. Vorticity, wall friction,
sensor wakes and turbulence are excluded. No fan blade CFD is implied.
"""

from pathlib import Path
import json
import hashlib

import numpy as np
import pyamg
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import cg
from scipy.interpolate import RegularGridInterpolator

OUT = Path(__file__).resolve().parents[4] / "build/analysis/flowstand/air"
CAD = Path(__file__).resolve().parents[4] / "projects/test_equipment/flow_stand/cad"


def digest(path):
    """Hash the complete local source or result."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mesh(h, four):
    """Cell centres and face graph. Mirror z for the other half of the duct."""
    end = 900 if four else 600
    x = np.arange(-640, end, h) + h / 2
    y = np.arange(-220, 220, h) + h / 2
    z = np.arange(0, 220, h) + h / 2
    u = np.clip(-x / 380, 0, 1)
    width = np.where(x > 600, 220, 100 + 100 * u * u * (3 - 2 * u))
    live = np.maximum(abs(y[:, None]), z) < width[:, None, None]
    ids = np.full(live.shape, -1, dtype=np.int32)
    n = int(live.sum())
    ids[live] = np.arange(n)
    arcs = []
    for axis in range(3):
        a = np.moveaxis(ids, axis, 0)
        face = (a[1:] >= 0) & (a[:-1] >= 0)
        arcs.append(np.array([a[1:][face], a[:-1][face]]))
    edges = np.concatenate(arcs, axis=1)
    a = coo_matrix((-np.ones(edges.shape[1]), edges), shape=(n, n)).tocsr()
    a = a + a.T
    diag = -np.array(a.sum(axis=1)).ravel()
    # Zero potential on the inlet face at a half cell. All walls impermeable.
    diag[ids[0][live[0]]] += 2
    a += diags(diag)
    return x, y, z, ids, a


def solve(h, four):
    """Solve fixed total extraction, including lateral imbalance and defects."""
    x, y, z, ids, a = mesh(h, four)
    ml = pyamg.ruge_stuben_solver(a)
    pre = ml.aspreconditioner()
    Y, Z = np.meshgrid(y, z, indexing="ij")
    r2 = (abs(Y) - 110) ** 2 + (Z - 110) ** 2 if four else Y**2 + Z**2
    mask = (r2 < 87**2) & (r2 > 21**2)
    assert (ids[-1][mask] >= 0).all()
    cases = {"centred": 1 + 0 * Y, "uneven": 1 + 0.2 * np.sign(Y)}
    if not four:
        cases.update(leak=1 + 0 * Y, bow=1 + 0 * Y)
    out = {}
    for case, factor in cases.items():
        b = np.zeros(a.shape[0])
        w = factor[mask]
        b[ids[-1][mask]] = 20000 / h**2 * w / w.sum()
        # A single 2 mm full-height seam admits 1% of lane flow, 50 mm
        # before the sensor. The fan still extracts the same total volume.
        wall = np.flatnonzero(y < 100)[-1]
        stripe = z < 100
        if case == "leak":
            for j in np.argsort(abs(x - 150))[:2]:
                b[ids[j, wall, stripe]] -= 0.005 * 20000 / h**2 / stripe.sum()
        if case == "bow":
            # Linearised no-penetration condition for a smooth 3 mm inward
            # wall deflection over 200 mm, peaking 50 mm before the head.
            for j in np.flatnonzero((x > 50) & (x < 250)):
                b[ids[j, wall, stripe]] = (
                    -3 * np.pi / 200 * np.sin(2 * np.pi * (x[j] - 50) / 200)
                )
        # Integrate normal velocity over each face and divide by the
        # Laplacian stencil conductance A/h to obtain potential units.
        b *= h
        sol, info = cg(a, b, rtol=1e-10, M=pre, maxiter=150)
        assert info == 0, info
        residual = float(np.linalg.norm(a @ sol - b) / np.linalg.norm(b))
        # Evaluate at an x-face and average adjacent cell-centred transverse derivatives.
        i = np.searchsorted(x, 200)
        ii = abs(y) < 100
        phi = sol[ids[i - 1 : i + 1, ii, :][:, :, stripe]]
        vx = (phi[1] - phi[0]) / h
        v = phi.mean(axis=0)
        vy = np.gradient(v, h, axis=0)
        vz = np.diff(np.pad(v, ((0, 0), (1, 1)), mode="symmetric"), axis=1)
        vz = (vz[:, 1:] + vz[:, :-1]) / (2 * h)
        fields = np.stack([vx, vy, vz], axis=2)
        mirror = fields[:, ::-1] * [1, 1, -1]
        interp = RegularGridInterpolator(
            (y[ii], np.r_[-z[stripe][::-1], z[stripe]]),
            np.concatenate([mirror, fields], axis=1),
        )

        def grid(span, points):
            coord = np.linspace(-span, span, points)
            return interp(np.stack(np.meshgrid(coord, coord), axis=-1))

        central = grid(40, 3)
        # Bow leaves 1.5 mm less width at the probe plane to first order.
        expected = 1 + (1.5 / 200 if case == "bow" else 0)
        assert abs(vx.mean() - expected) < (4e-5 if case == "bow" else 1e-6), (
            vx.shape,
            vx.mean(),
            residual,
            case,
        )
        result = dict(
            residual=residual,
            lane_mean=float(vx.mean()),
            cells=len(sol),
            grid=central.tolist(),
            **metrics(central),
            head=metrics(grid(22, 23)),
        )
        if h == 5:
            np.save(OUT / f"plane-{4 if four else 1}-{case}.npy", grid(90, 91))
        out[case] = result
        print(
            h,
            four,
            case,
            round(result["peak_pct"], 5),
            round(result["max_angle_deg"], 5),
            flush=True,
        )
    return out


def metrics(a):
    """Peak departure of axial speed from sample mean and maximum off-axis angle."""
    ax = a[:, :, 0]
    return {
        "peak_pct": float(np.max(abs(ax / ax.mean() - 1)) * 100),
        "max_angle_deg": float(
            np.degrees(np.arctan2(np.linalg.norm(a[:, :, 1:], axis=2), ax)).max()
        ),
    }


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    result = {
        "source": digest(Path(__file__)),
        "geometry": digest(CAD / "geometry.json"),
        "solver": pyamg.__version__,
    }
    for h in (10, 5):
        for fans in (1, 4):
            result[f"{h}mm-{fans}"] = solve(h, fans == 4)
    result["planes"] = {p.name: digest(p) for p in OUT.glob("plane-*.npy")}
    (OUT / "fields.json").write_text(json.dumps(result, indent=2) + "\n")
