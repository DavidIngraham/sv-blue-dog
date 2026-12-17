"""Native analysis intended-use and limitation inventory, without acceptance claims."""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots
from tools.failure_analysis.library import project_roots
from collections import Counter
from dataclasses import asdict, replace
import hashlib
import json
from pathlib import Path
from .runtime import ROOT, model_files
from .install import REVISION


def _inventory_table(model, query, roots):
    """Run each package-local native projection over disjoint root batches.

    Both queries select descendants independently per package. Keep the
    native row type and schema. Interleave packages so a sparse final
    group of new cases can still resolve the metadata column types from
    the existing inventory. Bound each evaluation's graph visits.
    """
    count = max(1, (len(roots) + 47) // 48)
    results = [
        model.run_document_query(
            "BlueDogAnalysisQueries::" + query,
            bindings={"packageNames": roots[i::count]},
        )
        for i in range(count)
    ]
    if not results or any(t.columns != results[0].columns for t in results):
        raise ValueError("Missing or inconsistent analysis inventory schema")
    return replace(results[0], rows=tuple(row for t in results for row in t.rows))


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
    table = _inventory_table(m, "Uses", roots)
    rows = {r.element.id: r for r in table}
    errors = []
    checks = _inventory_table(m, "UseChecks", roots)
    if (
        len(table) != len(rows)
        or set(rows) != {item.id for item in inventory}
        or {row.element.id for row in checks} != set(rows)
    ):
        raise ValueError("Incomplete or duplicate native analysis inventory")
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
