"""Perception API validity and publication transport; scenarios execute in SysML."""

from dataclasses import replace

import pytest

from tools.boat_analysis.mission.perception_native_tool import configured_observations


@pytest.mark.parametrize(
    "field,value",
    [
        ("latency_s", -1),
        ("miss_probability", 1.1),
        ("period_s", 0),
        ("error_m", float("nan")),
    ],
)
def test_invalid_envelope_rejected(native_model, field, value):
    """Reject nonphysical numeric API values, including NaN outside SysML Real."""
    baseline = configured_observations(
        native_model, "BlueDogRegressionPerceptionTool::baselineEnvelope"
    ).envelope
    with pytest.raises(ValueError):
        replace(baseline, **{field: value})
