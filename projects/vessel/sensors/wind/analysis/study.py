"""Export native wind timing, prototype cost and hypothetical power studies.

Run from the repository root with ``python -m projects.vessel.sensors.wind.analysis.study``.
Writes study.json and ordered w1-bom.csv under build/analysis/ultrasonic-wind.
The JSON contains SI-valued outputs, complete source fingerprints and the pinned
runtime identity. CSV columns identify item, part, quantity, unit/line USD,
price basis and source. Native objectives check arithmetic and accounting;
they do not qualify a sensor or turn unquoted allowances into supplier quotes.
Raises on native parse, execution or objective failure. No hardware is accessed.
"""

import hashlib
import json
import csv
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
        "BlueDogAnalysisUltrasonicWind::Timing",
        "BlueDogAnalysisUltrasonicWind::Power",
        "BlueDogAnalysisUltrasonicWindW1::Timing",
        "BlueDogAnalysisUltrasonicWindW1::Cost",
        "BlueDogAnalysisUltrasonicWindW1::Power",
    ):
        result = model.run_analysis(qualified)
        if not result:
            raise RuntimeError(f"Native objectives did not hold: {qualified}: {result}")
        outputs[qualified] = numerical_value(
            scalar_outputs(model, qualified, result.outputs)
        )
    report = {
        "configurations": [
            "BlueDogConfigurationUltrasonicWind::study",
            "BlueDogConfigurationUltrasonicWindW1::candidate",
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
    target = ROOT / "build/analysis/ultrasonic-wind/study.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    cost = outputs["BlueDogAnalysisUltrasonicWindW1::Cost"]
    with target.with_name("w1-bom.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        writer = csv.writer(stream)
        writer.writerow(
            ["Item", "Part", "Qty", "Unit USD", "Line USD", "Basis", "Source"]
        )
        writer.writerows(
            zip(
                cost["labels"],
                cost["partNumbers"],
                cost["quantities"],
                cost["unitUsd"],
                cost["lineUsd"],
                cost["bases"],
                cost["sources"],
                strict=True,
            )
        )
    print(json.dumps(outputs, indent=2))
    print(target)


if __name__ == "__main__":
    main()
