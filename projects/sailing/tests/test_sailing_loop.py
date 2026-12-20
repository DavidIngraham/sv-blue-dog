"""End-to-end checks against the current NR-01 configuration and Rust binary."""

import argparse
import base64
import copy
import json
import math
import subprocess

import pytest

from tools.boat_analysis import sailing_loop as loop, sailing_navigation as navigation

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def runner():
    """Share one native load and binary. Each job starts with fresh state."""
    c = loop.configuration()
    exe = loop.build()

    def run(jobs, workers=1, config=None):
        return loop.execute(
            exe, dict(schema=1, workers=workers, config=config or c, jobs=jobs)
        )

    return c, run


def job(c, name, trace=False, *options):
    """Bind a fixed-seed case through the public CLI argument parser."""
    parser = argparse.ArgumentParser()
    navigation.arguments(parser)
    row = navigation.jobs(parser.parse_args([name, *options]), c)[0]
    return row | dict(trace=trace)


@pytest.mark.parametrize("options", [(), ("--navigation", "legacy")])
def test_parallel_replay_and_faults(runner, options):
    """Check schedule independence, real crossing response and recovery requests."""
    c, run = runner
    cases = [job(c, n, False, *options) for n in loop.SCENARIOS]
    first = run(cases)
    second = run(cases[::-1], 3)[::-1]
    assert [x["metrics"] for x in first] == [x["metrics"] for x in second]
    by = {r["job"]["scenario"]["name"]: r["metrics"] for r in first}
    for name in ("step", "straight", "beat", "rough", "crossing", "jibe"):
        assert by[name]["terminal"] == "finish"
        assert by[name]["eligible"] > 0
        assert by[name]["reserve_margin_wh"] > 0
    assert by["jibe"]["jibes"] >= 1 and by["beat"]["tacks"] >= 2
    assert by["crossing"]["avoid_ms"] is not None
    assert by["crossing"]["min_clearance_m"] > by["blind"]["min_clearance_m"]
    assert by["blind"]["collision"] and by["blind"]["avoid_ms"] is None
    for name, reason in [
        ("stuck", "Servo"),
        ("dropout", "Stale"),
        ("combined", "Stale"),
        ("traffic_loss", "Safety"),
        ("reserve", "Reserve"),
    ]:
        m = by[name]
        assert m["terminal"] == "await_team" and m["fault"] == reason
        assert m["retrieval_requests"] == 1 and m["time_ms"] - m["request_ms"] == 15000
        assert all(t < m["request_ms"] for t in m["samples_ms"])
        assert m["longest_gap_ms"] >= 150000 - m["time_ms"]


def test_actual_replay_sampler_and_clock(runner):
    """Compare the browser module with Rust frames including an offset control."""
    c, run = runner
    j = job(c, "rough", True)
    j["scenario"]["seconds"] = 8
    a, b = run([j, j], 2)
    trace = a["trace"]
    assert trace == b["trace"]
    assert trace["frames"][37]["ns"] == 3700000000
    waves = trace["world"]["waves"]
    assert sum(w["a"] ** 2 / 2 for w in waves) == pytest.approx(
        j["scenario"]["hs"] ** 2 / 16
    )
    for w in waves:
        assert w["sigma"] ** 2 == pytest.approx(c["gravity"] * math.hypot(*w["k"]))
        assert w["omega"] == pytest.approx(
            w["sigma"]
            + sum(k * u for k, u in zip(w["k"], j["scenario"]["current"], strict=True))
        )
    # Use the imported frontend function. Shifting its clock must fail parity.
    script = """import {verify} from './replay/surface.mjs';
    import fs from 'node:fs';
    const {trace,tol}=JSON.parse(fs.readFileSync(0,'utf8'));
    verify(trace,tol);
    trace.frames[37].ns+=50000000;
    let failed=false;
    try {verify(trace,tol)}catch{failed=true}
    if(!failed) process.exit(1);
    """
    loop.invoke(
        "node",
        "--input-type=module",
        "-e",
        script,
        data=json.dumps(dict(trace=trace, tol=c["parity"])).encode(),
    )
    for packet in trace["received"]:
        assert packet["capture"] <= packet["received"]
        assert set(packet) == {
            "capture",
            "received",
            "epoch",
            "version",
            "valid",
            "channel",
            "count",
            "data",
            "sequence",
        }
    assert len([p for p in trace["received"] if p["channel"] == 1]) == 160


def test_heave_capture_alignment_and_gaps(runner):
    """Compare compiled settings, transport and scoring on a delayed IMU trace."""
    from tools.boat_analysis.model.runtime import (
        analysis_values,
        load_model,
        scalar_calculation,
    )

    c, run = runner
    model = load_model()
    assert not [str(d) for d in model.diagnostics if "heave-estimation.sysml" in str(d)]
    profile = analysis_values("BlueDogHeaveEstimation::Inputs")
    readout = "BlueDogHeaveEstimation::ReadoutEligible"
    start = profile["warmupMs"]
    edge = start + profile["maxAgeMs"]
    assert scalar_calculation(model, readout, arguments=[True, 0, start, edge])
    assert not scalar_calculation(model, readout, arguments=[True, 0, start, edge + 1])
    assert not scalar_calculation(model, readout, arguments=[False, 0, start, start])
    # The original heave contract specifically binds packet V1. MEMS
    # capture, validity and aligned truth are checked separately below.
    j = job(c, "rough", True, "--navigation", "legacy")
    j["scenario"].update(seconds=14, hs=0.10)
    row, fast = run([j, j | dict(trace=False)], 2)
    assert row["metrics"] == fast["metrics"]
    trace, score = row["trace"], row["metrics"]["heave"]
    assert trace["heave_profile"] == pytest.approx(profile, abs=1e-7)
    assert score["version"] == profile["scoreVersion"]
    frames = trace["frames"]
    packets = [p for p in trace["received"] if p["channel"] == 1]
    assert [p["capture"] for p in packets] == list(
        range(0, row["metrics"]["time_ms"], profile["capturePeriodMs"])
    )
    assert all(
        p["received"] - p["capture"] == profile["deliveryDelayMs"]
        and p["version"] == profile["packetVersion"]
        for p in packets
    )
    squared, shifted, ages = [], [], []
    for i, frame in enumerate(frames):
        now = frame["ns"] // 1_000_000
        assert now == i * profile["grantPeriodMs"]
        belief = frame["estimate"]
        truth = frame["heave_truth_m"]
        capture = max(
            (p["capture"] for p in packets if p["received"] <= now), default=-1
        )
        if capture < start:
            assert not belief["heave_valid"] and truth is None
            continue
        assert belief["heave_valid"] and belief["heave_at_ms"] == capture
        ages.append(now - capture)
        squared.append((belief["heave"] - truth) ** 2)
        shifted.append((belief["heave"] - (frame["p"][2] - c["cg"][2])) ** 2)
    assert 0 < score["comparisons"] == len(squared)
    assert score["grants"] == len(frames) == score["comparisons"] + score["unavailable"]
    assert score["unmatched"] == score["duplicates"] == 0
    assert score["max_age_ms"] == max(ages) <= profile["maxAgeMs"]
    assert score["rmse_m"] == row["metrics"]["heave_rmse_m"]
    assert score["rmse_m"] == pytest.approx(
        math.sqrt(sum(squared) / len(squared)), abs=1e-8
    )
    assert score["rmse_m"] != pytest.approx(math.sqrt(sum(shifted) / len(shifted)))

    # The exact chart functions are shared by replay and the live browser.
    script = """
    import {heaveSeries, heavePath} from './replay/heave.mjs';
    import assert from 'node:assert/strict';
    import fs from 'node:fs';
    const {frames,cg}=JSON.parse(fs.readFileSync(0,'utf8'));
    const first = frames.findIndex(f=>f.estimate.heave_valid);
    const sample = frames.slice(first-1,first+6);
    sample[3].estimate.heave_valid = false;
    delete sample[6].estimate.heave_valid;
    const p = heaveSeries(sample, cg);
    assert.equal(p[0].estimate,null);
    assert.equal(p[1].time,sample[1].estimate.heave_at_ms);
    assert.equal(p[1].hull,sample[1].heave_truth_m);
    assert.equal(p[3].estimate,null);
    assert(p[6].legacy && p[6].estimate===null);
    const d = heavePath(p,'estimate',x=>x,1);
    assert.equal(d.match(/M/g).length,2);
    assert(!/NaN|Infinity/.test(d));
    """
    loop.invoke(
        "node",
        "--input-type=module",
        "-e",
        script,
        data=json.dumps(dict(frames=frames, cg=c["cg"][2])).encode(),
    )


def test_raw_mems_transport_and_replay(runner):
    """Check stationary gravity, field, invalid clipping and missing delivery."""
    c, run = runner
    quiet = job(c, "rest", True)
    assert quiet["navigation"] == "mems"
    quiet["scenario"].update(wind=[0, 0, 0], current=[0, 0, 0], noise=0, seconds=2)
    profile = quiet["sensor"]
    saturated = quiet | dict(sensor=profile | dict(accelRange=3.0))
    gap = quiet | dict(sensor=profile | dict(imuGapStartMs=500, imuGapDurationMs=700))
    no_start = quiet | dict(
        sensor=profile | dict(imuGapStartMs=0, imuGapDurationMs=3000)
    )
    a, b, g, n = run([quiet, saturated, gap, no_start], 2)
    packets = a["trace"]["received"]
    assert all(p["version"] == 2 for p in packets)
    imu = next(p for p in packets if p["channel"] == 1)
    assert imu["valid"] == 1 and imu["data"][:3] == [0, 0, 0]
    lsb = profile["accelRange"] / 32768
    assert imu["data"][3:6] == pytest.approx([0, 0, c["gravity"]], abs=lsb)
    assert imu["received"] - imu["capture"] == profile["imuDelayMs"]
    mag = next(p for p in packets if p["channel"] == 5)
    assert mag["data"][:3] == pytest.approx(profile["magFieldUT"], abs=0.151)
    assert mag["received"] - mag["capture"] == profile["magDelayMs"]
    fix = next(p for p in packets if p["channel"] == 0)
    assert fix["data"][:6] == pytest.approx([0, 0, 0, 0, c["cg"][2], 0])
    assert fix["received"] - fix["capture"] == profile["gnssDelayMs"]
    clipped = [p for p in b["trace"]["received"] if p["channel"] == 1]
    assert clipped and all(p["valid"] == 0 for p in clipped)
    times = [p["capture"] for p in g["trace"]["received"] if p["channel"] == 1]
    assert times == [
        t for t in range(0, 2000, profile["imuPeriodMs"]) if not 500 <= t < 1200
    ]
    assert n["metrics"]["navigation"]["comparisons"] == 0
    assert n["metrics"]["navigation"]["attitude_rmse_rad"] is None
    assert n["metrics"]["heave_rmse_m"] is None
    assert n["metrics"]["terminal"] == "no_start"
    invalid = quiet.copy()
    del invalid["sensor"]
    with pytest.raises(subprocess.CalledProcessError):
        run([invalid])


def test_offset_accelerometer_rotational_load(runner):
    """Resolve the lever-arm contribution independently from the first moment."""
    import numpy as np

    c, run = runner
    j = job(c, "straight", True)
    j["scenario"].update(seconds=2, noise=0)
    centre = j | dict(sensor=j["sensor"] | dict(leverM=[0, 0, 0]))
    a, b = run([j, centre])
    # Initial angular velocity is zero, and initial through-water velocity
    # is longitudinal. The angular acceleration follows from the total moment.
    initial = a["trace"]["frames"][0]
    assert initial["body_rate_flu"] == [0, 0, 0]
    moment = np.asarray(initial["forces_flu"]["total"]["moment"])
    inertia = c["mass"] * np.square(c["inertiaRadii"])
    expected = np.cross(moment / inertia, j["sensor"]["leverM"])
    lsb = j["sensor"]["accelRange"] / 32768
    assert np.linalg.norm(expected) > 2 * lsb

    def sample(row):
        p = next(p for p in row["trace"]["received"] if p["channel"] == 1)
        assert p["capture"] == 0 and p["valid"]
        return np.asarray(p["data"][3:6])

    assert sample(a) - sample(b) == pytest.approx(expected, abs=1.01 * lsb)


def test_navigation_score_matches_capture_trace(runner):
    """Keep grant-time prediction separate from the time-aligned EKF score."""
    c, run = runner
    j = job(c, "rough", True)
    j["scenario"].update(seconds=18, hs=0.09)
    row = run([j])[0]
    trace = row["trace"]
    score = row["metrics"]["navigation"]
    pairs = [f["navigation_match"] for f in trace["frames"] if f["navigation_match"]]
    assert 0 < len(pairs) == score["comparisons"] < score["grants"]
    assert (
        score["grants"]
        == score["unavailable"] + len(pairs) + score["duplicates"] + score["unmatched"]
    )
    captures = [p["capture_ms"] for p in pairs]
    assert captures == sorted(set(captures))
    assert score["first_valid_ms"] == pairs[0]["grant_ms"]
    assert score["max_age_ms"] == max(p["grant_ms"] - p["capture_ms"] for p in pairs)
    assert score["max_age_ms"] > 0
    for field, metric in (
        ("position_m", "position_rmse_m"),
        ("velocity_mps", "velocity_rmse_mps"),
    ):
        squares = [
            math.dist(p["estimate"][field], p["truth"][field]) ** 2 for p in pairs
        ]
        assert score[metric] == pytest.approx(math.sqrt(sum(squares) / len(squares)))
    matched = [f for f in trace["frames"] if f["heave_truth_m"] is not None]
    assert 0 < len(matched) == row["metrics"]["heave"]["comparisons"]
    assert all(f["estimate"]["heave_valid"] for f in matched)
    squared = [(f["estimate"]["heave"] - f["heave_truth_m"]) ** 2 for f in matched]
    assert row["metrics"]["heave_rmse_m"] == pytest.approx(
        math.sqrt(sum(squared) / len(squared))
    )


@pytest.mark.parametrize("mode", ["legacy", "mems"])
def test_grant_error_matches_controller_readout(runner, mode):
    """Check both navigation modes at the grant using the published trace."""
    c, run = runner
    j = job(c, "straight", True, "--navigation", mode)
    j["scenario"].update(seconds=8)
    row = run([j])[0]
    score = row["metrics"]["guidance_error"]
    frames = [f for f in row["trace"]["frames"] if f["guidance_comparison"]]
    assert 0 < len(frames) == score["comparisons"] < score["grants"]
    assert score["unavailable"] == score["grants"] - len(frames)
    squared = []
    for f in frames:
        b = f["estimate"]
        assert f["ns"] >= 200_000_000
        squared.append(math.dist([b["x"], b["y"]], f["p"][:2]) ** 2)
    assert score["horizontal_rmse_m"] == pytest.approx(
        math.sqrt(sum(squared) / len(squared))
    )


def test_equilibrium_and_body_frame(runner):
    """An unloaded hull at its trimmed displacement must stay in equilibrium."""
    c, run = runner
    j = job(c, "rest", True)
    j["scenario"].update(wind=[0, 0, 0], current=[0, 0, 0], noise=0, seconds=2)
    row = run([j])[0]
    score = row["metrics"]["heave"]
    assert score["comparisons"] == 0 and score["unavailable"] == score["grants"]
    assert score["rmse_m"] is score["max_age_ms"] is None
    for f in row["trace"]["frames"]:
        assert math.hypot(*f["forces_flu"]["total"]["force"]) < 1e-9
        assert math.hypot(*f["forces_flu"]["total"]["moment"]) < 1e-9
        assert f["p"] == pytest.approx([0, 0, c["cg"][2]], abs=1e-10)
        assert f["frd"][2][2] == pytest.approx(-1)


def test_missing_or_wrong_model_rejected(runner):
    """The batch reader must fail closed on incomplete or incompatible design data."""
    c, run = runner
    for key in ("mass", "team", "identity", "damping"):
        cfg = copy.deepcopy(c)
        if key == "identity":
            cfg[key] = "IC-01"
        else:
            del cfg[key]
        with pytest.raises(subprocess.CalledProcessError):
            run([job(c, "straight")], config=cfg)


def test_faulty_perception_and_no_start(runner):
    """False scans cross the transport while stale scans cannot authorize motion."""
    c, run = runner
    j = job(c, "straight", True)
    j["scenario"].update(false_alarm=1.0, seconds=3)
    delayed = copy.deepcopy(j)
    delayed["scenario"]["latency"] = 2000
    a, b = run([j, delayed])
    assert a["metrics"]["false_tracks"] > 0
    assert any(p["channel"] == 4 and p["count"] == 1 for p in a["trace"]["received"])
    assert b["metrics"]["terminal"] == "no_start"
    assert b["metrics"]["longest_gap_ms"] == 3000


def test_simultaneous_current_and_wind_translation(runner):
    """With no waves or dispatch, a common velocity shift only translates the hull."""
    c, run = runner
    j = job(c, "straight", True)
    j["scenario"].update(seconds=1, gust=0.0, latency=2000)
    other = copy.deepcopy(j)
    for key in ("wind", "current"):
        other["scenario"][key][0] += 0.35
    a, b = run([j, other])
    p, q = (r["trace"]["frames"][-1] for r in (a, b))
    assert q["p"][0] - p["p"][0] == pytest.approx(0.35)
    assert q["water_relative_flu"] == pytest.approx(p["water_relative_flu"])
    assert q["yaw"] == pytest.approx(p["yaw"])


def test_no_phantom_relaunch_or_chemical_credit():
    """Keep the lost tail, accepted subset and explicit interventions separate."""
    from tools.boat_analysis.mission.sailing_coverage import Visit, coverage

    m = dict(samples_ms=[2000, 4000], time_ms=5000, retrieval_requests=1)
    initial = coverage([Visit(0, m)], 30000, 10000)
    assert initial["accepted"] is None
    assert initial["eligible"]["longest_gap_ms"] == 26000
    with pytest.raises(ValueError, match="relaunch"):
        coverage([Visit(0, m), Visit(10000, m)], 30000, 10000)
    with pytest.raises(ValueError, match="accepted"):
        coverage([Visit(0, m, False, frozenset([1]))], 30000, 10000)
    paired = coverage(
        [Visit(0, m, False, frozenset([2000])), Visit(10000, m, True, frozenset())],
        30000,
        10000,
    )
    assert paired["interventions"] == 1 and paired["retrieval_requests"] == 2
    assert paired["eligible"]["windows"] == 2
    assert paired["accepted"] == dict(samples=1, windows=1, longest_gap_ms=28000)


def test_spectral_resolution_and_independent_swell(runner):
    """Check normalized moments, phase isolation and blocking at the actual Rust boundary."""
    c, run = runner
    rough = job(c, "rough", True)
    rough["scenario"]["seconds"] = 1
    pair = copy.deepcopy(rough)
    pair["scenario"]["jonswap"] = loop.sea_state(loop.spectrum(), True)
    single = copy.deepcopy(pair)
    single["scenario"]["hs"] = 0
    native = run([rough, single] + [pair | dict(bins=b) for b in (16, 32, 64)], 3)
    wind, remote, both, *rest = [row["trace"]["world"] for row in native]
    assert both["waves"] == wind["waves"] + remote["waves"]
    assert both["gust_phase"] == wind["gust_phase"] == remote["gust_phase"]
    means = []
    for world in [both, *rest]:
        assert world["systems"][0]["stream"] != world["systems"][1]["stream"]
        for system in world["systems"]:
            start = system["start"]
            waves = world["waves"][start : start + system["count"]]
            assert len(waves) == system["frequencies"] * 4
            assert all(
                system["min_hz"] < w["sigma"] / math.tau < system["max_hz"]
                for w in waves
            )
            variance = sum(w["a"] ** 2 / 2 for w in waves)
            assert variance == pytest.approx(
                system["spectrum"]["hs"] ** 2 / 16, rel=1e-12
            )
        modes = world["waves"]
        means.append(
            sum(w["sigma"] * w["a"] ** 2 for w in modes)
            / sum(w["a"] ** 2 for w in modes)
        )
    assert abs(means[-2] / means[-1] - 1) < 0.01
    invalid = copy.deepcopy(pair)
    invalid["scenario"].update(period=1, current=[-2, 0, 0], direction=0)
    with pytest.raises(subprocess.CalledProcessError):
        run([invalid])


def test_local_wasm_full_loop(runner):
    """Compare live Rust/WASM steps to native grants, delayed packets and outcomes."""
    c, run = runner
    cases = [
        job(c, n, True)
        for n in ("rough", "crossing", "dropout", "combined", "straight")
    ]
    cases[0]["scenario"]["jonswap"] = loop.sea_state(loop.spectrum(), True)
    cases[0]["scenario"]["seconds"] = 15
    cases[1]["scenario"]["seconds"] = 24
    cases[2]["policy"] = "ensemble"
    cases[-1]["scenario"]["seconds"] = 2
    from tools.boat_analysis.optimization import section

    # Include the section-aware forces without removing the proxy checks.
    wing = section.profiles(c)[0]
    cases.insert(1, cases[0] | dict(section=wing))
    native = run(cases, 3)
    batch = dict(config=c, jobs=cases, schema=1, workers=1)
    browser = json.loads(
        loop.invoke(
            "node",
            "replay/parity.mjs",
            data=json.dumps(
                dict(wasm=base64.b64encode(loop.wasm()).decode(), batch=batch)
            ).encode(),
        )
    )
    assert browser[-1]["peak"] == 0
    assert browser[0]["peak"] > 0.02
    for a, b in zip(native, browser, strict=True):
        assert b["error"] <= c["parity"]
        assert a["trace"]["heave_profile"] == b["heave_profile"]
        assert a["trace"]["filter_profile"] == b["filter_profile"]
        for name in (
            "grants",
            "comparisons",
            "unavailable",
            "unmatched",
            "duplicates",
            "max_age_ms",
        ):
            assert a["metrics"]["navigation"][name] == b["metrics"]["navigation"][name]
        for name in (
            "grants",
            "comparisons",
            "unavailable",
            "unmatched",
            "duplicates",
            "max_age_ms",
        ):
            assert a["metrics"]["heave"][name] == b["metrics"]["heave"][name]
        for key in (
            "time_ms",
            "terminal",
            "retrieval_requests",
            "fault",
            "eligible",
            "collision",
            "avoid_ms",
        ):
            assert a["metrics"][key] == b["metrics"][key]
        assert b["packets"] == [
            [p[k] for k in ("channel", "sequence", "capture", "received")]
            for p in a["trace"]["received"]
        ]
        for f, (ns, x, y, z, mode, eta) in zip(
            a["trace"]["frames"], b["frames"], strict=True
        ):
            assert f["ns"] == ns and f["command"]["mode"] == mode
            assert math.dist(f["p"], (x, y, z)) < 0.01
            assert abs(f["eta"] - eta) < c["parity"]


def test_interactive_batch_selection_and_mast(runner, tmp_path):
    """Preserve both configuration-derived rig stations and the selected MC draw."""
    c, _ = runner
    from tools.boat_analysis.model.runtime import load_model

    model = load_model()
    assert c["mast"] == pytest.approx(
        c["length"]
        * float(model.eval("BlueDogConfigurationNR01::design.mast_x_fraction"))
    )
    assert loop.wing_pivot() == pytest.approx(
        float(model.eval("BlueDogConfigurationNR01::design.mast_fraction"))
    )
    assert c["mast"] < c["cg"][0] < 0
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    jobs = loop.jobs(
        parser.parse_args(["batch", "--swell", "--held-out", "--bracket"]), c
    )
    path = tmp_path / "batch.json"
    loop.write(path, dict(schema=1, workers=2, config=c, jobs=jobs))
    args = ["--browser", "--repeat", str(path)]
    with pytest.raises(ValueError, match="job-index"):
        loop.jobs(parser.parse_args(args), c)
    selected = loop.jobs(parser.parse_args([*args, "--job-index", "15"]), c)
    assert selected == [jobs[15] | dict(trace=True)]


def test_rig_envelope_moments_record_and_pairing(runner, tmp_path):
    """Recompute the zero-trim first moment and guard the model-to-solver handoff."""
    from tools.boat_analysis.optimization import rig
    from tools.boat_analysis.model.runtime import analysis_values

    c, run = runner
    study = analysis_values(rig.TRIAL)
    mass = analysis_values(loop.MASS)["properties"]
    grid, rejected = rig.layouts(c, study, mass)
    assert len(grid) + len(rejected) == 298
    assert rejected and min(r["mast"] for r in grid.values()) < c["mast"] < 0 < max(
        r["mast"] for r in grid.values()
    )
    base = grid["reference"]
    key = next(
        k
        for k, r in grid.items()
        if r["mast"] == 0
        and r["keelX"] == 0
        and r["pivot"] == base["pivot"]
        and math.isclose(r["arm"], c["arm"])
    )
    trial = grid[key]
    assert trial["cgX"] - base["cgX"] == pytest.approx(
        -base["mast"] * (mass[2] + mass[7]) / c["mass"]
    )
    path = tmp_path / "selection.json"
    record = dict(schema=1, id=key, rig=trial, binding=rig.fingerprint(c, study, mass))
    loop.write(path, record)
    assert rig.resolve(c, path) == trial
    loop.write(path, record | dict(rig=base))
    with pytest.raises(ValueError, match="disagrees"):
        rig.resolve(c, path)
    j = job(c, "straight", True)
    j["scenario"]["seconds"] = 2
    old = {k: v for k, v in j.items() if k != "rig"}
    a, b, legacy = run([j, j | dict(rig=trial), old])
    assert rig.compare([a], [b]) == []
    assert a["metrics"]["helm"]["peak_mast_nm"] > 0
    assert "helm" not in legacy["metrics"]
    assert a["metrics"]["yaw"] != legacy["metrics"]["yaw"] != b["metrics"]["yaw"]
    b["metrics"]["near"] = True
    assert rig.compare([a], [b])[0]["new"] == ["near"]
    a["metrics"].update(collision=True, terminal="collision")
    assert rig.compare([a], [b]) == []
    assert rig.compare([b], [a])[0]["new"] == ["collision"]
    b["job"]["seed"] += 1
    with pytest.raises(ValueError, match="Unpaired"):
        rig.compare([a], [b])
    with pytest.raises(subprocess.CalledProcessError):
        run([j | dict(rig=rejected[0])])


def test_section_physical_edges_and_authority(runner):
    """Use real archive samples on both edges. Cross-check the offline moment about the mast."""
    from tools.boat_analysis.model.runtime import analysis_values
    from tools.boat_analysis.optimization import section
    from tools.boat_analysis.geometry.vessel import wing_section

    c, run = runner
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    with pytest.raises(ValueError, match="modeled camber"):
        loop.jobs(parser.parse_args(["straight", "--camber", "0.4"]), c)
    j = loop.jobs(parser.parse_args(["straight", "--camber", "0.5"]), c)[0]
    params = analysis_values(section.TRIAL)
    wing = j["section"]
    rig = j["rig"]
    upper, lower = wing_section(wing["scale"], wing["thickness"])
    for actual, a, b in zip(wing["shape"], upper, lower, strict=True):
        assert actual == pytest.approx([a[0], -b[1], -a[1]])
    cases = []
    expected = []
    for angle in (-115, -45, 45, 115):
        point = section.trims(c, params, rig, wing, angle, 5.0, 0.125)
        assert point["free"]["driveN"] >= point["limited"]["driveN"]
        assert abs(point["limited"]["trimRad"]) <= params["stopRad"]
        expected.append(point["limited"])
        a = math.radians(angle)
        s = j["scenario"] | dict(
            seconds=1,
            gust=0.0,
            wind=[-5 * math.cos(a), -5 * math.sin(a), 0.0],
            current=[0.0, 0.0, 0.0],
            launch_speed=0.0,
            launch_trim=point["limited"]["trimRad"],
        )
        cases.append(j | dict(scenario=s))
    assert {p["edge"] for p in expected} == {"forward", "reverse"}
    for result, point in zip(run(cases), expected, strict=True):
        f = result["trace"]["frames"][0]["forces_flu"]
        info = f["section"]
        assert info["reverse"] == (point["edge"] == "reverse")
        assert info["incidence_deg"] == pytest.approx(point["incidenceDeg"], abs=1e-10)
        fx, fy, _ = f["sail"]["force"]
        assert fx == pytest.approx(point["driveN"], abs=1e-10)
        assert fy == pytest.approx(point["sideN"], abs=1e-10)
        yaw = f["sail"]["moment"][2]
        mast = yaw - (rig["mast"] - rig["cgX"]) * fy - c["cg"][1] * fx
        assert mast == pytest.approx(point["shaftNm"], abs=1e-10)
    invalid = copy.deepcopy(cases[0])
    invalid["section"]["forward"][1][0] = invalid["section"]["forward"][0][0]
    with pytest.raises(subprocess.CalledProcessError):
        run([invalid])


def test_section_rendering_uses_physics_coordinates(runner):
    """The enlarged plot and three-dimensional wing use the exact job ordinates."""
    from tools.boat_analysis.optimization import section

    c, _ = runner
    profiles = section.profiles(c)
    script = """import {profile,outline,dimensions} from './replay/section.mjs';
    import assert from 'node:assert/strict';
    import fs from 'node:fs';
    const sections=JSON.parse(fs.readFileSync(0,'utf8'));
    for (const s of sections) {
      const p=profile(s);
      assert.deepEqual(p,s.shape);
      const q=outline(p);
      assert.equal(q.length,p.length*2);
      p.forEach(([x,u,l],i)=>{
        assert.deepEqual(q[i],[x,u]);
        assert.deepEqual(q[q.length-1-i],[x,l]);
      });
    }
    assert(dimensions(profile(sections[0])).camber<dimensions(profile(sections.at(-1))).camber);
    assert.equal(dimensions(profile(null)).camber,0);
    """
    loop.invoke(
        "node", "--input-type=module", "-e", script, data=json.dumps(profiles).encode()
    )


def test_replays_embed_offline_owner_marks(tmp_path, monkeypatch):
    """The browser icon and white ink version survive copying a single page."""
    import base64

    from tools.boat_analysis import sailing_loop

    monkeypatch.setattr(sailing_loop, "invoke", lambda *_: b"")
    for entry in ("view", "live"):
        out = tmp_path / f"{entry}.html"
        sailing_loop.bundle_html(out, entry, {}, "Reach")
        page = out.read_bytes()
        for path in ("ink/blue-dog-small-white.svg", "blue-dog-small-on-blue.svg"):
            assert base64.b64encode((sailing_loop.ROOT / "brand" / path).read_bytes()) in page
