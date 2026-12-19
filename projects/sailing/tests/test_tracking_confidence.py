"""Guarded tracking on matched civilian encounters, independent of truth labels."""

import argparse
import json

import pytest

from projects.sailing.analysis import tracking_confidence as study
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values

pytestmark = pytest.mark.integration


def test_confidence_profile_and_exposure(tmp_path):
    """Exercise the public flag, profile parity, input boundary and timing."""
    parser = argparse.ArgumentParser()
    nav.arguments(parser)
    out = tmp_path / "guarded"
    args = parser.parse_args(
        [
            "crossing",
            "--tracking-estimator",
            "guarded",
            "--policy",
            "economy",
            "--drive-rate",
            "1.45",
            "--traffic-file",
            str(loop.ROOT / "projects/sailing/analysis/contact-crossing.json"),
            "--output",
            str(out),
        ]
    )
    nav.run(args)
    (row,) = json.loads((out / "results.json").read_text())
    manifest = json.loads((out / "provenance.json").read_text())
    assert study.PROFILE in manifest["configuration"]
    assert row["job"]["estimators"] == dict(
        tracking="guarded", wave="baseline", current="baseline"
    )
    trace = row["trace"]
    assert trace["confidence_profile"] == pytest.approx(analysis_values(study.PROFILE))
    assert "wave_profile" not in trace and "current_profile" not in trace
    assert "contact_profile" in trace
    assert all(p["version"] == 2 for p in trace["received"])
    assert all(
        not (p.keys() & {"existence", "label", "truth", "actor", "id"})
        for p in trace["received"]
    )
    m = row["metrics"]
    assert "current" not in m and "forecast" not in m
    assert m["min_clearance_m"] == min(m["actor_clearance_m"])
    assert m["contact_support"]["physical_grants"] > 0
    hits = [t for f in trace["frames"] for t in filter(None, f["contacts"]["tracks"])]
    assert all(0 < t["existence"] < 1 for t in hits)
    assert max(t["existence"] for t in hits if t["hits"] == 1) <= 0.20001
    assert (
        sum(f["command"]["mode"] == "Avoid" for f in trace["frames"])
        == m["effects"]["avoid"]
        > 0
    )


def test_tracking_only_pairs():
    """Use one development draw and retain negative controls and all outcomes."""
    _, batch, index = study.schedule(1, 4)
    assert study.FIRST + 50 < study.CONFIRMATION
    assert len(index) == 14 * 4
    for pair in index:
        ref, subject = (batch["jobs"][pair[key]] for key in ("reference", "candidate"))
        assert ref["estimators"]["tracking"] == "trial"
        assert (
            ref | dict(estimators=ref["estimators"] | dict(tracking="guarded"))
            == subject
        )
    rows = loop.execute(loop.build(), batch)
    for pair in index:
        m = rows[pair["candidate"]]["metrics"]
        s = m["contact_estimation"]
        if pair["case"] in ("outage", "lost"):
            assert m["retrieval_requests"] == 1
        if pair["case"] == "blind":
            assert m["collision"] and not s["associations"]
            assert not m["effects"]["avoid"]
        if pair["case"] == "ghosts":
            assert s["false_track_grants"] > 0
            assert m["contact_support"]["false_grants"] <= s["confirmed_false_grants"]
            assert not m["contact_support"]["physical_grants"]
        if pair["case"] == "mixed":
            assert s["associations"] and m["false_tracks"]
        if pair["case"] == "occluded":
            assert s["occlusions"] > 0
        if pair["case"] == "overtaken":
            assert not m["collision"] and m["avoid_ms"] is not None
    ghosts = study.summarize(
        rows, [p for p in index if p["case"] == "ghosts"], batch["config"]
    )
    assert ghosts["candidate"]["supportedFalse"] < ghosts["reference"]["supportedFalse"]
    assert ghosts["candidate"]["avoidFraction"] < ghosts["reference"]["avoidFraction"]


def test_acquire_before_deferring_and_keep_retrieval_drift_in_scope():
    """Regression seeds for one active collision and two after scan-loss abort."""
    _, batch, index = study.schedule(2, 2)
    jobs = []
    for p in index:
        first = batch["jobs"][p["reference"]]
        if first["section"]["stress"]:
            continue
        if (
            p["case"] == "crossing" and p["seed"] == study.FIRST and p["sign"] == 1
        ) or (p["case"] == "lost" and p["seed"] == study.FIRST + 1):
            jobs.extend([first, batch["jobs"][p["candidate"]]])
    assert len(jobs) == 6
    rows = loop.execute(loop.build(), batch | dict(jobs=jobs))
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        ref, m = a["metrics"], b["metrics"]
        assert ref["avoid_ms"] == m["avoid_ms"] and m["avoid_ms"] < 1000
        assert not m["collision"] and m["min_clearance_m"] > 0
        if b["job"]["scenario"]["fault"] == "ScanLoss":
            assert m["request_ms"] == 7600 and m["time_ms"] > 16030
            assert ref["effects"]["command_hash"] == m["effects"]["command_hash"]
        else:
            assert m["terminal"] == "finish"
