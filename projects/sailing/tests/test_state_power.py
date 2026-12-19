"""Check ship-control power selection, physical support and paired denominators."""

import argparse
from copy import deepcopy
from math import pi

import pytest

from projects.sailing.analysis import state_power as study
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values, load_model

pytestmark = pytest.mark.integration


def _args(*flags):
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    return parser.parse_args(flags)


def test_energy_input_boundaries():
    """A trial must be explicit, local to V2 economy and separate from archived studies."""
    for options in [
        ("straight", "--dynamic-power"),
        (
            "straight",
            "--policy",
            "economy",
            "--navigation",
            "legacy",
            "--low-power-control",
            "damped",
        ),
        ("rough", "--policy", "predictive", "--low-power-control", "adaptive"),
        ("--repeat", "batch.json", "--dynamic-power", "--policy", "economy"),
        ("optimize", "--dynamic-power", "--policy", "economy"),
    ]:
        with pytest.raises(ValueError):
            nav._check_options(_args(*options))
    nav.validate_navigation([{}])


def test_dynamic_job_profiles():
    """Changing an installed rail on replay without an identified sensitivity fails."""
    c = loop.configuration()

    def job(*flags):
        args = _args("straight", "--policy", "economy", "--drive-rate", "1.45", *flags)
        loop.check_options(args)
        return nav.jobs(args, c)[0]

    base = job()
    assert "dynamic_power" not in base and "low_power_control" not in base
    new = job("--dynamic-power", "--low-power-control", "adaptive")
    assert new == base | dict(
        dynamic_power=nav.dynamic_power_inputs(), low_power_control="adaptive"
    )
    nav.validate_navigation([base, new])
    changed = deepcopy(new)
    changed["dynamic_power"]["electronics"]["busW"] += 0.02
    for bad in [
        changed,
        new | dict(policy="predictive"),
        new | dict(low_power_control="other"),
        new | dict(power=None),
    ]:
        with pytest.raises(ValueError):
            nav.validate_navigation([bad])


def test_models_and_mechanical_support():
    """Map the two catalog points to the wing and preserve K/efficiency elsewhere."""
    names = ("state-power.sysml", "drive-energy.sysml", "low-power-control.sysml")
    assert not [d for d in load_model().diagnostics if any(s in str(d) for s in names)]
    p = nav.power_profiles()
    d = p["nominal"]["drive"]
    for field in ("efficient", "adverse"):
        v = p[field]["drive"]
        for axis in study.AXES:
            assert (v[axis + "NmPerA"] / v[axis + "Gear"]) == pytest.approx(
                d[axis + "NmPerA"] / d[axis + "Gear"]
            )
    s = analysis_values(nav.GEARMOTOR)
    g = p["gearmotor"]["drive"]
    assert not g["wingLocked"] and d["wingLocked"]
    assert g["wingLimitA"] == d["wingLimitA"]
    assert g["wingOhm"] * s["extrapolatedStallA"] == pytest.approx(d["railV"])
    assert s["loadedRpm"] * 2 * pi / 60 / s["ratio"] == pytest.approx(s["desiredRate"])
    assert g["wingNmPerA"] * (s["loadedA"] - g["wingFreeA"]) == pytest.approx(
        s["torqueNm"]
    )
    assert g["wingNmPerA"] / g["wingGear"] == pytest.approx(s["shaftEmfVPerRadS"])
    # Vendor peak-efficiency point and modeled motor terminal demand are distinct.
    assert abs(s["dataW"] - s["fitW"]) < 0.1 * s["dataW"]


def test_mixed_results_keep_costs_and_misses():
    """All consumed Wh matter, including late, partially sampled and aborted routes."""
    good = dict(
        cells=2,
        total_cells=2,
        terminal="finish",
        time_ms=30000,
        tacks=0,
        eligible_cells=[0, 1],
        eligible=3,
        attempts=5,
        longest_gap_ms=10000,
        rms_cross_m=1.0,
        reserve_margin_wh=130.0,
        retrieval_requests=0,
        collision=False,
        near=False,
        entered_exclusion=False,
        helm={"over_torque": 0},
    )
    incomplete = good | dict(
        terminal="timeout",
        cells=1,
        eligible_cells=[1],
        eligible=1,
        longest_gap_ms=20000,
    )
    m = study.mission([good, incomplete], [good, good])
    assert m["attempts"] == 10 and m["eligible"] == 4 and m["coveredFinishes"] == 1
    assert m["lost"] == 1 and m["longerGaps"] == 1
    assert study._cost({"scoped": 3}, m)["scoped"] == dict(
        perCoveredFinish=3, perEligible=0.75
    )
    missing = study.mission([incomplete], [good])
    assert study._cost({"scoped": 1}, missing)["scoped"]["perCoveredFinish"] is None


def test_one_held_out_screen_without_traffic():
    """Exercise native meter and trajectories on a separate development draw."""
    _, batch, index = study.schedule(2, small=True)
    ordinary = [p for p in index if p["block"] == "ordinary"]
    assert len(ordinary) == 24
    for p in ordinary:
        job = batch["jobs"][p["arms"]["reference"]]
        assert job["scenario"]["actor"] is None and not job["scenario"]["false_alarm"]
    assert any(p["case"] == "beatSwell" for p in ordinary)
    # Execute one matched set per test condition. Do not reuse study outcomes.
    selected = []
    jobs = []
    for case in ("beatSwell", "rough", "Stuck", "Dropout"):
        p = next(q for q in index if q["case"] == case)
        arms = {}
        for key, i in p["arms"].items():
            arms[key] = len(jobs)
            jobs.append(batch["jobs"][i])
        selected.append(p | dict(arms=arms))
    data = batch | dict(jobs=jobs)
    nav.validate_navigation(jobs)
    results = loop.execute(loop.build(), data)
    checks = study.verify(data, results, selected)
    assert checks["gearmotor"] == 4
    row = deepcopy(results[selected[0]["arms"]["adaptive"]])
    row["metrics"]["dynamic_power"]["wh"]["mcu"] += 0.01
    with pytest.raises(ValueError):
        study.verify_meter(row)


def test_hardware_support_keeps_all_expenditure():
    """Mechanical success cannot hide an electrical or timing exceedance."""
    channel = dict(limited_s=0, above_rating_s=0)
    d = dict(activity=dict(overruns=0), wing=channel, rudder=channel)
    m = dict(
        terminal="finish",
        cells=6,
        total_cells=6,
        eligible=8,
        helm=dict(over_torque=0),
        dynamic_power=d,
    )
    unsupported = [
        m | dict(dynamic_power=d | dict(wing=channel | dict(limited_s=0.01))),
        m | dict(dynamic_power=d | dict(rudder=channel | dict(above_rating_s=0.02))),
        m | dict(dynamic_power=d | dict(activity=dict(overruns=1))),
        m | dict(helm=dict(over_torque=1)),
    ]
    assert (
        study._support(unsupported, {"scoped": 1})["scopedWhPerCoveredFinish"] is None
    )
    out = study._support([m, *unsupported], {"scoped": 2})
    assert out["attempts"] == 1 and out["eligible"] == 8
    assert out["scopedWhPerCoveredFinish"] == 2 and out["scopedWhPerEligible"] == 0.25
