"""Independent limiting cases for the persistent river observation integrator."""

from copy import deepcopy

import numpy as np
import pytest

from tools.boat_analysis.environment.trajectories import Weather
from tools.boat_analysis.mission.engine import mission_inputs
from tools.boat_analysis.mission.monitoring import simulate_monitoring
from tools.boat_analysis.mission.monitoring_study import modalities
from tools.boat_analysis.model.runtime import (
    analysis_values,
    load_model,
    numerical_value,
    scalar_calculation,
)

pytestmark = pytest.mark.integration


class ConstantEnvironment:
    """Independent constant-current fixture with optional observation/anchor faults."""

    def __init__(self, current=0.4, outage=None, failure=None):
        self.current, self.outage, self.failure = current, outage, failure

    def at(self, seconds):
        """Return zero wind and solar with constant downstream current."""
        return Weather(270, 0, self.current, 0)

    def sensor_available(self, seconds):
        """Apply the independently supplied half-open outage."""
        return self.outage is None or not self.outage[0] <= seconds < self.outage[1]

    def mooring_failed(self, seconds):
        """Retain failure after its specified onset."""
        return self.failure is not None and seconds >= self.failure


@pytest.fixture
def configured():
    """Bind model geometry/capabilities with explicit lossless test resources."""
    c = analysis_values("BlueDogMonitoringConfiguration::Inputs")
    c.update(
        capacityWh=1000,
        initialWh=1000,
        reserveWh=60,
        baseLoadW=0,
        payloadW=0,
        solarPeakW=0,
        selfLossW=0,
    )
    modes = {
        key.rsplit("::", 1)[1]: value for key, value in modalities(load_model()).items()
    }
    return c, modes, mission_inputs()


def run(configured, mode, *, task="station", weather=None, hours=1):
    """Execute a fresh deployment on the selected independent fixture."""
    c, modes, inputs = configured
    return simulate_monitoring(
        c,
        modes[mode],
        inputs,
        weather or ConstantEnvironment(),
        task=task,
        hours=hours,
        save_every_s=60,
    )


def test_fixed_station_has_dwell_but_no_transect_credit(configured):
    """A fixed sensor supplies time coverage without fabricated spatial visits."""
    station = run(configured, "moored")
    transect = run(configured, "moored", task="transect")
    assert station["opportunityS"] == 3600 - configured[0]["stationDwellSeconds"]
    assert station["motorWh"] == 0
    assert transect["opportunityS"] == transect["circuits"] == 0
    assert transect["longestGapS"] == 3600


def test_motor_pays_for_current_compensation(configured):
    """Zero ground speed still requires water-relative propulsion power."""
    actual = run(configured, "solarElectric")
    # Independent fixture: 40 W/(m/s)^3 at 0.4 m/s for one hour.
    assert actual["motorWh"] == pytest.approx(2.56)
    assert actual["distanceM"] == pytest.approx(0)
    assert actual["opportunityS"] == 3300
    assert actual["minimumWh"] == pytest.approx(1000 - 2.56 / 0.9)


def test_calm_sail_and_insufficient_motor_drift(configured):
    """Unavailable authority cannot silently become station keeping."""
    sail = run(configured, "sailOnly")
    assert sail["distanceM"] == pytest.approx(1440)
    assert sail["opportunityS"] == 0
    configured[0]["motorMaxSpeedMps"] = 0.2
    motor = run(configured, "solarElectric")
    assert motor["distanceM"] >= 700
    assert motor["opportunityS"] == 0


def test_sensor_restart_requires_fresh_dwell(configured):
    """An interrupted record cannot reuse the preceding continuous dwell."""
    configured[0].update(sensorOutageStartS=600, sensorOutageEndS=900)
    actual = run(configured, "moored", weather=ConstantEnvironment(outage=(600, 900)))
    assert actual["opportunityS"] == 2700
    assert actual["longestGapS"] == 600


def test_mooring_failure_latches_and_does_not_teleport(configured):
    """Loss of retention persists and creates the expected drift distance."""
    configured[0]["mooringFailureS"] = 600
    actual = run(configured, "moored", weather=ConstantEnvironment(failure=600))
    assert not actual["mooringIntact"]
    assert actual["distanceM"] == pytest.approx(0.4 * 3000)
    assert actual["history"][-1][4] == "mooring_lost"


def test_reserve_truncation_keeps_unobserved_remainder(configured):
    """Reserve crossing truncates the interval and preserves the full-horizon gap."""
    configured[0].update(initialWh=70, baseLoadW=36, dischargeEfficiency=1)
    actual = run(configured, "moored")
    assert actual["termination"] == "reserve_reached"
    assert actual["elapsedS"] == pytest.approx(1000)
    assert actual["minimumWh"] == pytest.approx(60)
    assert actual["opportunityS"] == pytest.approx(700)
    assert actual["longestGapS"] == pytest.approx(2600)


def test_observation_recovery_does_not_restore_lost_mooring(configured):
    """Simultaneous faults retain separate sensor and physical retention states."""
    configured[0].update(
        sensorOutageStartS=600, sensorOutageEndS=900, mooringFailureS=600
    )
    actual = run(
        configured,
        "moored",
        weather=ConstantEnvironment(outage=(600, 900), failure=600),
    )
    assert actual["opportunityS"] == pytest.approx(300)
    assert actual["longestGapS"] == pytest.approx(3000)
    assert not actual["mooringIntact"]


def test_navigation_completion_does_not_imply_sampling(configured):
    """A sensor outage can leave a navigated circuit without observations."""
    actual = run(
        configured,
        "solarElectric",
        task="transect",
        weather=ConstantEnvironment(0, outage=(0, 3600)),
    )
    assert actual["circuits"] == 1
    assert actual["opportunityS"] == 0


def test_repeated_ordered_circuits_and_fresh_deployments(configured):
    """Separate schedule windows and interleaved runs retain independent state."""
    configured[0]["revisitSeconds"] = 3600
    original = deepcopy(configured)
    a = run(
        configured,
        "solarElectric",
        task="transect",
        hours=2,
        weather=ConstantEnvironment(0),
    )
    run(configured, "sailOnly", weather=ConstantEnvironment(0))
    b = run(
        configured,
        "solarElectric",
        task="transect",
        hours=2,
        weather=ConstantEnvironment(0),
    )
    assert a == b
    assert configured == original
    assert a["circuits"] == a["scheduledCircuits"] == 2


def test_missing_resource_is_rejected(configured):
    """Missing payload demand must not receive a zero-load default."""
    del configured[0]["payloadW"]
    with pytest.raises((KeyError, ValueError)):
        run(configured, "hybrid")


@pytest.mark.parametrize(
    "name,values",
    [
        ("PowerStep", [70, 500, 60, 36, 0, 0, 0, 1, 1, 100, 0, 0, 40, 2000]),
        ("PowerStep", [499, 500, 60, 0, 0, 100, 1, 0.9, 0.9, 50, 0, 0, 40, 3600]),
        ("Opportunity", [60, 280, 300, 1, 1]),
        ("Opportunity", [60, 600, 300, 1, 0]),
    ],
)
def test_compiled_monitoring_matches_native(name, values):
    """The fast adapter preserves native reserve, saturation and dwell semantics."""
    from tools.boat_analysis.generated import monitoring_power, monitoring_opportunity

    kernel = monitoring_power if name == "PowerStep" else monitoring_opportunity
    reference = numerical_value(
        load_model()
        .calc("BlueDogMonitoringAnalysis::" + name, arguments=[values])
        .value
    )
    np.testing.assert_allclose(kernel(x=values).as_array(), reference, atol=1e-10)


@pytest.mark.parametrize(
    "load,solar,expected_rate", [(20, 100, 49), (18, 0, -21), (20, 20, -1)]
)
def test_shared_typed_storage_matches_compiled_monitoring(load, solar, expected_rate):
    """Independent charge-cap, discharge and balanced-bus examples cover both paths."""
    from tools.boat_analysis.generated import monitoring_power

    typed = numerical_value(
        scalar_calculation(
            load_model(),
            "BlueDogMissionEnergy::CandidateRateW",
            arguments=[load, solar, 1, True, 0.9, 0.9, 50, 1],
        )
    )
    compiled = monitoring_power(
        x=[200, 500, 60, load, 0, solar, 1, 0.9, 0.9, 50, 1, 0, 40, 3600]
    ).as_array()
    assert typed == pytest.approx(expected_rate)
    assert compiled[0] == pytest.approx(200 + expected_rate)
