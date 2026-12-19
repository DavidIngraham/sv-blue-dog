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
    assert len(data["verification_plan"]) == 27
    assert set(data["candidate_labs"]) == {
        "HAB-01A",
        "HAB-01B",
        "HAB-01C",
        "GHG-01M",
        "GHG-01C",
        "SMP-01",
    }
    assert data["trial_allowance"]["installedKg"] == 1
    assert data["trial_allowance"]["packWhPerDay"] == pytest.approx(10 / 3)
    catalogue = science.render_document("BlueDogWetLabs::Catalogue")
    for identity, lab in data["candidate_labs"].items():
        assert identity in catalogue and lab["product"] in catalogue
    for key in ("Obligations", "Checks"):
        text = science.render_document("BlueDogScienceRequirements::" + key)
        assert (
            "SC-001" in text
            and "SC-016" in text
            and "SC-017" in text
            and "SC-020" in text
            and "SC-027" in text
        )
    sail, hybrid = data["cases"]["sail"], data["cases"]["hybrid"]
    for case in (sail, hybrid):
        assert case["chassisKg"] == pytest.approx(2.63)
        assert case["beforeSkinKg"] == pytest.approx(
            case["subtotalKg"] + 2.63 + 1.25 + 8
        )
        assert case["futureBeforeSkinKg"] - case["beforeSkinKg"] == pytest.approx(0.25)
    for key in ("fitted", "dischargeOpen"):
        assert not science.eval("BlueDogScience::vessel.chassis.pumpSpace." + key)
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


def lab_decision(model, name, *args):
    """Evaluate one native workshop or acquisition decision with explicit inputs."""
    return scalar_calculation(model, "BlueDogWetLabs::" + name, arguments=list(args))


@pytest.mark.parametrize("name,count", [("CanUnmate", 5), ("Commissionable", 6)])
def test_lab_exchange_interlocks(science, name, count):
    """A dry, isolated bench and a qualified replacement are different checks."""
    assert lab_decision(science, name, *([True] * count))
    for index in range(count):
        assert not lab_decision(science, name, *(i != index for i in range(count)))
    assert not lab_decision(science, name, *([False] * count))


def test_replacement_invalidates_old_lab_and_preserves_window_checks(science):
    """Replay across a change of installation, including invalid and future epochs."""

    def credit(current, reported, commissioned=True, flags=None):
        return lab_decision(
            science,
            "CreditLabWindow",
            commissioned,
            current,
            reported,
            *(flags if flags is not None else [True] * 11),
        )

    assert credit(7, 7)
    assert not credit(7, 7, commissioned=False)
    assert not credit(0, 0)
    assert not credit(8, 7)
    assert not credit(8, 9)
    assert not credit(8, 7, commissioned=False, flags=[False] * 11)
    for index in range(11):
        assert not credit(8, 8, flags=[i != index for i in range(11)])
    assert credit(8, 8)


def test_lab_trial_screen_includes_accessories_and_retained_water(science):
    """Vary total installed mass, daily active time and other pack energy independently."""

    def fits(mass=1.0, watts=1.0, hours=3.0, other=0.25):
        return lab_decision(science, "FitsTrial", mass, watts, hours, other)

    assert fits()
    assert not fits(mass=1.001)
    assert not fits(other=0.5)
    assert not fits(watts=0.45, hours=24)
    assert fits(watts=0.1, hours=24)
    assert not fits(watts=0.1, hours=24.1)
    assert not fits(mass=0)
    assert not fits(hours=0)
    assert not fits(watts=0)
    assert not fits(other=-1)
