"""Check shape, optionality and snapshot transport at the maneuver geometry boundary.

Engineering scenarios, coefficients and acceptance objectives are model-owned.
These checks corrupt or interleave model exports to exercise the external API.
"""

from copy import deepcopy

import pytest

from tools.boat_analysis.mission.maneuver_native_tool import (
    trajectory_observations,
    trajectory_values,
)

pytestmark = pytest.mark.integration
FIXTURES = "BlueDogRegressionManeuverGeometryFixtures::"


@pytest.fixture(scope="module")
def native_trajectory_values(native_model):
    """Share immutable native histories; individual checks copy before mutation."""
    return {
        name: trajectory_values(native_model, FIXTURES + name)
        for name in ("lowWater", "coarse", "lateHazard")
    }


@pytest.mark.parametrize(
    "field",
    [
        "headingHistory",
        "deltaHistory",
        "meanSpeedHistory",
        "turnRateHistory",
        "turningHistory",
    ],
)
def test_trajectory_rejects_truncated_histories(native_trajectory_values, field):
    """A missing native row cannot silently shorten the integrated trajectory."""
    values = deepcopy(native_trajectory_values["lowWater"])
    values[field].pop()
    with pytest.raises(ValueError, match="aligned"):
        trajectory_observations(values)


@pytest.mark.parametrize(
    "field",
    ["initialPositionM", "currentMps", "actorRelativeTrackXY", "ownDimensionsM"],
)
def test_trajectory_rejects_incomplete_geometry(native_trajectory_values, field):
    """An incomplete pair or footprint fails before entering geometric algorithms."""
    values = deepcopy(native_trajectory_values["lateHazard"])
    values[field].pop()
    with pytest.raises(ValueError, match="coordinate pairs|complete track pairs"):
        trajectory_observations(values)


@pytest.mark.parametrize("field", ["contactAnchorIndex", "contactSegmentIndex"])
def test_contact_indices_cannot_wrap(native_trajectory_values, field):
    """A zero one-based index cannot select the last Python array entry."""
    values = deepcopy(native_trajectory_values["lateHazard"])
    values[field] -= values[field]
    with pytest.raises(ValueError, match="indices"):
        trajectory_observations(values)


@pytest.mark.parametrize("field", ["initialPositionM", "actorRelativeTrackXY"])
def test_trajectory_rejects_nonfinite_geometry(native_trajectory_values, field):
    """Nonfinite coordinates cannot enter quadrature or Shapely."""
    values = deepcopy(native_trajectory_values["lateHazard"])
    values[field][0] = float("nan")
    with pytest.raises(ValueError, match="finite"):
        trajectory_observations(values)


def test_optional_observations_and_interleaving(native_trajectory_values):
    """Absent native events remain absent and unrelated calls cannot change results."""
    source = native_trajectory_values["lateHazard"]
    original = deepcopy(source)
    first = trajectory_observations(source)
    other = trajectory_observations(native_trajectory_values["coarse"])
    repeated = trajectory_observations(source)
    assert first == repeated and source == original
    assert other["contactCollision"] == []
    assert first["completionSeconds"] == []
    assert other["completionSeconds"] == [
        native_trajectory_values["coarse"]["completionSeconds"]
    ]
    del original["completionSeconds"]
    with pytest.raises(KeyError, match="completionSeconds"):
        trajectory_observations(original)


def test_maneuver_geometry_requires_matching_snapshot(native_model):
    """A native external performance cannot substitute another source identity."""
    from opensysml.errors import AnalysisRunError
    from tools.boat_analysis.model.external_tools import execution_arguments

    arguments = execution_arguments(native_model)
    arguments["executionModelHash"] = "different-native-model"
    with pytest.raises(AnalysisRunError, match="snapshot identity differs"):
        native_model.run_analysis(
            "BlueDogRegressionManeuverGeometry::lateHazard", named_arguments=arguments
        )
