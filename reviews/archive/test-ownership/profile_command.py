"""Compare clock API cost using an explicitly retained pre-migration source.

Run after model preparation. The old module is imported only from the supplied
review snapshot; neither production nor tests depend on its copied logic. Results
record source/runtime identity and distinguish cold model load from warm loops.
This microbenchmark measures Python/RPC overhead, not a physical command deadline.
"""

import argparse
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from tools.boat_analysis.mission.command import CommandClock
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, load_model, numerical_value


def main():
    """Measure identical API call sequences and retain a JSON timing receipt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--iterations", type=int, default=100)
    parser.add_argument(
        "--mission-scenario",
        help="Native mission Inputs identity for an optional end-to-end comparison",
    )
    args = parser.parse_args()
    if args.iterations <= 0:
        parser.error("iterations must be positive")
    spec = importlib.util.spec_from_file_location("before_clock", args.before)
    before = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(before)
    started = perf_counter()
    model = load_model()
    cold_seconds = perf_counter() - started
    base = "BlueDogRegressionCommandFixtures::baseline."
    latency = numerical_value(model.eval(base + "latencySeconds"))
    maneuver = numerical_value(model.eval(base + "maneuverSeconds"))
    heading = numerical_value(model.eval(base + "requestedHeadingDeg"))
    timings = {}
    observations = {}
    for label, constructor in (
        ("before", before.CommandClock),
        ("native", CommandClock),
    ):
        clock = constructor(latency, maneuver)
        clock.busy(0)  # Warm native parameter shapes and the first action execution.
        started = perf_counter()
        observed = []
        for index in range(args.iterations):
            seconds = index * (latency + maneuver + 1)
            clock.select(seconds, heading, True)
            observed.append(clock.next_boundary(seconds))
            observed.append(clock.advance(seconds + latency))
            observed.append(clock.busy(seconds + latency))
            observed.append(clock.drifting(seconds + latency))
            observed.append(clock.next_boundary(seconds + latency))
            observed.append(clock.busy(seconds + latency + maneuver))
        timings[label] = perf_counter() - started
        observations[label] = observed
    if observations["before"] != observations["native"]:
        raise AssertionError("Identical API schedule produced different observations")
    receipt = dict(
        runtimeRevision=REVISION,
        modelHash=model.hash,
        oldSourceSha256=hashlib.sha256(args.before.read_bytes()).hexdigest(),
        newSourceSha256=hashlib.sha256(
            (ROOT / "tools/boat_analysis/mission/command.py").read_bytes()
        ).hexdigest(),
        iterations=args.iterations,
        callsPerIteration=7,
        coldModelLoadSeconds=cold_seconds,
        warmLoopSeconds=timings,
        addedSecondsPerIteration=(timings["native"] - timings["before"])
        / args.iterations,
        equalObservations=True,
        scope="Synthetic repeated-command API microbenchmark; not a full mission or physical timing measurement.",
    )
    if args.mission_scenario:
        from tools.boat_analysis.mission.engine import simulate
        from tools.boat_analysis.mission.native_tool import configured_scene

        results, durations = {}, {"before": [], "native": []}
        # Warm numerical providers outside the timed pair; alternate order to
        # expose run-to-run noise rather than attributing all variation to RPC.
        scene = configured_scene(model, args.mission_scenario)
        simulate(*scene.arguments, **scene.keywords)
        for label, constructor in (
            ("before", before.CommandClock),
            ("native", CommandClock),
            ("native", CommandClock),
            ("before", before.CommandClock),
        ):
            scene = configured_scene(model, args.mission_scenario)
            with patch("tools.boat_analysis.mission.command.CommandClock", constructor):
                started = perf_counter()
                result = simulate(*scene.arguments, **scene.keywords)
                durations[label].append(perf_counter() - started)
            encoded = json.loads(json.dumps(asdict(result), allow_nan=False))
            if results and encoded != next(iter(results.values())):
                raise AssertionError(
                    "Whole-mission result differs across clock implementations"
                )
            results[label] = encoded
        receipt["mission"] = dict(
            scenario=args.mission_scenario,
            durationsSeconds=durations,
            equalResults=True,
        )
        receipt["scope"] += (
            " Includes one native-configured mission with alternating timed implementations; no general throughput claim."
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
