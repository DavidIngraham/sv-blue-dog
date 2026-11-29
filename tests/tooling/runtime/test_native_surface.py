"""Transport and call isolation at the native sea/wake execution boundary."""

from types import SimpleNamespace

import pytest

from tools.boat_analysis.environment import surface
from tools.boat_analysis.model.runtime import numerical_value

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(
    "column", ["rowCounts", "heightsM", "periodsS", "directionsDeg"]
)
def test_sea_columns_cannot_truncate(native_model, column):
    """Malformed native response columns cannot silently drop hourly components."""
    values = numerical_value(
        native_model.execute_action("BlueDogRegressionSurfaceState::reversal::actual")
    )
    values[column].append(None)
    with pytest.raises(ValueError, match="counts and component columns must align"):
        surface.sea_rows(values)


def test_sea_history_binds_fresh_native_observations(native_model, monkeypatch):
    """Separate histories bind their own weather, leaving recurrence to SysML."""
    values = [
        native_model.execute_action(
            "BlueDogRegressionSurfaceState::" + name + "::actual"
        )
        for name in ("reversal", "constantDirection", "emptyWeather")
    ]
    calls = []

    def invoke(model, name, *, inputs):
        calls.append((model, name, inputs.copy()))
        return values[len(calls) - 1]

    monkeypatch.setattr(surface, "action_outputs", invoke)
    for row in values:
        weather = SimpleNamespace(
            rows=[
                SimpleNamespace(wind_mps=speed, wind_from_deg=direction)
                for speed, direction in zip(
                    row["windSpeedMps"], row["windFromDeg"], strict=True
                )
            ]
        )
        history = surface.SeaHistory(
            weather, [row["fetchM"], row["growthHours"]], gravity=row["gravityMps2"]
        )
        assert [len(components) for components in history.rows] == row["rowCounts"]
        assert calls[-1][0] is native_model
        assert calls[-1][1] == surface.EXECUTION + "SeaHistory"
        assert calls[-1][2]["windSpeedMps"] == row["windSpeedMps"]
        assert calls[-1][2]["windFromDeg"] == row["windFromDeg"]
    assert calls[0][2] is not calls[1][2]


@pytest.mark.parametrize(
    "first,second", [("reversal", "constantDirection"), ("wakeAtStart", "wakeAtEnd")]
)
def test_surface_native_scheduling_and_interleaving(native_model, first, second):
    """Native histories remain isolated under declared and reverse scheduling."""
    names = [
        "BlueDogRegressionSurfaceState::" + name + "::actual"
        for name in (first, second)
    ]
    original = native_model.execute_action(names[0], schedule="declared")
    other = native_model.execute_action(names[1], schedule="reverse")
    assert native_model.execute_action(names[0], schedule="reverse") == original
    assert native_model.execute_action(names[1], schedule="declared") == other
