"""Report model-owned decision context, evidence and acceptance checks.

OpenSysML's indexed query API discovers records across the complete model. Native
queries own policy, register membership and completeness predicates. Python
assembles the public report and preserves source/runtime provenance.
"""

from collections import Counter
from dataclasses import asdict
from google.protobuf.json_format import MessageToDict
import hashlib
import json
from pathlib import Path

from .install import REVISION
from .runtime import (
    ROOT,
    scalar_outputs,
    load_model,
    model_snapshot,
    parse_model,
    source_snapshots,
)

QUERIES = "BlueDogDecisionQueries::"
CHECKS = "BlueDogDecisionChecks::"


def decision_inventory(model):
    """Return native indexed decision records and allocation annotations.

    Unscoped API queries include records outside the declared registers and avoid
    repeatedly traversing the whole model in document-query lambdas. The native
    InventoryChecks query decides whether their placement and kinds are valid.
    """

    def select(property, values):
        return model.query(
            select=["type"],
            where={
                "@type": "PrimitiveConstraint",
                "property": property,
                "operator": "=",
                "value": values,
            },
        )

    records = select("type", ["EngineeringDecisions::DecisionRecord"])
    review_types = select("general", ["EngineeringDecisions::AllocationReview"])
    annotations = select(
        "type",
        ["EngineeringDecisions::AllocationReview", *(row.id for row in review_types)],
    )
    return records, annotations


def native_decision_audit(sources=None):
    """Return native findings, tables and supplied-evidence assessments.

    Use the cached immutable project model by default, or supplied snapshots for
    isolated source-mutation checks. Malformed check results raise ValueError.
    This structural audit establishes neither selection authority nor physical
    acceptance. Source hashes identify the exact parsed snapshot.
    """
    if sources is None:
        model = load_model()
        sources = model_snapshot(model)
    else:
        sources = source_snapshots(tuple(sources))
        model = parse_model(sources, strict=True)
    tables = {
        name: model.run_document_query(QUERIES + name)
        for name in (
            "WorkingRecords",
            "OpenRecords",
            "BasisRecords",
            "RecordStates",
            "Criteria",
            "Basis",
            "DesignBasis",
            "AllocationReviews",
        )
    }
    records, annotations = decision_inventory(model)
    bindings = {
        "recordIds": [r.id for r in records],
        "annotationIds": [r.id for r in annotations],
    }
    errors = []
    for name in (
        "InventoryChecks",
        "WorkingContext",
        "OpenContext",
        "AcceptanceChecks",
        "BasisRecordChecks",
        "StateChecks",
        "CriterionChecks",
    ):
        table = model.run_document_query(
            CHECKS + name, bindings=bindings if name == "InventoryChecks" else None
        )
        if not table.columns or (name == "InventoryChecks" and not table.rows):
            raise ValueError("Native decision checks returned no objectives: " + name)
        for row in table:
            for message, cell in zip(table.columns, row.cells, strict=True):
                if len(cell) != 1 or type(cell[0]) is not bool:
                    raise ValueError(
                        f"Native decision check is not Boolean: {name}: {row.element.id}: {message}"
                    )
                if not cell[0]:
                    errors.append(
                        message
                        if name == "InventoryChecks"
                        else message + ": " + row.element.id
                    )
    actual = model.run_document_query(CHECKS + "ActualRecords")
    missing_actual = []
    for row in actual:
        if not all(len(cell) == 1 and type(cell[0]) is bool for cell in row.cells):
            raise ValueError(
                "Native actual-record completeness is not Boolean: " + row.element.id
            )
        missing_actual.append(
            dict(
                decision=row.element.id,
                missing=[
                    name
                    for name, cell in zip(actual.columns, row.cells, strict=True)
                    if not cell[0]
                ],
            )
        )
    assessments = {}
    verdicts = {}
    for row in model.run_document_query(QUERIES + "Assessments"):
        name = row.element.id.rsplit("::", 1)[-1]
        result = model.run_analysis(row.element.id)
        assessments[name] = scalar_outputs(model, row.element.id, result.outputs)
        verdicts[name] = [
            MessageToDict(
                verdict._pb,
                preserving_proto_field_name=True,
                always_print_fields_with_no_presence=True,
            )
            for verdict in result.verdicts
        ]
        if not result.verdicts or not result.satisfied:
            errors.append(
                "Native decision assessment objective failed: " + row.element.id
            )
    criteria = tables["Criteria"]
    return dict(
        runtimeRevision=REVISION,
        modelHash=model.hash,
        sourceHashes={
            str(Path(p).relative_to(ROOT)): hashlib.sha256(text.encode()).hexdigest()
            for p, text in sources
        },
        auditSources={
            str(p.relative_to(ROOT)): hashlib.sha256(
                p.read_text(encoding="utf-8").encode()
            ).hexdigest()
            for p in (
                ROOT / "models/vehicle/verification/decision-queries.sysml",
                ROOT / "models/vehicle/verification/decision-checks.sysml",
                Path(__file__),
            )
        },
        diagnostics=[str(d) for d in model.diagnostics],
        errors=errors,
        summary=dict(
            workingDecisions=len(tables["WorkingRecords"]),
            openQuestions=len(tables["OpenRecords"]),
            designBasisRecords=len(tables["BasisRecords"]),
            totalDecisionRecords=len(records),
            allocationReviews=len(annotations),
            declaredCriteria=len(criteria),
            criterionClasses=dict(
                Counter(
                    r.cells[2][0].id.rsplit("::", 1)[-1] for r in criteria if r.cells[2]
                )
            ),
        ),
        missingActualRecords=missing_actual,
        assessments=assessments,
        verdicts=verdicts,
        tables={name: asdict(table) for name, table in tables.items()},
        interpretation="Native record/criterion and supplied-evidence assessment only. Missing actual identities remain open; declared gate groups are not exhaustive system acceptance. No hardware ranking, selection or approval inferred.",
    )


def main():
    """Print the native audit, optionally save it, and exit nonzero on findings."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = native_decision_audit()
    if args.output:
        args.output.write_text(
            json.dumps(report, default=str, indent=2) + "\n", encoding="utf-8"
        )
    print(
        json.dumps(
            {
                name: report[name]
                for name in ("summary", "errors", "diagnostics", "assessments")
            },
            indent=2,
        )
    )
    raise SystemExit(bool(report["errors"] or report["diagnostics"]))


if __name__ == "__main__":
    main()
