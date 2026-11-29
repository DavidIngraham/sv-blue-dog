"""Shape and source-identity checks for the external encounter geometry boundary."""

import pytest

from tools.boat_analysis.mission.geometry_native_tool import encounter_observations
from tools.boat_analysis.mission.native_tool import scenario_values

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "field", ["previousM", "endpointsXY", "dimensionsM", "startSeconds"]
)
def test_geometry_boundary_rejects_incomplete_arrays(native_model, field):
    """Dropping a native value must fail instead of silently truncating geometry."""
    values = scenario_values(
        native_model, "BlueDogRegressionTrafficGeometry::fastCrossingInputs"
    )
    values[field] = values[field][:-1]
    with pytest.raises(
        ValueError, match="complete coordinates, dimensions, times and actors"
    ):
        encounter_observations(values)


@pytest.mark.parametrize("field", ["intervalSeconds", "forecastSeconds"])
def test_geometry_boundary_rejects_zero_time_interval(native_model, field):
    """An empty numerical interval cannot enter division or extrapolation."""
    values = scenario_values(
        native_model, "BlueDogRegressionTrafficGeometry::fastCrossingInputs"
    )
    values[field] -= values[field]
    with pytest.raises(ValueError, match="time intervals must be positive"):
        encounter_observations(values)


def test_geometry_performance_propagates_source_identity_failure(native_model):
    """The native performance must reject geometry for a different source identity."""
    from opensysml.errors import AnalysisRunError
    from tools.boat_analysis.model.external_tools import execution_arguments

    arguments = execution_arguments(native_model)
    arguments["executionModelHash"] = "different-native-model"
    with pytest.raises(AnalysisRunError, match="snapshot identity differs"):
        native_model.run_analysis(
            "BlueDogRegressionTrafficGeometry::fastCrossing", named_arguments=arguments
        )
