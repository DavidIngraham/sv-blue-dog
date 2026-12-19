"""PD1 charge input and cell packaging checks for the selected H1 deck."""

from types import SimpleNamespace
import numpy as np
import pytest

from projects.hull.analysis import deck_cells as study


@pytest.fixture(scope="module")
def inputs():
    """Reuse the native H1 load."""
    return study.design()


def test_fit_and_pack(inputs):
    """Check bare-cell fit and reject a gap that leaves no seal space."""
    _, _, d, _ = inputs
    stock = study.layout(d)
    assert stock["edgeM"] == pytest.approx(0.00265)
    assert stock["endM"] == pytest.approx(0.0125)
    assert stock["arrayW"] == pytest.approx(20.16)
    assert d.highVoltage == pytest.approx(16.8)
    with pytest.raises(ValueError):
        study.layout(SimpleNamespace(**(vars(d) | dict(gapM=0.003))))


def test_charger_floor(inputs):
    """A single stock section cannot start at its peak. A pair has no hot margin."""
    _, _, d, _ = inputs
    fit = study.layout(d)
    light = np.full((1, 2, 4, 4), 1000.0)
    assert study.power(light, d, fit, 1, 1)[0] == 0
    assert study.power(light, d, fit, 2, 1)[0] == pytest.approx(20.16 * 0.99)
    assert study.power(light, d, fit, 2, d.hotFraction)[0] > 0
    assert study.power(light, d, fit, 2, d.hotFraction - 0.001)[0] == 0
    assert study.power(light, d, fit, 4, d.hotFraction)[0] > 0
    light[0, 0, 0, 0] = np.nan
    with pytest.raises(ValueError):
        study.power(light, d, fit, 2, 1)


def test_local_shadow(inputs):
    """One blocked stock section costs both members of a pair below the bypass threshold."""
    _, _, d, _ = inputs
    for narrow, links, retained in [(False, 2, 0.75), (True, 1, 0.875)]:
        fit = study.layout(d, narrow)
        light = np.full((1, 2, 4, fit["cells"]), 1000.0)
        baseline = study.power(light, d, fit, links, 1)[0]
        light[0, 0, 0] = 0
        assert study.power(light, d, fit, links, 1)[0] == pytest.approx(
            baseline * retained
        )
        assert study.power(light * 0, d, fit, links, 1)[0] == 0


def test_tack_and_grid(inputs):
    """Keep the two sides distinct and preserve diffuse light through a shadow."""
    p, c, d, _ = inputs
    _, w = study.solar.weather()
    day = SimpleNamespace(**{k: v[24 * 175 : 24 * 176] for k, v in vars(w).items()})
    light = study.irradiance(p, c, d, day, study.layout(d), 1, 2)
    assert light.shape == (24, 2, 4, 4)
    assert np.all(light >= day.diffuse[:, None, None, None] - 1e-8)
    assert np.all(light <= (day.diffuse + day.direct)[:, None, None, None])
    assert np.any(light[:, 0] != light[:, 1])
