"""Generate a constrained SolidCraft loft directly from the H1 lines plan."""

import json
import subprocess
import numpy as np
from .science_hull import DIMS, KNOTS, CONTROL, stations


def commands(p):
    """Return SolidCraft commands. User dimensions are millimetres and degrees."""
    script = []

    def add(command, **params):
        script.append(dict(command=command, params=params))

    names = [k[0].upper() + k[1:] for k in DIMS]
    for key, name in zip(DIMS[:-1], names):
        add("parameters.add", name=name, expression=f"{p[key] * 1000:.12g} mm")
    add("parameters.add", name="Sweep", expression=f"{p['sweepDeg']} deg")
    add("parameters.add", name="Setback", expression="Span * tan(Sweep)")

    def expr(coeff):
        return (
            " + ".join(
                f"({v:.14g} * {k})" for k, v in zip(names, coeff) if abs(v) > 1e-13
            )
            or "0 * Beam"
        )

    profiles = []
    basis = stations(np.eye(len(names)))
    for i, (z, a, b, w) in enumerate(basis):
        name = f"WL{i:02}"
        add("sketch.create", plane="XY", offset=expr(z), name=name)
        for side in [1, -1]:
            pts = [
                [expr(a * (1 - x) + b * x), expr(w * side * y / 2)] for x, y in CONTROL
            ]
            add(
                "sketch.spline.control_knots",
                degree=3,
                knots=KNOTS.tolist(),
                points=pts,
            )
        add("sketch.solve")
        add("sketch.finish")
        profiles.append(dict(sketch=name))
    add("solid.loft", sections=profiles, name="H1 finished outer surface")
    return dict(commands=script)


def measure(path, *extra):
    """Require a single closed body and return kernel measurements in mm."""
    doc = json.loads(
        subprocess.check_output(["solidcraft-cli", "run", "--in", str(path), *extra])
    )
    if doc["body_count"] != 1 or not doc["bodies"][0]["closed"]:
        raise ValueError("H1 loft is not one closed body")
    body = doc["bodies"][0]
    return {k: body[k] for k in ("bbox", "volume_mm3", "area_mm2", "closed")}


def build(p, out, r):
    """Write the native parent and STEP for the selected study point."""
    path = out / "H1.json"
    path.write_text(json.dumps(commands(p), indent=2))
    result = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(path),
            "--save",
            str(out / "H1.sc"),
            "--out",
            str(out / "H1.step"),
            "--results",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise RuntimeError(result.stderr[:500] + result.stdout[-800:])
    report = json.loads(result.stdout)
    solves = [r for r in report if "planar_dof" in r]
    if len(solves) != len(stations(np.eye(len(DIMS)))) or any(
        r["dof"] or r["profiles"] != 1 or r["status"] != "solved" for r in solves
    ):
        raise ValueError("Unconstrained hull section")
    native = measure(out / "H1.sc")
    step = measure(out / "H1.step")
    probe = p["beam"] + p["beamStep"]
    changed = measure(out / "H1.sc", "--param", f"Beam={probe * 1000:.10g}mm")
    for body, beam in [(native, p["beam"]), (step, p["beam"]), (changed, probe)]:
        expected = np.array(
            [
                [-p["length"] / 2, -beam / 2, -p["depth"] - p["span"]],
                [p["length"] / 2, beam / 2, p["deck"]],
            ]
        )
        if not np.allclose(
            [body["bbox"]["min"], body["bbox"]["max"]],
            expected * 1000,
            atol=1e-4,
            rtol=0,
        ):
            raise ValueError("Loft dimensions differ from H1")
    delta = native["volume_mm3"] * 1e-9 / r["enclosedM3"] - 1
    if (
        abs(delta) > 0.005
        or abs(step["volume_mm3"] / native["volume_mm3"] - 1) > 1e-5
        or changed["volume_mm3"] <= native["volume_mm3"]
    ):
        raise ValueError("Loft volume comparison or beam perturbation failed")
    return dict(
        version=subprocess.check_output(
            ["solidcraft-cli", "--version"], text=True
        ).strip(),
        sketches=len(solves),
        dof=0,
        native=native,
        step=step,
        widerProbe=changed,
        relativeVolumeDifference=delta,
    )
