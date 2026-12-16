"""Negative controls for the native hierarchical-planning contract.

These checks mutate isolated model snapshots. They establish that the structural
check detects a missing feedback path and that removing the authority guard
breaks the model-owned abort scenario; they are not physical validation.
"""

import pytest
from opensysml.errors import ExecutionError
from tests.native_edits import delete_symbols, replace_unique
from tools.boat_analysis.model.runtime import (
    load_model,
    model_files,
    parse_model,
    source_snapshots,
)


def snapshots():
    """Return current authored sources without changing the shared checkout."""
    return tuple(
        (str(path), path.read_text(encoding="utf-8")) for path in model_files()
    )


@pytest.mark.parametrize("missing", ["actuationPermitted", "wavePredictionUsable"])
def test_missing_required_observation_is_rejected(missing):
    """Omitted authority or wave validity cannot acquire an implicit true default."""
    model = load_model()
    inputs = {
        member.name: model.eval(member.id)
        for member in model.get("BlueDogRegressionPlanning::Cycle::actual").children()
        if member.metadata.get("direction") == "in"
    }
    action = "BlueDogPlanningBehavior::ArbitrateManeuver"
    assert model.execute_action(action, inputs=inputs)["beginManeuver"] == [True]
    del inputs[missing]
    with pytest.raises(ExecutionError):
        model.execute_action(action, inputs=inputs)


def test_missing_replan_feedback_is_detected():
    """A planner with no tactical return path must fail the structural objective."""
    altered = delete_symbols(
        snapshots(), "BlueDogArchitectureLogical::Guidance::replanFeedback"
    )
    result = parse_model(altered, strict=True).run_document_query(
        "BlueDogPlanningVerification::feedbackPaths"
    )
    assert result.rows
    assert any(
        len(cell) == 1 and cell[0] is False for row in result for cell in row.cells
    )


def test_permission_guard_is_material():
    """Removing current permission must turn the abort-over-completion objective false."""
    case = "BlueDogRegressionPlanning::abortOverridesSuccess"
    assert load_model().run_analysis(case).satisfied
    altered = replace_unique(
        snapshots(),
        "and observationsUsable and actuationPermitted and feasibleWithinConstraints;",
        "and observationsUsable and feasibleWithinConstraints;",
    )
    result = parse_model(source_snapshots(altered), strict=True).run_analysis(case)
    assert result.verdicts and all(verdict.evaluated for verdict in result.verdicts)
    assert not result.satisfied
