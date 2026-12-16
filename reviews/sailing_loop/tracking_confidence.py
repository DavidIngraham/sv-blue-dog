"""NR-01-W105 paired tracking refinement. Keep trim and current fixed.

First run with development seeds. Use --confirmation only once the controller
and cases have been fixed. All case definitions are synthetic stress probes.
"""

import argparse
import math
from pathlib import Path
from statistics import mean

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values

from . import avoidance_challenge as traffic
from . import contact_estimation as contact

PROFILE = "BlueDogTrackingConfidence::Inputs"
FIRST = 2**42 + 54479
CONFIRMATION = 2**43 + 54479


def variants(base, name, sign):
    """Return scene changes without touching the trial sensor or mission."""
    if name == "reversed":
        return
    yield name, base
    s = base["scenario"]
    if name == "crossing":
        yield "mixed", base | dict(scenario=s | dict(false_alarm=0.45))
    elif name == "overtaken":
        yield "sternClutter", base | dict(scenario=s | dict(false_alarm=0.25))
        # Mirror the wind and move the overtaker to both sides of the route.
        for case, offset, speed in (
            ("sternOpposite", -1.5, 2.0),
            ("sternSlow", 1.0, 1.65),
            ("sternFast", 2.0, 2.5),
            ("sternClose", 0.5, 2.0),
        ):
            actor = s["actor"] | dict(
                start=[-12.0, sign * offset, 0.0], velocity=[speed, 0.0, 0.0]
            )
            yield case, base | dict(scenario=s | dict(actor=actor), traffic={})


def schedule(count=4, workers=4, first=FIRST):
    """Resolve one W105 binding and pair trial and guarded jobs in row order."""
    binding, batch, previous = contact.schedule(count, workers, first)
    pairs = []
    jobs = []
    for p in previous:
        for name, job in variants(batch["jobs"][p["reference"]], p["case"], p["sign"]):
            pairs.append(
                p | dict(case=name, reference=len(jobs), candidate=len(jobs) + 1)
            )
            for tracking in ("trial", "guarded"):
                jobs.append(
                    job
                    | dict(
                        estimators=dict(
                            wave="baseline", tracking=tracking, current="baseline"
                        )
                    )
                )
    return binding, batch | dict(jobs=jobs), pairs


def summarize(rows, pairs, config):
    """Preserve case-specific clearances, commands, faults and energy."""
    totals = contact.summarize(rows, pairs)
    for arm, stats in totals.items():
        metrics = [rows[p[arm]]["metrics"] for p in pairs]
        exposure = math.fsum(m["duties"]["avoid"]["elapsed_s"] for m in metrics)
        stats.update(
            avoidS=exposure,
            avoidFraction=exposure / stats["elapsedS"],
            worstHoldS=max(m["effects"]["longest_avoid"] for m in metrics)
            * config["controlMs"]
            / 1000,
            retrieved=sum(m["retrieval_requests"] for m in metrics),
            collisionAfterRequest=sum(
                m["collision"]
                and m["request_ms"] is not None
                and m["request_ms"] < m["time_ms"]
                for m in metrics
            ),
            worstReserveWh=min(m["reserve_margin_wh"] for m in metrics),
            eligible=sum(m["eligible"] for m in metrics),
            attempts=sum(m["attempts"] for m in metrics),
            worstGapMs=max(m["longest_gap_ms"] for m in metrics),
            supportedFalse=sum(m["contact_support"]["false_grants"] for m in metrics),
            supportedPhysical=sum(
                m["contact_support"]["physical_grants"] for m in metrics
            ),
        )
        for i, actor in enumerate(("first", "second")):
            d = [
                m["actor_clearance_m"][i]
                for m in metrics
                if m["actor_clearance_m"][i] is not None
            ]
            stats[actor] = (
                dict(
                    minM=min(d),
                    meanM=mean(d),
                    near=sum(0 < x < config["nearM"] for x in d),
                )
                if d
                else None
            )
    return totals


@execution_session()
def run(output, count, workers, confirmation=False):
    """Record complete paired inputs and results with source and binary hashes."""
    sources = wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__, contact.__file__)
    }
    first = CONFIRMATION if confirmation else FIRST
    binding, batch, pairs = schedule(count, workers, first)
    profile = analysis_values(PROFILE)
    rows, build = wing._fresh(output, batch, pairs)
    wing._check_rows(rows, batch)
    results = {
        name: summarize(rows, [p for p in pairs if p["case"] == name], batch["config"])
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
                contact.PROFILE,
                PROFILE,
            ],
            profile=profile,
            artifacts={p.name: traffic.sha(p) for p in output.iterdir() if p.is_file()},
        ),
    )
    print(
        "case arm n finish collision near minClearance endAvoidFraction worstHoldS lostCells driveW"
    )
    for name, arms in results.items():
        for arm, s in arms.items():
            print(
                name,
                arm[0],
                s["n"],
                s["terminal"].get("finish", 0),
                s["collisions"],
                s["near"],
                round(s["first"]["minM"], 2) if s["first"] else None,
                round(s["avoidFraction"], 2),
                round(s["worstHoldS"], 1),
                s["lostCells"],
                round(s["drivesW"], 2),
            )
    print(output.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--count", type=int, default=4)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--confirmation", action="store_true")
    args = parser.parse_args()
    run(args.output, args.count, args.workers, args.confirmation)
