"""Transport model-owned synthetic measurement cohorts through CSV ingestion.

The model owns records and objectives. This boundary writes temporary instrument
files, calls production ingestion, and returns raw observations through stock
ToolExecution. It never interprets acceptance. Time columns are seconds, voltage
volts and current amperes; decision times contain detected frames only, in order.
"""

import csv
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from tools.boat_analysis.mission.measurements import ingest
from tools.boat_analysis.mission.native_tool import protocol_value, scenario_values
from tools.boat_analysis.model.external_tools import verified_snapshot


def write_records(values, directory):
    """Write aligned native columns, preserving missing decisions as blank cells.

    Return the power CSV, observation CSV and metadata JSON paths. Reject shape
    mismatches and non-Boolean flags before writing any file. Existing names in
    the supplied scratch directory are overwritten; callers own its lifetime.
    """
    power = list(
        zip(values["powerSeconds"], values["voltageV"], values["currentA"], strict=True)
    )
    observations = list(
        zip(
            values["frameSeconds"],
            values["targetPresent"],
            values["detected"],
            strict=True,
        )
    )
    if any(type(flag) is not bool for row in observations for flag in row[1:]):
        raise ValueError("Observation flags must be native Booleans")
    decisions = iter(values["decisionSeconds"])
    rows = []
    for frame, present, detected in observations:
        if detected:
            try:
                decision = next(decisions)
            except StopIteration as error:
                raise ValueError(
                    "Detected frames require aligned decision times"
                ) from error
        else:
            decision = ""
        rows.append((frame, decision, int(present), int(detected)))
    if list(decisions):
        raise ValueError("Unexpected decision times without detected frames")
    directory = Path(directory)
    paths = [
        directory / name for name in ("power.csv", "observations.csv", "metadata.json")
    ]
    for path, header, data in (
        (paths[0], ("seconds", "voltage_v", "current_a"), power),
        (
            paths[1],
            ("frame_seconds", "decision_seconds", "target_present", "detected"),
            rows,
        ),
    ):
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(data)
    metadata = {
        key.removeprefix("meta_"): value
        for key, value in values.items()
        if key.startswith("meta_")
    }
    paths[2].write_text(json.dumps(metadata, allow_nan=False), encoding="utf-8")
    return tuple(paths)


def run_measurements(identity, snapshot, expected_model_hash):
    """Bind exact caller sources before and after ingestion; preserve errors."""
    model = verified_snapshot(snapshot, expected_model_hash)
    values = scenario_values(model, identity)
    with TemporaryDirectory(prefix="bluedog-measurements-") as directory:
        result = ingest(*write_records(values, directory), model=model)
    verified_snapshot(snapshot, expected_model_hash)
    result.pop("sourceFiles")
    result.pop("modelHash")
    result.pop("runtimeRevision")
    result["evidenceType"] = result.pop("metadata")["evidenceType"]
    result.pop("screenConfiguration")
    result.pop("resizingStatus")
    for key in ("maximumObservedLatencyS", "latencyP95S"):
        result[key] = [] if result[key] is None else [result[key]]
    return dict(executedModelHash=model.hash, **result)


def main():
    """Handle one native object-protocol request; failures have no result columns."""
    try:
        request = json.load(sys.stdin)
        entries = request.get("inputs", {})
        if (
            request.get("toolName") != "BlueDogMeasurements"
            or request.get("uri") != "bluedog://measurements/ingest"
            or set(entries) != {"scenario", "snapshot", "expectedModelHash"}
        ):
            raise ValueError("Unsupported native measurement request")
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in entries.values()
        ):
            raise ValueError(
                "Scenario and snapshot identities must be unitless strings"
            )
        result = run_measurements(
            entries["scenario"]["value"],
            entries["snapshot"]["value"],
            entries["expectedModelHash"]["value"],
        )
        text = json.dumps(
            {
                "outputs": {
                    name: protocol_value(value) for name, value in result.items()
                }
            },
            allow_nan=False,
        )
    except Exception as error:
        text = json.dumps({"error": f"{type(error).__name__}: {error}"})
    sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
