"""Independent oracle for external convex-hull velocity interpolation."""

import numpy as np
import pytest
from tools.boat_analysis.mission.candidate import Performance


def test_velocity_envelope_interpolation_and_no_extrapolation():
    """Analytic square hulls check directional interpolation and outside-grid refusal."""
    p = Performance(
        {
            "winds": [5, 8],
            "velocities": [
                [[0, 0], [1, 1], [1, -1], [-1, 1], [-1, -1]],
                [[0, 0], [2, 2], [2, -2], [-2, 2], [-2, -2]],
            ],
        }
    )
    assert p.speeds(5, 0) == pytest.approx(1)
    assert p.speeds(6.5, 90) == pytest.approx(1.5)
    assert p.speeds(8, 45) == pytest.approx(2 * np.sqrt(2))
    assert np.array_equal(p.speeds(4, np.array([0, 90, 180])), [0, 0, 0])
    assert p.speeds(9, 0) == 0
