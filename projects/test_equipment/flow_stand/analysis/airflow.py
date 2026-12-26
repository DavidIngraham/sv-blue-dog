"""Couple proxy propeller curves to the W1F tunnel pressure budget.

All variables are SI except RPM and explicitly labelled millimetres. These
sensitivity cases are engineering hypotheses, not a fitted fan map or a
probability distribution. The shaft power comparison excludes electrical losses.
"""

import math
import json
from pathlib import Path
from functools import lru_cache
from urllib.request import urlopen
from importlib.metadata import version

import numpy as np
from scipy.optimize import brentq
from .air_field import CAD, OUT, digest, metrics
from projects.vessel.sensors.wind.analysis.down.firmware_inputs import ROOT, REVISION, load

APC = {
    "6x3": "04037d33d5903a96a9e5873277bce5d5bf4d03a0577aa44ff13a228412c1770b",
    "6x3F": "f2d73826fba0303c452dafa3df7baeccb3a02ee571bc05bfcd7c422ecec51ef9",
    "6x3R-RH": "26c8bb4ff669f4c0d3f4de62b70ca0d256faaeea4030d2439b4031815158c890",
}
RHO = 1.2
D = 0.1524
DISK = math.pi * D**2 / 4
BORE = math.pi * 0.174**2 / 4
LANE = 0.2**2
# Head retention, ring backflow Cd, two guard factors, bridge, mouth,
# excess lane losses incl. wall/contraction and head, four-way mixing.
CASES = {
    "lossy": (0.45, 0.70, 1.65, 0.65, 0.5, 0.55, 1.25),
    "middle": (0.70, 0.50, 1, 0.38, 0.25, 0.30, 0.80),
    "favourable": (0.95, 0.30, 0.55, 0.2, 0.10, 0.15, 0.63),
}
ANCHOR = (1300.0, 1.9, 0.0184)
CHECK = (1783.0, 3.8, 0.035)
GEM = "Gemfan proxy"
RATES = (4000, 6000, 8000, 10000, 12000, 15000, 18000, 20000)


@lru_cache
def curves(name):
    """Read APC J, Ct and Cp for each RPM, rejecting silent changes upstream."""
    if name == GEM:
        # Scale the closest APC racing profile at its corresponding
        # free-stream J. Recompute induced speed after rescaling thrust.
        src = curves("6x3R-RH")
        w, t, tau = ANCHOR
        n = w / (2 * math.pi)

        def ref(col):
            return np.interp(60 * n, list(src), [row[col][0] for row in src.values()])

        scale_t = t / (RHO * n * n * D**4 * ref(1))
        scale_p = tau * w / (RHO * n**3 * D**5 * ref(2))
        tables = {}
        for rpm, (phi, ct, cp) in src.items():
            j = phi - 2 * ct / (math.pi * phi)
            ct = ct * scale_t
            adv = (j + np.sqrt(j * j + 8 * ct / math.pi)) / 2
            assert np.all(np.diff(adv) > 0)
            tables[rpm] = (adv, ct, cp * scale_p)
        return tables
    path = OUT / (name + ".dat")
    if not path.exists():
        with urlopen(f"https://www.apcprop.com/files/PER3_{name}.dat", timeout=30) as r:
            path.write_bytes(r.read())
    if digest(path) != APC[name]:
        raise ValueError("Review updated APC table " + name)
    tables = {}
    for block in path.read_text().split("PROP RPM =")[1:]:
        rpm = int(block.split()[0])
        rows = []
        for line in block.splitlines():
            s = line.split()
            if len(s) == 15 and s[0][0].isdigit():
                rows.append([float(s[j]) for j in [1, 3, 4]])
        if rows:
            values = np.array(rows)
            j, ct, cp = values.T
            # Uniform open actuator disk, Vdisk = Vfree + Vi.
            phi = (j + np.sqrt(j * j + 8 * np.maximum(ct, 0) / math.pi)) / 2
            assert j[0] == 0 and len(rows) > 15 and np.all(np.diff(phi) > 0)
            tables[rpm] = (phi, np.maximum(ct, 0), cp)
    return tables


def point(
    name,
    rpm,
    count,
    scenario,
    porosity,
    conditioned=True,
    mix_override=None,
    *,
    equivalent_lane_k=None,
):
    """Find positive flow where all parallel fans see the same total pressure."""
    if count not in (1, 4) or not 2000 <= rpm <= 20000:
        raise ValueError("case outside study")
    head, cd, screen, bridge, mouth, lane, mix = CASES[scenario]
    # Two grids at cassette velocity. Exit kinetic energy is expended once.
    grid = screen * (1 - porosity) / porosity**2
    fan_k = 1 + 2 * grid + bridge + mouth
    if mix_override is not None:
        mix = mix_override
    lane_k = lane + (mix if count == 4 else 0)
    # Assumed aggregate honeycomb/screens K=3.2, referenced to the 400 inlet.
    if conditioned:
        lane_k += 3.2 / 16
    if equivalent_lane_k is not None:
        if count != 1 or not 0 < equivalent_lane_k < math.inf:
            raise ValueError("invalid parallel inlet resistance")
        lane_k = equivalent_lane_k
    n = rpm / 60
    lo = int(rpm // 1000) * 1000
    tables = curves(name)

    def state(u):
        q = u * LANE / count
        dp = 0.5 * RHO * (lane_k * u * u + fan_k * (q / BORE) ** 2)
        recirc = cd * (BORE - DISK) * math.sqrt(2 * dp / RHO)
        phi = (q + recirc) / (DISK * n * D)

        def lookup(k):
            a, ct, cp = tables[k]
            # Cap below static. No reliable prediction of stalled operation.
            return np.array(
                [np.interp(phi, a, ct, right=0), np.interp(phi, a, cp), a[0]]
            )

        frac = (rpm - lo) / 1000
        ct, cp, static = lookup(lo) * (1 - frac) + frac * lookup(lo + 1000)
        rise = head * ct * RHO * n * n * D**4 / DISK
        shaft = cp * RHO * n**3 * D**5 * count
        return rise - dp, dp, shaft, phi, static, recirc

    u = brentq(lambda x: state(x)[0], 0, 50)
    err, dp, shaft, phi, static, recirc = state(u)
    assert abs(err) < 1e-6 and 0 < dp * (u * LANE + count * recirc) < shaft
    return dict(
        mps=u,
        cfm=u * LANE * 2118.88,
        Pa=dp,
        shaft_W=shaft,
        phi=phi,
        static_phi=static,
        capped=bool(phi < static),
        fan_k=fan_k,
        lane_k=lane_k,
        tip_return_fraction=recirc / (u * LANE / count + recirc),
    )


def study():
    """Validate configuration links, then bracket speed, power and flow quality."""
    load()
    geo = json.loads((CAD / "geometry.json").read_text())
    assert geo["source"] == digest(Path(__file__).with_name("stand_parts.py"))
    assert abs(geo["checks"]["prop_radial_clearance_mm"] - 10.8) < 1e-5
    beta = geo["checks"]["grille_open_fraction"]
    fields = json.loads((OUT / "fields.json").read_text())
    assert fields["source"] == digest(Path(__file__).with_name("air_field.py"))
    assert fields["geometry"] == digest(CAD / "geometry.json")
    for path, h in fields["planes"].items():
        assert digest(OUT / path) == h
    sources = [
        Path(__file__),
        CAD / "README.md",
        CAD / "geometry.json",
        OUT / "fields.json",
        ROOT / "projects/test_equipment/flow_stand/firmware/platformio.ini",
        ROOT / "build/analysis/w1f/profile.json",
    ]
    report = dict(
        runtime=REVISION,
        hashes={str(f.relative_to(ROOT)): digest(f) for f in sources},
        apc=APC,
        versions={k: version(k) for k in ("numpy", "scipy", "pyamg")},
        cases=CASES,
        results={},
        uniformity={},
    )
    check = []
    for w, thrust, torque in (ANCHOR, CHECK):
        n = w / (2 * math.pi)
        src = curves(GEM)
        ct, cp = [
            np.interp(60 * n, list(src), [row[col][0] for row in src.values()])
            for col in (1, 2)
        ]
        check.append(
            dict(
                rpm=n * 60,
                observed_N=thrust,
                observed_Nm=torque,
                model_N=ct * RHO * n * n * D**4,
                model_Nm=cp * RHO * n**3 * D**5 / w,
            )
        )
    report["static_comparison"] = check
    print(check)
    for count in (1, 4):
        runs = {}

        def run(rpm):
            return point(GEM, rpm, count, "middle", beta)

        for rpm in RATES:
            allpts = [
                point(name, rpm, count, case, beta)
                for name in [*APC, GEM]
                for case in CASES
            ]
            v = [p["mps"] for p in allpts]
            runs[rpm] = dict(
                low=min(v),
                high=max(v),
                central=run(rpm),
                bare=point(GEM, rpm, count, "middle", beta, False)["mps"],
                capped_cases=sum(p["capped"] for p in allpts),
            )

        def inverse(key, target):
            if not run(2000)[key] <= target <= run(20000)[key]:
                return None
            rpm = brentq(lambda r: run(r)[key] - target, 2000, 20000)
            return dict(rpm=rpm, **run(rpm))

        report["results"][count] = dict(
            rpm=runs,
            speed={u: inverse("mps", u) for u in (2, 5, 10, 15, 20)},
            power={p: inverse("shaft_W", p) for p in (10, 20, 40, 80)},
        )
        # Opposing halves at +/- amplitude in inlet total loss coefficient.
        # Advect this pressure variation without mixing; renormalise mean flow.
        for case, values in fields[f"5mm-{count}"].items():
            a = np.array(values["grid"])
            tests = {}
            for k in (0, 0.25, 0.75):
                directions = []
                for sign in (-1, 1):
                    b = a.copy()
                    b[:, :, 0] = np.sqrt(
                        a[:, :, 0] ** 2 + sign * k * np.array([-1, 0, 1]) / 16
                    )
                    directions.append(metrics(b)["peak_pct"])
                tests[k] = max(directions)
            report["uniformity"][f"{count}-{case}"] = tests
    # Alternative pressure assumptions at equal shaft RPM, not fan ratings.
    report["plenum"] = {}
    for mix in (0.3, 0.8, 1.25):
        report["plenum"][mix] = point(
            GEM, 10000, 4, "middle", beta, True, mix_override=mix
        )
    report["ratios"] = {}
    for label, limit in (("fixed_rpm", 10000), ("fixed_W", 40)):
        comparisons = []
        for name in [*APC, GEM]:
            for case in CASES:

                def compare(fans):
                    def at(r):
                        return point(name, r, fans, case, beta)

                    r = (
                        limit
                        if label == "fixed_rpm"
                        else brentq(lambda x: at(x)["shaft_W"] - limit, 2000, 20000)
                    )
                    return at(r)["mps"]

                comparisons.append(compare(4) / compare(1))
        report["ratios"][label] = [min(comparisons), max(comparisons)]
    return report


if __name__ == "__main__":
    result = study()
    (OUT / "study.json").write_text(json.dumps(result, indent=2) + "\n")
    for n, r in result["results"].items():
        for k, p in r["rpm"].items():
            c = p["central"]
            print(
                n,
                k,
                *[
                    round(x, 2)
                    for x in (
                        p["low"],
                        c["mps"],
                        p["high"],
                        c["shaft_W"],
                        c["Pa"],
                        p["bare"],
                        c["phi"],
                        c["static_phi"],
                    )
                ],
            )
        for label in ("speed", "power"):
            print(
                label,
                [
                    (i, round(v["rpm"]), round(v["mps"], 2), round(v["shaft_W"], 2))
                    for i, v in r[label].items()
                    if v
                ],
            )
    print(result["uniformity"])
