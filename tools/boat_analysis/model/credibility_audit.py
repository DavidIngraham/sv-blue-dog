"""Native analysis intended-use and limitation inventory, without acceptance claims."""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots
from tools.failure_analysis.library import project_roots
from collections import Counter
from dataclasses import asdict
import hashlib, json
from pathlib import Path
from .runtime import ROOT, model_files
from .install import REVISION


def native_credibility_audit(sources=None):
    """Audit analysis intended uses and declared limitations using native model facts.

    Use supplied source snapshots or current project inputs. Return provenance,
    findings, and query tables; this structural audit does not execute physical
    verification or establish engineering acceptance."""
    sources = (
        tuple(sources)
        if sources is not None
        else tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    )
    q = ROOT / "models/vehicle/verification/analysis-queries.sysml"
    sources = source_snapshots(sources)
    m = parse_model(sources, strict=True)
    roots = sorted({c.id for r in project_roots(m) for c in r.children()})
    inventory = m.query(
        scope=roots,
        select=["@type", "owner", "type"],
        where={
            "@type": "PrimitiveConstraint",
            "property": "@type",
            "operator": "=",
            "value": ["AnalysisCaseDefinition", "AnalysisCaseUsage"],
        },
    )
    table = m.run_document_query(
        "BlueDogAnalysisQueries::Uses", bindings={"packageNames": roots}
    )
    rows = {r.element.id: r for r in table}
    errors = []
    checks = m.run_document_query(
        "BlueDogAnalysisQueries::UseChecks", bindings={"packageNames": roots}
    )
    if not checks.columns or not checks.rows:
        raise ValueError("Native analysis checks returned no objectives")
    for row in checks:
        for message, cell in zip(checks.columns, row.cells, strict=True):
            if len(cell) != 1 or type(cell[0]) is not bool:
                raise ValueError("Unevaluated native analysis check: " + row.element.id)
            if not cell[0]:
                errors.append(message + ": " + row.element.id)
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
        summary=dict(
            analysisCases=len(inventory),
            registeredCases=len(rows),
            nativeTypes=dict(Counter(c.get("@type") for c in inventory)),
            useCategories=dict(Counter(r.cells[1][0] for r in table if r.cells[1])),
        ),
        table=asdict(table),
        interpretation="Use/limitation coverage only. Category annotations neither execute analyses nor demonstrate validation, credibility ratings or acceptance.",
    )


def main():
    """Run the native audit, optionally save its report, and exit nonzero on findings."""
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    r = native_credibility_audit()
    if a.output:
        a.output.write_text(json.dumps(r, default=str, indent=2) + "\n")
    print(json.dumps({k: r[k] for k in ("summary", "errors", "diagnostics")}, indent=2))
    raise SystemExit(bool(r["errors"] or r["diagnostics"]))


if __name__ == "__main__":
    main()
