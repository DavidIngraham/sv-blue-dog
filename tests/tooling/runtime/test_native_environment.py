"""Environmental record shape, provider isolation and mission transport boundaries."""

import numpy as np
import pytest

from tools.boat_analysis.mission.environment_records import (
    configured_wake,
    surface_columns,
    wave_cache_from_columns,
)
from tools.boat_analysis.mission.native_tool import (
    configured_scene,
    performance_from_columns,
    scenario_values,
)

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "column", ["velocityXYMps", "velocityNodeCounts", "windMps", "supported"]
)
def test_wave_cache_columns_cannot_truncate(native_model, column):
    """Incomplete native nodes must not silently alter the interpolation cache."""
    values = scenario_values(
        native_model, "BlueDogRegressionEnvironmentFixtures::waveCache"
    )
    values[column] = values[column][:-1]
    with pytest.raises(ValueError):
        wave_cache_from_columns(values)


def test_wind_validity_columns_must_align(native_model):
    """A missing wind-validity flag cannot be supplied by the transport adapter."""
    values = scenario_values(
        native_model, "BlueDogRegressionEnvironmentFixtures::unsupportedWindCache"
    )
    values["validWinds"] = values["validWinds"][:-1]
    with pytest.raises(ValueError, match="one Boolean per wind node"):
        performance_from_columns(values)


def test_prescribed_surface_is_fresh_and_binds_native_observations(native_model):
    """Independent mission calls receive distinct fixed providers and fresh diagnostics."""
    identity = "BlueDogRegressionEnvironmentFixtures::waveCachedInputs"
    first, second = (configured_scene(native_model, identity) for _ in range(2))
    provider = first.keywords["surface_effects"]
    other = second.keywords["surface_effects"]
    values = scenario_values(
        native_model, "BlueDogRegressionEnvironmentFixtures::zeroDiagnostics"
    )
    speeds = scenario_values(
        native_model, "BlueDogRegressionEnvironmentFixtures::wakeQueries"
    )["querySpeedMps"]
    assert provider is not other
    assert provider.evaluate(None, None, speeds).tolist() == [
        values["outputSpeedMps"]
    ] * len(speeds)
    assert provider.diagnostics[0]["speedRetention"] == values["speedRetention"]
    provider.diagnostics[0]["speedRetention"] = "consumer mutation"
    provider.evaluate(None, None, speeds)
    other.evaluate(None, None, speeds)
    assert provider.diagnostics[0] == other.diagnostics[0]
    assert provider.diagnostics[0] is not other.diagnostics[0]


def test_wake_provider_preserves_scalar_and_array_shapes(native_model):
    """Equivalent native query values preserve scalar/array numerical transport."""
    values = scenario_values(
        native_model, "BlueDogRegressionEnvironmentFixtures::wakeQueries"
    )
    provider = configured_wake(native_model, values)
    for i, seconds in enumerate(values["querySeconds"]):
        provider.update(
            seconds,
            values["positionXYM"][2 * i : 2 * i + 2],
            values["currentXYMps"][2 * i : 2 * i + 2],
        )
        wind, heading, speed = (
            values[name][i]
            for name in ("queryWindMps", "queryHeadingDeg", "querySpeedMps")
        )
        scalar = provider.evaluate(wind, heading, speed)
        array = provider.evaluate(wind, [heading], [speed])
        assert np.ndim(scalar) == 0 and np.shape(array) == (1,)
        assert array[0] == scalar


@pytest.mark.parametrize("scenario", ["waveAdjustedInputs", "waveCachedInputs"])
def test_mission_surface_columns_preserve_actual_observations(native_model, scenario):
    """Serialize raw mission observations and reject missing aggregate data."""
    from tools.boat_analysis.mission.engine import simulate

    scene = configured_scene(
        native_model, "BlueDogRegressionEnvironmentFixtures::" + scenario
    )
    summary = simulate(*scene.arguments, **scene.keywords).surface_summary
    actual = surface_columns(summary)
    assert actual["surface_sampleSeconds"] == [
        row["seconds"] for row in summary["samples"]
    ]
    for i, value in zip(
        actual["surface_clearanceSampleIndices"],
        actual["surface_sampleWingClearanceM"],
        strict=True,
    ):
        assert value == summary["samples"][i - 1]["minimumWingClearanceM"]
    for name in (
        "maximumSignificantHeightM",
        "maximumAddedResistanceN",
        "minimumSpeedRetention",
    ):
        assert actual["surface_" + name] == [summary[name]]
        incomplete = summary.copy()
        del incomplete[name]
        with pytest.raises(KeyError, match=name):
            surface_columns(incomplete)
    assert all(value == [] for value in surface_columns({}).values())
