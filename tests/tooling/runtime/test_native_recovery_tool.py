"""Native recovery protocol, shape validation and source-identity boundaries."""

import io
import json
from copy import deepcopy

import pytest

from tests.native_edits import set_values
from tools.boat_analysis.mission.native_tool import scenario_values
from tools.boat_analysis.mission.recovery_native_tool import (
    configured_recovery,
    current_schedule,
    planner_from_values,
)
from tools.boat_analysis.model.runtime import model_snapshot, parse_model

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "field", ["sitePositionsM", "accessReferences", "approachReferences"]
)
def test_alternative_site_columns_cannot_truncate(native_model, field):
    """Missing coordinates or evidence may not silently discard an alternative."""
    values = deepcopy(
        scenario_values(
            native_model, "BlueDogRegressionIntegratedFixtures::alternativeApproaches"
        )
    )
    values[field].pop()
    with pytest.raises(ValueError):
        planner_from_values(values)


def test_recovery_site_forms_are_unambiguous(native_model):
    """The scalar compatibility form must not override an ordered site roster."""
    values = scenario_values(
        native_model, "BlueDogRegressionIntegratedFixtures::alternativeApproaches"
    )
    values["siteName"] = values["siteNames"][0]
    with pytest.raises(ValueError, match="unambiguous"):
        planner_from_values(values)
    del values["siteName"]
    del values["accessReferences"]
    with pytest.raises(ValueError, match="complete"):
        planner_from_values(values)


@pytest.mark.parametrize("field", ["waterBoundsM", "dimensionsM"])
def test_drift_boundary_rejects_incomplete_geometry(native_model, field):
    """An incomplete native geometry column must fail before consequence integration."""
    from tools.boat_analysis.mission.recovery_native_tool import drift_observations

    values = scenario_values(
        native_model, "BlueDogRegressionDriftConsequences::depletedDriftCoarseInputs"
    )
    values[field] = values[field][:-1]
    with pytest.raises(
        ValueError, match="four water bounds and three vessel dimensions"
    ):
        drift_observations(values)


def test_drift_performance_propagates_source_identity_failure(native_model):
    """A native drift performance must reject observations for a different snapshot."""
    from opensysml.errors import AnalysisRunError
    from tools.boat_analysis.model.external_tools import execution_arguments

    arguments = execution_arguments(native_model)
    arguments["executionModelHash"] = "different-native-model"
    with pytest.raises(AnalysisRunError, match="snapshot identity differs"):
        native_model.run_analysis(
            "BlueDogRegressionDriftConsequences::depletedDriftCoarse",
            named_arguments=arguments,
        )


@pytest.mark.parametrize(
    "field,mutation",
    [("currentVelocityXY", "drop-pair"), ("currentChangeSeconds", "reverse")],
)
def test_recovery_boundary_rejects_malformed_current_columns(
    native_model, field, mutation
):
    """Native scenario mutations must not become truncated or reordered observations."""
    identity = "BlueDogRegressionRecoveryExecution::changingCurrentInputs"
    values = native_model.eval(identity + "::" + field)
    malformed = values[:-2] if mutation == "drop-pair" else values[::-1]
    expression = "(" + ",".join(str(value) for value in malformed) + ")"
    model = parse_model(
        set_values(model_snapshot(native_model), {identity + "::" + field: expression}),
        strict=True,
    )
    with pytest.raises(ValueError, match="ordered times and complete velocity pairs"):
        current_schedule(scenario_values(model, identity))


def test_recovery_boundary_rejects_current_before_first_observation(native_model):
    """A numerical caller cannot silently reuse the last sample before the first time."""
    identity = "BlueDogRegressionRecoveryExecution::changingCurrentInputs"
    values = scenario_values(native_model, identity)
    with pytest.raises(ValueError, match="No current observation"):
        current_schedule(values)(
            values["positionM"], values["currentChangeSeconds"][0] - 1
        )


def test_recovery_boundary_rejects_partial_inverted_capability(native_model):
    """One missing inverted value is a malformed wire shape, not absent capability."""
    identity = "BlueDogRegressionRecoveryExecution::withoutInvertedCapability"
    values = native_model.eval(
        "BlueDogRegressionRecoveryIntegration::Inputs.capability"
    )
    expression = "(" + ",".join(str(value) for value in values[:-1]) + ")"
    model = parse_model(
        set_values(
            model_snapshot(native_model),
            {identity + "::capability": expression},
        ),
        strict=True,
    )
    with pytest.raises(ValueError, match="five or seven"):
        configured_recovery(model, identity)


def test_recovery_performance_propagates_source_identity_failure(native_model):
    """Native route planning must surface an external snapshot mismatch as failure."""
    from opensysml.errors import AnalysisRunError
    from tools.boat_analysis.model.external_tools import execution_arguments

    arguments = execution_arguments(native_model)
    arguments["executionModelHash"] = "different-native-model"
    with pytest.raises(AnalysisRunError, match="snapshot identity differs"):
        native_model.run_analysis(
            "BlueDogRegressionRecoveryExecution::positionAndCurrentReserve",
            named_arguments=arguments,
        )


@pytest.mark.parametrize("module", ["native_tool", "recovery_native_tool"])
def test_external_recovery_protocol_rejects_malformed_requests(module, monkeypatch):
    """Both entry points reject malformed requests without producing observations."""
    import importlib

    entry = importlib.import_module("tools.boat_analysis.mission." + module)
    request = dict(
        toolName="BlueDogMissionSimulator",
        uri="bluedog://mission/short-course",
        inputs={
            name: {"value": "unused"}
            for name in ("scenario", "snapshot", "expectedModelHash")
        },
    )
    if module == "native_tool":
        request["inputs"].update(
            overrideStoredEnergy={"value": "false"}, storedEnergyWh={"value": 0}
        )
    else:
        request.update(toolName="BlueDogRecoveryPlan", uri="bluedog://recovery/plan")
        request["inputs"]["scenario"] = {"value": 0}
    output = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(request)))
    monkeypatch.setattr("sys.stdout", output)
    entry.main()
    reply = json.loads(output.getvalue())
    assert set(reply) == {"error"}
    assert "ValueError" in reply["error"]
