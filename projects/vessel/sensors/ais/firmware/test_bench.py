"""Negative controls for the independent N1 bench fixture protocol."""

import pytest
from projects.vessel.sensors.ais.analysis.bench import rehearsal, validate


@pytest.mark.parametrize(
    "bad",
    [
        {"id": "stale"},
        {"overruns": 1},
        {"buffers": 8},
        {"mean_current_mA": None},
        {"mean_voltage_V": float("nan")},
        {"max_latency_us": 4096},
        {"frames": ["a", "a"]},
        {"running": "stale"},
        {"sha256": "different"},
    ],
)
def test_capture(bad):
    """Bad timing, identity or missing readings must stop a capture."""
    req = dict(
        op="capture", id="abc", buffers=9, expected=["a"], baseline="A", sha256="x"
    )
    receipt = rehearsal(req)
    validate(req, receipt)
    with pytest.raises(ValueError):
        validate(req, receipt | bad)


@pytest.mark.parametrize(
    "bad",
    [
        {"epoch": 1},
        {"power_lost": False},
        {"phase": "selector_body"},
        {"running": "B"},
        {"fresh_report": False},
        {"host_disconnected": False},
    ],
)
def test_cut(bad):
    """A response alone cannot establish local recovery."""
    req = dict(op="cut", id="abc", phase="trial", prior_epoch=1, baseline="A")
    receipt = rehearsal(req)
    validate(req, receipt)
    with pytest.raises(ValueError):
        validate(req, receipt | bad)
