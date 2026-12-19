"""Run paired H1 and I1 single-leg experiments without mission release."""

import argparse
from collections import Counter
from copy import deepcopy
from math import atan, tan
from pathlib import Path
from statistics import mean

from sysml_python import execution_session
from . import integrated as sim

PILOTS = ("economy", "damped", "adaptive", "selective")
CASES = ("upwind", "clear", "crossing", "two")


def arm(base, name, slow, efficiency):
    """Vary one pilot or wing assumption, preserving weather and trip limits."""
    job = deepcopy(base)
    w = job["worm"]
    if name in PILOTS[:-1]:
        job.pop("survey")
        if name == "economy":
            job.pop("low_power_control")
        else:
            job["low_power_control"] = name
    elif name == "slow":
        # Reduce position-loop gain. The installed mechanical rate limit
        # stays fixed, including for a large, saturated correction.
        w["positionTauS"] *= w["loadedRateRadS"] / slow
    elif name == "equal-friction":
        w["staticFrictionCoefficient"] = w["frictionCoefficient"]
    elif name == "budget-low":
        # Equivalent forward worm loss for the lower total budget efficiency.
        # This sensitivity also changes reverse efficiency and self-locking.
        lead = w["leadRad"]
        mu = tan(atan(w["pregearEfficiency"] * tan(lead) / efficiency) - lead)
        w.update(frictionCoefficient=mu, staticFrictionCoefficient=mu)
    elif name == "fine":
        job["step_ms"] //= 2
    elif name == "no-traffic":
        job["scenario"]["actor"] = None
    elif name != "selective":
        raise ValueError(name)
    return job


def score(row):
    """Retain individual outcomes, including interrupted legs and first trips."""
    j, m = row["job"], row["metrics"]
    e = m.get("integrated", {})
    if e:
        sim.verify_energy(m)
    return dict(
        seed=j["seed"],
        terminal=m["terminal"],
        fault=m["fault"],
        collision=m["collision"],
        exclusion=m["entered_exclusion"],
        eligible=m["eligible"],
        valid=e.get("valid"),
        reports=e.get("reports"),
        clearance=m["min_clearance_m"],
        seconds=m["time_ms"] / 1000,
        wh=m["used_wh"],
        driveWh=e.get("drive_wh"),
        labWh=e.get("lab_wh"),
        solarWh=e.get("solar_wh"),
        wingWh=m["worm"]["busWh"],
        wing=m["worm_health"],
        trip=m["worm"].get("tripSample"),
        helmTrip=m["helm_drive"].get("tripSample"),
        tacks=m["tacks"],
    )


def aggregate(rows):
    """Report per-attempt averages and retain all denominators."""
    return dict(
        n=len(rows),
        outcomes=dict(
            Counter(r["terminal"] if r["fault"] == "None" else r["fault"] for r in rows)
        ),
        stalls=sum(r["wing"]["reason"] == "stall" for r in rows),
        collisions=sum(r["collision"] for r in rows),
        exclusions=sum(r["exclusion"] for r in rows),
        **{
            k: mean(r[k] for r in rows)
            for k in (
                "wh",
                "driveWh",
                "labWh",
                "solarWh",
                "valid",
                "eligible",
                "seconds",
                "wingWh",
            )
            if rows[0][k] is not None
        },
    )


@execution_session()
def run(out, seeds, workers):
    """Save templates and ordered per-seed scores against current source fingerprints."""
    out.mkdir(parents=True, exist_ok=False)
    loop = sim.loop
    binary = loop.build()
    sources = sim.fingerprints(Path(__file__).resolve())
    model = sim.science.science_model()
    slow = model.eval(sim.SERVO + "lowWingSpeed")
    efficiency = model.eval(sim.SERVO + "lowerEfficiency")
    q = sim.candidate()
    _, parent = sim.hull_study.candidate([0, 0, 0])
    batch, blocks = sim.survey.jobs(parent, False)
    h1 = {}
    for label, j in blocks["swell-pass"] + blocks["swell-fault"]:
        if label == "selective":
            h1.setdefault(j["scenario"]["name"], j)
    summary = {}
    info = dict(
        runtime=sim.science.REVISION,
        sources=sources,
        binary=sim.hull_study.digest(loop.CRATE / binary),
        compiler=loop.invoke("rustc", "-Vv").decode(),
        seeds=list(seeds),
        workers=workers,
        mode="unreleased single legs",
        hardwareAccepted=False,
    )
    loop.write(out / "candidate.json", q[0])
    loop.write(out / "provenance.json", info)
    for case in CASES:
        base = sim.scene(q, case, seeds[0])
        labels = list(PILOTS)
        if case == "upwind":
            labels = [
                "slow",
                "equal-friction",
                "budget-low",
                "no-traffic",
                "fine",
            ] + labels
        for label in labels + ["H1"]:
            if label == "H1":
                template = deepcopy(
                    h1[dict(clear="straight", upwind="beat").get(case, "crossing")]
                )
                template.update(scenario=base["scenario"], trace=False)
                if "traffic" in base:
                    template["traffic"] = base["traffic"]
                config = batch["config"]
            else:
                template = arm(base, label, slow, efficiency)
                config = q[1]["config"]
            rows = []
            for i in range(0, len(seeds), workers * 2):
                jobs = [template | dict(seed=s) for s in seeds[i : i + 2 * workers]]
                rows.extend(
                    score(r)
                    for r in loop.execute(
                        binary,
                        dict(schema=1, config=config, jobs=jobs, workers=workers),
                    )
                )
            if [r["seed"] for r in rows] != list(seeds):
                raise ValueError("Unpaired output")
            key = case + "-" + label
            loop.write(
                out / (key + ".json"), dict(config=config, template=template, rows=rows)
            )
            summary[key] = aggregate(rows)
            print(key, summary[key]["outcomes"], flush=True)
    sim.validate(sources)
    loop.write(out / "summary.json", summary)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--seed", type=int, default=6521)
    cli.add_argument("--count", type=int, default=24)
    cli.add_argument("--workers", type=int, default=8)
    a = cli.parse_args()
    if not (
        1 <= a.count <= 10000
        and 1 <= a.workers <= 32
        and 0 <= a.seed <= 2**32 - a.count
    ):
        cli.error("Invalid seed range or worker count")
    run(a.output, range(a.seed, a.seed + a.count), a.workers)
