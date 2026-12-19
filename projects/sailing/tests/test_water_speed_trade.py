"""Independent selector, water-log, mission counterfactual and censoring checks."""

import argparse
import math

import numpy as np
import pytest

from projects.sailing.analysis import water_speed_retained as audit
from projects.sailing.analysis import water_speed_trade as water
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values, load_model

pytestmark = pytest.mark.integration


def parse(*flags):
    """Read the public sailing command's option grammar."""
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    return parser.parse_args(flags)


@pytest.fixture(scope="module")
def profile():
    """Bind the current native sensitivity profile, rejecting local warnings."""
    assert not [
        d for d in load_model().diagnostics if "water-speed-trade.sysml" in str(d)
    ]
    return analysis_values(water.INPUTS)


def test_selectors_and_archives():
    """Independent switches preserve default and original trial job shapes."""
    c = loop.configuration()

    def job(*flags):
        return nav.jobs(parse("straight", *flags), c)[0]

    base = job()
    assert "estimators" not in base
    assert job("--estimation-trial") == base | dict(estimation_trial=True)
    modes = dict(current="trial", wave="baseline", tracking="baseline")
    selected = job("--current-estimator", "trial")
    assert selected == base | dict(estimators=modes)
    assert job("--wave-estimator", "monitor")["estimators"]["wave"] == "monitor"
    assert (
        job("--policy", "economy", "--tracking-estimator", "guarded")["estimators"][
            "tracking"
        ]
        == "guarded"
    )
    nav.validate_navigation([base, selected])
    for options in (
        ("--estimation-trial", "--wave-estimator", "trial"),
        ("--navigation", "legacy", "--current-estimator", "trial"),
        ("--tracking-estimator", "guarded"),
        ("--repeat", "unused", "--wave-estimator", "baseline"),
    ):
        with pytest.raises(ValueError):
            job(*options)
    for bad in (
        dict(estimators={}),
        dict(estimators=None),
        dict(estimators=modes | dict(current="meter")),
        dict(estimators=modes | dict(oops="extra")),
        dict(estimators=modes | dict(tracking="trial")),
        dict(estimation_trial=True),
    ):
        with pytest.raises(ValueError):
            nav.validate_navigation([selected | bad])


def test_noise_replay_dead_band_and_outage(profile):
    """A paused or dry sensor cannot provide a made-up stationary solution."""
    t = np.array(
        [0, 200, 400, 600, profile["lostPeriodMs"] - profile["lostDurationMs"]]
    )
    rot = np.tile(np.eye(3), (len(t), 1, 1))
    local = np.zeros((len(t), 3))
    local[:, 0] = [
        0,
        0.4 * water.KNOT,
        profile["paddleLinearKn"] * water.KNOT,
        1.0,
        1.0,
    ]
    p = profile | dict(alignmentDeg=0)
    args = (
        p,
        "dropout",
        123,
        t,
        rot,
        local,
        np.array([1, 1, 1, 0, 1]),
        np.zeros_like(local),
    )
    records, counts = water.sensor(*args)
    assert records == water.sensor(*args)[0]
    assert counts == dict(captures=5, dry=1, dropout=1, belowStart=1, belowLinear=2)
    assert [x.capture for x in records["paddle"]] == [400]
    assert [x.capture for x in records["vector"]] == [0, 200, 400]
    assert records["paddle"][0].port is None
    assert records["vector"][0].port is not None


def test_offset_and_causal_ages(profile):
    """Right-hand lever arm at +x moves to port with positive yaw rate."""
    lever = profile["offsetM"]
    obs = water.Navigation(
        100, np.array([0.5, 0.2, 0.0]), np.eye(3), np.array([0.0, 0.0, 1.0])
    )
    log = water.Packet(0, 200, 0.65, 0.1 + lever[0])
    assert water.residual(log, obs, lever) == pytest.approx([-0.15, 0.1])
    scalar = water.Packet(0, 200, 0.65, None)
    assert water.residual(scalar, obs, lever) == pytest.approx([-0.15, 0.2])
    a, b, c, d = list(
        water.estimates(
            [log],
            {0: obs},
            [199, 200, profile["staleMs"], profile["staleMs"] + 1],
            profile,
        )
    )
    assert a is None and d is None
    assert b == pytest.approx(c)
    assert list(water.estimates([log], {}, [300], profile)) == [None]
    assert list(
        water.estimates([water.Packet(10, 5, 0.2, 0.1)], {10: obs}, [100], profile)
    ) == [None]


def test_service_and_energy_trade(profile):
    """Combined shore visits reset a cleaning interval and avoid double counting."""
    p = profile
    assert p["nominalMotorW"] == pytest.approx(
        p["motorCoefficient"] * p["surveyMps"] ** 3
    )
    b = water.burden(p)
    assert all(
        m["extra"] == 0 for m in b["trips"] if m["service_days"] <= m["clean_days"]
    )
    week = next(
        m for m in b["trips"] if m["service_days"] == 7 and m["clean_days"] == 3
    )
    assert (week["routine"], week["extra"]) == (4, 8)
    assert all(
        m["avoided_motor_min_day"] * p["nominalMotorW"] / 60
        == pytest.approx(m["bus_wh_day"])
        for m in b["power"]
    )


def test_forecasts_and_missing_policy(profile):
    """Unknown navigation never provides a forecast. Countercurrent changes passage time."""
    speed = 0.5
    cmd = water.decide(None, 1, speed, profile)
    assert cmd.assisted and cmd.predicted_s is None
    assert not water.decide(None, 1, speed, profile, False).assisted
    good = water.decide((-0.05, 0.1), 1, speed, profile)
    bad = water.decide((-0.4, 0.1), 1, speed, profile)
    assert not good.assisted and bad.assisted
    assert water.outcome(good, (-0.05, 0.1), 1, profile)[
        "forecast_abs_s"
    ] == pytest.approx(0)
    failed = water.outcome(good, (-0.7, 0.1), 1, profile)
    assert failed["window"] == 0 and failed["forecast_count"] == 0
    missed = water.outcome(bad, (-0.4, -0.2), 1, profile)
    assert missed["window"] == 0 and math.isfinite(missed["motor_wh"])


def test_no_savings_credit_for_missed_arrivals(profile):
    """Only a retained arrival earns credit. Even a failed trip can cost energy."""
    rows = []
    for method, outcomes in [
        ("unaided", [(True, 5), (True, 8)]),
        ("paddle", [(False, 0), (False, 11)]),
        ("vector", [(True, 3), (False, 0)]),
    ]:
        decisions = {
            f"{speed}/{sign}/{fallback}": dict(window=ok, motor_wh=energy)
            for speed in profile["sailingMps"]
            for fallback in ("sail", "assist")
            for sign, (ok, energy) in zip((-1, 1), outcomes, strict=True)
        }
        row = dict(
            index=0, ms=5000, variant="clean", method=method, decisions=decisions
        )
        rows.extend([row, row | dict(ms=10000, decisions={})])
    scores = audit.retained(rows, profile)
    paddle, vector = scores["clean/paddle/0.5/sail"], scores["clean/vector/0.5/assist"]
    assert paddle["saved_wh"] == -3 and paddle["max_hours"] is None
    assert vector["saved_wh"] == 2 and vector["planned"] == 4
    assert vector["retained"] == 1 and vector["lost"] == 1
    assert vector["saved_wh_day"] == pytest.approx(2 * 86400 / profile["revisitS"] / 4)
    with pytest.raises(ValueError):
        audit.retained(rows[:-1], profile)
