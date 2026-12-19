"""Instrument end-to-end contact decisions without putting labels on the wire."""

import math
import subprocess

import pytest

from projects.sailing.analysis import contact_estimation as experiment
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.model.runtime import analysis_values

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def voyages():
    """Run the paired traffic driver with trace enabled and no weather retuning."""
    _, batch, index = experiment.schedule(1, 2)
    binary = loop.build()

    def run(jobs):
        return loop.execute(binary, batch | dict(jobs=jobs))

    jobs = {}
    for pair in index:
        if pair["sign"] < 0:
            continue
        a, b = (batch["jobs"][pair[key]] for key in ("reference", "candidate"))
        if a["section"]["stress"]:
            continue
        assert a | dict(estimation_trial=True) == b
        jobs[pair["case"]] = b | dict(trace=True)
    assert len(jobs) == 9
    return dict(zip(jobs, run(list(jobs.values())), strict=True)), run


def test_multi_vessel_association_uses_only_sensor_tuples(voyages):
    """Check tuple-order invariance and reconstruct all errors from keyed truth."""
    rows, _ = voyages
    first, other = rows["crossing"], rows["reversed"]
    compiled = first["trace"]["contact_profile"]
    profile = analysis_values(experiment.PROFILE)
    assert profile.keys() == compiled.keys()
    for k, v in profile.items():
        assert compiled[k] == pytest.approx(v)
    packets = [p for p in first["trace"]["received"] if p["channel"] == 4]
    assert any(p["count"] == 2 for p in packets)
    assert all(
        len(p["data"]) == 8 and not ({"id", "class", "key", "actor"} & p.keys())
        for p in packets
    )
    scores = first["metrics"]["contact_estimation"]
    assert scores["simultaneous_grants"] > 0 and scores["associations"] > 0
    assert scores["sigma_comparisons"] == scores["comparisons"]
    assert 0 <= scores["within_2sigma"] <= scores["comparisons"]
    assert first["metrics"]["avoid_ms"] is not None
    assert first["metrics"] == other["metrics"]
    assert [f["command"] for f in first["trace"]["frames"]] == [
        f["command"] for f in other["trace"]["frames"]
    ]
    # Audit with simulator-only labels in original packet order. A nearest
    # truth match at scoring time would conceal swaps at close crossings.
    physical = {}
    latest = {}
    positions = []
    prior = None
    swaps = 0
    ghosts = 0
    for frame in first["trace"]["frames"]:
        obs = frame["contacts"]
        key = frame["contact_audit"]
        if key and key["at"] != prior:
            prior = key["at"]
            for i in range(key["count"]):
                ident = obs["assignments"][i]
                if not ident:
                    continue
                actor = key["labels"][i]
                latest[ident] = actor
                if actor is not None:
                    swaps += int(physical.get(ident, actor) != actor)
                    physical[ident] = actor
        for track in filter(None, obs["tracks"]):
            key = latest[track["id"]]
            if key is None:
                ghosts += 1
            else:
                truth = frame["second_actor" if key else "actor"]
                positions.append(math.dist([track["x"], track["y"]], truth[:2]) ** 2)
    assert scores["swaps"] == swaps
    assert scores["false_track_grants"] == ghosts
    assert scores["comparisons"] == len(positions)
    assert scores["position_rmse_m"] == pytest.approx(
        math.sqrt(sum(positions) / len(positions)), abs=2e-5
    )


def test_obscured_missing_and_invalid_coverage_are_distinct(voyages):
    """Separate lost returns, health failure, transport loss and silent blindness."""
    rows, _ = voyages
    obscured = rows["occluded"]["metrics"]["contact_estimation"]
    assert obscured["occlusions"] > 0 and obscured["coasting_grants"] > 0
    assert obscured["blind_scans"] == 0
    for case in ("outage", "lost"):
        row = rows[case]
        stats = row["metrics"]
        assert stats["fault"] == "Safety" and stats["retrieval_requests"] == 1
        assert stats["request_ms"] >= 6500
        assert not any(
            f["command"]["mode"] in ("Sail", "Avoid")
            for f in row["trace"]["frames"]
            if f["ns"] >= stats["request_ms"] * 1000000
        )
    assert (
        rows["outage"]["metrics"]["request_ms"] < rows["lost"]["metrics"]["request_ms"]
    )
    assert rows["outage"]["metrics"]["contact_estimation"]["blind_scans"] > 0
    blind = rows["blind"]["metrics"]
    assert blind["detections"] == blind["contact_estimation"]["comparisons"] == 0
    assert blind["avoid_ms"] is None and blind["contact_estimation"]["empty_scans"] > 0
    ghosts = rows["ghosts"]["metrics"]
    assert (
        ghosts["false_tracks"] > 0
        and ghosts["contact_estimation"]["false_track_grants"] > 0
    )
    assert ghosts["contact_estimation"]["position_rmse_m"] is None


def test_second_actor_closes_and_immediate_guard_handles_single_return(voyages):
    """Include the second vessel in swept truth and act on a first raw threat."""
    rows, run = voyages
    base = rows["crossing"]["job"]
    intruder = base["traffic"]["second"] | dict(start=[0.0, 0.0, 0.0])
    overlap = base | dict(traffic=dict(second=intruder))
    immediate = base | dict(
        traffic={},
        scenario=base["scenario"]
        | dict(
            actor=intruder | dict(start=[6.0, 0.0, 0.0], velocity=[-0.1, 0.0, 0.0]),
            false_alarm=0.0,
            visibility=1.0,
            range=10000.0,
            hs=0.0,
            noise=0.0,
            seconds=3,
        ),
    )
    a, b = run([overlap, immediate])
    assert a["metrics"]["collision"] and a["metrics"]["terminal"] == "collision"
    scans = [p for p in b["trace"]["received"] if p["channel"] == 4 and p["count"]]
    assert (
        scans
        and b["metrics"]["avoid_ms"] == math.ceil(scans[0]["received"] / 100) * 100
    )
    invalid = base | dict(traffic=dict(occlusion_start_ms=50))
    with pytest.raises(subprocess.CalledProcessError):
        run([invalid])


def test_forecast_truth_occurs_after_issue_and_does_not_score_pending(voyages):
    """Recompute future displacement and held-signal errors from matched frames."""
    rows, _ = voyages
    row = rows["crossing"]
    pairs = [p for f in row["trace"]["frames"] for p in f["forecast_matches"]]
    scores = row["metrics"]["forecast"]
    assert len(pairs) == scores["comparisons"] > 0
    assert scores["grants"] == sum(
        scores[k] for k in ("unavailable", "duplicates", "pending", "comparisons")
    )
    errors = []
    hold = []
    count = 0
    for pair in pairs:
        pred = pair["prediction"]
        assert pred["capture_ms"] <= pred["grant_ms"] < pred["target_ms"]
        assert pred["target_ms"] - pred["capture_ms"] == 500
        error = pred["forecast_m"] - pair["truth_m"]
        errors.append(error**2)
        hold.append((pred["hold_m"] - pair["truth_m"]) ** 2)
        count += abs(error) <= 2 * pred["sigma_m"]
    assert scores["within_2sigma"] == count
    assert scores["rmse_m"] == pytest.approx(math.sqrt(sum(errors) / len(errors)))
    assert scores["hold_rmse_m"] == pytest.approx(math.sqrt(sum(hold) / len(hold)))
