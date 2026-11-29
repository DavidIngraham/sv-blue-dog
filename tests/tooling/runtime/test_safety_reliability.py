"""Hazard linkage, honest closure and reliability dependence assumptions."""

import pytest
from tools.boat_analysis.model.runtime import model_files
from tools.boat_analysis.model.safety_audit import native_safety_audit
from tests.native_edits import edit_sources


@pytest.fixture(scope="module")
def sources():
    """Share immutable sources for independent native mutation checks."""
    return tuple((str(p), p.read_text()) for p in model_files())


@pytest.fixture(scope="module")
def report(sources):
    """Share native safety review serialization without accepting risk."""
    return native_safety_audit(sources)


def test_initial_hazards_have_controls_plans_and_critical_contributors(
    report, native_model
):
    """Preserve native hazard links and executed review outputs in reports."""
    from dataclasses import asdict
    from tools.boat_analysis.model.runtime import analysis_outputs

    for name, table in report["tables"].items():
        assert table == asdict(
            native_model.run_document_query("BlueDogSafetyDocuments::" + name)
        )
    for key, definition, subject in (
        (
            "safetyReview",
            "BlueDogAnalysisSafety::SafetyReview",
            "BlueDogAnalysisSafety::gorge",
        ),
        (
            "fmeaReview",
            "FailureAnalysis::DesignFailureReview",
            "BlueDogAnalysisSafetyDFMEA::starter",
        ),
    ):
        assert report[key] == analysis_outputs(
            native_model, definition, subject=subject
        )
    support = native_model.run_document_query("BlueDogSafetyDocuments::Support")
    assert set(report["support"]) == {row.element.id for row in support}
    for row in support:
        for column, values in zip(support.columns, row.cells, strict=True):
            assert report["support"][row.element.id][column] == [
                element.id for element in values
            ]


@pytest.mark.parametrize(
    "category",
    ["contributors", "controls", "verificationPlans"],
)
def test_missing_hazard_argument_link_is_detected(sources, native_model, category):
    """Remove natively discovered support links and require a missing-category finding."""
    import json

    support = native_model.run_document_query("BlueDogSafetyDocuments::Support")
    row = support.rows[0]
    hazard = row.element.id
    targets = row.cells[support.columns.index(category)]
    assert targets
    names = ", ".join(json.dumps(value.id) for value in targets)
    links = native_model.run_document_query(
        inline_query=f"""DocumentQueries::WhereText(source = DocumentQueries::Project(
            source = BlueDogSafetyDocuments::Basis(),
            columns = (DocumentQueries::Column(name = "Selected", cell = {{
            in link : KerML::Root::Dependency;
            (link.client->ControlFunctions::collect {{ in e : KerML::Root::Element; e.qualifiedName }}) == {json.dumps(hazard)}
            and DocumentQueries::Except(source = link.supplier,
                exclude = DocumentQueries::Named(qualifiedName = ({names})))->SequenceFunctions::size() == 0
        }}))), columns = ("Selected"), operator = "matches", value = "^true$")"""
    )
    assert links.rows

    def remove(editor):
        for link in links:
            editor.delete(link.element.id)

    mutant = edit_sources(sources, remove, owner=links.rows[0].element.id)
    assert (
        "S02 Missing " + category + ": " + hazard
        in native_safety_audit(mutant)["errors"]
    )
