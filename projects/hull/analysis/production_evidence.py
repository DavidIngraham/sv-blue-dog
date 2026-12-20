"""Audit native material masses and independently account for omissions.

Rows are based on the native assembly. STEP does not preserve component
density. A budget remainder is held at the observed group centroid so its
location can be moved and re-evaluated, without inventing an installed part.
"""

import csv
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from sysml_python import execution_session
from . import production as cad, sea_geometry, righting, sea_trial, production_load


def allocation(name, body):
    """Map an installed body to exactly one provision or directly to its mass."""
    if name == "Backbone":
        if body == "Dense insert":
            return "ballast"
        if body in ("Lab cover", "Optical probe"):
            return "instrument"
        if body.startswith(("root", "shoe")):
            return "keel"
        return "frame"
    if name == "Access":
        if any(
            key in body
            for key in (
                "cassette",
                "lift bridge",
                "captured screw",
                "blind socket",
                "solar disconnect",
                "deck feed",
                "flexible tail",
            )
        ):
            return "solar"
        return "frame"
    if name == "Service":
        if body.startswith(("Indicator", "WP7113", "CMI", "Signal", "Flush", "Alert")):
            return "ancillary"
        if any(key in body for key in ("run", "Nav feed", "Nav bulkhead")):
            return "controller"
        return "frame"
    if name == "Power" and ("BMS" in body or "Battery" in body or "BQ76922" in body):
        return "battery"
    if name == "Station" and ("Wet sense" in body or "leak" in body):
        return "ancillary"
    return {
        "Skin": "skin",
        "PV2-Lanes": "solar",
        "Pack": "battery",
        "Drive-Wing": "mast",
        "Drive-Rudder": "steering",
        "R1": "rudder",
        "W1G-Stock": "rig",
        "Rig960": "rig",
        "Rig720": "rig",
        "Station": "controller",
        "Power": "controller",
        "Radio": "telemetry",
        "Shoulders": "shoulders",
    }[name]


def center(items):
    """Return total g and construction centroid mm."""
    w = [mass for mass, pt in items]
    loc = [pt for mass, pt in items]
    return sum(w), np.average(loc, axis=0, weights=w)


def balance(body, mass, point, density):
    """Use the unchanged external K1 mesh to estimate changes in static waterline and trim."""
    q = righting.attitude(body, mass / 1000 / density, np.array(point) / 1000, 0.0)
    return dict(
        massKg=mass / 1000,
        cgMm=list(point),
        waterlineMm=1000 * q["levelM"],
        pitchDeg=q["pitchDeg"],
        forceError=q["forceError"],
        pitchErrorM=q["pitchErrorM"],
    )


def clearances(body, row, parts, density):
    """Compare static stern deck and lowest rear panel at 0, 15 and 30 degrees.

    Positive pitch is bow-down. At each imposed heel solve trim again.
    Evaluate the lower side of the outboard aft edge, in still water.
    """
    hull = next(
        b
        for item in parts.values()
        for b in item["bodies"]
        if b["name"] == "Closed hull"
    )
    panels = next(p["bodies"] for p in parts.values() if p["name"] == "PV2-Lanes")
    stern = hull["bounds"]["min"][0]
    z = hull["bounds"]["max"][2]
    x = min(p["bounds"]["min"][0] for p in panels)
    y = max(p["bounds"]["max"][1] for p in panels)
    cg = np.array(row["cgMm"]) / 1000
    target = row["massKg"] / density
    results = []
    for heel in (0, 15, 30):
        q = righting.attitude(body, target, cg, heel)
        pitch = np.deg2rad(q["pitchDeg"])
        roll = np.deg2rad(heel)

        def gap(a, b):
            return (
                np.cos(pitch) * (z * np.cos(roll) + b * np.sin(roll))
                - a * np.sin(pitch)
                - 1000 * q["levelM"]
            )

        results.append(
            dict(heelDeg=heel, sternCenterMm=gap(stern, 0), panelAftLowMm=gap(x, -y))
        )
    # Compute the displacement centroid at zero pitch by waterplane clipping,
    # independent of the actual trim. Report the required first moment change.
    from scipy.optimize import brentq

    wet, lo, hi = body.plane(np.array([0.0, 0.0, 1.0]))
    h = brentq(lambda level: wet(level) - target, lo, hi)
    _, moment = wet(h, True)
    row["levelTrimShiftKgMm"] = (moment[0] / target - cg[0]) * 1000 * row["massKg"]
    row["clearance"] = results


def audit(index, ledger, items, budgets, body, density, finish, fittings):
    """Group the same body table without double counting shared shaft or chassis mass."""
    groups = {}
    for source, entry in items.items():
        offset = np.array(entry["translateMm"])
        for b in entry["bodies"]:
            mass = b["massG"]
            xyz = offset + np.array(b["centerMm"])
            key = allocation(entry["name"], b["name"])
            groups.setdefault(key, []).append((mass, xyz))
            ledger.writerow(
                [
                    index,
                    key,
                    source,
                    b["name"],
                    b["material"],
                    round(mass, 5),
                    *np.round(xyz, 5),
                ]
            )
    weight = []
    held = []
    summary = {}
    for key, parts in groups.items():
        mass, xyz = center(parts)
        allowance = budgets.get(key)
        reserve = 0 if allowance is None else max(0.0, allowance - mass)
        if key == "rig":
            reserve = max(reserve, finish)
        if key == "keel":
            reserve = fittings
        summary[key] = dict(
            modeledG=mass, budgetG=allowance, holdG=reserve, positionMm=xyz.tolist()
        )
        weight.extend(parts)
        held.append((mass + reserve, xyz))
    live = balance(body, *center(weight), density)
    booked = balance(body, *center(held), density)
    return dict(
        groups=summary,
        modeled=live,
        withProvision=booked,
        inertia=production_load.principal(items, summary, allocation),
    )


@execution_session()
def run():
    """Check linked identities, native totals, both trim cases and signed budget variances."""
    p = cad.setup()
    out = cad.OUT
    index = json.loads((out / "Assembly-index.json").read_bytes())
    for k, v in index["sha256"].items():
        if sha256((cad.ROOT / k).read_bytes()).hexdigest() != v:
            raise ValueError("Stale component " + k)
    model = cad.sim.science.science_model()

    def g(key):
        return 1000 * model.eval(key)

    def chalet(name):
        return g("BlueDogChassis::allowance." + name + "Kg")

    def budget(name):
        return g("BlueDogScienceBudget::inputs." + name + "Kg")

    solar = "BlueDogScienceSolar::trial."
    q, spec, _ = sea_trial.inputs()
    cfg = q[1]["config"]
    density = cfg["rho"]
    body = righting.Body(
        sea_geometry.surface("K1"),
        sea_geometry.surface("Rudder"),
        sea_geometry.surface("Stock"),
    )
    cg = np.array(cfg["cg"]) * 1000
    cg[2] -= cfg["deck"] * 1000 - 125
    wing = p["rails"]["referenceSpanM"]
    datum = spec["rigDatumM"]
    tip = sea_geometry.moments("W1G")[1][2] + wing - spec["installedSpanM"]
    spar = 0.125 + (datum - 0.125) * wing / spec["installedSpanM"]
    cg[2] += (
        1000
        * (
            spec["tipKg"] * (tip - datum)
            + (spec["rigMassKg"] - spec["tipKg"]) * (spar - datum)
        )
        / cfg["mass"]
    )
    end = out / "Weight.csv"
    budgets = dict(
        battery=1000 * p["massKg"],
        frame=chalet("fixed") - chalet("ancillaries"),
        ancillary=chalet("ancillaries"),
        controller=budget("electronics") + budget("navigation") + budget("journal"),
        instrument=budget("instrument"),
        telemetry=budget("telemetry"),
        mast=chalet("mastDrive"),
        steering=chalet("steering"),
        solar=g(solar + "laminateKgM2") * p["solar"]["deckM2"] + g(solar + "supportKg"),
        ballast=g("BlueDogScience::vessel.hull.ballastKg"),
        rig=g("BlueDogScience::vessel.hull.rigKg"),
    )
    budgets["shoulders"] = 1000 * p["rails"]["mountKg"] + 1000 * sum(
        b["massG"] / 1000
        for e in index["stormParts"].values()
        if e["name"] == "Shoulders"
        for b in e["bodies"]
        if b["name"].endswith("float")
    )
    answers = {}
    with end.open("w", newline="", encoding="utf-8") as stream:
        ledger = csv.writer(stream, lineterminator="\n")
        ledger.writerow(
            [
                "Configuration",
                "Provision",
                "Source",
                "Body",
                "Material",
                "g",
                "x_mm",
                "y_mm",
                "z_mm",
            ]
        )
        for key, setname in [("SC01", "parts"), ("SC01-storm", "stormParts")]:
            finish = g("BlueDogScienceHull::buildRig.extrasKg")
            a = audit(
                key,
                ledger,
                index[setname],
                budgets,
                body,
                density,
                finish,
                g("BlueDogKeels::trial.fittingsKg"),
            )
            rig = a["groups"]["rig"]
            rf = a["groups"]["telemetry"]
            a["structuralRigSensitivityG"] = (
                rig["modeledG"] + finish + rf["modeledG"] + rf["holdG"]
            )
            a["additionalFinishG"] = finish
            a["extraOutsideBudgetG"] = max(
                0.0, finish + rig["modeledG"] - rig["budgetG"]
            )
            a["rfHeldG"] = rf["holdG"]
            if (
                abs(a["modeled"]["massKg"] * 1000 - index["checks"][key]["massG"])
                > 1e-4
            ):
                raise ValueError("Assembly balance differs from native mass")
            answers[key] = a
    sources = [
        out / "Assembly-index.json",
        end,
        Path(cad.__file__),
        Path(production_load.__file__),
        Path(__file__).with_name("service_hull.py"),
        Path(__file__).with_name("rig_radio.py"),
        Path(__file__).with_name("drives.py"),
        Path(__file__),
        cad.AIS,
        cad.PD1,
        cad.HEAD.with_name("Slices.json"),
        sea_geometry.CAD,
        *[
            cad.ROOT / ("models/science/" + n + ".sysml")
            for n in ["mission", "hull", "chassis", "solar", "budget", "keels"]
        ],
    ]
    report = dict(
        configuration=p["configurationId"],
        runtime=p["runtime"],
        tool=index["tool"],
        selection=production_load.configuration(model),
        checks=index["checks"],
        inputs={
            f.relative_to(cad.ROOT).as_posix(): sha256(
                f.read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for f in sources
        },
        control=balance(body, cfg["mass"] * 1000, cg, density),
        cases=answers,
    )
    clearances(body, report["control"], index["parts"], density)
    for item in answers.values():
        for row in ["modeled", "withProvision"]:
            clearances(body, item[row], index["parts"], density)
    (out / "Checks.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("Control", report["control"])
    for key, v in answers.items():
        print(key, v["modeled"], v["withProvision"])


if __name__ == "__main__":
    run()
