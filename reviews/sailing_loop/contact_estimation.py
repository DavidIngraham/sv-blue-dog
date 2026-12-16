"""Paired MEMS contact trials with independent weather seeds on NR-01-W105.

Run from the project root. Each case crosses both mirror directions and both
aerodynamic brackets, holding geometry and sensor inputs fixed within a pair.
The estimator switch also changes the wave estimate used by economy control.
"""

import argparse
import math
from pathlib import Path

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values

from . import avoidance_challenge as traffic

PROFILE = "BlueDogContactEstimation::Inputs"
FIRST = 2**40 + 17031
CONFIRMATION = 2**41 + 17031


def cases(job, sign):
    """Crossing and passing variants. Actor coordinates are east/north metres."""

    def actor(x, y, u, v):
        return {
            "class": "Boat",
            "radius": 1.4,
            "start": [x, sign * y, 0.0],
            "velocity": [u, sign * v, 0.0],
        }

    primary = actor(16, 15, 0, -0.9)
    second = actor(25, -21, 0, 1)
    twin = dict(second=second)
    scene = job["scenario"] | dict(actor=primary)
    yield "crossing", scene, twin
    yield "reversed", scene, twin | dict(reverse_returns=True)
    yield (
        "occluded",
        scene,
        twin
        | dict(occlusion_start_ms=6500, occlusion_duration_ms=4000, occluded_actor=0),
    )
    yield "overtaken", scene | dict(actor=actor(-12, 1.5, 2, 0)), twin
    yield "late", scene | dict(latency=900), twin
    yield "ghosts", scene | dict(actor=None, false_alarm=0.45), {}
    yield "blind", scene | dict(visibility=0.0, false_alarm=0.0), twin
    yield "outage", scene, twin | dict(blind_start_ms=6500, blind_duration_ms=4000)
    yield "lost", scene | dict(fault="ScanLoss", onset=6.5), twin


def schedule(count=4, workers=4, first=FIRST):
    """Return configuration, batch and pairing index in exact simulator order."""
    if not 1 <= count <= 50 or not 1 <= workers <= 32:
        raise ValueError("Use 1..50 draws and 1..32 workers")
    binding, config, args, power, layout, profiles = wing._inputs()
    jobs = []
    index = []
    mode = nav.navigation_inputs()
    for block, name, base in wing._cases(config, args, layout, profiles):
        if block != "traffic" or name != "crossing":
            continue
        sign = 1 if base["scenario"]["actor"]["start"][1] > 0 else -1
        for draw in range(count):
            for label, scene, extra in cases(base, sign):
                job = (
                    base
                    | mode
                    | dict(
                        scenario=scene,
                        traffic=extra,
                        policy="economy",
                        power=power,
                        seed=first + draw,
                    )
                )
                index.append(
                    dict(
                        case=label,
                        sign=sign,
                        seed=job["seed"],
                        reference=len(jobs),
                        candidate=len(jobs) + 1,
                    )
                )
                jobs.extend((job, job | dict(estimation_trial=True)))
    assert len(index) == count * 4 * 9 and {i["sign"] for i in index} == {-1, 1}
    return binding, dict(schema=1, config=config, workers=workers, jobs=jobs), index


def summarize(rows, pairs):
    """Use matched grant counts for errors and preserve all terminal states."""
    reference = [rows[p["reference"]] for p in pairs]
    scores = {}
    for arm in ("reference", "candidate"):
        group = [rows[p[arm]] for p in pairs]
        stats = wing._measure(group, reference, pairs)
        metrics = [r["metrics"] for r in group]
        contact = [m["contact_estimation"] for m in metrics]
        count = sum(v["comparisons"] for v in contact)
        totals = {
            k: sum(v[k] for v in contact)
            for k in contact[0]
            if k not in ("position_rmse_m", "velocity_rmse_mps", "unaligned_scans")
        }
        for k in ("position_rmse_m", "velocity_rmse_mps"):
            totals[k] = (
                math.sqrt(
                    math.fsum(
                        v[k] ** 2 * v["comparisons"]
                        for v in contact
                        if v["comparisons"]
                    )
                    / count
                )
                if count
                else None
            )
        stats.update(
            contact=totals,
            detectorGhosts=sum(m["false_tracks"] for m in metrics),
            collisions=sum(m["collision"] for m in metrics),
            near=sum(m["near"] for m in metrics),
            drivesW=(stats["wingWh"] + stats["rudderWh"]) * 3600 / stats["elapsedS"],
            hostMeanUs=sum(r["host"]["ticks"] * r["host"]["mean_ns"] for r in group)
            / sum(r["host"]["ticks"] for r in group)
            / 1000,
        )
        scores[arm] = stats
    return scores


@execution_session()
def run(output, count, workers, confirmation=False):
    """Write a native replayable traffic batch, matched scores and source hashes."""
    sources = wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__)
    }
    first = CONFIRMATION if confirmation else FIRST
    binding, batch, pairs = schedule(count, workers, first)
    profile = analysis_values(PROFILE)
    rows, build = wing._fresh(output, batch, pairs)
    wing._check_rows(rows, batch)
    results = {
        name: summarize(rows, [p for p in pairs if p["case"] == name])
        for name in sorted({p["case"] for p in pairs})
    }
    validate(sources)
    loop.write(output / "summary.json", results)
    loop.write(
        output / "provenance.json",
        dict(
            binding=binding,
            runtime=REVISION,
            build=build,
            sources=sources,
            firstSeed=first,
            draws=count,
            configuration=[
                wing.CANDIDATE,
                nav.MEMS,
                nav.FILTER,
                nav.HEAVE,
                *nav.TRIAL.values(),
            ],
            profile=profile,
            artifacts={p.name: traffic.sha(p) for p in output.iterdir() if p.is_file()},
        ),
    )
    print(
        "case arm n finish collision near swaps id_changes false_grants matched position_rmse_m"
    )
    for name, arms in results.items():
        for arm, stats in arms.items():
            c = stats["contact"]
            print(
                name,
                arm,
                stats["n"],
                stats["terminal"].get("finish", 0),
                stats["collisions"],
                stats["near"],
                c["swaps"],
                c["identity_changes"],
                c["false_track_grants"],
                c["comparisons"],
                c["position_rmse_m"],
            )
    print(output.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=4)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument(
        "--confirmation", action="store_true", help="Use a disjoint weather cohort"
    )
    opts = parser.parse_args()
    run(opts.output, opts.count, opts.workers, opts.confirmation)
