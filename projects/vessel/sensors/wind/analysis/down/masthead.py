"""Fixed W1F wing cap. Millimetres, X along chord, Y port, Z up, can faces at zero."""

import csv
import json
import subprocess
import numpy as np
from scipy.interpolate import make_interp_spline
from sysml_python import execution_session
from tools.boat_analysis.evidence.records import digest
from projects.vessel.assembly.analysis import integrated as sim

BASE = sim.ROOT / "projects/vessel/sensors/wind/cad"
OLD = BASE / "basis/W1E/W1E-Mast-29.step"
OUT = BASE / "down"
SCRATCH = sim.ROOT / "build/analysis/SC-01"
NAME = "W1F-Tip"
FIELDS = "windCircleM windHeadM windMirrorM windPostM windCanM windLidM windPlateM windBlendM acousticPathM".split()


def dimensions(model):
    """Read installed H1 head dimensions and convert metres to mm."""
    return {k: round(1000 * model.eval(sim.TRIAL + "." + k), 8) for k in FIELDS}


def stations(section, chord, d):
    """Blend each H1 half profile into a round shoulder with zero taper at both ends."""
    mount = section["installation"]
    u, port, star = np.array(section["shape"]).T
    x = (u - mount["pivot"]) * chord
    r = d["windMirrorM"] / 2
    for t in np.linspace(0, 1, 5):
        w = t * t * (3 - 2 * t)
        z = -d["acousticPathM"] - d["windPlateM"] - (1 - t) * d["windBlendM"]
        xx = x * (1 - w) + r * (2 * u - 1) * w
        yy = 2 * r * np.sqrt(u * (1 - u))
        sides = [
            (y - mount["shaftY"]) * chord * (1 - w) + sign * yy * w
            for sign, y in [(1, port), (-1, star)]
        ]
        yield dict(z=float(z), points=np.column_stack((xx, *sides)).round(7).tolist())


def script(d, rings, bodies):
    """Keep the single fixed head, replace the E layout with the F keep-out, add a bonded socket."""
    ops = []

    def add(command, **params):
        ops.append(dict(command=command, params=params))

    def cylinder(name, z, dia, h, target=None):
        kw = (
            dict(operation="cut", targets=[target])
            if target
            else dict(operation="new", body_name=name)
        )
        add(
            "solid.cylinder",
            name=name,
            base=[0, 0, z],
            axis="Z",
            diameter=dia,
            height=h,
            **kw,
        )

    assert bodies[39] == "Rev E PCB"
    add("solid.remove", bodies=bodies[40:])
    add("body.rename", body=bodies[39], name="W1F PCB")
    env = json.loads((OUT / "Envelope.json").read_text())
    cylinder(
        "W1F populated keep-out",
        16.1,
        2 * env["componentRadiusMm"],
        env["heightFromBoardBottomMm"] - 1.6,
    )
    sections = []
    for i, row in enumerate(rings):
        label = f"Tip section {i}"
        add("sketch.create", name=label, plane="XY", offset=row["z"])
        for side in (1, 2):
            xy = np.array(row["points"])[:, [0, side]]
            s = make_interp_spline(
                np.arccos(
                    np.clip(
                        -2 * np.array(rings[-1]["points"])[:, 0] / d["windMirrorM"],
                        -1,
                        1,
                    )
                )
                / np.pi,
                xy,
            )
            add(
                "sketch.spline.control_knots",
                degree=3,
                knots=s.t.tolist(),
                points=s.c.tolist(),
            )
        add("sketch.solve")
        add("sketch.finish")
        sections.append(dict(sketch=label))
    cap = "Bonded wing transition"
    add("solid.loft", sections=sections, name=cap, body_name=cap, operation="new")
    top = rings[-1]["z"]
    cylinder("Insert pocket", top - 21, 18.2, 22, cap)
    cylinder("Tail passage", rings[0]["z"] - 1, 10.6, d["windBlendM"], cap)
    cylinder("Socket insert", top - 21, 18, 21)
    cylinder("Fixed foot seat", top - 18.2, 14.3, 19, "Socket insert")
    cylinder("Open tail", top - 22, 10.6, 22, "Socket insert")
    add(
        "inspect.interference",
        bodies=[cap, "W1F populated keep-out", "Socket insert"],
        against=["W1F PCB", *bodies[:39]],
    )
    return ops


@execution_session()
def build():
    """Export the fitted assembly and verify closure after STEP and native reload."""
    m = sim.science.science_model()
    d = dimensions(m)
    fixed = json.loads((BASE / "basis/W1E/W1E-Mast-Fit.json").read_text())["cases"]["29"]
    inputs = fixed["inputs"] | dict(lidZ=fixed["zBounds"]["Service cover"][1])
    for key, field in zip(
        FIELDS,
        [
            "pitchR",
            "headOD",
            "mirrorOD",
            "tubeOD",
            "canOD",
            "lidZ",
            "mirrorT",
            None,
            "gap",
        ],
        strict=True,
    ):
        if field and d[key] != inputs[field] * (2 if field == "pitchR" else 1):
            raise ValueError("Fixed W1F head does not match " + key)

    def connectors(rev):
        with (BASE / rev / "Pads.csv").open() as stream:
            return {
                r["Contact"]: (float(r["X mm"]), float(r["Y mm"]))
                for r in csv.DictReader(stream)
                if r["Contact"].startswith("J")
            }

    if len(connectors("down")) != 12 or connectors("basis/W1E") != connectors("down"):
        raise ValueError("Head harness mismatch")
    _, data = sim.hull_study.candidate([0, 0, 0])
    batch = sim.survey.steering.schedule(data)
    c = batch["config"]
    section = sim.survey.coupled.installation(
        c, json.loads(sim.survey.POLAR.read_text())
    )[0]["section"]
    rings = list(stations(section, 1000 * np.sqrt(c["sail"] / c["aspect"]), d))
    bodies = [b["name"] for b in sim.chassis.measure(OLD)["bodies"]]
    path = SCRATCH / "wind-tip.json"
    sim.loop.write(path, dict(commands=script(d, rings, bodies)))
    export(d, rings, path)


def export(d, rings, path):
    """Rebuild from the fixed STEP source without importing adjustable configurations."""
    sc = OUT / (NAME + ".sc")
    step = sc.with_suffix(".step")
    proc = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(path),
            "--in",
            str(OLD),
            "--save",
            str(sc),
            "--out",
            str(step),
            "--results",
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode:
        raise ValueError(proc.stderr[:600] + proc.stdout[-500:])
    check = json.loads(proc.stdout)[-1]
    if check["count"] or check["pairs_not_checked"] or check["budget_exceeded"]:
        raise ValueError(check)
    volumes = []
    for f in (sc, step):
        m = sim.chassis.measure(f)
        if m["body_count"] != 43:
            raise ValueError("Missing W1F solids")
        volumes.append(sorted(b["volume_mm3"] for b in m["bodies"]))
    if not np.allclose(*volumes, rtol=1e-5):
        raise ValueError("W1F volume mismatch")
    record = dict(
        dimensions=d,
        stations=rings,
        interference={
            k: check[k] for k in ("count", "pairs_not_checked", "pairs_candidate")
        },
        closed=43,
        runtime=sim.science.REVISION,
        sha256={
            f.name: digest(f) if f.suffix == ".json" else sim.hull_study.digest(f)
            for f in (OLD, sc, step, OUT / "Envelope.json", sim.survey.POLAR)
        },
    )
    sim.loop.write(OUT / (NAME + ".json"), record)
    print(record["interference"], volumes[0][-3:])


if __name__ == "__main__":
    build()
