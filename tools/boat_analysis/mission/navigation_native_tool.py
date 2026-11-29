"""Observed-contact integration boundary for native navigation regression cases.

SysML supplies the scene and ordered session events. This adapter constructs
geometry and invokes the production NavigationAssessment, which calls native
rule assessments. Returned columns are observations, never acceptance verdicts.
"""

import json
import sys
from dataclasses import replace

import numpy as np
from shapely.geometry import LineString

from .native_tool import protocol_value, scenario_values
from .navigation import NavigationAssessment, trajectory_clear
from .traffic import Traffic
from ..model.external_tools import verified_snapshot


def session_observations(values, provider=None):
    """Replay one fresh session and return ordered candidate and state columns.

    Input coordinates are metres, angles degrees and times seconds. Assessment
    columns share observation order; allowed is flattened by assessment then
    candidate. Memory and approval observations follow any configured selection.
    A missing memory entry is an empty string, distinct from the native clear
    state. Optional geometry columns are empty when no segments are requested.
    Candidate indices are one-based. Invalid shapes, indices or nonfinite geometry
    fail before execution; input mappings are never mutated. An optional configured
    provider samples truth at contactObservationSeconds, independently of assessment
    times. Warmup samples are discarded before the assessed observations. Fact
    counts partition lexically sorted name/value rows by delivered contact.
    """

    def array(name, width=None):
        result = np.asarray(values[name], dtype=float)
        if result.ndim != 1 or not np.all(np.isfinite(result)):
            raise ValueError(f"{name} requires finite flat observations")
        if width:
            if not len(result) or len(result) % width:
                raise ValueError(f"{name} requires complete coordinate rows")
            result = result.reshape(-1, width)
        return result

    times = array("observationSeconds")
    sample_times = array("contactObservationSeconds")
    warmup_times = array("warmupSeconds")
    warmup_position = array("warmupPositionM")
    positions = array("positionXYM", 2)
    headings = array("headingsDeg")
    offsets = array("endpointOffsetsM", 2)
    velocities = array("velocitiesMps", 2)
    held = array("heldVelocityMps")
    dimensions = array("dimensionsM")
    track = array("actorTrackXYM", 2)
    event_columns = (
        "contactPresent",
        "factsPresent",
        "clearMemoryBefore",
        "selectAfter",
        "originalCandidate",
        "selectedCandidate",
    )
    if (
        not len(times)
        or len(sample_times) != len(times)
        or len(positions) != len(times)
        or any(len(values[key]) != len(times) for key in event_columns)
    ):
        raise ValueError("Session event columns must be nonempty and aligned")
    if len(warmup_position) != 2:
        raise ValueError("Warmup position requires a complete coordinate pair")
    if bool(values["observationConfiguration"]) != (provider is not None):
        raise ValueError("Named observation configuration requires its fresh provider")
    if not len(headings) or any(
        len(v) != len(headings) for v in (offsets, velocities, values["permitted"])
    ):
        raise ValueError("Candidate columns must be nonempty and aligned")
    if len(held) != 2 or len(dimensions) != 2 or len(track) < 2:
        raise ValueError("Navigation geometry requires complete vectors and track")
    for key in (*event_columns[:4], "permitted"):
        if any(type(value) is not bool for value in values[key]):
            raise ValueError(f"{key} requires Boolean observations")
    for key in ("committed", "useReferenceTrajectory"):
        if type(values[key]) is not bool:
            raise ValueError(f"{key} requires a Boolean observation")
    for key in event_columns[4:]:
        if any(type(i) is not int or not 1 <= i <= len(headings) for i in values[key]):
            raise ValueError("Candidate indices must be one-based and in range")
    durations = array("segmentDurationsS")
    segment_velocity = array("segmentVelocitiesMps")
    if len(segment_velocity) != 2 * len(durations) or np.any(durations <= 0):
        raise ValueError(
            "Segments require aligned positive durations and velocity pairs"
        )
    if len(durations) and len(headings) != 1:
        raise ValueError("Piecewise session geometry requires exactly one candidate")
    if values["useReferenceTrajectory"] and not len(durations):
        raise ValueError("Reference trajectory requires segments")
    for key in ("intervalSeconds", "forecastSeconds"):
        if not np.isfinite(values[key]) or values[key] <= 0:
            raise ValueError("Forecast and assessment intervals must be positive")
    for key in (
        "actorStartSeconds",
        "actorSpeedMps",
        "actorLengthM",
        "actorBeamM",
        "actorClearanceM",
        "headingDeg",
    ):
        if not np.isfinite(values[key]):
            raise ValueError("Actor geometry and heading must be finite")
    context = {
        k.removeprefix("context_"): v
        for k, v in values.items()
        if k.startswith("context_")
    }
    facts = {
        k.removeprefix("fact_"): v for k, v in values.items() if k.startswith("fact_")
    }
    actor = Traffic(
        values["actorName"],
        LineString(track),
        values["actorStartSeconds"],
        values["actorSpeedMps"],
        values["actorLengthM"],
        values["actorBeamM"],
        values["actorClearanceM"],
        source_id=values["actorIdentity"],
        navigation_facts=facts,
    )
    segments = list(zip(durations, segment_velocity.reshape(-1, 2), strict=True))
    nav = NavigationAssessment(assessed_context=context)
    # Observations assigns source identities by actor position in the supplied list.
    identity = actor.source_id if provider is None else 0
    if provider is not None:
        first = (
            actor if values["factsPresent"][0] else replace(actor, navigation_facts={})
        )
        for seconds in warmup_times:
            provider.observe(
                [first] if values["contactPresent"][0] else [], warmup_position, seconds
            )
    result = {
        key: []
        for key in (
            "allowed",
            "memory",
            "approvalCounts",
            "trackedApproval",
            "vesselStatusGaps",
            "traceCounts",
            "trajectoryClear",
            "directClear",
            "contactCounts",
            "deliveredFactCounts",
            "deliveredFactNames",
            "deliveredFactValues",
        )
    }
    for row, (seconds, position) in enumerate(zip(times, positions, strict=True)):
        if values["clearMemoryBefore"][row]:
            # Explicit model-owned state injection, never inferred clearance.
            nav.memory[identity] = "clear"
        observed = (
            actor
            if values["factsPresent"][row]
            else replace(actor, navigation_facts={})
        )
        contacts = [observed] if values["contactPresent"][row] else []
        if provider is not None:
            contacts = provider.observe(contacts, position, sample_times[row])
        result["contactCounts"].append(len(contacts))
        for contact in contacts:
            facts = contact.navigation_facts
            result["deliveredFactCounts"].append(len(facts))
            for name in sorted(facts):
                result["deliveredFactNames"].append(name)
                result["deliveredFactValues"].append(facts[name])
        mask = nav.assess(
            position=position,
            contacts=contacts,
            seconds=seconds,
            interval=values["intervalSeconds"],
            forecast=values["forecastSeconds"],
            dimensions=dimensions,
            headings=headings,
            endpoints=position + offsets,
            velocities=velocities,
            held_velocity=held,
            heading=values["headingDeg"],
            permitted=np.asarray(values["permitted"], dtype=bool),
            committed=values["committed"],
            trajectories=[segments] if segments else None,
            reference_trajectory=segments if values["useReferenceTrajectory"] else None,
        )
        if values["selectAfter"][row]:
            nav.selected(
                values["originalCandidate"][row] - 1,
                values["selectedCandidate"][row] - 1,
            )
        result["allowed"].extend(mask.tolist())
        result["memory"].append(nav.memory.get(identity, ""))
        result["approvalCounts"].append(len(nav.approved))
        result["trackedApproval"].append(identity in nav.approved)
        result["vesselStatusGaps"].append(nav.gaps["vessel_status"])
        result["traceCounts"].append(len(nav.trace))
        for contact in contacts if segments else []:
            result["trajectoryClear"].append(
                bool(trajectory_clear(contact, position, seconds, segments, dimensions))
            )
            result["directClear"].append(
                bool(
                    trajectory_clear(
                        contact,
                        position,
                        seconds,
                        [(values["forecastSeconds"], held)],
                        dimensions,
                    )
                )
            )
    return result


def run_session(identity, snapshot, expected_model_hash):
    """Execute a model-owned session only against its exact prepared snapshot."""
    model = verified_snapshot(snapshot, expected_model_hash)
    values, provider = configured_session(model, identity)
    outputs = session_observations(values, provider)
    verified_snapshot(snapshot, expected_model_hash)
    return dict(executedModelHash=model.hash, **outputs)


def configured_session(model, identity):
    """Read native session inputs and construct fresh optional sampling state."""
    from .perception_native_tool import configured_observations

    values = scenario_values(model, identity)
    name = values["observationConfiguration"]
    return values, configured_observations(model, name) if name else None


def configured_navigation(model, identity):
    """Bind a native context-only configuration to a fresh production adapter."""
    values = scenario_values(model, identity)
    if not values or any(not name.startswith("context_") for name in values):
        raise ValueError("Navigation configuration must export only context fields")
    return NavigationAssessment(
        assessed_context={
            name.removeprefix("context_"): value for name, value in values.items()
        }
    )


def main():
    """Serve one stock tool request; failures return no fabricated observations."""
    try:
        request = json.load(sys.stdin)
        entries = request.get("inputs", {})
        if (
            request.get("toolName") != "BlueDogNavigationIntegration"
            or request.get("uri") != "bluedog://navigation/observed-session"
            or set(entries) != {"scenario", "snapshot", "expectedModelHash"}
        ):
            raise ValueError("Unsupported native navigation integration request")
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in entries.values()
        ):
            raise ValueError(
                "Scenario and snapshot identities must be unitless strings"
            )
        outputs = run_session(
            entries["scenario"]["value"],
            entries["snapshot"]["value"],
            entries["expectedModelHash"]["value"],
        )
        reply = {"outputs": {k: protocol_value(v) for k, v in outputs.items()}}
        text = json.dumps(reply, allow_nan=False)
    except Exception as error:
        text = json.dumps({"error": f"{type(error).__name__}: {error}"})
    sys.stdout.write(text + "\n")


if __name__ == "__main__":
    main()
