"""Check solar lane dependencies, indexed service and power lid idealizations.

Run on the installed SC-01 design. Bounds give a swept rectangular vertical
clearance in millimetres over equipment near the deck. Four-edge plate theory
is an explicit sensitivity, independent of the nominal one-way strip check.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
from shapely.geometry import box, Point
from shapely.affinity import rotate

from projects.vessel.assembly.analysis import production as cad


def lid(p, pressure, width, height):
    """Small-deflection simply supported isotropic plate at centre under uniform kPa."""
    nu = 0.30
    h = 1000 * p["frame"]["coverM"]
    D = p["frame"]["glassModulusPa"] * 1e-6 * h**3 / (12 * (1 - nu**2))
    values = []
    for maximum in [29, 119, 399]:
        series = np.arange(1, maximum + 1, 2)
        m, n = np.meshgrid(series, series)
        x, y = m * np.pi / width, n * np.pi / height
        w = (
            16
            * pressure
            * 0.001
            / np.pi**2
            / m
            / n
            / D
            / (x**2 + y**2) ** 2
            * np.sin(m * np.pi / 2)
            * np.sin(n * np.pi / 2)
        )
        values.append(
            dict(
                lastOdd=maximum,
                deflectionMm=w.sum(),
                sxMPa=(D * (x**2 + nu * y**2) * w).sum() * 6 / h**2,
                syMPa=(D * (y**2 + nu * x**2) * w).sum() * 6 / h**2,
            )
        )
    return values


def inspect(p):
    """Derive minimum disconnected lanes, lid screws and indexed wing clearances."""
    index = cad.OUT / "Assembly-index.json"
    results = cad.OUT / "Service-checks.json"
    fit = json.loads(results.read_bytes())
    model = json.loads(index.read_bytes())

    def digest(f):
        return hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()

    if (
        digest(index) != fit["source"][index.relative_to(cad.ROOT).as_posix()]
        or p["runtime"] != model["runtime"]
    ):
        raise ValueError("Service checks or model stale")

    def bodies(parts, role):
        return {
            b["name"]: b
            for member in parts.values()
            if member["role"] == role
            for b in member["bodies"]
        }

    def plan(b):
        r = b["bounds"]
        return box(*r["min"][:2], *r["max"][:2])

    members = bodies(model["parts"], "Access")
    lanes = {
        side: [
            plan(b)
            for name, b in members.items()
            if name.startswith(side) and ("cassette" in name or "lift bridge" in name)
        ]
        for side in ["Port", "Starboard"]
    }
    lids = {name: plan(members[name + " cover"]) for name in fit["fit"]["lids"]}
    result = {}
    for name, cover in lids.items():
        need = [
            key
            for key, rails in lanes.items()
            if any(cover.intersects(rail) for rail in rails)
        ]
        result[name] = dict(
            lanes=need,
            screws=len(need) * fit["fit"]["cassettePerSide"]
            + fit["fit"]["lids"][name]["captiveM3"],
        )
    out = dict(
        lids=result,
        rig={},
        source={f.name: digest(f) for f in [index, results, Path(__file__)]},
    )
    for key, rig in [("parts", "Rig960"), ("stormParts", "Rig720")]:
        # Only the wing's low continuous shell extends beyond the rotor at
        # service height. All tools enter vertically up to z 250 mm.
        envelope = plan(bodies(model[key], rig)["Wing wrap"])
        centres = (1000 * p["mast"], 0.0)

        def wing(angle):
            return rotate(envelope, angle, origin=centres)

        values = out["rig"][rig] = {}
        for side, angle in [("Starboard", 0), ("Port", 180)]:
            values[side] = min(rail.distance(wing(angle)) for rail in lanes[side])
        values["lab90"] = lids["Dry lab"].distance(wing(90))
        values["nav0"] = lids["Navigation"].distance(wing(0))
        path = {}
        for name, b in members.items():
            if name.startswith("Mast service") and name.endswith("captive M3"):
                r = 5
            elif name.startswith("Wing tool") and name.endswith("plug"):
                r = 7.85
            else:
                continue
            x, y = b["centerMm"][:2]
            angle = (
                (0 if y < 0 else 180) if abs(y) > 1 else (-90 if x < centres[0] else 90)
            )
            path[name] = dict(
                angle=angle, clearanceMm=Point(x, y).distance(wing(angle)) - r
            )
        values["verticalAccess"] = path
        if len(path) != 12 or min(v["clearanceMm"] for v in path.values()) <= 0:
            raise ValueError("Inspect mast access", path)
    x, u, y, v = fit["fit"]["lids"]["Power service"]["clearMm"]
    out["powerLid"] = {
        label: lid(p, fit["pressure"][label], u - x, v - y)
        for label in ("inwardKPa", "proofInwardKPa")
    }
    cad.sim.loop.write(cad.WORK / "Access-study.json", out)
    return out


if __name__ == "__main__":
    print(inspect(cad.setup()))
