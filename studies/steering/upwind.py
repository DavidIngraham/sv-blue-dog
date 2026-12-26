"""Repeat the independently gated eight-leg SC-01 passage on each installation.

These are the pre-existing synthetic 55 m reciprocal mark exercises. No
geographic launch approval is inferred. The detailed return trials use
one continuous BD02 trajectory and their separate three-metre endpoint.
"""

import argparse
import json
import os
from pathlib import Path

from sysml_python import execution_session

from projects.vessel.assembly.analysis import sea_trial as sea, sea_trials as kit, production_load
from projects.vessel.actuation.servo.analysis import rotating
from . import voyages as v

sim = sea.sim
ROOT = v.ROOT
WORK = v.WORK / "passage"
BASELINE = "52ba21b7cb65ad6f02011cf1792acee97ccb1c9ac24994b24c0e6a96426bbfca"


def _row(row):
    m = row["metrics"]
    e = m["integrated"]
    pack = {
        k: e[k + "_wh"]
        for k in (
            "radio",
            "lab",
            "pump",
            "drive",
            "service",
            "solar",
            "rejected",
            "dissipation",
        )
    }
    gross = sum(pack[k] for k in ("radio", "lab", "pump", "drive", "service"))
    residual = (
        gross + pack["rejected"] + pack["dissipation"] - pack["solar"] - m["used_wh"]
    )
    if gross <= 0 or abs(residual) / gross >= 0.01:
        raise ArithmeticError("Ledger closure failed")
    record = sea.row(row)
    s = m["sea"]["wind"]["scores"]
    speed = m["position"][0] / (m["time_ms"] / 1000) if m["time_ms"] else None
    peak = max(
        q["peak_rail_w"]
        for q in m["axes"].values()
        if isinstance(q, dict) and "peak_rail_w" in q
    )
    stall = m["worm"]["tripped"] or m["helm_drive"]["tripped"]
    return dict(
        seed=row["job"]["seed"],
        originalMarkGate=sea.trade.safe(record),
        arrest=stall,
        terminal=m["terminal"],
        fault=m["fault"],
        tacks=m["tacks"],
        achievedAlongMps=speed,
        errorM=m["end_error_m"],
        closestM=m["closest_goal_m"],
        crossM=m["max_cross_m"],
        timeMs=m["time_ms"],
        reserveWh=m["reserve_margin_wh"],
        position=m["position"],
        service=pack,
        netWh=m["used_wh"],
        grossWh=gross,
        residualWh=residual,
        peakSingleAxisRailW=peak,
        peakA=e["peak_a"],
        attempted=m["attempts"],
        windAttempts=e["attempted"],
        windAccepted=s["accepted"],
        acousticJ=e["acquisition_j"],
        eligibleModelReadings=e["valid"],
        rejectedTilt=m["first_rejection"]["tilt"],
        unsupportedMs=m["domain"]["unsupported_ms"],
    )


def product(binary, tag, jobs, batch, settings):
    """Authorize from fresh native forecasts, carry each accepted state independently."""
    folder = WORK / tag
    folder.mkdir(exist_ok=True, parents=True)
    exe = Path(os.path.relpath(binary.resolve(), sim.loop.CRATE)).as_posix()
    index = [("approach", j) for j in jobs]
    out, rows = sim.run_legs(exe, batch, index, settings, folder, "out")
    back = [
        ("approach", h)
        for (_, j), r in zip(out, rows, strict=True)
        if (h := sim.return_job(j, r, settings))
    ]
    _, returns = sim.run_legs(exe, batch, back, settings, folder, "home", True)
    first = {r["job"]["seed"]: _row(r) for r in rows}
    last = {r["job"]["seed"] - 2000: _row(r) for r in returns}
    passed = [
        s
        for s, r in last.items()
        if first[s]["originalMarkGate"] and r["originalMarkGate"]
    ]
    all_rows = [*first.values(), *last.values()]
    if tag == "platform" and any(
        q["service"]["lab"] or q["attempted"] or q["eligibleModelReadings"]
        for q in all_rows
    ):
        raise AssertionError("Unexpected laboratory activity")
    totals = {
        k: sum(q[k] for q in all_rows)
        for k in (
            "grossWh",
            "netWh",
            "acousticJ",
            "windAttempts",
            "windAccepted",
            "timeMs",
            "unsupportedMs",
        )
    }
    totals["whByBranch"] = (
        {k: sum(q["service"][k] for q in all_rows) for k in all_rows[0]["service"]}
        if all_rows
        else {}
    )
    return dict(
        solver=v.digest(binary),
        attempts=len(jobs),
        outbound=len(rows),
        homeAuthorized=len(last),
        originalMarkGate=len(passed),
        truthWithinThree=sum(last[s]["errorM"] <= 3 for s in passed),
        timeOutS=sum(r["timeMs"] for r in first.values()) / 1000,
        tacksOut=sum(r["tacks"] for r in first.values()),
        usableReadings=sum(first[s]["eligibleModelReadings"] for s in passed),
        peakA=max((q["peakA"] for q in all_rows), default=None),
        minimumReserveWh=min((q["reserveWh"] for q in all_rows), default=None),
        arrests=sum(q["arrest"] for q in all_rows),
        total=totals,
        out=first,
        home=last,
        logs={p.name: v.digest(p) for p in folder.glob("*.json")},
    )


def _inputs():
    q, trial, maps = sea.inputs()
    q = production_load.load(q)
    record = rotating.checked()
    for k in q[2]:
        q[2][k] = rotating.bind(q[2][k], record=record)
    span = sim.science.science_model().eval("BlueDogScienceHull::gorgeCandidate.spanM")
    option = ("installed", dict(spanM=span, start="Established"), "longer")
    base = sea.course(q, maps, "upwind")
    trial = production_load.bind(trial | option[1])
    settings = sim.passage.settings()
    jobs = []
    for seed in v.protocol()["development"]["seeds"]:
        j = sea.trade.apply(sea.arm(base, trial, "full", "selective", seed), option)
        j["survey"].update(
            approach=True,
            endpointEaseRad=settings["endpointEaseRad"],
            beatEaseRad=settings["beatEaseRad"],
        )
        jobs.append(j)
    return jobs, q[1] | dict(workers=4), settings


@execution_session()
def run(current, control):
    """Write all current results with individual seeds, not only completed marks."""
    if control and v.digest(control) != BASELINE:
        raise ValueError("Use only the locked pre-change host")
    jobs, batch, settings = _inputs()
    sources = v._sources() | {
        str(path.relative_to(ROOT).as_posix()): v.digest(path)
        for path in (
            Path(__file__),
            Path(sim.__file__),
            Path(sim.passage.__file__),
            Path(sim.headway.__file__),
            Path(sea.__file__),
            Path(rotating.__file__),
            rotating.OUT,
        )
    }
    report = dict(
        sources=sources,
        runtime=sim.science.REVISION,
        settings=settings,
        qualified=False,
    )
    for label, exe, series in (
        ("control", control, jobs),
        ("installed", current, jobs),
        ("platform", current, [kit.blank_job(j) for j in jobs]),
    ):
        if exe:
            result = product(exe, label, series, batch, settings)
            report[label] = result
            print(
                label,
                {
                    k: value
                    for k, value in result.items()
                    if k not in {"out", "home", "logs"}
                },
                flush=True,
            )
    if control:
        a, b = (WORK / k / "out-batch.json" for k in ("control", "installed"))
        if json.loads(a.read_bytes()) != json.loads(b.read_bytes()):
            raise ValueError(
                "Forecast decisions differ; retain raw outcomes and inspect"
            )
    sim.loop.write(v.DIR / "upwind.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--control", type=Path)
    args = parser.parse_args()
    run(args.binary, args.control)
