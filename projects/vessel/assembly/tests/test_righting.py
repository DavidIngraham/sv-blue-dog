"""Independent checks of the partially submerged volumes and stability signs."""

import numpy as np
import pytest

from projects.vessel.assembly.analysis import flood, righting as hydro
from tools.boat_analysis.geometry import chassis, science_hull


@pytest.fixture(scope="module")
def candidate():
    """Read H1 through the same native configuration as the CAD driver."""
    p, _ = science_hull.baseline()
    return dict(inputs=p, chassis=chassis.inputs(), geometry=science_hull.evaluate(p))


def test_clipping_and_principal_slopes():
    """Exactly half a cube has a known centroid and waterplane inertia."""
    cube = hydro.Body(
        hydro.loft(
            [
                [[x, y, z] for x, y in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
                for z in (-1, 1)
            ]
        )
    )
    assert cube.volume == pytest.approx(8)
    for n in np.eye(3):
        wet, lo, hi = cube.plane(n)
        assert wet(lo) == pytest.approx(0)
        assert wet(hi) == pytest.approx(8)
        vol, m = wet(0, True)
        assert vol == pytest.approx(4)
        assert m == pytest.approx(-2 * n)
    wet, _, _ = cube.plane(np.ones(3) / np.sqrt(3))
    assert wet(0) == pytest.approx(4)
    for z in (-0.4, 0.0):
        (row,) = hydro.equilibria(
            cube, 4, np.array([0, 0, z]), [np.array([0.0, 0.0, 1.0])]
        )
        assert row["principalSlopesM"] == pytest.approx(
            [-0.5 + 1 / 3 - z] * 2, abs=1e-6
        )
        assert row["stable"] == (z < 0)


def test_waterplane_and_boundary_loss(candidate):
    """Cross-check longitudinal quadrature and ensure failures get no fictitious trim."""
    pieces = hydro.surfaces(candidate, 3)
    for loss in ("openKeel", "openSteering"):
        row = hydro.sweep(candidate, pieces, loss, "vented", [0, 1, 180])
        assert row["excessL"] < 0 and "curve" not in row
    reference = flood.screen(candidate, candidate["chassis"]["capTop"], 32)
    a = hydro.sweep(candidate, pieces, "main", "vented", [0, 1, 60, 90, 179, 180])
    assert a["bowMm"] == pytest.approx(reference["bowMm"], abs=0.7)
    assert a["sternMm"] == pytest.approx(reference["sternMm"], abs=0.7)
    assert a["fullL"] == pytest.approx(reference["enclosedL"], abs=0.06)
    assert a["uprightSlopeM"] > 0
    assert not a["invertedStable"]
    assert a["curve"][0]["gzM"] == pytest.approx(0, abs=1e-8)
    assert a["curve"][2]["gzM"] > 0
    other = hydro.sweep(candidate, pieces, "main", "vented", [0, -1, -60])
    assert other["curve"][2]["gzM"] == pytest.approx(-a["curve"][2]["gzM"], abs=1e-7)
    heavier = hydro.sweep(candidate, pieces, "main", "retained", [0, 1])
    assert heavier["bowMm"] < a["bowMm"]
    assert heavier["uprightSlopeM"] < a["uprightSlopeM"]
