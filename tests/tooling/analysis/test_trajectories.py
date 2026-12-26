import pytest
from tools.boat_analysis.environment.trajectories import WeatherHistory


PARAMETERS = "BlueDogMonitoringConfiguration::ReferenceConditions"


@pytest.fixture(scope="module")
def parameters():
    """Read the synthetic weather vector from the identified native fixture."""
    from tools.boat_analysis.model.runtime import analysis_values

    return analysis_values(PARAMETERS)["weather"]


def test_seed_reproduces_history_and_longer_run_preserves_prefix(parameters):
    short = WeatherHistory(parameters, 48, 123)
    repeat = WeatherHistory(parameters, 48, 123)
    long = WeatherHistory(parameters, 240, 123)
    assert short.rows == repeat.rows == long.rows[:49]
    assert short.rows != WeatherHistory(parameters, 48, 124).rows
