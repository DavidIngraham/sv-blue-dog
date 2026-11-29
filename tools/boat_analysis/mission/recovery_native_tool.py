"""External route planning and integration for model-owned recovery analyses.

Native scenarios own configuration, positions in metres, time in seconds, current
in metres per second, energy in watt-hours and acceptance objectives. This boundary
constructs geometry and returns numerical observations through stock ToolExecution.
Absent plans produce empty measurement sequences, never fabricated zero reserves.
"""

from bisect import bisect_right
import json
import sys

from shapely.geometry import box

from tools.boat_analysis.mission.native_tool import (
    protocol_value,
    scenario_values,
    traffic_from_columns,
)
from tools.boat_analysis.mission.recovery import (
    RecoveryCapability,
    RecoveryPlanner,
    RecoverySite,
    execute_drift,
    execute_recovery,
)
from tools.boat_analysis.model.external_tools import verified_snapshot


def configured_recovery(model, identity):
    """Construct a fresh planner from a named native recovery configuration.

    The configuration exports water bounds, assessed approaches, evidence
    references and the RecoveryCapability field order. One scalar site or
    aligned plural site columns are accepted. Five capability values explicitly
    omit inverted performance; seven supply both inverted values.
    """
    values = scenario_values(model, identity)
    return planner_from_values(values)


def planner_from_values(values):
    """Construct a fresh planner without dropping ordered alternatives or evidence.

    Plural sites use names, flattened x/y metre coordinates, access references
    and approach references. Scalar and plural forms may not be mixed. Shape
    errors raise ValueError before constructing route geometry.
    """
    plural = {"siteNames", "sitePositionsM", "accessReferences", "approachReferences"}
    scalar = {"siteName", "sitePositionM", "accessReference", "approachReference"}
    if values.keys() & plural:
        if not plural <= values.keys() or values.keys() & scalar:
            raise ValueError("Recovery site columns must be complete and unambiguous")
        names, xy = values["siteNames"], values["sitePositionsM"]
        if not names or len(xy) != 2 * len(names):
            raise ValueError("Recovery sites require aligned coordinate pairs")
        sites = [
            RecoverySite(name, pair, access, approach)
            for name, pair, access, approach in zip(
                names,
                zip(xy[::2], xy[1::2], strict=True),
                values["accessReferences"],
                values["approachReferences"],
                strict=True,
            )
        ]
    else:
        if len(values["sitePositionM"]) != 2:
            raise ValueError(
                "Recovery requires four water bounds and a two-coordinate approach"
            )
        sites = [
            RecoverySite(
                values["siteName"],
                tuple(values["sitePositionM"]),
                values["accessReference"],
                values["approachReference"],
            )
        ]
    if len(values["waterBoundsM"]) != 4:
        raise ValueError(
            "Recovery requires four water bounds and a two-coordinate approach"
        )
    if len(values["capability"]) not in (5, 7):
        raise ValueError("Recovery capability requires five or seven measurements")
    return RecoveryPlanner(
        box(*values["waterBoundsM"]),
        sites,
        RecoveryCapability(*values["capability"]),
    )


def current_schedule(values):
    """Adapt ordered change times and x/y velocities to a piecewise constant field.

    A value takes effect at its declared time. Calls before the first observation
    fail; no extrapolated initial current or spatial variation is invented.
    """
    times, xy = values["currentChangeSeconds"], values["currentVelocityXY"]
    if (
        not times
        or len(xy) != 2 * len(times)
        or any(b <= a for a, b in zip(times, times[1:]))
    ):
        raise ValueError(
            "Current schedule requires ordered times and complete velocity pairs"
        )

    def current_at(position, seconds):
        index = bisect_right(times, seconds) - 1
        if index < 0:
            raise ValueError("No current observation precedes the requested time")
        return xy[2 * index : 2 * index + 2]

    return current_at


def drift_observations(values):
    """Integrate native drift inputs and return unjudged consequence observations.

    Water bounds are xmin/ymin/xmax/ymax in metres; position and vessel dimensions
    are metres. Current samples use the shared ordered schedule. Energy is Wh,
    essential demand W, and start, step and horizon values seconds. No recovery
    capability is inferred. Invalid geometry/column shapes fail before integration.
    """
    if len(values["waterBoundsM"]) != 4 or len(values["dimensionsM"]) != 3:
        raise ValueError("Drift requires four water bounds and three vessel dimensions")
    result = execute_drift(
        box(*values["waterBoundsM"]),
        values["positionM"],
        values["startSeconds"],
        values["storedEnergyWh"],
        current_schedule(values),
        dt=values["stepSeconds"],
        horizon_seconds=values["horizonSeconds"],
        essential_w=values["essentialW"],
        traffic=traffic_from_columns(dict(values)),
        dimensions=values["dimensionsM"],
    )
    return dict(
        termination=result.termination,
        seconds=result.seconds,
        energyWh=result.energy_wh,
        positionM=result.position,
        collision=result.collision,
        clearanceViolated=result.clearance_violated,
        energyExhausted=result.energy_exhausted,
    )


def run_recovery(operation, identity, snapshot, expected_model_hash):
    """Return raw plan or integration observations using the verified caller snapshot."""
    model = verified_snapshot(snapshot, expected_model_hash)
    values = scenario_values(model, identity)
    if operation == "drift":
        outputs = drift_observations(values)
        verified_snapshot(snapshot, expected_model_hash)
        return dict(executedModelHash=model.hash, **outputs)
    planner = configured_recovery(model, values["recoveryConfiguration"])
    current_at = current_schedule(values)
    start, position = values["startSeconds"], values["positionM"]
    if len(position) != 2:
        raise ValueError("Recovery position requires two coordinates")
    outputs = {"executedModelHash": model.hash}
    if operation == "plan":
        result = planner.plan(
            position,
            current_at(position, start),
            values["capsized"],
            start_seconds=start,
            dimensions=values["dimensionsM"],
        )
        outputs.update(
            planExists=result is not None,
            seconds=[] if result is None else [result.seconds],
            reserveWh=[] if result is None else [result.reserve_wh],
        )
    elif operation == "integrate":
        from .perception_native_tool import configured_observations

        observation_identity = values["observationConfiguration"]
        observations = (
            configured_observations(model, observation_identity)
            if observation_identity
            else None
        )
        result = execute_recovery(
            planner,
            position,
            start,
            values["storedEnergyWh"],
            current_at,
            capsized=values["capsized"],
            dt=values["stepSeconds"],
            horizon_seconds=values["horizonSeconds"],
            dimensions=values["dimensionsM"],
            traffic=traffic_from_columns(values),
            observations=observations,
        )
        outputs.update(
            outcome=result.outcome,
            seconds=result.seconds,
            energyWh=result.energy_wh,
            positionM=result.position,
            collision=result.collision,
            clearanceViolated=result.clearance_violated,
            destination=[] if result.destination is None else [result.destination],
        )
    else:
        raise ValueError("Unsupported recovery operation")
    verified_snapshot(snapshot, expected_model_hash)
    return outputs


def main():
    """Read one stock native request; return observations or an explicit tool failure."""
    try:
        request = json.load(sys.stdin)
        operations = {
            "BlueDogRecoveryPlan": "plan",
            "BlueDogRecoveryIntegration": "integrate",
            "BlueDogDriftIntegration": "drift",
        }
        operation = operations.get(request.get("toolName"))
        entries = request.get("inputs", {})
        if (
            not operation
            or request.get("uri") != "bluedog://recovery/" + operation
            or set(entries) != {"scenario", "snapshot", "expectedModelHash"}
        ):
            raise ValueError("Unsupported native recovery tool request")
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in entries.values()
        ):
            raise ValueError(
                "Recovery scenario and snapshot identities must be unitless strings"
            )
        outputs = run_recovery(
            operation,
            entries["scenario"]["value"],
            entries["snapshot"]["value"],
            entries["expectedModelHash"]["value"],
        )
        reply = {
            "outputs": {name: protocol_value(value) for name, value in outputs.items()}
        }
        text = json.dumps(reply, allow_nan=False)
    except Exception as error:
        text = json.dumps({"error": f"{type(error).__name__}: {error}"})
    sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
