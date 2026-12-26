"""Offline K1 tail swap for supervised software trials on the 960 mm SC-01.

Rebuild with python -m projects.vessel.assembly.analysis.sea_trials --write. Only this
explicit option needs SolidCraft. Consumers load a digest-checked static
balance and the stock end-to-end configuration remains the science profile.
"""

from copy import deepcopy
from functools import lru_cache
import json
import shutil

import numpy as np
from sysml_python import execution_session

from . import production as cad, production_load as loads, production_evidence
from . import sea_geometry, righting

PART = cad.FRAME.with_name("K1-Blank.sc")
WORK = cad.ROOT / "build/analysis/sea-trials/slot"
EVIDENCE = cad.ROOT / "studies/steering/blank-fit.json"
INDEX = cad.OUT / "Assembly-index.json"
LEDGER = cad.OUT / "Checks.json"
MODEL = cad.ROOT / "models/science/endurance.sysml"
GEOMETRY = cad.ROOT / "projects/simulation/src/river/underbody.rs"


def _inputs():
    files = (
        PART,
        cad.FRAME,
        INDEX,
        LEDGER,
        sea_geometry.CAD,
        MODEL,
        MODEL.with_name("keels.sysml"),
        MODEL.with_name("hull.sysml"),
        MODEL.with_name("mission.sysml"),
    )
    return {p.relative_to(cad.ROOT).as_posix(): loads._digest(p) for p in files}


def _values(model):
    def read(prefix, keys):
        return {key: model.eval(prefix + "." + key) for key in keys.split()}

    return (
        read(
            "BlueDogScienceEndurance::sealedTrial",
            "identity laboratory spanM closureKg closureHighKg fairingDensityKgM3 payloadW probeAreaM2 trialSeconds scienceEligible",
        ),
        read(
            "BlueDogKeels::trial",
            "probeX probeZ probeLength probeDiameter tailTop tailEnd tailSeat tailWidth",
        ),
        model.eval("BlueDogScience::vessel.hull.waterDensity"),
    )


def _blank(spec, keel):
    """Reproduce the exact six-edge K1-C1 tapered outside, omitting the bore."""
    a = cad.Part(PART.stem)
    for name in ("tailEnd", "tailSeat", "tailWidth", "probeX", "probeZ", "tailTop"):
        a.add("parameters.add", name=name, expression=f"{keel[name] * 1000:.9g} mm")
    # Match the 2 mm trailing lip and 18 mm shoulder offset of keel.tail.
    a.add("parameters.add", name="Lip", expression="2 mm")
    a.add("parameters.add", name="Knee", expression="probeX - 18 mm")
    a.add("sketch.create", name="K1 sealed fairing", plane="XY", offset="probeZ")
    a.add(
        "sketch.line",
        closed=True,
        points=[
            ["tailEnd", "-Lip"],
            ["Knee", "-tailWidth/2"],
            ["tailSeat", "-tailWidth/2"],
            ["tailSeat", "tailWidth/2"],
            ["Knee", "tailWidth/2"],
            ["tailEnd", "Lip"],
        ],
    )
    a.add("sketch.solve")
    a.add("sketch.finish")
    a.add(
        "solid.extrude",
        name="K1 blank",
        body_name="K1 blank",
        operation="new",
        distance="tailTop - probeZ",
    )
    a.stock(
        "ASA aft fairing effective",
        spec["fairingDensityKgM3"] / 1000,
        "#27a0af",
        "K1 blank",
    )
    WORK.mkdir(exist_ok=True, parents=True)
    script = WORK / "blank.json"
    output = WORK / PART.name
    cad.sim.loop.write(script, dict(commands=a.commands))
    cad.invoke(
        "run",
        script,
        "--save",
        output,
        "--results",
        "--json-out",
        WORK / "operations.json",
    )
    measured = cad.measure(output)
    cad.sim.loop.write(WORK / "measurement.json", measured)
    (body,) = measured["bodies"]
    if (
        body["name"] != "K1 blank"
        or abs(body["density_g_cm3"] * 1000 - spec["fairingDensityKgM3"]) > 1e-6
    ):
        raise ValueError("Unbound blank geometry")
    cad.invoke("run", "--in", output, "--out", WORK / "K1-Blank.obj", "--chord", 0.14)
    return dict(
        name=body["name"],
        density=body["density_g_cm3"],
        material=body["material"],
        massG=body["mass_g"],
        centerMm=body["center_of_mass"],
        bounds=body["bbox"],
    )


def _draft(parts, waterline, pitch_deg):
    """Bound still-water draft with every installed body in its pose.

    The steel ballast lies inside the deeper exterior shoe. Include its skin
    and the steering foil, then compare with the independent displacement
    triangulation. Dynamic deployment retains the larger of this bound
    and the pre-existing design draft, plus motion, survey and stage guards.
    """
    pitch = np.radians(pitch_deg)
    down = np.array([np.sin(pitch), 0.0, -np.cos(pitch)])
    solid = max(
        (
            waterline
            + (
                np.where(down >= 0, b["bounds"]["max"], b["bounds"]["min"])
                + np.array(component["translateMm"])
            )
            @ down
            / 1000,
            b["name"],
            b["bounds"],
        )
        for component in parts.values()
        for b in component["bodies"]
    )
    exact = waterline + max(
        np.max(sea_geometry.surface(key) @ down) for key in ("K1", "Stock", "Rudder")
    )
    if solid[1] != "Ballast shoe" or abs(solid[0] - exact) > 1e-4:
        raise ValueError("Recheck installed waterline, governing shoe and wet shell")
    return dict(
        draftFloorM=solid[0], meshDraftM=exact, governing=solid[1], shoeMm=solid[2]
    )


def _case(source, parts, replacement, closure, k, body, density):
    # Apply the exact inverse of production_load.principal for K1-C1
    # (uniform boxes), provision at the original assigned point and no new
    # geometry credit for ancillary hardware. Recenter all three inertias.
    original = source["inertia"]
    mass = original["massKg"]
    moment = mass * np.array(original["cgM"])

    def radius2(x):
        return np.sum(x**2) - x**2

    total = np.array(original["inertiaKgM2"]) + mass * radius2(
        np.array(original["cgM"])
    )

    def add(w, x, spans=None):
        nonlocal mass, moment, total
        mass += w
        moment += w * x
        total += w * radius2(x)
        if spans is not None:
            total += w * radius2(spans) / 12

    def change(item, sign):
        b = item["bounds"]
        add(
            sign * item["massG"] / 1e3,
            np.array(item["centerMm"]) / 1e3,
            (np.array(b["max"]) - b["min"]) / 1e3,
        )

    parent = parts[cad.FRAME.relative_to(cad.ROOT).as_posix()]
    if any(parent["translateMm"]):
        raise ValueError("K1 frame changed")
    items = {b["name"]: b for b in parent["bodies"]}
    cover, probe = items["Lab cover"], items["Optical probe"]
    group = source["groups"]["instrument"]
    fill_g = (
        np.pi
        * ((k["probeDiameter"] + 0.001) / 2) ** 2
        * (k["tailTop"] - k["probeZ"])
        * cover["density"]
        * 1e6
    )
    if (
        abs(group["modeledG"] - cover["massG"] - probe["massG"]) > 1e-6
        or abs(replacement["massG"] - cover["massG"] - fill_g) > 1e-5
        or any(
            not np.allclose(
                cover["bounds"][key], replacement["bounds"][key], atol=1e-6, rtol=0
            )
            for key in ("min", "max")
        )
    ):
        raise ValueError(
            "K1 tail no longer matches the parent and its wet-head allocation"
        )
    change(cover, -1)
    change(probe, -1)
    add(-group["holdG"] / 1e3, np.array(group["positionMm"]) / 1e3)
    change(replacement, 1)
    add(closure, np.array([k["tailSeat"], 0, k["tailTop"]]))
    cg = moment / mass
    diag = total - mass * radius2(cg)
    row = production_evidence.balance(body, mass * 1000, cg * 1000, density)
    production_evidence.clearances(body, row, parts, density)
    return row | dict(
        closureKg=closure,
        inertiaKgM2=diag.tolist(),
        inertiaRadiiM=np.sqrt(diag / mass).tolist(),
        **_draft(parts, row["waterlineMm"] / 1000, row["pitchDeg"]),
    )


def bounds_source(evidence, parts):
    """Generate the Rust host's conservative support boxes from installed CAD.

    Distances are in metres. Round shell boxes outward to the micrometre
    and sweep the exposed steering assembly through a full turn about its
    own stock. Include no mass or volume credit for these scoring proxies.
    """
    relevant = {
        item["name"]: item for item in parts.values() if item["name"] in ("Skin", "R1")
    }
    if any(any(i["translateMm"]) for i in relevant.values()):
        raise ValueError("Underbody coordinates changed")
    boxes = []
    for b in relevant["Skin"]["bodies"]:
        box = b["bounds"]
        boxes.append((b["name"], [*box["min"], *box["max"]]))
    steering = relevant["R1"]["bodies"]
    pivot = next(b["centerMm"] for b in steering if b["name"] == "R1-06 Stock")
    points = [b["bounds"][edge] for b in steering for edge in ("min", "max")]
    x, y = pivot[:2]
    arms = np.abs(np.array(points) - pivot).max(axis=0)
    radius = np.hypot(*arms[:2])
    boxes.append(
        (
            "Swept R1",
            [
                x - radius,
                y - radius,
                min(a[2] for a in points),
                x + radius,
                y + radius,
                max(a[2] for a in points),
            ],
        )
    )
    lines = [
        "// Generated by projects.vessel.assembly.analysis.sea_trials from the SC-01 native body ledger.",
        "// [min x, y, z, max x, y, z] metres in the construction frame.",
        "#[rustfmt::skip]",
        f"pub const BOXES: [[f64; 6]; {len(boxes)}] = [",
    ]
    for name, row in boxes:
        v = np.round(np.array(row) * 1000, 6)
        mm = np.r_[np.floor(v[:3]), np.ceil(v[3:])] / 1e6
        lines.append("    [" + ", ".join(f"{n:.6f}" for n in mm) + "], // " + name)
    lines.extend(
        [
            "];",
            "// Include the high-mass closure sensitivity in the blank's chart screen.",
            f"pub const BLANK_FLOOR: f64 = {max(c['draftFloorM'] for c in evidence['cases']):.12f};",
            f"pub const PLATFORM_W: f32 = {evidence['sailingW']:.1f};",
        ]
    )
    return "\n".join(lines) + "\n"


@execution_session()
def build(*, remesh=True):
    """Stage and cross-check the native part before changing its own released files."""
    model = cad.sim.science.science_model()
    spec, k, density = _values(model)
    loaded = loads.installed()
    parts = json.loads(INDEX.read_bytes())["parts"]
    source = json.loads(LEDGER.read_bytes())["cases"]["SC01"]
    if remesh:
        replacement = _blank(spec, k)
    else:
        prior = json.loads(EVIDENCE.read_bytes())
        for name, digest in prior["inputs"].items():
            if loads._digest(cad.ROOT / name) != digest:
                raise ValueError("Changed source, rebuild CAD " + name)
        replacement = prior["component"]
    body = righting.Body(
        *(sea_geometry.surface(key) for key in ("K1", "Rudder", "Stock"))
    )
    cases = [
        _case(source, parts, replacement, w, k, body, density)
        for w in (0, spec["closureKg"], spec["closureHighKg"])
    ]
    if spec["scienceEligible"] or loaded["spanM"] != spec["spanM"]:
        raise ValueError("Wrong trial authority or wing")
    installed = {}
    for alternate, key in ((False, "parts"), (True, "stormParts")):
        config = loads.installed(alternate)
        installed[config["identity"]] = _draft(
            json.loads(INDEX.read_bytes())[key],
            config["waterlineM"],
            config["pitchDeg"],
        )
    if remesh:
        shutil.copyfile(WORK / PART.name, PART)
    evidence = dict(
        runtime=cad.sim.science.REVISION,
        inputs=_inputs(),
        profile=spec,
        sailingW=model.eval("BlueDogScience::geographicTrial.sailingW"),
        parent=loaded,
        component=replacement,
        installed=installed,
        laboratoryRemoved=source["groups"]["instrument"],
        retained="Lab dry trunk",
        cases=cases,
        selected=1,
    )
    GEOMETRY.write_text(bounds_source(evidence, parts), encoding="utf-8")
    EVIDENCE.write_text(
        json.dumps(evidence, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    return evidence


@lru_cache(maxsize=1)
def _read(key):
    d = json.loads(EVIDENCE.read_bytes())
    if d["runtime"] != cad.sim.science.REVISION or d["inputs"] != _inputs():
        raise ValueError("Stale sealed-tail fit")
    return d


def draft_floor(identity):
    """Return the installed still-water draft in metres, before motion allowance."""
    d = _read(loads._digest(EVIDENCE))
    if identity == d["profile"]["identity"]:
        return max(case["draftFloorM"] for case in d["cases"])
    if identity not in d["installed"]:
        raise ValueError("Unknown draft case")
    return d["installed"][identity]["draftFloorM"]


def screen_job(job):
    """Clone an installed geographic mission and never shrink a caller margin."""
    from .head_schedule import checked

    j = deepcopy(job)
    head = checked()
    if "attemptJ" in j["sea"]:
        j["sea"]["attemptJ"] = max(j["sea"]["attemptJ"], head["attemptJ"])
    policy = j["reach"]["policy"]
    policy["draft"] = max(
        policy["draft"], draft_floor(j["sea"]["installed"]["identity"])
    )
    base = _read(loads._digest(EVIDENCE))["sailingW"]
    policy["watts"] = max(policy["watts"], base + j["integrated"]["payloadW"])
    return j


def blank_job(job):
    """Install the platform-only package in one pristine 960 mm PV2 solver job.

    Never upgrade a reboot checkpoint with outstanding samples or mix a
    previously bound kit. Preserve the original hydrodynamic reference, alarms,
    radios, powered recovery controls, all protective thresholds and PV layout.
    """
    digest = loads._digest(EVIDENCE)
    d = _read(digest)
    j = deepcopy(job)
    parent = j["sea"]["installed"]
    # The retained departure jobs name the original ledger. Accept that exact
    # pair of fingerprints only, then compare every other installation field.
    if parent.get("ledgerSha256") != d["parent"]["ledgerSha256"]:
        receipts = json.loads((cad.ROOT / "evidence/relocation.json").read_bytes())
        key = LEDGER.relative_to(cad.ROOT).as_posix()
        entry = receipts["inputs"][key]
        if (parent.get("ledgerSha256") == entry["original"]
                and d["parent"]["ledgerSha256"] == entry["relocated"]
                and loads._digest(LEDGER) == entry["relocated"]):
            parent = parent | {"ledgerSha256": entry["relocated"]}
    p = j["integrated"]
    carry = p.get("carry") or {}
    if (
        parent != d["parent"]
        or p["lab"] != "HAB-01A"
        or p["keelVariant"] != "K1"
        or p.get("pump")
        or carry.get("pending")
        or any(carry.get("signal", []))
    ):
        raise ValueError("Expected pristine SC-01 960 science kit")
    cfg = d["profile"]
    row = d["cases"][d["selected"]]
    j["sea"]["installed"] = dict(
        identity=cfg["identity"],
        spanM=cfg["spanM"],
        massKg=row["massKg"],
        cgM=(np.array(row["cgMm"]) / 1000).tolist(),
        inertiaRadiiM=row["inertiaRadiiM"],
        waterlineM=row["waterlineMm"] / 1000,
        pitchDeg=row["pitchDeg"],
        ledgerSha256=digest,
    )
    p.update(
        lab=cfg["laboratory"],
        payloadW=cfg["payloadW"],
        probe=[0.0, 0.0, 0.0],
        probeArea=cfg["probeAreaM2"],
        probeCd=0.0,
    )
    if survey := j.get("survey"):
        survey["mission"] = False
        if beat := survey.get("beat"):
            beat["sample"] = False
    return screen_job(j) if j.get("reach") else j


def service_profile(job):
    """Classify a prepared simulation without predicting service or awarding credit."""
    pair = (
        (job.get("sea") or {}).get("installed", {}).get("identity"),
        (job.get("integrated") or {}).get("lab"),
    )
    profiles = {
        ("SC-01-PV2-960", "HAB-01A"): "science",
        ("SC-01-PV2-960-BLANK", "SEALED-BLANK"): "platform",
    }
    if pair not in profiles:
        raise ValueError("Unrecognized installed kit")
    return dict(v=1, profile=profiles[pair], qualified=False, due_utc=None)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", required=True, action="store_true")
    parser.add_argument("--balance-only", action="store_true")
    print(build(remesh=not parser.parse_args().balance_only)["cases"][1])
