"""Test the W105 low-power controls on development draws, never holdout draws.

Generate complete paired jobs from the native model and installation binding.
These draws are for design iteration. Use the separate budget study for claims
about the held-out routes. No historical job or result is modified.
"""

import argparse
from pathlib import Path

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values
from . import avoidance_challenge as traffic
from . import mems_navigation as navigation

ARMS = ("reference", "damped", "adaptive")


def score(rows, index, name):
    """Pool elapsed exposure by route. Retain paired losses and early exits."""
    pairs = [
        dict(reference=p["arms"]["reference"], candidate=p["arms"][name]) for p in index
    ]
    subject = [rows[p["candidate"]] for p in pairs]
    result = wing._measure(subject, [rows[p["reference"]] for p in pairs], pairs)
    data = [r["metrics"]["dynamic_power"] for r in subject]
    for key in ("wing", "rudder", "drives", "scoped", "mcu"):
        result[key + "W"] = 3600 * sum(d["wh"][key] for d in data) / result["elapsedS"]
    for axis, channel in (("wing", "wing"), ("rudder", "helm")):
        result[axis + "Telemetry"] = dict(
            movingS=sum(d[axis]["moving_s"] for d in data),
            copperWh=sum(d[axis]["copper_wh"] for d in data),
            limitedS=sum(d[axis]["limited_s"] for d in data),
            commandRad=sum(
                r["metrics"]["effects"][channel + "_command_rad"] for r in subject
            ),
            travelRad=sum(r["metrics"]["power"][axis + "_rad"] for r in subject),
        )
    for key in (
        "grants",
        "planning",
        "damped",
        "control",
        "wing_change",
        "helm_change",
        "replay_imu",
        "overruns",
    ):
        result[key] = sum(d["activity"][key] for d in data)
    result["peakW"] = max(d["peak"]["drives"] for d in data)
    result["finishes"] = sum(r["metrics"]["terminal"] == "finish" for r in subject)
    return result


@execution_session()
def run(out, workers):
    """Write fresh development jobs, results, settings and provenance."""
    sources = wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__, navigation.__file__)
    }
    binding, batch, pairs = navigation.schedule(
        workers, {"ordinary": 2, "traffic": 1, "fault": 1}, first=2**43 + 862904
    )
    power = nav.dynamic_power_inputs()
    profile = analysis_values(nav.LOW_POWER_CONTROL)
    jobs, index = [], []
    for pair in pairs:
        job = batch["jobs"][pair["candidate"]] | dict(
            dynamic_power=power, estimators=dict.fromkeys(nav.ESTIMATORS, "baseline")
        )
        if pair["block"] == "ordinary" and pair["case"] == "crossing":
            continue
        if pair["block"] != "traffic":
            if job["scenario"]["actor"] is not None:
                raise ValueError("Unexpected actor in the control development set")
            job["scenario"] = job["scenario"] | dict(false_alarm=0.0)
        arms = {}
        for name in ARMS:
            arms[name] = len(jobs)
            jobs.append(
                job if name == "reference" else job | dict(low_power_control=name)
            )
        index.append(
            dict(
                case=pair["case"],
                block=pair["block"],
                seed=pair["seed"],
                arms=arms,
                scenario=job["scenario"]["name"],
            )
        )
    batch["jobs"] = jobs
    rows, build = wing._fresh(out, batch, index)
    wing._check_rows(rows, batch)
    for row in rows:
        m = row["metrics"]
        grants = m["dynamic_power"]["activity"]["grants"]
        if grants != -(-m["time_ms"] // profile["controlMs"]):
            raise ValueError("Missing power intervals")
    summary = {}
    for group in (*wing.BLOCKS, "rough", "beat"):
        subset = [
            p
            for p in index
            if group == p["block"]
            or (p["block"] == "ordinary" and group == p["scenario"])
        ]
        if not subset:
            continue
        summary[group] = {name: score(rows, subset, name) for name in ARMS}
        for name, m in summary[group].items():
            print(
                group,
                name,
                m["n"],
                "runs",
                m["finishes"],
                "finished",
                m["lostCells"],
                "cells lost",
                len(m["newHazards"]),
                "new hazards",
                round(m["drivesW"], 4),
                "W",
                m["damped"],
                "damped",
                m["planning"],
                "planned",
            )
    loop.write(out / "summary.json", summary)
    validate(sources)
    loop.write(
        out / "provenance.json",
        dict(
            phase="development",
            binding=binding,
            configuration=[
                wing.CANDIDATE,
                nav.MEMS,
                nav.STATE_POWER,
                nav.DRIVE_ENERGY,
                nav.LOW_POWER_CONTROL,
            ],
            modelProfile=profile,
            runtime=REVISION,
            build=build,
            sources=sources,
            artifacts={p.name: traffic.sha(p) for p in out.iterdir() if p.is_file()},
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    run(args.output, args.workers)
