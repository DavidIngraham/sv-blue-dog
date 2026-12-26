"""Build the SC-01/PV2 working assembly natively in SolidCraft.

All construction is in vessel millimetres, x forward, y port, z up. This is
a packaging, mass and load-path study. Each contributor remains an editable
native file. Linked component builders own drive, radio and rig dimensions.
No numerical or procurement acceptance follows from a completed CAD build.
"""

from __future__ import annotations

import argparse
import json
from math import pi
from pathlib import Path
import subprocess

from sysml_python import execution_session
from . import integrated as sim, pv2, storm

ROOT = sim.ROOT
OUT = ROOT / "projects/vessel/assembly/candidates/reference/cad"
WORK = ROOT / "build/analysis/pv2-production"
STAGE = WORK / "staged"
K1 = sim.CAD / "K1/K1.sc"
FRAME = K1.with_name("K1-C1.sc")
HEAD = ROOT / "projects/vessel/sensors/wind/cad/up/DFM/Stock.sc"
SOLAR = sim.CAD / "PV2/PV2.sc"
S1 = ROOT / "projects/vessel/actuation/servo/cad"
PD1 = ROOT / "projects/vessel/power/distribution/cad/PD1.kicad_pcb"
AIS = ROOT / "projects/vessel/sensors/ais/cad/n1/Node_AIS.kicad_pcb"
TARGETS = {
    "R1": OUT / "Rudder/R1.sc",
    "Backbone": FRAME,
    "Skin": K1.with_name("Skin.sc"),
    "PV2-Lanes": SOLAR,
    "W1G-Stock": HEAD,
    "Drive-Wing": S1 / "S1-Wing.sc",
    "Drive-Rudder": S1 / "S1-Rudder.sc",
}
P = "BlueDogScienceHull::productionFit."
B = "BlueDogScienceHull::buildRig."


@execution_session()
def setup():
    """Read a coherent production fit, its rig, P45B pack and powered axes."""
    m = sim.science.science_model()

    def inputs(root, names):
        return {k: m.eval(root + k) for k in names.split()}

    values = inputs(
        P,
        "configurationId source cellOD cellHeight cellPitch trayX trayY trayFloor mastApertureM lowerBearingZ upperBearingZ bearingPitchM mastJournalM pressureSkinM deckGaugeM",
    )
    rig = inputs(B, "outerM innerM linearKgM overlapM projectionM stockM stockTopM")
    pack = inputs(
        "BlueDogScience::trialPack.", "cells cellKg nameplateWh massKg supportKg"
    )
    geom = inputs(
        "BlueDogScience::vessel.hull.",
        "mast arm deck labBottom labLength labWidth labX skinKgM2 ballastDensity waterDensity",
    )
    tip = inputs("BlueDogScienceHull::integratedTrial.", "windArmM")
    from tools.boat_analysis.geometry import chassis

    values["frame"] = inputs(
        "BlueDogChassis::serviceHull.",
        "plateM bulkheadM tabWidthM glassDensity glassModulusPa glassBendingPa glassShearPa glassBearingPa wetBondPa backingM plateClearanceM deckSeatM gasketM sealFraction coverM mountBoreM toolM pumpFloorM wingMinX wingMaxX wingHalfY wingFootZ helmMinX helmMaxX helmHalfY helmFootZ dryHeadM invertedHeadM inspectionMultiplier insertAftM insertToeForeM insertTowerForeM insertMainAftM insertMainForeM insertInnerM insertToeOuterM insertTowerOuterM insertMainOuterM insertToeBottomM insertToeTopM insertMainBottomM insertTopM insertDensity wetVolumeFraction sealPressurePa sealReferenceK sealHotK sealColdK gasketForceMinPa gasketForceMaxPa screwMaxNm",
    )
    values["C1"] = chassis.inputs()
    values["limits"] = inputs(
        "BlueDogScienceHull::structuralScreen.",
        "serviceRatio yieldRatio ultimateRatio instabilityRatio brittleRatio damageLimit gravity serviceG survivalG",
    )
    collars, preferred = storm.fit(m)
    if values["source"] != OUT.relative_to(ROOT).as_posix() or pack["cells"] != 32:
        raise ValueError("Unexpected assembly or battery arrangement")
    result = (
        values
        | rig
        | pack
        | geom
        | tip
        | dict(rails=collars, solar=pv2.design(m), runtime=sim.science.REVISION)
    )
    sim.loop.write(WORK / "parameters.json", result)
    return result


def invoke(*args):
    """Call the modeling engine, preserving diagnostics on failed rebuilds."""
    proc = subprocess.run(
        ["solidcraft-cli", *map(str, args)], capture_output=True, encoding="utf-8"
    )
    if proc.returncode:
        raise RuntimeError(
            "SolidCraft "
            + " ".join(map(str, args))
            + "\n"
            + proc.stderr[-1150:]
            + proc.stdout[-500:]
        )
    return proc.stdout


def history(path):
    """Replay native construction history, retaining user dimensions and constraints."""
    temp = WORK / (path.stem + "-commands.json")
    invoke("script", path, "--out", temp)
    return json.loads(temp.read_bytes())["commands"]


def measure(file):
    """Reopen the native model and reject failed features, open solids or defaults."""
    data = json.loads(invoke("eval", file))
    for body in data["bodies"]:
        if not body["closed"] or body["volume_mm3"] <= 0:
            raise ValueError("Unclosed body " + body["name"])
    return data


class Part:
    """Issue feature commands and dimensional material cards in native order."""

    def __init__(self, name, base=None):
        self.name = name
        self.base = base
        self.commands = []
        self.cards = {}

    def add(self, command, **params):
        """Append one named modeling command without evaluating it yet."""
        self.commands.append(dict(command=command, params=params))

    def stock(self, key, density, color, bodies, *, metal=0.0, rough=0.5):
        """Set density in g/cm3. Effective cards include unresolved voids explicitly."""
        bodies = [bodies] if isinstance(bodies, str) else list(bodies)
        if not bodies:
            return
        if key not in self.cards:
            self.add(
                "material.create",
                name=key,
                density_g_cm3=density,
                color=color,
                pbr=dict(metallic=metal, roughness=rough, dielectric_ior=1.5),
            )
            self.cards[key] = density
        if self.cards[key] != density:
            raise ValueError(key + " has multiple densities")
        self.add("material.assign", material=key, bodies=bodies)
        self.add(
            "appearance.assign",
            bodies=bodies,
            color=color,
            pbr=dict(metallic=metal, roughness=rough, dielectric_ior=1.5),
        )

    def feature(self, kind, name, target, mode, **kw):
        """Limit a boolean operation to one participant or create an independent body."""
        detail = (
            dict(operation=mode, participants=[target])
            if target
            else dict(operation="new", body_name=name)
        )
        self.add("solid." + kind, name=name, **kw, **detail)

    def box(self, name, corner, size, target=None, mode="cut"):
        """Define stock by its lower Cartesian corner and three edge lengths."""
        self.feature(
            "box",
            name,
            target,
            mode,
            corner=list(corner),
            length=size[0],
            width=size[1],
            height=size[2],
        )

    def cyl(self, name, x, y, z, d, h, target=None, mode="cut", axis="Z"):
        """Take a diameter and extend from the base along the positive axis."""
        self.feature(
            "cylinder",
            name,
            target,
            mode,
            base=[x, y, z],
            axis=axis,
            diameter=d,
            height=h,
        )

    def tube(self, name, x, y, z, od, bore, h):
        """Create a sleeve with a through bore and two planar end faces."""
        self.cyl(name, x, y, z, od, h)
        self.cyl(name + " bore", x, y, z - 0.5, bore, h + 1, name)

    def add_part(self, file, label, translation):
        """Link a native component with its neutral translation."""
        self.add(
            "component.insert_design", path=str(file), name=label, translate=translation
        )

    def save(self, *, step=False, interference=False):
        """Save an editable native model, record exact reimported properties and issues."""
        script = WORK / (self.name + ".json")
        output = staged(self.name)
        output.parent.mkdir(exist_ok=True, parents=True)
        if interference:
            self.add("inspect.interference", budget_s=240)
        sim.loop.write(script, dict(commands=self.commands))
        args = [
            "run",
            script,
            "--save",
            output,
            "--results",
            "--json-out",
            WORK / (self.name + "-operations.json"),
        ]
        if self.base:
            args.extend(["--in", self.base])
        if step:
            args.extend(["--out", output.with_suffix(".step")])
        invoke(*args)
        data = measure(output)
        sim.loop.write(WORK / (self.name + "-measured.json"), data)
        print(
            self.name,
            data["body_count"],
            round(sum(b["mass_g"] for b in data["bodies"]), 1),
            "g",
            flush=True,
        )
        return data


def target(name):
    """Map an analysis role to one current native design in the project."""
    return TARGETS.get(name, OUT / (name + ".sc"))


def staged(name):
    """Build a portable mirror. Relative component links survive promotion."""
    return STAGE / target(name).relative_to(ROOT)


def frame(p):
    """Build the K1 chassis with the fitted partitions, drive strongbacks and service trunk."""
    from .service_hull import backbone

    return backbone(p)


def masthead(p):
    """Keep stock machining, transfer the weighed tube rate once, flag surrogate densities."""
    if any(b["material"] == "RBJ 7-8 cross ply" for b in measure(HEAD)["bodies"]):
        return reuse("W1G-Stock")
    a = Part("W1G-Stock", HEAD)
    stock = {b["name"]: b["volume_mm3"] for b in measure(HEAD)["bodies"]}
    names = set(stock)
    slices = json.loads(HEAD.with_name("Slices.json").read_bytes())

    def material(name, density, color, *body, metal=0.0):
        a.stock(name, density, color, list(body), metal=metal)
        names.difference_update(body)

    tube = p["linearKgM"] * 4 / (pi * (p["outerM"] ** 2 - p["innerM"] ** 2)) * 1e-3
    material("RBJ 7-8 cross ply", tube, "#485d67", "Wing spar end")
    material("316L", 8.0, "#b7bdc2", "Headed reflector post", metal=0.84)
    material("W1G FR4", 1.85, "#08795a", "W1G PCB")
    material("W1G mounted parts effective", 0.5, "#203140", "Parts envelope")
    material(
        "Manorshi effective",
        2.35,
        "#999e9e",
        *sorted(n for n in names if "Manorshi" in n),
        metal=0.54,
    )
    material(
        "Dowsil seal trial",
        1.12,
        "#6c7b82",
        *sorted(n for n in names if "seal" in n.lower()),
    )
    for body, parts in [
        ("H1 transition", ["Tip", "Core"]),
        ("Spar insert", ["Plug"]),
        ("Insulating seat", ["Seat"]),
        ("Drain deck", ["Deck"]),
        ("Rain reflector", ["Reflector"]),
    ]:
        grams = sum(float(slices[k]["stats"][-1].split(":")[-1]) for k in parts)
        material(
            "W1G ASA gross slice " + " ".join(parts),
            1000 * grams / stock[body],
            "#e3e4df",
            body,
        )
    if names:
        raise ValueError(f"Unaccounted W1G solids {names}")
    result = a.save()
    mass = next(b["mass_g"] for b in result["bodies"] if b["name"] == "Wing spar end")
    expected = 1000 * (p["overlapM"] + p["projectionM"]) * p["linearKgM"]
    if abs(mass - expected) > 0.001:
        raise ValueError("Masthead tube overlap mass changed")
    return result


def _inner(a, commands, first, last, index, gauge, deck):
    """Affine inner control curves retain sharp leading edges without a failed inward offset.

    Use distinct editable loft cuts and thicken edges locally, leaving a
    wider tail land on the blade. The result is not a constant-gauge mould.
    """
    from copy import deepcopy

    inner = deepcopy(commands[first:last])
    name = commands[last]["params"]["feature"]["name"]
    sections = []
    for j, b in enumerate(inner):
        f = b["params"]["feature"]
        index += 1
        f["name"] = name + " cavity " + str(j)
        f["id"] = index
        f["param_names"] = ["d" + str(index + 300)]
        plane = f["plane"]
        z = float(plane["distance"])
        if name == "Closed hull":
            z += gauge if j < 4 else (0 if j < 7 else -deck)
            dx = 4
        else:
            z += gauge if j == 0 else -gauge if j == len(inner) - 1 else 0.0
            dx = 3
        plane["distance"] = str(z)
        points = f["sketch"]["points"][1:]
        low = min(b["pos"][0] for b in points)
        high = max(b["pos"][0] for b in points)
        width = max(b["pos"][1] for b in points)
        start = low + dx if name != "Sealed blade" else -232
        for point in points:
            x, y = point["pos"]
            x = start + (high - dx - start) * (x - low) / (high - low)
            y *= 1.0 - (gauge + 0.4) / width
            point["pos"] = [x, y]
            point["exprs"] = {k: f"{v:.10f} mm + 0*Kpin" for k, v in zip("xy", (x, y))}
        a.commands.append(b)
        sections.append(dict(sketch=index, profiles=dict(type="all")))
    index += 1
    a.add(
        "timeline.add",
        feature=dict(
            id=index,
            type="loft",
            name=name + " internal laminate face",
            operation="cut",
            sections=sections,
            participants=[name],
            suppressed=False,
        ),
    )
    return index


def shell(p):
    """Hollow the three displacement solids, separate the deck apertures and wet penetrations."""
    a = Part("Skin")
    source = history(K1)
    a.commands = source[:23]
    n = a.commands[-1]["params"]["feature"]["id"]
    for first, last in [(3, 11), (12, 15), (16, 21)]:
        n = _inner(
            a, source, first, last, n, p["pressureSkinM"] * 1000, p["deckGaugeM"] * 1000
        )
    hull = "Closed hull"
    blade = "Sealed blade"
    shoe = "Ballast shoe"
    # Through-tube openings stop at the sleeve. Keep the blind cups.
    for x, z in [(-155, -137), (45, -137), (-175, -317), (-80, -317)]:
        a.cyl(f"Pin sleeve {x}", x, -96, z, 10.15, 192, blade, axis="Y")
        a.box(
            f"Cup inlet {x}",
            (x - 16.9, -17.9, -335.5 if z < -200 else -110),
            (33.8, 35.8, 6),
            blade,
        )
    a.cyl("Steering lower gland", -520, 0, -100, 32, 93, hull)
    from .service_hull import service_openings

    service_openings(a, p, hull)
    a.stock("Contoured PETG and glass study", 1.28, "#174e67", hull)
    a.stock("Keel laminate trial", 1.32, "#247e8c", blade)
    a.stock("Shoe laminate trial", 1.32, "#ce6733", shoe)
    return a.save()


def deck(p):
    """Fit hard stops, pressure hardware and a lift-off cassette for each PV lane."""
    from .service_hull import deck

    return deck(p)


def battery(p):
    """Two matched half-pack trays with slotted lift ears and a removable top retainer."""
    a = Part("Pack")
    ox = p["trayX"] * 1000
    pitch = p["cellPitch"] * 1000
    d = p["cellOD"] * 1000
    h = p["cellHeight"] * 1000
    floor = p["trayFloor"] * 1000
    cells = []
    cases = []
    straps = []
    for i, side in enumerate(("Port", "Starboard")):
        y = p["trayY"] * 1000 * (1 if i == 0 else -1)
        tray = side + " 16 cell liner"
        lid = side + " pack top"
        cases.extend([tray, lid])
        a.box(tray, (ox - 92, y - 25, floor), (184, 50, 77))
        a.box(
            side + " insulated bay",
            (ox - 90.5, y - 23.5, floor + 2),
            (181, 47, 76),
            tray,
        )
        a.box(lid, (ox - 92, y - 25, floor + 77), (184, 50, 2))
        for end in [-1, 1]:
            tab = side + " lift slot " + str(end)
            a.box(
                tab, (ox + end * 65 - 10, y - 9, floor + 79), (20, 18, 11), lid, "join"
            )
            a.box(
                tab + " relief",
                (ox + end * 65 - 7, y - 10, floor + 80),
                (14, 20, 6),
                lid,
            )
        for face, z in [("Upper", floor + 3 + h), ("Lower", floor + 2.75)]:
            for j in range(2):
                plate = side + " " + face + " isolated collector " + str(j + 1)
                a.box(plate, (ox - 87, y - 11.25 + j * pitch - 5, z), (174, 10, 0.25))
                straps.append(plate)
        for j in range(16):
            name = f"{side} P45B {j + 1:02d}"
            cells.append(name)
            a.cyl(
                name,
                ox + (j % 8 - 3.5) * pitch,
                y + (j // 8 - 0.5) * pitch,
                floor + 3,
                d,
                h,
            )
    a.stock(
        "Molicel P45B rated upper mass",
        p["cellKg"] * 1e6 / (pi * (d / 2) ** 2 * h),
        "#4c8984",
        cells,
        metal=0.12,
    )
    a.stock("P45B tray PETG", 1.27, "#344957", cases)
    a.stock("Collector nickel trial", 8.90, "#b1babd", straps, metal=0.92)
    return a.save()


def reuse(name):
    """Validate and reuse a materialized article when regenerating in place."""
    from shutil import copyfile

    source = target(name)
    data = measure(source)
    bodies = {body["name"]: body for body in data["bodies"]}
    if any(not b["material"] or b["material"] == "Default" for b in bodies.values()):
        raise ValueError(f"Unassigned materials in {source}")
    if name == "W1G-Stock" and abs(bodies["Wing spar end"]["mass_g"] - 19.3305) > 0.001:
        raise ValueError("Head and tube out of sync")
    staged(name).parent.mkdir(parents=True, exist_ok=True)
    copyfile(source, staged(name))
    sim.loop.write(WORK / (name + "-measured.json"), data)
    return data


def assembly(p, *, reef=False, partial=False, step=False):
    """Place linked components in vessel coordinates and measure every independent body."""
    from shutil import copyfile

    wing = "Rig720" if reef else "Rig960"
    span = p["rails"]["reefSpanM" if reef else "referenceSpanM"]
    tip_z = 1000 * (p["deck"] + span + p["windArmM"]) - 14.5
    label = "SC01" if not reef else "SC01-storm"
    x1 = p["mast"] * 1000
    names = {
        "Skin": [0, 0, 0],
        "Backbone": [0, 0, 0],
        "Pack": [0, 0, 0],
        "Access": [0, 0, 0],
        "Drive-Wing": [0, 0, 0],
        "Drive-Rudder": [0, 0, 0],
        "W1G-Stock": [x1, 0, tip_z],
        wing: [0, 0, 0],
        "Station": [0, 0, 0],
        "Power": [0, 0, 0],
        "Radio": [0, 0, 131 + (span * 1000 - 6) / 2],
        "Service": [0, 0, 0],
        "PV2-Lanes": [0, 0, 0],
        "R1": [0, 0, 0],
    }
    if reef:
        names["Shoulders"] = [0, 0, 0]
    a = Part(label)
    index = {}
    for name, shift in names.items():
        file = staged(name)
        if name in {wing, "R1"} and target(name).exists():
            file.parent.mkdir(parents=True, exist_ok=True)
            copyfile(target(name), file)
        if partial and name in [
            "Drive-Wing",
            "Drive-Rudder",
            "Radio",
            "Rig960",
            "Rig720",
            "W1G-Stock",
            "Shoulders",
        ]:
            continue
        if not file.exists() and partial:
            print("Unavailable", name, flush=True)
            continue
        a.add_part(file, name, shift)
        index[target(name).relative_to(ROOT).as_posix()] = dict(
            name=name, translateMm=shift
        )
    a.add("component.links")
    result = a.save(interference=True, step=step)
    ops = json.loads((WORK / (label + "-operations.json")).read_bytes())
    sim.loop.write(WORK / (label + "-index.json"), index)
    sim.loop.write(WORK / (label + "-clashes.json"), ops[-1])
    print(str(ops[-1])[:480])
    return result


def interference(file):
    """Require a complete native clearance run on the specified saved design."""
    script = WORK / "inspect.json"
    sim.loop.write(
        script,
        dict(commands=[dict(command="inspect.interference", params=dict(budget_s=90))]),
    )
    data = json.loads(invoke("run", script, "--in", file, "--results"))[-1]
    if any(
        data[k]
        for k in [
            "count",
            "pairs_not_checked",
            "skipped_pairs",
            "truncated",
            "budget_exceeded",
        ]
    ):
        raise ValueError(f"Incomplete or interfering model {file} {str(data)[:420]}")
    return data


def transfer_materials():
    """Bind the corrected W1G material assignments without changing its dimensions."""
    from shutil import copyfile
    from hashlib import sha256

    fit = HEAD.with_name("Fit.json")
    cards = json.loads(fit.read_bytes())
    src = staged("W1G-Stock")
    before, after = measure(HEAD), measure(src)
    for b, c in zip(before["bodies"], after["bodies"], strict=True):
        if b["name"] != c["name"] or abs(b["volume_mm3"] - c["volume_mm3"]) > 1e-4:
            raise ValueError("Unexpected W1G geometry change")
    check = interference(src)
    for file in [HEAD, HEAD.with_suffix(".step")]:
        if cards["sha256"][file.name] != sha256(file.read_bytes()).hexdigest():
            raise ValueError("Existing head unaccounted for")
    cards["stock"] = {
        k: check[k] for k in ("count", "pairs_candidate", "pairs_not_checked")
    }
    cards["sha256"][HEAD.name] = sha256(src.read_bytes()).hexdigest()
    copyfile(src, HEAD)
    fit.write_text(
        json.dumps(cards, indent=2, ensure_ascii=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


def transfer_fit():
    """Recheck new K1-C1 bodies and PV2 sections independently of the displacement study."""
    from shutil import copyfile
    from hashlib import sha256

    src = staged("Backbone")
    data = measure(src)
    check = interference(src)
    if not {"Mast port shear cheek", "Helm port shear cheek"} <= {
        b["name"] for b in data["bodies"]
    } or any(s["dof"] != 0 for s in data["sketches"]):
        raise ValueError("Backbone needs renewed geometry review")
    invoke("run", "--in", src, "--out", src.with_suffix(".step"))
    exchange = sim.chassis.measure(src.with_suffix(".step"))
    if (
        len(exchange["bodies"]) != len(data["bodies"])
        or abs(exchange["total"]["volume_mm3"] - data["total"]["volume_mm3"]) > 1.0
    ):
        raise ValueError("Frame STEP differs from native frame")
    path = FRAME.with_name("comparison.json")
    result = json.loads(path.read_bytes())
    record = result["cad"]["K1-C1"]
    by_name = {b["name"]: b["volume_mm3"] for b in data["bodies"]}
    members = {k: [b for b in v if b in by_name] for k, v in record["groups"].items()}
    members["serviceHull"] = sorted(
        by_name.keys()
        - {b for k, names in members.items() if k != "serviceHull" for b in names}
    )
    record.update(
        mm3=by_name,
        bodies=len(by_name),
        sections=len(data["sketches"]),
        clashes=check["count"],
        groups={k: v for k, v in members.items() if v},
        applicability="Current frame fit only. Original K0, K1 and K1-frame mass and displacement study excludes deck access solids and drive installation.",
        reserves=[
            "Pump reserve only",
            "Pump lift clearance",
            "Dry tray lift clearance",
        ],
    )
    for file in [src, src.with_suffix(".step")]:
        dst = FRAME.with_name(file.name)
        if sha256(dst.read_bytes()).hexdigest() != result["sha256"][dst.name]:
            raise ValueError("Frame updated during build")
        result["sha256"][dst.name] = sha256(file.read_bytes()).hexdigest()
    for suffix in (".obj", ".json"):
        result["sha256"].pop("K1-C1" + suffix, None)
    pv = staged("PV2-Lanes")
    pv_report = json.loads(pv.with_name("comparison.json").read_bytes())
    if pv_report["solids"] != 240 or pv_report["assemblies"] != 12:
        raise ValueError("Array sections absent")
    for file in [pv, pv.with_suffix(".step")]:
        if sha256(file.read_bytes()).hexdigest() != pv_report["sha256"][file.name]:
            raise ValueError("Array changed during fit")
    for file in [src, src.with_suffix(".step")]:
        copyfile(file, FRAME.with_name(file.name))
    for file in [pv, pv.with_suffix(".step"), pv.with_name("comparison.json")]:
        copyfile(file, SOLAR.with_name(file.name))
    path.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def footprint_map(source):
    """Read Rev D and N1 KiCad F.Fab bounds and footprints in front-view board axes.

    Only straight-edged outlines and unmirrored orthogonal mating footprints
    are accepted. The PCB file remains authoritative for routing and mating.
    """
    import re
    from math import cos, sin, radians

    text = source.read_text(encoding="utf-8")

    def points(pattern, block, layer):
        for curve in re.findall(pattern, block, re.S):
            if f'(layer "{layer}")' in curve:
                for x, y in re.findall(r"\((?:start|end) ([-\d.]+) ([-\d.]+)\)", curve):
                    yield float(x), float(y)

    outline = list(points(r"\(gr_(?:line|rect)\n.*?\n\t\)", text, "Edge.Cuts"))
    if len(outline) != 8:
        raise ValueError(f"Update outline for {source}")
    x, y = zip(*outline)
    x0, y0 = min(x), max(y)
    parts = {}
    for block in re.findall(r'\(footprint ".*?\n\t\)', text, re.S):
        ref = re.search(r'\(property "Reference" "([^"]+)"', block)[1]
        if ref[0] not in "JUH" or ref.startswith("UM"):
            continue
        name = re.search(r'\(property "Value" "([^"]+)"', block)[1]
        x1, y1, *angle = map(float, re.search(r"\(at ([^)]+)", block)[1].split())
        tx, ty = x1 - x0, y0 - y1
        t = radians(angle[0] if angle else 0.0)
        bounds = list(points(r"\(fp_(?:line|rect)\n.*?\n\t\t\)", block, "F.Fab"))
        fab = None
        if bounds:
            u, v = zip(
                *[
                    (tx + cos(t) * a + sin(t) * b, ty + sin(t) * a - cos(t) * b)
                    for a, b in bounds
                ]
            )
            fab = [min(u), min(v), max(u) - min(u), max(v) - min(v)]
        parts[ref] = dict(
            at=(tx, ty),
            name=name,
            fab=fab,
            footprint=block.split('"')[1],
            angle=round(t, 6),
        )
    return (
        max(x) - min(x),
        max(y) - min(y),
        float(re.search(r"\(thickness ([\d.]+)\)", text)[1]),
        parts,
    )


def board(a, source, base):
    """Place real hole patterns, connector housings and controlling package outlines."""
    from math import cos, sin

    x, y, z = base
    L, W, T, parts = footprint_map(source)
    pd = source == PD1
    prefix = "PD1" if pd else "N1"
    name = prefix + " PS1 main board" if pd else "N1 AIS receiver"
    if (L, W, T) != ((94, 100, 1.6) if pd else (24, 40, 1.6)):
        raise ValueError("Revise enclosure for " + prefix)
    a.box(name, base, (L, W, T))
    for k, item in sorted(parts.items()):
        cx, cy = item["at"]
        pin = x + cx
        py = y + cy
        q = prefix + " " + k + " " + item["name"]
        if k.startswith("H"):
            a.cyl(q, pin, py, z - 0.1, 3.2, T + 0.2, name)
            stand = prefix + " stand " + k
            a.tube(stand, pin, py, z - 8, 6, 3.2, 8)
            a.stock("PCB carrier nylon", 1.14, "#ccd6d3", stand)
            screw = prefix + " fastener " + k
            a.cyl(screw, pin, py, z + T - 12, 3, 12)
            a.cyl(screw + " head", pin, py, z + T, 5.5, 3, screw, "join")
            a.stock("A2 screw", 7.92, "#b2babe", screw, metal=0.86)
        elif not pd and k == "J1":
            for sign in [-1, 1]:
                a.cyl(
                    q + str(sign), pin + 2.54 * sign, py, z - 0.1, 1.35, T + 0.2, name
                )
        elif k.startswith("J"):
            molex = "Molex" in item["footprint"]
            X, Y, dx, dy = item["fab"]
            H = 13.0 if molex else 7.0 if pd else 4.25
            a.box(q, (x + X, y + Y, z + T), (dx, dy, H))
            a.box(
                q + " socket",
                (x + X + 0.8, y + Y + 0.8, z + T + 2),
                (dx - 1.6, dy - 1.6, H - 1),
                q,
            )
            a.stock("PA66 header", 1.15, "#e5dfc9", q)
            count = (
                2 if molex else int(item["footprint"].split("_1x")[-1][:2]) if pd else 0
            )
            for row in range(2 if molex else 1):
                for j in range(count):
                    t = item["angle"]
                    u = j * (4.2 if molex else 2.5)
                    v = -4.2 * row
                    px = pin + u * cos(t) - v * sin(t)
                    yy = py + u * sin(t) + v * cos(t)
                    # A reduced mating pin reserves each center for harness review.
                    post = prefix + " " + k + " pin " + str(j + 1 + row * count)
                    a.box(post, (px - 0.3, yy - 0.3, z + T + 2), (0.6, 0.6, H - 2.5))
                    a.stock("Header pin plated", 8.6, "#b99b57", post, metal=0.9)
        elif k in {"U1", "U2", "U3", "U7", "U20", "U30", "U31", "U40", "U41", "U51"}:
            if pd and k == "U51":
                X, Y, dx, dy = item["fab"]
                a.box(q, (x + X, y + Y, z + T), (dx, dy, 10.2))
            else:
                size = {
                    "U30": (10, 10, 1.6),
                    "U31": (3.9, 4.9, 1.75),
                    "U1": (2, 3, 1) if pd else (6, 6, 0.9),
                    "U2": (2.9, 1.6, 1.1),
                    "U20": (5, 6, 1),
                    "U40": (1.6, 2.1, 0.9),
                    "U41": (1.6, 2.1, 0.9),
                }.get(k, (3, 3, 1))
                a.box(q, (pin - size[0] / 2, py - size[1] / 2, z + T), size)
            a.stock("IC package effective", 1.9, "#182c32", q)
    a.stock("Populated FR4 effective", 2.37, "#176680" if pd else "#287769", name)


def power():
    """Stack PD1 on a lift-out bridge above a separate protection board."""
    a = Part("Power")
    board(a, PD1, (-297, -68, 48))
    supports = []
    for sign in [-1, 1]:
        x = -250 + 42 * sign
        beam = "PD1 support " + str(sign)
        a.box(beam, (x - 6, -73, 29), (12, 110, 11))
        a.box(beam + " lightening", (x - 7, -55, 31), (14, 74, 7), beam)
        for sy in [-1, 1]:
            a.cyl(beam + " insert " + str(sy), x, 45 * sy - 18, 34, 3.2, 7, beam)
        supports.append(beam)
    a.box("P45B BMS circuit trial", (-304, -43, 21), (105, 48, 1.6))
    a.box("BQ76922", (-272, -25, 22.6), (5, 5, 1))
    a.stock("BMS board effective", 2.25, "#28756b", "P45B BMS circuit trial")
    a.stock("IC package effective", 1.9, "#182c32", "BQ76922")
    tray = "Battery protection pan"
    a.box(tray, (-306, -45, 11), (109, 52, 10))
    a.box("BMS underside", (-304, -43, 13), (105, 48, 9), tray)
    pod = "PD1 removable pod"
    a.box(pod, (-311, -75, 9), (122, 114, 76))
    a.box("PD1 bay", (-309, -73, 11), (118, 110, 77), pod)
    for x in [-292, -208]:
        for y in [-73, 25]:
            a.box(f"Bridge knee {x} {y}", (x - 6, y, 11), (12, 12, 18), pod, "join")
    lid = "PD1 dry lid"
    a.box(lid, (-311, -75, 85), (122, 114, 2))
    a.box("Power joint", (-309, -73, 85), (118, 110, 0.5), lid)
    a.stock("PETG power housing", 1.27, "#306779", [pod, lid, tray, *supports])
    return a.save(interference=True)


def station():
    """Integrate navigation and communications as isolated serviceable modules.

    Unrouted carrier outlines and antenna access stay internal. N1 remains
    unconnected until an aerial is integrated and checked on both tacks.
    """
    a = Part("Station")
    a.box("VC1 service PCB", (305, -48, 83), (63, 96, 1.6))
    a.stock("Populated FR4 effective", 2.37, "#165476", "VC1 service PCB")
    mounts = []
    for x in [309, 364]:
        for y in (-44, 44):
            name = f"VC1 boss {x} {y}"
            a.cyl(name + " bore", x, y, 82.5, 3.2, 3, "VC1 service PCB")
            a.tube(name, x, y, 76, 7, 3.2, 7)
            mounts.append(name)
    a.box("Navigation support", (302, -50, 73), (100, 100, 3))
    mounts.append("Navigation support")
    a.stock("Navigation PETG", 1.27, "#457280", mounts)
    # Datasheet body dimensions in a shared coordinate frame. Mating area
    # and shield clearance still require the actual routed carrier.
    for key, x, y, L, W, H in [
        ("MAX-M10S-00B", 321, 33, 9.7, 10.1, 2.5),
        ("STM32U575RIT6Q", 340, 0, 10, 10, 1.6),
        ("LSM6DSOXTR", 356, 10, 2.5, 3, 0.86),
        ("LIS2MDLTR", 356, 35, 2, 2, 0.8),
        ("104031-0811", 354, -34, 14.5, 15.2, 2.1),
    ]:
        a.box(key, (x - L / 2, y - W / 2, 84.6), (L, W, H))
        a.stock(
            "VC1 package effective",
            2.1,
            "#a9b5bb" if H > 2 else "#18343c",
            key,
            metal=0.35,
        )
    a.box("Local leak electrodes", (-64, -10, -103.5), (28, 20, 1.6))
    a.stock("Leak monitor FR4", 1.85, "#235864", "Local leak electrodes")
    for sign in [-1, 1]:
        name = "Wet sense " + str(sign)
        a.box(name, (-62, sign * 4 - 1, -101.9), (24, 2, 0.1))
        a.stock("ENIG detector", 8.96, "#c7ab65", name, metal=0.95)
    return a.save()


def shoulders(p):
    """Build the optional removable rail kit against the unchanged K1 outer loft."""
    a = Part("Shoulders")
    a.commands = history(K1)[:12]
    rail = p["rails"]
    x, length, r, h, toe, gap, spacing, inboard, pad, th = [
        1000 * rail[k]
        for k in (
            "centerXM",
            "straightM",
            "radiusM",
            "verticalM",
            "toeM",
            "shellGapM",
            "spacingM",
            "inboardM",
            "padLengthM",
            "padHeightM",
        )
    ]
    z = toe + h
    pads = []
    names = []
    for side, sign in [("Port", 1), ("Starboard", -1)]:
        y = sign * (190 + gap + r)
        body = side + " narrow float"
        names.append(body)
        a.cyl(body, x - length / 2 - r, y, z, 2 * r, length + 2 * r, axis="X")
        # A 0.01 mm terminal land avoids a singular revolved pole on
        # exchange. Compare the resulting volume with the analytical capsule.
        a.add(
            "solid.fillet",
            body=body,
            name=body + " rounded ends",
            radius=r - 0.01,
            edges=[[x + sign * (length / 2 + r), y + r, z] for sign in (-1, 1)],
        )
        a.add(
            "solid.scale",
            name=body + " oval profile",
            bodies=[body],
            factors=[1, 1, h / r],
            origin=[x, y, z],
        )
        for key, station in [("Aft", x - spacing / 2), ("Fore", x + spacing / 2)]:
            saddle = side + " " + key + " cradle"
            a.box(
                saddle,
                (station - pad / 2, min(sign * inboard, y), z - th / 2),
                (pad, abs(y) - inboard, th),
            )
            for target in ["Closed hull", body]:
                a.add(
                    "solid.combine",
                    name=saddle + " conform to " + target,
                    target=saddle,
                    tools=[target],
                    operation="cut",
                    keep_tools=True,
                )
            # Clear a round-ended draining slot, leaving two continuous
            # edge flanges and end webs for a bonded pull-off specimen.
            a.box(
                saddle + " opening",
                (station - 12, y - 115, z - 15),
                (24, 230, 30),
                saddle,
            )
            for end in (-1, 1):
                a.cyl(
                    saddle + " drain " + str(end),
                    station + 12 * end,
                    y - 115,
                    z,
                    30,
                    230,
                    saddle,
                    axis="Y",
                )
            pads.append(saddle)
    a.add("solid.remove", name="K1 contact mould only", bodies=["Closed hull"])
    a.stock(
        "Closed cell 35 kg m3",
        rail["foamDensity"] * 0.001,
        "#d88438",
        names,
        rough=0.74,
    )
    a.stock("Rail PETG trial", 1.27, "#2d6072", pads)
    data = a.save(interference=True)
    analytical = pi * r * h * (length + 4 * r / 3)
    for b in data["bodies"]:
        if b["name"] in names and abs(b["volume_mm3"] / analytical - 1) > 0.001:
            raise ValueError("Rail size differs from the trial")
    return data


def service(p):
    """Fit retained trays, power routing and lamp supports."""
    from .service_hull import equipment

    return equipment(p)


def persist():
    """Publish the validated single current native assembly and checked 960 STEP.

    Reopen the linked design from the final tree. Refuse stale/missing links,
    omitted clash tests, failed bodies or a material-free displacement proxy.
    The interchangeable configuration is rebuilt only in the work tree.
    """
    from shutil import copyfile
    from hashlib import sha256

    def read(k):
        return json.loads((WORK / (k + ".json")).read_bytes())

    def digest(f):
        return sha256(f.read_bytes()).hexdigest()

    index = read("SC01-index")
    alt = read("SC01-storm-index")
    checks = {}
    for label in ["SC01", "SC01-storm"]:
        x = read(label + "-clashes")
        if (
            x["count"]
            or x["pairs_not_checked"]
            or x["budget_exceeded"]
            or x["skipped_pairs"]
        ):
            raise ValueError(label + " failed interference checks")
        data = read(label + "-measured")
        if any(b["material"] == "Default" for b in data["bodies"]):
            raise ValueError("Missing material")
        if label == "SC01":
            imported = measure(staged(label).with_suffix(".step"))
            if (
                imported["body_count"] != data["body_count"]
                or abs(imported["total"]["volume_mm3"] - data["total"]["volume_mm3"])
                > 1.0
            ):
                raise ValueError("STEP count or material volume mismatch")
        checks[label] = {
            k: x[k]
            for k in (
                "count",
                "checked",
                "pairs_candidate",
                "pairs_not_checked",
                "skipped_pairs",
            )
        } | dict(massG=data["total"]["mass_g"], volumeMm3=data["total"]["volume_mm3"])
    records = {}
    hashes = {}
    for key, entry in (alt | index).items():
        name = entry["name"]
        src = staged(name)
        dst = target(name)
        if dst.relative_to(ROOT).as_posix() != key:
            raise ValueError("Unknown component path")
        if name in [
            "Rig960",
            "Rig720",
            "R1",
            "Backbone",
            "W1G-Stock",
            "Drive-Wing",
            "Drive-Rudder",
            "PV2-Lanes",
        ]:
            if digest(src) != digest(dst):
                raise ValueError("Changed source " + key)
        else:
            copyfile(src, dst)
        hashes[key] = digest(src)
        result = measure(src)
        records[key] = dict(
            role=name,
            bodies=[
                dict(
                    name=b["name"],
                    material=b["material"],
                    density=b["density_g_cm3"],
                    massG=b["mass_g"],
                    centerMm=b["center_of_mass"],
                    bounds=b["bbox"],
                )
                for b in result["bodies"]
            ],
        )
    for k, v in index.items():
        v.update(records[k])
    for k, v in alt.items():
        v.update(records[k])
    for file in [staged("SC01"), staged("SC01").with_suffix(".step")]:
        dst = OUT / file.name
        copyfile(file, dst)
        hashes[dst.relative_to(ROOT).as_posix()] = digest(dst)
    script = WORK / "link-validation.json"
    sim.loop.write(script, dict(commands=[dict(command="component.links", params={})]))
    status = json.loads(invoke("run", script, "--in", OUT / "SC01.sc", "--results"))[
        -1
    ]["links"]
    if len(status) != len(index) or any(not r["found"] or r["changed"] for r in status):
        raise ValueError("Unresolved production link")
    result = dict(
        parts=index,
        stormParts=alt,
        sha256=hashes,
        checks=checks,
        runtime=sim.science.REVISION,
        tool=invoke("--version").strip(),
    )
    sim.loop.write(OUT / "Assembly-index.json", result)
    print("Verified production links", len(status), checks)
    return result


def build():
    """Regenerate the validated linked assembly from already checked current parts."""
    from shutil import copyfile
    from . import production_evidence, service_audit

    WORK.mkdir(parents=True, exist_ok=True)
    p = setup()
    frame(p)
    masthead(p)
    reuse("Drive-Wing")
    reuse("Drive-Rudder")
    shell(p)
    deck(p)
    battery(p)
    station()
    power()
    from . import rig_radio

    rig_radio.radio().save(interference=True)
    service(p)
    shoulders(p)
    # PV2 is generated by pv2.py and shared by independent studies. Resolve
    # and check the same input revision rather than editing it implicitly.
    report = json.loads(SOLAR.with_name("comparison.json").read_bytes())
    if report["design"] != p["solar"] or report.get("solids") != 240:
        raise ValueError("Rebuild PV2 before the vessel")
    staged("PV2-Lanes").parent.mkdir(parents=True, exist_ok=True)
    for f in [SOLAR, SOLAR.with_suffix(".step"), SOLAR.with_name("comparison.json")]:
        copyfile(f, staged("PV2-Lanes").with_name(f.name))
    assembly(p, step=True)
    assembly(p, reef=True)
    for tag in ("SC01", "SC01-storm"):
        status = json.loads((WORK / (tag + "-clashes.json")).read_bytes())
        if any(
            status[k]
            for k in (
                "count",
                "budget_exceeded",
                "pairs_not_checked",
                "skipped_pairs",
                "truncated",
            )
        ):
            raise ValueError(tag + " needs interference review")
    gauges = service_audit.service_paths(p)
    sim.loop.write(WORK / "Gauges.json", gauges)
    transfer_fit()
    persist()
    production_evidence.run()
    service_audit.run(p, gauges)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reconcile-drivers",
        action="store_true",
        help="Reapply validated W1G materials after regenerating the source",
    )
    if parser.parse_args().reconcile_drivers:
        WORK.mkdir(parents=True, exist_ok=True)
        profile = setup()
        masthead(profile)
        transfer_materials()
    else:
        build()
