"""Resolve adopted campaign targets and challenge their native definitions."""

import pytest

from tools.boat_analysis.model.runtime import scalar_calculation
from tools.boat_analysis.science import missed_windows, science_model


@pytest.fixture(scope="module")
def model():
    """Share a native load and bind new input values to each calculation."""
    return science_model()


def decide(model, name, *args):
    """Evaluate one service decision in the pinned runtime."""
    return scalar_calculation(
        model, "BlueDogScienceEndurance::" + name, arguments=list(args)
    )


def test_milestones_and_configurations(model):
    """Keep the no-lab software fit distinct from installed HAB hardware."""
    prefix = "BlueDogScienceEndurance::serviceTargets."
    assert [
        model.eval(prefix + name)
        for name in (
            "initialHours",
            "minimumDays",
            "targetDays",
            "designDays",
            "stretchDays",
        )
    ] == [72, 7, 14, 30, 90]
    assert not model.eval("BlueDogScienceEndurance::sealedTrial.scienceEligible")
    assert model.eval("BlueDogScienceEndurance::sealedTrial.payloadW") == 0
    assert model.eval("BlueDogScienceHull::integratedTrial.lab") == "HAB-01A"


def test_service_downtime_cannot_erase_misses(model):
    """Count gaps over the entire predeclared chronological schedule."""
    # Two isolated misses at the campaign boundaries meet the percentage.
    # Consecutive downtime spanning the same number of slots does not.
    rows = [
        ([False] + [True] * 54 + [False], True),
        ([True] * 54 + [False, False], False),
        ([False, False] + [True] * 54, False),
        ([True] * 27 + [False, False] + [True] * 27, False),
        ([False, True] * 3 + [True] * 50, False),
        ([], False),
    ]
    for credits, expected in rows:
        run = missed_windows(model, credits)
        assert (
            decide(model, "ValidCoverage", len(credits), sum(credits), run) == expected
        )
    for args in [(56, 55, 0), (56, 57, 0), (56, 56, 1), (56, -1, 0)]:
        assert not decide(model, "ValidCoverage", *args)


def test_short_censoring_and_science_eligibility(model):
    """Reject short follow-up, invalid installations and incomplete records."""
    horizon = 14 * 86400
    good = [True, True, horizon, horizon, 56, 54, 1]
    assert decide(model, "ScienceInterval", *good)
    for index, value in [
        (0, False),
        (1, False),
        (2, 0),
        (3, horizon - 1),
        (5, 53),
        (6, 2),
    ]:
        case = good.copy()
        case[index] = value
        assert not decide(model, "ScienceInterval", *case)


def test_visit_and_deployment_bounds(model):
    """Exercise both sides of the intervention, effort and success quotas."""
    for name, good, bad in [
        ("CampaignFraction", [(10, 9), (1, 1)], [(0, 0), (10, 8), (10, 11), (9, 8)]),
        ("RoutineLabor", [(3600,), (1800,)], [(3601,), (-1,)]),
        (
            "InterventionRate",
            [(30 * 86400, 1), (1, 0)],
            [(30 * 86400 - 1, 1), (0, 0), (30 * 86400, 2)],
        ),
    ]:
        for values in good:
            assert decide(model, name, *values)
        for values in bad:
            assert not decide(model, name, *values)
