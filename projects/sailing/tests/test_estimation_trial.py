"""Exercise the selected V2 observer trial through the public sailing adapter."""

import argparse
from collections import Counter
import json
import math

import pytest

from projects.sailing.analysis import estimation_trial as study
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values, load_model

pytestmark = pytest.mark.integration


def args(*flags):
    """Use the sail parser, including rollout, sensor and comparison controls."""
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    return parser.parse_args([str(v) for v in flags])


def test_trial_profiles_and_capture_alignment(tmp_path):
    """Cross-check all three native profiles and recompute synchronized trial errors."""
    assert not [
        str(d)
        for d in load_model().diagnostics
        if any(
            f"{name}-estimation.sysml" in str(d)
            for name in ("contact", "wave", "current")
        )
    ]
    folder = tmp_path / "beat"
    traffic = tmp_path / "traffic.json"
    settings = dict(blind_start_ms=7200, blind_duration_ms=500)
    traffic.write_text(json.dumps(settings))
    nav.run(
        args(
            "beat",
            "--policy",
            "economy",
            "--drive-rate",
            1.45,
            "--seed",
            709163,
            "--held-out",
            "--estimation-trial",
            "--traffic-file",
            traffic,
            "--output",
            folder,
        )
    )
    (row,) = json.loads((folder / "results.json").read_text())
    assert row["job"]["traffic"] == settings
    assert row["job"]["estimation_trial"] is True
    assert row["job"]["navigation"] == "mems"
    manifest = json.loads((folder / "provenance.json").read_text())
    for name, fqn in nav.TRIAL.items():
        assert fqn in manifest["configuration"]
        expected = analysis_values(fqn)
        actual = row["trace"][name]
        assert actual.keys() == expected.keys()
        for field, value in expected.items():
            assert actual[field] == pytest.approx(value)
    frames = row["trace"]["frames"]
    current = study.drift([row])
    pairs = [f["current_match"] for f in frames if f["current_match"]]
    assert current["comparisons"] == len(pairs)
    errors = []
    for p in pairs:
        estimate = p["estimate"]
        assert (
            p["capture_ms"]
            == estimate["at_ms"]
            <= p["grant_ms"]
            <= estimate["through_ms"]
        )
        assert estimate["oldest_ms"] <= estimate["fit_at_ms"] <= estimate["at_ms"]
        errors.append(
            sum((estimate[k] - p["truth"][k]) ** 2 for k in ("east_mps", "north_mps"))
        )
    if pairs:
        assert current["current_rmse_mps"] == pytest.approx(
            math.sqrt(sum(errors) / len(pairs))
        )
    else:
        assert current["current_rmse_mps"] is None
    forecasts = study.forecast([row])
    assert forecasts["grants"] == current["grants"] == row["host"]["ticks"]
    predictions = [m["prediction"] for f in frames for m in f["forecast_matches"]]
    assert forecasts["comparisons"] == len(predictions) > 0
    assert all(
        p["capture_ms"] <= p["grant_ms"] < p["target_ms"] == p["capture_ms"] + 500
        for p in predictions
    )
    nav.run(args("--repeat", folder / "batch.json", "--output", tmp_path / "repeat"))


def test_opt_in_legacy_and_replay(tmp_path):
    """Keep V1 and unselected V2 intact and detect contradictory saved jobs."""
    c = loop.configuration()
    (base,) = nav.jobs(args("straight"), c)
    assert "estimation_trial" not in base and "traffic" not in base
    (trial,) = nav.jobs(args("straight", "--estimation-trial"), c)
    assert base | dict(estimation_trial=True) == trial
    bad = tmp_path / "bad.json"
    bad.write_text("[]")
    for options in (
        ("--legacy-waves", "--estimation-trial"),
        ("--navigation", "legacy", "--traffic-file", bad),
        ("--traffic-file", bad),
        ("--repeat", bad, "--estimation-trial"),
        ("optimize", "--estimation-trial"),
    ):
        with pytest.raises(ValueError):
            nav.jobs(args(*options), c)
    with pytest.raises(ValueError):
        nav.validate_navigation([trial | dict(navigation="legacy")])
    with pytest.raises(ValueError):
        nav.validate_navigation([trial | dict(estimation_trial="yes")])


def test_study_schedule():
    """Compare only the trial switch, with disjoint controls and weather seeds."""
    _, batch, pairs = study.schedule(2, dict.fromkeys(study.DRAWS, 1))
    assert Counter(p["block"] for p in pairs) == dict(
        ordinary=24, traffic=20, fault=16, diagnostic=8
    )
    for p in pairs:
        ref = batch["jobs"][p["reference"]]
        assert ref["navigation"] == "mems" and ref["traffic"] == {}
        assert "estimation_trial" not in ref
        assert ref | dict(estimation_trial=True) == batch["jobs"][p["candidate"]]
        if p["block"] == "diagnostic":
            assert ref["scenario"]["current"] == [0.0, 0.0, 0.0]
            assert ref["seed"] == study.FIRST + 300


def test_censored_forecasts():
    """Do not grant a forecast hit for a future target beyond the terminal time."""
    score = dict(
        grants=3,
        unavailable=1,
        duplicates=1,
        pending=1,
        comparisons=0,
        within_2sigma=0,
        rmse_m=None,
        hold_rmse_m=None,
    )
    row = dict(metrics=dict(forecast=score), host=dict(ticks=3))
    assert study.forecast([row])["rmse_m"] is None
    score["pending"] = 2
    with pytest.raises(ValueError, match="forecast accounting"):
        study.forecast([row])
