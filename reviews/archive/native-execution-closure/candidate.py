"""Record native appendage verdicts for the retained and revised candidates.

This review receipt does not prescribe expected margins or turn the retained
candidate's failure into a passing test. The native production objective owns
every criterion. Source hashes identify both configurations independently.
"""

import hashlib
import json
from pathlib import Path

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, load_model


def main():
    """Execute both existing production assessments and save their native results."""
    model = load_model()
    report = dict(runtimeRevision=REVISION, modelHash=model.hash, candidates={})
    for name in ("ic01", "ic02"):
        source = ROOT / "models/configurations" / (name + ".sysml")
        design = "BlueDogConfiguration" + name.upper() + "::design"
        result = model.run_analysis("BlueDogAnalysisAppendages::" + name)
        report["candidates"][name] = dict(
            source=str(source.relative_to(ROOT)),
            sourceHash=hashlib.sha256(source.read_bytes()).hexdigest(),
            configurationId=model.eval(design + "::configurationId"),
            keelSpanM=model.eval(design + "::keel_span_m"),
            result=dict(
                satisfied=result.satisfied,
                outputs=result.outputs,
                verdicts=[verdict.explain() for verdict in result.verdicts],
                diagnostics=[str(value) for value in result.diagnostics],
            ),
        )
    output = Path("build/analysis/native-execution-closure/candidates.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(report, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2, default=str), flush=True)


if __name__ == "__main__":
    main()
