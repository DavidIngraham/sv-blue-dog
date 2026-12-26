"""Check restored static righting and inverted equilibria on the exchange solids.

Use the signed triangle clipping calculation, independent of the native
quadrature. Inputs, moments and level use the neutral construction frame in
metres. A missing pitch root remains an unresolved equilibrium.
"""

import numpy as np
from . import storm, righting, sea_geometry, gorge_checks


def sweep(data, folder, rails, rolls, fractions, screen_radius=None):
    """Reweigh and clip each sealed fraction at specified heel angles."""
    index, control = storm.prototype.load_case(folder)
    mesh = control["roots"]
    t = data["spec"]
    cfg = data["batch"]["config"]
    p = data["values"]
    ratio = 1.0
    if screen_radius is not None:
        ratio = screen_radius / index["shoulders"]["parameters"]["radiusM"]

    def triangles(key):
        vertices, indices = mesh[key]
        points = np.reshape(vertices, (-1, 3)) * 1e-5
        if key.endswith("Float") and screen_radius is not None:
            # Exact affine stretch per cap and per cylinder. Keep the inboard
            # edge and vertical section while changing horizontal radius.
            axis = cfg["beam"] * 0.5 + p["shellGapM"]
            points[:, 1] = np.sign(points[:, 1]) * (
                axis + (abs(points[:, 1]) - axis) * ratio
            )
            dx = points[:, 0] - p["centerXM"]
            points[:, 0] += (
                (ratio - 1)
                * np.sign(dx)
                * np.maximum(0.0, abs(dx) - 0.5 * p["straightM"])
            )
        return points[np.reshape(indices, (-1, 3))]

    parts = ["K1", "Rudder", "Stock"]
    if rails:
        parts += ["PortFloat", "StarboardFloat"]
    fixed = righting.Body(*(triangles(k) for k in parts))
    rig = righting.Body(triangles("Wing"), triangles("W1G"))
    mass = cfg["mass"]
    cg = np.array(cfg["cg"])
    cg[2] -= cfg["deck"] - 0.125
    span = (index["boundsMm"]["Wing"][5] - index["boundsMm"]["K1"][5]) * 0.001
    tip = sea_geometry.moments("W1G")[1][2] + span - t["installedSpanM"]
    new_rig = 0.125 + (t["rigDatumM"] - 0.125) * span / t["installedSpanM"]
    cg[2] += (
        t["tipKg"] * (tip - t["rigDatumM"])
        + (t["rigMassKg"] - t["tipKg"]) * (new_rig - t["rigDatumM"])
    ) / mass
    if rails:
        assembly = index["shoulders"]
        center = np.mean(
            [
                np.asarray(assembly["measurements"][k]["centerMm"]) * 0.001
                for k in ("PortFloat", "StarboardFloat")
            ],
            axis=0,
        )
        extra = assembly["addedKg"]
        if screen_radius is not None:
            extra = p["mountKg"] + 2 * np.pi * p["foamDensity"] * screen_radius * p[
                "radiusSmallM"
            ] * (p["straightM"] + 4 * screen_radius / 3)
        mass += extra
        cg += (center - cg) * extra / mass
    curves = {}
    for seal in fractions:
        body = gorge_checks.Weighted(fixed, rig, seal)
        rows = []
        previous = None
        for roll in rolls:
            try:
                previous = righting.attitude(
                    body, mass / cfg["rho"], cg, roll, previous
                )
                rows.append(previous)
            except ValueError:
                rows.append(dict(rollDeg=roll, stablePitch=False))
                previous = None
        curves[str(seal)] = rows
    return dict(
        mass=mass,
        cg=cg.tolist(),
        fixedVolume=fixed.volume,
        rigVolume=rig.volume,
        angles=curves,
    )


def run(data, path):
    """Examine nominal stability and the effect of a flooded or sealed wing."""
    nominal = data["spec"]["sealedFraction"]
    for key, folder, rails in [
        ("storm", storm.OUT, True),
        ("reef", storm.OUT, False),
        ("reference", "upwind", False),
    ]:
        heel = list(range(10, 151, 10)) + [
            155,
            160,
            162,
            164,
            165,
            166,
            168,
            170,
            172,
            175,
            178,
        ]
        rolls = [0, *heel, 180, *[-r for r in reversed(heel)]]
        fractions = [nominal, 0.0, 1.0] if rails else [nominal, 0.0]
        r = sweep(data, folder, rails, rolls, fractions)
        storm.sim.loop.write(path / (key + "-righting.json"), r)
        print(
            key,
            r["mass"],
            "GZ mm",
            [
                [round(x["gzM"] * 1000, 1) if "gzM" in x else None for x in rows]
                for rows in r["angles"].values()
            ],
            flush=True,
        )
    # Compare inverted equilibria at fixed section depth, without claiming
    # that the screening shapes include any saddle or structure redesign.
    sizes = ["radiusSmallM", "radiusMediumM", "radiusLargeM"]
    rivals = {
        key: sweep(data, storm.OUT, True, rolls, [nominal, 0.0], data["values"][key])
        for key in sizes
    }
    storm.sim.loop.write(path / "alternatives-righting.json", rivals)
