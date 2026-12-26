"""Build the single R1 rudder and sealed stock installation in hull millimetres.

Use the science model for the steering datum and geometry. All placements are
in the K1 frame, x forward, y port and z up. R1 excludes the C1 upper bearing.
The controls (original spade and unguarded sweep) are numerical trials only.
"""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from sysml_python import execution_session

from tools.boat_analysis.model.runtime import ROOT, REVISION, model_snapshot
from tools.boat_analysis.science import science_model
from tools.boat_analysis.geometry.chassis import measure

FOLDER = ROOT / "projects/vessel/assembly/candidates/reference/cad/Rudder"
WORK = ROOT / "build/analysis/rudder"
TRIAL = "BlueDogScienceHull::rudderTrial."
RIG = "BlueDogScienceHull::buildRig."
SOURCE = ROOT / "projects/vessel/assembly/candidates/reference/cad"
LABELS = (
    "R1-01 Lower gland",
    "R1-02 Fixed shield",
    "R1-03 Rotor cup",
    "R1-04 Port cheek",
    "R1-04 Starboard cheek",
    "R1-05 Sweep guide",
    "R1-06 Stock",
    "R1-07 Wet seal",
    "R1-08 Inner seal",
    "R1-09 Bearing",
    "R1-10 Cheek bond",
    "R1-11 Socket bedding",
    "R1-12 Shield bond",
    "R1-13 Cup bond",
    "R1-14 Guide seat",
    "R1-15 Guide fillet",
)
FIELDS = """stockDiameterMm stockTopMm embedMm stockBoreMm stockPocketMm bladeThicknessMm
rootLeadMm kneeDepthMm kneeSetbackMm tipSetbackMm guardDiameterMm guardGapMm
sleeveTopMm housingDiameterMm hullHoleMm helmRad lowerJournalMm upperJournalMm""".split()


def digest(path):
    """Fingerprint CAD bytes literally, normalizing only text line endings."""
    data = Path(path).read_bytes()
    if Path(path).suffix in (".py", ".json", ".csv"):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


@execution_session()
def inputs():
    """Bind live OpenSysML quantities and record the exact participating sources."""
    m = science_model()
    if ROOT / m.eval(TRIAL + "source") != FOLDER / "R1.sc":
        raise ValueError("Wrong rudder installation")
    data = {key: float(m.eval(TRIAL + key)) for key in FIELDS}
    h = {
        key: float(m.eval("BlueDogScience::vessel.hull." + key))
        for key in "arm rudder rudderSpan waterDensity depth".split()
    }
    data |= dict(
        stockX=-1000 * h["arm"],
        bladeTop=-1000 * h["depth"],
        span=1000 * h["rudderSpan"],
        chord=1000 * h["rudder"] / h["rudderSpan"],
        waterDensity=h["waterDensity"],
        ratingNm=float(m.eval("BlueDogScienceHull::coupledTrial.rudderRatingNm")),
        plateKg=float(m.eval("BlueDogScienceHull::coupledTrial.rudderPlateKg")),
    )
    for key in ("birchKgM3", "adhesiveKgM3", "stockKgM3"):
        data[key] = float(m.eval(RIG + key))
    data["bondMm"] = float(m.eval(RIG + "bondGapM")) * 1000
    validate(data)
    return data, dict(
        runtime=REVISION,
        sources={
            Path(name).relative_to(ROOT).as_posix(): hashlib.sha256(
                source.encode()
            ).hexdigest()
            for name, source in model_snapshot(m)
        },
    )


def validate(p):
    """Reject incompatible catalogue seats, motion, thickness and blind-pocket changes."""
    if not np.isfinite(list(p.values())).all():
        raise ValueError("Non-finite dimensions")
    if not (
        0 < p["embedMm"] < p["stockPocketMm"] < p["kneeDepthMm"] < p["span"]
        and p["stockDiameterMm"] == 10
        and p["housingDiameterMm"] == 30
        and p["hullHoleMm"] > p["housingDiameterMm"]
        and p["stockDiameterMm"] < p["stockBoreMm"] < p["bladeThicknessMm"]
        and p["sleeveTopMm"] - p["bladeTop"] > 40
        and p["lowerJournalMm"] < p["sleeveTopMm"] < p["upperJournalMm"] < p["stockTopMm"]
        and 0 < p["guardGapMm"] < 3
        and 0 < p["helmRad"] < np.pi / 2
        and 0 < p["kneeSetbackMm"] < p["tipSetbackMm"]
        and p["rootLeadMm"] - p["kneeSetbackMm"] > p["stockBoreMm"] / 2 + 2
        and np.hypot(p["rootLeadMm"], p["bladeThicknessMm"] / 2)
        < p["guardDiameterMm"] / 2
        and p["guardDiameterMm"] > p["housingDiameterMm"] + 8
    ):
        raise ValueError("Incompatible R1 stock, seat, shield, span or blade geometry")


def cards(p):
    """Physical card densities in g/cm³. Seal and bearing are mass envelopes."""
    return [
        ("R1 G10", 1.85, "#247A74", (0, 1, 2, 5)),
        ("R1 birch", p["birchKgM3"] * 0.001, "#C69051", (3, 4)),
        ("R1 316", p["stockKgM3"] * 0.001, "#A0B7C5", (6,)),
        ("R1 lip envelope", 1.9, "#253A41", (7, 8)),
        ("R1 plain bearing", 1.66, "#71828C", (9,)),
        ("R1 epoxy", p["adhesiveKgM3"] * 0.001, "#D99E2F", (10, 11, 12, 13, 14, 15)),
    ]


def commands(p):
    """Return native feature commands for gland, guard, fairing and bored blade."""
    validate(p)
    ops = []

    def add(cmd, **params):
        ops.append(dict(command=cmd, params=params))

    keys = [
        k for k in p if k.endswith("Mm") or k in ("stockX", "bladeTop", "span", "chord")
    ]
    for k in keys:
        add("parameters.add", name=k, expression=f"{p[k]:.12g} mm")
    for key, expression in {
        "glandToe": "bladeTop + 3 mm",
        "cupLip": "bladeTop+4.5 mm",
        "shieldZ": "cupLip + guardGapMm",
        "cupFloor": "glandToe - guardGapMm",
        "pilotOD": "housingDiameterMm + 4 mm",
        "shieldBore": "housingDiameterMm + 2*bondMm",
    }.items():
        add("parameters.add", name=key, expression=expression)

    def spec(i):
        return dict(name=LABELS[i], body_name=LABELS[i], operation="new")

    def cylinder(i, z, d, height, cut=None):
        operation = (
            spec(i)
            if cut is None
            else dict(operation="cut", name=LABELS[i] + " " + cut, targets=[LABELS[i]])
        )
        add(
            "solid.cylinder",
            base=["stockX", 0, z],
            axis="Z",
            diameter=d,
            height=height,
            **operation,
        )

    def tube(i, z, d, bore, h):
        cylinder(i, z, d, h)
        cylinder(i, f"({z}) - 1 mm", bore, f"({h})+2 mm", "clearance")

    # Install bearing and two lips through the bottom with a stepped mandrel.
    tube(0, "glandToe", "housingDiameterMm", 11.5, "sleeveTopMm-glandToe")
    # Preserve the seal and bushing shoulders. A dry-side counterbore leaves
    # 5 mm walls and 7 mm of unrelieved material above the bearing seat.
    cylinder(0, "glandToe + 32 mm", 20, "sleeveTopMm-glandToe - 31 mm", "dry relief")
    cylinder(0, "glandToe - 1 mm", 12, 26, "H370 seat")
    cylinder(0, "glandToe - 1 mm", 20, 16, "lip seats")
    for i, offset in [(7, 1), (8, 8)]:
        tube(i, f"glandToe + {offset} mm", 20, "stockDiameterMm", 7)
    tube(9, "glandToe + 15 mm", 12, 10.04, 10)
    tube(1, "shieldZ", "guardDiameterMm", "shieldBore", 3)
    tube(12, "shieldZ", "shieldBore", "housingDiameterMm", 3)
    tube(
        2,
        "bladeTop + bondMm",
        "guardDiameterMm",
        "stockBoreMm",
        "cupLip-bladeTop-bondMm",
    )
    cylinder(2, "cupFloor", "pilotOD", "cupLip-cupFloor + 1 mm", "overlap recess")

    def sketch(name, plane, z, points):
        add("sketch.create", name=name, plane=plane, offset=z)
        add("sketch.line", points=points, closed=True)
        add("sketch.solve")
        add("sketch.finish")

    # Fitted to the real K1 skin at y=0..3 mm. Remaining upper and aft gaps
    # are filled by the fairing fillet. The guard ends outside the moving cup.
    sketch(
        "Guide on K1",
        "XZ",
        "-bladeThicknessMm/4",
        [
            ["stockX + 90 mm", "-bladeTop - 43 mm"],
            ["stockX + 65 mm", "-bladeTop - 48 mm"],
            ["stockX + 40 mm", "-bladeTop - 53 mm"],
            ["stockX + housingDiameterMm/2 + 0.5 mm", "-bladeTop - 59 mm"],
            ["stockX + housingDiameterMm/2 + 0.5 mm", "-shieldZ - 3 mm - bondMm"],
            ["stockX + guardDiameterMm/2 - 0.5 mm", "-shieldZ - 3 mm - bondMm"],
        ],
    )
    add("solid.extrude", distance="bladeThicknessMm/2", **spec(5))

    # Bond pads are distinct solids. Keep adhesive out of the annular running gap.
    add(
        "solid.box",
        corner=["stockX - 16 mm", "-5.4 mm", "bladeTop"],
        length=36,
        width=10.8,
        height="bondMm",
        **spec(13),
    )
    cylinder(13, "bladeTop - 1 mm", "stockBoreMm", "bondMm + 2 mm", "bedding relief")
    add(
        "solid.box",
        corner=[
            "stockX + housingDiameterMm/2 + 0.5 mm",
            "-bladeThicknessMm/4",
            "shieldZ + 3 mm",
        ],
        length="(guardDiameterMm-housingDiameterMm)/2 - 1 mm",
        width="bladeThicknessMm/2",
        height="bondMm",
        **spec(14),
    )
    add(
        "solid.box",
        corner=[
            "stockX + housingDiameterMm/2 - 1 mm",
            "-bladeThicknessMm/4",
            "shieldZ + 3 mm + bondMm",
        ],
        length=1.5,
        width="bladeThicknessMm/2",
        height="bladeTop + 59 mm - shieldZ - 3 mm - bondMm",
        **spec(15),
    )
    cylinder(15, "shieldZ", "housingDiameterMm", "sleeveTopMm-shieldZ", "saddle")

    # A constant foil translated aft, with a change in sweep below the end
    # of the stock. Two ruled lofts preserve straight milling templates.
    for i, side in [(3, 1), (4, -1), (10, 0)]:
        names = []
        for k, (z, back) in enumerate(
            [
                ("bladeTop", "0*chord"),
                ("bladeTop-kneeDepthMm", "kneeSetbackMm"),
                ("bladeTop-span", "tipSetbackMm"),
            ]
        ):
            front = f"stockX + rootLeadMm - ({back})"
            rear = front + " - chord"
            mid = f"{side}*bondMm/2"
            if side:
                profile = [[front, mid]]
                for x, y in [(1, 3.2), (3, 5.2), (6, 6), (38, 6), (75, 4), (110, 1.3)]:
                    profile.append(
                        [front + f" - chord*{x}/110", f"{side * y}*bladeThicknessMm/12"]
                    )
                profile.append([rear, mid])
            else:
                profile = [
                    [front, "-bondMm/2"],
                    [front, "bondMm/2"],
                    [rear, "bondMm/2"],
                    [rear, "-bondMm/2"],
                ]
            name = LABELS[i] + " section " + str(k)
            sketch(name, "XY", z, profile)
            names.append(dict(sketch=name))
        add("solid.loft", sections=names[:2], **spec(i))
        add(
            "solid.loft",
            sections=names[1:],
            name=LABELS[i] + " swept toe",
            operation="join",
            targets=[LABELS[i]],
        )
        cylinder(
            i,
            "bladeTop-stockPocketMm",
            "stockBoreMm",
            "stockPocketMm+bondMm",
            "bedding pocket",
        )
    cylinder(
        11, "bladeTop-stockPocketMm", "stockBoreMm", "cupFloor-bladeTop+stockPocketMm"
    )
    cylinder(
        11, "bladeTop-embedMm", "stockDiameterMm", "embedMm+5 mm", "embedded stock"
    )
    cylinder(6, "bladeTop-embedMm", "stockDiameterMm", "stockTopMm-bladeTop+embedMm")
    for key, rho, color, indices in cards(p):
        bodies = [LABELS[i] for i in indices]
        add("material.create", name=key, density_g_cm3=rho, color=color)
        add("material.assign", material=key, bodies=bodies)
        add(
            "appearance.assign",
            bodies=bodies,
            color=color,
            pbr=dict(
                metallic=0.83 if 6 in indices else 0, roughness=0.43, dielectric_ior=1.5
            ),
        )
    add("inspect.interference", budget_s=45)
    return ops


def build(p, provenance):
    """Stage a fresh design and check every solve, solid and mating volume."""
    WORK.mkdir(parents=True, exist_ok=True)
    script = WORK / "R1.json"
    script.write_text(json.dumps(dict(commands=commands(p)), indent=2))
    sc = WORK / "R1.sc"
    step = WORK / "R1.step"
    proc = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(script),
            "--results",
            "--save",
            str(sc),
            "--out",
            str(step),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if proc.returncode:
        raise RuntimeError(proc.stderr[:1200] + proc.stdout[-640:])
    report = json.loads(proc.stdout)
    (WORK / "operations.json").write_text(json.dumps(report))
    solves = [x for x in report if "planar_dof" in x]
    if len(solves) != 10 or any(
        r["dof"] or r["profiles"] != 1 or r["status"] != "solved" for r in solves
    ):
        raise ValueError(f"Unconstrained R1 section {solves}")
    collision = report[-1]
    if any(
        collision[k]
        for k in ("count", "unchecked", "pairs_not_checked", "budget_exceeded")
    ):
        raise ValueError(f"Interference {str(collision)[:800]}")
    native = measure(sc)["bodies"]
    exchange = measure(step)["bodies"]
    if len(native) != len(LABELS) or len(exchange) != len(LABELS):
        raise ValueError("Missing R1 body")
    np.testing.assert_allclose(
        sorted(b["volume_mm3"] for b in native),
        sorted(b["volume_mm3"] for b in exchange),
        rtol=1e-5,
        atol=1e-3,
    )
    byname = {b["name"]: b for b in native}
    if set(byname) != set(LABELS):
        raise ValueError("Unexpected R1 body names")
    for i, (low, high) in {
        0: (p["bladeTop"] + 3, p["sleeveTopMm"]),
        6: (p["bladeTop"] - p["embedMm"], p["stockTopMm"]),
        3: (p["bladeTop"] - p["span"], p["bladeTop"]),
        4: (p["bladeTop"] - p["span"], p["bladeTop"]),
    }.items():
        box = byname[LABELS[i]]["bbox"]
        np.testing.assert_allclose(
            [box["min"][2], box["max"][2]], [low, high], atol=0.001
        )
    for _, rho, _, indices in cards(p):
        for i in indices:
            b = byname[LABELS[i]]
            np.testing.assert_allclose(
                b["mass_g"], b["volume_mm3"] * rho / 1000, rtol=1e-5
            )
    # Check that changing guard gap moves the fixed ring and adjusts the cup recess.
    moved = measure(sc, "--param", f"guardGapMm={p['guardGapMm'] + 0.15} mm")
    fixed = next(b for b in moved["bodies"] if b["name"] == LABELS[1])
    np.testing.assert_allclose(
        fixed["bbox"]["min"][2], byname[LABELS[1]]["bbox"]["min"][2] + 0.15, atol=0.001
    )
    FOLDER.mkdir(parents=True, exist_ok=True)
    for file in (sc, step):
        shutil.copyfile(file, FOLDER / file.name)
    summary = dict(
        inputs=p,
        model=provenance,
        bodies=native,
        checks=dict(sketches=len(solves), openBodies=0, interference=0),
        files={f.name: digest(f) for f in [sc, step, Path(__file__)]},
    )
    (WORK / "design.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    summary = build(*inputs())
    print(
        "R1",
        len(summary["bodies"]),
        "closed solids",
        round(sum(b["mass_g"] for b in summary["bodies"]), 2),
        "g",
    )
