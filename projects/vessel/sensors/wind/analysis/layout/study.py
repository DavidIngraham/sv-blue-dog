"""Export Rev E geometry and inherited Rev C inputs from one pinned snapshot."""

import hashlib
import json
from pathlib import Path
import subprocess

from tools.boat_analysis.model.install import RELEASE, REVISION, binary_path
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    model_snapshot,
    numerical_value,
    scalar_outputs,
)


def main():
    """Evaluate one immutable native snapshot and write its review projection."""
    model = load_model()
    outputs = {}
    for qualified in (
        "BlueDogAnalysisUltrasonicWindW1C::Timing",
        "BlueDogAnalysisUltrasonicWindW1C::Cost",
        "BlueDogAnalysisUltrasonicWindW1E::Screen",
    ):
        result = model.run_analysis(qualified)
        if not result:
            raise RuntimeError(f"Native objectives did not hold: {qualified}: {result}")
        outputs[qualified] = numerical_value(
            scalar_outputs(model, qualified, result.outputs)
        )
    report = {
        "configurations": [
            "BlueDogConfigurationUltrasonicWindW1C::candidate",
            "BlueDogConfigurationUltrasonicWindW1E::compact",
        ],
        "modelHash": model.hash,
        "runtimeRelease": RELEASE,
        "runtimeRevision": REVISION,
        "executableSha256": hashlib.sha256(
            binary_path("sysml-grpc").read_bytes()
        ).hexdigest(),
        "gitHead": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "sourceHashes": {
            Path(name).relative_to(ROOT).as_posix(): hashlib.sha256(
                text.encode("utf-8")
            ).hexdigest()
            for name, text in model_snapshot(model)
        },
        "driverSha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "interpretation": "Prototype planning estimates and source price observations; unquoted allowances and no hardware qualification or accepted installation evidence.",
        "outputs": outputs,
    }
    target = ROOT / "build/analysis/ultrasonic-wind-e/study.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(outputs["BlueDogAnalysisUltrasonicWindW1E::Screen"])


if __name__ == "__main__":
    main()
