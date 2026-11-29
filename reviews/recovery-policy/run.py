"""Record native recovery-allocation behavior and current resource budgets.

The model supplies configurations, events, policy and acceptance objectives.
This review captures virtual execution and provenance; it does not establish
kayak response time, autonomous recovery capability or physical qualification.
Run after pinned model preparation. Outputs are regenerated under build/analysis.
"""

import json

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    numerical_value,
    scalar_outputs,
)


def main():
    """Execute the affected native cases once and save their outputs and verdicts."""
    model = load_model()
    cases = {}
    for name in (
        "BlueDogAnalysisRecoveryAllocation::NR01",
        "BlueDogAnalysisRecoveryAllocation::NR01CapsizeOutage",
        "BlueDogAnalysisRecoveryAllocation::IC01",
        "BlueDogAnalysisInstalledEquipment::Budgets",
        "BlueDogAnalysisConfigurationMass::NR01",
        "BlueDogAnalysisConfigurationMass::IC01",
        "BlueDogAnalysisConfigurationEnergy::NR01RestrictedVisibility",
    ):
        result = model.run_analysis(name)
        cases[name] = {
            "outputs": numerical_value(scalar_outputs(model, name, result.outputs)),
            "satisfied": result.satisfied,
            "diagnostics": [str(d) for d in result.diagnostics],
            "verdicts": [v.explain() for v in result.verdicts],
        }
        print(name, result.satisfied, flush=True)
    output = ROOT / "build/analysis/recovery-policy/results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(
            {"modelHash": model.hash, "runtimeRevision": REVISION, "cases": cases},
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(output)
    if any(not case["satisfied"] or case["diagnostics"] for case in cases.values()):
        raise RuntimeError("Native recovery-policy review has unresolved findings")


if __name__ == "__main__":
    main()
