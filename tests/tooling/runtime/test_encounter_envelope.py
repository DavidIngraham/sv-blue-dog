"""Historical response budgets preserve timing epochs and unknown authority.

Current class-specific acceptance runs in the model-owned ClassDetection cases.
"""

import json

import pytest

from tools.boat_analysis.model.runtime import (
    load_model,
    native,
    native_value,
    numerical_value,
)


@pytest.fixture(scope="module")
def envelope_model():
    return load_model()


def evaluate(model, **changes):
    """Bind fresh overrides to the model-owned reference encounter."""
    result = model.run_analysis(
        "BlueDogRegressionEncounterEnvelope::ReferenceEncounter",
        subject="BlueDogAnalysisEncounterEnvelope::study",
        named_arguments=changes,
    )
    assert result, result
    return numerical_value(result.outputs)


def test_interleaved_inputs_do_not_leak_between_native_evaluations(envelope_model):
    first = evaluate(envelope_model)
    evaluate(envelope_model, occupiedS=45, avoidanceS=60)
    evaluate(envelope_model, motionBoundAvailable=False)
    assert evaluate(envelope_model) == first


def test_missing_inputs_cannot_reuse_previous_response_bound(envelope_model):
    from opensysml.errors import ExecutionError

    evaluate(envelope_model)
    with pytest.raises(ExecutionError, match="unbound parameter"):
        envelope_model.run_analysis(
            "BlueDogAnalysisEncounterEnvelope::Envelope",
            subject="BlueDogAnalysisEncounterEnvelope::study",
            named_arguments={},
        )


def test_summary_native_cli_client_parity(envelope_model):
    client = numerical_value(
        envelope_model.run_analysis("BlueDogAnalysisEncounterEnvelope::Summary").outputs
    )
    report = json.loads(
        native("-analysis", "BlueDogAnalysisEncounterEnvelope::Summary", "-json")
    )
    cli = {
        row["name"]: native_value(row["value"]) for row in report["checks"][0]["values"]
    }
    assert cli == client
