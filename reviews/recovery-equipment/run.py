"""Record native equipment allocations and affected configuration accounting.

This review orchestrates model execution only. It does not implement mass or
energy equations, optimize geometry, or accept an installed component budget.
Run after native preparation with the repository's pinned Python environment.
"""

import json
from time import monotonic

from tools.boat_analysis.evidence.records import source_hashes
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    numerical_value,
    scalar_outputs,
    source_files,
)


def main():
    """Write native outputs, verdicts and source identity to a working receipt."""
    started = monotonic()
    model = load_model(
        (*source_files(), ROOT / "reviews/no-powered-recovery/study.sysml")
    )
    names = (
        "BlueDogAnalysisEquipmentAccounting::RecoveryExemption",
        "BlueDogAnalysisConfigurationMass::IC01",
        "BlueDogAnalysisConfigurationMass::IC03",
        "BlueDogAnalysisConfigurationEnergy::IC01",
        "BlueDogAnalysisConfigurationEnergy::IC03Sun",
        "BlueDogAnalysisConfigurationEnergy::IC03NoHarvest",
        "BlueDogReviewNoPoweredRecovery::Inputs",
    )
    cases = {}
    for name in names:
        result = model.run_analysis(name)
        cases[name] = dict(
            outputs=numerical_value(scalar_outputs(model, name, result.outputs)),
            satisfied=result.satisfied,
            verdicts=[v.explain() for v in result.verdicts],
            diagnostics=[str(d) for d in result.diagnostics],
        )
        print(name, result.satisfied, flush=True)
    report = dict(
        modelHash=model.hash,
        runtimeRevision=REVISION,
        sourceHashes=source_hashes(
            [
                "reviews/no-powered-recovery/study.sysml",
                "reviews/recovery-equipment/run.py",
            ]
        ),
        elapsedSeconds=monotonic() - started,
        cases=cases,
        scope="Planning allocation decomposition and conditional native accounting; no new sailing optimization or physical qualification",
    )
    output = ROOT / "build/analysis/recovery-equipment/results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(output, flush=True)


if __name__ == "__main__":
    main()
