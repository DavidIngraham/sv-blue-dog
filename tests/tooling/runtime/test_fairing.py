"""Load path, fault and service boundaries for the H1 port instrument."""

import pytest
from tools.boat_analysis.geometry import fairing, science_hull
from tools.boat_analysis.science import science_model
from tools.boat_analysis.model.runtime import scalar_calculation


@pytest.fixture(scope="module")
def study():
    """Bind H1, C1 and F1 from the same native science configuration."""
    p, c, d, loads, _ = fairing.inputs()
    return p, c, d, loads, science_hull.evaluate(p)


def test_clearances_and_loads(study):
    """Keep the shoulder lever separate from the local clamp load distribution."""
    row = fairing.screen(*study)
    assert row["marginsMm"]["glass"] == pytest.approx(5)
    assert row["marginsMm"]["dryTray"] == pytest.approx(7)
    assert row["marginsMm"]["insertToCup"] == pytest.approx(0.5)
    assert row["portFaceDepthMm"] == pytest.approx(83.8, abs=0.1)
    assert row["ballastOnly"]["rootNm"] == pytest.approx(72.23, abs=0.01)
    assert row["attachment"]["F1-pins"]["unresolvedPeelNm"] == pytest.approx(2.4)
    assert row["attachment"]["F1-six"]["minN"] < 0
    base = row["attachment"]["F1"]
    assert 2 * (base["peakN"] + base["minN"]) == pytest.approx(100)
    p, c, d, loads, r = study
    changed = fairing.screen(p, c, d, loads | dict(transverseFactor=1), r)
    assert changed["ballastOnly"]["rootNm"] == pytest.approx(
        row["ballastOnly"]["rootNm"] / 3
    )
    assert changed["attachment"] == row["attachment"]


@pytest.mark.parametrize(
    "change",
    [
        dict(withdrawal=80),
        dict(shoeHeight=26),
        dict(bossWidth=13),
        dict(blindDepth=16),
        dict(centreZ=-114),
        dict(reveal=0),
        dict(bore=3),
        dict(headerLength=25),
        dict(shoeLength=float("nan")),
    ],
)
def test_bad_service_dimensions(study, change):
    """Reject trapped, zero-clearance and leaking geometry before issuing CAD."""
    p, c, d, loads, r = study
    with pytest.raises(ValueError):
        fairing.screen(p, c, d | change, loads, r)


def test_blank_and_failed_seal_inhibit():
    """A blank can pass a leak check but must never enable acquisition."""
    m = science_model()

    def ready(flags):
        return scalar_calculation(m, "BlueDogFairing::FitForService", arguments=flags)

    assert ready([True] * 6)
    for i in range(6):
        flags = [True] * 6
        flags[i] = False
        assert not ready(flags)
    assert not ready([False, False, True, True, True, False])
