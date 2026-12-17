"""Record bounded native compiler probes and external invocation cost.

Run from the project root with the pinned Python environment. This review does
not assert engineering outcomes or prepare/mutate the production model. JSON
receipts and cProfile data go under build/analysis/native-execution-closure.
"""

import argparse
import cProfile
import json
import os
import pstats
from pathlib import Path
from queue import Queue, Empty
import subprocess
from threading import Thread
import time

from tools.boat_analysis.model.install import REVISION, binary_path


def compiler_probes(output):
    """Try native alternatives without changing the production compilation path."""
    from sysml_python.backends.opensysml import OpenSysML

    source = Path(__file__).with_name("compiler-defaults.sysml")
    observations = {}
    for kind in ("Original", "Inherited", "Invoked"):
        started = time.perf_counter()
        run = subprocess.run(
            [
                str(binary_path()),
                str(source),
                "-compile",
                f"CompilerDefaultProbe::{kind}",
                "-source",
                "-o",
                str(output / (kind + ".c")),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        observations[kind] = dict(
            exitCode=run.returncode,
            stdout=run.stdout,
            stderr=run.stderr,
            seconds=time.perf_counter() - started,
        )
    with OpenSysML(binary_path(), (source,)) as backend:
        feature = "CompilerDefaultProbe::Original::x"
        relations = backend.read(feature, "ownedRelationship")[
            "ownedRelationship"
        ].elements
        binding = next(item for item in relations if item.metaclass == "FeatureValue")
        for label, editor in (
            ("clearValue", backend.model.edit().set_value(feature, "")),
            ("deleteFeatureValue", backend.model.edit().delete(binding.id)),
        ):
            try:
                result = editor.apply()
                observations[label] = dict(content=result.content)
            except Exception as error:
                observations[label] = dict(error=f"{type(error).__name__}: {error}")
    return observations


def invocation_profile(output):
    """Measure one real external geometry call; separate setup and warm execution."""
    from tools.boat_analysis.model.external_tools import execution_arguments
    from tools.boat_analysis.model.runtime import load_model

    started = time.perf_counter()
    model = load_model()
    loaded = time.perf_counter()
    arguments = execution_arguments(model)
    bound = time.perf_counter()
    case = "BlueDogRegressionTrafficGeometry::fastCrossing"
    result = model.run_analysis(case, named_arguments=arguments)
    finished = time.perf_counter()
    from tools.boat_analysis.mission.geometry_native_tool import run_encounter

    profiler = cProfile.Profile()
    profiler.enable()
    direct = run_encounter(
        "BlueDogRegressionTrafficGeometry::fastCrossingInputs",
        arguments["executionSnapshot"],
        model.hash,
    )
    profiler.disable()
    profiler.dump_stats(str(output / "geometry-warm.prof"))
    return dict(
        modelHash=model.hash,
        case=case,
        loadSeconds=loaded - started,
        bindingSeconds=bound - loaded,
        externalInvocationSeconds=finished - bound,
        satisfied=result.satisfied,
        directExecutedModelHash=direct["executedModelHash"],
    )


def workload_profiles(output):
    """Separate native invocation and warm adapter costs on two expensive paths.

    Every direct call constructs fresh simulation inputs/state; navigation result
    memoization is cleared between trials while immutable model caches remain.
    Profiles retain
    inclusive Python call times, including native RPC waits; these are not
    measurements of the native server's CPU time.
    """
    from tools.boat_analysis.model.external_tools import execution_arguments
    from tools.boat_analysis.model.runtime import load_model
    from tools.boat_analysis.mission.navigation_native_tool import run_session
    from tools.boat_analysis.mission.navigation import _evaluate
    from tools.boat_analysis.mission.surface_native_tool import run_surface

    started = time.perf_counter()
    model = load_model()
    loaded = time.perf_counter()
    arguments = execution_arguments(model)
    bound = time.perf_counter()
    workloads = (
        (
            "navigation",
            "BlueDogRegressionNavigationObservations::futureTruthCannotChangePermission",
            run_session,
            "BlueDogRegressionNavigationObservationFixtures::straight",
        ),
        (
            "surface",
            "BlueDogRegressionSurfaceNumerics::stripRefinement",
            run_surface,
            "BlueDogRegressionSurfaceNumericsFixtures::fineShear",
        ),
    )
    observations = {}
    for label, case, invoke, fixture in workloads:
        start = time.perf_counter()
        result = model.run_analysis(case, named_arguments=arguments)
        native_seconds = time.perf_counter() - start
        trials = []
        for phase in ("first", "warm"):
            _evaluate.cache_clear()
            profiler = cProfile.Profile()
            start = time.perf_counter()
            direct = profiler.runcall(
                invoke, fixture, arguments["executionSnapshot"], model.hash
            )
            elapsed = time.perf_counter() - start
            profiler.dump_stats(str(output / f"{label}-{phase}.prof"))
            stats = pstats.Stats(profiler)
            top = sorted(
                stats.stats.items(), key=lambda item: item[1][3], reverse=True
            )[:25]
            trials.append(
                dict(
                    phase=phase,
                    seconds=elapsed,
                    executedModelHash=direct["executedModelHash"],
                    cumulativeCalls=[
                        dict(
                            file=key[0],
                            line=key[1],
                            function=key[2],
                            calls=value[1],
                            ownSeconds=value[2],
                            cumulativeSeconds=value[3],
                        )
                        for key, value in top
                    ],
                )
            )
        observations[label] = dict(
            case=case,
            fixture=fixture,
            externalCaseSeconds=native_seconds,
            satisfied=result.satisfied,
            directTrials=trials,
        )
    return dict(
        modelHash=model.hash,
        loadSeconds=loaded - started,
        bindingSeconds=bound - loaded,
        workloads=observations,
    )


def mcp_probe(output):
    """Exercise a fresh stock MCP with the actual project tool registry.

    Read one JSON-RPC response per queue item so Windows pipes have a bounded
    wait. This process belongs to the probe and is closed before returning.
    Inline parse inputs preserve exactly the Python snapshot's path/text bytes.
    """
    from tools.boat_analysis.model.external_tools import (
        execution_arguments,
        tool_environment,
    )
    from tools.boat_analysis.model.runtime import ROOT, load_model, model_snapshot

    model = load_model()
    arguments = execution_arguments(model)
    responses = Queue()
    with (output / "mcp.stderr.log").open("w", encoding="utf-8") as stderr:
        process = subprocess.Popen(
            [str(binary_path("sysml-mcp")), "-root", str(ROOT / "models")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=stderr,
            text=True,
            encoding="utf-8",
            env={**os.environ, **tool_environment()},
        )

        def read():
            for line in process.stdout:
                responses.put(line)
            responses.put(None)

        Thread(target=read, daemon=True).start()
        sequence = 0

        def call(method, params):
            nonlocal sequence
            sequence += 1
            process.stdin.write(
                json.dumps(
                    dict(jsonrpc="2.0", id=sequence, method=method, params=params)
                )
                + "\n"
            )
            process.stdin.flush()
            deadline = time.monotonic() + 60
            while True:
                try:
                    line = responses.get(timeout=max(0, deadline - time.monotonic()))
                except Empty as error:
                    raise TimeoutError(method) from error
                if line is None:
                    raise RuntimeError(f"MCP closed during {method}")
                response = json.loads(line)
                if response.get("id") == sequence:
                    if "error" in response:
                        raise RuntimeError(response["error"])
                    return response["result"]

        def tool(name, **values):
            response = call("tools/call", dict(name=name, arguments=values))
            return response.get("structuredContent", response)

        try:
            initialized = call(
                "initialize",
                dict(
                    protocolVersion="2025-03-26",
                    capabilities={},
                    clientInfo=dict(name="BlueDogReview", version="1"),
                ),
            )
            process.stdin.write(
                json.dumps(dict(jsonrpc="2.0", method="notifications/initialized"))
                + "\n"
            )
            process.stdin.flush()
            engines = tool("list_engines")
            parsed = tool(
                "parse",
                sources=[
                    dict(path=name, text=content)
                    for name, content in model_snapshot(model)
                ],
            )
            if parsed.get("modelHash") != model.hash or parsed.get("diagnostics"):
                raise RuntimeError(f"MCP snapshot mismatch: {parsed.get('modelHash')}")
            result = tool(
                "run_analysis",
                modelHash=model.hash,
                symbolId="BlueDogRegressionTrafficGeometry::fastCrossing",
                namedArguments={
                    key: dict(stringValue=value) for key, value in arguments.items()
                },
            )
            return dict(
                server=initialized["serverInfo"],
                modelHash=model.hash,
                engines=engines,
                analysis=result,
            )
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=5)


def main():
    """Run one bounded probe and retain its observed result with runtime identity."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("compiler", "invocation", "workloads", "mcp"))
    args = parser.parse_args()
    output = Path("build/analysis/native-execution-closure")
    output.mkdir(parents=True, exist_ok=True)
    report = dict(runtimeRevision=REVISION)
    report[args.mode] = {
        "compiler": compiler_probes,
        "invocation": invocation_profile,
        "workloads": workload_profiles,
        "mcp": mcp_probe,
    }[args.mode](output)
    path = output / (args.mode + ".json")
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
