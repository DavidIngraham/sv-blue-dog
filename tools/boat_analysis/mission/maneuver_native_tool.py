"""Integrate native maneuver histories and evaluate authored contact geometry.

SysML executes every maneuver step and owns the scenario, actor placement and
objectives. This stock ToolExecution provider applies midpoint quadrature and the
existing continuous traffic-contact algorithm, returning unjudged observations.
No heading, retention, completion, scheduling or acceptance policy is implemented
here. All positions/dimensions are metres, angles degrees and times seconds.
"""

import json
import math
import sys

import numpy as np
from shapely.geometry import LineString

from .native_tool import protocol_value, scenario_values
from .traffic import Traffic
from ..model.external_tools import verified_snapshot


def trajectory_observations(values):
    """Integrate aligned post-step native histories with a constant authored current.

    positionX/Y include the initial position, so position index one precedes step
    one. Water velocities contain one midpoint value per step. A requested contact
    translates an authored actor track from contactAnchorIndex and evaluates the
    segment beginning at contactSegmentIndex; both indices are one-based. Empty
    contactCollision means no contact query, not an observed absence of collision.
    The model's optional completionSeconds is returned without estimating a time.
    Malformed shapes, indices or nonfinite numeric inputs raise ValueError.
    """
    headings = values["headingHistory"]
    deltas = values["deltaHistory"]
    means = values["meanSpeedHistory"]
    count = len(headings)
    if not count or len(deltas) != count or len(means) != count:
        raise ValueError("Native maneuver histories must be nonempty and aligned")
    for name in ("turnRateHistory", "turningHistory"):
        if len(values[name]) != count:
            raise ValueError("Native maneuver histories must be aligned")
    initial = values["initialPositionM"]
    current = values["currentMps"]
    dt = values["intervalS"]
    if len(initial) != 2 or len(current) != 2 or dt <= 0:
        raise ValueError("Trajectory needs coordinate pairs and a positive interval")
    numbers = [
        *initial,
        *current,
        dt,
        values["initialNormalizedHeading"],
        *headings,
        *deltas,
        *means,
    ]
    if not all(math.isfinite(v) for v in numbers):
        raise ValueError("Trajectory coordinates and histories must be finite")
    before = [values["initialNormalizedHeading"], *headings[:-1]]
    position = np.asarray(initial, dtype=float)
    positions = [position.copy()]
    velocities = []
    for heading, delta, speed in zip(before, deltas, means, strict=True):
        midpoint = math.radians(heading + delta / 2)
        velocity = np.array([speed * math.cos(midpoint), speed * math.sin(midpoint)])
        position = position + (velocity + current) * dt
        velocities.append(velocity)
        positions.append(position.copy())
    outputs = {
        "positionX": [float(p[0]) for p in positions],
        "positionY": [float(p[1]) for p in positions],
        "waterVelocityX": [float(v[0]) for v in velocities],
        "waterVelocityY": [float(v[1]) for v in velocities],
        **{
            name: values[name]
            for name in ("headingHistory", "turnRateHistory", "turningHistory")
        },
        # Native [0..1] is scalar-or-null; the tool wire column is always a list.
        "completionSeconds": []
        if values["completionSeconds"] is None
        else [values["completionSeconds"]],
        "contactCollision": [],
    }
    if type(values["contactRequested"]) is not bool:
        raise ValueError("Contact request must be an explicit Boolean")
    if values["contactRequested"]:
        anchor = values["contactAnchorIndex"]
        segment = values["contactSegmentIndex"]
        if (
            type(anchor) is not int
            or type(segment) is not int
            or not 1 <= anchor <= len(positions)
            or not 1 <= segment < len(positions)
        ):
            raise ValueError(
                "Contact indices must identify an available position and segment"
            )
        relative = values["actorRelativeTrackXY"]
        dimensions = values["ownDimensionsM"]
        if len(relative) < 4 or len(relative) % 2 or len(dimensions) != 3:
            raise ValueError(
                "Contact geometry requires complete track pairs and three own dimensions"
            )
        contact_numbers = [
            *relative,
            *dimensions,
            *(
                values[name]
                for name in (
                    "actorStartSeconds",
                    "actorSpeedMps",
                    "actorLengthM",
                    "actorBeamM",
                    "actorClearanceM",
                    "actorStationarySeconds",
                    "contactStartSeconds",
                )
            ),
        ]
        if not all(math.isfinite(v) for v in contact_numbers):
            raise ValueError("Contact geometry and times must be finite")
        coordinates = (
            np.asarray(relative, dtype=float).reshape(-1, 2) + positions[anchor - 1]
        )
        actor = Traffic(
            values["actorName"],
            LineString(coordinates),
            values["actorStartSeconds"],
            values["actorSpeedMps"],
            values["actorLengthM"],
            values["actorBeamM"],
            values["actorClearanceM"],
            stationary_seconds=values["actorStationarySeconds"],
        )
        outputs["contactCollision"] = [
            bool(
                actor.collides(
                    positions[segment - 1],
                    positions[segment],
                    values["contactStartSeconds"],
                    dt,
                    dimensions,
                )
            )
        ]
    return outputs


def trajectory_values(model, identity):
    """Read a native configuration and execute its named native history analysis.

    The stock tool bridge accepts scalar inputs only, so the model identifies its
    configured history analysis by name. The native runtime owns every motion
    step and admission check; this adapter performs no maneuver iteration.
    """
    values = scenario_values(model, identity)
    history = scenario_values(model, values.pop("motionScenario"))
    if values.keys() & history.keys():
        raise ValueError("Motion observations cannot override configuration inputs")
    return dict(values, **history)


def run_trajectory(identity, snapshot, expected_model_hash):
    """Integrate the configured native history under the caller's exact snapshot."""
    model = verified_snapshot(snapshot, expected_model_hash)
    values = trajectory_values(model, identity)
    outputs = trajectory_observations(values)
    verified_snapshot(snapshot, expected_model_hash)
    return dict(executedModelHash=model.hash, **outputs)


def main():
    """Handle one stock object-protocol request; failures return no manufactured outputs."""
    try:
        request = json.load(sys.stdin)
        entries = request.get("inputs", {})
        if (
            request.get("toolName") != "BlueDogManeuverGeometry"
            or request.get("uri") != "bluedog://maneuver/trajectory"
            or set(entries) != {"scenario", "snapshot", "expectedModelHash"}
        ):
            raise ValueError("Unsupported native maneuver geometry request")
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in entries.values()
        ):
            raise ValueError(
                "Scenario and snapshot identities must be unitless strings"
            )
        result = run_trajectory(
            entries["scenario"]["value"],
            entries["snapshot"]["value"],
            entries["expectedModelHash"]["value"],
        )
        reply = {
            "outputs": {name: protocol_value(value) for name, value in result.items()}
        }
        text = json.dumps(reply, allow_nan=False)
    except Exception as error:
        text = json.dumps({"error": f"{type(error).__name__}: {error}"})
    sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
