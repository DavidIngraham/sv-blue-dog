"""Check the W105 brushless drive from winding conventions through power metering."""

import argparse
from math import atan, pi, sqrt

import pytest

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values, load_model
from tools.boat_analysis.optimization.worm import stress

pytestmark = pytest.mark.integration


def _args(*flags):
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    return parser.parse_args([str(flag) for flag in flags])


def _trial(*flags):
    return _args("straight", "--policy", "economy", "--worm-drive", *flags)


def test_winding_convention_and_grid():
    """Anchor per-phase SI values to the 22 °C 2250S012BX4 catalogue row."""
    assert not [d for d in load_model().diagnostics if "worm-drive.sysml" in str(d)]
    motors = nav.worm_profiles()
    assert len(motors) == 4
    p = motors["2250S012BX4"]
    assert p["resistanceOhm"] * 2 == pytest.approx(1.55)
    assert p["inductanceH"] * 2 == pytest.approx(62.8e-6)
    assert p["motorViscousNmPerRadS"] * 2 * pi / 60 == pytest.approx(2.6e-7)
    assert p["currentLimitA"] == pytest.approx(1.66 * 0.78 * sqrt(2))
    assert p["torqueNmPerA"] * p["currentLimitA"] == pytest.approx(0.019 * 1.66)
    limits = analysis_values(nav.WORM_SEARCH)
    for w in motors.values():
        nav._check_worm(w, motors, limits)
        # A direct single-start stage cannot reach W105 despite zero losses.
        assert (
            max(limits["teeth"]) * w["torqueNmPerA"] * w["currentLimitA"]
            < limits["rating"]
        )
        for stressed in stress(w, limits).values():
            nav._check_worm(stressed, motors, limits)


def test_selection_and_replay(tmp_path):
    """Bind a complete legal profile by file. Repeats must preserve W105."""
    c = loop.configuration()
    base = nav.jobs(_args("straight", "--policy", "economy"), c)[0]
    assert "worm" not in base and "dynamic_power" not in base
    p = nav.worm_profiles()["2250S018BX4"] | dict(
        ratio=240, leadRad=atan(1 / 16), sleepMs=10, wakeBandRad=0.012
    )
    profile = tmp_path / "selected.json"
    loop.write(profile, p)
    job = nav.jobs(_trial(profile), c)[0]
    assert job["worm"] == p
    assert job["dynamic_power"] == nav.dynamic_power_inputs()
    assert job["section"]["installation"]["rate"] == p["loadedRateRadS"]
    batch = tmp_path / "batch.json"
    loop.write(batch, dict(schema=1, config=c, jobs=[job], workers=1))
    assert nav.jobs(_args("--repeat", batch), c) == [job]
    for change in (
        dict(worm=p | dict(torqueNmPerA=0.08)),
        dict(rig=job["rig"] | dict(mast=0)),
        dict(dynamic_power=None),
    ):
        with pytest.raises(ValueError):
            nav.validate_navigation([job | change])


def test_malformed_selection(tmp_path):
    """Reject an incompatible launcher, mixed windings, grid drift and unknown keys."""
    c = loop.configuration()
    name = "2250S012BX4"
    for args in (
        _args("straight", "--worm-drive", name),
        _trial(name, "--navigation", "legacy"),
        _trial(name, "--drive-rate", 1),
        _trial(name, "--camber", 1),
        _trial("unknown"),
        _trial(name, "--repeat", "saved.json"),
    ):
        with pytest.raises(ValueError):
            nav.jobs(args, c)
    profile = tmp_path / "custom.json"
    p = nav.worm_profiles()[name]
    for change in (
        dict(inductanceH=57.5e-6),
        dict(ratio=530),
        dict(leadRad=0.02),
        dict(standbyW=True),
        dict(sleepMs=20.5),
        dict(extra=0),
    ):
        loop.write(profile, p | change)
        with pytest.raises(ValueError):
            nav.jobs(_trial(profile), c)


def test_closed_loop_energy_and_frame_contract():
    """The wing replaces the meter once, including the final partial sleep cycle."""
    c = loop.configuration()
    jobs = [
        nav.jobs(_trial("2250S012BX4", "--step-ms", step), c)[0] for step in (20, 10, 5)
    ]
    rows = loop.execute(loop.build(), dict(schema=1, config=c, jobs=jobs, workers=2))
    assert len(rows) == len(jobs)
    for row, job in zip(rows, jobs, strict=True):
        trace, m = row["trace"], row["metrics"]
        assert trace["worm_profile"] == job["worm"]
        assert all(
            {"idA", "iqA", "angleRad", "busW", "tripped"} <= f["worm"].keys()
            for f in trace["frames"]
        )
        w = m["worm"]
        assert w["elapsedS"] == pytest.approx(m["time_ms"] / 1000)
        assert w["elapsedS"] == pytest.approx(
            sum(w[k] for k in ("activeS", "wakingS", "sleepS", "disabledS"))
        )
        assert w["wakes"] > 0 and w["peakW"] > w["meanW"] > w["standbyW"]
        assert w["busWh"] == pytest.approx(
            sum(
                w[k]
                for k in (
                    "mechanicalWh",
                    "gearLossWh",
                    "copperWh",
                    "driverWh",
                    "inverterWh",
                    "wakeWh",
                    "magneticWh",
                )
            )
        )
        assert w["busWh"] * 3600 == pytest.approx(w["meanW"] * w["elapsedS"])
        assert m["dynamic_power"]["wh"]["wing"] == pytest.approx(w["busWh"])
        assert m["power"]["wh"]["wing"] == pytest.approx(w["busWh"])
