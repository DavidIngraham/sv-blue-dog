"""Numerical encounter geometry for model-owned traffic scenarios.

SysML owns track coordinates, footprints, time intervals and expected outcomes.
This boundary returns the existing continuous geometry algorithm's observations;
it contains no regression verdicts or acceptance values.
"""

import json
import sys

import numpy as np

from .native_tool import protocol_value, scenario_values, traffic_from_columns
from ..model.external_tools import verified_snapshot


def encounter_observations(values):
    """Evaluate every time/actor/endpoint combination, in that flattened order.

    Coordinates and dimensions are metres; all times are seconds. Start times
    are independent observations of the same motion segment, not an integration
    history. Input columns are copied before geometry construction consumes them.
    Malformed coordinate or dimension arrays and absent actors fail explicitly.
    """
    values = dict(values)
    actors = traffic_from_columns(values)
    previous, endpoints = values["previousM"], values["endpointsXY"]
    if (
        len(previous) != 2
        or not endpoints
        or len(endpoints) % 2
        or len(values["dimensionsM"]) != 3
        or not values["startSeconds"]
        or not actors
    ):
        raise ValueError(
            "Encounter requires complete coordinates, dimensions, times and actors"
        )
    if values["intervalSeconds"] <= 0 or values["forecastSeconds"] <= 0:
        raise ValueError("Encounter time intervals must be positive")
    previous = np.asarray(previous, dtype=float)
    endpoints = np.asarray(endpoints, dtype=float).reshape(-1, 2)
    observations = {"collision": [], "safe": [], "forecastPenalty": []}
    for seconds in values["startSeconds"]:
        for actor in actors:
            safe, penalty = actor.assess(
                previous,
                endpoints,
                seconds,
                values["intervalSeconds"],
                values["forecastSeconds"],
                values["dimensionsM"],
            )
            observations["safe"].extend(safe.tolist())
            observations["forecastPenalty"].extend(penalty.tolist())
            observations["collision"].extend(
                bool(
                    actor.collides(
                        previous,
                        point,
                        seconds,
                        values["intervalSeconds"],
                        values["dimensionsM"],
                    )
                )
                for point in endpoints
            )
    return observations


def run_encounter(identity, snapshot, expected_model_hash):
    """Return unjudged geometry observations tied to the exact prepared caller model."""
    model = verified_snapshot(snapshot, expected_model_hash)
    outputs = encounter_observations(scenario_values(model, identity))
    verified_snapshot(snapshot, expected_model_hash)
    return dict(executedModelHash=model.hash, **outputs)


def main():
    """Read one stock ToolExecution request and return observations or a tool error."""
    try:
        request = json.load(sys.stdin)
        entries = request.get("inputs", {})
        if (
            request.get("toolName") != "BlueDogTrafficGeometry"
            or request.get("uri") != "bluedog://traffic/encounter"
            or set(entries) != {"scenario", "snapshot", "expectedModelHash"}
        ):
            raise ValueError("Unsupported native traffic geometry request")
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in entries.values()
        ):
            raise ValueError(
                "Traffic scenario and snapshot identities must be unitless strings"
            )
        outputs = run_encounter(
            entries["scenario"]["value"],
            entries["snapshot"]["value"],
            entries["expectedModelHash"]["value"],
        )
        text = json.dumps(
            {
                "outputs": {
                    name: protocol_value(value) for name, value in outputs.items()
                }
            },
            allow_nan=False,
        )
    except Exception as error:
        text = json.dumps({"error": f"{type(error).__name__}: {error}"})
    sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
