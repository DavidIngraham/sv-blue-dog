"""Native coverage and relationship audit; no second SysML parser or verdict engine."""

from tools.boat_analysis.model.runtime import parse_model, source_snapshots
from tools.failure_analysis.library import project_roots
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, connection, model_files


def native_audit(sources=None):
    """Audit requirement coverage and relationships from native semantic queries.

    sources may provide an isolated source snapshot; otherwise use project files.
    The returned report distinguishes defined objectives from executed evidence."""
    sources = (
        tuple(sources)
        if sources is not None
        else tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    )
    sources = source_snapshots(sources)
    model = parse_model(sources, strict=True)
    roots = sorted(
        {child.id for root in project_roots(model) for child in root.children()}
    )
    audit_file = ROOT / "models/vehicle/verification/structure-queries.sysml"
    audit = model
    classifications = {
        row.element.id: row.cells
        for row in audit.run_document_query("BlueDogAudit::CoverageClassification")
    }
    identifiers = {
        row.element.id: list(row.cells[0])
        for row in audit.run_document_query("BlueDogAudit::RequirementIDs")
    }
    coverage = []
    for row in audit.run_document_query("BlueDogAudit::Coverage"):
        types = [value.id for value in row.cells[1]]
        future, study = classifications[row.element.id]
        coverage.append(
            dict(
                requirement=row.element.id,
                definitions=types,
                ids=identifiers[row.element.id],
                applicability="future_only" if future == (True,) else "current_gorge",
                classification="study_objective" if study == (True,) else "requirement",
                verification=[value.id for value in row.cells[2]],
                satisfaction=[value.id for value in row.cells[3]],
                executedByAudit=False,
                evidenceAcceptanceAssessed=False,
            )
        )
    derivations = [
        asdict(row) for row in audit.run_document_query("BlueDogAudit::Derivations")
    ]
    dependencies = [
        asdict(row)
        for row in audit.run_document_query(
            "BlueDogAudit::Dependencies", {"roots": roots}
        )
    ]
    refinements = {
        row.element.id
        for row in audit.run_document_query(
            "BlueDogAudit::Refinements", {"roots": roots}
        )
    }
    for row in dependencies:
        row["relationshipKind"] = (
            "refinement" if row["element"]["id"] in refinements else "dependency"
        )
    errors = []
    for name, messages in (
        (
            "CoverageChecks",
            ("Untyped governing requirement", "Missing current verification objective"),
        ),
        (
            "DerivationChecks",
            (
                "Invalid derivation arity",
                "Non-requirement derivation end",
                "Self-derivation",
            ),
        ),
    ):
        for row in audit.run_document_query("BlueDogAudit::" + name):
            for message, cell in zip(messages, row.cells, strict=True):
                if cell != (True,):
                    errors.append(message + ": " + row.element.id)
    impacts = []
    for request in audit.run_document_query("BlueDogAudit::ImpactRequests"):
        element, relationship, direction, depth = (cell[0] for cell in request.cells)
        rows = audit.run_document_query(
            "BlueDogAudit::Impact",
            dict(
                element=element,
                relationship=relationship,
                direction=direction,
                depth=depth,
            ),
        )
        impacts.append(
            dict(
                element=element,
                relationship=relationship,
                direction=direction,
                depth=depth,
                results=[row.element.id for row in rows],
            )
        )
    current = [row for row in coverage if row["applicability"] == "current_gorge"]
    implementation = (
        audit_file,
        Path(__file__),
        Path(__file__).with_name("runtime.py"),
        Path(__file__).with_name("install.py"),
        ROOT / "uv.lock",
    )
    return dict(
        modelHash=model.hash,
        auditModelHash=audit.hash,
        toolRevision=REVISION,
        sourceRevision=subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        sourceTreeModified=bool(
            subprocess.check_output(
                ["git", "status", "--porcelain", "--untracked-files=normal"],
                cwd=ROOT,
                text=True,
            ).strip()
        ),
        sourceHashes={
            str(Path(path).relative_to(ROOT)): hashlib.sha256(text.encode()).hexdigest()
            for path, text in (
                *sources,
                *((str(path), path.read_text()) for path in implementation),
            )
            if Path(path).is_absolute() and Path(path).is_relative_to(ROOT)
        },
        diagnostics=[str(d) for d in model.diagnostics],
        summary=dict(
            requirements=len(coverage),
            current=len(current),
            future=len(coverage) - len(current),
            currentRequirements=sum(
                row["classification"] == "requirement" for row in current
            ),
            currentStudyObjectives=sum(
                row["classification"] == "study_objective" for row in current
            ),
            currentWithObjectives=sum(bool(row["verification"]) for row in current),
            derivations=len(derivations),
            refinements=len(refinements),
            dependencies=len(dependencies) - len(refinements),
        ),
        coverage=coverage,
        derivations=derivations,
        dependencies=dependencies,
        impactExamples=impacts,
        errors=errors,
        interpretation="Coverage identifies defined objectives, not executed procedures or accepted physical evidence. Future-only is applicability, not a verification verdict. Native pass/fail/inconclusive/error semantics are unchanged.",
    )


def archive_audit():
    """Check existing immutable-run schema and detect unregistered run JSON."""
    from tools.boat_analysis.evidence.records import verify_run_sources

    result = []
    for manifest_path in sorted((ROOT / "evidence/runs").glob("*/manifest.json")):
        manifest = json.loads(manifest_path.read_text())
        if not {"files", "sourceRevision"} <= manifest.keys():
            continue  # Aerodynamic archives use their existing separate validator.
        directory = manifest_path.parent
        registered = set(manifest["files"])
        unregistered = (
            {p.name for p in directory.glob("*.json")} - registered - {"manifest.json"}
        )
        if unregistered:
            raise ValueError(
                f"Orphaned run JSON in {directory.name}: {sorted(unregistered)}"
            )
        manifest_sources, inputs = manifest_integrity(manifest)
        result.append(
            dict(
                manifest=str(manifest_path.relative_to(ROOT)),
                sourceHashesChecked=verify_run_sources(directory),
                manifestSourceHashesChecked=manifest_sources,
                inputArtifactsChecked=inputs,
                records=len(registered),
            )
        )
    return result


def manifest_integrity(manifest):
    """Validate provenance recorded on the manifest instead of its run records."""
    from tools.boat_analysis.evidence.records import digest

    for path, expected in manifest.get("modelSources", {}).items():
        content = subprocess.check_output(
            ["git", "show", f"{manifest['sourceRevision']}:{path}"], cwd=ROOT
        )
        if hashlib.sha256(content.replace(b"\r\n", b"\n")).hexdigest() != expected:
            raise ValueError("Archived manifest source mismatch: " + path)
    for path, expected in manifest.get("inputArtifacts", {}).items():
        # Dependency fingerprints use the existing LF-normalized digest contract;
        # registered archived record bytes are checked raw by run_record instead.
        if digest(ROOT / path) != expected:
            raise ValueError("Archived input artifact mismatch: " + path)
    return len(manifest.get("modelSources", {})), len(
        manifest.get("inputArtifacts", {})
    )


def markdown(report):
    """Render an audit report as Markdown without upgrading its acceptance claims."""
    summary = report["summary"]
    lines = [
        "# Native OOSEM model audit",
        "",
        report["interpretation"],
        "",
        f"Model hash: `{report['modelHash']}`. OpenSysML: `{report['toolRevision']}`.",
        "",
        f"{summary['currentWithObjectives']} of {summary['current']} current statements have verification objectives ({summary['currentRequirements']} requirements and {summary['currentStudyObjectives']} provisional study objectives); {summary['future']} have explicit future applicability.",
        "",
        "## Verification coverage",
        "",
        "| ID | Requirement | Applicability | Classification | Defined verification objectives |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in report["coverage"]:
        lines.append(
            "| "
            + " | ".join(
                (
                    ", ".join(row["ids"]),
                    row["requirement"],
                    row["applicability"],
                    row["classification"],
                    ", ".join(row["verification"]) or "None",
                )
            )
            + " |"
        )
    lines += ["", "## Native impact queries", ""]
    for row in report["impactExamples"]:
        lines.append(
            f"- `{row['element']}` — {row['relationship']} {row['direction']}, depth {row['depth']}: "
            + ", ".join(f"`{value}`" for value in row["results"])
        )
    lines += ["", "## Checks requiring action", ""] + (
        ["- " + value for value in report["errors"]]
        or ["No missing current objective or malformed governing derivation found."]
    )
    lines += [
        "",
        "The JSON companion contains every queried derivation and dependency, its native endpoints and declared rationale. Empty rationale remains visible for engineering review; this tool does not certify semantic validity from graph shape.",
        "",
    ]
    return "\n".join(lines)


def main():
    """Write JSON and Markdown audit reports and fail when audit errors remain."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/oosem-audit.json")
    parser.add_argument("--archives", action="store_true")
    args = parser.parse_args()
    report = native_audit()
    if args.archives:
        report["archives"] = archive_audit()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n")
    args.output.with_suffix(".md").write_text(markdown(report))
    print(json.dumps(report["summary"], indent=2))
    if report["errors"]:
        raise SystemExit("\n".join(report["errors"]))


if __name__ == "__main__":
    main()
