"""S1 shaft inertia from the same SolidCraft parts used by the production assembly.

J is the mass moment about the installed vertical axis, in kg m². The OCC
coordinate frame is in millimetres. Integrate tessellated closed surfaces
using signed tetrahedra and apply each exact CAD mass. Do not add the same
material a second time as a whole-vessel load. Unmodeled motor and REV internals
stay in the pre-existing rotor surrogate with their uncertainty called out.
"""

from copy import deepcopy
from pathlib import Path
import json
import math
import numpy as np

from projects.vessel.assembly.analysis import production as shop, rudder_flow, rudder_trade
from projects.vessel.assembly.analysis.rudder import LABELS, WORK, digest

OUT = shop.S1 / "Inertia.json"
DRAWING = shop.S1 / "Mechanical-Checks.json"


def polar(faces, axis, mass_g):
    """Return polar inertia and enclosed volume for a closed oriented triangle mesh."""
    v = np.array(faces, dtype=np.float64, copy=True)
    if not math.isfinite(mass_g) or mass_g <= 0 or not np.all(np.isfinite(v)):
        raise ValueError("Invalid mesh mass")
    v[:, :, 0] -= axis
    v[:, :, 2] -= v[:, :, 2].mean()
    volumes = np.linalg.det(v) / 6
    volume = volumes.sum()
    if not math.isfinite(volume) or abs(volume) < 1e-10:
        raise ValueError("Zero mesh volume")
    a = v[:, :, :2]
    mean_square = ((a**2).sum(axis=(1, 2)) + (a.sum(axis=1) ** 2).sum(axis=1)) / 20
    r2 = float(volumes @ mean_square / volume)
    if not 0 < r2 <= float((a * a).sum(axis=2).max()):
        raise ValueError("Inconsistent material orientation")
    return mass_g * r2 * 1e-9, float(abs(volume))


def generation():
    """Resolve selected solids, machining masses and driven versus stationary items."""
    return json.loads(DRAWING.read_bytes())


def unresolved(b, axis):
    """Bracket J by exact point mass and bounded horizontal coordinate variances."""
    cx, cy = b["center_of_mass"][:2]
    lo = np.array(b["bbox"]["min"][:2])
    hi = np.array(b["bbox"]["max"][:2])
    span = hi - lo
    pm = (cx - axis) ** 2 + cy**2
    # Popoviciu's inequality for a bounded variable conservatively permits
    # support on both extrema. Use a uniform block as the intermediate estimate.
    return [
        float(b["mass_g"] * 1e-9 * (pm + f * (span @ span))) for f in (0, 1 / 12, 1 / 4)
    ]


def capture():
    """Write both rig inertias, unresolved rotating bounds and input digests."""
    record = generation()
    cfg = record["inputs"]
    x = cfg["mast"] * 1000
    heel = -cfg["arm"] * 1000
    scale = cfg["wheelTeeth"] / cfg["pinionTeeth"]
    gear = x + cfg["centerMm"]
    axis = record["axes"]
    files = [Path(__file__), DRAWING]
    for name in ("Drive-Wing", "Drive-Rudder"):
        if digest(shop.target(name)) != axis[name]["files"][".sc"]:
            raise ValueError("Stale drive CAD")
    report = {}
    WORK.mkdir(exist_ok=True, parents=True)
    for name, center, moving in (
        ("R1", heel, [LABELS[i] for i in rudder_trade.MOVING]),
        ("Drive-Rudder", heel, axis["Drive-Rudder"]["rotating"]),
        ("Drive-Wing", x, axis["Drive-Wing"]["rotating"]),
        ("Radio", x, None),
        ("W1G-Stock", 0, None),
        ("Rig960", x, None),
        ("Rig720", x, None),
    ):
        path = shop.target(name)
        files.append(path)
        body = {b["name"]: b for b in shop.measure(path)["bodies"]}
        keys = set(body if moving is None else moving)
        if name == "Drive-Wing":
            keys.update(k for k in body if k.startswith(("SW-01", "S1-21")))
        rows = []
        for chord in (0.045, 0.012) if name.startswith("Rig") else (0.12, 0.035):
            mesh = rudder_flow.mesh(path, chord)
            if not keys <= mesh.keys():
                raise ValueError(f"No CAD mesh for {sorted(keys - mesh.keys())}")
            total = peak = mass = 0.0
            fallback = {}
            for key in sorted(keys):
                pinion = name == "Drive-Wing" and key.startswith(("SW-01", "S1-21"))
                b = body[key]
                J, volume = polar(mesh[key], gear if pinion else center, b["mass_g"])
                rel = abs(volume / b["volume_mm3"] - 1)
                if rel > 0.02:
                    fallback[key] = unresolved(b, gear if pinion else center)
                    J = fallback[key][1]
                total += J * (scale**2 if pinion else 1)
                mass += b["mass_g"]
                peak = max(peak, rel)
            rows.append(
                dict(
                    chordMm=chord,
                    J=total,
                    maxBodyVolumeError=peak,
                    unresolvedLowerEstimateUpper=fallback,
                )
            )
        report[name] = dict(J=total, grams=mass, meshes=rows, bodies=len(keys))
        print(name, round(mass, 2), total, flush=True)
    helm = report["R1"]["J"] + report["Drive-Rudder"]["J"]
    mast = sum(report[k]["J"] for k in ("Drive-Wing", "Radio", "W1G-Stock"))
    values = {
        k: dict(wing=mast + report[k]["J"], helm=helm) for k in ("Rig960", "Rig720")
    }
    data = dict(
        runtime=record["runtime"],
        tool=record["tool"],
        unit="kg m^2",
        ratios=[cfg["wingRatio"], cfg["helmRatio"]],
        inputs={path.relative_to(shop.ROOT).as_posix(): digest(path) for path in files},
        components=report,
        output=values,
        accepted=False,
        assumptions=[
            "Rigid design solids from Rig960 or Rig720, including their X members, no water uptake",
            "Radio.sc and W1G-Stock weighted solid envelopes, positional offsets from the production assembly",
            "Volume discrepancy over 2% uses exact centroid and uniform block with point and range bounds",
            "Reflected pinion and flange bolts at the square of the wheel to pinion ratio",
        ],
        exclusions=[
            "Stationary cases and PCBs",
            "Rotor and REV internals remain in the motor surrogate",
            "Bearing inner rings and slip-ring rotor absent from output J",
            "Unassigned wire, resin, paint and other provisions",
        ],
    )
    OUT.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


def checked():
    """Refuse a stale linked body, generator or assembly record before simulating."""
    data = json.loads(OUT.read_bytes())
    for path, expected in data["inputs"].items():
        if digest(shop.ROOT / path) != expected:
            raise ValueError("Regenerate shaft inertia after modifying " + path)
    return data


def bind(job, reef=False, *, record=None):
    """Return a copy of an installed S1 job with only output inertia replaced.

    For bulk runs, pass the result of checked() once before constructing jobs.
    Reference controls must never inherit an incompatible mass or reduction.
    """
    data = checked() if record is None else record
    values = data["output"]["Rig720" if reef else "Rig960"]
    result = deepcopy(job)
    for key, axis, ratio in zip(
        ("worm", "helm_drive"), ("wing", "helm"), data["ratios"], strict=True
    ):
        motor = result[key]
        if (
            not motor.get("planetary")
            or motor["ratio"] != ratio
            or result["integrated"][axis + "Ratio"] != ratio
            or not 1e-4 <= values[axis] <= 10
        ):
            raise ValueError("Use the installed S1 gear profile for inertia binding")
        motor["wingInertiaKgM2"] = values[axis]
    return result


if __name__ == "__main__":
    capture()
