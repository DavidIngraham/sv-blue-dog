"""Author native maneuver histories, geometric scenarios and acceptance objectives.

The pinned editor owns source construction. Motion executes through production
Trace; only midpoint quadrature and continuous contact remain external. These
synthetic scenarios preserve software expectations, not physical qualification.
"""

import json

from authoring import package
from maneuver_migration import FIXTURE, SEQUENCE, STEP, TRACE
from recovery_execution_migration import checks, performance

TOOL = "BlueDogRegressionManeuverGeometryTool"
FIXTURES = "BlueDogRegressionManeuverGeometryFixtures"
OUTPUTS = {
    "positionX": "Real",
    "positionY": "Real",
    "waterVelocityX": "Real",
    "waterVelocityY": "Real",
    "headingHistory": "Real",
    "turnRateHistory": "Real",
    "turningHistory": "Boolean",
    "completionSeconds": "Real",
    "contactCollision": "Boolean",
}


def interface(editor, root):
    """Expose native Trace results to the single external geometry operation."""
    editor.add_member(root, "part", "specimen")
    action = root + "::Integrate"
    editor.add_member(root, "action def", "Integrate")
    editor.add_metadata(
        action,
        "AnalysisTooling::ToolExecution",
        {
            "toolName": '"BlueDogManeuverGeometry"',
            "uri": '"bluedog://maneuver/trajectory"',
        },
        name="execution",
    )
    for field, wire in (
        ("scenario", "scenario"),
        ("expectedModelHash", "expectedModelHash"),
        ("sourceSnapshot", "snapshot"),
    ):
        editor.add_member(action, "attribute", field, type="String", direction="in")
        editor.add_metadata(
            action + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(wire)},
        )
    for field, kind in {"executedModelHash": "String", **OUTPUTS}.items():
        editor.add_member(
            action,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity=None
            if field == "executedModelHash"
            else "[*] ordered nonunique",
        )
        editor.add_metadata(
            action + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(field)},
        )
    owner = root + "::Inputs"
    editor.add_member(
        root,
        "analysis def",
        "Inputs",
        doc="Execute the production maneuver sequence before midpoint position quadrature. Position indices are one-based and include the initial sample; segment indices identify consecutive positions. Coordinates and dimensions are metres, angles degrees and times seconds. Contact track coordinates are relative to the selected native trajectory position. All defaults are synthetic fixtures, not an accepted vessel configuration.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    for field, source in SEQUENCE.items():
        kind = "Integer" if field == "steps" else STEP[source][0]
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            default=True,
            value=FIXTURE + "." + source,
        )
    for field, kind, multiple, value in (
        ("motionScenario", "String", False, '""'),
        ("initialPositionM", "Real", True, "(0,0)"),
        ("currentMps", "Real", True, "(0,0)"),
        ("contactRequested", "Boolean", False, "false"),
        ("contactAnchorIndex", "Integer", False, "1"),
        ("contactSegmentIndex", "Integer", False, "1"),
        ("contactStartSeconds", "Real", False, "0"),
        ("actorRelativeTrackXY", "Real", True, "(0,0,1,0)"),
        ("ownDimensionsM", "Real", True, "(1.2,0.42,1)"),
        ("actorName", "String", False, '"late target"'),
        ("actorStartSeconds", "Real", False, "0"),
        ("actorSpeedMps", "Real", False, "0"),
        ("actorLengthM", "Real", False, "2"),
        ("actorBeamM", "Real", False, "2"),
        ("actorClearanceM", "Real", False, "0"),
        ("actorStationarySeconds", "Real", False, "30"),
    ):
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique" if multiple else None,
            value=value,
            default=True,
        )


def fixtures(editor, root):
    """Preserve the original synthetic currents, refinement and late-contact setup."""
    for name, overrides in (
        (
            "lowWater",
            dict(
                steps="10",
                initialSpeedMps="0.1",
                targetSpeedMps="0.1",
                currentMps="(1,0)",
            ),
        ),
        (
            "stopped",
            dict(
                steps="1",
                initialHeadingDeg="45",
                initialSpeedMps="0",
                targetDeg="180",
                targetSpeedMps="0",
                currentMps="(1,0)",
            ),
        ),
        ("coarse", dict(steps="60", intervalS="0.5")),
        ("fine", dict(steps="120", intervalS="0.25")),
        (
            "lateHazard",
            dict(
                steps="5",
                contactRequested="true",
                contactAnchorIndex="5",
                contactSegmentIndex="5",
                contactStartSeconds="4",
                actorStartSeconds="4",
            ),
        ),
    ):
        owner = root + "::" + name
        editor.add_member(root, "analysis", name, type=TOOL + "::Inputs")
        editor.add_member(
            owner, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
        )
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        for field, value in overrides.items():
            editor.add_member(
                owner,
                "attribute",
                field,
                direction="out",
                redefines=TOOL + "::Inputs::" + field,
                value=value,
                multiplicity="[*]" if field == "currentMps" else None,
            )
        editor.add_member(
            owner,
            "attribute",
            "motionScenario",
            direction="out",
            redefines=TOOL + "::Inputs::motionScenario",
            value=json.dumps(owner + "Motion"),
        )
        history(editor, root, name)


def history(editor, root, name):
    """Execute a directly owned native action and expose its unjudged histories."""
    owner = root + "::" + name + "Motion"
    editor.add_member(root, "analysis", name + "Motion")
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    editor.add_member(owner, "action", "motion", type=TRACE)
    for field in SEQUENCE:
        editor.add_member(
            owner + "::motion",
            "attribute",
            field,
            direction="in",
            redefines=TRACE + "::" + field,
            value=root + "::" + name + "." + field,
        )
    for field, kind, multiple in (
        ("initialNormalizedHeading", "Real", None),
        ("headingHistory", "Real", "[*] ordered nonunique"),
        ("meanSpeedHistory", "Real", "[*] ordered nonunique"),
        ("deltaHistory", "Real", "[*] ordered nonunique"),
        ("turnRateHistory", "Real", "[*] ordered nonunique"),
        ("turningHistory", "Boolean", "[*] ordered nonunique"),
        ("completionSeconds", "Real", "[0..1]"),
    ):
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity=multiple,
            value="motion." + field,
        )
    editor.add_objective(owner, "expected")
    checks(editor, owner, ["motion.admitted"])


def analysis(editor, root, name):
    """Declare a native case carrying the exact external execution context."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Synthetic maneuver geometry "
                + name
                + "; native motion and objectives, external quadrature/contact; no physical qualification."
            ),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field in ("executionModelHash", "executionSnapshot"):
        editor.add_member(owner, "attribute", field, type="String", direction="in")
    editor.add_objective(owner, "expected")
    return owner


def cases(editor, root):
    """Compose independent geometric objectives with production scheduling policy."""
    for name, fixture, objectives in (
        (
            "lowWaterAdvection",
            "lowWater",
            [
                "actual.headingHistory#(10) == 0",
                "actual.positionY#(11) == 0",
                "actual.positionX#(11) > 10",
                "actual.turnRateHistory->ControlFunctions::forAll { in rate : Real; rate == 0 }",
            ],
        ),
        (
            "stoppedAdvection",
            "stopped",
            [
                "actual.headingHistory == (45)",
                "actual.waterVelocityX == (0)",
                "actual.waterVelocityY == (0)",
                "actual.positionX == (0,1)",
                "actual.positionY == (0,0)",
            ],
        ),
    ):
        owner = analysis(editor, root, name)
        performance(
            editor, owner, "actual", TOOL + "::Integrate", FIXTURES + "::" + fixture
        )
        checks(editor, owner, objectives)
    owner = analysis(editor, root, "timeRefinement")
    for name in ("coarse", "fine"):
        performance(editor, owner, name, TOOL + "::Integrate", FIXTURES + "::" + name)
    checks(
        editor,
        owner,
        [
            "Near(coarse.headingHistory#(60),90,1e-12,1e-6)",
            "Near(fine.headingHistory#(120),90,1e-12,1e-6)",
            "SequenceFunctions::size(coarse.completionSeconds) == 1 and SequenceFunctions::size(fine.completionSeconds) == 1",
            "RealFunctions::abs(coarse.completionSeconds#(1)-fine.completionSeconds#(1)) <= 0.5",
            "RealFunctions::sqrt((coarse.positionX#(61)-fine.positionX#(121))**2 + (coarse.positionY#(61)-fine.positionY#(121))**2) < 0.3",
        ],
    )
    owner = analysis(editor, root, "lateHazard")
    performance(
        editor, owner, "actual", TOOL + "::Integrate", FIXTURES + "::lateHazard"
    )
    policy = "BlueDogCommandScheduling::Evaluate"
    editor.add_member(owner, "action", "selection", type=policy)
    overrides = dict(
        seconds="4",
        earliestEndSeconds="15",
        dynamicEnabled="true",
        dynamicTurning="actual.turningHistory#(4)",
        tracePresent="true",
        traceStatus='"active"',
        latencySeconds="0",
    )
    for field in (
        "seconds",
        "earliestEndSeconds",
        "pendingPresent",
        "pendingAppliedSeconds",
        "pendingTurnRequested",
        "dynamicEnabled",
        "dynamicTurning",
        "tracePresent",
        "traceStatus",
        "traceCompletionKnown",
        "traceCompletionSeconds",
        "latencySeconds",
        "maneuverSeconds",
    ):
        editor.add_member(
            owner + "::selection",
            "attribute",
            field,
            direction="in",
            redefines=policy + "::" + field,
            value=overrides.get(
                field, "BlueDogRegressionCommandFixtures::baseline." + field
            ),
        )
    editor.add_succession(owner, "actual", "selection", name="motionBeforeSelection")
    checks(
        editor,
        owner,
        [
            "actual.contactCollision == (true)",
            "selection.busy and not selection.selectionAllowed",
            "actual.turningHistory#(4) and actual.turningHistory#(5)",
            "SequenceFunctions::isEmpty(actual.completionSeconds)",
        ],
    )


if __name__ == "__main__":
    package("maneuver-geometry-tool.sysml", TOOL, interface)
    package("maneuver-geometry-fixtures.sysml", FIXTURES, fixtures)
    package("maneuver-geometry-cases.sysml", "BlueDogRegressionManeuverGeometry", cases)
