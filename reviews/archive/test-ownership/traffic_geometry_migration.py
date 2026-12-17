"""Author continuous encounter fixtures and independent native objectives.

One-time migration of test_mission_execution's traffic scenarios. OpenSysML's
native editor owns all syntax and relationships. The Shapely geometry algorithm
remains external; this script does not implement or evaluate that algorithm.
"""

import json

from authoring import package
from recovery_execution_migration import checks, performance

TOOL = "BlueDogRegressionTrafficTool"


def interface(editor, root):
    """Declare the geometric tool and explicit SI scenario schema."""
    editor.add_member(root, "part", "specimen")
    owner = root + "::Encounter"
    editor.add_member(root, "action def", "Encounter")
    editor.add_metadata(
        owner,
        "AnalysisTooling::ToolExecution",
        {
            "toolName": '"BlueDogTrafficGeometry"',
            "uri": '"bluedog://traffic/encounter"',
        },
        name="execution",
    )
    for field, wire in (
        ("scenario", "scenario"),
        ("expectedModelHash", "expectedModelHash"),
        ("sourceSnapshot", "snapshot"),
    ):
        editor.add_member(owner, "attribute", field, type="String", direction="in")
        editor.add_metadata(
            owner + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(wire)},
        )
    for field, kind, sequence in (
        ("executedModelHash", "String", False),
        ("collision", "Boolean", True),
        ("safe", "Boolean", True),
        ("forecastPenalty", "Real", True),
    ):
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique" if sequence else None,
        )
        editor.add_metadata(
            owner + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(field)},
        )
    owner = root + "::Inputs"
    editor.add_member(
        root,
        "analysis def",
        "Inputs",
        doc="Synthetic continuous encounters. Coordinates, footprints and clearance are metres; speed is metres per second and times are seconds. Results are flattened by start time, then actor, then endpoint. Observations at different start times are independent scenarios of the same segment.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    for field, kind, sequence, value in (
        ("previousM", "Real", True, "(-50,0)"),
        ("endpointsXY", "Real", True, "(50,0)"),
        ("dimensionsM", "Real", True, "(2,0.8,3)"),
        ("startSeconds", "Real", True, "(0)"),
        ("intervalSeconds", "Real", False, "10"),
        ("forecastSeconds", "Real", False, "30"),
        ("trafficTrackSizes", "Integer", True, "(2)"),
        ("trafficTrackXY", "Real", True, "(0,-100,0,100)"),
        ("trafficNames", "String", True, '("ski boat")'),
        ("trafficStartS", "Real", True, "(0)"),
        ("trafficSpeedMps", "Real", True, "(20)"),
        ("trafficLengthM", "Real", True, "(6)"),
        ("trafficBeamM", "Real", True, "(2)"),
        ("trafficClearanceM", "Real", True, "(10)"),
        ("trafficStationaryS", "Real", True, "(0)"),
        ("trafficKinds", "String", True, '("craft")'),
        ("trafficAisEquipped", "Boolean", True, "(false)"),
    ):
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            value=value,
            default=True,
            multiplicity="[*] ordered nonunique" if sequence else None,
        )


def scenario(editor, root, name, overrides, objectives):
    """Bind one independent fixture and its original geometric expectations."""
    identity = root + "::" + name + "Inputs"
    editor.add_member(root, "analysis", name + "Inputs", type=TOOL + "::Inputs")
    editor.add_member(
        identity, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
    )
    editor.add_metadata(identity, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field, value in overrides.items():
        editor.add_member(
            identity,
            "attribute",
            field,
            direction="out",
            redefines=TOOL + "::Inputs::" + field,
            value=value,
            multiplicity=None
            if field in ("intervalSeconds", "forecastSeconds")
            else "[*]",
        )
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Synthetic continuous encounter: "
                + name
                + "; external geometry with native independent expectations."
            ),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field in ("executionModelHash", "executionSnapshot"):
        editor.add_member(owner, "attribute", field, type="String", direction="in")
    editor.add_objective(owner, "expected")
    performance(editor, owner, "actual", TOOL + "::Encounter", identity)
    checks(editor, owner, objectives)


def build(editor, root):
    """Preserve eight original pytest instances, including time-separated occupancy."""
    scenario(
        editor,
        root,
        "fastCrossing",
        {},
        ["actual.collision == (true)", "actual.safe == (false)"],
    )
    scenario(
        editor,
        root,
        "differentTimes",
        dict(
            trafficNames='("fishing boat")',
            trafficStartS="(100)",
            trafficSpeedMps="(2)",
        ),
        ["actual.collision == (false)"],
    )
    scenario(
        editor,
        root,
        "fullTowFootprint",
        dict(
            trafficNames='("tow")',
            trafficTrackXY="(-1000,0,1000,0)",
            trafficSpeedMps="(2)",
            trafficLengthM="(180)",
            trafficBeamM="(24)",
            trafficClearanceM="(30)",
            previousM="(-930,0)",
            endpointsXY="(-930,0)",
        ),
        ["actual.collision == (true)"],
    )
    for name, label, track, speed, start, end, vertices in (
        (
            "oncomingTow",
            "oncoming tow",
            "(-100,0,100,0)",
            "(10)",
            "(100,0)",
            "(-100,0)",
            "(2)",
        ),
        (
            "overtakingPowerboat",
            "overtaking powerboat",
            "(-100,0,200,0)",
            "(20)",
            "(0,0)",
            "(50,0)",
            "(2)",
        ),
        (
            "reversingSkiBoat",
            "reversing ski boat",
            "(0,-50,0,50,0,-50)",
            "(20)",
            "(-37.5,0)",
            "(62.5,0)",
            "(3)",
        ),
        (
            "crossingSailboat",
            "crossing sailboat",
            "(0,-50,0,50)",
            "(5)",
            "(-50,0)",
            "(50,0)",
            "(2)",
        ),
    ):
        scenario(
            editor,
            root,
            name,
            dict(
                trafficNames="(" + json.dumps(label) + ")",
                trafficTrackXY=track,
                trafficTrackSizes=vertices,
                trafficSpeedMps=speed,
                trafficLengthM="(8)",
                trafficBeamM="(3)",
                previousM=start,
                endpointsXY=end,
                intervalSeconds="20",
            ),
            ["actual.collision == (true)"],
        )
    scenario(
        editor,
        root,
        "stationaryDuration",
        dict(
            trafficNames='("anchored fishing craft")',
            trafficTrackXY="(0,0,1,0)",
            trafficSpeedMps="(0)",
            trafficStationaryS="(60)",
            startSeconds="(0,70)",
        ),
        ["actual.collision == (true,false)"],
    )


if __name__ == "__main__":
    package("traffic-tool.sysml", TOOL, interface)
    package("traffic-geometry-cases.sysml", "BlueDogRegressionTrafficGeometry", build)
