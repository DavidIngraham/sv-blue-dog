"""Run the simulator trade and authored views through the pinned native CLI.

This review adapter uses only upstream parsing, queries, execution and rendering.
It works without a Python gRPC loopback connection. Native reports are retained
unchanged; the receipt adds source fingerprints and actual executable identity.
Run from the checkout root with ``python -m projects.simulation.architecture.check_study``.
Outputs under build/analysis are model-validation evidence, never acceptance of
the proposed simulation system or current vessel's physical performance.
"""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess

from markdown_it import MarkdownIt

from tools.boat_analysis.model.install import REVISION, binary_path
from tools.boat_analysis.model.runtime import ROOT, source_files
from tools.publishing.views import ViewBlock


OUTPUT = ROOT / "build/analysis/simulator-architecture"


def fingerprint(paths):
    """Hash exact source bytes by checkout-relative path, including dirty inputs."""
    return {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def run(arguments, sources, name):
    """Retain one native result; fail on CLI failure without changing its verdict."""
    result = subprocess.run(
        [str(binary_path()), *arguments, *[str(p.relative_to(ROOT)) for p in sources]],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
    )
    (OUTPUT / name).write_text(result.stdout, encoding="utf-8")
    (OUTPUT / (name + ".stderr")).write_text(result.stderr, encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"Native command failed ({result.returncode}); see {name}")
    return result.stdout


def main():
    """Discover native regression objectives, execute trade sensitivity and render."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    sources = list(source_files())
    article = ROOT / "docs/mission-simulation.md"
    study = ROOT / "docs/reference/simulator-technology.md"
    publication = ROOT / "tools/publishing/reference.sysml"
    tracked = [*sources, article, study, publication, Path(__file__).resolve()]
    before = fingerprint(tracked)
    version = subprocess.check_output(
        [str(binary_path()), "-version"], text=True, encoding="utf-8"
    )
    if REVISION not in version:
        raise RuntimeError("CLI differs from the pinned revision")
    receipt = dict(
        startedAt=datetime.now(timezone.utc).isoformat(),
        runtimeRevision=REVISION,
        executableIdentity=version,
        configuration="BlueDogConfigurationSimulationStudy::hatcherySlice",
        sources=before,
        status="running",
    )
    try:
        report = json.loads(run(["-strict", "-validate", "-json"], sources, "validation.json"))
        receipt["diagnostics"] = report.get("diagnostics") or []
        discovery = json.loads(
            run(
                ["-json", "-run-query", 'BlueDogRegression::Cases packageNames=("BlueDogRegressionSimulatorTrade")'],
                sources,
                "cases.json",
            )
        )
        rows = discovery["checks"][0]["table"]["rows"]
        if not rows:
            raise ValueError("Native regression discovery returned no cases")
        cases = [row["element"] for row in rows]
        reports = json.loads(
            run(
                ["-json", *[a for case in cases for a in ("-analysis", case)]],
                sources,
                "regression.json",
            )
        )
        receipt["regression"] = [
            dict(subject=c["subject"], status=c["status"])
            for c in reports["checks"]
        ]
        run(
            ["-json", "-analysis", "BlueDogRegressionSimulatorTrade::sensitivity",
             "-sweep", "perturbedCriterion=1..15", "-sweep", "weightMultiplier=0.5..2:1.5",
             "-sweep", "perceptionFraction=0..1:1"],
            sources,
            "criterion-sensitivity.json",
        )
        # Production assessment usages are selected by a native query, not by a
        # second maintained list of candidate identities.
        alternatives = json.loads(
            run(
                ["-json", "-run-inline-query", 'WhereType(source = Descendants(source = Named(qualifiedName = "BlueDogAnalysisSimulatorTrade")), type = "BlueDogAnalysisSimulatorTrade::Assessment")'],
                sources,
                "assessments.json",
            )
        )["checks"][0]["table"]["rows"]
        run(
            ["-json", *[a for row in alternatives for a in ("-analysis", row["element"])],
             "-sweep", "perceptionFraction=0..1:0.25"],
            sources,
            "objective-sensitivity.json",
        )
        run(
            ["-json", "-run-query", "BlueDogSimulationQueries::coverage",
             "-run-query", "BlueDogSimulationTradeQueries::Criteria",
             "-run-query", "BlueDogSimulationTradeQueries::Alternatives",
             "-run-query", "BlueDogSimulationTradeQueries::Experiments"],
            sources,
            "queries.json",
        )
        parser = MarkdownIt()
        blocks = [
            ViewBlock.parse(token.info, token.content)
            for path in (article, study)
            for token in parser.parse(path.read_text(encoding="utf-8"))
            if token.type == "fence" and token.info.startswith(("sysml-view ", "sysml-report "))
        ]
        views = OUTPUT / "authored-views.sysml"
        views.write_text("\n".join(b.source for b in blocks), encoding="utf-8")
        rendering_sources = [*sources, publication, views]
        for index, block in enumerate(blocks):
            if block.report:
                args = ["-render-document", block.target]
                name = f"{index:02d}-report.md"
            else:
                args = ["-render", block.target, "-render-form", "dot", "-render-direction", block.direction]
                name = f"{index:02d}-view.dot"
            run(args, rendering_sources, name)
        receipt["rendered"] = [b.target for b in blocks]
        if fingerprint(tracked) != before:
            raise RuntimeError("Source inputs changed during this review")
        receipt["status"] = "passed"
    except Exception as error:
        receipt.update(status="failed", error=str(error))
        raise
    finally:
        receipt["finishedAt"] = datetime.now(timezone.utc).isoformat()
        (OUTPUT / "receipt.json").write_text(
            json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
        )
        print(json.dumps({k: receipt[k] for k in ("status", "runtimeRevision")}))


if __name__ == "__main__":
    main()
