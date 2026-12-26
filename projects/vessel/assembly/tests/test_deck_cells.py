"""PD1 input and cell packaging on PV2, with a separate PV1 geometry control."""

import json
from types import SimpleNamespace
import numpy as np
import pytest

from projects.vessel.assembly.analysis import deck_cells as study, pv1, pv2


@pytest.fixture(scope="module")
def design():
    """Read the active geometry and cut study from the same native load."""
    return study.design()


@pytest.fixture(scope="module", params=["PV1", "PV2"])
def inputs(design, request):
    """Exercise today's cell and charger model on both recorded deck envelopes."""
    p, c, d, _ = design
    old = request.param == "PV1"
    folder = pv1.CAD if old else pv2.CAD
    a = json.loads((folder / "comparison.json").read_bytes())["design"]
    assert a["arrayId"] == request.param
    if old:
        # Only the historical arm substitutes the original carrier dimensions.
        d = SimpleNamespace(
            **(
                vars(d)
                | dict(
                    perSide=a["perSide"],
                    sectionLengthM=a["sectionM"],
                    sectionWidthM=a["widthM"],
                )
            )
        )
        length = a["sectionM"] * a["perSide"]
        c = SimpleNamespace(
            **(
                vars(c)
                | dict(
                    deckLength=length,
                    deckWidth=a["widthM"],
                    innerY=a["innerM"],
                    deckCenterX=a["aftM"] + length / 2,
                )
            )
        )
    assert d.perSide == a["perSide"] == (4 if old else 6)
    assert d.sectionLengthM == pytest.approx(a["sectionM"])
    assert d.sectionWidthM == pytest.approx(a["widthM"])
    assert c.deckLength == pytest.approx(d.sectionLengthM * d.perSide)
    assert c.deckCenterX - c.deckLength / 2 == pytest.approx(a["aftM"])
    assert c.innerY == pytest.approx(a["innerM"])
    return p, c, d, a


def test_fit_and_pack(inputs):
    """Check bare-cell fit and reject a gap that leaves no seal space."""
    _, _, d, a = inputs
    old = a["arrayId"] == "PV1"
    stock = study.layout(d)
    narrow = study.layout(d, True)
    assert stock["cells"] == 4
    assert stock["edgeM"] == pytest.approx(0.00265 if old else 0.00065)
    assert stock["endM"] == pytest.approx(0.0125 if old else 0.0025)
    assert stock["arrayW"] == pytest.approx(20.16 if old else 30.24)
    assert narrow["cells"] == a["cellsInSeries"] == 12
    assert narrow["edgeM"] == pytest.approx(0.00475 if old else 0.00275)
    assert narrow["endM"] == stock["endM"]
    assert narrow["arrayW"] == pytest.approx(a["peakW"])
    assert narrow["sectionV"] * d.hotFraction - d.blockingV == pytest.approx(a["hotV"])
    assert d.highVoltage == pytest.approx(16.8)
    with pytest.raises(ValueError):
        study.layout(SimpleNamespace(**(vars(d) | dict(gapM=0.003))))


def test_charger_floor(inputs):
    """A single stock section cannot start at its peak. A pair has no hot margin."""
    _, _, d, _ = inputs
    fit = study.layout(d)
    light = np.full((1, 2, d.perSide, fit["cells"]), 1000.0)
    assert study.power(light, d, fit, 1, 1)[0] == 0
    assert study.power(light, d, fit, 2, 1)[0] == pytest.approx(fit["arrayW"] * 0.99)
    assert study.power(light, d, fit, 2, d.hotFraction)[0] > 0
    assert study.power(light, d, fit, 2, d.hotFraction - 0.001)[0] == 0
    assert study.power(light, d, fit, d.perSide, d.hotFraction)[0] > 0
    if d.perSide == 6:
        with pytest.raises(ValueError, match="grouping"):
            study.power(light, d, fit, 4, d.hotFraction)
    light[0, 0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        study.power(light, d, fit, 2, 1)


def test_local_shadow(inputs):
    """One blocked stock section costs both members of a pair below the bypass threshold."""
    _, _, d, _ = inputs
    for narrow, links in [(False, 2), (True, 1)]:
        fit = study.layout(d, narrow)
        light = np.full((1, 2, d.perSide, fit["cells"]), 1000.0)
        baseline = study.power(light, d, fit, links, 1)[0]
        assert baseline > 0
        assert study.power(light, d, fit, links, d.hotFraction)[0] > 0
        light[0, 0, 0] = 0
        retained = 1 - links / (2 * d.perSide)
        assert study.power(light, d, fit, links, 1)[0] == pytest.approx(
            baseline * retained
        )
        assert study.power(light * 0, d, fit, links, 1)[0] == 0


@pytest.mark.parametrize("narrow", [False, True])
def test_tack_and_grid(inputs, narrow):
    """Keep the two sides distinct and preserve diffuse light through a shadow."""
    p, c, d, _ = inputs
    _, w = study.solar.weather()
    day = SimpleNamespace(**{k: v[24 * 175 : 24 * 176] for k, v in vars(w).items()})
    fit = study.layout(d, narrow)
    light = study.irradiance(p, c, d, day, fit, 1, 2)
    assert light.shape == (24, 2, d.perSide, 12 if narrow else 4)
    assert np.all(light >= day.diffuse[:, None, None, None] - 1e-8)
    assert np.all(light <= (day.diffuse + day.direct)[:, None, None, None])
    assert np.any(light[:, 0] != light[:, 1])
