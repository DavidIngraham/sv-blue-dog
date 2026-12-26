"""Regression checks for the isolated, matched moment measurements."""

from copy import deepcopy

import pytest

from studies.steering.moment_score import (
    diagnostics,
    read_rows,
    paired_draws,
    verify_checks,
)


def branch():
    """One reversal with its second checkpoint censored at a stop."""
    data = dict(count=1, travel=0, replan=0, lag=2)
    for name in ("new", "old"):
        data.update(
            {name + k: v for k, v in dict(Force=2, Shaft=1, Total=1, Sign=1).items()}
        )
    return dict(
        requests=1, checks={"100/sail/reverse": data, "100/rudder/other": data.copy()}
    )


def test_held_differences_can_cancel_and_late_outcomes_are_missing():
    """Absolute shaft and load errors cannot be treated as additive shares."""
    row = branch()
    verify_checks(row)
    other = deepcopy(row)
    sail = other["checks"]["100/sail/reverse"]
    sail["newTotal"] = 3
    other["checks"]["100/sail/other"] = other["checks"].pop("100/sail/reverse")
    verify_checks(other)
    output = diagnostics([row, other])
    assert output["100/sail/all"]["newTotal"] == 2
    assert output["100/sail/other"]["newTotal"] == 3
    assert output["100/sail/reverse"]["count"] == 1
    assert "600/sail/all" not in output


def test_bad_branch_order_or_impossible_moments_are_rejected():
    """Check alignment before the second command, chronology and missing axes."""
    for changes in (
        {"travel": 0.1},
        {"newSign": 2},
        {"oldTotal": 4},
        {"newForce": float("nan")},
    ):
        row = branch()
        row["checks"]["100/rudder/other"].update(changes)
        with pytest.raises(AssertionError):
            verify_checks(row)
    row = branch()
    del row["checks"]["100/sail/reverse"]
    with pytest.raises(AssertionError):
        verify_checks(row)


def test_stale_branch_cannot_enter_current_comparison(monkeypatch, tmp_path):
    """Reused worker outputs must match the executing simulator."""
    monkeypatch.setattr("studies.steering.moment_score.OUT", tmp_path)
    (tmp_path / "paired-0.json").write_text('{"identity":{"solver":"old"},"rows":[]}')
    with pytest.raises(AssertionError):
        read_rows("paired", {"solver": "current"})


def test_draw_requires_all_sites_and_pools_their_exposure():
    """A short stop and a long leg must carry their actual time in the denominator."""
    from .test_swell_progress import leg

    pairs = [
        (
            leg(wind="swell", site=str(i), draw=31, ms=10000, controlMs=5000),
            leg(
                wind="swell",
                site=str(i),
                draw=31,
                ms=10000 if i else 1000,
                controlMs=5000 if i else 1000,
            ),
        )
        for i in range(6)
    ]
    draw = paired_draws(pairs)["swell"][0]
    assert draw["control"] == pytest.approx(26000 / 51000)
    assert draw["change"] == pytest.approx(26000 / 51000 - 0.5)
    with pytest.raises(AssertionError):
        paired_draws(pairs[:-1])
    with pytest.raises(AssertionError):
        paired_draws(pairs[:-1] + pairs[:1])
