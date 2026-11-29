"""Sample external sensor hypotheses from model-owned observation scenarios.

SysML owns the envelope, random seed, observation schedule, traffic truth and
objectives. The numerical provider supplies sampled contacts and unjudged trace
columns. No detection threshold or regression expectation is chosen here.
"""

import json
import sys

import numpy as np

from .native_tool import protocol_value, scenario_values, traffic_from_columns
from .perception import Observations, SensorEnvelope
from ..model.external_tools import verified_snapshot

ENVELOPE_FIELDS = {
    "craft_range_m": "craftRangeM",
    "low_range_m": "lowRangeM",
    "weed_range_m": "weedRangeM",
    "cooperative_range_m": "cooperativeRangeM",
    "period_s": "samplePeriodSeconds",
    "latency_s": "latencySeconds",
    "miss_probability": "missProbability",
    "error_m": "positionErrorM",
    "expiry_s": "expirySeconds",
    "night_factor": "nightFactor",
}


def provider_from_values(values):
    """Construct fresh sampling state from native SI envelope and outage columns.

    Dropouts are flattened start/end seconds. All envelope fields and provider
    options must be present; the boundary supplies no engineering defaults.
    """
    intervals = values["dropoutIntervalsSeconds"]
    if len(intervals) % 2:
        raise ValueError("Observation dropouts require complete start/end pairs")
    return Observations(
        SensorEnvelope(
            **{field: values[name] for field, name in ENVELOPE_FIELDS.items()}
        ),
        values["randomSeed"],
        night=values["night"],
        dropouts=list(zip(intervals[::2], intervals[1::2], strict=True)),
        clearance_allowance_m=values["clearanceAllowanceM"],
        observe_navigation_facts=values["observeNavigationFacts"],
    )


def configured_observations(model, identity):
    """Construct an independent provider from a named native configuration."""
    return provider_from_values(scenario_values(model, identity))


def observation_columns(model, identity):
    """Run the declared schedule for a stationary observer and return raw columns.

    Counts partition contact rows by observation, in provider order. Each contact
    contributes two x/y coordinates in metres at its declared query time; truth
    coordinates remain a separate verification observation and never reach guidance.
    Trace columns retain actual acquisition/delivery times, actor names and distances.
    Optional truth-scenario identities select per-step truth while preserving actor
    names/order; no past samples or future track information are invented.
    Optional activation/reactivation columns contain at most one timestamp each;
    these calls bracket the schedule. Clock/count/allowance columns have one row
    per observation; contact and truth clearance columns follow the contact rows.
    """
    values = scenario_values(model, identity)
    times, query = values["observationSeconds"], values["querySeconds"]
    own = values["ownPositionM"]
    identities = values["truthScenarios"]
    if not times or len(query) != len(times) or len(own) != 2:
        raise ValueError(
            "Observation schedule requires times, query times and one position pair"
        )
    if identities and len(identities) != len(times):
        raise ValueError("Truth schedule must name one scenario per observation")
    provider = configured_observations(model, values["observationConfiguration"])
    for field in ("activationSeconds", "reactivationSeconds"):
        if len(values[field]) > 1:
            raise ValueError("Activation calls require zero or one timestamp")
    if values["activationSeconds"]:
        provider.activate(values["activationSeconds"][0])
    traffic = {identity: traffic_from_columns(dict(values))}
    names = None
    outputs = {
        name: []
        for name in (
            "contactCounts",
            "contactNames",
            "contactActorIndices",
            "contactQuerySeconds",
            "contactXYM",
            "truthXYM",
            "contactBeamM",
            "contactClearanceM",
            "truthClearanceM",
            "nextBoundarySeconds",
            "sampleCounts",
            "providerClearanceAllowanceM",
        )
    }
    for index, seconds in enumerate(times):
        source = identities[index] if identities else identity
        if source not in traffic:
            traffic[source] = traffic_from_columns(scenario_values(model, source))
        truth = traffic[source]
        current_names = [actor.name for actor in truth]
        if names is not None and names != current_names:
            raise ValueError("Truth schedules must preserve actor ordering and names")
        names = current_names
        contacts = provider.observe(truth, np.asarray(own, dtype=float), seconds)
        outputs["contactCounts"].append(len(contacts))
        summary = provider.summary()
        outputs["nextBoundarySeconds"].append(provider.next_boundary(seconds))
        outputs["sampleCounts"].append(summary["samples"])
        outputs["providerClearanceAllowanceM"].append(summary["clearanceAllowanceM"])
        for contact in contacts:
            actor_index = contact.source_id
            if type(actor_index) is not int or not 0 <= actor_index < len(truth):
                raise ValueError("Unknown observed actor identity")
            outputs["contactNames"].append(contact.name)
            outputs["contactActorIndices"].append(actor_index)
            outputs["contactQuerySeconds"].append(query[index])
            outputs["contactXYM"].extend(contact.position(query[index]).tolist())
            outputs["truthXYM"].extend(
                truth[actor_index].position(query[index]).tolist()
            )
            outputs["contactBeamM"].append(float(contact.beam_m))
            outputs["contactClearanceM"].append(float(contact.clearance_m))
            outputs["truthClearanceM"].append(float(truth[actor_index].clearance_m))
    if values["reactivationSeconds"]:
        provider.activate(values["reactivationSeconds"][0])
    for name, field in (
        ("traceSampleSeconds", "sampleSeconds"),
        ("traceDeliverySeconds", "deliverySeconds"),
        ("traceNames", "actor"),
        ("traceDistanceM", "distanceM"),
    ):
        outputs[name] = [row[field] for row in provider.trace]
    return outputs


def run_observations(identity, snapshot, expected_model_hash):
    """Return observations tied to the exact prepared caller model and runtime."""
    model = verified_snapshot(snapshot, expected_model_hash)
    outputs = observation_columns(model, identity)
    verified_snapshot(snapshot, expected_model_hash)
    return dict(executedModelHash=model.hash, **outputs)


def main():
    """Read one stock ToolExecution request and return observations or a tool error."""
    try:
        request = json.load(sys.stdin)
        entries = request.get("inputs", {})
        if (
            request.get("toolName") != "BlueDogObservations"
            or request.get("uri") != "bluedog://perception/observe"
            or set(entries) != {"scenario", "snapshot", "expectedModelHash"}
        ):
            raise ValueError("Unsupported native observation request")
        if any(
            set(entry) != {"value"} or not isinstance(entry["value"], str)
            for entry in entries.values()
        ):
            raise ValueError(
                "Observation scenario and snapshot identities must be unitless strings"
            )
        outputs = run_observations(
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
