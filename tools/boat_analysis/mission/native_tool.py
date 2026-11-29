"""External mission integration boundary for native SysML analysis cases.

OpenSysML invokes this module through its stock ToolExecution object protocol.
The scalar ``scenario`` input identifies a model-owned analysis exporting vessel,
scene and event observations. Python constructs geometry and integrates motion;
it returns raw result fields and trace columns. SysML evaluates acceptance.

Scene coordinates are metres, event/history times seconds, and energy watt-hours.
The six history columns retain the simulator's time, x, y, stored energy, mode
and communications-availability ordering. An invalid scenario or simulator error
fails the external performance; no default result or verdict is manufactured.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass

from shapely.geometry import LineString, Point, box

from tools.boat_analysis.mission.engine import Event, simulate
from tools.boat_analysis.mission.traffic import Traffic
from tools.boat_analysis.model.runtime import numerical_value
from tools.boat_analysis.model.external_tools import verified_snapshot


@dataclass
class Scene:
    """Fresh simulator arguments and geometric observation locations, in metres.

    ``arguments`` holds vessel inputs, route, water and gates in simulator order.
    ``keywords`` holds events, traffic and history sampling. Exclusion centres
    identify locations at which the completed history's geometric distance is
    reported; no acceptance bound is calculated by this record.
    """

    arguments: tuple
    keywords: dict
    exclusion_centers: tuple[Point, ...]


def scenario_values(model, identity):
    """Evaluate native scenario inputs, preserving the declared output shapes.

    RunAnalysis resolves and checks the case identity itself. A preliminary
    name-resolution request duplicates that work and is costly on a full model.
    Native missing-symbol, wrong-kind and evaluation errors propagate unchanged.
    """
    if not isinstance(identity, str) or not identity:
        raise ValueError("A native scenario identity is required")
    evaluation = model.run_analysis(identity)
    if not evaluation:
        raise ValueError(f"Scenario input objectives failed: {identity}: {evaluation}")
    return numerical_value(evaluation.outputs)


def configured_scene(model, identity):
    """Adapt one native scenario to fresh simulator positional and keyword arguments.

    The scenario exports ordinary simulator inputs plus ``routeXY`` (flattened x/y
    pairs), ``waterBoundsM`` (xmin, ymin, xmax, ymax), ``geometryGateNames`` and
    ``gateSegmentsXY`` (four coordinates per named segment). Parallel event arrays
    are ``eventSeconds``, ``eventKinds``, ``eventDurationS`` and ``eventSafetyConfirmed``.
    ``saveEvery`` is the simulator sampling stride. All are required, including empty
    event arrays. ``waterExclusionCircles`` contains x/y/radius triples. Traffic
    tracks are flattened x/y pairs, partitioned by ``trafficTrackSizes``; all other
    traffic columns contain one value per actor. Returns a fresh Scene. Unknown
    or mismatched geometry/event shapes raise ValueError. ``recoveryConfiguration``
    identifies a native recovery configuration; an empty string declares none.
    The same convention applies to maneuverConfiguration. Its native analysis
    supplies initial heading/speed, rudder fraction and all dynamics coefficients.
    navigationConfiguration names a native context-only assessment configuration;
    the simulator still requires an observation provider when navigation is enabled.
    recoveryObservationConfiguration names a separately constructed backup provider;
    sharing its configuration with the primary provider never shares sampling state.
    storageConfiguration and performanceConfiguration name native candidate records;
    empty identities retain the conceptual vessel's declared legacy inputs.
    surfaceConfiguration and wavePerformanceConfiguration identify environmental
    and cache inputs. surfaceObservationConfiguration supplies an explicitly
    prescribed numerical provider; it is a declared hypothesis, not wave physics.
    """
    inputs = scenario_values(model, identity)
    xy = inputs.pop("routeXY")
    if len(xy) < 4 or len(xy) % 2:
        raise ValueError("Route requires at least two complete coordinate pairs")
    route = LineString(list(zip(xy[::2], xy[1::2], strict=True)))
    bounds = inputs.pop("waterBoundsM")
    if len(bounds) != 4:
        raise ValueError("Water bounds require four coordinates")
    water = box(*bounds)
    circles = inputs.pop("waterExclusionCircles")
    if len(circles) % 3 or any(radius <= 0 for radius in circles[2::3]):
        raise ValueError("Water exclusions require x/y/positive-radius triples")
    centers = tuple(
        Point(x, y) for x, y in zip(circles[::3], circles[1::3], strict=True)
    )
    for center, radius in zip(centers, circles[2::3], strict=True):
        water = water.difference(center.buffer(radius))
    names = inputs.pop("geometryGateNames")
    coordinates = inputs.pop("gateSegmentsXY")
    if len(set(names)) != len(names) or len(coordinates) != 4 * len(names):
        raise ValueError("Each unique gate requires two coordinate pairs")
    gates = {
        name: LineString(
            [coordinates[4 * i : 4 * i + 2], coordinates[4 * i + 2 : 4 * i + 4]]
        )
        for i, name in enumerate(names)
    }
    events = [
        Event(*row)
        for row in zip(
            inputs.pop("eventSeconds"),
            inputs.pop("eventKinds"),
            inputs.pop("eventDurationS"),
            inputs.pop("eventSafetyConfirmed"),
            strict=True,
        )
    ]
    save_every = inputs.pop("saveEvery")
    if type(save_every) is not int or save_every <= 0:
        raise ValueError("History sampling stride must be a positive integer")
    traffic = traffic_from_columns(inputs)
    storage_identity = inputs.pop("storageConfiguration")
    if storage_identity:
        storage = scenario_values(model, storage_identity)
        if set(storage) != {"maxChargeW", "selfDischargeW"}:
            raise ValueError(
                "Candidate storage requires exactly charge-limit and self-loss fields"
            )
        inputs["storage"] = storage
    performance_identity = inputs.pop("performanceConfiguration")
    if performance_identity:
        inputs["performance"] = performance_from_columns(
            scenario_values(model, performance_identity)
        )
    from .environment_records import PrescribedSurface, wave_cache_from_columns

    surface_identity = inputs.pop("surfaceConfiguration")
    if surface_identity:
        inputs["surfaceEnvironment"] = scenario_values(model, surface_identity)
    wave_identity = inputs.pop("wavePerformanceConfiguration")
    if wave_identity:
        inputs["wavePerformance"] = wave_cache_from_columns(
            scenario_values(model, wave_identity)
        )
    surface_observation_identity = inputs.pop("surfaceObservationConfiguration")
    surface_effects = (
        PrescribedSurface(scenario_values(model, surface_observation_identity))
        if surface_observation_identity
        else None
    )
    from tools.boat_analysis.mission.recovery_native_tool import configured_recovery

    recovery_identity = inputs.pop("recoveryConfiguration")
    recovery = (
        configured_recovery(model, recovery_identity) if recovery_identity else None
    )
    from tools.boat_analysis.mission.perception_native_tool import (
        configured_observations,
    )

    observation_identity = inputs.pop("observationConfiguration")
    observations = (
        configured_observations(model, observation_identity)
        if observation_identity
        else None
    )
    recovery_observation_identity = inputs.pop("recoveryObservationConfiguration")
    recovery_observations = (
        configured_observations(model, recovery_observation_identity)
        if recovery_observation_identity
        else None
    )
    maneuver_identity = inputs.pop("maneuverConfiguration")
    if maneuver_identity:
        allocation = scenario_values(model, maneuver_identity)
        from tools.boat_analysis.model.runtime import analysis_outputs

        coefficient_names = analysis_outputs(
            model, "BlueDogAnalysisManeuverDynamics::Defaults"
        )
        allocation["coefficients"] = {
            field: allocation.pop(field) for field in coefficient_names
        }
        inputs["maneuverDynamics"] = allocation
    from .navigation_native_tool import configured_navigation

    navigation_identity = inputs.pop("navigationConfiguration")
    navigation = (
        configured_navigation(model, navigation_identity)
        if navigation_identity
        else None
    )
    return Scene(
        (inputs, route, water, gates),
        dict(
            events=events,
            save_every=save_every,
            traffic=traffic,
            recovery_planner=recovery,
            observations=observations,
            recovery_observations=recovery_observations,
            navigation=navigation,
            surface_effects=surface_effects,
        ),
        centers,
    )


def performance_from_columns(values):
    """Adapt aligned native wind/hull columns to the external interpolation provider.

    Wind speeds and x/y velocity components are metres per second. Integer node
    counts partition the flat coordinate pairs in wind order; each wind requires
    at least three nodes. Convex hull construction and interpolation remain in
    Performance. Missing, extra or truncated columns raise ValueError; this
    adapter supplies no performance extrapolation or engineering acceptance.
    Optional validWinds preserves one Boolean support flag per native wind node;
    when absent, the existing Performance provider's declared default applies.
    """
    required = {"windSpeedsMps", "velocityNodeCounts", "velocityXYMps", "scope"}
    if not required <= set(values) or set(values) - required - {"validWinds"}:
        raise ValueError("Performance requires complete native wind/hull/scope columns")
    winds, counts, xy = (
        values["windSpeedsMps"],
        values["velocityNodeCounts"],
        values["velocityXYMps"],
    )
    if (
        len(winds) != len(counts)
        or any(type(count) is not int or count < 3 for count in counts)
        or len(xy) != 2 * sum(counts)
    ):
        raise ValueError(
            "Performance requires aligned winds and complete velocity hulls"
        )
    hulls, offset = [], 0
    for count in counts:
        hull = xy[offset : offset + 2 * count]
        hulls.append(list(zip(hull[::2], hull[1::2], strict=True)))
        offset += 2 * count
    result = dict(winds=winds, velocities=hulls, scope=values["scope"])
    if "validWinds" in values:
        flags = values["validWinds"]
        if len(flags) != len(winds) or any(type(flag) is not bool for flag in flags):
            raise ValueError("Wind validity requires one Boolean per wind node")
        result["validWinds"] = list(flags)
    return result


def traffic_from_columns(inputs):
    """Consume flat native traffic columns and construct fresh external track geometry.

    Coordinates, lengths and clearances are metres; times are seconds and speed
    metres per second. All actor columns must have equal lengths. The input mapping
    is mutated by removing these columns; malformed tracks raise ValueError.
    """
    sizes = inputs.pop("trafficTrackSizes")
    xy = inputs.pop("trafficTrackXY")
    names = inputs.pop("trafficNames")
    if (
        any(type(size) is not int or size < 2 for size in sizes)
        or len(names) != len(sizes)
        or len(set(names)) != len(names)
        or len(xy) != 2 * sum(sizes)
    ):
        raise ValueError(
            "Traffic requires unique names and complete tracks of at least two points"
        )
    columns = [
        inputs.pop(name)
        for name in (
            "trafficStartS",
            "trafficSpeedMps",
            "trafficLengthM",
            "trafficBeamM",
            "trafficClearanceM",
            "trafficStationaryS",
            "trafficKinds",
            "trafficAisEquipped",
        )
    ]
    traffic, offset = [], 0
    for name, size, start, speed, length, beam, clearance, stationary, kind, ais in zip(
        names, sizes, *columns, strict=True
    ):
        track_xy = xy[offset : offset + 2 * size]
        offset += 2 * size
        traffic.append(
            Traffic(
                name,
                LineString(list(zip(track_xy[::2], track_xy[1::2], strict=True))),
                start,
                speed,
                length,
                beam,
                clearance,
                stationary,
                target_kind=kind,
                ais_equipped=ais,
            )
        )
    return traffic


def run_scenario(
    identity, snapshot, expected_model_hash, *, stored_energy_override=None
):
    """Integrate one model scenario and return raw observations from verified sources."""
    model = verified_snapshot(snapshot, expected_model_hash)
    scene = configured_scene(model, identity)
    if stored_energy_override is not None:
        scene.arguments[0]["energy"][1] = stored_energy_override
    result = simulate(*scene.arguments, **scene.keywords)
    outputs = {
        name: getattr(result, name)
        for name in (
            "outcome",
            "cause",
            "elapsed_seconds",
            "minimum_energy_wh",
            "distance_m",
            "physically_validated",
            "outside_performance_coverage_seconds",
        )
    }
    outputs["executedModelHash"] = model.hash
    outputs.update(summary_columns(result.energy_summary, result.navigation_summary))
    from .environment_records import surface_columns

    outputs.update(surface_columns(result.surface_summary))
    outputs.update(timing_columns(result.timing_trace))
    outputs["recovery_position_m"] = result.recovery_summary.get("position", [])
    outputs["consequence_termination"] = (
        [result.consequence_summary["termination"]]
        if "termination" in result.consequence_summary
        else []
    )
    outputs["observation_sample_seconds"] = [
        row["sampleSeconds"] for row in result.observation_summary.get("trace", [])
    ]
    if scene.exclusion_centers:
        if not result.history:
            raise ValueError(
                "No simulated history is available for geometric observations"
            )
        points = [row[1:3] for row in result.history]
        track = LineString(points) if len(points) > 1 else Point(points[0])
        outputs["exclusion_track_distances_m"] = [
            track.distance(center) for center in scene.exclusion_centers
        ]
    else:
        outputs["exclusion_track_distances_m"] = []
    history_fields = (
        "history_time_s",
        "history_x_m",
        "history_y_m",
        "history_energy_wh",
        "history_mode",
        "history_communications_available",
    )
    if any(len(row) != len(history_fields) for row in result.history):
        raise ValueError("Simulator history schema differs from the native boundary")
    outputs.update(
        {
            name: [row[i] for row in result.history]
            for i, name in enumerate(history_fields)
        }
    )
    for name, field in (
        ("crossing_directions", "direction"),
        ("crossing_names", "gate"),
        ("crossing_seconds", "seconds"),
    ):
        outputs[name] = [row[field] for row in result.crossings]
    outputs["event_kinds"] = [row["kind"] for row in result.events]
    outputs["recovery_outcome"] = (
        [result.recovery_summary["outcome"]]
        if "outcome" in result.recovery_summary
        else []
    )
    cycles = [
        row
        for row in result.logic_trace
        if row["action"] == "BlueDogBehavior::MissionLogic::SupervisoryCycle"
    ]
    outputs["cycle_seconds"] = [row["seconds"] for row in cycles]
    for name, field in (
        ("cycle_abort_latched", "abortLatchedNext"),
        ("cycle_sailing_permitted", "sailingPermitted"),
        ("cycle_qualification_lost", "qualificationLostNext"),
        ("cycle_gate_scoring_permitted", "gateScoringPermitted"),
        ("cycle_mode", "mode"),
    ):
        outputs[name] = [row["outputs"][field] for row in cycles]
    for name, field in (
        ("cycle_capsized", "capsized"),
        ("cycle_reserve_threatened", "reserveThreatened"),
    ):
        outputs[name] = [row["inputs"][field] for row in cycles]
    verified_snapshot(snapshot, expected_model_hash)
    return outputs


def summary_columns(energy, navigation):
    """Export complete energy accounting and optional navigation filter observations.

    Energy fields retain their simulator units (Wh or W). None is an empty optional
    column, distinct from measured zero. Unexpected energy fields fail explicitly
    so parity checks cannot silently omit a new accounting component. Missing
    navigation means no observation, never zero filtered candidates.
    """
    fields = (
        "mainStoredWh",
        "recoveryStoredWh",
        "recoveryInitialWh",
        "recoveryStandbyW",
    )
    if set(energy) != set(fields):
        raise ValueError("Energy summary schema differs from the native boundary")
    outputs = {
        "energy_" + field: [] if energy[field] is None else [energy[field]]
        for field in fields
    }
    outputs["navigation_filtered_candidates"] = (
        [navigation["filteredCandidates"]] if navigation else []
    )
    return outputs


def timing_columns(records):
    """Export unjudged maneuver histories and sparse actual command-event columns.

    Step angles are degrees, rates degrees/second, speed metres/second and time
    seconds. Maneuver arrays flatten records in trace order. Command record indices
    are one-based and exclude the maneuver summary. Status and actual event arrays
    have their own matching index columns; an absent event has no row. A legacy
    planned maneuverCompleteSeconds is deliberately not an achieved completion.
    Scheduled columns share source indices for records with a turn flag and retain
    both planned timestamps verbatim, separately from sparse actual event columns.
    Cancelled/dynamic commands without that fixed pair remain visible in the
    incomplete-schedule index/turn columns, without fabricated timestamp values.
    Missing required fields in a present record fail rather than invent observations.
    """
    maneuvers = [row for row in records if "maneuverModel" in row]
    commands = [row for row in records if "maneuverModel" not in row]
    steps = [step for row in maneuvers for step in row["steps"]]
    outputs = {
        "maneuver_model": [row["maneuverModel"] for row in maneuvers],
        "maneuver_physical_validation": [
            row["physicalValidation"] for row in maneuvers
        ],
    }
    for name, side, field in (
        ("maneuver_delta_deg", "outputs", "deltaHeadingDeg"),
        ("maneuver_interval_seconds", "inputs", "intervalS"),
        ("maneuver_speed_mps", "outputs", "speedMps"),
        ("maneuver_turn_rate_deg_s", "outputs", "turnRateDegS"),
        ("maneuver_target_speed_mps", "inputs", "targetSpeedMps"),
    ):
        outputs[name] = [step[side][field] for step in steps]
    status = [(i, row) for i, row in enumerate(commands, 1) if "status" in row]
    outputs["command_record_indices"] = [i for i, _ in status]
    outputs["command_status"] = [row["status"] for _, row in status]
    timed = [(i, row) for i, row in enumerate(commands, 1) if "turn" in row]
    scheduled = [
        (i, row)
        for i, row in timed
        if "appliedSeconds" in row and "maneuverCompleteSeconds" in row
    ]
    incomplete = [
        (i, row)
        for i, row in timed
        if "appliedSeconds" not in row or "maneuverCompleteSeconds" not in row
    ]
    outputs["command_incomplete_schedule_indices"] = [i for i, _ in incomplete]
    outputs["command_incomplete_schedule_turn"] = [row["turn"] for _, row in incomplete]
    outputs["command_scheduled_indices"] = [i for i, _ in scheduled]
    for suffix, field in (
        ("turn", "turn"),
        ("applied_seconds", "appliedSeconds"),
        ("complete_seconds", "maneuverCompleteSeconds"),
    ):
        outputs["command_scheduled_" + suffix] = [row[field] for _, row in scheduled]
    for prefix, field in (
        ("interrupted", "interruptedSeconds"),
        ("completed", "actualManeuverCompleteSeconds"),
    ):
        selected = [(i, row) for i, row in enumerate(commands, 1) if field in row]
        outputs["command_" + prefix + "_indices"] = [i for i, _ in selected]
        outputs["command_" + prefix + "_seconds"] = [row[field] for _, row in selected]
        if prefix == "interrupted":
            outputs["command_interrupted_reasons"] = [
                row["reason"] for _, row in selected
            ]
    return outputs


def protocol_value(value):
    """Encode stock OpenSysML scalar/sequence ToolValue JSON, without a new schema."""
    sequence = isinstance(value, (tuple, list))
    values = list(value) if sequence else [value]
    for item in values:
        if item is None or not isinstance(item, (bool, int, float, str)):
            raise TypeError(
                f"Unsupported simulator boundary value: {type(item).__name__}"
            )
    return {"value": values if sequence else value}


def main():
    """Read exactly one native tool request and emit one result or explicit error."""
    try:
        request = json.load(sys.stdin)
        if (
            request.get("toolName") != "BlueDogMissionSimulator"
            or request.get("uri") != "bluedog://mission/short-course"
            or set(request.get("inputs", {}))
            != {
                "scenario",
                "snapshot",
                "expectedModelHash",
                "overrideStoredEnergy",
                "storedEnergyWh",
            }
        ):
            raise ValueError("Unsupported native mission tool request")
        entries = request["inputs"]
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in (
                entries[name] for name in ("scenario", "snapshot", "expectedModelHash")
            )
        ):
            raise ValueError(
                "Scenario and snapshot identities must be unitless strings"
            )
        override = entries["overrideStoredEnergy"]
        energy = entries["storedEnergyWh"]
        if (
            set(override) != {"value"}
            or type(override["value"]) is not bool
            or set(energy) != {"value"}
            or type(energy["value"]) not in (int, float)
        ):
            raise ValueError(
                "Stored-energy override requires a Boolean and a unitless real in watt-hours"
            )
        outputs = run_scenario(
            entries["scenario"]["value"],
            entries["snapshot"]["value"],
            entries["expectedModelHash"]["value"],
            stored_energy_override=energy["value"] if override["value"] else None,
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
