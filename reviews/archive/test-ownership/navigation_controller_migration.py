"""Author native controller permission observations from the reviewed Python cases."""

from authoring import case, package
from navigation_migration import notation
from tools.boat_analysis.model.runtime import analysis_input_types, load_model


def main():
    """Preserve candidate permission and speed-only maneuver expectations."""
    model = load_model()
    candidate = "BlueDogBehavior::Navigation::Candidate"
    geometry = "BlueDogBehavior::Navigation::Geometry"
    schemas = {
        name: analysis_input_types(model, name) for name in (candidate, geometry)
    }
    baseline = dict(
        relevant=True,
        supported=True,
        candidateClear=True,
        heldClear=True,
        holdsCourseSpeed=True,
        substantialChange=False,
        missingTrackedDuty=False,
        continuationSupported=False,
    )
    cases = [
        ("standOnHolds", "holdCourseSpeed", {}, True),
        (
            "standOnCannotTurn",
            "holdCourseSpeed",
            dict(holdsCourseSpeed=False, substantialChange=True),
            False,
        ),
        (
            "mayActByTurn",
            "mayAct",
            dict(holdsCourseSpeed=False, substantialChange=True),
            True,
        ),
        ("shallActCannotHoldConflict", "shallAct", dict(heldClear=False), False),
        (
            "shallActByTurn",
            "shallAct",
            dict(heldClear=False, holdsCourseSpeed=False, substantialChange=True),
            True,
        ),
        ("unsupportedMayAct", "mayAct", dict(supported=False), False),
        (
            "lostDutyCannotMonitor",
            "monitor",
            dict(missingTrackedDuty=True, relevant=False),
            False,
        ),
        (
            "continueCommittedTurn",
            "keepClear",
            dict(heldClear=False, holdsCourseSpeed=False, continuationSupported=True),
            True,
        ),
        (
            "uncommittedTurn",
            "keepClear",
            dict(heldClear=False, holdsCourseSpeed=False, continuationSupported=False),
            False,
        ),
        (
            "conflictingCommittedTurn",
            "keepClear",
            dict(
                heldClear=False,
                holdsCourseSpeed=False,
                continuationSupported=True,
                candidateClear=False,
            ),
            False,
        ),
    ]

    def assessment(editor, owner, name, inputs):
        target = owner + "::observation"
        editor.add_member(owner, "analysis", "observation", type=name)
        editor.add_metadata(target, "BlueDogRegression::IntendedUse", name="intendedUse")
        editor.add_member(
            target,
            "subject",
            "encounter",
            redefines=[name + "::encounter"],
            value="BlueDogBehavior::Navigation::context",
        )
        assert set(inputs) == set(schemas[name])
        for member in model.get(name=name).children():
            direction = member.metadata.get("direction")
            if direction not in {"in", "out"} or member.name == "encounter":
                continue
            binding = (
                {"value": notation(inputs[member.name], schemas[name][member.name])}
                if direction == "in"
                else {}
            )
            editor.add_member(
                target,
                "attribute",
                member.name,
                direction=direction,
                redefines=[member.id],
                **binding,
            )

    def build(editor, root):
        for name, response, changes, allowed in cases:
            owner = case(
                editor,
                root,
                name,
                "Synthetic controller permission: " + name,
                [
                    "observation.allowed == " + str(allowed).lower(),
                    "not observation.completeComplianceEstablished",
                ],
            )
            assessment(
                editor, owner, candidate, dict(baseline, response=response, **changes)
            )
        owner = case(
            editor,
            root,
            "depowerIsNotHeadingChange",
            "A speed-only depower with unknown heading cannot establish substantial heading change or course/speed hold.",
            ["not observation.substantialChange", "not observation.holdsCourseSpeed"],
        )
        assessment(
            editor,
            owner,
            geometry,
            dict(
                rangeM=100.0,
                closingMps=1.0,
                protectedRadiusM=20.0,
                releaseMultiplier=2.0,
                heldConflict=True,
                headingKnown=False,
                trackAdequate=True,
                headingToleranceDeg=2.0,
                speedToleranceMps=0.05,
                substantialTurnDeg=15.0,
                headingChangeDeg=0.0,
                speedChangeMps=2.0,
            ),
        )

    package(
        "navigation/controller-cases.sysml",
        "BlueDogRegressionNavigationController",
        build,
    )


if __name__ == "__main__":
    main()
