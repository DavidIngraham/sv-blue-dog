"""Native architecture coverage, configuration and meaningful missing-link controls."""

import pytest

from tools.boat_analysis.model.architecture_audit import native_architecture_audit
from tools.boat_analysis.model.runtime import model_files
from tests.native_edits import replace_unique, set_values, delete_symbols


@pytest.fixture(scope="module")
def sources():
    return tuple((str(p), p.read_text()) for p in model_files())


def altered(sources, old, new):
    # Require one authored occurrence across the independent source documents.
    return replace_unique(sources, old, new)


def test_missing_recovery_scenario_owner_is_detected(sources):
    src = altered(
        sources,
        "allocate abortAndRecover.actuate to BlueDogArchitectureLogical::vessel.recoveryActuation;",
        "",
    )
    assert (
        "L01 Unowned scenario action: BlueDogMethod::Scenarios::AbortAndRecover::actuate"
        in native_architecture_audit(src)["errors"]
    )


def test_missing_propulsion_responsibility_allocation_is_detected(sources):
    src = delete_symbols(
        sources, "BlueDogArchitectureCorrespondence::recoveryActuation"
    )
    assert (
        "L02 Missing candidate allocation: BlueDogArchitectureLogical::LogicalVessel::recoveryActuation"
        in native_architecture_audit(src)["errors"]
    )


def test_missing_recovery_command_mapping_is_detected(sources):
    src = delete_symbols(
        sources,
        "BlueDogArchitectureCorrespondence::recoveryCommandsRecoveryCommandData",
    )
    assert (
        "I01 Unmapped logical exchange: BlueDogArchitectureLogical::LogicalVessel::recoveryCommands"
        in native_architecture_audit(src)["errors"]
    )


def test_archived_design_cannot_become_the_candidate_mapping_subject(sources):
    # Change the allocation convention, not any archived configuration values.
    src = set_values(
        sources,
        {
            "BlueDogArchitectureContracts::CandidateMapping::configuration": "BlueDogEvidenceSRRCurrent::candidate",
        },
    )
    errors = native_architecture_audit(src)["errors"]
    assert (
        "C01 Wrong or missing candidate configuration: BlueDogArchitectureCorrespondence::recoveryManagement"
        in errors
    )


def test_operator_cannot_replace_candidate_propulsion_allocation(sources):
    src = altered(
        sources,
        "allocate vessel.recoveryActuation to ic01.recoveryPropulsor",
        "allocate vessel.recoveryActuation to missionContext.operator",
    )
    assert any(
        e.startswith(
            "L03 Invalid candidate responsibility target: BlueDogArchitectureLogical::LogicalVessel::recoveryActuation"
        )
        for e in native_architecture_audit(src)["errors"]
    )


def test_scope_is_required_for_shared_implementation_claims(sources):
    src = set_values(
        sources,
        {
            "BlueDogArchitectureCorrespondence::recoverySupervision::scope": '""',
        },
    )
    assert (
        "L02 Unscoped allocation: BlueDogArchitectureCorrespondence::recoverySupervision"
        in native_architecture_audit(src)["errors"]
    )
