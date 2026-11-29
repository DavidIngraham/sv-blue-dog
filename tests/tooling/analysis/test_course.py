"""Gate crossings and actual chart coverage, independent of route controller."""

import pytest
from shapely.geometry import LineString

from tools.boat_analysis.environment.course import (
    LocalFrame,
    marker_gate,
    crossing_direction,
)


def test_finite_directed_gate_crossing():
    gate = LineString([(0, 0), (0, 100)])
    assert crossing_direction(gate, (-10, 50), (10, 50)) == -1
    assert crossing_direction(gate, (10, 50), (-10, 50)) == 1
    assert crossing_direction(gate, (-10, 150), (10, 150)) == 0
    assert crossing_direction(gate, (-10, 50), (0, 50)) == 0
    assert crossing_direction(gate, (0, 20), (0, 60)) == 0


def test_frame_round_trip_and_offset():
    frame = LocalFrame()
    xy = frame.project(-121.9105283, 45.655125)
    assert frame.unproject(*xy) == pytest.approx((-121.9105283, 45.655125))
    assert marker_gate((-121.91, 45.65, 135, 80, 220)).length == pytest.approx(140)
    with pytest.raises(ValueError):
        marker_gate((-121.91, 45.65, 135, 220, 80))
