"""Audit V&V plans using native methods, objectives and configuration facts.

This inventory executes no verification and makes no acceptance decision.
"""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots
from tools.failure_analysis.library import project_roots
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
from .runtime import ROOT, model_files
from .install import REVISION


def native_verification_audit(sources=None):
    """Audit verification objectives, procedures, and evidence relationships using native model facts.

    Use supplied source snapshots or current project inputs. Return provenance,
    findings, and query tables; this structural audit does not execute physical
    verification or establish engineering acceptance."""
    sources = (
        tuple(sources)
        if sources is not None
        else tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    )
    query_file = ROOT / "models/vehicle/verification/planning-queries.sysml"
    sources = source_snapshots(sources)
    m = parse_model(sources, strict=True)
    roots = sorted({child.id for root in project_roots(m) for child in root.children()})
    tables = dict(
        Plans=m.run_document_query(
            "BlueDogVerificationQueries::Plans", {"roots": roots}
        ),
        PlannedVerdicts=m.run_document_query(
            "BlueDogVerificationQueries::PlannedVerdicts"
        ),
        IntegrationConfigurations=m.run_document_query(
            "BlueDogVerificationQueries::IntegrationConfigurations"
        ),
    )
    errors = []
    messages = (
        "V04 Missing planned method",
        "V01 Missing verification objective",
    )
    checks = m.run_document_query(
        "BlueDogVerificationQueries::PlanChecks", {"roots": roots}
    )
    if not checks.columns or not checks.rows:
        raise ValueError("Native verification checks returned no objectives")
    for row in checks:
        for message, cell in zip(messages, row.cells, strict=True):
            if len(cell) != 1 or type(cell[0]) is not bool:
                raise ValueError(
                    "Unevaluated native verification check: " + row.element.id
                )
            if not cell[0]:
                errors.append(message + ": " + row.element.id)
    open_evidence = []
    for row in tables["IntegrationConfigurations"]:
        open_evidence.append(
            dict(
                plan=row.element.id,
                missing=[
                    name
                    for name, cell in zip(
                        tables["IntegrationConfigurations"].columns[4:], row.cells[4:]
                    )
                    if not cell
                ],
            )
        )
    return dict(
        runtimeRevision=REVISION,
        modelHash=m.hash,
        sourceHashes={
            str(Path(p).relative_to(ROOT)): hashlib.sha256(t.encode()).hexdigest()
            for p, t in sources
        },
        auditSources={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (
                query_file,
                Path(__file__),
                ROOT / "tools/failure_analysis/library.py",
            )
        },
        diagnostics=[str(d) for d in m.diagnostics],
        errors=errors,
        summary=dict(
            verificationDefinitions=len(tables["Plans"].rows),
            withPlannedMethods=sum(bool(r.cells[1]) for r in tables["Plans"]),
            declaredPlanResults=len(tables["PlannedVerdicts"].rows),
            integrationPlans=len(open_evidence),
        ),
        openEvidence=open_evidence,
        tables={name: asdict(table) for name, table in tables.items()},
        executedByAudit=False,
        evidenceAcceptanceAssessed=False,
        interpretation="Native plan inventory only. Method tags are plans; declared plan results are not executions. "
        "Numerical verification definitions require bound subjects. Empty article/procedure/instrument fields remain "
        "evidence gaps. Eligibility calculations do not decide acceptance; historical artifacts keep their subjects.",
    )


def main():
    """Run the native audit, optionally save its report, and exit nonzero on findings."""
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = native_verification_audit()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, default=str, indent=2) + "\n")
    print(
        json.dumps(
            dict(
                summary=report["summary"],
                diagnostics=report["diagnostics"],
                errors=report["errors"],
                openEvidence=report["openEvidence"],
            ),
            indent=2,
        )
    )
    raise SystemExit(bool(report["errors"] or report["diagnostics"]))


if __name__ == "__main__":
    main()
