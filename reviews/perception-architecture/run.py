"""Execute model-owned perception architecture, timing and optical studies.

This adapter performs no engineering arithmetic and carries no expected model
answers. Native objectives validate study inputs; they do not qualify hardware.
The receipt records complete source fingerprints and runtime/model identity.
Run from the repository root in the prepared pinned native environment.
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
    """Run six native study cases and save their outputs and objective verdicts."""
    model = load_model()
    results = {}
    for name in ("sc04", "sc05", "sc06", "Timing", "OpticsAndMotion", "Workload"):
        result = model.run_analysis("BlueDogAnalysisPerceptionArchitecture::" + name)
        if not result.satisfied or not result.outputs:
            raise RuntimeError(f"{name}: {result.diagnostics}; {result.verdicts}")
        results[name] = {
            "outputs": numerical_value(result.outputs),
            "verdicts": [verdict.explain() for verdict in result.verdicts],
        }
    receipt = {
        "createdUtc": datetime.now(timezone.utc).isoformat(),
        "runtimeRevision": REVISION,
        "modelHash": model.hash,
        "configuration": "SC-04/05/06 primary observation studies on IC-01 geometry",
        "sourceHashes": {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in source_files()
        },
        "results": results,
    }
    output = ROOT / "build/analysis/perception-architecture/results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
