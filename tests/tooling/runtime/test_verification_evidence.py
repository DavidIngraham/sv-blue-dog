"""Native V&V planning, evidence applicability and meaningful negative controls."""

import pytest
from tools.boat_analysis.model.runtime import ROOT, model_files
from tools.boat_analysis.model.verification_audit import native_verification_audit
from tests.native_edits import delete_symbols


@pytest.fixture(scope="module")
def sources():
    """Share immutable source text; mutation checks create separate model snapshots."""
    return tuple((str(p), p.read_text()) for p in model_files())


@pytest.fixture(scope="module")
def report(sources):
    """Share the native audit report without executing physical procedures."""
    return native_verification_audit(sources)


def test_all_project_definitions_have_methods_and_objectives_without_execution(
    report, native_model
):
    """Serialize the native plan tables without turning plans into executions."""
    from dataclasses import asdict
    from tools.failure_analysis.library import project_roots

    roots = sorted(
        {child.id for root in project_roots(native_model) for child in root.children()}
    )
    for name, table in report["tables"].items():
        bindings = {"roots": roots} if name == "Plans" else {}
        assert table == asdict(
            native_model.run_document_query(
                "BlueDogVerificationQueries::" + name, bindings
            )
        )
    assert (
        report["executedByAudit"] is False
        and report["evidenceAcceptanceAssessed"] is False
    )
    table = report["tables"]["IntegrationConfigurations"]
    assert report["openEvidence"] == [
        dict(
            plan=row["element"]["id"],
            missing=[
                label
                for label, cell in zip(
                    table["columns"][4:], row["cells"][4:], strict=True
                )
                if not cell
            ],
        )
        for row in table["rows"]
    ]


def test_nested_unplanned_verification_is_not_lost_beneath_namespace_containers(
    sources,
    report,
):
    """Add an unplanned nested definition and compare discovery before and after."""
    extra = "package AdditionalVerification { package Nested { verification def Unplanned { subject target; } } }"
    changed = native_verification_audit(
        (*sources, (str(ROOT / "reviews/nested-verification.sysml"), extra))
    )
    identity = "AdditionalVerification::Nested::Unplanned"
    assert "V04 Missing planned method: " + identity in changed["errors"]
    baseline = {row["element"]["id"] for row in report["tables"]["Plans"]["rows"]}
    found = {row["element"]["id"] for row in changed["tables"]["Plans"]["rows"]}
    assert found == baseline | {identity}
    assert (
        changed["summary"]["verificationDefinitions"]
        == report["summary"]["verificationDefinitions"] + 1
    )


def test_missing_method_annotation_is_detected(sources):
    """Delete the method annotation while preserving its verification definition."""
    mutant = delete_symbols(
        sources,
        "BlueDogVerificationRequirements::ResetRecoveryVerification::plannedTest",
    )
    assert (
        "V04 Missing planned method: BlueDogVerificationRequirements::ResetRecoveryVerification"
        in native_verification_audit(mutant)["errors"]
    )
