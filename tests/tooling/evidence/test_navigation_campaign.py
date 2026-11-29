"""Original source identity and byte integrity for the retained navigation campaign."""

from tools.boat_analysis.evidence.records import ROOT, run_record, verify_run_sources

ARCHIVE = ROOT / "evidence/runs/2026-10-17-navigation-integration"


def test_navigation_replay_retains_native_provenance_and_frozen_scope():
    """Preserve original archive source identities and verify their Git bytes."""
    assert verify_run_sources(ARCHIVE) > 0
    record = run_record(ARCHIVE, "navigation-integration.json")
    assert "models/libraries/navigation/inland-pair.sysml" in record["sourceHashes"]
    assert "models/analyses/navigation-controller.sysml" in record["sourceHashes"]
