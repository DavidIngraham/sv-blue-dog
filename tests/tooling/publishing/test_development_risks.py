"""Risk publication must preserve unknown likelihood and standard metadata identity."""

from markdown_it import MarkdownIt

from tests.native_cases import native, MODELS


def published_rows(native_documents, query, document):
    """Require the renderer to preserve every native table value as visible text."""
    rows = native_documents.run_document_query("BlueDogRiskDocuments::" + query)
    assert rows.rows
    report = native("-render-document", "BlueDogRiskDocuments::" + document)
    visible = "\n".join(
        "".join(child.content for child in token.children or ())
        for token in MarkdownIt().parse(report)
        if token.type == "inline"
    )
    for row in rows:
        for cell in row.cells:
            assert len(cell) == 1 and isinstance(cell[0], str)
            assert cell[0] in visible


def test_risk_actions_are_published_from_model(native_documents):
    """Keep published actions identical to their native rows."""
    published_rows(native_documents, "ActionsRows", "Actions")


def test_standard_risk_metadata_and_unknown_probability(tmp_path, native_documents):
    """Find standard risk annotations and preserve absent probability cells."""
    source = tmp_path / "risk-query.sysml"
    source.write_text(
        """package RiskCheck {
        private import DocumentQueries::*;
        calc def Rows :> Query {
            Project(source = WhereMetadata(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisDevelopmentRisks")), 'metadata' = "RiskMetadata::Risk"), columns = (
                Column(name = "Risk", path = "risk.identifier"),
                Column(name = "Likelihood", path = "risk.technicalRisk.probability")))
        }
        part def Report :> Document { attribute redefines title = "Risk metadata test"; part table : Table { calc rows : Rows; } }
    }""",
        encoding="utf-8",
    )
    report = native("-render-document", "RiskCheck::Report", models=(*MODELS, source))
    from tools.boat_analysis.model.runtime import load_model

    rows = load_model((*MODELS, source)).run_document_query("RiskCheck::Rows")
    expected = native_documents.run_document_query("BlueDogRiskPlot::Rows")
    assert {row.element.id for row in rows} == {row.element.id for row in expected}
    assert rows.rows
    for row in rows:
        identifier = row.cells[0][0]
        if not row.cells[1]:
            # Missing native probability must render blank, never as a made-up zero.
            assert f"| {identifier} |  |" in report
        else:
            assert str(row.cells[1][0]) in report


def test_assessment_basis_and_evidence_are_published(native_documents):
    """Keep assessment labels, basis and evidence identical to native values."""
    published_rows(native_documents, "AssessmentRows", "Assessments")
