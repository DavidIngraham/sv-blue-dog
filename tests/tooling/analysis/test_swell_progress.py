"""Regression checks for exposure, censoring and matched turn decisions."""

from copy import deepcopy

import pytest

from studies.steering.progress_score import measures, validate_pair


def leg(**changes):
    """Minimal 20 s recording with a single acquisition and no later loss."""
    return (
        dict(
            ms=20_000,
            wind="swell",
            site="Test",
            draw=407,
            hsM=0.2,
            east=10,
            driveWh=0.01,
            peakDeg=8,
            marginWh=20,
            controlMs=10_000,
            speedMs=11_000,
            headingMs=12_000,
            heelMs=13_000,
            enabledMs=15_000,
            acquiredMs=3_000,
            recoveryMs=[],
            openRecoveryMs=None,
            terminal="finish",
            fault=None,
            knockdownMs=None,
            windGapMs=0,
            navGapMs=0,
            extensions=[],
            turnChecks=[],
            input="base",
            paired="base",
            seed=40,
            mode="fixed",
        )
        | changes
    )


def test_exposure_and_censoring_are_independent():
    """Do not average speeds across unequal exposures or count censored legs as stops."""
    slow = leg(
        ms=40_000, east=-1, terminal="timeout", recoveryMs=[5000], openRecoveryMs=9000
    )
    result = measures([leg(), slow])
    assert result["controlFraction"] == pytest.approx(1 / 3)
    assert result["vmgMps"] == pytest.approx(0.15)
    assert result["driveJPerM"] == pytest.approx(8)
    assert result["noProgress"] == 1
    assert result["recoveryFraction"] == 0.5
    assert result["recoveryMedianS"] == 5
    assert (result["arrivals"], result["open"], result["stops"]) == (1, 1, 0)
    assert measures([slow])["driveJPerM"] is None


def test_coincident_stop_and_knockdown_are_one_departure():
    """One stop can involve multiple hazards, with no opportunity to recover."""
    result = measures(
        [
            leg(
                terminal="knockdown",
                knockdownMs=19990,
                fault="Servo",
                health="stall",
                acquiredMs=None,
                controlMs=0,
            )
        ]
    )
    assert (
        result["knockdowns"]
        == result["interventions"]
        == result["stalls"]
        == result["stops"]
        == 1
    )
    assert result["acquired"] == 0
    assert result["recoveryFraction"] is None
    assert result["recoveryMedianS"] is None


def test_matching_rejects_different_forcing_or_shared_turn_decisions():
    """Only a common trajectory that never reached a decision may be shared."""
    grid = {"progress": {"normalS": 18, "observeS": 300, "limitS": 36}}
    fixed = leg(sharedPrefix=True)
    trial = leg(mode="progress", input="new")
    validate_pair(fixed, trial, grid)
    with pytest.raises(AssertionError):
        validate_pair(fixed, trial | {"seed": 41}, grid)
    fixed["turnChecks"] = [{"at": 18100}]
    trial["turnChecks"] = deepcopy(fixed["turnChecks"])
    with pytest.raises(AssertionError):
        validate_pair(fixed, trial, grid)
