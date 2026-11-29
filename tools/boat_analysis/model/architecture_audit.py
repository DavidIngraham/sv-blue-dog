"""Check architecture correspondences using resolved native model/query facts.

This reports structural obligations and explicit open decisions. It does not
infer routing, behavior, physical independence or verification verdicts.
"""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots
from dataclasses import asdict
from collections import Counter
import hashlib
import json
from pathlib import Path

from .install import REVISION
from .runtime import ROOT, model_files


def native_architecture_audit(sources=None):
    """Audit architecture allocations and interface mappings using native model facts.

    Use supplied source snapshots or current project inputs. Return provenance,
    findings, and query tables; this structural audit does not execute physical
    verification or establish engineering acceptance."""
    sources = (
        tuple(sources)
        if sources is not None
        else tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    )
    query_file = ROOT / "models/vehicle/verification/architecture-queries.sysml"
    sources = source_snapshots(sources)
    model = parse_model(sources, strict=True)
    names = (
        "Responsibilities",
        "LogicalExchanges",
        "ScenarioActions",
        "Mappings",
        "Candidate",
        "OpenDecisions",
    )
    tables = {
        name: model.run_document_query("BlueDogArchitectureAudit::" + name)
        for name in names
    }
    errors = []

    for name in (
        "ResponsibilityChecks",
        "ExchangeChecks",
        "ScenarioChecks",
        "MappingChecks",
    ):
        checks = model.run_document_query("BlueDogArchitectureAudit::" + name)
        if not checks.columns or not checks.rows:
            raise ValueError(
                "Native architecture checks returned no objectives: " + name
            )
        for row in checks:
            if len(row.cells) != len(checks.columns):
                raise ValueError(
                    "Incomplete native architecture check row: " + row.element.id
                )
            for message, cell in zip(checks.columns, row.cells, strict=True):
                if len(cell) != 1 or type(cell[0]) is not bool:
                    raise ValueError(
                        "Unevaluated native architecture check: "
                        + row.element.id
                        + ": "
                        + message
                    )
                if not cell[0]:
                    errors.append(message + ": " + row.element.id)

    inventory = {
        name: model.run_document_query("BlueDogArchitectureAudit::" + name)
        for name in ("LogicalParts", "ScenarioDefinitions", "ScenarioSteps")
    }
    # Counts describe the native inventory; they never determine a verdict.
    mapping_counts = Counter(
        element.id.rsplit("::", 1)[-1]
        for row in tables["Mappings"]
        for element in row.cells[3]
    )
    return dict(
        modelHash=model.hash,
        runtimeRevision=REVISION,
        sourceHashes={
            str(Path(p).relative_to(ROOT))
            if Path(p).is_relative_to(ROOT)
            else p: hashlib.sha256(t.encode()).hexdigest()
            for p, t in sources
        },
        auditSources={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (query_file, Path(__file__))
        },
        diagnostics=[str(d) for d in model.diagnostics],
        errors=errors,
        summary=dict(
            logicalResponsibilities=len(inventory["LogicalParts"].rows),
            logicalExchanges=len(tables["LogicalExchanges"].rows),
            scenarios=len(inventory["ScenarioDefinitions"].rows),
            scenarioSteps=len(inventory["ScenarioSteps"].rows),
            mappings=mapping_counts,
        ),
        tables={name: asdict(table) for name, table in tables.items()},
        interpretation="Native ownership, endpoint coverage, mapping scope and configuration checks only. "
        "Internal mappings are implementation obligations, not executed software. Interface timing, protocol, "
        "authority arbitration, supply and independence decisions remain open; no physical qualification verdict is assigned.",
    )


def main():
    """Run the native audit, optionally save its report, and exit nonzero on findings."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = native_architecture_audit()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, default=str, indent=2) + "\n")
    print(
        json.dumps(
            dict(
                summary=report["summary"],
                diagnostics=report["diagnostics"],
                errors=report["errors"],
            ),
            indent=2,
        )
    )
    raise SystemExit(bool(report["errors"] or report["diagnostics"]))


if __name__ == "__main__":
    main()
