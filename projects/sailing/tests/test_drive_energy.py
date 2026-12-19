"""Validate the optional electrical meter through real W105 MEMS voyages."""

import math

import pytest

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.model.runtime import load_model, scalar_calculation

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def records():
    """Vary software selection, faults, actuator supply and solar independently."""
    _, c, args, p, layout, profiles = wing._inputs()
    base = next(
        j
        for b, k, j in wing._cases(c, args, layout, profiles)
        if b == "ordinary" and k == "straight"
    )
    ref = (
        base
        | nav.navigation_inputs()
        | dict(seed=21897, policy="economy", power=p, trace=True)
    )
    profile = nav.dynamic_power_inputs()
    v = ref | dict(dynamic_power=profile)
    s = v["scenario"]
    jobs = {
        "legacy": ref,
        "v2": v,
        "gear": v | dict(dynamic_power=nav.power_profiles()["gearmotor"]),
        "servo": v
        | dict(
            dynamic_power=profile
            | dict(drive=profile["drive"] | dict(wingLocked=False))
        ),
        # A post-trim jam can spend time inside the 0.22 rad servo monitor.
        # Seize before initial trim as well to exercise the inhibit boundary.
        "jam": v | dict(scenario=s | dict(fault="Stuck", onset=0.1)),
        "jam_after_trim": v | dict(scenario=s | dict(fault="Stuck")),
        "limited": v
        | dict(dynamic_power=profile | dict(drive=profile["drive"] | dict(railV=0.5))),
        "overwork": v
        | dict(
            dynamic_power=profile
            | dict(electronics=profile["electronics"] | dict(clockMHz=0.2))
        ),
        "powered": v | dict(power=p | dict(solar=True), low_power_control="adaptive"),
        "outage": v | dict(scenario=s | dict(fault="Dropout")),
    }
    batch = dict(schema=1, config=c, jobs=list(jobs.values()), workers=2)
    rows = loop.execute(loop.build(), batch)
    return dict(zip(jobs, rows, strict=True))


def test_bus_components_and_storage_close(records):
    """Check each retained allowance once, drive losses, and battery integration."""
    for key, row in records.items():
        m = row["metrics"]
        if key == "legacy":
            assert "dynamic_power" not in m
            continue
        d = m["dynamic_power"]
        wh = d["wh"]
        assert d["bridge_error_w"] < 1e-9
        assert d["elapsed_s"] == pytest.approx(m["time_ms"] / 1000)
        assert wh["bus"] == pytest.approx(m["power"]["wh"]["bus"])
        assert wh["battery"] == pytest.approx(m["used_wh"], abs=1e-8)
        assert wh["drives"] == pytest.approx(wh["wing"] + wh["rudder"])
        assert wh["state"] == pytest.approx(
            sum(wh[k] for k in ("mcu", "imu", "mag", "gnss", "wind", "idle"))
        )
        assert wh["scoped"] == pytest.approx(wh["state"] + wh["drives"])
        assert wh["bus"] == pytest.approx(
            sum(
                wh[k]
                for k in (
                    "scoped",
                    "support_residual",
                    "attitude_residual",
                    "allocation_margin",
                    "retained",
                    "payload",
                    "solar_support",
                    "safety_floor",
                )
            )
        )
        assert wh["bus"] > wh["scoped"] > 0
        assert d["peak"]["scoped"] >= wh["scoped"] * 3600 / d["elapsed_s"]
        for shaft in ("wing", "rudder"):
            a = d[shaft]
            assert a["mechanical_wh"] == pytest.approx(
                a["free_wh"] + a["friction_wh"] + a["opposed_wh"]
            )
            assert wh[shaft] == pytest.approx(
                sum(
                    a[k]
                    for k in (
                        "mechanical_wh",
                        "gear_loss_wh",
                        "copper_wh",
                        "driver_wh",
                        "conversion_wh",
                    )
                )
            )
            assert a["enabled_s"] + a["disabled_s"] == pytest.approx(d["elapsed_s"])
            assert a["hold_s"] + a["moving_s"] + a["stall_s"] == pytest.approx(
                a["enabled_s"]
            )
            assert (
                a["peak_a"]
                <= row["job"]["dynamic_power"]["drive"][shaft + "LimitA"] + 1e-9
            )
    assert records["powered"]["metrics"]["dynamic_power"]["wh"]["solar"] > 0


def test_signed_load_and_native_electrical_law(records):
    """A fed axis can absorb externally assisted work, never regenerate it."""
    row = records["v2"]
    trace = row["trace"]
    assert (
        trace["dynamic_power_profile"]
        == row["job"]["dynamic_power"]
        == nav.dynamic_power_inputs()
    )
    d = row["job"]["dynamic_power"]["drive"]
    native = load_model()
    assert scalar_calculation(
        native, "BlueDogDriveEnergy::ComponentMarginW", arguments=[0.4, 0.15]
    ) == pytest.approx(0.25)
    assert scalar_calculation(
        native, "BlueDogDriveEnergy::ComponentMarginW", arguments=[0.4, 0.45]
    ) == pytest.approx(0.0)
    for shaft in ("wing", "rudder"):
        pts = [f["dynamic_power"][shaft]["point"] for f in trace["frames"][1:]]
        assert any(t["enabled"] for t in pts)
        assert any(not t["enabled"] and t["bus_w"] == d["disabledW"] for t in pts)
        assert all(t["bus_w"] >= 0 and t["current_a"] >= 0 for t in pts)
        assert all(
            t["assist_w"] == pytest.approx(max(0, t["load_nm"] * t["speed_rad_s"]))
            for t in pts
        )
        t = max(pts, key=lambda x: x["current_a"])
        value = scalar_calculation(
            native,
            "BlueDogDriveEnergy::DriveBusW",
            arguments=[
                t["output_w"],
                t["current_a"],
                d[shaft + "Ohm"],
                d[shaft + "Gear"],
                d["driveEfficiency"],
                t["driver_w"],
            ],
        )
        assert value == pytest.approx(t["bus_w"])


def test_active_hold_and_supplier_curve(records):
    """A servo under torque draws current as its motion decays toward zero."""
    locked = records["v2"]
    servo = records["servo"]
    gear = records["gear"]
    assert locked["job"]["dynamic_power"]["drive"]["wingLocked"] is True
    assert gear["job"]["dynamic_power"]["drive"]["wingLocked"] is False
    assert locked["metrics"]["dynamic_power"]["wing"]["hold_s"] > 0
    assert (
        servo["metrics"]["dynamic_power"]["wing"]["copper_wh"]
        > locked["metrics"]["dynamic_power"]["wing"]["copper_wh"]
    )
    assert gear["metrics"]["dynamic_power"]["wing"]["free_wh"] > 0
    for row in (gear, servo):
        pts = [f["dynamic_power"]["wing"]["point"] for f in row["trace"]["frames"]]
        holds = [
            p
            for p in pts
            if p["enabled"]
            and abs(p["speed_rad_s"]) < 1e-3
            and abs(p["load_nm"]) > 0.001
        ]
        assert holds and all(p["current_a"] > 0 for p in holds)


def test_grants_replay_and_infeasible_cases(records):
    """Do not add a full grant at termination or charge idle as active work."""
    for name in ("v2", "outage", "powered"):
        row = records[name]
        m = row["metrics"]
        d = m["dynamic_power"]
        a = d["activity"]
        grants = [
            f["activity"]
            for f in row["trace"]["frames"]
            if f["ns"] < m["time_ms"] * 1_000_000
        ]
        assert len(grants) == a["grants"]
        for k in grants[0]:
            assert sum(g[k] for g in grants) == a[k]
        assert a["imu"] > a["gnss"] > 0 and a["replay_imu"] > 0
        assert a["control"] > 0 and a["planning"] > 0
        e = row["job"]["dynamic_power"]["electronics"]
        assert math.isclose(
            a["cycles"] / e["clockMHz"] / 1e6,
            a["busy_s"] + a["pending_s"],
            abs_tol=1e-8,
        )
        assert a["busy_s"] + a["sleep_s"] == pytest.approx(d["elapsed_s"])
        assert d["gnss_acq_s"] == pytest.approx(min(d["elapsed_s"], e["gnssAcqS"]))
    jam = records["jam"]["metrics"]
    assert (
        jam["retrieval_requests"] == 1 and jam["dynamic_power"]["wing"]["stall_s"] > 0
    )
    late = records["jam_after_trim"]["metrics"]["dynamic_power"]["wing"]
    assert late["stall_s"] > 0 and late["copper_wh"] > 0
    assert records["outage"]["metrics"]["retrieval_requests"] == 1
    assert records["limited"]["metrics"]["dynamic_power"]["wing"]["limited_s"] > 0
    assert records["overwork"]["metrics"]["dynamic_power"]["activity"]["overruns"] > 0
