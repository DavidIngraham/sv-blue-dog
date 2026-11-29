"""Native hazard/control/disposition audit; no risk acceptance or probability inference."""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots
from .runtime import analysis_outputs
from dataclasses import asdict
import hashlib, json
from pathlib import Path
from .runtime import ROOT, connection, model_files
from .install import REVISION


def native_safety_audit(sources=None):
    """Audit safety controls, failure records, and risk dispositions using native model facts.

    Use supplied source snapshots or current project inputs. Return provenance,
    findings, and query tables; this structural audit does not execute physical
    verification or establish engineering acceptance."""
    sources = (
        tuple(sources)
        if sources is not None
        else tuple((str(p), p.read_text()) for p in model_files())
    )
    q = ROOT / "models/vehicle/verification/safety-queries.sysml"
    sources = source_snapshots(sources)
    m = parse_model(sources, strict=True)
    tables = {
        n: m.run_document_query("BlueDogSafetyDocuments::" + n)
        for n in ("Hazards", "Basis", "Dispositions", "FailureModes")
    }
    support_table = m.run_document_query("BlueDogSafetyDocuments::Support")
    support = {
        row.element.id: {
            category: [element.id for element in cell]
            for category, cell in zip(support_table.columns, row.cells, strict=True)
        }
        for row in support_table
    }
    errors = []
    for query, messages in (
        (
            "HazardChecks",
            ("S01 Incomplete hazard context",),
        ),
        (
            "SupportChecks",
            tuple("S02 Missing " + category for category in support_table.columns),
        ),
        ("CriticalCoverageChecks", ("S02 Unmapped critical failure",)),
    ):
        for row in m.run_document_query("BlueDogSafetyDocuments::" + query):
            for message, cell in zip(messages, row.cells, strict=True):
                if cell != (True,):
                    errors.append(message + ": " + row.element.id)
    open_records = [
        dict(
            hazard=r.element.id,
            missing=[
                name
                for name, cell in zip(tables["Dispositions"].columns[5:8], r.cells[5:8])
                if not cell
            ],
            closed=r.cells[8][0],
        )
        for r in tables["Dispositions"]
    ]
    safety = analysis_outputs(
        m,
        "BlueDogAnalysisSafety::SafetyReview",
        subject="BlueDogAnalysisSafety::gorge",
    )
    fmea = analysis_outputs(
        m,
        "FailureAnalysis::DesignFailureReview",
        subject="BlueDogAnalysisSafetyDFMEA::starter",
    )
    return dict(
        runtimeRevision=REVISION,
        modelHash=m.hash,
        sourceHashes={
            str(Path(p).relative_to(ROOT)): hashlib.sha256(t.encode()).hexdigest()
            for p, t in sources
        },
        auditSources={
            str(p.relative_to(ROOT)): hashlib.sha256(p.read_text().encode()).hexdigest()
            for p in (q, Path(__file__))
        },
        diagnostics=[str(d) for d in m.diagnostics],
        errors=errors,
        safetyReview=safety,
        fmeaReview=fmea,
        support=support,
        openRecords=open_records,
        tables={n: asdict(t) for n, t in tables.items()},
        interpretation="Initial current-Gorge argument only. Native review readiness is a supplied-evidence precondition, "
        "not accepted physical effectiveness, completeness, quantified risk or actual risk acceptance.",
    )


def main():
    """Run the native audit, optionally save its report, and exit nonzero on findings."""
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    r = native_safety_audit()
    if args.output:
        args.output.write_text(json.dumps(r, default=str, indent=2) + "\n")
    print(
        json.dumps(
            {
                k: r[k]
                for k in (
                    "errors",
                    "diagnostics",
                    "safetyReview",
                    "fmeaReview",
                    "openRecords",
                )
            },
            indent=2,
        )
    )
    raise SystemExit(bool(r["errors"] or r["diagnostics"]))


if __name__ == "__main__":
    main()
