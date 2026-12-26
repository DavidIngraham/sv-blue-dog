"""Check comparisons between the progress-aware and sail-assisted pilots."""

import pytest

from studies.steering.assist_score import FLOW_DRAWS, check_pair, effects, summarize
from .test_swell_progress import leg


def measurement(**values):
    """Return a synthetic assisted leg with one pending moment comparison."""
    return (
        leg(
            mode="assist",
            windMps=10,
            input="assisted",
            requests=3,
            early=1,
            exposed=1,
            slow=2,
            backing=1,
            helpful=2,
            observed=2,
            aligned=1,
            byMode={"Tack": 1, "Jibe": 2, "Sail": 0},
            firstAssist={"time_s": 0.4, "wet": 0.5, "required_nm": 0.3, "gap_nm": 0.2},
            wetError=0.2,
            helmError=0.4,
            sailError=0.6,
            gapSum=1.5,
        )
        | values
    )


def test_queued_predictions_are_excluded_and_changes_are_paired():
    """A later intervention does not resolve a forecast past the stop."""
    lost = measurement(terminal="knockdown", knockdownMs=20_000)
    gain = measurement()
    result = effects(
        [(leg(terminal="Turn", mode="progress"), gain), (leg(mode="progress"), lost)]
    )
    assert result["gained"] == result["lost"] == 1
    assert result["newKnockdowns"] == 1
    assert result["forecastAligned"] == pytest.approx(2 / 3)
    assert result["plantAligned"] == 0.5
    assert result["sailMAENm"] == pytest.approx(0.3)
    assert result["wetMAE"] == pytest.approx(0.1)
    assert result["byMode"] == {"Sail": 0, "Tack": 2, "Jibe": 4}


def test_checks_reject_wrong_pairs_and_inconsistent_telemetry():
    """Exclude stale controls, counting a forecast twice and unknown immersion."""
    grid = {"progress": {"observeS": 300}}
    base = leg(mode="progress", requests=0, windMps=10)
    trial = measurement()
    check_pair(base, trial, grid, True)
    for bad in (
        {"windMps": 12},
        {"seed": 321},
        {"observed": 4},
        {"aligned": 3},
        {"early": 4},
        {"wetError": float("nan")},
        {"paired": "other"},
    ):
        with pytest.raises(AssertionError):
            check_pair(base, trial | bad, grid, True)
    with pytest.raises(AssertionError):
        check_pair(base | {"draw": 1295}, trial | {"draw": 1295}, grid, False)


def test_followup_draws_stay_out_of_the_repeated_cohort():
    """Reused phases and unused phases require distinct denominators."""
    pairs = [
        (leg(mode="progress", draw=i), measurement(draw=i))
        for i in [1295, 1406, 1517, 1628]
    ]
    groups = summarize(pairs, FLOW_DRAWS)
    assert groups["prior"]["total"]["assist"]["departures"] == 2
    assert groups["new"]["total"]["assist"]["departures"] == 2
    assert groups["all"]["total"]["assist"]["departures"] == 4
    with pytest.raises(AssertionError):
        check_pair(
            leg(mode="progress", draw=1517, windMps=10),
            measurement(draw=1517),
            {"progress": {"observeS": 300}},
            False,
            FLOW_DRAWS,
        )
