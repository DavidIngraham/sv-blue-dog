"""Paired test of V2 navigation with optional wave, contact and drift estimates.

Run locally on the existing W105 economy candidate. Original study selectors
and their signed navigation generator are consumed without modification.
"""

import argparse
import math
from pathlib import Path
from statistics import median

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values
from . import avoidance_challenge as traffic
from . import mems_navigation as previous

FIRST = 2**39 + 175023
DRAWS = previous.DRAWS


def schedule(workers, draws, first=FIRST):
    """Pair equally instrumented V2 jobs. Keep negative controls in their own block."""
    binding, batch, index = previous.schedule(workers, draws, first)
    jobs = batch["jobs"]
    for pair in index:
        source = jobs[pair["candidate"]] | dict(traffic={})
        jobs[pair["reference"]] = source
        jobs[pair["candidate"]] = source | dict(estimation_trial=True)
    controls = [p for p in index if p["seed"] == first and p["case"] == "straight"]
    for p in controls:
        template = jobs[p["reference"]]
        # Keep modeled receiver noise, remove gusts, waves, current and false
        # alarms. A second control is released at rest without any wind.
        zero = [0.0, 0.0, 0.0]
        scene = template["scenario"] | dict(
            current=zero,
            gust=0.0,
            hs=0.0,
            jonswap=template["scenario"]["jonswap"] | dict(swell=None),
            false_alarm=0.0,
        )
        for label, scenario in (
            ("straightNoCurrent", scene),
            ("rest", scene | dict(wind=zero, launch_speed=0.0)),
        ):
            base = template | dict(scenario=scenario, seed=first + 300)
            index.append(
                dict(
                    block="diagnostic",
                    case=label,
                    seed=base["seed"],
                    reference=len(jobs),
                    candidate=len(jobs) + 1,
                )
            )
            jobs.extend((base, base | dict(estimation_trial=True)))
    return binding, batch, index


def _rms(data, field, count="comparisons"):
    n = 0
    square = 0.0
    for item in data:
        size, error = item[count], item[field]
        if type(size) is not int or size < 0 or (size == 0 and error is not None):
            raise ValueError(f"Inconsistent {count} for {field}")
        if size:
            if type(error) not in (float, int) or error < 0 or not math.isfinite(error):
                raise ValueError(f"Missing matched {field}")
            n += size
            square += size * error**2
    return math.sqrt(square / n) if n else None


def _counts(data, names):
    summary = dict.fromkeys(names, 0)
    for row in data:
        for key in summary:
            if type(row[key]) is not int or row[key] < 0:
                raise ValueError(f"Invalid count for {key}")
            summary[key] += row[key]
    return summary


def drift(rows):
    """Pool horizontal-vector and signed leeway errors by their own valid counts."""
    summary = previous.pool(rows, "current", ("current_rmse_mps",))
    data = [r["metrics"]["current"] for r in rows]
    summary.update(
        _counts(
            data,
            (
                "within_2sigma",
                "leeway_comparisons",
                "leeway_unscored",
                "leeway_within_2sigma",
            ),
        )
    )
    for m in data:
        if (
            m["leeway_comparisons"] + m["leeway_unscored"] > m["comparisons"]
            or m["within_2sigma"] > m["comparisons"]
            or m["leeway_within_2sigma"] > m["leeway_comparisons"]
        ):
            raise ValueError("Inconsistent drift and leeway comparisons")
        for key in ("max_age_ms", "max_fit_age_ms", "oldest_age_ms", "first_valid_ms"):
            valid = type(m[key]) is int and m[key] >= 0
            if not (valid if m["comparisons"] else m[key] is None):
                raise ValueError(f"Inconsistent current {key}")
    for key in ("max_age_ms", "max_fit_age_ms", "oldest_age_ms"):
        summary[key] = max((m[key] for m in data if m[key] is not None), default=None)
    times = [m["first_valid_ms"] for m in data if m["comparisons"]]
    summary.update(
        leeway_rmse_rad=_rms(data, "leeway_rmse_rad", "leeway_comparisons"),
        jobs_with_current=len(times),
        jobs_with_leeway=sum(m["leeway_comparisons"] > 0 for m in data),
        earliest_first_valid_ms=min(times, default=None),
        median_first_valid_ms=median(times) if times else None,
    )
    return summary


def forecast(rows):
    """Compare forecasts to a frozen displacement on exactly the same targets."""
    data = [r["metrics"]["forecast"] for r in rows]
    keys = ("comparisons", "unavailable", "duplicates", "pending")
    result = _counts(data, (*keys, "grants", "within_2sigma"))
    for row, m in zip(rows, data, strict=True):
        if (
            sum(m[k] for k in keys) != m["grants"]
            or m["grants"] != row["host"]["ticks"]
            or m["within_2sigma"] > m["comparisons"]
        ):
            raise ValueError("Invalid forecast accounting")
    return result | dict(
        rmse_m=_rms(data, "rmse_m"), hold_rmse_m=_rms(data, "hold_rmse_m")
    )


def contacts(rows):
    """Pool simulator-keyed actor observations without discarding unmatched returns."""
    data = [r["metrics"]["contact_estimation"] for r in rows]
    errors = ("position_rmse_m", "velocity_rmse_mps")
    counts = [k for k, v in data[0].items() if k not in errors and v is not None]
    if any(
        m["tracked_grants"] > m["truth_grants"]
        or m["within_2sigma"] > m["sigma_comparisons"]
        for m in data
    ):
        raise ValueError("Invalid contact accounting")
    return _counts(data, counts) | {k: _rms(data, k) for k in errors}


def score(rows, pairs):
    """Compare paired outcomes with every terminal retained, including failed cases."""
    base = [rows[p["reference"]] for p in pairs]
    candidate = [rows[p["candidate"]] for p in pairs]
    if any(
        r["job"] | dict(estimation_trial=True) != c["job"]
        for r, c in zip(base, candidate, strict=True)
    ):
        raise ValueError("Paired jobs must differ only by estimation_trial")
    paired = previous.score(rows, pairs)
    ref, trial = paired["legacy"], paired["mems"]
    errors = tuple(k for k in trial["navigation"] if "_rmse_" in k)
    ref.update(
        navigation=previous.pool(base, "navigation", errors), contacts=contacts(base)
    )
    trial.update(
        current=drift(candidate),
        forecast=forecast(candidate),
        contacts=contacts(candidate),
        fewerReadings=sum(
            c["metrics"]["eligible"] < b["metrics"]["eligible"]
            for b, c in zip(base, candidate, strict=True)
        ),
        moreReadings=sum(
            c["metrics"]["eligible"] > b["metrics"]["eligible"]
            for b, c in zip(base, candidate, strict=True)
        ),
        lostLocationCount=sum(map(len, trial["lostCellIDs"].values())),
    )
    return dict(baseline=ref, trial=trial)


@execution_session()
def run(out, workers, small=False):
    """Run paired jobs once and record source, configuration and artifact hashes."""
    sources = wing._sources() | {
        Path(path).resolve().relative_to(loop.ROOT).as_posix(): digest(path)
        for path in (__file__, nav.__file__, previous.__file__)
    }
    draws = dict.fromkeys(DRAWS, 1) if small else DRAWS
    first = FIRST + 1000 if small else FIRST
    binding, batch, index = schedule(workers, draws, first)
    profiles = {k: analysis_values(fqn) for k, fqn in nav.TRIAL.items()}
    rows, build = wing._fresh(out, batch, index)
    wing._check_rows(rows, batch)
    summary = {
        "allRoutes": dict(
            combined=score(rows, [p for p in index if p["block"] != "diagnostic"])
        )
    }
    for block in (*draws, "diagnostic"):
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
            configuration=[
                wing.CANDIDATE,
                nav.MEMS,
                nav.FILTER,
                nav.HEAVE,
                *nav.TRIAL.values(),
            ],
            binding=binding,
            profiles=profiles,
            runtime=REVISION,
            sources=sources,
            build=build,
            firstSeed=first,
            draws=draws,
            artifacts={p.name: traffic.sha(p) for p in out.iterdir() if p.is_file()},
        ),
    )
    for block, table in summary.items():
        m = table["combined"]["trial"]
        print(
            block,
            m["n"],
            m["terminal"],
            "current",
            m["current"],
            "heave",
            m["heave"]["rmse_m"],
            "paired losses",
            m["lostCells"],
            "new hazards",
            m["newHazards"],
        )
    print(out.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--small",
        action="store_true",
        help="one separate seed per block for development",
    )
    options = parser.parse_args()
    run(options.output, options.workers, options.small)
