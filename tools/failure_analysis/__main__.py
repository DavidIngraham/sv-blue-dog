"""Verify the real review and publish portable tree evidence on stock v0.13.0."""

import argparse
import hashlib
import json
from pathlib import Path
from . import runtime
from .library import files
from tools.boat_analysis.model.runtime import ROOT, model_files, scalar_outputs
from tools.boat_analysis.model.install import binary_path, profile_pin


def main():
    """Check the real Blue Dog reviews and write rendered reports with provenance.

    Expected counts and false readiness verdicts are regression checks; successful
    execution does not resolve the recorded engineering findings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "build/failure-analysis-stock"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    paths = (*model_files(), ROOT / "tools/publishing/reference.sysml")
    model = runtime.load_model(paths)
    case = "FailureAnalysis::DesignFailureReview"
    reviews = {}
    for subject, counts in [
        ("BlueDog::Analyses::Safety::DFMEA::starter", (15, 13)),
        ("BlueDog::Analyses::Safety::AvoidanceFailures::functional", (17, 17)),
        ("BlueDog::Analyses::Safety::AvoidanceFailures::concepts", (15, 15)),
    ]:
        values = scalar_outputs(
            model, case, model.run_analysis(case, subject=subject).outputs
        )
        expected = dict(
            modeCount=counts[0],
            safetyCriticalCount=counts[1],
            unresolvedCriticalCount=counts[1],
            openActionCount=counts[0],
            reviewReady=False,
        )
        if values != expected:
            raise ValueError("Review result changed: " + subject + ": " + str(values))
        reviews[subject] = values
    drawings = {}
    for name, counts in [
        ("System", (6, 7, 2)),
        ("Primary", (5, 4, 5)),
        ("Scanner", (6, 5, 0)),
    ]:
        drawing = runtime.render_view(
            paths, "BlueDogFailureViews::" + name + "TreeView"
        )
        if (len(drawing.nodes), len(drawing.edges), len(drawing.notices)) != counts:
            raise ValueError("Tree result changed: " + name)
        drawings[name] = drawing.to_dict()
        text = runtime.native(
            "-render-document", "BlueDogFailureViews::" + name + "Tree", models=paths
        )
        (args.output / (name + ".md")).write_text(runtime.render_images(text, paths))
    reports = {}
    for filename, target in [
        ("DFMEA", "BlueDogReliabilityDocuments::DFMEA"),
        ("functional", "BlueDogAvoidanceDocuments::functional"),
        ("concepts", "BlueDogAvoidanceDocuments::concepts"),
    ]:
        text = runtime.native("-render-document", target, models=paths)
        (args.output / (filename + ".md")).write_text(text)
        reports[target] = hashlib.sha256(text.encode()).hexdigest()
    table = (args.output / "functional.md").read_text()
    fingerprint = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
    receipt = dict(
        schemaVersion=1,
        runtime=profile_pin(runtime.PROFILE),
        binarySha256=fingerprint(binary_path(profile=runtime.PROFILE)),
        binaryHashes={
            command: fingerprint(binary_path(command, runtime.PROFILE))
            for command in profile_pin(runtime.PROFILE)["commands"]
        },
        renderedFileHashes={
            name + ".md": fingerprint(args.output / (name + ".md"))
            for name in (
                "System",
                "Primary",
                "Scanner",
                "DFMEA",
                "functional",
                "concepts",
            )
        },
        sourceHashes={
            str(path.relative_to(ROOT)): fingerprint(path)
            for path in (*paths, *files())
        },
        companionHashes={
            str(path.relative_to(ROOT)): fingerprint(path)
            for path in sorted(Path(__file__).parent.glob("*"))
            if path.suffix in (".py", ".mjs")
        },
        modelHash=model.hash,
        reviews=reviews,
        drawings=drawings,
        reportHashes=reports,
        functionalReportSha256=hashlib.sha256(table.encode()).hexdigest(),
        interpretation="Software migration evidence; open review actions remain unaccepted.",
    )
    (args.output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(
        json.dumps(
            {
                "output": str(args.output),
                "reviews": reviews,
                "functionalReportSha256": receipt["functionalReportSha256"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
