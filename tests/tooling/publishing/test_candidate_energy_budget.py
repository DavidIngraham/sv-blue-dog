"""Published candidate accounting must reconcile with immutable replay evidence."""

import pytest
from tools.boat_analysis.evidence.records import run_record
from tools.boat_analysis.model.runtime import ROOT, analysis_values


def test_candidate_budget_reconciles_with_archived_replay():
    record = run_record(
        ROOT / "evidence/runs/2026-10-13-srr-readiness", "srr-readiness.json"
    )
    replay = record["refinedReplay"]
    result = analysis_values("BlueDogAnalysisCandidateEnergy::Reconciliation")
    assert result["averageBusW"] == pytest.approx(
        max(c["outputs"]["averagePower"] for c in replay["cases"])
    )
    assert result["peakBusW"] == pytest.approx(
        max(c["outputs"]["peakPower"] for c in replay["cases"])
    )
    for key in ["requiredWh", "departureWh"]:
        assert result[key] == pytest.approx(replay["concept"][key], abs=1e-8)
    assert result["exposureHours"] == pytest.approx(replay["concept"]["passageHours"])


def test_candidate_budget_projection_is_reproducible():
    from tools.publishing.srr import render
    from tools.boat_analysis.evidence.projection import projection_path, read_projection

    path = projection_path("srr-current")
    before = path.read_bytes()
    render("2026-10-13-srr-readiness")
    assert path.read_bytes() == before
    assert "package BlueDogEvidenceSRRCurrent {" in read_projection("srr-current")
