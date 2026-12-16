"""Generate alternatives under overall-length caps, without a preference score.

This is a local, quasi-steady concept search. Whole-mission paired scenarios
must supply the later comparison metrics; no completion probability is inferred.
"""

import argparse
import json
import math
import platform
import subprocess
import scipy
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from .search import Problem
from .installation import require_installation
from ..evidence.records import source_hashes, input_path, digest
from ..model.runtime import ROOT


def nondominated(rows, objectives):
    """Minimization frontier; do not compare incomplete or failed candidates."""
    eligible = [
        r
        for r in rows
        if r["feasible"]
        and all(name in r and math.isfinite(r[name]) for name in objectives)
    ]
    return [
        r
        for r in eligible
        if not any(
            all(other[n] <= r[n] for n in objectives)
            and any(other[n] < r[n] for n in objectives)
            for other in eligible
            if other is not r
        )
    ]


def capped_initial(problem):
    """Start the reference search from live IC-01 dimensions and archived state guesses.

    Project only this generated guess into the reference search domain. The
    reference equipment and sizing bounds still govern its reevaluation.
    In particular a clipped pack is no longer the named installation.
    """
    from ..mission.integrated_sizing import named_configuration

    _, design = named_configuration()
    size = problem.design_count
    physical = np.array([design[n] for n in problem.design_names], dtype=float)
    physical[problem.length_index] = min(
        physical[problem.length_index], problem.overall_length_limit_m
    )
    seed = problem.initial().copy()
    seed[:size] = np.clip((physical - problem.lo[:size]) / problem.span[:size], 0, 1)
    return seed


def independent_starts(problem, seeds, warm):
    """Retain supplied starts and span the normalized mast bounds on each cap.

    A warm point may accelerate smaller caps. Never let a prior local result
    replace all independent starts. Do not mutate a caller's seed vector.
    """
    initial = (
        list(seeds)
        if len(seeds)
        else [
            capped_initial(problem)
            if isinstance(problem, Problem)
            else problem.initial()
        ]
    )
    extra = [] if warm is None else [warm]
    index = getattr(problem, "design_index", {}).get("mast_x_fraction")
    if index is not None:
        for fraction in (0.25, 0.5, 0.75):
            point = np.array(initial[0], dtype=float, copy=True)
            if point.shape != problem.lo.shape:
                raise ValueError("Invalid design seed size")
            point[index] = fraction
            extra.append(point)
    distinct = []
    for seed in initial + extra:
        point = np.asarray(seed, dtype=float)
        if (
            point.shape != problem.lo.shape
            or not np.isfinite(point).all()
            or np.any((point < 0) | (point > 1))
        ):
            raise ValueError("Expected finite normalized seeds in [0,1]")
        if not any(np.array_equal(point, z) for z in distinct):
            distinct.append(point.copy())
    return distinct


def solve(
    caps,
    seeds,
    budget=60,
    problem_factory=Problem,
    *,
    allocation_study=False,
    checkpoint_path=None,
):
    """Solve candidate designs under overall-length caps and return a Pareto frontier.

    Reuse seeds between caps without introducing a preference score. Results compare
    coarse mass and conditional passage time, not qualified mission performance."""
    if budget < 1 or not len(caps) or any(not math.isfinite(k) or k <= 0 for k in caps):
        raise ValueError("Positive iteration budget and finite length caps required")
    require_installation(allocation_study=allocation_study)
    rows = []
    warm_seed = None
    for cap in sorted(set(caps), reverse=True):
        problem = problem_factory(overall_length_limit_m=cap)
        if checkpoint_path is not None:
            problem.checkpoint_path = checkpoint_path
        problem.allocation_study = allocation_study
        problem.admit_search()
        starting_points = independent_starts(problem, seeds, warm_seed)
        for seed_index, seed in enumerate(starting_points):
            start = seed.copy()
            for objective in ("massKg", "conditionalPassageHours"):
                best = None

                def metrics(z):
                    r = problem.evaluate(z)
                    return {
                        "massKg": r["mass"]["totalMass"],
                        "conditionalPassageHours": float(r["westerlyRoute"][5]),
                    }

                def retain(z):
                    nonlocal best
                    if (
                        np.isfinite(z).all()
                        and "invalidGeometry" not in problem.evaluate(z)
                        and problem.feasible(z)
                    ):
                        value = metrics(z)[objective]
                        if math.isfinite(value) and (best is None or value < best[0]):
                            best = (value, np.array(z, copy=True))

                def objective_value(z):
                    if "invalidGeometry" in problem.evaluate(z):
                        return 1e12
                    return metrics(z)[objective]

                retain(start)
                initial_value = best[0] if best is not None else None
                constraints = [
                    {
                        "type": "eq",
                        "fun": lambda z: problem.evaluate(z)["eq"],
                        "jac": lambda z: problem.jacobians(z)[0],
                    },
                    {
                        "type": "ineq",
                        "fun": lambda z: problem.evaluate(z)["ineq"],
                        "jac": lambda z: problem.jacobians(z)[1],
                    },
                ]
                result = minimize(
                    objective_value,
                    start.copy(),
                    method="SLSQP",
                    jac=lambda z: problem.objective_gradient(z, objective),
                    bounds=[(0, 1)] * len(seed),
                    constraints=constraints,
                    callback=retain,
                    options={"maxiter": budget, "ftol": 1e-7},
                )
                retain(result.x)
                chosen = best[1] if best is not None else result.x
                moved = bool(np.max(np.abs(chosen - start)) > 1e-8)
                at_terminal = bool(np.array_equal(chosen, result.x))
                improved = bool(
                    best is not None
                    and (
                        initial_value is None
                        or best[0] < initial_value - 1e-8 * max(1, abs(initial_value))
                    )
                )
                evidence = dict(
                    unchangedStart=not moved,
                    retainedTerminal=at_terminal,
                    initialFeasibleObjective=initial_value,
                    improvedFromStart=improved,
                    retainedConverged=bool(
                        result.success and at_terminal and best is not None
                    ),
                    optimizedAlternative=bool(
                        result.success
                        and at_terminal
                        and moved
                        and improved
                        and best is not None
                    ),
                )
                previous = start
                if best is not None:
                    warm_seed = chosen.copy()
                    if not len(seeds):
                        start = warm_seed.copy()
                evaluated = problem.evaluate(chosen)
                if "invalidGeometry" in evaluated:
                    rows.append(
                        dict(
                            capM=cap,
                            seed=seed_index,
                            objective=objective,
                            feasible=False,
                            installationAssessment=problem.installation_assessment(
                                False
                            ),
                            solverConverged=bool(result.success),
                            message=str(result.message),
                            invalidGeometry=evaluated["invalidGeometry"],
                            z=chosen.tolist(),
                            initialZ=previous.tolist(),
                            iterations=int(result.nit),
                            **evidence,
                        )
                    )
                    continue
                rows.append(
                    dict(
                        capM=cap,
                        seed=seed_index,
                        objective=objective,
                        feasible=problem.feasible(chosen),
                        installationAssessment=problem.installation_assessment(
                            problem.feasible(chosen)
                        ),
                        solverConverged=bool(result.success),
                        message=str(result.message),
                        iterations=int(result.nit),
                        z=chosen.tolist(),
                        initialZ=previous.tolist(),
                        **evidence,
                        selection="best feasible accepted iterate"
                        if best is not None
                        else "terminal infeasible iterate",
                        resolution=problem.resolution,
                        design=dict(
                            zip(
                                problem.model.c["designNames"],
                                evaluated["design"].tolist(),
                            )
                        ),
                        overallLengthM=evaluated["envelope"]["sweptLengthM"],
                        maxEquilibriumResidual=float(np.max(np.abs(evaluated["eq"]))),
                        minimumMargin=float(np.min(evaluated["ineq"])),
                        **metrics(chosen),
                    )
                )
    objectives = ("overallLengthM", "massKg", "conditionalPassageHours")
    allocation_frontier = nondominated(rows, objectives)
    optimized = [r for r in rows if r.get("optimizedAlternative")]
    frontier = nondominated(
        [
            row
            for row in rows
            if row["installationAssessment"]["installationScreenPassed"]
        ],
        objectives,
    )
    return dict(
        candidates=rows,
        frontier=frontier,
        allocationFrontier=allocation_frontier,
        improvedAllocationFrontier=nondominated(optimized, objectives),
        improvedInstalledFrontier=nondominated(
            [
                r
                for r in optimized
                if r["installationAssessment"]["installationScreenPassed"]
            ],
            objectives,
        ),
        termination={
            "runs": len(rows),
            "unchanged": sum(r.get("unchangedStart", False) for r in rows),
            "improvedConverged": len(optimized),
        },
        allocationStudy=allocation_study,
        qualified=False,
        scope="Local monohull concept alternatives; conditional steady passage, no calibrated mission probability. Cost and construction effort require BOM/process estimates. Hull length and all other design parameters remain free under the swept overall-length cap.",
    )


def main():
    """Run the capped-design search and write alternatives with source provenance."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--caps", type=float, nargs="+", default=[0.8, 1.0, 1.2])
    parser.add_argument("--budget", type=int, default=60)
    parser.add_argument(
        "--seed", type=Path, help="Current-contract normalized vectors as a JSON list"
    )
    parser.add_argument(
        "--output", type=Path, default=ROOT / "build/analysis/design-frontier.json"
    )
    parser.add_argument(
        "--allocation-study",
        action="store_true",
        help="Keep conditional alternatives separate from installation-screened alternatives",
    )
    args = parser.parse_args()
    if args.budget < 1:
        parser.error("Positive solve budget required")
    seeds = (
        [np.asarray(z, dtype=float) for z in json.loads(args.seed.read_text())]
        if args.seed
        else []
    )
    paths = subprocess.check_output(
        ["git", "ls-files", "tools/boat_analysis"], cwd=ROOT, text=True
    ).splitlines()
    paths = [p for p in paths if p.endswith(".py")] + [
        "uv.lock",
        "build/analysis/wing-polar-grid.json",
        "build/analysis/wing-geometry.json",
    ]
    if not args.seed:
        paths.append(input_path("coupled-fixed-design.json", purpose="initial_guess"))
    hashes = source_hashes(paths)
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = solve(
        args.caps,
        seeds,
        args.budget,
        allocation_study=args.allocation_study,
        checkpoint_path=args.output.with_suffix(".progress.json"),
    )
    report["sourceHashes"] = hashes
    report["sourceRevision"] = revision
    report["runtime"] = {
        "opensysml": report["candidates"][0]["installationAssessment"][
            "runtimeRevision"
        ],
        "python": platform.python_version(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
    }
    report["suppliedSeeds"] = [z.tolist() for z in seeds]
    report["initialization"] = (
        "Supplied normalized vectors plus independent mast starts"
        if seeds
        else "IC-01 design projected into the reference bounds and hull length cap, archived operating guesses, independent mast starts"
    )
    report["suppliedSeedSource"] = (
        dict(
            path=str(args.seed.resolve()),
            sha256=digest(args.seed),
            role="Numerical initial guesses only; reevaluated by the current model",
        )
        if args.seed
        else None
    )
    report["capsM"] = args.caps
    report["solverBudget"] = args.budget
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"{len(report['improvedInstalledFrontier'])} improved, converged fixed-equipment-screened alternatives from {len(report['candidates'])} solves. "
        f"{len(report['allocationFrontier'])} conditional frontier points including retained feasible seeds. No vessel qualification."
    )


if __name__ == "__main__":
    main()
