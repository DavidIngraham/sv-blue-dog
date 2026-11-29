"""Recovery integration using native physics; synthetic sites are not approved refuges."""

import numpy as np
import pytest


@pytest.fixture(scope="module")
def planner():
    """Construct the external planner from its native synthetic configuration."""
    from tools.boat_analysis.mission.recovery_native_tool import configured_recovery
    from tools.boat_analysis.model.runtime import load_model

    return configured_recovery(
        load_model(), "BlueDogRegressionRecoveryIntegration::Inputs"
    )


def test_segment_adapter_preserves_native_values_and_infeasibility(planner):
    """Check geometry adapter and None translation against model-owned scenarios."""
    from tools.boat_analysis.model.runtime import (
        analysis_values,
        load_model,
        numerical_value,
    )

    model = load_model()
    root = "BlueDogRegressionRecoveryIntegration"
    values = analysis_values(root + "::Inputs")
    for name, current in (
        ("compensableCurrent", "compensableCurrentMps"),
        ("adverseCurrentAtAuthority", "adverseCurrentMps"),
        ("crossCurrentAtAuthority", "crossCurrentMps"),
    ):
        expected = numerical_value(
            model.eval("actual", context_symbol_id=root + "::" + name)
        )
        actual = planner.segment(
            values["segmentDistanceM"],
            np.asarray(values["segmentUnit"]),
            np.asarray(values[current]),
        )
        if expected[0] == 1:
            assert actual == pytest.approx(expected)
        else:
            assert actual is None
