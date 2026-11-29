"""Execute consumer barriers and qualification restoration through native policy."""

import pytest
from tests.native_regressions import discover_fixtures
from opensysml.errors import ExecutionError
from tools.boat_analysis.model.runtime import load_model
from tools.boat_analysis.mission.logic import MissionLogic


@pytest.fixture(scope="module")
def model():
    """Share the immutable native model across contract-boundary checks."""
    return load_model()


def execute(model, name, inputs):
    """Run a named production contract through the native action API."""
    return dict(
        model.execute_action("BlueDogBehavior::Contracts::" + name, inputs=inputs)
    )


@pytest.mark.parametrize(
    "identity",
    [
        case.element.id
        for case in discover_fixtures(load_model())
        if case.element.id.startswith(
            "BlueDogRegressionBehaviorCases::restoreQualification"
        )
    ],
)
def test_qualification_restoration_adapter_preserves_native_result_and_trace(
    model, identity
):
    """Native fixtures and results must survive the Python latch/trace boundary."""
    inputs = {
        member.name: model.eval(member.id)
        for member in model.get(name=identity + "::actual").children()
        if member.metadata.get("direction") == "in"
    }
    expected = execute(model, "RestoreQualification", inputs)
    logic = MissionLogic()
    logic.qualification_lost = inputs["currentQualificationLost"]
    returned = logic.restore_qualification(
        0,
        record_valid=inputs["recordValid"],
        persisted_qualification_lost=inputs["persistedQualificationLost"],
    )
    assert returned == expected["qualificationLostNext"]
    assert logic.qualification_lost == returned
    assert logic.trace == [
        dict(
            seconds=0,
            action="BlueDogBehavior::Contracts::RestoreQualification",
            inputs=inputs,
            outputs=expected,
        )
    ]


def test_unknown_restoration_is_not_coerced_to_valid():
    """Reject a missing Boolean observation at the Python API boundary."""
    with pytest.raises(TypeError, match="must be Boolean"):
        MissionLogic().restore_qualification(
            0, record_valid=None, persisted_qualification_lost=False
        )


def test_missing_durability_acknowledgment_cannot_enable_motor(model):
    """Omitting a required native action input must surface an execution error."""
    with pytest.raises(ExecutionError):
        execute(
            model,
            "RecoveryActuationGate",
            {
                member.name: model.eval(member.id)
                for member in model.get(
                    name="BlueDogRegressionBehaviorCases::recoveryBarrier_disqualificationStored::actual"
                ).children()
                if member.metadata.get("direction") == "in"
                and member.name != "disqualificationStored"
            },
        )
