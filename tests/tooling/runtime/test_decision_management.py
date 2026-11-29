"""Transport native decision assessments and detect missing context or evidence."""

from tools.boat_analysis.model.runtime import parse_model

import pytest
from tools.boat_analysis.model.runtime import ROOT, model_files
from tools.boat_analysis.model.decision_audit import native_decision_audit
from tests.native_edits import set_values, replace_unique


def test_native_decision_scope_and_current_evidence_are_explicit(native_model):
    """Preserve canonical native table/assessment values in the audit report."""
    from dataclasses import asdict
    from google.protobuf.json_format import MessageToDict
    from tools.boat_analysis.model.runtime import analysis_outputs

    report = native_decision_audit()
    assert report["modelHash"] == native_model.hash
    for name, table in report["tables"].items():
        assert table == asdict(
            native_model.run_document_query("BlueDogDecisionQueries::" + name)
        )
    expected = {
        row.element.id.rsplit("::", 1)[-1]: analysis_outputs(
            native_model, row.element.id
        )
        for row in native_model.run_document_query(
            "BlueDogDecisionQueries::Assessments"
        )
    }
    assert report["assessments"] == expected
    for row in native_model.run_document_query("BlueDogDecisionQueries::Assessments"):
        result = native_model.run_analysis(row.element.id)
        assert report["verdicts"][row.element.id.rsplit("::", 1)[-1]] == [
            MessageToDict(
                verdict._pb,
                preserving_proto_field_name=True,
                always_print_fields_with_no_presence=True,
            )
            for verdict in result.verdicts
        ]


@pytest.mark.parametrize(
    "target,value,error",
    [
        (
            "BlueDogDecisions::TradeCriteria::handling::position",
            "BlueDogDecisions::TradeCriteria::reliabilityStudy.position",
            "Native decision assessment objective failed",
        ),
        (
            "BlueDogDecisions::Context::sizingBaseline::reopenTrigger",
            '""',
            "D01 Missing",
        ),
    ],
    ids=["duplicate-positions", "missing-context"],
)
def test_native_audit_detects_scope_or_criterion_corruption(target, value, error):
    """Detect duplicate ordering positions and missing decision context natively."""
    sources = tuple((str(p), p.read_text()) for p in model_files())
    assert any(
        x.startswith(error)
        for x in native_decision_audit(set_values(sources, {target: value}))["errors"]
    )


def test_new_unclassified_working_decision_is_detected():
    """Reject a new working record without its required decision context."""
    anchor = "    dependency courtesyCollisionSafety from trafficCourtesy to GorgeChallenge::trafficCoexistence;"
    addition = '\n    item unreviewed : EngineeringDecisions::DecisionRecord { attribute :>> disposition="Investigate"; attribute :>> evidenceNeeded="Unknown"; }'
    sources = replace_unique(
        tuple((str(p), p.read_text()) for p in model_files()), anchor, anchor + addition
    )
    assert native_decision_audit(sources)["errors"]


def test_acceptance_flag_without_actual_disposition_identity_is_detected():
    """A source-level acceptance mutation cannot supply missing authority records."""
    sources = tuple((str(p), p.read_text()) for p in model_files())
    # Native ownership identifies exactly the open-question records.
    m = parse_model(sources, strict=True)
    rows = m.query(
        scope=["BlueDogDecisions::OpenQuestions"],
        select=["owner"],
        where={
            "@type": "PrimitiveConstraint",
            "property": "@type",
            "operator": "=",
            "value": ["ItemUsage"],
        },
    )
    bindings = {
        row.id + "::accepted": "true"
        for row in rows
        if row.get("owner") == "BlueDogDecisions::OpenQuestions"
    }
    assert bindings
    sources = set_values(sources, bindings)
    errors = native_decision_audit(sources)["errors"]
    assert sum(x.startswith("D19 Accepted question") for x in errors) == len(bindings)


def test_record_outside_register_scopes_is_not_silently_omitted():
    """Keep an added out-of-scope record visible to native inventory reconciliation."""
    sources = [(str(p), p.read_text()) for p in model_files()]
    sources.append(
        (
            str(ROOT / "models/orphan-test.sysml"),
            """package UnexpectedDecisionScope {
        item orphan : EngineeringDecisions::DecisionRecord {
            attribute :>> recordState = EngineeringDecisions::RecordState::openQuestion;
            attribute :>> question = "Unresolved";
            attribute :>> evidenceNeeded = "Unspecified";
        }
    }""",
        )
    )
    assert (
        "D01 Native decision inventory differs from register"
        in native_decision_audit(sources)["errors"]
    )
