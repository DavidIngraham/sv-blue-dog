"""Compare native service and compiled monitoring equations at the trip boundary."""

import numpy as np
import pytest
from tools.boat_analysis.model.runtime import numerical_value


@pytest.mark.integration
@pytest.mark.parametrize("index", [0, 1, 2])
def test_monitoring_boundary(native_model, index):
    """Use the native reserve fixture and perturb initial energy by one Wh."""
    from tools.boat_analysis.generated import monitoring_power

    state = [59 + index, 500, 60, 36, 0, 0, 0, 1, 1, 100, 0, 0, 40, 200]
    expected = native_model.calc("BlueDogMonitoringAnalysis::PowerStep", arguments=[state]).value
    np.testing.assert_allclose(monitoring_power(x=state).as_array(), numerical_value(expected), rtol=1e-12)
