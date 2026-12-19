"""SC-01 H1 finished skin, displacement and reduced loads in forward/port/up SI.

One family of closed cubic waterlines drives the numerical quadrature and CAD.
The z interpolant between stations is PCHIP for studies. SolidCraft fits its
own loft through the stations, so its enclosed volume is checked independently.
"""

import hashlib
import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.interpolate import BSpline, PchipInterpolator
from scipy.optimize import brentq

from ..model.runtime import ROOT, REVISION, model_snapshot
from ..science import science_model

DIMS = "length beam deck depth span aft rootChord rootWidth toeWidth setback".split()
SHAPE = (
    DIMS[:-1]
    + """ sweepDeg labX labBottom labLength labWidth clearance waterDensity
ballastDensity ballastKg ballastHeight skinKgM2 structureKg rigKg rigZ labZ machineryZ
machineryTravel sail aspect mast rudder rudderSpan arm beamStep spanStep sweepStepDeg""".split()
)
LOAD = "equipmentKg labKg usableWh reserveWh averageW".split()
C1_MASS = "fixedKg mastDriveKg steeringKg fixedZ driveZ printedKg pumpGrowthKg".split()
AXES = ("beam", "span", "sweepDeg")
KNOTS = np.r_[np.zeros(4), 1, 2, 3, 4, np.full(4, 5)]
# Aft, round run into the maximum beam, fine entrance and rounded stem.
CONTROL = np.array(
    [
        [0, 0],
        [0, 0.39],
        [0.135, 0.8],
        [0.4, 1.085],
        [0.68, 0.845],
        [0.86, 0.37],
        [1, 0.065],
        [1, 0],
    ]
)
CURVE = BSpline(KNOTS, CONTROL, 3)
CONTROL[:, 1] /= CURVE(brentq(lambda t: CURVE(t, 1)[1], 1, 3))[1]
CURVE = BSpline(KNOTS, CONTROL, 3)


def baseline():
    """Read only the live sail installation. Capture the actual native parse inputs."""
    model = science_model()
    p = {key: float(model.eval("BlueDogScience::vessel.hull." + key)) for key in SHAPE}
    p.update(
        {key: float(model.eval("BlueDogScienceHull::study." + key)) for key in LOAD}
    )
    p.update({k: float(model.eval("BlueDogChassis::allowance." + k)) for k in C1_MASS})
    if not np.isclose(
        model.eval("BlueDogScienceBudget::sail.beforeSkinKg"),
        sum(
            p[k] for k in ("equipmentKg", "labKg", "structureKg", "rigKg", "ballastKg")
        ),
    ):
        raise ValueError("C1 mass account does not match the sail installation")
    sources = {
        Path(name).relative_to(ROOT).as_posix(): hashlib.sha256(
            source.encode()
        ).hexdigest()
        for name, source in model_snapshot(model)
    }
    return p, dict(
        runtime=REVISION,
        sources=sources,
        driver=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    )


def variant(base, index):
    """Return a point in the native beam/span/sweep grid, in that order."""
    if len(index) != 3 or any(i not in (-1, 0, 1) for i in index):
        raise ValueError("Choose three grid indices from -1, 0, 1")
    return base | {
        axis: base[axis] + i * base[step]
        for axis, i, step in zip(
            AXES, index, ["beamStep", "spanStep", "sweepStepDeg"], strict=True
        )
    }


def stations(d):
    """Linear map of ten lengths to rows of z, stern x, bow x, full width.

    The same map applied to basis vectors gives the native CAD expressions.
    The increasing forefoot slope blends the straight after edge into the hull.
    """
    length, beam, deck, depth, span, aft, chord, root, toe, setback = d
    rows = []
    for u in (0, 0.25, 0.50, 0.75, 0.90, 1):
        rows.append(
            (
                -depth - (1 - u) * span,
                aft,
                aft + chord - setback * (1 - 0.6 * u - 0.4 * u * u),
                toe + (root - toe) * u,
            )
        )
    for t, a, b, w in (
        (0.055, 0.04, 0.083, 0.06),
        (0.14, 0.25, 0.31, 0.25),
        (0.25, 0.59, 0.62, 0.56),
        (0.4, 0.83, 0.83, 0.78),
        (0.58, 0.945, 0.935, 0.91),
        (0.78, 0.986, 0.98, 0.975),
        (1, 1, 1, 1),
    ):
        rows.append(
            (
                t * (deck + depth) - depth,
                aft * (1 - a) - a * length / 2,
                (aft + chord) * (1 - b) + b * length / 2,
                root * (1 - w) + beam * w,
            )
        )
    return np.array(rows)


def dimensions(p):
    """Resolve sweep to an aft setback in metres."""
    return [p[k] for k in DIMS[:-1]] + [p["span"] * np.tan(np.deg2rad(p["sweepDeg"]))]


def plan(t):
    """Normalized half-waterline coordinates from stern to bow."""
    return CURVE(t)


def gauss(a, b, n):
    """Nodes and weights on each interval, flattened together in ascending order."""
    x, w = np.polynomial.legendre.leggauss(n)
    mid = np.atleast_1d((b + a) / 2)[:, None]
    scale = np.atleast_1d((b - a) / 2)[:, None]
    return (mid + x * scale).ravel(), (w * scale).ravel()


U, W = gauss(np.arange(5), np.arange(1, 6), 8)
X, Y = plan(U).T
DA = W * CURVE(U, 1)[:, 0] * Y
CP = DA.sum()
XC = DA @ X / CP
SX = np.sqrt(DA @ (X - XC) ** 2 / CP)
SY = np.sqrt(DA @ Y**2 / (12 * CP))


def rings(lines, z, n=80):
    """Return closed skin samples without repeating the seam, metres [z,vertex,xyz]."""
    a, b, w = lines(z).T[:, :, None]
    x, y = plan(np.linspace(0, 5, n + 1)).T
    x = np.r_[x, x[-2:0:-1]]
    y = np.r_[y, -y[-2:0:-1]]
    return np.stack(
        [a + (b - a) * x, w * y / 2, np.broadcast_to(z[:, None], (len(z), len(x)))],
        axis=-1,
    )


def skin(lines, n):
    """Centroids and areas of shell facets, including the deck and flat sole."""
    z = np.unique(
        np.concatenate([np.linspace(a, b, n + 1) for a, b in zip(lines.x, lines.x[1:])])
    )
    r = rings(lines, z, n * 10)
    s = np.roll(r, -1, axis=1)
    pts = []
    for a, b, c in [
        (r[:-1], s[:-1], s[1:]),
        (r[:-1], s[1:], r[1:]),
        (r[[0, -1]], s[[0, -1]], r[[0, -1]].mean(axis=1, keepdims=True)),
    ]:
        pts.append(
            (
                ((a + b + c) / 3).reshape(-1, 3),
                np.linalg.norm(np.cross(b - a, c - a), axis=-1).ravel() / 2,
            )
        )
    return tuple(np.concatenate(x) for x in zip(*pts))


def layers(lines, lid, order=5):
    """Integrate horizontal sections up to lid. Return z, weights, area, centroid x and RMS half-spreads."""
    edges = np.r_[lines.x[lines.x < lid], lid]
    z, dz = gauss(edges[:-1], edges[1:], order)
    a, b, w = lines(z).T
    return z, dz, CP * (b - a) * w, a + XC * (b - a), SX * (b - a), SY * w


def clearance(p, lines):
    """Minimum transverse surplus per side for the expanded top-loading box."""
    c = p["clearance"]
    a, b, w = lines(np.linspace(p["labBottom"] - c, lines.x[-1], 121)).T
    u = (p["labX"] + np.array([-1, 1])[:, None] * (p["labLength"] / 2 + c) - a) / (
        b - a
    )
    t = np.linspace(0, 5, 1001)
    x, y = plan(t).T
    return float(
        np.min(w * np.interp(u, x, y, left=0, right=0) / 2) - p["labWidth"] / 2 - c
    )


def ballast(p, lines):
    """Volume and centroid of the available toe liner, uniformly part-filled by mass.

    Deduct an axis-aligned inset, not a manufacturing allowance normal to the skin.
    """
    c = p["clearance"]
    z, dz = gauss(lines.x[0] + c, lines.x[0] + p["ballastHeight"], 32)
    a, b, w = lines(z).T[:, :, None]
    x = a + (b - a) * X
    width = np.maximum(0, w * Y - 2 * c)
    dv = (
        dz[:, None]
        * width
        * (b - a)
        * W
        * CURVE(U, 1)[:, 0]
        * ((x > a + c) & (x < b - c))
    )
    return float(dv.sum() * p["ballastDensity"]), np.array(
        [(x * dv).sum(), 0, (z[:, None] * dv).sum()]
    ) / dv.sum()


def strips(count=16):
    """Quadrature from keel centreline to one rail, mirrored by the plant.

    At each transverse ordinate intersect the cubic waterline on both sides
    of maximum beam. Weight by chord. Return [area fraction per half,
    standardized y, standardized x centre, standardized x half-spread].
    Recenter the discrete rule and normalize both second moments to preserve
    the integrated moments of each band exactly.
    """
    peak = brentq(lambda t: CURVE(t, 1)[1], 1, 3)
    y = (np.arange(count) + 0.5) / count

    def intercept(level, start, end):
        t = brentq(lambda u: CURVE(u)[1] - level, start, end)
        return CURVE(t)[0]

    a = np.array([intercept(v, 0, peak) for v in y])
    b = np.array([intercept(v, peak, 5) for v in y])
    weight = (b - a) / sum(b - a)
    center = (a + b) / 2
    center -= center @ weight
    spread = (b - a) / np.sqrt(12)
    std = np.sqrt(weight @ (spread**2 + center**2))
    return np.column_stack(
        [weight, y / np.sqrt(weight @ y**2), center / std, spread / std]
    ).tolist()


def band_model(lines, wl):
    """Moment-matched horizontal bands, relative to loaded water.

    Split at the equilibrium plane, bisect each station interval. Preserve area,
    x moment and both transverse and longitudinal second moments in each band.
    """
    z = np.unique(np.r_[lines.x, wl])
    z = np.sort(np.r_[z, (z[1:] + z[:-1]) / 2])
    x, dz = gauss(z[:-1], z[1:], 5)
    a, b, w = lines(x).T
    dx = b - a
    v = CP * dx * w * dz

    def total(q):
        return q.reshape(-1, 5).sum(axis=1)

    vol = total(v)
    center = a + XC * dx
    mean = total(v * center) / vol
    sx = np.sqrt(total(v * ((SX * dx) ** 2 + center**2)) / vol - mean**2)
    sy = np.sqrt(total(v * (SY * w) ** 2) / vol)
    return np.column_stack(
        [z[:-1] - wl, z[1:] - wl, vol / np.diff(z), mean, sx, sy]
    ).tolist()


def evaluate(p, n=8, *, installation=()):
    """Evaluate upright equilibrium by moving the non-lab equipment group in x.

    Return a JSON-compatible study record. Raise on invalid dimensions, lost
    volume, or an undefined loading. Optional signed (kg, x m, z m) changes
    use the construction datum and precede trim and inertia calculation.
    Negative margins are retained for trades.
    """
    if (
        set(p) != set(SHAPE + LOAD + C1_MASS)
        or not np.isfinite(list(p.values())).all()
        or any(
            p[k] <= 0
            for k in p
            if k not in ("aft", "labBottom", "labX", "labZ", "machineryZ", "mast")
        )
        or not 0 < p["sweepDeg"] < 90
        or not p["labBottom"] <= p["labZ"] < p["deck"]
    ):
        raise ValueError("Invalid H1 dimensions or loading")
    if abs(p["fixedKg"] + p["mastDriveKg"] + p["steeringKg"] - p["structureKg"]) > 1e-9:
        raise ValueError("Inconsistent C1 structure and drive mass")
    table = stations(dimensions(p))
    z, a, b, w = table.T
    if (
        (np.diff(z) <= 0).any()
        or (np.diff(a) > 0).any()
        or (np.diff(b) < 0).any()
        or (np.diff(w) < 0).any()
        or (b - a <= w).any()
        or z[0] + p["ballastHeight"] >= p["labBottom"] - p["clearance"]
    ):
        raise ValueError("Reversed section or overlapping internal envelopes")
    lines = PchipInterpolator(z, table[:, 1:], extrapolate=False)
    xyz, area = skin(lines, n)
    cap, toe = ballast(p, lines)
    masses = np.r_[
        area * p["skinKgM2"],
        p["ballastKg"],
        p["fixedKg"],
        p["mastDriveKg"],
        p["steeringKg"],
        p["rigKg"],
        p["labKg"],
        p["equipmentKg"],
    ]
    points = np.vstack(
        [
            xyz,
            toe,
            [0, 0, p["fixedZ"]],
            [p["mast"], 0, p["driveZ"]],
            [-p["arm"], 0, p["driveZ"]],
            [p["mast"], 0, p["rigZ"]],
            [p["labX"], 0, p["labZ"]],
            [0, 0, p["machineryZ"]],
        ]
    )
    if installation:
        additions = np.asarray(installation, dtype=float)
        if (
            additions.shape != (len(installation), 3)
            or not np.isfinite(additions).all()
        ):
            raise ValueError("Invalid installation load")
        masses = np.r_[masses[:-1], additions[:, 0], masses[-1]]
        points = np.vstack(
            (
                points[:-1],
                np.column_stack(
                    (additions[:, 1], np.zeros(len(additions)), additions[:, 2])
                ),
                points[-1],
            )
        )
    mass = masses.sum()
    volume = mass / p["waterDensity"]

    def displaced(h):
        _, dz, s, *_ = layers(lines, h)
        return dz @ s

    enclosed = displaced(z[-1])
    if not displaced(-p["depth"]) < volume < enclosed:
        raise ValueError("No waterline between keel shoulder and deck")
    wl = brentq(lambda h: displaced(h) - volume, -p["depth"], z[-1], xtol=1e-13)
    h, dz, s, cx, _, _ = layers(lines, wl)
    lcb = (s * dz) @ cx / volume
    kb = (s * dz) @ h / volume - wl
    trim = (mass * lcb - masses @ points[:, 0]) / p["equipmentKg"]
    points[-1, 0] = trim
    cg = masses @ points / mass
    var = masses @ (points - cg) ** 2 / mass
    cg[1] = 0.0
    cg[2] -= wl
    stern, bow, width = lines(wl)
    wp = CP * (bow - stern) * width
    gm = kb + wp * (SY * width) ** 2 / volume - cg[2]
    keel_z, weights = gauss(z[:5], z[1:6], 6)
    xa, xb, _ = lines(keel_z).T
    da = weights * (xb - xa)
    margins = dict(
        labSideM=clearance(p, lines),
        ballastKg=cap - p["ballastKg"],
        trimTravelM=p["machineryTravel"] - abs(trim),
        initialGMm=gm,
    )
    if not np.isfinite(list(margins.values())).all():
        raise ValueError("Non-finite H1 screening result")
    return dict(
        massKg=mass,
        skinKg=area.sum() * p["skinKgM2"],
        futurePumpMassKg=mass + p["pumpGrowthKg"],
        volumeM3=volume,
        enclosedM3=enclosed,
        skinM2=area.sum(),
        waterlineM=wl,
        draftM=wl - z[0],
        freeboardM=z[-1] - wl,
        waterplaneM2=wp,
        cgM=cg.tolist(),
        cbM=[lcb, 0, kb],
        inertiaRadiiM=np.sqrt(var.sum() - var).tolist(),
        equipmentXM=trim,
        ballastCenterM=toe.tolist(),
        keelM2=da.sum(),
        keelXM=da @ ((xa + xb) / 2) / da.sum(),
        keelZM=da @ keel_z / da.sum() - wl,
        margins=margins,
        screened=all(v >= 0 for v in margins.values()),
        stationsM=table.tolist(),
        bands=band_model(lines, wl),
        strips=strips(),
    )


def grid(base):
    """Screen the native 3×3×3 grid without changing the parent selection."""
    for index in product((-1, 0, 1), repeat=3):
        p = variant(base, index)
        r = evaluate(p)
        yield dict(
            index=index,
            **{k: p[k] for k in AXES},
            **{k: r[k] for k in ("massKg", "skinM2", "draftM", "keelM2", "screened")},
            **r["margins"],
        )
