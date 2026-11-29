"""Check native coverage semantics and a real missing-objective failure."""

import hashlib
import json

import pytest

from tools.boat_analysis.model import audit
from tools.boat_analysis.model.runtime import model_files
from tests.native_edits import replace_unique, set_values


@pytest.fixture(scope="module")
def report():
    """Share the native audit report without executing physical procedures."""
    return audit.native_audit()


def test_current_coverage_distinguishes_plans_studies_and_future_scope(
    report, native_model
):
    """Reporting preserves native classifications without claiming execution."""
    native = {
        row.element.id: row.cells
        for row in native_model.run_document_query(
            "BlueDogAudit::CoverageClassification"
        )
    }
    assert {row["requirement"] for row in report["coverage"]} == set(native)
    for row in report["coverage"]:
        future, study = native[row["requirement"]]
        assert (row["applicability"] == "future_only") == future[0]
        assert (row["classification"] == "study_objective") == study[0]
    for field, query in {
        "requirements": "Requirements",
        "current": "CurrentRequirements",
        "currentRequirements": "CurrentDesignRequirements",
        "currentStudyObjectives": "CurrentStudyRequirements",
        "future": "DeferredRequirements",
    }.items():
        assert report["summary"][field] == len(
            native_model.run_document_query("BlueDogAudit::" + query).rows
        )
    assert all(
        not r["executedByAudit"] and not r["evidenceAcceptanceAssessed"]
        for r in report["coverage"]
    )
    for row in report["impactExamples"]:
        bindings = {
            name: row[name]
            for name in ("element", "relationship", "direction", "depth")
        }
        assert row["results"] == [
            r.element.id
            for r in native_model.run_document_query("BlueDogAudit::Impact", bindings)
        ]


def test_removing_a_current_verification_objective_is_detected():
    """Delete a real objective and require the unchanged native audit to find it."""
    sources = [(str(p), p.read_text()) for p in model_files()]
    needle = "verify BlueDogRequirements::roundTrip;"
    assert sum(text.count(needle) for _, text in sources) == 1
    altered = replace_unique(sources, needle, "")
    result = audit.native_audit(altered)
    assert (
        "Missing current verification objective: BlueDogRequirements::roundTrip"
        in result["errors"]
    )


@pytest.mark.parametrize(
    "replacement,expected",
    [
        ("end #derive target ::> transGorgeChallenge;", "Self-derivation"),
        (
            "end #derive target ::> BlueDogArchitecture::MissionContext::boat;",
            "Non-requirement derivation end",
        ),
        ("end target ::> navigationRules;", "Invalid derivation arity"),
    ],
    ids=["self", "wrong-kind", "missing-derived-tag"],
)
def test_native_derivation_predicates_detect_corrupted_ends(replacement, expected):
    """Mutate real connector ends; unchanged native predicates must diagnose them."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    changed = replace_unique(
        sources, "end #derive target ::> navigationRules;", replacement
    )
    report = audit.native_audit(changed)
    assert expected + ": GorgeChallenge::challengeNavigationRules" in report["errors"]


def test_unregistered_evidence_is_rejected(tmp_path, monkeypatch):
    """An unmanifested JSON artifact must fail archive integrity checks."""
    directory = tmp_path / "evidence/runs/example"
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(
        json.dumps({"files": {}, "sourceRevision": "example"})
    )
    (directory / "orphan.json").write_text("{}")
    monkeypatch.setattr(audit, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="Orphaned run JSON"):
        audit.archive_audit()


def test_explicit_current_mission_annotation_does_not_hide_missing_verification():
    """Change applicability and require the newly current objective gap to surface."""
    sources = [(str(p), p.read_text()) for p in model_files()]
    altered = set_values(
        sources,
        {
            "BlueDogMission::Scope::applicability::mission": "BlueDogMission::Scope::MissionKind::gorge"
        },
    )
    result = audit.native_audit(altered)
    changed = next(
        row
        for row in result["coverage"]
        if row["requirement"] == "GorgeChallenge::repeatedOperation"
    )
    assert changed["applicability"] == "current_gorge"
    assert (
        "Missing current verification objective: GorgeChallenge::repeatedOperation"
        in result["errors"]
    )


def test_manifest_input_artifact_change_is_rejected(tmp_path, monkeypatch):
    """Allow line-ending normalization but reject altered archived input content."""
    original = b"original input\n"
    (tmp_path / "input.json").write_bytes(original)
    monkeypatch.setattr(audit, "ROOT", tmp_path)
    manifest = {"inputArtifacts": {"input.json": hashlib.sha256(original).hexdigest()}}
    assert audit.manifest_integrity(manifest) == (0, 1)
    (tmp_path / "input.json").write_bytes(original.replace(b"\n", b"\r\n"))
    assert audit.manifest_integrity(manifest) == (0, 1)
    (tmp_path / "input.json").write_bytes(b"altered input\n")
    with pytest.raises(ValueError, match="Archived input artifact mismatch"):
        audit.manifest_integrity(manifest)
