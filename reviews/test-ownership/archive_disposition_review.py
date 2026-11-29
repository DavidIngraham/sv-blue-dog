"""Retire archive engineering assertions after their native replacements pass.

Keep JSON/model transport, immutable-source provenance and checkpoint integrity
in Python. The receipt records original fingerprints and executed native cases.
This edits Python only; the native model remains the engineering authority.
"""

import ast
import json
import xml.etree.ElementTree as ET

from inventory import ROOT, LEDGER, scan

PREFIX = "BlueDogRegressionArchive"
MAPPINGS = {
    "tests/test_recorded_evidence.py::test_archived_candidate_is_not_relabelled_as_verified": (
        "BaselineSearch::recordedSearch",
    ),
    "tests/test_coupled_evidence.py::test_coupled_search_preserves_balance_and_explicit_nonqualification": (
        "BaselineSearch::",
    ),
    "tests/test_coupled_evidence.py::test_all_declared_sensitivities_are_recorded": (
        "BaselineReplay::",
    ),
    "tests/test_coupled_evidence.py::test_water_ingress_sensitivity_covers_both_media_and_locked_rig_positions": (
        "BaselineRecovery::",
    ),
    "tests/test_coupled_evidence.py::test_missing_pitch_samples_have_full_range_diagnostic": (
        "BaselineRecovery::retainedDiagnosticCoverage",
        "Checks::",
    ),
    "tests/test_current_sizing.py::test_full_search_keeps_design_free_and_controls_in_declared_domain": (
        "BingenSearch::",
    ),
    "tests/test_current_sizing.py::test_current_replay_has_all_scenarios_and_native_reviews_match_evidence": (
        "BingenReplay::",
    ),
    "tests/test_current_sizing.py::test_convergence_flags_recompute_from_recorded_coefficients": (
        "Convergence::",
    ),
    "tests/test_current_sizing.py::test_current_recovery_covers_ingress_media_and_missing_pitch_samples": (
        "BingenRecovery::",
        "Checks::",
    ),
    "tests/test_continuation.py::test_archived_campaign_and_model_projection_agree": (
        "Continuation::originalHistory",
    ),
    "tests/test_continuation.py::test_finite_passage_projection_preserves_interrupted_status_and_lineage": (
        "Continuation::finiteHistory",
    ),
    "tests/test_navigation_campaign.py::test_navigation_replay_retains_native_provenance_and_frozen_scope": (
        "Navigation::frozenScope",
    ),
    "tests/test_navigation_campaign.py::test_summary_keeps_adverse_controls_and_refusal_separate_from_steering": (
        "Navigation::baselineOutcomes",
        "Navigation::unassessedOutcomes",
        "Navigation::assessedOutcomes",
    ),
    "tests/test_srr_current.py::test_current_candidate_has_positive_energy_and_passes_refined_screens": (
        "SRR::",
    ),
}

# Retain existing names for ledger continuity; docstrings explain narrowed scope.
REPLACEMENTS = {
    "test_archived_candidate_is_not_relabelled_as_verified": '''def test_archived_candidate_is_not_relabelled_as_verified():
    """Compare archived design/status transport; native objectives own acceptance."""
    from tools.boat_analysis.model.runtime import load_model

    result = baseline_record("coupled-sizing-search.json")
    model = load_model()
    assert result["qualified"] is model.eval("BlueDogEvidenceBaselineSearchObservations::record.qualified")
    assert result["design"] == {
        name: model.eval("BlueDogEvidenceRecordedSizing::candidate::" + name)
        for name in result["design"]
    }
''',
    "test_full_search_keeps_design_free_and_controls_in_declared_domain": '''def test_full_search_keeps_design_free_and_controls_in_declared_domain():
    """Verify resumed optimizer bytes and seed transport; SysML owns the domain."""
    result = run_record(CURRENT, "coupled-sizing-search.json")
    if result["resumed"]:
        assert result["resumeCheckpointSha256"] == digest(CURRENT / "optimizer-start.json")
        assert result["seedNormalizedDesignAndStates"] == run_record(CURRENT, "optimizer-start.json")["bestZ"]
''',
    "test_current_replay_has_all_scenarios_and_native_reviews_match_evidence": '''def test_current_replay_has_all_scenarios_and_native_reviews_match_evidence(native_model):
    """Compare retained JSON fields with native projection values, without policy."""
    replay = run_record(CURRENT, "coupled-sizing-replay.json")
    for case in replay["scenarios"]:
        scenario = native_model.instantiate(f"BlueDogEvidenceCurrentSizing::{case['scenario']}")
        assert scenario.numericallyBalanced is case["numericallyBalanced"]
        assert scenario.operatingMargins == [case["minimumOperatingMargin"]]
        assert scenario.structuralMargins == list(case["structure"].values())
        assert scenario.acceptanceRouteMargins == case["westerlyRoute"][:3]
''',
    "test_archived_campaign_and_model_projection_agree": '''def test_archived_campaign_and_model_projection_agree():
    """Verify immutable source integrity and original projection serialization."""
    from tools.boat_analysis.evidence.continuation import model_source
    from tools.boat_analysis.evidence.records import ROOT, verify_run_sources
    from tools.boat_analysis.evidence.projection import read_projection

    directory = ROOT / "evidence/runs/2026-10-12-continuation"
    assert verify_run_sources(directory) > 10
    assert read_projection("sizing-continuation") == model_source(directory)
''',
    "test_finite_passage_projection_preserves_interrupted_status_and_lineage": '''def test_finite_passage_projection_preserves_interrupted_status_and_lineage():
    """Verify source lineage and projection bytes; native cases own stage verdicts."""
    from tools.boat_analysis.evidence.continuation import model_source
    from tools.boat_analysis.evidence.records import ROOT, verify_run_sources
    from tools.boat_analysis.evidence.projection import read_projection

    directory = ROOT / "evidence/runs/2026-10-12-finite-passage"
    assert verify_run_sources(directory) > 10
    assert read_projection("finite-passage-sizing") == model_source(directory, "BlueDogEvidenceFinitePassageSizing")
''',
    "test_navigation_replay_retains_native_provenance_and_frozen_scope": '''def test_navigation_replay_retains_native_provenance_and_frozen_scope():
    """Preserve original archive source identities and verify their Git bytes."""
    assert verify_run_sources(ARCHIVE) > 100
    record = run_record(ARCHIVE, "navigation-integration.json")
    assert "models/libraries/navigation/inland-pair.sysml" in record["sourceHashes"]
    assert "models/analyses/navigation-controller.sysml" in record["sourceHashes"]
''',
}


def main():
    """Require passing archive cases and transport before retiring old assertions."""
    receipt = ET.parse(ROOT / "build/analysis/archive-native.xml")
    assert not receipt.findall(".//failure") and not receipt.findall(".//error")
    from tools.boat_analysis.evidence.archive_observations import projections

    transport_passes = {
        node.attrib["name"] for node in receipt.findall(".//testcase") if not list(node)
    }
    assert all(
        f"test_native_observations_preserve_archived_values[{record.name}]"
        in transport_passes
        for record in projections()
    ), "Archive-to-model transport has not passed for every projection"
    passed = {
        node.attrib["name"][len("test_model_regression[") : -1]
        for node in receipt.findall(".//testcase")
        if node.attrib["name"].startswith("test_model_regression[") and not list(node)
    }
    mappings = {}
    for identity, prefixes in MAPPINGS.items():
        matches = []
        for suffix in prefixes:
            selected = sorted(n for n in passed if n.startswith(PREFIX + suffix))
            assert selected, (identity, suffix)
            matches.extend(selected)
        mappings[identity] = sorted(set(matches))
    original = json.loads((ROOT / "build/analysis/archive-before.json").read_text())
    before = scan()
    for filename in sorted({key.split("::")[0] for key in mappings}):
        path = ROOT / filename
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines(keepends=True)
        nodes = [
            n
            for n in ast.parse(source).body
            if isinstance(n, ast.FunctionDef) and filename + "::" + n.name in mappings
        ]
        for node in reversed(nodes):
            assert not node.decorator_list
            identity = filename + "::" + node.name
            assert before[identity]["sha256"] == original[identity]["sha256"], identity
            lines[node.lineno - 1 : node.end_lineno] = [REPLACEMENTS.get(node.name, "")]
        path.write_text("".join(lines), encoding="utf-8")
    current = scan()
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    for identity, cases in mappings.items():
        retained = identity in current
        ledger[identity] = dict(
            sha256=current[identity]["sha256"]
            if retained
            else before[identity]["sha256"],
            disposition="retain" if retained else "migrated",
            reason="Native cases own engineering coverage, residuals, bounds, convergence and scope. Python retains only archive integrity and projection/checkpoint transport."
            if retained
            else "Engineering assertions execute natively from provenance-tagged archive observations; the superseded Python oracle is removed.",
            nativeCases=cases,
            previousSha256=original[identity]["sha256"],
        )
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    (ROOT / "build/analysis/archive-disposition-review.json").write_text(
        json.dumps(
            dict(
                mappings=mappings,
                retired=[i for i in mappings if i not in current],
                simplified=[i for i in mappings if i in current],
            ),
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print("Migrated", len(mappings), "archive test responsibilities")


def finalize_review():
    """Record scoped formatting/docstring changes and the new transport boundaries."""
    current = scan()
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    files = {key.split("::")[0] for key in MAPPINGS}
    reviewed = []
    for identity, record in current.items():
        if identity.startswith("tests/test_archive_observation_transport.py::"):
            ledger[identity] = dict(
                sha256=record["sha256"],
                disposition="retain",
                reason="Immutable JSON/source provenance and lossless native value transport. The catalog contains raw observations and source identities, not Python engineering predicates; native archive cases own all acceptance expectations.",
            )
            reviewed.append(identity)
        elif (
            identity.split("::")[0] in files
            and ledger[identity]["sha256"] != record["sha256"]
        ):
            ledger[identity]["sha256"] = record["sha256"]
            ledger[identity]["documentationReview"] = (
                "Scoped Ruff formatting and interface docstrings after the archive migration. Unchanged solver controls and outstanding engineering migrations retain their prior disposition."
            )
            reviewed.append(identity)
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    path = ROOT / "build/analysis/archive-disposition-review.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    result["finalSourceReview"] = reviewed
    result["remainingMigrations"] = sum(
        ledger[identity]["disposition"] not in {"retain", "native-orchestration"}
        for identity in current
    )
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("Reviewed", len(reviewed), "final transport/documentation fingerprints")


if __name__ == "__main__":
    main()
