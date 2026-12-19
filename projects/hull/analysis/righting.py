"""SC-01 quasi-static heave and trim equilibrium through a roll.

SI internally. Clip oriented surface triangles at the waterplane. The apex
of every signed tetrahedron lies on that plane, so closing faces contribute
zero. Lost buoyancy removes freely communicating compartments at every angle.
There is no trapped-air, wave, flooding-rate, pump or dynamic recovery model.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq, root

from tools.boat_analysis.geometry import science_hull as hull
from . import flood


def loft(rings):
    """Triangulate counterclockwise XY rings in ascending z, with both caps."""
    r = np.array(rings)
    s = np.roll(r, -1, axis=1)
    a, b, c, d = r[:-1], s[:-1], s[1:], r[1:]
    # Mirror the diagonal choice across the centreline of each hull ring.
    if np.allclose(r[:, :, 0], r[:, ::-1, 0]):
        half = r.shape[1] // 2
        a, b, c, d = [x.copy() for x in (a, b, c, d)]
        a[:, half:], b[:, half:], c[:, half:], d[:, half:] = [
            x[:, half:].copy() for x in (b, c, d, a)
        ]
    triangles = [np.stack(q, axis=-2).reshape(-1, 3, 3) for q in ((a, b, c), (a, c, d))]
    for i in (0, -1):
        cap = np.stack([np.broadcast_to(r[i].mean(0), r[i].shape), r[i], s[i]], axis=1)
        triangles.append(cap if i else cap[:, ::-1])
    return np.concatenate(triangles)


def surfaces(data, n):
    """Return disjoint credited spaces or the entire intact loft, in m.

    n subdivisions per station interval, 10n along a half-waterline.
    Straight transverse cuts include both corners at every height.
    """
    p, c, r = data["inputs"], data["chassis"], data["geometry"]
    st = np.array(r["stationsM"])
    lines = PchipInterpolator(st[:, 0], st[:, 1:])
    u = np.linspace(0, 1, 10 * n + 1)
    t = np.linspace(0, 5, 10001)
    ref = hull.plan(t)[:, 0]

    def part(low, high, left=None, right=None):
        cuts = np.unique(np.clip(np.r_[st[:, 0], low, high], low, high))
        heights = np.r_[
            np.linspace(cuts[:-1], cuts[1:], n, endpoint=False).T.ravel(), high
        ]
        rings = []
        for z, (a, b, w) in zip(heights, lines(heights)):
            start = 0 if left is None else np.interp((left - a) / (b - a), ref, t)
            end = 5 if right is None else np.interp((right - a) / (b - a), ref, t)
            x, y = hull.plan(start + (end - start) * u).T
            x = a + x * (b - a)
            # Eliminate roundoff along the cut plane and at the pointed ends.
            if left is not None:
                x[0] = left
            if right is not None:
                x[-1] = right
            rings.append(
                np.column_stack(
                    (
                        np.r_[x, x[::-1]],
                        w / 2 * np.r_[-y, y[::-1]],
                        np.full(2 * len(x), z),
                    )
                )
            )
        return loft(rings)

    def end_space(at, bow):
        low = brentq(lambda z: lines(z)[int(bow)] - at, st[0, 0], st[-1, 0])
        if low < c["capTop"]:
            raise ValueError("Cut crosses sealed lower keel")
        return part(low, st[-1, 0], **({"left": at} if bow else {"right": at}))

    span = np.sqrt(p["sail"] * p["aspect"])
    chord = p["sail"] / span
    ang = np.arange(40 * n) * 2 * np.pi / (40 * n)
    # Locked fore-aft, centre on the mast. Simple constant elliptical section.
    wing = loft(
        [
            np.column_stack(
                (
                    p["mast"] + chord / 2 * np.cos(ang),
                    chord / 2 * c["wingThicknessRatio"] * np.sin(ang),
                    np.full(len(ang), z),
                )
            )
            for z in (p["deck"], p["deck"] + span)
        ]
    )
    return dict(
        intact=part(st[0, 0], st[-1, 0]),
        keel=part(st[0, 0], c["capTop"]),
        stern=end_space(c["sternX"], False),
        peak=end_space(c["endX"], False),
        bow=end_space(c["bowX"], True),
        wing=wing,
    )


class Body:
    """Signed volume and first moments of one or more closed triangle meshes."""

    def __init__(self, *pieces):
        t = np.concatenate(pieces)
        area = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) / 6
        keep = np.linalg.norm(area, axis=1) > 1e-18
        self.area = area[keep]
        self.v, self.ids = np.unique(
            t[keep].reshape(-1, 3), axis=0, return_inverse=True
        )
        self.ids = self.ids.reshape(-1, 3)
        self.sums = t[keep].sum(axis=1)
        self.const = np.einsum("ij,ij->i", self.area, t[keep, 0])
        self.volume = self.const.sum()

    def plane(self, up):
        """Project once per orientation. Return a function of water level."""
        heights = np.einsum("ij,j->i", self.v, up)
        x, y, z = heights[self.ids.T]
        lo = np.minimum(np.minimum(x, y), z)
        hi = np.maximum(np.maximum(x, y), z)
        factor = np.einsum("ij,j->i", self.area, up)

        def wet(h, moments=False):
            full = hi <= h
            vol = self.const - h * factor
            total = np.sum(vol, where=full)
            cut = np.flatnonzero((lo < h) & ~full)
            corners = self.ids[cut]
            depth = h - heights[corners]
            # One vertex on the minority side. Add its small wet triangle
            # or subtract its small dry one from the full triangle.
            positive = depth > 0
            two = positive.sum(1) == 2
            i = np.argmax(positive != two[:, None], axis=1)
            rows = np.arange(len(i))
            a, b, c = (depth[rows, (i + k) % 3] for k in range(3))
            t = a / (a - b)
            u = a / (a - c)
            small = vol[cut] * t * u * np.where(two, -1, 1)
            total += small.sum() + vol[cut[two]].sum()
            if not moments:
                return total

            def moment(weights, points):
                return np.einsum("i,ij->j", weights, points)

            v, w, q = (self.v[corners[rows, (i + k) % 3]] for k in range(3))
            vertices = 3 * v + t[:, None] * (w - v) + u[:, None] * (q - v)
            first = (
                moment(vol * full, self.sums)
                + moment(vol[cut[two]], self.sums[cut[two]])
                + moment(small, vertices)
            )
            return total, (first + h * up * total) / 4

        return wet, heights.min(), heights.max()


def attitude(body, target, cg, roll, seed=None):
    """Balance vertical force and pitch. Reject unstable or missing trim.

    Roll and returned pitch in degrees, positive pitch bow-down. GZ is
    restoring torque about the longitudinal axis divided by weight.
    """
    s, c = np.sin(np.deg2rad(roll)), np.cos(np.deg2rad(roll))

    def sample(pitch, level=None):
        a, b = np.cos(pitch), np.sin(pitch)
        up = np.array([-b, a * s, a * c])
        wet, bottom, top = body.plane(up)
        if level is None:
            level = brentq(lambda h: wet(h) - target, bottom, top, xtol=1e-11)
        vol, m = wet(level, True)
        arm = m / target - cg
        residual = arm @ np.array([a, b * s, b * c])
        return dict(
            levelM=level,
            pitchDeg=np.rad2deg(pitch),
            gzM=arm[2] * s - arm[1] * c,
            forceError=(vol - target) / target,
            pitchErrorM=residual,
            potentialM=-arm @ up,
        )

    def eq(x):
        row = sample(*x)
        return (row["pitchErrorM"], row["forceError"])

    if seed is None:
        seed = sample(0)
    sol = root(eq, [np.deg2rad(seed["pitchDeg"]), seed["levelM"]], tol=1e-9)

    def certify(row):
        if (
            abs(row["pitchDeg"]) >= 89.999
            or abs(row["pitchErrorM"]) > 1e-7
            or abs(row["forceError"]) > 1e-7
        ):
            return False
        t = np.deg2rad(row["pitchDeg"])
        row["pitchSlopeM"] = (
            sample(t + 0.0002)["pitchErrorM"] - sample(t - 0.0002)["pitchErrorM"]
        ) / 0.0004
        return row["pitchSlopeM"] > 0

    row = sample(*sol.x)
    if not certify(row):
        # A previous branch may disappear. Search for stable pitch roots.
        grid = np.deg2rad(np.linspace(-89.99, 89.99, 37))

        def error(t):
            return sample(t)["pitchErrorM"]

        values = [error(t) for t in grid]
        choices = []
        for j, (f, g) in enumerate(zip(values, values[1:])):
            if f <= 0 < g:
                r = sample(brentq(error, grid[j], grid[j + 1]))
                if certify(r):
                    choices.append(r)
        if not choices:
            raise ValueError(f"No stable pitch at roll {roll}")
        row = min(choices, key=lambda r: abs(r["pitchDeg"] - seed["pitchDeg"]))
        row["bracketedRootsDeg"] = [r["pitchDeg"] for r in choices]
    return dict(rollDeg=float(roll), **row)


def sweep(data, pieces, load, rig, angles, seeds=None):
    """Trace a stable-pitch branch. Refine roll zeroes between samples."""
    p, c, r = data["inputs"], data["chassis"], data["geometry"]
    mass = r["massKg"]
    cg = np.array(r["cgM"]) + [0, 0, r["waterlineM"]]
    selected = {
        "intact": ["intact"],
        "main": ["stern", "bow", "keel"],
        "openKeel": ["stern", "bow"],
        "openSteering": ["peak", "bow", "keel"],
    }[load].copy()
    if rig == "sealed":
        selected.append("wing")
    elif rig == "retained":
        m = c["retainedWingWaterKg"]
        cg = (mass * cg + m * np.array([p["mast"], 0, p["rigZ"]])) / (mass + m)
        mass += m
    elif rig != "vented":
        raise ValueError("Unknown wing")
    body = Body(*(pieces[k] for k in selected))
    target = mass / p["waterDensity"]
    result = dict(
        load=load,
        rig=rig,
        massKg=mass,
        cgM=cg.tolist(),
        fullL=body.volume * 1000,
        excessL=(body.volume - target) * 1000,
    )
    if target >= body.volume:
        return result | dict(status="insufficient displacement")
    if seeds is not None:
        result["equilibria"] = equilibria(body, target, cg, seeds)
    rows = []
    missing = []
    crossings = []
    for angle in angles:
        last = rows[-1] if rows else None
        try:
            row = attitude(body, target, cg, angle, last)
        except ValueError as e:
            if not str(e).startswith("No stable pitch"):
                raise
            missing.append(angle)
            continue
        if (
            last
            and not missing
            and angle < 180
            and last["rollDeg"] > 0
            and row["gzM"] * last["gzM"] < 0
        ):

            def residual(x):
                return attitude(body, target, cg, x, last)["gzM"]

            zero = brentq(residual, last["rollDeg"], angle, xtol=1e-6)
            at = attitude(body, target, cg, zero, last)
            if abs(at["gzM"]) > 1e-6:
                raise ValueError("Trim branch discontinuity")
            crossings.append(at | dict(stable=last["gzM"] < 0))
        rows.append(row)
    first = rows[0]
    pitch = np.deg2rad(first["pitchDeg"])
    clearance = p["deck"] * np.cos(pitch) - first["levelM"]
    dz = np.sin(pitch) * p["length"] / 2
    return result | dict(
        status="incomplete pitch branch" if missing else "static samples",
        missingPitchDeg=missing,
        curve=rows,
        zeros=crossings,
        sternMm=1000 * (clearance + dz),
        bowMm=1000 * (clearance - dz),
        uprightSlopeM=rows[1]["gzM"] / np.deg2rad(rows[1]["rollDeg"]),
        invertedStable=bool(rows[-2]["gzM"] < 0)
        if rows[-1]["rollDeg"] == 180
        else None,
        peak=max(rows, key=lambda q: q["gzM"]),
        maxPitchStepDeg=max(abs(np.diff([q["pitchDeg"] for q in rows]))),
    )


def equilibria(body, target, cg, seeds):
    """Search freely floating attitudes in local tangent coordinates.

    Parameterize the up vector in the hemisphere around each seed.
    Eigenvalues of the reduced potential Hessian include free heave
    and roll/pitch coupling. This finite search cannot prove completeness.
    """
    found = []
    for pole in seeds:
        pole = np.asarray(pole)
        tangent = np.cross(pole, np.eye(3)[np.argmin(abs(pole))])
        tangent /= np.linalg.norm(tangent)
        basis = np.array([tangent, np.cross(pole, tangent)])

        def state(q, h=None):
            n = pole + q @ basis
            n /= np.linalg.norm(n)
            wet, low, high = body.plane(n)
            if h is None:
                h = brentq(lambda x: wet(x) - target, low, high, xtol=1e-11)
            v, m = wet(h, True)
            arm = cg - m / target
            return (
                n,
                h,
                np.r_[basis @ (arm - n * (arm @ n)), (v - target) / target],
                arm @ n,
            )

        def residual(x):
            return state(x[:2], x[2])[2]

        solution = root(residual, [0, 0, state(np.zeros(2))[1]], tol=1e-9)
        if np.linalg.norm(solution.x[:2]) > 2 or np.linalg.norm(solution.fun) > 1e-7:
            continue
        n, h, error, potential = state(solution.x[:2])
        if any(np.linalg.norm(n - r["up"]) < 1e-5 for r in found):
            continue
        pole = n
        tangent = np.cross(pole, np.eye(3)[np.argmin(abs(pole))])
        tangent /= np.linalg.norm(tangent)
        basis = np.array([tangent, np.cross(pole, tangent)])
        step = 0.0002
        stiffness = np.array(
            [
                (state(q)[2][:2] - state(-q)[2][:2]) / (2 * step)
                for q in np.eye(2) * step
            ]
        )
        values = np.linalg.eigvalsh((stiffness + stiffness.T) / 2)
        found.append(
            dict(
                up=n.tolist(),
                levelM=h,
                potentialM=potential,
                tiltDeg=np.rad2deg(np.arccos(np.clip(n[2], -1, 1))),
                rollDeg=np.rad2deg(np.arctan2(n[1], n[2])),
                pitchDeg=-np.rad2deg(np.arcsin(n[0])),
                principalSlopesM=values.tolist(),
                residual=np.linalg.norm(error),
                stable=bool(min(values) > 0),
            )
        )
    return sorted(found, key=lambda r: r["tiltDeg"])


def starts():
    """Include the poles, axial rotations and oblique heeling directions."""
    for angle in np.deg2rad(np.arange(0, 181, 30)):
        for az in np.deg2rad(
            np.arange(0, 360, 45) if abs(np.sin(angle)) > 1e-6 else [0]
        ):
            yield np.array(
                [np.sin(angle) * np.cos(az), np.sin(angle) * np.sin(az), np.cos(angle)]
            )


def run(folder):
    """Verify source identities, compare two mesh densities and retain all rows."""
    reference = flood.run(folder)
    data = json.loads((folder / "candidate.json").read_text())
    out = {k: reference[k] for k in ("candidateSha", "runtime", "fingerprint")}
    out["driver"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    out["uprightReference"] = reference["cases"]["up to lab clearance"][-1]
    audit = folder / "chassis.json"
    out["cadSha"] = hashlib.sha256(audit.read_bytes()).hexdigest()
    if (
        out["cadSha"]
        != json.loads((folder / "provenance.json").read_text())["artifacts"][
            "chassis.json"
        ]
    ):
        raise ValueError("Changed C1 CAD ledger")
    p = data["inputs"]
    # Replace only the moments already charged for the modeled PET-G.
    nominal = dict(
        printedKg=[0, 0, p["fixedZ"]],
        mastDriveKg=[p["mast"], 0, p["driveZ"]],
        steeringKg=[-p["arm"], 0, p["driveZ"]],
    )
    shift = (
        sum(
            b["massKg"] * (np.array(b["centerMm"]) / 1000 - nominal[b["account"]])
            for b in json.loads(audit.read_text())["parts"]
        )
        / data["geometry"]["massKg"]
    )
    out["cadShiftM"] = shift.tolist()
    out["meshes"] = {}
    for n in (3, 6):
        pieces = surfaces(data, n)
        cases = {}
        for load in ("openKeel", "openSteering", "intact", "main"):
            for rig in (
                ("vented",)
                if load.startswith("open")
                else ("vented", "retained", "sealed")
            ):
                key = load + "-" + rig
                seeds = (
                    starts()
                    if n == 3
                    else [x["up"] for x in out["meshes"][3][key].get("equilibria", [])]
                )
                cases[key] = sweep(
                    data, pieces, load, rig, [0, 1, *range(2, 180, 2), 179, 180], seeds
                )
                row = cases[key]
                print(
                    n,
                    key,
                    row["status"],
                    [
                        (round(q["tiltDeg"], 2), q["stable"])
                        for q in row.get("equilibria", [])
                    ],
                    flush=True,
                )
        r = data["geometry"]
        cg = np.array(r["cgM"]) + [0, 0, r["waterlineM"]] + shift
        out["asModeledEquilibria"] = equilibria(
            Body(pieces["stern"], pieces["bow"], pieces["keel"]),
            r["massKg"] / p["waterDensity"],
            cg,
            [row["up"] for row in cases["main-vented"]["equilibria"]],
        )
        out["meshes"][n] = cases
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    report = run(folder)
    (folder.parent / "righting.json").write_text(
        json.dumps(report, indent=2, allow_nan=False)
    )
