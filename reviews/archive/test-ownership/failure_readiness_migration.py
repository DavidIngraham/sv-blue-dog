"""Author native objectives for the two isolated failure-readiness examples."""

import json

from authoring import package


def main():
    """Preserve open-action and accepted-without-evidence adverse observations."""

    def build(editor, root):
        for name, scope, accepted, open_actions in (
            ("unreviewedScope", False, False, 1),
            ("emptyEvidence", True, True, 0),
        ):
            review_name = name + "Review"
            review = root + "::" + review_name
            editor.add_member(root, "part", review_name, type="FailureAnalysis::Review")
            editor.add_member(
                review,
                "attribute",
                "scopeReviewed",
                redefines="FailureAnalysis::Review::scopeReviewed",
                value=str(scope).lower(),
            )
            editor.add_member(review, "part", "row", type="FailureAnalysis::ReviewRow")
            for field, value in {
                "safetyCritical": "true",
                "dispositionAccepted": str(accepted).lower(),
                "actionEvidenceAccepted": str(accepted).lower(),
                "evidenceReference": '""',
            }.items():
                editor.add_member(
                    review + "::row",
                    "attribute",
                    field,
                    redefines="FailureAnalysis::ReviewRow::" + field,
                    value=value,
                )
            editor.add_member(
                review,
                "part",
                "modes",
                redefines="FailureAnalysis::Review::modes",
                value="row",
            )
            owner = root + "::" + name
            editor.add_member(
                root, "analysis", name, type="FailureAnalysis::DesignFailureReview"
            )
            editor.add_member(
                owner,
                "subject",
                "review",
                redefines="FailureAnalysis::DesignFailureReview::review",
                value=review,
            )
            editor.add_metadata(
                owner,
                "BlueDogRegression::Case",
                {
                    "purpose": json.dumps(
                        "An open critical failure cannot become review-ready through acceptance flags without identified evidence."
                        if accepted
                        else "An unreviewed critical failure remains unresolved with an open action."
                    )
                },
                name="regression",
            )
            editor.add_metadata(
                owner, "BlueDogRegression::IntendedUse", name="intendedUse"
            )
            editor.add_objective(owner, "expected")
            for check in (
                "modeCount == 1",
                "safetyCriticalCount == 1",
                "unresolvedCriticalCount == 1",
                f"openActionCount == {open_actions}",
                "not reviewReady",
            ):
                editor.add_requirement_constraint(
                    owner + "::expected", "require", check
                )

    package("failure-readiness-cases.sysml", "BlueDogRegressionFailureReadiness", build)


if __name__ == "__main__":
    main()
