"""Independent finite-difference oracle for rigid-body point velocity."""

import numpy as np
import pytest


def test_motion_point_velocity_matches_finite_difference():
    """Check rigid-body point velocity against an independent finite difference."""
    from tools.boat_analysis.environment.motion import point_motion

    pose = np.array([0.2, 0.13, -0.09, 0.4, -0.3, 0.2])
    point = [0.3, 0.1, 1.4]
    position, velocity, _ = point_motion(point, pose)
    later = pose.copy()
    later[:3] += pose[3:] * 1e-7
    assert (point_motion(point, later)[0] - position) / 1e-7 == pytest.approx(
        velocity, abs=1e-7
    )
