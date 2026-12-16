"""Independent physical limits and integration contracts for wave monitoring."""

from copy import deepcopy
import math

import numpy as np
import pytest

from tools.boat_analysis.environment.trajectories import Weather
from tools.boat_analysis.generated import monitoring_balance, monitoring_dispersion
from tools.boat_analysis.mission.dock_monitoring import simulate_docked
from tools.boat_analysis.mission.dock_study import concepts
from tools.boat_analysis.mission.engine import mission_inputs
from tools.boat_analysis.mission.wave_monitoring import WavePropulsion, wet_disk
from tools.boat_analysis.mission.wave_monitoring_study import (
    configuration,
    ConstantWaveEnvironment,
)
from tools.boat_analysis.model.runtime import load_model, numerical_value

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def c():
    """Identified native monitoring configuration, copied by each solver."""
    return configuration()


def solve(
    c,
    *,
    wind=4,
    bearing=270,
    speed=1.2,
    current=0.4,
    heading=0,
    waves=(),
    sail=True,
    **options,
):
    """One operating condition with explicit earth-fixed wind and water current."""
    return WavePropulsion(c, **options).solve(
        speed,
        heading,
        Weather(bearing, wind, current, 0),
        np.array([-current, 0]),
        waves,
        sail,
        1.15 if sail else 1,
    )


def test_apparent_wind_uses_ground_speed_and_current(c):
    """Downwind 4 m/s air minus 0.8 m/s ground gives 3.2 m/s apparent wind."""
    a = solve(c)
    assert a["minimumApparentMps"] == pytest.approx(3.2)
    b = solve(c, speed=1.4, current=0.6)
    assert b["minimumApparentMps"] == pytest.approx(3.2)
    opposite = solve(c, heading=math.pi, speed=0.4)
    assert opposite["minimumApparentMps"] == pytest.approx(4.8)


def test_zero_wind_has_no_free_sail_energy_and_rig_penalty(c):
    """Apparent wind created by a motor cannot become a propulsion energy source."""
    e = solve(c, wind=0, sail=False)
    s = solve(c, wind=0)
    assert s["sailN"] == 0
    assert s["motorW"] > e["motorW"]
    assert solve(c, wind=0, waves=[(0.4, 5, 90)])["sailN"] == 0


def test_both_thrusts_balance_and_retention_costs_power():
    """5 N sail plus 15 N effective motor balances 20 N; half wet needs 30 N command."""
    r = monitoring_balance(x=[1, 20, 1, 0, 5, 0.5, 45, 40]).as_array()
    assert r[[0, 2, 3, 4]] == pytest.approx([0, 5, 15, 30])
    assert r[1] == pytest.approx(40 * (30 / 20) ** 1.5)


def test_saturated_speed_is_force_root_not_a_grid_endpoint(c):
    """Calm electric saturation has the analytic square-root speed."""
    r = solve(c, wind=0, sail=False, speed=2)
    assert r["waterSpeedMps"] == pytest.approx(
        math.sqrt(c["motorMaxThrustN"] / c["resistanceNPerMps2"]), abs=1e-4
    )
    assert abs(r["forceResidualN"]) < c["forceToleranceN"]


def test_dispersion_and_encounter_frames(c):
    """Intrinsic plus current Doppler equals earth frequency; encounter uses ground motion."""
    k, sigma, encounter, disc = monitoring_dispersion(
        x=[3, -0.4, 0.8, c["gravity"]]
    ).as_array()
    omega = 2 * math.pi / 3
    assert sigma - 0.4 * k == pytest.approx(omega)
    assert encounter == pytest.approx(omega - 0.8 * k)
    assert disc > 0
    blocked = monitoring_dispersion(x=[1, -1, 0, c["gravity"]]).as_array()
    assert blocked[3] < 0


def test_motion_changes_point_apparent_wind_and_is_phase_refinable(c):
    """Finite wave pitch changes mast velocity; finer quadrature retains the mean."""
    waves = [(0.4, 5, 90)]
    moving = solve(c, waves=waves, wind=8, bearing=225)
    fixed = solve(c, waves=waves, wind=8, bearing=225, motion_enabled=False)
    assert moving["maximumApparentMps"] > moving["minimumApparentMps"]
    assert fixed["maximumApparentMps"] == pytest.approx(fixed["minimumApparentMps"])
    fine = solve(c, waves=waves, wind=8, bearing=225, phases=48)
    assert fine["motorW"] == pytest.approx(moving["motorW"], rel=0.03, abs=0.1)


def test_zero_wave_motion_ablation_is_identical(c):
    """Removing nonexistent wave motion changes no operating quantity."""
    assert solve(c) == solve(c, motion_enabled=False)


def test_wet_disk_geometry_and_unpowered_airborne_propeller(c):
    """Disk geometry is bounded and zero immersion never creates thrust."""
    assert wet_disk(np.array([-1, 0, 1]), 1) == pytest.approx([0, 0.5, 1])
    x = monitoring_balance(x=[1, 20, 1, 0, 0, 0, 45, 40]).as_array()
    assert x[3] == 0 and x[0] < 0 and x[1] > 0


def test_short_steep_wave_is_not_accepted_coverage(c):
    """A diagnostic calculation beyond the linear guard earns no coverage."""
    r = solve(c, waves=[(1.2, 2, 90)], wind=8)
    assert not r["modelCovered"] and not r["observationEligible"]
    assert np.isfinite(list(v for v in r.values() if isinstance(v, float))).all()


def test_sampling_limit_separate_from_model_domain(c):
    """A solvable motion can still violate the provisional instrument tolerance."""
    strict = dict(c, observationAccelerationMps2=1e-5)
    r = solve(strict, waves=[(0.4, 5, 90)], sail=False)
    assert r["modelCovered"] and not r["observationEligible"]


def test_heel_is_a_roll_bound_and_sail_can_furl_for_sampling(c):
    """Do not add heel to pitch; furl if heel would spoil a usable beam-wave observation."""
    following = solve(c, wind=8, bearing=225, waves=[(0.8, 5, 90)])
    assert following["sailN"] > 0
    assert following["modelCovered"] and following["observationEligible"]
    beam = solve(c, wind=8, bearing=225, waves=[(0.8, 5, 0)])
    assert beam["sailN"] == 0
    assert beam["modelCovered"] and beam["observationEligible"]


def test_missing_and_invalid_inputs_fail(c):
    """Missing response data and nonfinite environment cannot imply calm water."""
    missing = deepcopy(c)
    del missing["naturalPeriodsS"]
    with pytest.raises(KeyError):
        WavePropulsion(missing)
    with pytest.raises(ValueError):
        solve(c, waves=[(0.4, 0, 90)])
    with pytest.raises(ValueError):
        solve(c, wind=float("nan"))


def test_native_parity_and_objectives():
    """The compiled adapter and native interpreter agree on force accounting."""
    x = [1.2, 20, 1.15, 3, 6, 0.8, 45, 40]
    native = numerical_value(
        load_model().calc("BlueDogWaveMonitoringAnalysis::Balance", arguments=[x]).value
    )
    assert monitoring_balance(x=x).as_array() == pytest.approx(native)
    r = load_model().run_analysis("BlueDogWaveMonitoringVerification::boundaries")
    assert r.satisfied, [v.explain() for v in r.verdicts]


def test_cycle_hook_keeps_charging_and_no_observation_credit(c):
    """Motion-ineligible sensing cannot stop geometric circuits or create observations."""
    short = dict(
        c,
        initialWh=450,
        dockXY=[250, 0],
        transectXY=[300, 0, 500, 0],
        stationXY=[400, 0],
        revisitSeconds=1800,
        maximumSortieS=900,
        returnMarginWh=5,
        stepSeconds=10,
        observationAccelerationMps2=1e-5,
    )
    concept = next(v for v in concepts(load_model()).values() if not v["sail"])
    env = ConstantWaveEnvironment(4, 270, 0, 0.2, 5, 90)
    a = simulate_docked(
        short,
        concept,
        mission_inputs(),
        env,
        task="transect",
        hours=1,
        propulsion=WavePropulsion(short),
    )
    assert a["circuits"] > 0 and a["successfulCaptures"] > 0
    assert a["gridWh"] > 0
    assert a["opportunityS"] == 0 and a["completedObservationCircuits"] == 0


def test_solver_does_not_leak_mutable_results(c):
    """Callers cannot mutate an operating point held in the exact memoization."""
    solver = WavePropulsion(c)
    args = (1.2, 0, Weather(270, 4, 0.4, 0), np.array([-0.4, 0]), (), True, 1.15)
    first = solver.solve(*args)
    first["motorW"] = -1
    assert solver.solve(*args)["motorW"] >= 0
