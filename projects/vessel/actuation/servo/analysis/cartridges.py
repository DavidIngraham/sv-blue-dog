"""Isolate sourced S1 drives on the same SC-01 PV2 rig and matched power traces.

Capture every attempted run including withheld return legs. Gross and net Wh
include the installed model's solar and board limits. Hardware mass is deliberately
held constant in this experiment to isolate actuator behavior.
"""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import json
import math

from sysml_python import execution_session
from projects.vessel.assembly.analysis import (
    beat,
    geographic,
    integrated as sim,
    matched,
    pv2,
    sea_trial as sea,
    solar_mission,
    transmission,
)
from . import fit1034

WORK = sim.ROOT / "build/analysis/servo-gear/sweep"
SEEDS = list(range(4201, 4209))


def apply(h, base, kind):
    """Return an independent plant or an explicit failed comparison. No calibration grant."""
    j = deepcopy(base)
    if kind == "control":
        return j
    if kind == "seal":
        for axis, key in [("wing", "worm"), ("helm", "helm_drive")]:
            j[key]["sealNm"] = h[axis + "SealTrialNm"]
        return j
    raise ValueError(kind)


def point(h, motor, torque, speed, temp, efficiency):
    """Simultaneous hot phase demand for positive external resisting torque.

    Use motor-shaft dry friction and viscous drag in addition to the
    load-side rotary paths. Never reuse motoring efficiency as a release
    test or as freewheel holding credit.
    """
    if not (0 < efficiency <= 1 and speed >= 0 and torque >= 0 and math.isfinite(temp)):
        raise ValueError("invalid point")
    ratio = motor["ratio"]
    rotor = ratio * speed
    limit = (
        h["commandA"]
        * max(0, min(1, (h["stopC"] - temp) / (h["stopC"] - h["derateC"])))
        if temp >= h["minC"]
        else 0
    )
    drag = motor["frictionNm"] + motor.get("sealNm", 0)
    mech = (
        (torque + drag) / (ratio * efficiency)
        + motor["motorDragNm"]
        + motor["motorViscousNmPerRadS"] * rotor
    )
    current = mech / h["kt"]
    winding = h["phaseOhm"] * (1 + h["copperPerK"] * (temp - 25))
    r = winding + h["hotFetOhm"] + h["shuntOhm"]
    vq = 2 * h["kt"] * rotor / 3 + current * r
    vd = h["polePairs"] * rotor * h["phaseH"] * current
    volts = h["lineFactor"] * math.hypot(vq, vd)
    usable = (
        ratio
        * efficiency
        * (
            limit * h["kt"]
            - motor["motorDragNm"]
            - motor["motorViscousNmPerRadS"] * rotor
        )
        - drag
    )
    rpm = rotor * 30 / math.pi
    # At standstill one phase can carry full peak continuously. A rotating
    # sinusoid uses its time RMS. This is a conservative worst phase bound.
    rms = math.hypot(current / math.sqrt(2 if speed else 1), h["rippleA"])
    gross = (
        motor["ratingNm"]
        - drag
        - ratio
        * efficiency
        * (motor["motorDragNm"] + motor["motorViscousNmPerRadS"] * rotor)
    )
    governed = min(usable, gross)
    ok = (
        governed >= torque
        and limit >= current
        and current + h["rippleA"] <= h["phaseLimitA"]
        and rms <= h["ratedA"]
        and rpm <= h["speedRPM"]
    )
    return dict(
        torqueNm=torque,
        speedRadS=speed,
        tempC=temp,
        eta=efficiency,
        ratio=ratio,
        rpm=rpm,
        peakA=current,
        rmsA=rms,
        volts=volts,
        commandLimitA=limit,
        phasePeakBoundA=current + h["rippleA"],
        availableNm=usable,
        governedNm=governed,
        lowBusOK=ok and volts <= h["lowEquivalentV"],
        fullBusOK=ok and volts <= h["fullEquivalentV"],
        copperW=1.5 * current * current * winding,
        outputAboveGovernor=torque > motor["ratingNm"],
    )


def screen(h, profiles):
    """Compare exact duty points at nominal and pessimistic efficiency and temperature."""
    rows = {}
    for name, j in profiles.items():
        m = j["worm"]
        if not m.get("planetary"):
            continue  # The worm's lead and friction require the native dyno model.
        rows[name] = [
            point(
                h,
                m,
                m["ratingNm"],
                m["loadedRateRadS"] * factor,
                temp,
                eta if factor else eta * m["planetary"]["startFactor"],
            )
            for temp in (25, 50, 55, 60)
            for factor in (1, 0.5, 0)
            for eta in (m["pregearEfficiency"], h["lowerEfficiency"])
        ]
    return rows


@execution_session()
def run():
    """Build the native numerical kernel and persist a complete paired screening record."""
    WORK.mkdir(exist_ok=True, parents=True)
    engine = sim.loop.build()
    m = sim.science.science_model()
    p = beat.settings(m)
    h = fit1034.read()
    for k in "cartridgeFive cartridgeFour cartridgeThree lowerEfficiency wingSealTrialNm helmSealTrialNm copperPerK hotFetOhm".split():
        h[k] = float(m.eval(sim.SERVO + k))
    q = sim.candidate(array=pv2.design(m))
    key, settings = solar_mission.tune(p, "long")
    profile = sea.profile(m)
    maps = geographic.scenes(q[1]["config"])
    source = sea.sources() | sim.fingerprints(
        Path(__file__).resolve(),
        Path(transmission.__file__).resolve(),
        Path(fit1034.__file__).resolve(),
    )
    inputs = dict(
        runtime=sim.science.REVISION,
        sources=source,
        binary=sim.hull_study.digest(sim.loop.CRATE / engine),
        compiler=sim.loop.invoke("rustc", "-Vv").decode(),
        hardwareAccepted=False,
        heldMass=True,
        parameters=p,
        profile=h,
        seeds=SEEDS,
    )
    sim.loop.write(WORK / "provenance.json", inputs)
    cooked = {
        k: dict(beat.corrections(base, settings))[key] for k, base in q[2].items()
    }

    def drive(base, arm):
        if arm == "proposed":
            return solar_mission.fit_cartridges(deepcopy(base), m, settings)
        return apply(h, base, arm)

    arms = ["control", "seal", "proposed"]
    j = {arm: drive(cooked["beat"], arm) for arm in arms}
    profiles = {
        name + "-" + axis: trial | dict(worm=trial[key])
        for name, trial in j.items()
        for axis, key in (("wing", "worm"), ("helm", "helm_drive"))
    }
    # Also check two plausible sourced reductions without relabeling the
    # historical 60:1 worm as a reversible planetary.
    direct = deepcopy(profiles["proposed-helm"])
    direct["worm"]["ratio"] = h["cartridgeFive"] * h["cartridgeFour"] ** 2
    profiles["direct68"] = direct
    higher = deepcopy(profiles["proposed-wing"])
    higher["worm"]["ratio"] *= h["cartridgeFour"] / h["cartridgeThree"]
    profiles["slower228"] = higher
    sim.loop.write(WORK / "profiles.json", profiles)
    sim.loop.write(WORK / "electrical.json", screen(h, profiles))
    fixtures = transmission.fixtures(engine, profiles, p)
    sim.loop.write(WORK / "duties.json", fixtures)
    for name, v in fixtures.items():
        print(
            name,
            round(v["runs"]["hold"]["meanW"], 4),
            v["dyno"]["governedBreakawayNm"],
            flush=True,
        )
    batch = q[1] | dict(workers=4)
    span = m.eval("BlueDogScienceHull::gorgeCandidate.spanM")
    summary = {}
    for arm in arms:
        q[2].update({k: drive(v, arm) for k, v in cooked.items()})
        bases = {
            k: sea.course(q, maps, k)
            for k in ("upwind", "clear", "weeds", "Hatchery sets")
        }
        opt = (arm, dict(spanM=span), "longer")
        result = {}
        for case, base in bases.items():
            jobs = [
                sea.trade.apply(sea.arm(base, profile, "full", "selective", i), opt)
                for i in SEEDS
            ]
            if case == "Hatchery sets":
                for entry in jobs:
                    entry["scenario"]["seconds"] = 25
            sim.loop.write(WORK / f"{arm}-{case}-sample.json", jobs[0])
            rows = [
                sea.row(row)
                for row in sim.loop.execute(engine, batch | dict(jobs=jobs))
            ]
            if [r["seed"] for r in rows] != SEEDS:
                raise ValueError("Broken pairing")
            sim.loop.write(WORK / f"{arm}-{case}.json", rows)
            result[case] = matched.aggregate(rows)
            print(arm, case, result[case], flush=True)
        result["gated"] = sea.passage(WORK, engine, batch, profile, bases, opt, SEEDS)
        summary[arm] = result
        sim.loop.write(WORK / "summary.json", summary)
    sim.validate(source)


if __name__ == "__main__":
    run()
