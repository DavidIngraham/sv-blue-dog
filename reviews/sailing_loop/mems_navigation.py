"""Compare MEMS and V1 navigation on the same NR-01-W105 controller and routes.

Run from the repository root. A paired job changes only the navigation interface
and associated simulated sensor suite. The Rust application never receives truth.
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

# Independent of the actuator trials and repeatable across worker counts.
FIRST = 2**38 + 65841
DRAWS = {"ordinary": 20, "traffic": 12, "fault": 4}


def schedule(workers, draws, first=FIRST):
    """Use both mirrored routes and aerodynamic brackets at each weather draw."""
    if (
        not 1 <= workers <= 32
        or set(draws) != set(DRAWS)
        or any(not 1 <= v <= 100 for v in draws.values())
    ):
        raise ValueError("Expected 1..32 workers and 1..100 draws in every block")
    binding, config, args, power, layout, profiles = wing._inputs()
    templates = list(wing._cases(config, args, layout, profiles))
    modes = (nav.navigation_inputs("legacy"), nav.navigation_inputs())
    jobs, index = [], []
    for group, (block, count) in enumerate(draws.items()):
        for draw in range(count):
            seed = first + 100 * group + draw
            for case_block, label, template in templates:
                if case_block != block:
                    continue
                job = template | dict(
                    power=power, seed=seed, policy=binding["candidate"]["policy"]
                )
                index.append(
                    dict(
                        block=block,
                        case=label,
                        seed=seed,
                        reference=len(jobs),
                        candidate=len(jobs) + 1,
                    )
                )
                jobs.extend(job | mode for mode in modes)
    return binding, dict(schema=1, config=config, workers=workers, jobs=jobs), index


def pool(rows, key, errors):
    """Pool RMS by matched samples and retain counts for missing evidence.

    A run contributes only its comparisons to a numerical error. Startup and
    every unavailable, unmatched or duplicate grant remain in the denominator.
    """
    keys = ("grants", "comparisons", "unavailable")
    if key != "guidance_error":
        keys += ("unmatched", "duplicates")
    counts = dict.fromkeys(keys, 0)
    squares = dict.fromkeys(errors, 0.0)
    for row in rows:
        v = row["metrics"][key]
        n = v["comparisons"]
        if any(type(v[k]) is not int or v[k] < 0 for k in keys) or (
            v["grants"] != sum(v[k] for k in keys[1:])
            or v["grants"] != row["host"]["ticks"]
        ):
            raise ValueError("Invalid grant accounting")
        for k in keys:
            counts[k] += v[k]
        for k in errors:
            value = v[k]
            if n:
                if (
                    type(value) not in (float, int)
                    or value < 0
                    or not math.isfinite(value)
                ):
                    raise ValueError("Missing matched error")
                squares[k] += n * value**2
            elif value is not None:
                raise ValueError("Reported error without matched samples")
    return counts | {
        k: math.sqrt(value / counts["comparisons"]) if counts["comparisons"] else None
        for k, value in squares.items()
    }


def score(rows, pairs):
    """Keep coverage and hazards paired by job, including losses on early exits."""
    base = [rows[p["reference"]] for p in pairs]
    candidate = [rows[p["candidate"]] for p in pairs]
    result = {}
    for name, group in (("legacy", base), ("mems", candidate)):
        stats = wing._measure(group, base, pairs)
        metrics = [r["metrics"] for r in group]
        stats.update(
            drivesW=(stats["wingWh"] + stats["rudderWh"]) * 3600 / stats["elapsedS"],
            eligibleCells=sum(m["cells"] for m in metrics),
            longerGaps=sum(
                m["longest_gap_ms"] > ref["metrics"]["longest_gap_ms"]
                for m, ref in zip(metrics, base, strict=True)
            ),
            collisions=sum(m["collision"] for m in metrics),
            near=sum(m["near"] for m in metrics),
            heave=pool(group, "heave", ("rmse_m",)),
            guidance=pool(
                group,
                "guidance_error",
                ("horizontal_rmse_m", "horizontal_velocity_rmse_mps", "yaw_rmse_rad"),
            ),
            hostMeanUs=sum(r["host"]["mean_ns"] * r["host"]["ticks"] for r in group)
            / sum(r["host"]["ticks"] for r in group)
            / 1000,
        )
        if name == "mems":
            stats["navigation"] = pool(
                group,
                "navigation",
                (
                    "position_rmse_m",
                    "velocity_rmse_mps",
                    "horizontal_rmse_m",
                    "horizontal_velocity_rmse_mps",
                    "roll_rmse_rad",
                    "pitch_rmse_rad",
                    "yaw_rmse_rad",
                    "attitude_rmse_rad",
                ),
            )
        result[name] = stats
    return result


@execution_session()
def run(out, workers, small=False):
    """Create a replayable native batch, paired results, summary and fingerprints."""
    sources = wing._sources() | {
        Path(path).resolve().relative_to(loop.ROOT).as_posix(): digest(path)
        for path in (__file__, nav.__file__)
    }
    draws = dict.fromkeys(DRAWS, 1) if small else DRAWS
    first = FIRST + 1000 if small else FIRST
    binding, batch, index = schedule(workers, draws, first)
    profile = analysis_values(nav.FILTER)
    rows, build = wing._fresh(out, batch, index)
    wing._check_rows(rows, batch)
    summary = {}
    for block in draws:
        pairs = [p for p in index if p["block"] == block]
        summary[block] = dict(
            combined=score(rows, pairs),
            cases={
                case: score(rows, [p for p in pairs if p["case"] == case])
                for case in sorted({p["case"] for p in pairs})
            },
            brackets={
                name: score(
                    rows,
                    [
                        p
                        for p in pairs
                        if batch["jobs"][p["candidate"]]["section"]["stress"] == stress
                    ],
                )
                for name, stress in (("nominal", False), ("adverse", True))
            },
        )
    validate(sources)
    loop.write(out / "summary.json", summary)
    loop.write(
        out / "provenance.json",
        dict(
            configuration=[wing.CANDIDATE, nav.MEMS, nav.FILTER, nav.HEAVE],
            binding=binding,
            filterProfile=profile,
            runtime=REVISION,
            sources=sources,
            build=build,
            firstSeed=first,
            draws=draws,
            artifacts={p.name: traffic.sha(p) for p in out.iterdir() if p.is_file()},
        ),
    )
    for block, table in summary.items():
        for mode, m in table["combined"].items():
            print(
                block,
                mode,
                m["n"],
                m["terminal"],
                "heave",
                m["heave"],
                "drives W",
                round(m["drivesW"], 4),
                "paired losses",
                m["lostCells"],
                "collisions",
                m["collisions"],
                "near",
                m["near"],
            )
    print(out.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--small", action="store_true", help="one seed per block for integration checks"
    )
    options = parser.parse_args()
    run(options.output, options.workers, options.small)
