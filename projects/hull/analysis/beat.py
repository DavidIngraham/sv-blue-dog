"""Matched SC-01 upwind drive and sampling experiments, with no launch authority."""

import argparse
from copy import deepcopy
import csv
import json
from math import atan
from pathlib import Path
from statistics import mean

from sysml_python import execution_session

from . import integrated as sim, matched

TRADE = "BlueDogScienceHull::beatTrade"
CASES = ("upwind", "clear", "crossing", "two")


def settings(model):
    """Resolve the current SysML sensitivity inputs independently of archived runs."""
    return {
        a.name: model.eval(TRADE + "." + a.name)
        for a in model.get(TRADE).members("attributeUsage")
    }


def configure(
    base, p, gear="original", motor="fit", pilot="base", *, rough=False, fine=False
):
    """Configure only the wing. Keep the hull allocation and S1 limits fixed.

    Alternate motors are electrical screens under the original allowance. Use
    the project's peak phase convention and half terminal R/L. Represent
    catalogue no-load loss as Coulomb drag, without extra viscous drag.
    """
    j = deepcopy(base)
    w = j["worm"]
    if gear != "original":
        w["leadRad"] = atan(1 / p[gear + "Quotient"])
    if rough:
        for k in ("staticFrictionCoefficient", "frictionCoefficient"):
            w[k] *= p["roughFactor"]
    if motor != "fit":
        j["integrated"]["motor"] = p[motor + "Sku"]
        w.update(
            torqueNmPerA=p[motor + "Kt"] / p["phaseConvention"],
            resistanceOhm=p[motor + "TerminalOhm"] / 2,
            inductanceH=p[motor + "TerminalMH"] / 2000,
            motorInertiaKgM2=p[motor + "Inertia"],
            motorDragNm=p[motor + "FreeA"] * p[motor + "Kt"],
            motorViscousNmPerRadS=0,
            polePairs=int(p[motor + "Pairs"]),
        )
    if pilot not in ("base", "tack", "sample", "combined", "limited"):
        raise ValueError(pilot)
    if pilot != "base":
        dt = j["survey"]["periodMs"]
        j["survey"]["beat"] = dict(
            reliefRad=p["reliefRad"],
            strokeRad=p["strokeRad"],
            leadS=p["trimLeadS"],
            holdMs=int(p["holdPeriods"] * dt),
            cycleMs=int((p["holdPeriods"] + p["rebuildPeriods"]) * dt),
            motionA=p["movingA"] if pilot == "limited" else 0,
            releaseM=p["releaseRangeM"],
            tack=pilot != "sample",
            sample=pilot != "tack",
        )
    if fine:
        j["step_ms"] //= 2
    return j


def gearbox(base, p, name):
    """Fit one S1 wing reduction at fixed overall ratio with both pilot assists."""
    j = configure(
        base, p, "original" if name == "legacy" else "margin", pilot="combined"
    )
    w = j["worm"]
    if w["ratio"] != p["wheelTeeth"] * p["ratioStage"] or j["integrated"]["motor"] != "DFRobot FIT1034":
        raise ValueError("Expected S1 2804 wing and 180:1 reduction")
    if name in ("planet", "dynamic", "braked"):
        brake = name == "braked"
        w.update(
            pregearEfficiency=p["transferEta"] * p["stageEta"] ** 3,
            backlashRad=p["planetLashRad"],
            planetary=dict(
                startFactor=p["planetStartFactor"],
                brakeNm=p["brakeNm"] if brake else 0,
                releaseW=p["releaseW"] if brake else 0,
            ),
        )
        if name == "dynamic":
            w["planetary"]["shortFraction"] = p["shortFraction"]
        if brake:
            w["wakeMs"] = max(w["wakeMs"], int(p["releaseMs"]))
    elif name == "hybrid":
        if p["hybridTeeth"] * 6 != w["ratio"]:
            raise ValueError("Unexpected hybrid ratio")
        w.update(
            leadRad=atan(1 / p["hybridQ"]),
            pregearEfficiency=p["stageEta"] * p["transferEta"],
            backlashRad=w["backlashRad"] + p["planetLashRad"] / p["hybridTeeth"],
        )
    elif name not in ("legacy", "combined"):
        raise ValueError(name)
    return j


def corrections(base, p):
    """Vary recapture and near-target speed without changing the inner band or protection."""
    for key, band in (
        ("tight", p["tightWakeRad"]),
        ("dynamic", None),
        ("wide", p["wideWakeRad"]),
    ):
        for fast in (False, True):
            j = gearbox(base, p, "dynamic")
            w = j["worm"]
            if band is not None:
                w["wakeBandRad"] = band
            if fast:
                w["planetary"]["correctionTauS"] = p["correctionTauS"]
            yield (
                (
                    "dynamic"
                    if key == "dynamic" and not fast
                    else "hold-" + key + ("-fast" if fast else "")
                ),
                j,
            )


def score(row):
    """Report energy costs and useful observations separately from completion."""
    s = matched.score(row)
    m = row["metrics"]
    w = m["worm"]
    e = m["integrated"]
    s.update(
        validCells=len(e["valid_cells"]),
        settled=m["survey"]["settled"],
        attempts=m["attempts"],
        peakPhase=w["peakA"],
        copper=w["copperWh"],
        gearLoss=w["gearLossWh"],
        peakTemp=w["peakC"],
        holdingSlip=w["holdSlipRad"],
        voltageS=w["voltageLimitedS"],
        currentS=w["currentLimitedS"],
        breakaway=w["breakawayEfficiency"],
        running=w["efficiency"],
        locked=w["locked"],
        grossWh=m["used_wh"] + e["solar_wh"] - e["rejected_wh"],
    )
    return s


def summarize(case, name, rows, ref):
    """Use ratios of totals. Leave unmeasurable paired differences blank."""
    if [x["seed"] for x in rows] != [x["seed"] for x in ref]:
        raise ValueError("Unmatched seeds")
    finished = [x for x in rows if x["terminal"] == "finish"]
    both = [
        (x, y)
        for x, y in zip(rows, ref, strict=True)
        if x["terminal"] == y["terminal"] == "finish"
    ]
    useful = sum(r["valid"] for r in finished)
    return dict(
        case=case,
        arm=name,
        n=len(rows),
        finishes=len(finished),
        productive=sum(x["valid"] > 0 for x in finished),
        stalls=sum(x["wing"]["reason"] == "stall" for x in rows),
        turn=sum(x["fault"] == "Turn" for x in rows),
        collisions=sum(x["collision"] for x in rows),
        exclusions=sum(x["exclusion"] for x in rows),
        validOnFinishes=useful,
        whPerFinishedReading=sum(x["wh"] for x in rows) / useful if useful else None,
        pairedFinishes=len(both),
        pairedWingDeltaWh=mean(x["wingWh"] - y["wingWh"] for x, y in both)
        if both
        else None,
        pairedNetDeltaWh=mean(x["wh"] - y["wh"] for x, y in both) if both else None,
        **{
            key: mean(r[key] for r in rows)
            for key in (
                "valid",
                "validCells",
                "seconds",
                "wh",
                "grossWh",
                "wingWh",
                "driveWh",
                "labWh",
                "solarWh",
                "copper",
                "gearLoss",
                "holdingSlip",
                "voltageS",
                "currentS",
                "breakaway",
                "running",
            )
        },
    )


def cases(base, p, case, holdout):
    """Keep hardware, guidance and moving current separate in the comparison."""

    def fit(g="margin", motor="fit", pilot="limited", **options):
        return configure(base, p, g, motor, pilot, **options)

    yield "combined", fit(pilot="combined")
    yield "limited", fit()
    yield "original", base
    if holdout:
        yield "compact", fit("compact")
        return
    for pilot in ("economy", "damped", "adaptive"):
        yield pilot, matched.arm(base, pilot, None, None)
    if case != "upwind":
        return
    yield "control-only", fit("original")
    yield "gear-only", fit(pilot="base")
    yield "tack", fit(pilot="tack")
    yield "sampling", fit(pilot="sample")
    yield "compact", fit("compact")
    yield "fast", fit("fast")
    yield "rough", fit(rough=True)
    yield "fine", fit(fine=True)
    yield "wide", fit(motor="wide")
    yield "high", fit(motor="high")
    for name in ("planet", "dynamic", "braked", "hybrid", "legacy"):
        yield name, gearbox(base, p, name)


def fixture(exe, profiles, duties):
    """Apply the S1 command ceiling to the native fixtures and shaft histories."""
    jobs = []
    for j in profiles.values():
        w = deepcopy(j["worm"])
        ripple = w["railV"] / (4 * w["inductanceH"] * w["v2"]["switchHz"])
        w["currentLimitA"] = min(
            w["currentLimitA"], j["integrated"]["commandA"] + ripple / 2
        )
        jobs.append(w)
    sweep = dict(schema=1, workers=4, duties=duties, profiles=jobs, compact=True)
    result = json.loads(sim.loop.invoke(exe, "worm", data=json.dumps(sweep).encode()))
    return dict(zip(profiles, result, strict=True))


def bench(exe, profiles):
    """Return the static and loaded checks by study arm."""
    return {k: v["dyno"] for k, v in fixture(exe, profiles, []).items()}


@execution_session()
def run(out, seeds, workers, holdout=False):
    """Write raw replay templates, individual outcomes and matched finish differences."""
    out.mkdir(exist_ok=False, parents=True)
    binary = sim.loop.build()
    sources = sim.fingerprints(Path(__file__).resolve(), Path(matched.__file__))
    m = sim.science.science_model()
    p = settings(m)
    q = sim.candidate()
    info = dict(
        runtime=sim.science.REVISION,
        sources=sources,
        binary=sim.hull_study.digest(sim.loop.CRATE / binary),
        compiler=sim.loop.invoke("rustc", "-Vv").decode(),
        seeds=list(seeds),
        workers=workers,
        mode="unreleased single legs",
        hardwareAccepted=False,
        holdout=holdout,
        parameters=p,
        reference="combined",
    )
    write = sim.loop.write
    write(out / "candidate.json", q[0])
    write(out / "provenance.json", info)
    table = []
    for case in ("upwind",) if holdout else CASES:
        base = sim.scene(q, case, seeds[0])
        arms = dict(cases(base, p, case, holdout))
        if case == "upwind":
            write(out / "bench.json", bench(binary, arms))
        reference = None
        for name, template in arms.items():
            rows = []
            for i in range(0, len(seeds), workers * 2):
                jobs = [template | dict(seed=s) for s in seeds[i : i + workers * 2]]
                results = sim.loop.execute(
                    binary, q[1] | dict(jobs=jobs, workers=workers)
                )
                rows.extend(score(x) for x in results)
            if [x["seed"] for x in rows] != list(seeds):
                raise ValueError("Missing or reordered jobs")
            if reference is None:
                reference = rows
            stats = summarize(case, name, rows, reference)
            table.append(stats)
            write(
                out / (case + "-" + name + ".json"),
                dict(
                    config=q[1]["config"],
                    template=template,
                    templateHash=sim.fingerprint(template),
                    rows=rows,
                ),
            )
            print(
                case,
                name,
                stats["finishes"],
                stats["stalls"],
                stats["validOnFinishes"],
                round(stats["wh"], 4),
                flush=True,
            )
    sim.validate(sources)
    write(out / "summary.json", table)
    with (out / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--holdout", action="store_true")
    cli.add_argument("--count", type=int, default=24)
    cli.add_argument("--workers", type=int, default=12)
    a = cli.parse_args()
    if not 1 <= a.workers <= 32 or not 1 <= a.count <= 1000:
        cli.error("Invalid worker or seed count")
    first = 16521 if a.holdout else 6521
    run(a.output, range(first, first + a.count), a.workers, a.holdout)
