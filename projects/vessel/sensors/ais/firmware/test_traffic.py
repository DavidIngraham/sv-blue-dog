"""Boundary and paired comparisons for the AIS encounter screen."""

import numpy as np
from projects.vessel.sensors.ais.analysis.traffic import SECOND, batch, interference, metrics, schedule


def test_overlapping_slots():
    """A 60 dB gap matters only on overlap, with a separate recovery case."""
    times = np.array([8, 7, 7, 10, 10])
    free, gap, previous = interference(
        times, np.array([1, 0, 1, 1, 1]), np.array([0, 60, 0, 1, 2])
    )
    assert free.tolist() == [True, True, True, False, False]
    assert gap.tolist() == [-np.inf, -60, 60, -np.inf, -np.inf]
    assert previous.tolist() == [60, -np.inf, -np.inf, -np.inf, -np.inf]


def test_freshness():
    """Charge the beginning, between-report gap, tail and unseen target only once."""
    first, second, old = metrics(
        np.array([0, 0, 0, 1, 2]),
        np.array([75, 110, 150, 30, 40]) * SECOND,
        np.array([True, False, True, True, False]),
        np.array([120, 45, 90]) * SECOND,
        np.ones(3, bool),
    )
    assert first.tolist() == [75, 30, np.inf]
    assert second.tolist() == [150, np.inf, np.inf]
    assert old.tolist() == [60, 0, 120]


def test_reuse_and_channel_alternation():
    """Check repeated A reservations and the dimensions of a transit."""
    _, _, _, track, elapsed, _, ch, d, _ = schedule(
        np.random.default_rng(7), [1, 0, 0, 0, 0], [3.5] * 5, 100
    )
    assert d.min() >= 100 and d.max() <= 10000
    assert np.all(ch[1:][np.diff(track) == 0] != ch[:-1][np.diff(track) == 0])
    assert elapsed[6] - elapsed[0] == 2250


def test_matched_and_empty():
    """No cross-channel penalty must give identical acquisition and gaps."""
    args = ([4] * 5, 50, 3, [[1] * 6] * 2, [0.3, 0.9, 0.99])
    assert not batch(32, [0] * 5, *args)
    row = batch(32, [0.1] * 5, *args)
    assert row["transits"] > 0
    assert row["lean_received"] == row["dual_received"]
    assert row["lean_extra_stale"] == row["lean_delayed"] == 0
    assert row["blackout_lost"] <= row["opposite"]
