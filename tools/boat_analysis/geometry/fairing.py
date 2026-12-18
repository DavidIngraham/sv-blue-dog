"""F1 port fairing, blind fastener study and structural load-path screen.

Run from the repository with python -m tools.boat_analysis.geometry.fairing.
Use the native SC-01 snapshot for H1, C1 and F1. Lengths in command files
and geometry checks are mm. Loads are separate sensitivity cases, never ratings.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.interpolate import make_interp_spline

from . import chassis, science_hull as hull
from ..science import science_model

DIMS = """centreX centreZ seatY length height reveal surroundLength surroundHeight backing
socketLength socketHeight socketDepth wall shoeLength shoeHeight shoeDepth tieWidth tieGauge
pitchX pitchZ bossWidth bossHeight bossDepth pilot bore screw reach head headHeight recess
land blindDepth headerDiameter headerLength opticSide withdrawal""".split()
CASES = {"F1": (-1, 1), "F1-six": (-1, 0, 1), "F1-pins": (-1, 1)}


def inputs():
    """Load the sail parent in SI and the F1 design and comparison parameters."""
    p, provenance = hull.baseline()
    model = science_model()
    d = {
        k: 1000 * float(model.eval("BlueDogScience::vessel.labCarrier.fairing." + k))
        for k in DIMS
    }
    loads = {
        k: float(model.eval("BlueDogFairing::comparison." + k))
        for k in (
            "gravity",
            "transverseFactor",
            "pullN",
            "offset",
            "rootCouple",
            "headMassProbe",
        )
    }
    return p, chassis.inputs(), d, loads, provenance


def screen(p, c, d, loads, r):
    """Check stock, withdrawal and separation. Return geometric and force probes."""
    x, z, y = d["centreX"], d["centreZ"], d["seatY"]
    l, h = d["surroundLength"] / 2, d["surroundHeight"] / 2
    if not np.isfinite(list(d.values())).all() or any(
        v <= 0 for k, v in d.items() if k not in ("centreX", "centreZ")
    ):
        raise ValueError("Invalid fairing dimensions")
    if not all(np.isfinite(v) and v > 0 for v in loads.values()):
        raise ValueError("Invalid force probes")
    width = chassis.sections(r)
    xx, zz = np.meshgrid(np.linspace(x - l, x + l, 101), np.linspace(z - h, z + h, 81))
    seat = width(xx.ravel(), zz.ravel()) - y
    margins = dict(
        dryTray=1000 * c["dryLabFloor"] - (z + h),
        tieSide=l - d["tieWidth"] - 1000 * p["labLength"] / 2
        if y - d["backing"] - d["tieGauge"] < p["labWidth"] * 500
        else y - d["backing"] - d["tieGauge"] - p["labWidth"] * 500,
        insertToCup=(d["pitchX"] - d["bossWidth"] - d["socketLength"]) / 2 - d["wall"],
        bossEdge=(d["bossWidth"] - d["pilot"]) / 2,
        headEdge=(d["height"] - d["pitchZ"] - d["recess"]) / 2,
        glass=z - h - 1000 * (c["capTop"] + c["tabRise"]),
        aft=x - l - 1000 * (c["aftFrameX"] + c["frameGauge"] / 2),
        fore=1000 * (c["midFrameX"] - c["frameGauge"] / 2) - x - l,
        seatStock=seat.min(),
        overlapX=l - d["length"] / 2 - d["reveal"],
        overlapZ=h - d["height"] / 2 - d["reveal"],
        cupSide=(d["socketLength"] - d["shoeLength"]) / 2,
        cupTop=(d["socketHeight"] - d["shoeHeight"]) / 2,
        header=d["socketDepth"] - d["shoeDepth"] - (d["headerLength"] - d["wall"]) / 2,
        clearOfLip=d["withdrawal"] - d["shoeDepth"] - seat.max(),
        blindFloor=d["bossDepth"] + d["backing"] - d["blindDepth"],
        threadEnd=d["blindDepth"] - d["reach"] + d["land"],
        boreClearance=(d["bore"] - d["screw"]) / 2,
        headClearance=(d["recess"] - d["head"]) / 2,
        cover=min(
            width(x + sx * d["pitchX"] / 2 + dx, z + sz * d["pitchZ"] / 2 + dz)
            for sx in (-1, 1)
            for sz in (-1, 1)
            for dx in (-d["recess"] / 2, d["recess"] / 2)
            for dz in (-d["recess"] / 2, d["recess"] / 2)
        )
        - y
        - d["land"]
        - d["headHeight"],
    )
    # Native SI subtraction can leave a few ulps at an exact contact.
    if not all(v > 1e-8 for v in margins.values()):
        raise ValueError(f"Insufficient stock or clearance: {margins}")
    # Rigid group, identical axial stiffness. Opposed rows at +/- pitch/2.
    pull = loads["pullN"]
    reactions = {}
    for name, rows in CASES.items():
        arms = np.repeat(np.asarray(rows) * d["pitchZ"] / 2000, 2)
        if name == "F1-pins":
            reactions[name] = dict(
                unresolvedPeelNm=pull * (loads["offset"] + d["pitchZ"] / 2000)
            )
        else:
            tensions = pull / len(arms) + pull * loads["offset"] * arms / (arms @ arms)
            reactions[name] = dict(
                peakN=float(tensions.max()), minN=float(tensions.min())
            )
    lever = -p["depth"] - r["ballastCenterM"][2]
    lateral = p["ballastKg"] * loads["gravity"] * loads["transverseFactor"]
    return dict(
        marginsMm=margins,
        attachment=reactions,
        ballastOnly=dict(
            leverM=lever,
            lateralN=lateral,
            rootNm=lateral * lever,
            coupleN=lateral * lever / loads["rootCouple"],
        ),
        heelProbeDeg=float(
            np.degrees(
                np.arctan(
                    loads["headMassProbe"]
                    * width(x, z)
                    * 0.001
                    / (r["massKg"] * r["margins"]["initialGMm"])
                )
            )
        ),
        portFaceDepthMm=1000 * r["waterlineM"] - z,
        portFaceYmm=float(width(x, z)),
        headEnvelopeMl=d["shoeLength"] * d["shoeHeight"] * d["shoeDepth"] / 1000,
        recessMl=d["socketLength"] * d["socketHeight"] * d["socketDepth"] / 1000,
    )


def commands(d, c, r, case="F1", *, withdrawn=False):
    """Build a matching pair of H1 port patches with a common fixed receiver.

    Loft sections sample the H1 waterlines. Regenerate for a shape or station
    change. Local screw and pilot diameters are editable in SolidCraft.
    """
    ops = []
    groups = {}

    def add(command, **params):
        ops.append(dict(command=command, params=params))

    def spec(name, color, target):
        if target:
            return dict(name=name, operation="cut", targets=[target])
        groups.setdefault(color, []).append(name)
        return dict(name=name, operation="new", body_name=name)

    def box(name, corner, dims, color="fixed", target=None):
        add(
            "solid.box",
            corner=corner,
            length=dims[0],
            width=dims[1],
            height=dims[2],
            **spec(name, color, target),
        )

    def cyl(name, base, diameter, height, color="steel", target=None):
        add(
            "solid.cylinder",
            axis="Y",
            base=base,
            diameter=diameter,
            height=height,
            **spec(name, color, target),
        )

    x, z, y = d["centreX"], d["centreZ"], d["seatY"]
    l, h = d["surroundLength"] / 2, d["surroundHeight"] / 2
    a, b = d["length"] / 2, d["height"] / 2
    q = d["reveal"]
    w = chassis.sections(r)
    lift = d["withdrawal"] if withdrawn else 0
    for key in ("pilot", "bore", "screw", "head", "recess"):
        add("parameters.add", name="F" + key, expression=f"{d[key]:.10g} mm")
    add("parameters.add", name="Fdatum", expression=f"{x:.10g} mm")

    def patch(name, half, high, shift, color):
        sections = []
        for i, level in enumerate(np.linspace(z - high, z + high, 13)):
            label = f"{name} line {i}"
            add("sketch.create", name=label, plane="XY", offset=float(level))
            xx = np.linspace(x - half, x + half, 11)
            spline = make_interp_spline(
                np.linspace(0, 1, len(xx)), np.column_stack((xx, w(xx, level) + shift))
            )

            def pt(xx, yy):
                return [f"Fdatum + ({xx - x:.10f} mm)", f"{yy:.10f} mm + 0*Fdatum"]

            points = [pt(*p) for p in spline.c]
            add(
                "sketch.spline.control_knots",
                degree=3,
                knots=spline.t.tolist(),
                points=points,
            )
            add(
                "sketch.line",
                points=[
                    points[-1],
                    pt(x + half, y + shift),
                    pt(x - half, y + shift),
                    points[0],
                ],
            )
            add("sketch.solve")
            add("sketch.finish")
            sections.append(dict(sketch=label))
        add("solid.loft", sections=sections, **spec(name, color, None))

    patch("Bond rim", l, h, 0, "fixed")
    through = float(w(x, z + h) * 2)
    box(
        "Service aperture",
        [x - a - q, y - 1, z - b - q],
        [2 * (a + q), through, 2 * (b + q)],
        target="Bond rim",
    )
    patch("Port fairing", a, b, lift, "face")
    t = d["backing"]
    u, v = d["socketLength"] / 2, d["socketHeight"] / 2
    depth, wall = d["socketDepth"], d["wall"]
    box("Load flange", [x - l, y - t, z - h], [2 * l, t, 2 * h])
    box(
        "Socket opening",
        [x - u, y - t - 1, z - v],
        [2 * u, t + 2, 2 * v],
        target="Load flange",
    )
    box(
        "Sealed cup",
        [x - u - wall, y - depth - wall, z - v - wall],
        [2 * (u + wall), depth + wall - t, 2 * (v + wall)],
    )
    box(
        "Wet pocket",
        [x - u, y - depth, z - v],
        [2 * u, depth, 2 * v],
        target="Sealed cup",
    )
    cyl(
        "Header socket",
        [x, y - depth - wall - 1, z],
        d["headerDiameter"],
        wall + 2,
        target="Sealed cup",
    )
    cyl(
        "Potted header",
        [x, y - depth - (wall + d["headerLength"]) / 2, z],
        d["headerDiameter"],
        d["headerLength"],
        "optic",
    )
    box(
        "Head envelope",
        [x - d["shoeLength"] / 2, y - d["shoeDepth"] + lift, z - d["shoeHeight"] / 2],
        [d["shoeLength"], d["shoeDepth"], d["shoeHeight"]],
        "head",
    )
    opt = d["opticSide"]
    box(
        "Optical port",
        [x - opt / 2, y + lift - 1, z - opt / 2],
        [opt, through, opt],
        target="Port fairing",
    )
    patch("Optical window", opt / 2, opt / 2, lift, "optic")
    # Narrow webs transmit rim loads into the existing C1 floors.
    g = d["tieGauge"]
    tw = d["tieWidth"]
    top = 1000 * (c["railBase"] - c["frameHeight"])
    for sign, side, station in (
        (-1, "Aft", c["aftFrameX"]),
        (1, "Fore", c["midFrameX"]),
    ):
        edge = x + sign * l
        origin = edge if sign < 0 else edge - tw
        box(side + " cheek", [origin, y - t - g, z - h], [tw, g, top - z + h], "web")
        end = 1000 * (station + sign * c["frameGauge"] / 2)
        box(
            side + " foot",
            [min(edge, end), y - t - g, top - tw],
            [abs(edge - end), g, tw],
            "web",
        )
        pos = x + sign * d["pitchX"] / 2
        block = side + " insert bar"
        box(
            block,
            [pos - d["bossWidth"] / 2, y - t - d["bossDepth"], z - d["bossHeight"] / 2],
            [d["bossWidth"], d["bossDepth"], d["bossHeight"]],
            "web",
        )
        for row in CASES[case]:
            label = side + " " + str(row + 2)
            level = z + row * d["pitchZ"] / 2
            pin = case == "F1-pins" and row == 1
            cyl(
                label + " blind seat",
                [pos, y - d["blindDepth"], level],
                "Fpilot",
                d["blindDepth"],
                target=block,
            )
            cyl(
                label + " backing clearance",
                [pos, y - t - 1, level],
                "Fpilot",
                t + 2,
                target="Load flange",
            )
            cyl(
                label + " bore",
                [pos, y + lift - 1, level],
                "Fbore",
                through,
                target="Port fairing",
            )
            start = y + d["land"]
            if not pin:
                cyl(
                    label + " recess",
                    [pos, start + lift, level],
                    "Frecess",
                    through,
                    target="Port fairing",
                )
            if not withdrawn or pin:
                cyl(
                    label + (" dowel" if pin else " shank"),
                    [pos, start - d["reach"], level],
                    "Fscrew",
                    d["reach"],
                )
                if not pin:
                    cyl(label + " head", [pos, start, level], "Fhead", d["headHeight"])
            cyl(
                label + " insert",
                [pos, y - d["blindDepth"], level],
                "Fpilot",
                d["blindDepth"],
            )
            cyl(
                label + " thread surrogate",
                [pos, y - d["blindDepth"] - 1, level],
                "Fscrew",
                d["blindDepth"] + 2,
                target=label + " insert",
            )
    colors = dict(
        fixed="#316079",
        web="#407F89",
        face="#D98A32",
        head="#E9B567",
        optic="#31BFC0",
        steel="#A9B9CA",
    )
    for group, names in groups.items():
        add("appearance.assign", bodies=names, color=colors[group])
    add("inspect.interference")
    return ops, groups


def build(out, case, ops, groups):
    """Save a native and STEP assembly and verify closure, volumes and clashes."""
    path = out / (case + ".json")
    path.write_text(json.dumps(dict(commands=ops)), encoding="utf8")
    sc = path.with_suffix(".sc")
    step = path.with_suffix(".step")
    run = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(path),
            "--save",
            str(sc),
            "--out",
            str(step),
            "--chord",
            "0.08",
            "--out",
            str(path.with_suffix(".obj")),
            "--results",
        ],
        capture_output=True,
        text=True,
    )
    if run.returncode:
        raise RuntimeError(run.stderr[:500] + run.stdout[-480:])
    report = json.loads(run.stdout)
    checks = [r for r in report if "planar_dof" in r]
    if len(checks) != (64 if case == "F1-C1" else 39) or any(
        t["dof"] or t["profiles"] != 1 or t["status"] != "solved" for t in checks
    ):
        raise ValueError("Unconstrained sections")
    clash = report[-1]
    if (
        clash["count"]
        or clash["unchecked"]
        or clash["pairs_not_checked"]
        or clash["budget_exceeded"]
    ):
        raise ValueError(f"Interference: {str(clash)[:600]}")
    native = chassis.measure(sc)
    exchange = chassis.measure(step)
    names = {b["name"]: b["volume_mm3"] for b in native["bodies"]}
    if set(names) != set(sum(groups.values(), [])) or clash["checked"] != len(names):
        raise ValueError("Unexpected body list")
    if not np.allclose(
        sorted(names.values()),
        sorted(b["volume_mm3"] for b in exchange["bodies"]),
        rtol=1e-5,
    ):
        raise ValueError("STEP volume mismatch")
    return dict(
        bodies=len(names),
        sections=len(checks),
        volumeCm3={
            k: sum(names[n] for n in group) / 1000 for k, group in groups.items()
        },
        clashes=clash["count"],
    )


def main():
    """Generate the F1 comparison under the supplied review directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    out = args.output
    out.mkdir(exist_ok=True, parents=True)
    p, c, d, loads, provenance = inputs()
    r = hull.evaluate(p)
    data = screen(p, c, d, loads, r)
    data.update(dimensionsMm=d, probes=loads, provenance=provenance)
    print(data["marginsMm"])
    data["designs"] = {}
    for case in [*CASES, "F1-open"]:
        ops, groups = commands(
            d, c, r, case if case in CASES else "F1", withdrawn=case == "F1-open"
        )
        result = build(out, case, ops, groups)
        print(case, result, flush=True)
        data["designs"][case] = result
    # Reuse actual C1 commands with the separate dry-tray and pump envelopes.
    _, fixture, structure, _ = chassis.commands(p, c, r)
    ops, groups = commands(d, c, r)
    combined = fixture[:-1] + ops
    data["designs"]["F1-C1"] = build(
        out, "F1-C1", combined, structure | {"F1-" + k: v for k, v in groups.items()}
    )
    print("Integrated", data["designs"]["F1-C1"], flush=True)
    scaled = chassis.measure(
        out / "F1.sc", "--param", f"Fbore={d['bore'] * 1.05:.9g}mm"
    )
    nominal = chassis.measure(out / "F1.sc")

    def face_volume(record):
        return next(
            b["volume_mm3"] for b in record["bodies"] if b["name"] == "Port fairing"
        )

    delta = face_volume(nominal) - face_volume(scaled)
    if not np.isclose(
        delta, np.pi * d["bore"] ** 2 * (1.05**2 - 1) * d["land"], rtol=1e-4
    ):
        raise ValueError("Four bore diameters did not track the parameter")
    data["boreProbeMm3"] = delta
    fixed = data["designs"]["F1"]["volumeCm3"]
    data["fixedSolidPETGg"] = (fixed["fixed"] + fixed["web"]) * c["printDensity"] / 1000
    data["fixedSolidPETGWithoutRimg"] = (
        data["fixedSolidPETGg"]
        - next(b["volume_mm3"] for b in nominal["bodies"] if b["name"] == "Bond rim")
        * c["printDensity"]
        / 1e6
    )
    data["solidcraft"] = subprocess.check_output(
        ["solidcraft-cli", "--version"], text=True
    ).strip()
    # Sample outward protrusion only. Internal surfaces cannot establish
    # a minimum recess, and a mesh cannot qualify the actual finished seam.
    width = chassis.sections(r)
    outer = {}
    name = ""
    for line in (out / "F1.obj").read_text().splitlines():
        if line.startswith("o "):
            name = line[2:]
        elif line.startswith("v ") and name in {
            "Port fairing",
            "Optical window",
            "Bond rim",
        }:
            outer.setdefault(name, []).append([float(q) for q in line.split()[1:]])
    data["maxOutboardMm"] = {}
    for name, points in outer.items():
        x, y, z = np.asarray(points).T
        data["maxOutboardMm"][name] = float(max(y - width(x, z)))
    if len(outer) != 3 or not np.isfinite(list(data["maxOutboardMm"].values())).all():
        raise ValueError("Invalid fairing mesh")
    data["driver"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    data["frameDriver"] = hashlib.sha256(
        Path(chassis.__file__).read_bytes()
    ).hexdigest()
    data["artifacts"] = {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for case in data["designs"]
        for ext in (".sc", ".step", ".obj", ".json")
        for f in [out / (case + ext)]
    }
    (out / "comparison.json").write_text(
        json.dumps(data, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
