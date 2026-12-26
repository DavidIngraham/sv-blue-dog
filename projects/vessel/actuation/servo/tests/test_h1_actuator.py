"""Guard the SC-01 actuator study against stale component or steering inputs."""

import csv

import pytest

from projects.vessel.power.distribution.analysis import quiescent as screen
from projects.vessel.actuation.servo.analysis import fit1034
from tools.boat_analysis.science import science_model


@pytest.mark.integration
def test_s1_electrical_contract():
    """Compare maintained assembly values with the native model without requiring KiCad."""
    model = science_model()

    def value(key):
        return float(model.eval("BlueDogScienceBudget::" + key))

    with (screen.PD / "Population.csv").open() as f:
        pd = {r["Ref"]: r["Value"] for r in csv.DictReader(f)}
    with (screen.SERVO / "JLC-BOM.csv").open() as f:
        s1 = {
            ref: r["Comment"]
            for r in csv.DictReader(f)
            for ref in r["Designator"].split(",")
        }
    for parts, group in [(pd, screen.PD_GROUPS), (s1, screen.S1_GROUPS)]:
        hardware = {key: value("servoHardware." + key) for key in group}
        screen.check_values(parts, group, hardware)
    with pytest.raises(ValueError):
        screen.check_values(s1 | {"R14": "1k"}, screen.S1_GROUPS, hardware)
    with pytest.raises(ValueError):
        screen.check_values(s1 | {"R11": "100k"}, screen.S1_GROUPS, hardware)
    with pytest.raises(KeyError):
        screen.check_values(
            {k: v for k, v in s1.items() if k != "R23"}, screen.S1_GROUPS, hardware
        )
    with pytest.raises(ValueError):
        screen.check_values(s1 | {"R35": "3k9"}, screen.S1_GROUPS, hardware)
    assert (
        value("fullFeed.volts")
        < value("servoHardware.releaseV")
        < value("servoHardware.riseV")
    )
    assert value("fullFeed.volts") > value("servoHardware.motorMaxV")
    assert value("servoHardware.brakePeakW") > value("stoppingScreen.shaftW")
    assert value("stoppingScreen.captureCreditWh") == 0
    assert value("wingPoint.linePeakV") < value("nominalFeed.volts")
    profile = fit1034.read()
    assert fit1034.header(profile) == fit1034.PROFILE.read_text()
    assert fit1034.sweep(profile, 360)["peakA"] <= profile["rippleA"]
    assert (
        profile["commandA"]
        < profile["sampleTripA"]
        < profile["phaseLimitA"] - profile["rippleA"]
    )
    assert profile["junctionC"] < profile["fetTestC"]
    assert profile["fullEquivalentV"] <= profile["voltageLimitV"]
    assert model.eval("BlueDogScienceBudget::fullFeed.direct4SEligible")
    assert not model.eval("BlueDogScienceBudget::fullFeed.motorVoltageListed")
    assert (
        model.eval("BlueDogScienceBudget::servoHardware.motorSku") == "DFRobot FIT1034"
    )
    peak = value("servoHardware.commandA")
    assert peak == profile["commandA"] == 0.45
    assert profile["sampleTripA"] == 0.46 and profile["phaseLimitA"] == 0.55
    assert value("referenceWing.requestedA") > peak
    assert value("wingPoint.requestedA") < peak < value("wingPoint.lowerEfficiencyA")
    # The installed direct helm and the earlier control use the same
    # challenge and efficiency endpoints. Only the ratio changes here.
    # This is the static ShaftPoint screen. Loaded speed, clipping and
    # the retained jam trip are checked separately in test_cartridges.
    ratio = value("helmPoint.ratio")
    control = value("servoHardware.controlHelmRatio")
    assert ratio == value("servoHardware.helmRatio")
    assert ratio == pytest.approx(99.02056917)  # Two 5:1 cartridges and one 4:1.
    assert control == 60
    requested = value("helmPoint.requestedA")
    lower = value("helmPoint.lowerEfficiencyA")
    assert 0 < requested < lower < peak
    assert value("helmPoint.challengeNm") < value("helmPoint.reducedNm")
    assert requested * ratio / control < peak < lower * ratio / control
    assert (
        value("slowWing.neededV2")
        < profile["lowEquivalentV"] ** 2
        < value("wingPoint.neededV2")
    )
    assert value("stoppingScreen.deficitMJ") > 0
    for state in ("lowFeed", "nominalFeed", "fullFeed"):
        assert 0 < value(state + ".sleepMW") < value("servoHardware.standbyGoalMW")
        assert value(state + ".standbyPairMW") < 1000 * value(state + ".pairW")
    assert value("nominalFeed.pairW") == pytest.approx(
        2 * float(model.eval("BlueDogScienceHull::steeringTrial.driverW"))
    )

    parameters = {
        k: value("servoHardware." + k)
        for k in """
        brakeTop brakeBottom brakeFeedback dividerTolerance resistorFraction
        refHighV refLowV referenceDriftV refBiasUA bankOhm localCapUF
        sharedCapUF capFraction brakeTestUS standoffTestV
        """.split()
    }
    pulse = {key: value("stoppingScreen." + key) for key in ("shaftW", "plateMJ")}
    results = screen.brake_screen(
        parameters, [{"volts": value("fullFeed.volts")}], pulse
    )
    assert results["releaseV"][0] > value("fullFeed.volts")
    assert results["riseV"][0] > results["releaseV"][1]
    assert any(row["aboveComparison"] for row in results["delaySweep"])
    assert all(
        not row["aboveComparison"]
        for row in results["delaySweep"]
        if row["delayUS"] == parameters["brakeTestUS"]
    )
