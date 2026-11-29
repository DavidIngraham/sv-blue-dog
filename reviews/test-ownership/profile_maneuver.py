"""Compare native maneuver execution with an explicit pre-migration source snapshot.

This review-only benchmark imports the supplied historical adapter, never installs
it as a production fallback. The native scenario owns coefficients and motion
inputs. Timings separate a mutable API sequence from one native repeated action.
"""

import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from time import perf_counter

from tools.boat_analysis.mission.maneuver import ManeuverDynamics
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    action_outputs,
    analysis_outputs,
    load_model,
    numerical_value,
    scalar_outputs,
)


def main():
    """Write timing and final-state parity with exact model and adapter identities."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=10)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("repeats must be positive")
    spec = importlib.util.spec_from_file_location("before_maneuver", args.before)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    model = load_model()
    action = "BlueDogAnalysisManeuverSequence::Trace"
    case = "BlueDogRegressionManeuverSequences::unfinishedTurn::actual"
    inputs = scalar_outputs(
        model,
        action,
        {
            member.name: numerical_value(model.eval(member.id))
            for member in model.get(name=case).children()
            if member.metadata.get("direction") == "in"
        },
    )
    coefficients = {
        key: inputs[key]
        for key in analysis_outputs(model, "BlueDogAnalysisManeuverDynamics::Defaults")
    }
    durations = {label: [] for label in ("before", "nativeAdapter", "nativeSequence")}
    last = {}
    # Alternate implementations so one does not inherit all warm-up advantages.
    for repetition in range(args.repeats + 1):
        implementations = [
            ("before", old.ManeuverDynamics),
            ("nativeAdapter", ManeuverDynamics),
            ("nativeSequence", None),
        ]
        if repetition % 2:
            implementations.reverse()
        for label, constructor in implementations:
            started = perf_counter()
            if constructor is None:
                result = numerical_value(action_outputs(model, action, inputs=inputs))
                state = result["headingHistory"][-1], result["speedHistory"][-1]
            else:
                motion = constructor(
                    inputs["initialHeadingDeg"],
                    coefficients,
                    initial_speed=inputs["initialSpeedMps"],
                )
                for _ in range(inputs["steps"]):
                    motion.step(
                        inputs["targetDeg"] if inputs["targetPresent"] else None,
                        inputs["targetSpeedMps"],
                        inputs["intervalS"],
                        inputs["kind"],
                        inputs["rudderFraction"],
                    )
                state = motion.heading, motion.speed
            elapsed = perf_counter() - started
            if repetition:
                durations[label].append(elapsed)
            last[label] = state
    reference = last["before"]
    for label, state in last.items():
        if not all(
            math.isclose(a, b, abs_tol=1e-12, rel_tol=1e-12)
            for a, b in zip(state, reference, strict=True)
        ):
            raise AssertionError((label, state, reference))
    receipt = {
        "runtimeRevision": REVISION,
        "modelHash": model.hash,
        "scenario": case,
        "stepsPerRun": inputs["steps"],
        "repeats": args.repeats,
        "oldSourceSha256": hashlib.sha256(args.before.read_bytes()).hexdigest(),
        "driverHashes": {
            path.relative_to(ROOT).as_posix(): hashlib.sha256(
                path.read_bytes()
            ).hexdigest()
            for path in (
                Path(__file__).resolve(),
                ROOT / "tools/boat_analysis/mission/maneuver.py",
            )
        },
        "warmDurationsSeconds": durations,
        "finalStateAbsoluteAndRelativeTolerance": 1e-12,
        "equalFinalStatesWithinTolerance": True,
        "scope": "Synthetic component sequence including constructor/API transport; nativeSequence omits external velocity geometry. No physical timing or whole-mission throughput claim.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
