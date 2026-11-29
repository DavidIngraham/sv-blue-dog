"""Bounded local search for a model-defined no-powered-recovery counterfactual.

Reuse the ordinary native physics and coarse coupled search constraints. The
review model owns equipment and reserve changes; Python only chooses optimizer
steps. This is not a refined replay, a global minimum or a requirements waiver.
"""

import argparse
from functools import partial
import json
from time import monotonic

import numpy as np
from scipy.optimize import least_squares, minimize

from tools.boat_analysis.evidence.records import digest, source_hashes
from tools.boat_analysis.generated import concept, operation
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    analysis_values,
    source_files,
    load_model,
)
from tools.boat_analysis.optimization.search import Problem
from tools.boat_analysis.optimization.installation import require_installation


def serial(value):
    """Serialize native numerical boundary arrays and reject other opaque objects."""
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(type(value).__name__)


def main():
    """Profile or search, retaining failure diagnostics and exact input provenance."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--objective", choices=("length", "mass"), default="length")
    parser.add_argument("--profile", action="store_true")
    parser.add_argument("--seconds", type=float, default=240)
    parser.add_argument("--iterations", type=int, default=8)
    parser.add_argument("--warm-start")
    parser.add_argument("--repair-only", action="store_true")
    parser.add_argument("--recover-checkpoint", action="store_true")
    parser.add_argument(
        "--allocation-study",
        action="store_true",
        help="Allow conditional sizing with open NR-01 equipment",
    )
    args = parser.parse_args()
    require_installation("NR01", allocation_study=args.allocation_study)
    out = ROOT / "build/analysis/no-powered-recovery"
    out.mkdir(parents=True, exist_ok=True)
    files = (*source_files(), ROOT / "reviews/no-powered-recovery/study.sysml")
    inputs = analysis_values("BlueDogReviewNoPoweredRecovery::Inputs", models=files)
    p = Problem(resolution=6, route_profile="challenge")
    p.hi[: p.design_count] = inputs["designUpper"]
    p.span = p.hi - p.lo
    p.model.parameters = np.array(inputs["parameters"])
    p.installation_context = "NR01"
    p.allocation_study = args.allocation_study
    p.admit_search()
    p.model.operation = partial(operation, environment=inputs["environment"])
    p.concept = partial(concept, environment=inputs["environment"])
    p.checkpoint_path = out / "checkpoint.json"
    seed_path = ROOT / "evidence/runs/2026-11-29-avoidance-budget/battery1450.json"
    seed = json.loads(seed_path.read_text(encoding="utf-8"))
    design_seed = inputs["initialDesign"]
    state_seed = [row["state"][3:] for row in seed["replay"]["cases"]]
    if args.warm_start:
        seed_path = ROOT / args.warm_start
        warm = json.loads(seed_path.read_text(encoding="utf-8"))
        design_seed = warm["result"]["design"]
        state_seed = warm["result"]["states"]
    states = []
    for row, (_, _, tack) in zip(state_seed, p.env, strict=True):
        state = np.asarray(row).copy()
        state[1:] *= tack
        states.extend(state)
    z0 = np.clip((np.r_[design_seed, states] - p.lo) / p.span, 0, 1)
    if args.recover_checkpoint:
        seed_path = p.checkpoint_path
        checkpoint = json.loads(seed_path.read_text(encoding="utf-8"))
        z0 = np.array(checkpoint["bestFeasibleZ"] or checkpoint["bestZ"])
    started = monotonic()
    first = p.evaluate(z0)
    initial_seconds = monotonic() - started
    print(
        json.dumps(
            dict(
                initialSeconds=initial_seconds,
                mass=first["mass"]["totalMass"],
                residual=float(abs(first["eq"]).max()),
                margin=float(first["ineq"].min()),
            )
        ),
        flush=True,
    )
    status = "checkpoint reevaluation" if args.recover_checkpoint else "profile only"
    z = z0
    if not args.profile and not args.recover_checkpoint:
        bounds = [(0, 1)] * len(z)
        bounds[p.design_index["panel_m2"]] = (0, 0)
        raw_evaluate = p.evaluate

        def evaluate(value):
            if monotonic() - started > args.seconds:
                raise TimeoutError("Bounded search elapsed-time limit")
            return raw_evaluate(value)

        p.evaluate = evaluate

        def objective(value):
            return (
                p.lo[p.length_index] + value[p.length_index] * p.span[p.length_index]
                if args.objective == "length"
                else evaluate(value)["mass"]["totalMass"]
            )

        try:
            active = np.array(
                [i for i in range(len(z0)) if i != p.design_index["panel_m2"]]
            )

            def expand(value):
                result = z0.copy()
                result[active] = value
                return result

            def stop_feasible(intermediate_result):
                if p.feasible(expand(intermediate_result.x)):
                    raise StopIteration

            phase = least_squares(
                lambda value: p.residual(expand(value)),
                z0[active],
                jac=lambda value: p.residual_jacobian(expand(value))[:, active],
                bounds=(0, 1),
                max_nfev=args.iterations,
                callback=stop_feasible,
                ftol=1e-8,
                xtol=1e-8,
                gtol=1e-8,
            )
            z = expand(phase.x)
            status = str(phase.message)
            gradient = np.zeros(len(z))
            gradient[p.length_index] = p.span[p.length_index]
            if not args.repair_only and p.feasible(z):
                result = minimize(
                    objective,
                    z,
                    jac=(lambda value: gradient.copy())
                    if args.objective == "length"
                    else None,
                    method="SLSQP",
                    bounds=bounds,
                    constraints=[
                        {
                            "type": "eq",
                            "fun": lambda value: evaluate(value)["eq"],
                            "jac": lambda value: p.jacobians(value)[0],
                        },
                        {
                            "type": "ineq",
                            "fun": lambda value: evaluate(value)["ineq"],
                            "jac": lambda value: p.jacobians(value)[1],
                        },
                    ],
                    options={"maxiter": args.iterations, "ftol": 1e-6, "eps": 1e-5},
                )
                z, status = result.x, str(result.message)
        except TimeoutError as error:
            status = str(error)
            z = p.best_feasible[1] if p.best_feasible else p.best[1]
        finally:
            p.evaluate = raw_evaluate
        if p.best_feasible is not None:
            z = p.best_feasible[1]
    actual = p.evaluate(z)
    report = dict(
        status=status,
        objective=args.objective,
        elapsedSeconds=monotonic() - started,
        inputs=inputs,
        result=actual,
        coarseFeasible=p.feasible(z),
        installationAssessment=p.installation_assessment(p.feasible(z)),
        worstMargins=sorted(
            zip(p.constraint_names, actual["ineq"]), key=lambda row: row[1]
        )[:12],
        runtimeRevision=REVISION,
        modelHash=load_model(files).hash,
        initialGuessSource=dict(
            path=str(seed_path.relative_to(ROOT)), sha256LfNormalized=digest(seed_path)
        ),
        sourceHashes=source_hashes(
            [
                "reviews/no-powered-recovery/study.sysml",
                "reviews/no-powered-recovery/run.py",
                "tools/boat_analysis/optimization/search.py",
                "tools/boat_analysis/model/vessel.py",
            ]
        ),
        scope="Coarse local search only; archived operating states are initial guesses, not performance evidence",
        physicalQualification=False,
    )
    name = (
        "recovered.json"
        if args.recover_checkpoint
        else "profile.json"
        if args.profile
        else "search.json"
    )
    (out / name).write_text(
        json.dumps(report, default=serial, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            dict(
                status=status,
                coarseFeasible=report["coarseFeasible"],
                design=dict(zip(inputs["designNames"], actual["design"], strict=True)),
                massKg=actual["mass"]["totalMass"],
                worst=report["worstMargins"][:4],
            ),
            default=serial,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
