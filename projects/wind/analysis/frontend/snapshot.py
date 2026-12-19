"""Refresh the Rev B comparison inputs without replacing its archived study."""

from pathlib import Path
import hashlib
import json
from tools.boat_analysis.model.install import REVISION, binary_path
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    model_snapshot,
    numerical_value,
    scalar_outputs,
)

OUTPUT = Path("build/analysis/w1-frontend")
CAD = Path("projects/wind/cad/W1B")
CONFIG = "BlueDogConfigurationUltrasonicWindW1B::candidate"


def sha(p):
    """Return the exact byte digest for a local artifact."""
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    """Evaluate all three native analyses on a single fresh, pinned snapshot."""
    model = load_model()
    audit = json.loads((CAD / "Checks.json").read_text())
    assert audit["configuration"] == CONFIG and audit["runtime"] == REVISION
    results = {}
    for name in ("Timing", "Cost", "Power"):
        q = "BlueDogAnalysisUltrasonicWindW1B::" + name
        result = model.run_analysis(q)
        if not result:
            raise RuntimeError(q)
        results[name] = numerical_value(scalar_outputs(model, q, result.outputs))
    original = json.loads(
        Path("build/analysis/ultrasonic-wind-b/study.json").read_text()
    )
    assert all(
        original["outputs"]["BlueDogAnalysisUltrasonicWindW1B::" + k] == v
        for k, v in results.items()
    )
    manifest = dict(
        configuration=CONFIG,
        modelHash=model.hash,
        revision=REVISION,
        driver=sha(__file__),
        runtime=sha(binary_path("sysml-grpc")),
        sources={
            Path(n).relative_to(ROOT).as_posix(): hashlib.sha256(t.encode()).hexdigest()
            for n, t in model_snapshot(model)
        },
        outputs=results,
    )
    OUTPUT.mkdir(parents=True, exist_ok=True)
    (OUTPUT / "inputs.json").write_text(json.dumps(manifest, indent=2))
    print(model.hash, REVISION)


if __name__ == "__main__":
    main()
