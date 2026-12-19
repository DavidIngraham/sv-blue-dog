"""Controller, plant, stored-energy and shadow regressions on the live trial."""

import argparse
from copy import deepcopy
import json
import subprocess

import pytest

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.model.runtime import (
    load_model,
    numerical_value,
    scalar_calculation,
)
from projects.sailing.analysis.upwind import qualified

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def rig():
    """Bind the CLI's selected v2 installation once. No archived default loads."""
    c = loop.configuration()
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    args = parser.parse_args(
        [
            "beat",
            "--policy",
            "upwind",
            "--drive-rate",
            "0.85",
            "--step-ms",
            "10",
            "--held-out",
        ]
    )
    j = loop.jobs(args, c)[0]
    binary = loop.build()

    def run(jobs):
        return loop.execute(binary, dict(schema=1, config=c, jobs=jobs, workers=3))

    return c, j, run


def test_rebuilt_wing_isolated_from_rate_override_and_stale_power(rig):
    """Require fresh layouts and reject substitution of the historical budget."""
    from tools.boat_analysis.optimization import wing

    c, job, _ = rig
    layout = wing.voyage_layout(loop.UPWIND_WING, c, False)
    assert job["section"]["installation"]["rate"] == 0.85
    original = json.loads(loop.UPWIND_WING.read_text())
    assert layout["section"] == original["option"]["profiles"][0]
    layout["section"]["installation"]["rate"] = -1
    assert (
        wing.voyage_layout(loop.UPWIND_WING, c, False)["section"]
        == original["option"]["profiles"][0]
    )
    with pytest.raises(ValueError, match="live NR-01"):
        wing.voyage_layout(loop.UPWIND_WING, original["config"], False)


def test_balance_and_native_storage(rig):
    """Reconcile every metered category and the native one-bus discharge law."""
    c, j, run = rig
    power = j["power"]
    assert not power["solar"]
    row = run([j])[0]
    m = row["metrics"]
    z = m["power"]
    energy = z["wh"]
    parts = [
        "wing",
        "rudder",
        "compute",
        "perception",
        "services",
        "support",
        "payload",
        "safety_floor",
    ]
    assert sum(energy[v] for v in parts) == pytest.approx(energy["bus"])
    assert energy["solar"] == energy["support"] == 0
    assert all(
        energy[k] > 0 for k in ["wing", "rudder", "compute", "payload", "services"]
    )
    assert z["wing_rad"] > 0 and z["at_limit_s"] > 0
    assert energy["battery"] == pytest.approx(m["used_wh"], abs=1e-8)
    assert m["reserve_margin_wh"] == pytest.approx(
        c["initial"] - energy["battery"] - c["reserve"]
    )
    hours = m["time_ms"] / 3600000
    rate = scalar_calculation(
        load_model(),
        "BlueDogMissionEnergy::CandidateRateW",
        arguments=[
            energy["bus"] / hours,
            0,
            0,
            False,
            power["charge"],
            power["discharge"],
            power["chargeW"],
            power["lossW"],
        ],
    )
    assert -hours * numerical_value(rate) == pytest.approx(m["used_wh"], abs=1e-8)
    assert row["trace"]["frames"][-1]["power"] == z


def test_shadow_and_night(rig):
    """The time-integrated direct beam loses power to a moving solid wing."""
    _, j, run = rig
    s = j["scenario"] | dict(seconds=25)
    jobs = [
        j
        | dict(
            scenario=s,
            power=j["power"] | dict(solar=True, sunElevation=e, sunAzimuth=a),
        )
        for e, a in [(45, 180), (45, 0), (-5, 180)]
    ]
    south, north, dark = run(jobs)
    values = [r["metrics"]["power"]["wh"] for r in (south, north, dark)]
    for u in values[:2]:
        assert 0 < u["solar"] < u["unshaded"]
        assert u["support"] > 0
    assert values[0]["solar"] != pytest.approx(values[1]["solar"])
    assert values[2]["solar"] == values[2]["unshaded"] == 0
    assert values[2]["battery"] > values[0]["battery"]
    assert len({f["power"]["shade_fraction"] for f in south["trace"]["frames"]}) > 2
    assert south["metrics"]["position"] == dark["metrics"]["position"]


def test_charge_limit_and_storage_ceiling(rig):
    """Synthetic high-output panel forces the surplus branch and full bank cap."""
    c, j, run = rig
    p = j["power"] | dict(
        solar=True, sunElevation=90, efficiency=1.0, irradiance=1500, chargeW=1.0
    )
    row = j | dict(power=p, scenario=j["scenario"] | dict(seconds=1))
    capped, full = run([row, row | dict(power=p | dict(capacityWh=c["initial"]))])
    assert capped["metrics"]["used_wh"] == pytest.approx(
        -(1 - p["lossW"]) / 3600, abs=1e-9
    )
    assert full["metrics"]["used_wh"] == pytest.approx(0, abs=1e-9)
    assert full["metrics"]["power"]["curtailed_wh"] > 0
    bad = deepcopy(row)
    bad["power"]["transmission"] = 0
    with pytest.raises(subprocess.CalledProcessError):
        run([bad])


def test_faults_and_slow_control(rig):
    """A lost fix, stalled drive and protected reserve independently revoke authority."""
    c, j, run = rig
    slow = deepcopy(j)
    slow["section"]["installation"]["rate"] = 0.25
    jobs = [
        j
        | dict(
            scenario=loop.scenario(name, c, True)
            | dict(jonswap=j["scenario"]["jonswap"]),
            trace=False,
        )
        for name in (
            "stuck",
            "dropout",
            "combined",
            "reserve",
            "traffic_loss",
            "crossing",
        )
    ]
    results = run([slow, *jobs])
    assert results[0]["metrics"]["fault"] == "Turn"
    assert results[1]["metrics"]["power"]["stall_s"] > 0
    for row, reason in zip(
        results[1:-1], ("Servo", "Stale", "Stale", "Reserve", "Safety"), strict=True
    ):
        m = row["metrics"]
        assert m["fault"] == reason and m["retrieval_requests"] == 1
        assert m["terminal"] == "await_team"
    traffic = results[-1]["metrics"]
    assert (
        traffic["avoid_ms"] is not None
        and not traffic["near"]
        and not traffic["collision"]
    )
    assert (
        traffic["power"]["wh"]["compute"]
        > traffic["time_ms"] / 3600000 * j["power"]["computeW"]
    )


def test_options_and_qualification(rig, tmp_path):
    """Reject overrides of saved inputs and any new paired hazard at the target."""
    c, j, _ = rig
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    f = tmp_path / "trial.json"
    f.write_text(json.dumps(dict(schema=1, jobs=[j], config=c)), encoding="utf-8")
    for options in [
        ["--repeat", str(f), "--solar"],
        ["--sun-elevation", "35"],
        ["--policy", "upwind", "--drive-rate", "0"],
        ["--policy", "upwind", "--drive-rate", "2"],
    ]:
        with pytest.raises(ValueError):
            loop.jobs(parser.parse_args(options), c)
    baseline = dict(
        beat=dict(n=10, finishes=9),
        navigation=dict(allCells=9, both=8, unsafe=0),
        crossing=dict(finishes=10),
        faults=dict(unsafe=0, requests=2, n=2),
        newHazards=0,
    )
    assert not qualified(baseline, baseline, 0.90)
    failed = baseline | dict(
        newHazards=1, navigation=dict(allCells=8, both=7, unsafe=0)
    )
    assert set(qualified(failed, baseline, 0.90)) == {"hazard", "both", "allCells"}


def test_predictive_traffic_and_return(rig):
    """Hold the passing side on a spurious second report and resume sampling."""
    from projects.sailing.analysis import predictive as study

    c, _, run = rig
    wing = json.loads(loop.UPWIND_WING.read_text(encoding="utf-8"))
    _, traffic = study.fixtures(c, wing)
    blocks = study.groups([], traffic)
    jobs = [
        blocks[tag][i][1] | dict(policy="predictive", trace=True)
        for tag, i in [
            ("fresh", 66),
            ("fresh", 193),
            ("retained", 131),
            ("retained", 145),
            ("retained", 151),
            ("development", 0),
        ]
    ]
    for index, row in enumerate(run(jobs)):
        m = row["metrics"]
        assert m["terminal"] == "finish" and not m["collision"]
        assert m["cells"] == m["total_cells"] == 6
        if index < 2:
            assert m["false_tracks"] > 0 and not m["near"]
            assert any(
                p["count"] == 2 for p in row["trace"]["received"] if p["channel"] == 4
            )
        frames = row["trace"]["frames"]
        start = next(f for f in frames if f["command"]["mode"] == "Avoid")
        samples = set(m["samples_ms"])
        assert any(
            f["ns"] > start["ns"]
            and f["command"]["mode"] == "Sail"
            and f["ns"] // 1_000_000 in samples
            for f in frames
        )


def test_energy_aware_dispatch_and_coverage(rig):
    """Compare the same installation and simulator under both policies."""
    from projects.sailing.analysis import actuator_energy as study

    c, _, run = rig
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    args = ["beat", "--drive-rate", "1.45", "--step-ms", "10", "--held-out"]
    jobs = [
        loop.jobs(parser.parse_args([*args, "--policy", name]), c)[0]
        for name in ("predictive", "economy")
    ]
    assert jobs[0] | {"policy": "economy"} == jobs[1]
    ref, candidate = run(jobs)
    a = ref["metrics"]
    b = candidate["metrics"]
    assert b["terminal"] == "finish"
    assert b["eligible_cells"] == a["eligible_cells"] == list(range(6))
    assert study.watts([b], ["wing", "rudder"]) < study.watts([a], ["wing", "rudder"])
    assert b["power"]["wing_moving_s"] < a["power"]["wing_moving_s"]
    assert b["power"]["wh"]["battery"] == pytest.approx(b["used_wh"], abs=1e-8)
    assert not b["near"] and not b["collision"]
    for f in candidate["trace"]["frames"]:
        command = f["command"]
        assert abs(command["sail"]) < 1.571 and abs(command["rudder"]) < 0.521


def test_energy_aware_loss_of_authority(rig):
    """Stale scans and lost fixes override both quiet holds and active pulses."""
    _, job, run = rig
    jobs = [
        job
        | dict(
            policy="economy",
            trace=False,
            scenario=job["scenario"] | dict(fault=fault, onset=8),
        )
        for fault in ("ScanLoss", "Dropout", "Combined")
    ]
    for row in run(jobs):
        m = row["metrics"]
        assert m["terminal"] == "await_team" and m["retrieval_requests"] == 1


def test_actuator_screen_counts_lost_cells_and_time():
    """A short low-power run cannot cancel a longer, above-limit run."""
    from projects.sailing.analysis import actuator_energy as study

    data = [
        {"time_ms": ms, "power": {"wh": {"wing": wh, "rudder": 0.0}}}
        for ms, wh in [(360_000, 0.0), (3_600_000, 1.1)]
    ]
    assert study.watts(data, ["wing", "rudder"]) == pytest.approx(1.0)
    s = dict(drivesW=1.0, n=10, terminal={"finish": 9}, newHazards=[], lostCells=0)
    checked = study.assess(
        {"combined": s, "beat": s},
        [s | dict(lostCells=1, newHazards=[3])],
        dict(combinedBusW=1.0, finishFraction=0.9),
    )
    assert checked == dict(
        navigationPower=False,
        upwindPower=False,
        upwindCompletion=True,
        locations=False,
        traffic=False,
    )


def test_delayed_scan_energy_fallback(rig):
    """Use unmodified predictive control when reports lag by a scan period."""
    _, j, run = rig
    jobs = []
    for policy in ("predictive", "economy"):
        job = deepcopy(j)
        job["section"]["installation"]["rate"] = 1.45
        job["scenario"].update(latency=500, seconds=25)
        job.update(policy=policy, trace=True)
        jobs.append(job)
    a, b = run(jobs)
    assert a["metrics"] == b["metrics"]
    assert [f["command"] for f in a["trace"]["frames"]] == [
        f["command"] for f in b["trace"]["frames"]
    ]
