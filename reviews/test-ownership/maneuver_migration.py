"""Author maneuver component scenarios through the pinned native editor.

The model owns all scenario values, action composition and acceptance objectives.
This review driver creates new cohesive packages and refuses to overwrite them.
Reference constants preserve the former synthetic tests, not measured boat data.
"""

import json

from authoring import case, package

POLICY = "BlueDogAnalysisManeuverExecution"
TRACE = "BlueDogAnalysisManeuverSequence::Trace"
FIXTURE = "BlueDogRegressionManeuverFixtures::baseline"
COEFFICIENTS = (
    "maxTurnRateDegS",
    "authoritySpeedMps",
    "minimumSteerSpeedMps",
    "accelerationMps2",
    "decelerationMps2",
    "turnSpeedRetention",
    "tackSpeedRetention",
    "gybeSpeedRetention",
    "recoverySpeedRetention",
)
STEP = {
    "headingDeg": ("Real", "0"),
    "targetPresent": ("Boolean", "true"),
    "targetDeg": ("Real", "90"),
    "speedMps": ("Real", "1"),
    "targetSpeedMps": ("Real", "1"),
    "intervalS": ("Real", "1"),
    "rudderFraction": ("Real", "1"),
    "kind": ("String", '"turn"'),
    **{
        field: ("Real", "BlueDogAnalysisManeuverDynamics::hypothesis." + field)
        for field in COEFFICIENTS
    },
}
SEQUENCE = {
    "initialHeadingDeg": "headingDeg",
    "initialSpeedMps": "speedMps",
    "steps": "steps",
    **{field: field for field in STEP if field not in ("headingDeg", "speedMps")},
}


def fixtures(editor, root):
    """Declare complete synthetic input records and external-boundary observations."""
    editor.add_member(root, "part", "baseline")
    for field, (kind, value) in {**STEP, "steps": ("Integer", "21")}.items():
        editor.add_member(
            root + "::baseline", "attribute", field, type=kind, value=value
        )


def action_case(editor, root, name, action, fields, overrides, checks):
    """Bind a production action and publish its native results for adapter checks."""
    owner = case(
        editor,
        root,
        name,
        "Synthetic maneuver " + name + "; no physical qualification.",
        checks,
    )
    editor.add_member(owner, "action", "actual", type=action)
    for field, fixture_field in fields.items():
        editor.add_member(
            owner + "::actual",
            "attribute",
            field,
            direction="in",
            redefines=action + "::" + field,
            value=overrides.get(field, FIXTURE + "." + fixture_field),
        )
    return owner


def classification(editor, root):
    """Cover wind-ray crossings, absent commands and numerical heading boundaries."""
    rows = (
        ("tackClockwise", "Classify", (45, True, 315, 0), "tack"),
        ("tackCounterclockwise", "Classify", (315, True, 45, 0), "tack"),
        ("gybe", "Classify", (135, True, 225, 0), "gybe"),
        ("ordinaryTurn", "Classify", (45, True, 90, 0), "turn"),
        ("noTarget", "Classify", (45, False, 0, 0), "turn"),
        ("startsOnWindRay", "Classify", (0, True, 45, 0), "turn"),
        ("endsOnWindRay", "Classify", (45, True, 0, 0), "tack"),
        ("wrapError", "HeadingError", (350, 10), -20),
        ("halfTurnConvention", "HeadingError", (180, 0), -180),
        ("negativeHeading", "NormalizeHeading", (-10,), 350),
        ("largeHeading", "NormalizeHeading", (1e20,), 280),
        ("completedTarget", "Turning", (90, True, 90), False),
        ("noTargetCompletion", "Turning", (90, False, 0), False),
        ("insideCompletionTolerance", "Turning", (90, True, 90.00000005), False),
        ("outsideCompletionTolerance", "Turning", (90, True, 90.0000002), True),
    )
    for name, calculation, values, expected in rows:
        invocation = (
            POLICY + "::" + calculation + "(" + ",".join(map(json.dumps, values)) + ")"
        )
        owner = case(
            editor,
            root,
            name,
            "Independent synthetic heading/classification reference.",
            [invocation + " == " + json.dumps(expected)],
        )
        editor.add_member(
            owner,
            "attribute",
            "adapterCalculation",
            type="String",
            value=json.dumps(calculation),
        )


def domains(editor, root):
    """Require explicit rejection before dynamics for finite but invalid inputs."""
    for name, values in (
        ("excessRetention", {"tackSpeedRetention": "1.1"}),
        ("negativeRetention", {"turnSpeedRetention": "-0.1"}),
        ("unorderedAuthority", {"authoritySpeedMps": "0.1"}),
        ("zeroYawLimit", {"maxTurnRateDegS": "0"}),
        ("zeroAcceleration", {"accelerationMps2": "0"}),
        ("zeroDeceleration", {"decelerationMps2": "0"}),
        ("negativeSteerSpeed", {"minimumSteerSpeedMps": "-0.1"}),
        ("negativeSpeed", {"speedMps": "-1"}),
        ("negativeTargetSpeed", {"targetSpeedMps": "-1"}),
        ("zeroInterval", {"intervalS": "0"}),
        ("negativeInterval", {"intervalS": "-1"}),
        ("negativeRudder", {"rudderFraction": "-0.1"}),
        ("excessRudder", {"rudderFraction": "1.1"}),
        ("unknownKind", {"kind": '"unsupported"'}),
    ):
        action_case(
            editor,
            root,
            name,
            POLICY + "::Step",
            {f: f for f in STEP},
            values,
            ["not actual.admitted"],
        )


def sequences(editor, root):
    """Execute repeated native steps; check independent speed, authority and completion references."""
    for kind, retention in (
        ("turn", ".8"),
        ("tack", ".35"),
        ("gybe", ".65"),
        ("recovery", ".7"),
    ):
        action_case(
            editor,
            root,
            kind + "Retention",
            TRACE,
            SEQUENCE,
            {"kind": json.dumps(kind), "targetDeg": "170", "intervalS": ".25"},
            [
                "actual.admitted",
                "actual.speedHistory#(1) >= .9625 and actual.speedHistory#(1) < 1",
                "Near(actual.speedHistory#(21)," + retention + ",.05,0)",
                "RealFunctions::abs(actual.deltaHistory#(21)) <= 1.5",
            ],
        )
    for name, values, checks in (
        (
            "lowWaterAuthority",
            {"initialSpeedMps": ".1", "targetSpeedMps": ".1", "steps": "10"},
            [
                "actual.headingHistory->ControlFunctions::forAll { in h : Real; h == 0 }",
                "actual.turnRateHistory->ControlFunctions::forAll { in r : Real; r == 0 }",
            ],
        ),
        (
            "stoppedHull",
            {
                "initialHeadingDeg": "45",
                "initialSpeedMps": "0",
                "targetSpeedMps": "0",
                "targetDeg": "180",
                "steps": "1",
            },
            ["actual.headingHistory#(1) == 45", "actual.meanSpeedHistory#(1) == 0"],
        ),
        (
            "failedRudder",
            {"rudderFraction": "0", "steps": "10"},
            ["actual.headingHistory->ControlFunctions::forAll { in h : Real; h == 0 }"],
        ),
        (
            "coarseCompletion",
            {"steps": "60", "intervalS": ".5"},
            [
                "Near(actual.headingHistory#(60),90,1e-9,0)",
                "actual.completionSeconds#(1) == 19.5",
            ],
        ),
        (
            "fineCompletion",
            {"steps": "120", "intervalS": ".25"},
            [
                "Near(actual.headingHistory#(120),90,1e-9,0)",
                "actual.completionSeconds#(1) == 19.5",
            ],
        ),
        (
            "unfinishedTurn",
            {"steps": "16"},
            [
                "actual.turningHistory#(16)",
                "SequenceFunctions::isEmpty(actual.completionSeconds)",
            ],
        ),
    ):
        action_case(
            editor, root, name, TRACE, SEQUENCE, values, ["actual.admitted", *checks]
        )


def scheduling(editor, root):
    """Compose native achieved motion with delivery and the later clock decision."""
    from command_migration import INPUTS

    owner = action_case(
        editor,
        root,
        "slowTurnStillOccupied",
        TRACE,
        SEQUENCE,
        {"steps": "16"},
        [
            "delivery.deliveryDue and delivery.deliveredTurn",
            "not delivery.replaceHeading",
            "delivery.maneuverEndSeconds == 17",
            "actual.initialNormalizedHeading == 0",
            "actual.headingHistory#(1) > 0 and actual.headingHistory#(1) <= 6",
            "late.busy and not late.selectionAllowed and not late.advanceCompletes",
            "actual.turningHistory#(16)",
            "SequenceFunctions::isEmpty(actual.completionSeconds)",
        ],
    )
    for name, overrides in (
        (
            "delivery",
            {
                "seconds": "2",
                "pendingPresent": "true",
                "pendingAppliedSeconds": "2",
                "pendingTurnRequested": "true",
                "dynamicEnabled": "true",
                "dynamicTurning": "true",
            },
        ),
        (
            "late",
            {
                "seconds": "18",
                "earliestEndSeconds": "delivery.maneuverEndSeconds",
                "dynamicEnabled": "true",
                "dynamicTurning": "actual.turningHistory#(16)",
                "tracePresent": "true",
                "traceStatus": '"active"',
            },
        ),
    ):
        action = "BlueDogCommandScheduling::Evaluate"
        editor.add_member(owner, "action", name, type=action)
        for field in INPUTS:
            editor.add_member(
                owner + "::" + name,
                "attribute",
                field,
                direction="in",
                redefines=action + "::" + field,
                value=overrides.get(
                    field, "BlueDogRegressionCommandFixtures::baseline." + field
                ),
            )
    editor.add_succession(owner, "delivery", "actual", name="deliveryBeforeMotion")
    editor.add_succession(owner, "actual", "late", name="motionBeforeObservation")


if __name__ == "__main__":
    package("maneuver-fixtures.sysml", "BlueDogRegressionManeuverFixtures", fixtures)
    package(
        "maneuver-classification.sysml",
        "BlueDogRegressionManeuverClassification",
        classification,
    )
    package("maneuver-domains.sysml", "BlueDogRegressionManeuverDomains", domains)
    package("maneuver-sequences.sysml", "BlueDogRegressionManeuverSequences", sequences)
    package(
        "maneuver-scheduling.sysml", "BlueDogRegressionManeuverScheduling", scheduling
    )
