"""Native SC-01 integration, failure boundaries and separation from passage scoring."""

import tomllib

import pytest

from tools.boat_analysis.model.runtime import ROOT, scalar_calculation
from tools.boat_analysis.science import implementation_map, missed_windows, report, science_model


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
    requirements = science.run_document_query("BlueDogScienceRequirements::Requirements")
    assert set(data["verification_plan"]) == {row.element.id for row in requirements}
    assert "BlueDogScienceRequirements::overallLength" in data["verification_plan"]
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
        for row in requirements:
            definition = science.get(row.element.id).type_facts.resolved_id
            identity, = science.get(definition).property("shortName").values
            assert identity in text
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
    accepted = science.eval("BlueDogScienceBudget::inputs.evidenceAccepted")
    for case in (sail, hybrid):
        assert case["marginWh"] == pytest.approx(case["deployableWh"] - case["campaignWh"])
        assert case["sustainable"] == (accepted and case["marginWh"] > 0)
        assert case["daysToReserve"] == pytest.approx(case["deployableWh"] / case["dailyWh"])


def test_new_vessel_envelope(science, native_model):
    """Rudder sweep and uncertainty must be bounded before crediting the length."""
    ns = "BlueDogScienceRequirements::"
    limit = science.eval(ns + "maximumOverallLengthM")
    assert float(limit) == 1.20
    assert native_model.eval("BlueDogGorgeWaves::compactStudy.maxLengthM") == limit
    for complete, upper, expected in (
        (True, 1.20, True), (True, 1.20001, False), (False, 1.0, False),
        (True, 0, False), (True, -1.0, False), (True, 1.32, False),
    ):
        assert scalar_calculation(science, ns + "FitsEnvelope", arguments=[complete,upper]) == expected


def test_structural_mode_boundaries(science):
    """A calculated resistance alone cannot qualify a structural load path."""
    ref = "BlueDogScienceHull::"
    get = lambda key: science.eval(ref + "structuralScreen." + key)
    assert get("bearingPitchM") == pytest.approx(0.086)
    assert get("damageLimit") == pytest.approx(0.25)
    for mode, expected in dict(
        service=1, yield_=1.5, ultimate=2, instability=2, brittle=3
    ).items():
        ratio = get(mode.rstrip("_") + "Ratio")
        assert ratio == pytest.approx(expected)

        def check(capacity, qualified=True):
            return scalar_calculation(
                science,
                ref + "StructuralMode",
                arguments=[10.0, capacity, ratio, qualified],
            )

        assert check(10 * ratio)
        assert not check(10 * ratio - 0.01)
        assert not check(10 * ratio, False)


def test_peripheral_allocations_match_build(science):
    """Resolve candidate targets and common recovery through the science model."""
    workspace = tomllib.loads((ROOT / "Cargo.toml").read_text(encoding="utf8"))[
        "workspace"
    ]
    ref = "BlueDogScienceUpdates::peripheralTrial."
    for role, package in (
        ("receiver", "blue-n1"),
        ("anemometer", "blue-wind"),
        ("actuator", "blue-s1"),
        ("supervisor", "blue-boot"),
    ):
        science.get("BlueDogScienceUpdates::peripheralTrial::" + role)
        folder = implementation_map()["peripherals"][role]
        assert folder in workspace["members"]
        manifest = ROOT / folder / "Cargo.toml"
        assert (
            tomllib.loads(manifest.read_text(encoding="utf8"))["package"]["name"]
            == package
        )
        assert (manifest.parent / "src/lib.rs").is_file()
    assert (ROOT / implementation_map()["test"]).is_file()
    for axis in ("wingDrive", "rudderDrive"):
        assert science.eval(ref + "actuator.motor") == science.eval(
            "BlueDogScience::vessel." + axis + ".s1.motor"
        )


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


def test_station_publication_scope(science):
    """Require a valid first fix or new credit, with separate demonstration data."""
    name = implementation_map()["station"]["application"]
    assert (ROOT / name / "Cargo.toml").is_file()

    def allowed(
        *,
        accepted=True,
        fields=True,
        position=True,
        valid=True,
        credit=False,
        withdrawn=False,
        synthetic=False,
        demo=False,
    ):
        return scalar_calculation(
            science,
            "BlueDogScienceUpdates::PermitAutomaticPublication",
            arguments=[
                accepted,
                fields,
                position,
                valid,
                credit,
                withdrawn,
                synthetic,
                demo,
            ],
        )

    assert allowed()
    assert allowed(position=False, valid=False, credit=True)
    assert allowed(synthetic=True, demo=True)
    assert not allowed(accepted=False)
    assert not allowed(fields=False)
    assert not allowed(position=False)
    assert not allowed(valid=False)
    assert not allowed(withdrawn=True)
    assert not allowed(position=False, credit=True, withdrawn=True)
    assert not allowed(synthetic=True)
    assert not allowed(demo=True)


def test_shore_transfer_scope(science):
    """Exercise whole-package, path and approval checks on the native model."""
    prefix = "BlueDogScienceUpdates::stationTrial."
    for field in ("edgePath", "servicePath"):
        assert (ROOT / implementation_map()["station"][field.removesuffix("Path")] / "Cargo.toml").is_file()
    whole = int(science.eval(prefix + "artifactBytes"))
    small = int(science.eval(prefix + "smallBytes"))
    assert 0 < small < science.eval(prefix + "rangeBytes") < whole

    def allowed(
        size,
        *,
        dock=False,
        cellular=False,
        local=False,
        complete=False,
        approved=True,
        context=True,
    ):
        return scalar_calculation(
            science,
            "BlueDogScienceUpdates::AllowTransfer",
            arguments=[dock, cellular, local, complete, approved, context, size],
        )

    assert allowed(small, local=True)
    assert not allowed(small + 1, local=True)
    assert not allowed(1, local=True, complete=True)
    assert not allowed(1)
    assert not allowed(0, dock=True)
    assert allowed(whole, dock=True, complete=True)
    assert allowed(whole, cellular=True, complete=True)
    assert not allowed(whole + 1, cellular=True)
    assert not allowed(small, dock=True, context=False)
    assert not allowed(small, cellular=True, approved=False)
