"""Native configuration identity and resource-accounting scope audit."""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots
from tools.failure_analysis.library import project_roots
from .runtime import scalar_outputs
from dataclasses import asdict
from google.protobuf.json_format import MessageToDict
import hashlib, json
from pathlib import Path
from .runtime import ROOT, model_files
from .install import REVISION


def native_configuration_audit(sources=None):
    """Audit configuration identities, installation scope, and resource allocations using native model facts.

    Use supplied source snapshots or current project inputs. Return provenance,
    findings, and query tables; this structural audit does not execute physical
    verification or establish engineering acceptance."""
    sources = (
        tuple(sources)
        if sources is not None
        else tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    )
    q = ROOT / "models/vehicle/verification/configuration-queries.sysml"
    sources = source_snapshots(sources)
    m = parse_model(sources, strict=True)
    tables = {
        n: m.run_document_query("BlueDogConfigurationDocuments::" + n)
        for n in ("Contexts", "Installation", "Scopes", "Allocations")
    }
    errors = []
    contexts = {r.element.id: r for r in tables["Contexts"]}
    roots = sorted({child.id for root in project_roots(m) for child in root.children()})
    for query, messages in (
        ("ContextChecks", ("C01 Incomplete configuration context",)),
        (
            "ScopeChecks",
            (
                "C07 Incomplete accounting context",
                "C07 Invalid allocated quantity",
            ),
        ),
        ("ContextCoverage", ("C02 Unclassified top-level design/parameter part",)),
    ):
        checks = m.run_document_query(
            "BlueDogConfigurationDocuments::" + query,
            bindings={"roots": roots} if query == "ContextCoverage" else None,
        )
        if not checks.columns or not checks.rows:
            raise ValueError(
                "Native configuration checks returned no objectives: " + query
            )
        for row in checks:
            for message, cell in zip(messages, row.cells, strict=True):
                if len(cell) != 1 or type(cell[0]) is not bool:
                    raise ValueError(
                        "Unevaluated native configuration check: " + row.element.id
                    )
                if not cell[0]:
                    errors.append(message + ": " + row.element.id)

    def eq(key, values):
        return {
            "@type": "PrimitiveConstraint",
            "property": key,
            "operator": "=",
            "value": values,
        }

    occurrences = m.query(
        scope=roots,
        select=["owner", "type"],
        where={
            "@type": "CompositeConstraint",
            "operator": "and",
            "constraint": [
                eq("@type", ["PartUsage"]),
                eq("type", ["MarineDesign::Design", "MarineDesign::Parameters"]),
            ],
        },
    )
    independent_designs = {
        row.element.id
        for row in m.run_document_query(
            "BlueDogConfigurationDocuments::IndependentDesigns",
            bindings={"roots": roots},
        )
    }
    assessment = "BlueDogConfigurationManagement::currentReview"
    result = m.run_analysis(assessment)
    review = scalar_outputs(m, assessment, result.outputs)
    if not result.verdicts or not result.satisfied:
        errors.append(
            "C07 Native accounting consistency objective failed: " + assessment
        )
    open_installation = [
        name
        for name, cell in zip(
            tables["Installation"].columns[2:7],
            tables["Installation"].rows[0].cells[2:7],
        )
        if not cell
    ]
    open_quantities = [
        dict(scope=r.element.id, missingPeak=True)
        for r in m.run_document_query(
            "BlueDogConfigurationDocuments::UnboundedPowerPeaks"
        )
    ]
    return dict(
        runtimeRevision=REVISION,
        modelHash=m.hash,
        sourceHashes={
            str(Path(p).relative_to(ROOT)): hashlib.sha256(t.encode()).hexdigest()
            for p, t in sources
        },
        auditSources={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (q, Path(__file__), ROOT / "tools/failure_analysis/library.py")
        },
        diagnostics=[str(d) for d in m.diagnostics],
        errors=errors,
        review=review,
        verdicts=[
            MessageToDict(
                verdict._pb,
                preserving_proto_field_name=True,
                always_print_fields_with_no_presence=True,
            )
            for verdict in result.verdicts
        ],
        summary=dict(
            configurationContexts=len(contexts),
            accountingScopes=len(tables["Scopes"].rows),
            topLevelDesignParameterParts=len(independent_designs),
        ),
        missingInstallationRecords=open_installation,
        unboundedPowerPeaks=open_quantities,
        openRequiredQuantities=[
            r.element.id
            for r in m.run_document_query(
                "BlueDogConfigurationDocuments::MissingRequiredQuantities"
            )
        ],
        designOccurrences=[
            dict(id=r.id, properties=r.properties, topLevel=r.id in independent_designs)
            for r in occurrences
        ],
        tables={n: asdict(t) for n, t in tables.items()},
        interpretation="Native context and bound-quantity inventory, not a complete installed BOM, measured budget, "
        "functional coverage proof or configuration acceptance. Blank quantities are not zero; row boundaries govern aggregation.",
    )


def main():
    """Run the native audit, optionally save its report, and exit nonzero on findings."""
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    r = native_configuration_audit()
    if a.output:
        a.output.write_text(json.dumps(r, default=str, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: r[k]
                for k in (
                    "summary",
                    "review",
                    "errors",
                    "diagnostics",
                    "missingInstallationRecords",
                    "unboundedPowerPeaks",
                )
            },
            indent=2,
        )
    )
    raise SystemExit(bool(r["errors"] or r["diagnostics"]))


if __name__ == "__main__":
    main()
