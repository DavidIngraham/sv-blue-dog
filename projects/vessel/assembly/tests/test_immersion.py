"""HAB-01A envelope and both-tack immersion screens for the H1 sail parent."""

import numpy as np
import pytest

from projects.vessel.assembly.analysis import immersion


def test_plane_and_sight_path():
    """A point at the plane has no cover. Only uphill projection costs cover."""
    point = np.zeros((1, 3))
    points = (point, point, point)
    row = dict(pitchDeg=0, rollDeg=30, levelM=0)
    assert immersion.coverage(row, points, 50)["path"] == pytest.approx(-25)
    assert immersion.coverage(row | dict(rollDeg=-30), points, 50)["path"] == 0
    assert immersion.coverage(row | dict(levelM=0.025), points, 50)[
        "path"
    ] == pytest.approx(0)
    with pytest.raises(ValueError, match="leaves the hull"):
        immersion.stations(
            lambda x, z: np.zeros_like(x),
            dict(centreX=0, centreZ=0, opticSide=14),
            immersion.TRIAL,
        )


def test_h1_immersion():
    """Check upright depth, loss before centre emergence and mirrored disk cover."""
    result = immersion.study()
    r = {row["rollDeg"]: row for row in result["coverMm"]}
    assert result["diagonalMm"] < min(
        result["trialMm"][k] for k in ("triluxLength", "cFluorLength")
    )
    assert result["maxChangeMm"] < 0.2
    assert r[0]["centre"] == pytest.approx(83.8, abs=0.1)
    assert r[0]["edge"] == pytest.approx(76.8, abs=0.1)
    assert r[30]["path"] < 0 < r[30]["edge"] < 25
    assert r[40]["edge"] < 0 < r[40]["centre"]
    assert r[45]["centre"] < 0 < r[-45]["edge"]
    assert r[45]["lowerPath"] < 50 < r[45]["lowerEdge"]
    assert result["portLimitZmm"][45] < result["trialMm"]["deeperZ"]
    for angle in range(0, 61, 5):
        assert r[angle]["aftDisk"] == pytest.approx(r[-angle]["aftDisk"], abs=0.01)
