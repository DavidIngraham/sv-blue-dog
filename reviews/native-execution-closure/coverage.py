"""Inventory native analysis objectives and requirement coverage for this review.

This is a read-only inspection, not a verification runner. Metamodel properties,
use annotations and coverage links come from OpenSysML; missing or unsupported
properties are retained explicitly. The receipt identifies the exact input
snapshot and contains no copied engineering expectations.
"""

from collections import Counter
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import load_model, model_snapshot
from tools.failure_analysis.library import project_roots


def inventory():
    """Return native facts; do not run analyses or infer physical acceptance."""
    started = time.perf_counter()
    model = load_model()
    roots = sorted({c.id for root in project_roots(model) for c in root.children()})
    uses = model.run_document_query(
        "BlueDogAnalysisQueries::Uses", bindings={"packageNames": roots}
    )
    cases = []
    for row in uses:
        # Fixture and benchmark cases are already individually dispositioned in
        # the separation review. Retain their annotations in the full table;
        # inspect production objective/subject properties separately here.
        if row.element.id.startswith("BlueDogRegression"):
            continue
        symbol = model.find(row.element.id)
        properties = symbol.properties(
            "objectiveRequirement", "subjectParameter", "input"
        )
        cases.append(
            dict(
                identity=asdict(row.element),
                use=dict(zip(uses.columns, row.cells, strict=True)),
                properties={value.name: asdict(value) for value in properties},
            )
        )
    return dict(
        runtimeRevision=REVISION,
        modelHash=model.hash,
        sourceHashes={
            name: hashlib.sha256(content.encode()).hexdigest()
            for name, content in model_snapshot(model)
        },
        seconds=time.perf_counter() - started,
        useInventory=asdict(uses),
        productionCases=cases,
        requirementCoverage=asdict(model.run_document_query("BlueDogAudit::Coverage")),
        selectedCases=asdict(
            model.run_document_query(
                "BlueDogRegression::Cases", bindings={"packageNames": roots}
            )
        ),
        verificationPlans=asdict(
            model.run_document_query(
                "BlueDogVerificationQueries::Plans", bindings={"roots": roots}
            )
        ),
    )


def main():
    """Write a review receipt under build/analysis and print a compact inventory."""
    result = inventory()
    output = Path("build/analysis/native-execution-closure/coverage-inventory.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            dict(
                path=str(output),
                seconds=result["seconds"],
                productionCases=len(result["productionCases"]),
                categories=Counter(
                    value
                    for case in result["productionCases"]
                    for value in case["use"]["Category"]
                ),
            ),
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
