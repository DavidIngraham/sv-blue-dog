"""Malformed transport and source-identity checks for external sensor sampling."""

import io
import json

import pytest

from tools.boat_analysis.mission import perception_native_tool as boundary
from tools.boat_analysis.mission.native_tool import scenario_values

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("field", ["activationSeconds", "reactivationSeconds"])
def test_activation_call_columns_cannot_hide_extra_times(native_model, field):
    """A scalar call represented as an optional column cannot ignore a second row."""
    from tests.native_edits import set_values
    from tools.boat_analysis.model.runtime import model_snapshot, parse_model

    identity = "BlueDogRegressionIntegratedPerception::usedProviderRejectedInputs"
    values = native_model.eval(identity + "." + field)
    expression = "(" + ",".join(str(value) for value in values * 2) + ")"
    model = parse_model(
        set_values(model_snapshot(native_model), {identity + "::" + field: expression}),
        strict=True,
    )
    with pytest.raises(ValueError, match="zero or one timestamp"):
        boundary.observation_columns(model, identity)


@pytest.mark.parametrize(
    "field,expression,message",
    [
        ("observationSeconds", "()", "requires times"),
        ("querySeconds", "()", "requires times"),
        ("ownPositionM", "(0)", "position pair"),
        ("truthScenarios", '("missing")', "one scenario per observation"),
    ],
)
def test_observation_boundary_rejects_incomplete_schedule(
    native_model, field, expression, message
):
    """Malformed native columns must fail before sampling or resolving truth."""
    from tests.native_edits import set_values
    from tools.boat_analysis.model.runtime import model_snapshot, parse_model

    identity = "BlueDogRegressionPerception::latencyInputs"
    owner = (
        identity
        if field == "observationSeconds"
        else "BlueDogRegressionPerceptionTool::Inputs"
    )
    modified = parse_model(
        set_values(model_snapshot(native_model), {owner + "::" + field: expression}),
        strict=True,
    )
    with pytest.raises(ValueError, match=message):
        boundary.observation_columns(modified, identity)


def test_observation_boundary_rejects_incomplete_dropout(native_model):
    """The external adapter must not truncate a flattened native interval column."""
    values = scenario_values(
        native_model, "BlueDogRegressionPerception::latencyEnvelope"
    )
    values["dropoutIntervalsSeconds"] = values["dropoutIntervalsSeconds"][:-1]
    with pytest.raises(ValueError, match="complete start/end pairs"):
        boundary.provider_from_values(values)


def test_observation_boundary_rejects_changed_actor_identity(native_model):
    """Index-based contact state cannot be reused after a truth roster changes."""
    from tests.native_edits import set_values
    from tools.boat_analysis.model.runtime import model_snapshot, parse_model

    modified = parse_model(
        set_values(
            model_snapshot(native_model),
            {
                "BlueDogRegressionPerception::presentTruth::trafficNames": '("replacement")'
            },
        ),
        strict=True,
    )
    with pytest.raises(ValueError, match="preserve actor ordering and names"):
        boundary.observation_columns(
            modified, "BlueDogRegressionPerception::futureInputs"
        )


def test_observation_performance_propagates_source_identity_failure(native_model):
    """A native observation performance must reject a different source identity."""
    from opensysml.errors import AnalysisRunError
    from tools.boat_analysis.model.external_tools import execution_arguments

    arguments = execution_arguments(native_model)
    arguments["executionModelHash"] = "different-native-model"
    with pytest.raises(AnalysisRunError, match="snapshot identity differs"):
        native_model.run_analysis(
            "BlueDogRegressionPerception::latencyExpiryAndDropout",
            named_arguments=arguments,
        )


@pytest.mark.parametrize("change", ["missing-input", "non-string", "unit"])
def test_observation_protocol_rejects_malformed_identity(change, monkeypatch):
    """Invalid request identities must yield errors without starting a sampler."""
    entries = {
        field: {"value": "placeholder"}
        for field in ("scenario", "snapshot", "expectedModelHash")
    }
    if change == "missing-input":
        entries.pop("scenario")
    elif change == "non-string":
        entries["scenario"]["value"] = []
    else:
        entries["scenario"]["unit"] = "m"
    request = dict(
        toolName="BlueDogObservations",
        uri="bluedog://perception/observe",
        inputs=entries,
    )
    stdout = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(request)))
    monkeypatch.setattr("sys.stdout", stdout)
    boundary.main()
    response = json.loads(stdout.getvalue())
    assert set(response) == {"error"}
    assert "ValueError" in response["error"]
