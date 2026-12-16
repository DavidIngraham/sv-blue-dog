"""V2 local drive energy, monitoring and public sailing CLI contracts."""

import argparse
from math import atan

import pytest

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values, load_model

pytestmark = pytest.mark.integration


def _args(value, *flags):
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    return parser.parse_args(
        [
            "straight",
            "--policy",
            "economy",
            "--worm-drive",
            str(value),
            "--step-ms",
            "10",
            *flags,
        ]
    )


def test_native_grid_and_independent_motor_columns():
    """Keep ordered W105 settings and the larger winding distinct."""
    assert not [
        d
        for d in load_model().diagnostics
        if any(n in str(d) for n in ("wing-health.sysml", "worm-assembly.sysml"))
    ]
    motors = nav.worm_assemblies()
    assert set(motors) == set(nav.worm_profiles()) | {"3268G018BX4"}
    limits = nav.worm_limits()
    assert limits["standbyBudgetW"] == pytest.approx(0.0031)
    assert limits["cyclesPerControl"] == pytest.approx(1300)
    assert motors["3268G018BX4"]["motorInertiaKgM2"] == pytest.approx(63e-7)
    grid = list(nav.worm_grid())
    assert len(grid) == (
        len(motors) * len(limits["teeth"]) * len(limits["preRatios"]) + 1
    ) * len(limits["quotients"])
    p = motors["2250S012BX4"]
    for design, w in grid:
        assert w["ratio"] == design["preRatio"] * design["teeth"] / design["starts"]
        assert w["leadRad"] == atan(design["starts"] / design["quotient"])
        assert w["v2"] is not p["v2"]
        nav._check_worm(w, motors, limits)
    assert p["activeW"] > p["standbyW"]
    assert p["inverterEfficiency"] == 1
    for result in nav.worm_v2_stress(p, limits).values():
        nav._check_worm(result, motors, limits)
    assert p["v2"]["chokeH"] > 0


def test_catalogue_ratio_inertia_and_speed_controls_are_bound():
    """Prevent an inertia-free 32GPT, gear substitutions and unsupported gains."""
    profiles, limits = nav.worm_assemblies(), nav.worm_limits()
    larger = profiles["3268G018BX4"]
    expected = larger["motorInertiaKgM2"] + 274e-9
    assert limits["speedTauS"] == [0.025, 0.035, 0.045]
    gears = [(d, w) for d, w in nav.worm_grid() if w["ratio"] == 108]
    assert len(gears) == len(limits["quotients"])
    for d, w in gears:
        assert (d["motor"], d["teeth"], d["preRatio"]) == ("3268G018BX4", 30, 3.6)
        assert w["motorInertiaKgM2"] == pytest.approx(expected, abs=1e-14)
        for tau in limits["speedTauS"]:
            nav._check_worm(w | dict(speedTauS=tau), profiles, limits)
    trial = gears[0][1]
    for bad in (
        larger | dict(ratio=108),
        profiles["2250S012BX4"]
        | dict(ratio=108, motorInertiaKgM2=limits["matchedInertiaKgM2"]),
        trial | dict(ratio=120),
        trial | dict(speedTauS=0.040),
    ):
        with pytest.raises(ValueError):
            nav._check_worm(bad, profiles, limits)


def test_selection_and_missing_health_boundaries(tmp_path):
    """Only explicit V2 jobs accept aligned, positive health-report outages."""
    c = loop.configuration()
    for preset, gap in [
        ("2250S012BX4", (500, 100)),
        ("v2:2250S012BX4", (900, 0)),
        ("v2:2250S012BX4", (500, 101)),
        ("v2:bad", (500, 100)),
    ]:
        with pytest.raises(ValueError):
            nav.jobs(_args(preset, "--wing-health-gap-ms", *map(str, gap)), c)
    w = nav.worm_assemblies()["2250S012BX4"] | dict(
        ratio=300, positionTauS=0.14, sleepMs=50
    )
    profile = tmp_path / "choice.json"
    loop.write(profile, w)
    job = nav.jobs(_args(profile, "--wing-health-gap-ms", "1000", "900"), c)[0]
    assert job["worm"] == w
    assert job["worm_health"] == dict(dropFromMs=1000, dropToMs=1900)
    nav.validate_navigation([job])
    for bad in (
        dict(worm_health=dict(corruptMs=155)),
        dict(worm_health=dict(dropFromMs=1000, dropToMs=2000, corruptMs=1200)),
        dict(worm=w | dict(v2=w["v2"] | dict(monitorJ=0))),
        dict(worm=w | dict(v2=None)),
        dict(worm=w | dict(activeW=0)),
    ):
        with pytest.raises(ValueError):
            nav.validate_navigation([job | bad])


def test_complete_drive_energy_and_health_transport():
    """Reconcile six gate charges, sparse monitoring, inverter and delivered health."""
    c = loop.configuration()
    p = nav.worm_assemblies()["2250S012BX4"]
    spec = analysis_values(nav.WING_HEALTH)
    legacy = nav.jobs(_args("2250S012BX4"), c)[0]
    v2 = nav.jobs(_args("v2:2250S012BX4"), c)[0]
    outage = nav.jobs(
        _args("v2:2250S012BX4", "--wing-health-gap-ms", "2000", "3000"), c
    )[0]
    rows = loop.execute(
        loop.build(), dict(schema=1, workers=2, config=c, jobs=[legacy, v2, outage])
    )
    assert "worm_health_profile" not in rows[0]["trace"]
    assert "worm_health" not in rows[0]["metrics"]
    assert "ripplePpA" not in rows[0]["metrics"]["worm"]
    assert len(rows) == 3
    for row in rows[1:]:
        m = row["metrics"]
        reports = [
            p for p in row["trace"]["received"] if p["channel"] == spec["channel"]
        ]
        assert reports and all(
            p["received"] - p["capture"] == spec["delayMs"] for p in reports
        )
        assert row["trace"]["worm_health_profile"] == spec
        assert row["trace"]["worm_profile"] == p
        assert all("worm_health" in f for f in row["trace"]["frames"])
        w = m["worm"]
        detail = w
        assert w["busWh"] == pytest.approx(m["dynamic_power"]["wh"]["wing"])
        assert w["standbyW"] == pytest.approx(nav.worm_limits()["standbyBudgetW"])
        assert detail["gateWh"] * 3600 == pytest.approx(
            nav.worm_limits()["gateW"] * w["activeS"]
        )
        assert detail["monitorWh"] * 3600 == pytest.approx(
            detail["polls"] * p["v2"]["monitorJ"]
        )
        assert detail["ripplePpA"] > 0 and detail["rippleCopperWh"] <= w["copperWh"]
        assert w["inverterWh"] == pytest.approx(
            sum(
                detail[k]
                for k in ("conductionWh", "switchingWh", "gateWh", "capacitiveWh")
            )
        )
    fault = rows[-1]["metrics"]
    assert fault["worm_health"]["stale"]
    assert fault["retrieval_requests"] == 1
    assert fault["terminal"] == "await_team"
