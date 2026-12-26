"""H1 photovoltaic sensitivity checks. No installed performance inference."""

from types import SimpleNamespace

import numpy as np
import pytest

from projects.vessel.assembly.analysis import solar


@pytest.fixture(scope="module")
def trial():
    """Load the same science configuration as the chronological screen."""
    p, c, _ = solar.inputs()
    return p, c, solar.geometry(p, c)


def test_no_generation(trial):
    """No harvest reproduces the native sail and assisted deficits, without charger load."""
    p, c, g = trial
    dates, w = solar.weather()
    for assist, short in [(False, c.minimumDailyWh), (True, c.assistMinimumDailyWh)]:
        result = solar.run(c, dates, w, 0, np.zeros_like(w.direct), assist=assist)
        assert result["all"]["worstWh"] == pytest.approx(-short * c.days)
        assert result["all"]["clear"] == 0
        assert result["all"]["starts"] == len(dates) - c.days + 1
    assert g["edgeM"] > 0
    with pytest.raises(ValueError):
        solar.geometry(p, SimpleNamespace(**(vars(c) | {"innerY": 0})))


def test_reserve_order():
    """Spilled energy and later recharge cannot rescue an earlier reserve breach."""
    assert solar.headroom(np.array([5, -4, 5]), 4, 3)[0] == 0
    assert solar.headroom(np.array([-2, 5, -2]), 4, 3)[0] == 2
    assert solar.headroom(np.array([-5, 10, 0]), 4, 3)[0] == -1
    with pytest.raises(ValueError):
        solar.headroom(np.array([1, np.nan]), 4, 2)


def test_moving_shadow(trial):
    """A ray through the pivot hits both bodies. A receding ray misses."""
    _, c, g = trial
    for mask in solar.shadows(
        np.array([-0.4, -0.4]), np.zeros(2), np.array([0.8, -0.8]), np.zeros(2), c, g
    ):
        assert mask.tolist() == [True, False]


def test_voltage_and_bypass(trial):
    """Match uniform panels. A shaded substring can make independent maxima worthwhile."""
    _, c, _ = trial
    cells = np.ones((1, 2, c.cells))
    matched = solar.curves(cells, c)
    assert solar.track(matched, [[0, 1]])[0] == pytest.approx(2)
    cells[0, 0, 0] = 0
    curves = solar.curves(cells, c)
    assert curves[0, 0, -1] == 0
    assert 1 < solar.track(curves, [[0, 1]])[0] < solar.track(curves, [[0], [1]])[0] < 2
    assert solar.track(solar.curves(0 * cells, c), [[0, 1]])[0] == 0


def test_shadow_and_channel_order(trial):
    """Available photovoltaic power before controller cost must respect physical bounds."""
    p, c, _ = trial
    _, w = solar.weather()
    week = SimpleNamespace(**{k: v[24 * 170 : 24 * 177] for k, v in vars(w).items()})
    arms, shade = solar.simulate(p, c, week, 2)
    assert 0 < shade[0] <= shade[2] < 1
    for a, b in zip(
        ["noBypass", "1", "2", "each", "ideal"], ["1", "2", "each", "ideal", "clear"]
    ):
        assert np.all(arms["D4/" + a][1] <= arms["D4/" + b][1] + 1e-10)
    assert np.allclose(arms["W2/1"][1], arms["W2/2"][1])
    assert np.allclose(arms["D4W2/2"][1], arms["D4/1"][1] + arms["W2/1"][1])
