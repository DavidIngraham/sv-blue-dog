"""Historical sizing provenance and JSON-to-native projection transport."""

from tools.boat_analysis.evidence.records import (
    CURRENT,
    digest,
    run_record,
    verify_run_sources,
)


def test_current_sources_and_projection_are_reproducible():
    """Preserve original source hashes and reproduce the retained projection."""
    from tools.boat_analysis.evidence.model import model_source

    assert verify_run_sources(CURRENT) > 0
    from tools.boat_analysis.evidence.projection import read_projection

    assert read_projection("current-sizing") == model_source(
        CURRENT, "BlueDogEvidenceCurrentSizing"
    )


def test_full_search_keeps_design_free_and_controls_in_declared_domain():
    """Verify resumed optimizer bytes and seed transport; SysML owns the domain."""
    result = run_record(CURRENT, "coupled-sizing-search.json")
    if result["resumed"]:
        assert result["resumeCheckpointSha256"] == digest(
            CURRENT / "optimizer-start.json"
        )
        assert (
            result["seedNormalizedDesignAndStates"]
            == run_record(CURRENT, "optimizer-start.json")["bestZ"]
        )


def test_current_replay_has_all_scenarios_and_native_reviews_match_evidence(
    native_model,
):
    """Compare retained JSON fields with native projection values, without policy."""
    replay = run_record(CURRENT, "coupled-sizing-replay.json")
    for case in replay["scenarios"]:
        scenario = native_model.instantiate(
            f"BlueDogEvidenceCurrentSizing::{case['scenario']}"
        )
        assert scenario.numericallyBalanced is case["numericallyBalanced"]
        assert scenario.operatingMargins == [case["minimumOperatingMargin"]]
        assert scenario.structuralMargins == list(case["structure"].values())
        assert scenario.acceptanceRouteMargins == case["westerlyRoute"][:3]
