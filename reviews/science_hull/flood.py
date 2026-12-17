"""Bound the passive displacement available after loss of the main bay.

Use the recorded dry mass and lost-buoyancy method. Ignore the volumes of
everything inside the damaged bay except the proposed sealed lower keel.
No pump, roll, trapped air, transient flow, failure propagation or recovery
credit. A moment-balanced pitch can still immerse the deck.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

from tools.boat_analysis.geometry import science_hull as hull


def screen(data, cap, order=16):
    """Return end/keel volumes and a near-upright longitudinal equilibrium, if bracketed.

    A plane z = level + slope*x clips the buoyant sections. Positive slope
    means bow down. Coordinates and reported clearances are SI unless marked.
    """
    p, c, r = data["inputs"], data["chassis"], data["geometry"]
    st = np.asarray(r["stationsM"])
    lines = PchipInterpolator(st[:, 0], st[:, 1:])
    t = np.linspace(0, 5, 4001)
    x, y = hull.plan(t).T
    area = cumulative_trapezoid(y, x, initial=0)
    moment = cumulative_trapezoid(x * y, x, initial=0)
    L = p["length"] / 2
    aft, bow = c["sternX"], c["bowX"]
    gx, _, gz = r["cgM"]
    gz += r["waterlineM"]
    target = r["massKg"] / p["waterDensity"]
    nodes, weights = np.polynomial.legendre.leggauss(order)

    def integrate(level, slope):
        stop = min(p["deck"], level + abs(slope) * L)
        if stop <= st[0, 0]:
            return np.zeros(3)
        cuts = np.unique(
            np.clip(
                np.r_[st[:, 0], cap, level + slope * np.array([-L, aft, bow, L])],
                st[0, 0],
                stop,
            )
        )
        scale = np.diff(cuts)[:, None] / 2
        z = (cuts[:-1, None] + scale * (nodes + 1)).ravel()
        dz = (scale * weights).ravel()
        a, b, w = lines(z).T
        span = b - a
        left, right = a, b
        if slope > 0:
            left = np.maximum(a, (z - level) / slope)
        elif slope < 0:
            right = np.minimum(b, (z - level) / slope)

        def cut(lo, hi):
            lo = np.clip((lo - a) / span, 0, 1)
            hi = np.maximum(lo, np.clip((hi - a) / span, 0, 1))
            da = np.interp(hi, x, area) - np.interp(lo, x, area)
            dm = np.interp(hi, x, moment) - np.interp(lo, x, moment)
            return da, dm

        da, dm = cut(left, right)
        gap, m_gap = cut(np.maximum(left, aft), np.minimum(right, bow))
        da -= np.where(z > cap, gap, 0)
        dm -= np.where(z > cap, m_gap, 0)
        dv = dz * w * span * da
        return np.array([dv.sum(), dv @ a + (dz * w * span**2) @ dm, dv @ z])

    full = integrate(p["deck"], 0)[0]
    _, dz, s, *_ = hull.layers(lines, cap, order)
    out = dict(
        capM=cap,
        keelL=1000 * float(dz @ s),
        enclosedL=full * 1000,
        volumeExcessL=(full - target) * 1000,
    )
    if full <= target:
        return out | dict(status="insufficient sealed volume")

    def balance(slope):
        level = brentq(
            lambda z: integrate(z, slope)[0] - target,
            st[0, 0] - L * abs(slope),
            p["deck"] + L * abs(slope),
        )
        volume, mx, mz = integrate(level, slope)
        return (mx / volume - gx) + slope * (mz / volume - gz), level

    out["levelTrimClearanceMm"] = 1000 * (p["deck"] - balance(0)[1])
    if balance(-0.5)[0] * balance(0.5)[0] > 0:
        return out | dict(status="no pitch bracket within 26.6 degrees")
    slope = brentq(lambda k: balance(k)[0], -0.5, 0.5)
    residual, level = balance(slope)
    heights = (
        1000 * (p["deck"] - level - slope * np.array([-L, L])) / np.hypot(1, slope)
    )
    return out | dict(
        status="pitch root only",
        pitchBowDownDeg=np.rad2deg(np.arctan(slope)),
        sternMm=heights[0],
        bowMm=heights[1],
        armResidualM=residual,
        volumeResidualM3=integrate(level, slope)[0] - target,
    )


def run(folder, trial_bow_mm=None, trial_cad=None):
    """Verify candidate and driver identity and return both quadrature orders."""
    source = folder / "candidate.json"
    manifest = json.loads((folder / "provenance.json").read_text())
    data = json.loads(source.read_text())

    def sha(f):
        return hashlib.sha256(f.read_bytes()).hexdigest()

    if (
        sha(source) != manifest["artifacts"]["candidate.json"]
        or sha(Path(hull.__file__)) != data["native"]["driver"]
        or data["fingerprint"] != manifest["fingerprint"]
    ):
        raise ValueError("Changed hull input")
    p = data["inputs"]
    cases = {
        "ballast pocket only": -p["depth"] - p["span"] + p["ballastHeight"],
        "up to lab clearance": p["labBottom"] - p["clearance"],
    }
    result = dict(
        fingerprint=data["fingerprint"],
        runtime=manifest["runtime"],
        candidateSha=sha(source),
        driver=sha(Path(__file__)),
        cases={k: [screen(data, v, n) for n in [16, 32]] for k, v in cases.items()},
    )
    if trial_bow_mm is not None:
        from tools.boat_analysis.geometry import chassis

        c = data["chassis"] | dict(bowX=trial_bow_mm / 1000)
        if c["bowX"] - c["web"] / 2 - c["foreFrameX"] < 3 * c["padLength"]:
            raise ValueError("Forward rail pads would interfere")
        trial = data | dict(chassis=c)
        chassis.layout(p, c, data["geometry"])
        result["trial"] = dict(
            bowXmm=trial_bow_mm,
            assumption="Position sensitivity only. Hold dry mass and CG fixed.",
            chassisDriver=sha(Path(chassis.__file__)),
            cases={
                k: [screen(trial, v, n) for n in [16, 32]] for k, v in cases.items()
            },
        )
        if trial_cad:
            trial_cad.mkdir(parents=True, exist_ok=False)
            report = chassis.build(p, c, data["geometry"], trial_cad)
            result["trial"]["geometryKg"] = report["modeledKg"]
            result["trial"]["artifacts"] = {
                f.name: sha(f) for f in trial_cad.iterdir() if f.is_file()
            }
            (trial_cad / "sensitivity.json").write_text(
                json.dumps(result, indent=2, allow_nan=False)
            )
    elif trial_cad:
        raise ValueError("Supply the trial wall position")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--trial-bow-mm", type=float)
    parser.add_argument("--trial-cad", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            run(args.folder, args.trial_bow_mm, args.trial_cad),
            indent=2,
            allow_nan=False,
        )
    )
