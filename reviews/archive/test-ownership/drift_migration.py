"""Author native post-abort drift and recovery-completion regression scenarios.

The stock native editor owns source construction. Current advection and contact
geometry remain external; the model owns initial energy, demand, time refinement,
traffic, termination expectations and mission continuation objectives.
"""

import json
from pathlib import Path

from authoring import package
from mission_geometry_migration import SCENE_COLUMNS
from mission_tool_migration import scenario
from recovery_execution_migration import analysis, checks, performance
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import model_files

TOOL = "BlueDogRegressionDriftTool"
OUTPUTS = {
    "termination": ("String", False),
    "seconds": ("Real", False),
    "energyWh": ("Real", False),
    "positionM": ("Real", True),
    "collision": ("Boolean", False),
    "clearanceViolated": ("Boolean", False),
    "energyExhausted": ("Boolean", False),
}
FIELDS = (
    ("waterBoundsM", "Real", True, "(-10,-10,10,10)"),
    ("positionM", "Real", True, "(0,0)"),
    ("currentChangeSeconds", "Real", True, "(0)"),
    ("currentVelocityXY", "Real", True, "(1,0)"),
    ("startSeconds", "Real", False, "0"),
    ("storedEnergyWh", "Real", False, "0.001"),
    ("stepSeconds", "Real", False, "1"),
    ("horizonSeconds", "Real", False, "30"),
    ("essentialW", "Real", False, "36"),
    ("dimensionsM", "Real", True, "(1.2,0.5,1)"),
    *(
        (name, kind, True, "()")
        for name, kind in SCENE_COLUMNS.items()
        if name.startswith("traffic")
    ),
)


def extend_mission():
    """Expose an optional raw consequence termination, preserving absent summaries."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())

    def extend(editor):
        field = "consequence_termination"
        owner = "BlueDogRegressionMissionTool::Simulate"
        editor.add_member(
            owner,
            "attribute",
            field,
            type="String",
            direction="out",
            multiplicity="[*] ordered nonunique",
        )
        editor.add_metadata(
            owner + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(field)},
        )
        editor.add_member(
            "BlueDogRegressionMissionTool::Run",
            "attribute",
            field,
            type="String",
            direction="out",
            multiplicity="[*] ordered nonunique",
            value="actual." + field,
        )

    revised = dict(edit_sources(sources, extend, owner="BlueDogRegressionMissionTool"))
    for name, old in sources:
        if revised[name] != old:
            if Path(name).name != "mission-tool.sysml":
                raise ValueError("Unexpected consequence interface edit")
            Path(name).write_text(revised[name], encoding="utf-8")


def interface(editor, root):
    """Declare raw drift observations and explicitly synthetic numerical inputs."""
    owner = root + "::Integrate"
    editor.add_member(root, "action def", "Integrate")
    editor.add_metadata(
        owner,
        "AnalysisTooling::ToolExecution",
        {"toolName": '"BlueDogDriftIntegration"', "uri": '"bluedog://recovery/drift"'},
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
    for field, (kind, sequence) in {
        "executedModelHash": ("String", False),
        **OUTPUTS,
    }.items():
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
        doc="Synthetic post-abort current advection, with no rescue or station-keeping credit. Positions/bounds/dimensions are metres, clocks seconds, current m/s, energy Wh and essential demand W. Traffic is consequence-assessment truth, not qualified sensor capability. Windage, capsize drift and shore-impact physics remain uncorrelated.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    for field, kind, sequence, value in FIELDS:
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            default=True,
            value=value,
            multiplicity="[*] ordered nonunique" if sequence else None,
        )


def drift_case(editor, root, name, overrides, objectives):
    """Pair a native fixture with independent objectives over external integration."""
    fixture = root + "::" + name + "Inputs"
    editor.add_member(root, "analysis", name + "Inputs", type=TOOL + "::Inputs")
    editor.add_member(
        fixture,
        "subject",
        "vessel",
        redefines="vessel",
        value="BlueDogRegressionRecoveryTool::specimen",
    )
    editor.add_metadata(fixture, "BlueDogRegression::IntendedUse", name="intendedUse")
    sequences = {name for name, _, sequence, _ in FIELDS if sequence}
    for field, value in overrides.items():
        editor.add_member(
            fixture,
            "attribute",
            field,
            redefines=TOOL + "::Inputs::" + field,
            direction="out",
            value=value,
            multiplicity="[*]" if field in sequences else None,
        )
    owner = analysis(editor, root, name)
    performance(editor, owner, "actual", TOOL + "::Integrate", fixture)
    checks(editor, owner, objectives)


def build(editor, root):
    """Preserve both drift step sizes, contact continuation and mission scenarios."""
    for name, step in (("depletedDriftCoarse", "1"), ("depletedDriftFine", "0.5")):
        drift_case(
            editor,
            root,
            name,
            dict(stepSeconds=step),
            [
                'actual.termination == "shore_contact"',
                "Near(actual.seconds,10,1e-12,1e-6)",
                "Near(actual.positionM#(1),10,1e-12,1e-6)",
                "Near(actual.positionM#(2),0,1e-12,1e-6)",
                "actual.energyWh == 0 and actual.energyExhausted",
            ],
        )
    drift_case(
        editor,
        root,
        "clearanceThenCollision",
        dict(
            waterBoundsM="(-20,-20,20,20)",
            storedEnergyWh="5",
            essentialW="0",
            stepSeconds="0.5",
            trafficTrackSizes="(2)",
            trafficTrackXY="(8,0,9,0)",
            trafficNames='("blocker")',
            trafficStartS="(0)",
            trafficSpeedMps="(0)",
            trafficLengthM="(2)",
            trafficBeamM="(2)",
            trafficClearanceM="(3)",
            trafficStationaryS="(100)",
            trafficKinds='("craft")',
            trafficAisEquipped="(false)",
        ),
        [
            'actual.termination == "drift_collision"',
            "actual.clearanceViolated",
            "actual.seconds > 0",
            "actual.energyWh == 5",
        ],
    )
    baseline = "BlueDogRegressionMissionObservations::Inputs.time"
    time = (
        "("
        + ",".join(
            "20/3600" if index == 2 else baseline + "#(" + str(index) + ")"
            for index in range(1, 7)
        )
        + ")"
    )
    events = dict(
        eventSeconds="(0)", eventDurationS="(0)", eventSafetyConfirmed="(false)"
    )
    scenario(
        editor,
        root,
        "commonCauseHorizon",
        dict(
            continueAfterAbort="true",
            time=time,
            eventKinds='("steering_loss")',
            **events,
        ),
        [
            "elapsed_seconds == 20",
            'consequence_termination == ("drift_censored")',
            'recovery_outcome == ("recovery_unavailable_common_cause")',
            'outcome != "qualified_completion"',
        ],
    )
    config = root + "::completedRecoveryConfiguration"
    editor.add_member(root, "analysis", "completedRecoveryConfiguration")
    editor.add_member(
        config, "subject", "vessel", value="BlueDogRegressionRecoveryTool::specimen"
    )
    editor.add_metadata(config, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field, kind, sequence, value in (
        (
            "waterBoundsM",
            "Real",
            True,
            "BlueDogRegressionMissionExecution::completionInputs.waterBoundsM",
        ),
        ("sitePositionM", "Real", True, "(80,30)"),
        ("capability", "Real", True, "(2,50,8,1.2,2)"),
        ("siteName", "String", False, '"test"'),
        ("accessReference", "String", False, '"synthetic"'),
        ("approachReference", "String", False, '"synthetic"'),
    ):
        editor.add_member(
            config,
            "attribute",
            field,
            type=kind,
            direction="out",
            value=value,
            multiplicity="[*] ordered nonunique" if sequence else None,
        )
    scenario(
        editor,
        root,
        "completedRecovery",
        dict(
            continueAfterAbort="true",
            recoveryConfiguration=json.dumps(config),
            eventKinds='("sensing_loss")',
            **events,
        ),
        [
            'recovery_outcome == ("recovery_approach_reached")',
            'consequence_termination == ("recovery_approach_reached")',
        ],
    )


if __name__ == "__main__":
    extend_mission()
    package("drift-tool.sysml", TOOL, interface)
    package(
        "drift-consequence-cases.sysml", "BlueDogRegressionDriftConsequences", build
    )
