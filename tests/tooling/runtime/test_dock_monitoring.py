"""Independent limiting cases for combined propulsion and persistent dock cycles."""

from copy import deepcopy

import pytest

from tools.boat_analysis.environment.trajectories import Weather
from tools.boat_analysis.generated import dock_capture, dock_power, dock_propulsion
from tools.boat_analysis.mission.dock_monitoring import simulate_docked, wave_load
from tools.boat_analysis.mission.dock_study import concepts
from tools.boat_analysis.mission.engine import mission_inputs
from tools.boat_analysis.model.runtime import (
    analysis_values,
    load_model,
    numerical_value,
)

pytestmark = pytest.mark.integration


class Environment:
    """Independent constant weather with optional charger, latch and sensor faults."""

    def __init__(
        self, wind=0, current=0, waves=(), charger=True, latch=True, sensor=True
    ):
        self.wind, self.current, self.trains = wind, current, waves
        self.charger, self.latch, self.sensor = charger, latch, sensor

    def at(self, seconds):
        """Constant west wind, westward current magnitude and no solar."""
        return Weather(270, self.wind, self.current, 0)

    def waves(self, seconds):
        """Explicit local directional waves."""
        return self.trains

    def charger_available(self, seconds):
        """Availability may be a function for ordered event tests."""
        return self.charger(seconds) if callable(self.charger) else self.charger

    def latch_available(self, seconds):
        """Availability may change without clearing prior attempt state."""
        return self.latch(seconds) if callable(self.latch) else self.latch

    def sensor_available(self, seconds):
        """Navigation can continue while observations are missing."""
        return self.sensor


@pytest.fixture
def configured():
    """Native inputs, with a short route and schedule for state-cycle tests."""
    c = analysis_values("BlueDogMonitoringConfiguration::Inputs") | analysis_values(
        "BlueDogDockConfiguration::Inputs"
    )
    c.update(
        initialWh=450,
        dockXY=[250, 0],
        transectXY=[300, 0, 500, 0],
        stationXY=[400, 0],
        revisitSeconds=1800,
        maximumSortieS=900,
        returnMarginWh=5,
        stepSeconds=10,
        stationDwellSeconds=30,
    )
    modes = {k.rsplit("::", 1)[1]: v for k, v in concepts(load_model()).items()}
    return c, modes, mission_inputs()


def run(configured, *, env=None, hours=3, task="transect", mode="electric"):
    """Run a fresh independent fixture, never reuse mutable state."""
    c, modes, p = configured
    return simulate_docked(
        c, modes[mode], p, env or Environment(), task=task, hours=hours
    )


def test_combined_thrust_is_force_addition():
    """At 1 m/s demand, 5 N sail plus 15 N motor balances 20 N resistance."""
    speed, power, sail, motor = dock_propulsion(
        x=[1, 0.5, 20, 1, 40, 45, 0, 1]
    ).as_array()
    assert speed == pytest.approx(1)
    assert (sail, motor) == pytest.approx((5, 15))
    assert power == pytest.approx(40 * (15 / 20) ** 1.5)
    electric = dock_propulsion(x=[1, 0.5, 20, 1, 40, 45, 0, 0]).as_array()
    assert electric[1] == pytest.approx(40)
    assert power < electric[1]


def test_wave_load_and_thrust_saturation(configured):
    """Head waves cost more than following waves; finite thrust cannot meet demand."""
    c = configured[0]
    following = wave_load(c, [(0.3, 3, 90)], 0, 1)
    head = wave_load(c, [(0.3, 3, 270)], 0, 1)
    assert head[0] > following[0] > 0
    assert head[2] and following[2]
    speed, _, _, motor = dock_propulsion(x=[2, 0, 20, 1, 40, 20, 5, 0]).as_array()
    assert speed == pytest.approx((15 / 20) ** 0.5)
    assert motor == 20


def test_charging_requires_capture_and_can_resume_at_reserve():
    """An unconfirmed dock cannot supply energy or authorize a reserve restart."""
    x = [60, 500, 60, 0, 0, 150, 1, 1, 100, 0, 36, 0]
    assert list(dock_power(x=x).as_array())[:2] == [60, 0]
    x[-1] = 1
    assert list(dock_power(x=x).as_array())[:2] == [61, 36]


def test_capture_all_boundaries_and_missing_latch():
    """Every envelope boundary is inclusive; any one violation denies capture."""
    x = [2, 2, 0.15, 0.15, 0.6, 0.6, 12, 12, 0.2, 0.2, 1]
    assert dock_capture(x=x).as_array()[0] == 1
    for index in (0, 2, 4, 6, 8):
        y = x.copy()
        y[index] += 0.001
        assert dock_capture(x=y).as_array()[0] == 0
    x[-1] = 0
    assert dock_capture(x=x).as_array()[0] == 0


def test_repeated_charge_cycles_no_free_energy_or_dock_credit(configured):
    """A short-route fixture repeatedly captures and charges without survey credit at dock."""
    result = run(configured)
    assert result["termination"] == "horizon"
    assert result["successfulCaptures"] >= 2
    assert result["gridWh"] > 0 and result["dockedS"] > 0
    assert result["opportunityS"] <= result["horizonS"] - result["dockedS"]
    assert result["circuits"] <= result["scheduledCircuits"]
    assert result["minimumWh"] >= configured[0]["reserveWh"]
    assert result["combinedThrustS"] == 0


@pytest.mark.parametrize("sensor", [True, False])
def test_latch_failure_exhausts_attempts_without_charging(configured, sensor):
    """Latch fails after launch: no successful capture, battery reset or grid energy."""
    configured[0].update(failedCaptureStartS=1, failedCaptureEndS=100000)
    result = run(configured, env=Environment(latch=lambda t: t < 1, sensor=sensor))
    assert result["termination"] == "capture_attempts_exhausted_recovery_required"
    assert result["failedCaptures"] == configured[0]["maximumAttempts"]
    assert result["successfulCaptures"] == result["gridWh"] == 0
    assert result["longestGapS"] > result["horizonS"] - result["elapsedS"]


def test_rig_penalty_can_make_motor_sailing_worse_in_calm():
    """No wind benefit is manufactured when only the rig's resistance remains."""
    electric = dock_propulsion(x=[1, 0, 20, 1, 40, 45, 0, 0]).as_array()
    rigged = dock_propulsion(x=[1, 0, 20, 1.15, 40, 45, 0, 1]).as_array()
    assert rigged[0] == pytest.approx(electric[0])
    assert rigged[1] == pytest.approx(40 * 1.15**1.5)
    assert rigged[1] > electric[1]


def test_charger_outage_holds_state_and_resumes(configured):
    """A powerless confirmed dock holds position; restoring power permits new sorties."""
    configured[0].update(initialWh=400, outageStartS=0, outageEndS=1800)
    result = run(configured, env=Environment(charger=lambda t: t >= 1800))
    launches = [e for e in result["events"] if e["reason"] == "scheduled_release"]
    assert launches and launches[0]["timeS"] > 1800
    assert all(e["storedWh"] >= configured[0]["releaseWh"] - 1e-7 for e in launches)
    assert result["gridWh"] > 0


def test_missing_sensor_does_not_earn_observation_circuit(configured):
    """Physical route completion is separate from even provisional observation coverage."""
    result = run(configured, env=Environment(sensor=False))
    assert result["circuits"] > 0
    assert result["completedObservationCircuits"] == result["opportunityS"] == 0
    assert result["longestGapS"] == result["horizonS"]


def test_reserve_and_return_deadline_persist(configured):
    """No restart after energy exhaustion and no new credit in the remaining horizon."""
    configured[0].update(
        initialWh=61,
        releaseWh=62,
        dockIdleW=36,
        solarPeakW=0,
        dischargeEfficiency=1,
        selfLossW=0,
    )
    result = run(configured, env=Environment(charger=False))
    assert result["elapsedS"] == pytest.approx(100)
    assert result["termination"] == "reserve_reached_recovery_required"
    assert result["minimumWh"] == pytest.approx(60)
    assert result["longestGapS"] == result["horizonS"]


def test_return_allowance_preempts_survey(configured):
    """An unaffordable return allowance cannot be spent on a survey first."""
    configured[0]["returnMarginWh"] = 400
    result = run(configured, hours=0.2)
    assert any(event["reason"] == "return_allowance" for event in result["events"])
    assert result["circuits"] == result["opportunityS"] == 0
    assert result["distanceM"] == pytest.approx(0)


def test_missing_inputs_and_invalid_wave_are_rejected(configured):
    """Missing resources and invalid waves cannot become benign defaults."""
    with pytest.raises(ValueError):
        wave_load(configured[0], [(0.3, 0, 90)], 0, 1)
    del configured[0]["captureRadiusM"]
    with pytest.raises(KeyError):
        run(configured)


def test_repeat_is_fresh_and_step_refinement_keeps_cycles(configured):
    """Paired deterministic fixtures expose state leakage and gross timestep errors."""
    coarse = run(configured, hours=1)
    run(configured, env=Environment(sensor=False), hours=0.1)
    assert run(configured, hours=1) == coarse
    refined = deepcopy(configured)
    refined[0]["stepSeconds"] = 5
    fine = run(refined, hours=1)
    assert fine["circuits"] == coarse["circuits"]
    assert fine["motorWh"] == pytest.approx(coarse["motorWh"], rel=0.1)


def test_native_compiled_propulsion_parity():
    """Compiled adapter agrees with the native interpreter for simultaneous thrust."""
    x = [1, 0.5, 20, 1.15, 40, 45, 2, 1]
    actual = dock_propulsion(x=x).as_array()
    expected = numerical_value(
        load_model().calc("BlueDogDockAnalysis::Propulsion", arguments=[x]).value
    )
    assert list(actual) == pytest.approx(expected)


def test_native_boundary_objectives():
    """Execute model-owned force and charge boundary objectives."""
    result = load_model().run_analysis("BlueDogDockVerification::boundaries")
    assert result.satisfied, [verdict.explain() for verdict in result.verdicts]
