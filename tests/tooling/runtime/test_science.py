"""Native SC-01 integration, failure boundaries and separation from passage scoring."""

import pytest

from tools.boat_analysis.model.runtime import scalar_calculation
from tools.boat_analysis.science import missed_windows, report, science_model


@pytest.fixture(scope="module")
def science():
    """Reuse the isolated native science model across the campaign checks."""
    return science_model()


def test_science_stands_alone(science):
    """No archived rules or vehicle selection may be required by the active run."""
    assert not science.diagnostics
    data = report()
    assert data["configuration"] == "SC-01"
    assert not any("/archive/" in k or "gorge-challenge" in k for k in data["sources"])
    assert len(data["verification_plan"]) == 14
    for key in ("Obligations", "Checks"):
        text = science.render_document("BlueDogScienceRequirements::" + key)
        assert "SC-001" in text and "SC-014" in text
    sail, hybrid = data["cases"]["sail"], data["cases"]["hybrid"]
    assert sail["windows"] == hybrid["windows"] == 56
    assert 0 < sail["subtotalKg"] < hybrid["subtotalKg"]
    assert hybrid["marginWh"] < sail["marginWh"] < 0
    assert 0 < hybrid["daysToReserve"] < sail["daysToReserve"] < 14
    assert not sail["sustainable"] and not hybrid["sustainable"]


@pytest.mark.parametrize(
    "gate,width", [("AcceptWindow", 8), ("EnableAssist", 5), ("AcceptCharge", 5)]
)
def test_required_observations(science, gate, width):
    """A missed reference, lost capture or absent drive cannot earn credit."""

    def decide(flags):
        return scalar_calculation(science, "BlueDogScience::" + gate, arguments=flags)

    assert decide([True] * width)
    for i in range(width):
        assert not decide([n != i for n in range(width)])
    assert not decide([False] * width)


def test_sortie_margin_and_loss_of_watch(science):
    """Re-evaluate policy after a change of watch or loss of an energy estimate."""

    def release(flags, energy):
        return scalar_calculation(
            science, "BlueDogScience::AdmitSortie", arguments=flags + energy
        )

    healthy = [True] * 6
    above = [31.0, 10.0, 15.0, 5.0]
    assert release(healthy, above)
    for values in (
        [30.0, 10.0, 15.0, 5.0],
        [29.0, 10.0, 15.0, 5.0],
        [31.0, -1.0, 15.0, 5.0],
        [31.0, 10.0, 15.0, 0.0],
    ):
        assert not release(healthy, values)
    for i in range(6):
        assert not release([i != j for j in range(6)], above)
    assert not release([False] * 6, above)
    assert release(healthy, above)


def test_gaps_and_unit_cost(science):
    """Retain missing campaign ends, even when a sortie never launched."""
    assert missed_windows(science, [False, False, True, False, False, False]) == 3
    assert missed_windows(science, [False] * 56) == 56
    assert missed_windows(science, [True] * 56) == 0
    with pytest.raises(ValueError):
        missed_windows(science, [True, None])

    def cost(count):
        return scalar_calculation(
            science, "BlueDogScienceBudget::PerAccepted", arguments=[120.0, count, 56]
        )

    assert cost(0) == cost(57) == -1
    assert cost(12) == 10
