"""Move qualitative risk assessment expectations into native model cases."""

from authoring import case, package
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    model_files,
    source_snapshots,
)


def main():
    """Discover current risk subjects with the native metamodel before authoring."""
    model = load_model()
    subjects = [
        member.id
        for member in model.get(name="BlueDogAnalysisDevelopmentRisks").children()
        if member.kind == "partUsage"
    ]
    if not subjects:
        raise ValueError("No risk subjects discovered")

    def build(editor, root):
        for subject in subjects:
            risk = f"(({subject} meta BlueDogAnalysisDevelopmentRisks::Tracking)#(1))"
            checks = [
                f"SequenceFunctions::size({subject} meta BlueDogAnalysisDevelopmentRisks::Tracking) == 1",
                f'{risk}.riskKind == "technical"',
                f"(({subject} meta ModelingMetadata::StatusInfo)#(1)).status == ModelingMetadata::StatusKind::open",
                *[
                    f'{risk}.{field} != ""'
                    for field in (
                        "identifier",
                        "statement",
                        "assessmentBasis",
                        "reductionAction",
                        "evidenceReference",
                    )
                ],
                "("
                + " or ".join(
                    f'{risk}.likelihoodClass == "{value}"'
                    for value in (
                        "Remote",
                        "Unlikely",
                        "Possible",
                        "Likely",
                        "Demonstrated",
                    )
                )
                + ")",
                "("
                + " or ".join(
                    f'{risk}.consequenceClass == "{value}"'
                    for value in (
                        "Negligible",
                        "Minor",
                        "Moderate",
                        "Major",
                        "Critical",
                    )
                )
                + ")",
            ]
            case(
                editor,
                root,
                subject.rsplit("::", 1)[-1] + "Assessment",
                "The current qualitative development assessment identifies its basis and action without asserting accepted residual risk or a numerical accident probability.",
                checks,
            )
        case(
            editor,
            root,
            "demonstratedMissionLimitation",
            "The retained mission limitation is classified as demonstrated, distinct from the possibility of other redesign risks.",
            [
                '((BlueDogAnalysisDevelopmentRisks::mission meta BlueDogAnalysisDevelopmentRisks::Tracking)#(1)).likelihoodClass == "Demonstrated"'
            ],
        )

    path = ROOT / "models/vehicle/verification/regression/risk-assessment-cases.sysml"
    root = "BlueDogRegressionRiskAssessments"
    if path.exists():
        from tests.native_edits import edit_sources

        def repair(editor):
            for member in model.get(name=root).children():
                if member.kind == "analysisCaseUsage":
                    editor.delete(member.id)
            build(editor, root)

        sources = source_snapshots(
            tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
        )
        changed = edit_sources(sources, repair, owner=root)
        assert {
            name
            for (name, before), (_, after) in zip(sources, changed, strict=True)
            if before != after
        } == {str(path)}
        path.write_text(dict(changed)[str(path)], encoding="utf-8")
        print("Rebuilt native risk objectives", flush=True)
    else:
        package("risk-assessment-cases.sysml", root, build)


if __name__ == "__main__":
    main()
