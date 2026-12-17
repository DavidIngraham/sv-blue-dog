"""Author mission scene, event-boundary and integration sensitivity objectives.

The native editor owns all SysML construction. External Python supplies continuous
motion and geometric observations, while native objectives compare those results.
"""

import json
from pathlib import Path

from authoring import package
from mission_fault_migration import disturbances
from mission_tool_migration import scenario
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import model_files


SCENE_COLUMNS = {
    "waterExclusionCircles": "Real",
    "trafficTrackSizes": "Integer",
    "trafficTrackXY": "Real",
    "trafficNames": "String",
    "trafficStartS": "Real",
    "trafficSpeedMps": "Real",
    "trafficLengthM": "Real",
    "trafficBeamM": "Real",
    "trafficClearanceM": "Real",
    "trafficStationaryS": "Real",
    "trafficKinds": "String",
    "trafficAisEquipped": "Boolean",
}


def extend_interface():
    """Expose model-owned scene inputs and raw exclusion-distance observations."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())

    def extend(editor):
        for name, kind in SCENE_COLUMNS.items():
            editor.add_member(
                "BlueDogRegressionMissionTool::Inputs",
                "attribute",
                name,
                type=kind,
                direction="out",
                multiplicity="[*] ordered nonunique",
                value="()",
                default=True,
            )
        name = "exclusion_track_distances_m"
        owner = "BlueDogRegressionMissionTool::Simulate"
        editor.add_member(
            owner,
            "attribute",
            name,
            type="Real",
            direction="out",
            multiplicity="[*] ordered nonunique",
        )
        editor.add_metadata(
            owner + "::" + name,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(name)},
        )
        editor.add_member(
            "BlueDogRegressionMissionTool::Run",
            "attribute",
            name,
            type="Real",
            direction="out",
            multiplicity="[*] ordered nonunique",
            value="actual." + name,
        )

    rewritten = dict(
        edit_sources(sources, extend, owner="BlueDogRegressionMissionTool")
    )
    for name, old in sources:
        if rewritten[name] != old:
            if Path(name).name != "mission-tool.sysml":
                raise ValueError("Unexpected cross-file scene edit")
            Path(name).write_text(rewritten[name], encoding="utf-8")


def build(editor, root):
    """Preserve the original scene values and independent acceptance objectives."""
    scenario(
        editor,
        root,
        "interventionBetweenSteps",
        disturbances([(7, "operator_intervention", 0, False)]),
        ['outcome == "disqualified"', "elapsed_seconds == 7"],
    )
    scenario(
        editor,
        root,
        "instantManeuverCharge",
        dict(energy="(500,60.001,60,0,0.01,0,0.85,0.9)", saveEvery="1"),
        [
            'cause == "course_recovery_reserve_trigger"',
            "history_time_s#(SequenceFunctions::size(history_time_s)) == elapsed_seconds",
            "history_energy_wh#(SequenceFunctions::size(history_energy_wh)) == minimum_energy_wh",
            "minimum_energy_wh < 60",
        ],
    )
    scenario(
        editor,
        root,
        "blockedTraffic",
        dict(
            trafficTrackSizes="(2)",
            trafficTrackXY="(0,0,1,0)",
            trafficNames='("blocked channel")',
            trafficStartS="(0)",
            trafficSpeedMps="(0)",
            trafficLengthM="(4000)",
            trafficBeamM="(4000)",
            trafficClearanceM="(0)",
            trafficStationaryS="(14400)",
            trafficKinds='("craft")',
            trafficAisEquipped="(false)",
        ),
        [
            'outcome == "incomplete"',
            'cause == "no_safe_control_in_controller_search"',
            "elapsed_seconds == 0",
        ],
    )
    scenario(
        editor,
        root,
        "portRounding",
        dict(
            waterExclusionCircles="(-1000,0,80)",
            routeXY="(0,150,-1000,150)",
            geometryGateNames='("eastGate","westGate","turnGate","returnGate")',
            gateSegmentsXY="(0,250,0,50,-1000,80,-1000,220,-1080,0,-1220,0,-1000,-80,-1000,-220)",
            gateNames='("eastGate","westGate","turnGate","returnGate","eastGate")',
            gateDirections="(-1,1,1,1,1)",
        ),
        [
            'outcome == "qualified_completion"',
            "crossing_names == portRoundingInputs.gateNames",
            "exclusion_track_distances_m#(1) > 75",
        ],
    )

    # Three independent integrations share the same controller and all other inputs.
    for name, step in (("coarse", "10"), ("medium", "5"), ("fine", "2.5")):
        fixture = root + "::" + name + "Inputs"
        editor.add_member(
            root,
            "analysis",
            name + "Inputs",
            type="BlueDogRegressionMissionTool::Inputs",
        )
        editor.add_member(
            fixture,
            "subject",
            "vessel",
            redefines="vessel",
            value="BlueDogRegressionMissionTool::specimen",
        )
        editor.add_metadata(
            fixture, "BlueDogRegression::IntendedUse", name="intendedUse"
        )
        editor.add_member(
            fixture,
            "attribute",
            "time",
            direction="out",
            redefines="BlueDogRegressionMissionTool::Inputs::time",
            multiplicity="[*]",
            value=f"({step},4,30,80,2,1)",
        )
    owner = root + "::integrationRefinement"
    editor.add_member(root, "analysis", "integrationRefinement")
    editor.add_member(
        owner, "subject", "vessel", value="BlueDogRegressionMissionTool::specimen"
    )
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Fixed-controller numerical sensitivity across three integration steps; virtual model validation."
            ),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field in ("executionModelHash", "executionSnapshot"):
        editor.add_member(owner, "attribute", field, direction="in", type="String")
    for name in ("coarse", "medium", "fine"):
        editor.add_member(
            owner, "action", name, type="BlueDogRegressionMissionTool::Simulate"
        )
        for field, value in (
            ("scenario", json.dumps(root + "::" + name + "Inputs")),
            ("expectedModelHash", "executionModelHash"),
            ("sourceSnapshot", "executionSnapshot"),
        ):
            editor.add_member(
                owner + "::" + name,
                "attribute",
                field,
                direction="in",
                redefines=field,
                value=value,
            )
    editor.add_objective(owner, "expected")
    checks = []
    for name in ("coarse", "medium", "fine"):
        checks += [
            f'{name}.outcome == "qualified_completion"',
            f"{name}.executedModelHash == executionModelHash",
        ]
        for other in ("coarse", "medium", "fine"):
            if other != name:
                checks += [
                    f"{name}.elapsed_seconds - {other}.elapsed_seconds <= 10",
                    f"{name}.distance_m / {other}.distance_m < 1.01",
                ]
    for check in checks:
        editor.add_requirement_constraint(owner + "::expected", "require", check)


if __name__ == "__main__":
    extend_interface()
    package("mission-geometry-cases.sysml", "BlueDogRegressionMissionGeometry", build)
