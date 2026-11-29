"""Replay IC-01 geometry against its revised shared-computer power allocation.

This review holds the hull, rig and appendages fixed. An optional battery capacity
is an explicit numerical design trial, not an edit to the maintained candidate.
The ordinary coupled solver owns equilibrium, energy, fit and static screening.
Archived operating states supply initial guesses only; every state is re-solved.
Outputs preserve the exact design, parameters, runtime and input fingerprints.
"""

import argparse
from copy import deepcopy
import json
from time import perf_counter

import numpy as np

from tools.boat_analysis.evidence.records import (
    digest,
    input_record,
    run_record,
    source_hashes,
    validate,
)
from tools.boat_analysis.mission.integrated_sizing import named_configuration
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, load_model, numerical_value
from tools.boat_analysis.model.vessel import CoupledModel
from tools.boat_analysis.optimization.replay import verify


def numerical_json(value):
    """Serialize NumPy numerical scalars and arrays; reject unrelated objects."""
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    raise TypeError(f"Unsupported receipt value: {type(value).__name__}")


def main():
    """Write one fresh fixed-hull replay; report failures without suppressing them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--before", action="store_true")
    parser.add_argument("--battery-wh", type=float)
    parser.add_argument(
        "--warm-start", help="Review receipt supplying operating guesses only"
    )
    parser.add_argument("--budget", type=int, default=8)
    args = parser.parse_args()
    started = perf_counter()
    current, design = named_configuration()
    prior_path = ROOT / "evidence/runs/2026-11-29-avoidance-budget/before.json"
    if args.before:
        current = json.loads(prior_path.read_text())["allocation"]
        design = dict(zip(current["designNames"], current["designValues"], strict=True))
    if args.battery_wh is not None:
        if args.battery_wh <= 0:
            raise ValueError("Battery trial must have positive nameplate Wh")
        design["battery_Wh"] = args.battery_wh
    archived_dir = ROOT / "evidence/runs/2026-10-15-integrated-candidate"
    seed = run_record(archived_dir, "integrated-sizing.json")
    seed_path = archived_dir / "integrated-sizing.json"
    if args.warm_start:
        seed_path = ROOT / args.warm_start
        seed = json.loads(seed_path.read_text())
    initial = [row["state"][3:] for row in seed["replay"]["cases"]]
    scenarios = deepcopy(input_record("coupled-uncertainty-inputs.json"))
    model = CoupledModel()
    for name, value in zip(
        current["parameterNames"], current["parameterValues"], strict=True
    ):
        scenarios["values"]["nominal"][model.c["parameterNames"].index(name)] = value
    hashes = source_hashes(
        [
            "reviews/avoidance-budget/run.py",
            "tools/boat_analysis/optimization/replay.py",
            "tools/boat_analysis/optimization/operating.py",
            "tools/boat_analysis/model/vessel.py",
            "build/analysis/coupled-uncertainty-inputs.json",
            "build/analysis/wing-polar-grid.json",
            "build/analysis/wing-geometry.json",
            str(prior_path.relative_to(ROOT)),
        ]
    )
    replay = verify(
        "nominal", design, initial, scenarios, args.budget, "challenge", workers=4
    )
    model.parameters = np.asarray(scenarios["values"]["nominal"])
    physical = [design[name] for name in model.c["designNames"]]
    _, mass, geometry, _ = model.configuration(physical, 0, resolution=16)
    native = load_model()
    accounting = native.run_analysis("BlueDogConfigurationAvoidanceBudget::Budget")
    record = {
        "label": args.label,
        "configuration": "IC-01 prior allocation"
        if args.before
        else "IC-01 revised avoidance allocation",
        "batteryTrial": args.battery_wh is not None,
        "operatingSolveBudgetPerPhase": args.budget,
        "runtimeRevision": REVISION,
        "modelHash": native.hash,
        "design": design,
        "allocation": current,
        "currentBudgetAnalysis": numerical_value(accounting.outputs),
        "currentBudgetAccountingSatisfied": accounting.satisfied,
        "mass": mass,
        "geometry": geometry,
        "replay": replay,
        "initialStateSource": {
            "path": str(seed_path.relative_to(ROOT)),
            "sha256": digest(seed_path),
            "scope": "Initial operating guesses only, freshly solved",
        },
        "sourceHashes": hashes,
        "elapsedSeconds": perf_counter() - started,
        "physicalQualification": False,
    }
    validate(hashes)
    output = ROOT / "build/analysis/avoidance-budget" / (args.label + ".json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(record, indent=2, allow_nan=False, default=numerical_json) + "\n"
    )
    print(
        json.dumps(
            {
                "output": str(output),
                "elapsedSeconds": record["elapsedSeconds"],
                "massKg": mass["totalMass"],
                "batteryWh": design["battery_Wh"],
                "pass": replay["profileSampledStaticScreensPass"],
                "concept": replay["concept"],
                "route": replay["westerlyRoute"],
                "negativeStructureMargins": {
                    k: v for k, v in replay["structure"].items() if v < 0
                },
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
