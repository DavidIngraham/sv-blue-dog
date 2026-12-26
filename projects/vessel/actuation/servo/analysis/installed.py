"""Locked SC-01 loading comparison and a no-authority pre-feather diagnostic.

All arms retain registered gear ratios, torque and trip guards. The 25 s
Hatchery window is deliberately short and provides no passage credit. The
feathered arm changes the initial condition only, with no implied ability
to reach that attitude under load or hold it after a loss of power.
"""

from pathlib import Path
import json
from sysml_python import execution_session

from projects.vessel.assembly.analysis import (
    production_load as load,
    sea_trial as sea,
    integrated as sim,
    matched,
)
from . import cartridges, rotating
from .cartridges import SEEDS

WORK = cartridges.WORK.parent / "installed"


def after_trip(result):
    """Summarize 100 ms observations after an independently latched stall."""
    row = sea.row(result)
    trip = row["trip"]
    if not trip:
        return None
    ms = row["wing"]["tripMs"]
    frames = result["trace"]["frames"]
    subsequent = [f for f in frames if f["ns"] / 1e6 > ms]
    if not subsequent:
        return dict(ms=ms, samples=0)

    def stats(group):
        if not group:
            return None
        s = [f["worm"] for f in group]
        values = [abs(x["opposingNm"]) for x in s]
        return dict(
            samples=len(group),
            powered=sum(bool(x["enabled"]) for x in s),
            maxAbsTorqueNm=max(values),
            lastAbsTorqueNm=values[-1],
            exceedBreakaway=sum(x >= trip["breakawayNm"] for x in values),
            maxShiftRad=max(abs(x["angleRad"] - trip["angleRad"]) for x in s),
            endAngleRad=s[-1]["angleRad"],
        )

    return dict(
        ms=ms,
        atTrip=trip,
        firstSecond=stats([f for f in subsequent if f["ns"] / 1e6 <= ms + 1000]),
        all=stats(subsequent),
    )


def evaluate(binary, record, inputs, name, option, installed):
    """Persist one independent draw for every shared weather seed and trip tail."""
    q, trial, maps = inputs
    if installed:
        q = load.load(q)
        for job in tuple(q[2]):
            q[2][job] = rotating.bind(q[2][job], record=record)
        trial = load.bind(trial | option[1])
    batch = q[1] | dict(workers=4)
    cases = (
        ("Hatchery sets",)
        if name == "feather"
        else ("clear", "upwind", "weeds", "Hatchery sets")
    )
    bases = {case: sea.course(q, maps, case) for case in cases}
    data = dict(installed=trial.get("installed"), conditions=option[1], runs={})
    for case, base in bases.items():
        jobs = [
            sea.trade.apply(sea.arm(base, trial, "full", "selective", seed), option)
            for seed in SEEDS
        ]
        stress = case == "Hatchery sets"
        if stress:
            for j in jobs:
                j["scenario"]["seconds"] = 25
        sim.loop.write(WORK / f"{name}-{case}-sample.json", jobs[0])
        results = sim.loop.execute(binary, batch | dict(jobs=jobs))
        rows = [sea.row(r) for r in results]
        if [r["seed"] for r in rows] != SEEDS:
            raise ValueError("Lost pairing")
        trips = {}
        for row, j in zip(rows, jobs, strict=True):
            if row["trip"]:
                trace = sim.loop.execute(
                    binary, batch | dict(jobs=[j | dict(trace=True)])
                )[0]
                if sea.row(trace)["trip"] != row["trip"]:
                    raise ValueError("Trace changed decision")
                trips[row["seed"]] = after_trip(trace)
        stats = matched.aggregate(rows)
        data["runs"][case] = dict(
            aggregate=stats, mission=sea.trade.summary(rows), trips=trips
        )
        sim.loop.write(WORK / f"{name}-{case}.json", rows)
        print(name, case, stats["outcomes"], "trips", len(trips), flush=True)
    if name != "feather":
        data["passage"] = sea.passage(WORK, binary, batch, trial, bases, option, SEEDS)
    return data


@execution_session()
def run():
    """Run the reference and installed boats from a fresh matched input tuple."""
    WORK.mkdir(exist_ok=True, parents=True)
    binary = sim.loop.build()
    record = rotating.checked()
    q = sea.inputs()
    span = sim.science.science_model().eval("BlueDogScienceHull::gorgeCandidate.spanM")
    source = sea.sources() | sim.fingerprints(
        Path(__file__), Path(rotating.__file__), rotating.OUT, Path(load.__file__)
    )
    result = dict(
        runtime=sim.science.REVISION,
        sources=source,
        seeds=SEEDS,
        binary=sim.hull_study.digest(sim.loop.CRATE / binary),
        compiler=sim.loop.invoke("rustc", "-Vv").decode(),
        accepted=False,
        isolatedComparison=sim.hull_study.digest(
            rotating.shop.S1 / "Drive-Checks.json"
        ),
    )
    for name, installed, start in [
        ("reference", False, "Established"),
        ("installed", True, "Established"),
        ("feather", True, "Feather"),
    ]:
        option = (name, dict(spanM=span, start=start), "longer")
        result[name] = evaluate(binary, record, q, name, option, installed)
        sim.loop.write(WORK / "progress.json", result)
    sim.validate(source)
    rotating.checked()
    if load.installed() != result["installed"]["installed"]:
        raise ValueError("Replaced loading while running")
    (rotating.shop.S1 / "Installed-Checks.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n",
        encoding="utf8",
        newline="\n",
    )


if __name__ == "__main__":
    run()
