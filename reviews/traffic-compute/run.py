"""Execute the model-owned IC-01 traffic-compute trade and retain provenance.

Run from the repository root with the pinned native environment. This adapter
does no engineering arithmetic; it serializes native outputs and verdicts to
build/analysis/traffic-compute/results.json. Failed assertions, parse errors or
missing outputs fail the run. Results are conditional study evidence, not
hardware acceptance or a resized vessel.
"""

import hashlib
import json
from datetime import datetime, timezone

from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    numerical_value,
    source_files,
)


def main():
    """Run both native studies against one immutable model and write a receipt."""
    model = load_model()
    results = {}
    for name in ("Resources", "Workload"):
        result = model.run_analysis("BlueDogAnalysisTrafficCompute::" + name)
        if not result.satisfied or not result.outputs:
            raise RuntimeError(f"{name}: {result.diagnostics}; {result.verdicts}")
        results[name] = {
            "outputs": numerical_value(result.outputs),
            "verdicts": [verdict.explain() for verdict in result.verdicts],
        }
    output = ROOT / "build/analysis/traffic-compute/results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    receipt = {
        "createdUtc": datetime.now(timezone.utc).isoformat(),
        "runtimeRevision": REVISION,
        "modelHash": model.hash,
        "configuration": "IC-01 conditional traffic-compute study",
        "sourceHashes": {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in source_files()
        },
        "results": results,
    }
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
