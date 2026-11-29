"""Author native recovery tool interfaces, comparisons and mission scenarios.

The model composes external route planning with numerical recovery/mission runs.
All configuration, disturbance schedules and independent objectives remain native.
"""

import json
from pathlib import Path

from authoring import package
from mission_fault_migration import disturbances
from mission_geometry_migration import SCENE_COLUMNS
from mission_tool_migration import scenario
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import load_model, model_files

CONFIG = "BlueDogRegressionRecoveryIntegration::Inputs"
TOOL = "BlueDogRegressionRecoveryTool"
PLAN_OUTPUTS = {
    "planExists": ("Boolean", False),
    "seconds": ("Real", True),
    "reserveWh": ("Real", True),
}
RUN_OUTPUTS = {
    "outcome": ("String", False),
    "seconds": ("Real", False),
    "energyWh": ("Real", False),
    "positionM": ("Real", True),
    "collision": ("Boolean", False),
    "clearanceViolated": ("Boolean", False),
}


def extend_mission_interface():
    """Add recovery observations and an explicit model-composed stored-energy input."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    outputs = [
        member.id
        for member in load_model()
        .get(name="BlueDogRegressionMissionTool::Simulate")
        .children()
        if member.metadata.get("direction") == "out"
    ]

    def extend(editor):
        editor.add_member(
            "BlueDogRegressionMissionTool::Inputs",
            "attribute",
            "recoveryConfiguration",
            type="String",
            direction="out",
            value='""',
            default=True,
        )
        for name, kind, value in (
            ("overrideStoredEnergy", "Boolean", "false"),
            ("storedEnergyWh", "Real", "0"),
        ):
            owner = "BlueDogRegressionMissionTool::Simulate"
            editor.add_member(
                owner,
                "attribute",
                name,
                type=kind,
                direction="in",
                value=value,
                default=True,
            )
            editor.add_metadata(
                owner + "::" + name,
                "AnalysisTooling::ToolVariable",
                {"name": json.dumps(name)},
            )
        name = "recovery_position_m"
        editor.add_member(
            "BlueDogRegressionMissionTool::Simulate",
            "attribute",
            name,
            type="Real",
            direction="out",
            multiplicity="[*] ordered nonunique",
        )
        editor.add_metadata(
            "BlueDogRegressionMissionTool::Simulate::" + name,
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

    def ordered_extension(editor):
        extend(editor)
        # Native parameter redefinition also follows declaration order. Keep all
        # inputs before outputs so later usages can bind the added energy inputs.
        for output in outputs:
            editor.move(output, "BlueDogRegressionMissionTool::Simulate")

    revised = dict(
        edit_sources(sources, ordered_extension, owner="BlueDogRegressionMissionTool")
    )
    for name, old in sources:
        if revised[name] != old:
            if Path(name).name != "mission-tool.sysml":
                raise ValueError("Unexpected mission interface edit")
            Path(name).write_text(revised[name], encoding="utf-8")


def interface(editor, root):
    """Declare native external planning/integration and reusable synthetic inputs."""
    editor.add_member(root, "part", "specimen")
    for action, tool_name, operation, outputs in (
        ("Plan", "BlueDogRecoveryPlan", "plan", PLAN_OUTPUTS),
        ("Integrate", "BlueDogRecoveryIntegration", "integrate", RUN_OUTPUTS),
    ):
        owner = root + "::" + action
        editor.add_member(root, "action def", action)
        editor.add_metadata(
            owner,
            "AnalysisTooling::ToolExecution",
            {
                "toolName": json.dumps(tool_name),
                "uri": json.dumps("bluedog://recovery/" + operation),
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
        for field, (kind, sequence) in {
            "executedModelHash": ("String", False),
            **outputs,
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
        doc="Synthetic recovery inputs in metres, seconds, metres per second and watt-hours. Current observations take effect at ordered change times. Traffic is physical truth, without an inferred detector.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    for field, kind, sequence, value in (
        ("recoveryConfiguration", "String", False, json.dumps(CONFIG)),
        ("positionM", "Real", True, "(0,0)"),
        ("currentChangeSeconds", "Real", True, "(0)"),
        ("currentVelocityXY", "Real", True, "(0,0)"),
        ("startSeconds", "Real", False, "0"),
        ("storedEnergyWh", "Real", False, "100"),
        ("capsized", "Boolean", False, "false"),
        ("stepSeconds", "Real", False, "10"),
        ("horizonSeconds", "Real", False, "86400"),
        ("dimensionsM", "Real", True, "(1.2,0.5,1)"),
        *(
            (name, kind, True, "()")
            for name, kind in SCENE_COLUMNS.items()
            if name.startswith("traffic")
        ),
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


def fixture(editor, root, name, overrides, *, mission=False):
    """Queue a native input specialization without introducing a regression verdict."""
    base = "BlueDogRegressionMissionTool::Inputs" if mission else TOOL + "::Inputs"
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type=base)
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    scalars = {
        "recoveryConfiguration",
        "startSeconds",
        "storedEnergyWh",
        "capsized",
        "stepSeconds",
        "horizonSeconds",
    }
    for field, value in overrides.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            redefines=base + "::" + field,
            direction="out",
            value=value,
            multiplicity=None if field in scalars else "[*]",
        )


def analysis(editor, root, name):
    """Queue one source-identified native comparison with an explicit subject."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Synthetic recovery "
                + name
                + "; external geometry and integration, native objectives."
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


def performance(editor, owner, name, kind, identity, **inputs):
    """Bind one native performance to the caller snapshot and named fixture."""
    editor.add_member(owner, "action", name, type=kind)
    for field, value in {
        "scenario": json.dumps(identity),
        "expectedModelHash": "executionModelHash",
        "sourceSnapshot": "executionSnapshot",
        **inputs,
    }.items():
        editor.add_member(
            owner + "::" + name,
            "attribute",
            field,
            redefines=kind + "::" + field,
            direction="in",
            value=value,
        )
    checks(editor, owner, [name + ".executedModelHash == executionModelHash"])


def checks(editor, owner, expressions):
    """Queue independent native requirement constraints on numerical observations."""
    for expression in expressions:
        editor.add_requirement_constraint(owner + "::expected", "require", expression)


def build(editor, root):
    """Preserve eleven original recovery comparisons and their scenario conditions."""
    # The absent inverted capability is a separate explicit configuration.
    owner = root + "::withoutInvertedCapability"
    editor.add_member(root, "analysis", "withoutInvertedCapability")
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field, kind, sequence, value in (
        ("waterBoundsM", "Real", True, CONFIG + ".waterBoundsM"),
        ("sitePositionM", "Real", True, CONFIG + ".sitePositionM"),
        ("capability", "Real", True, "(2,50,8,1.2,2)"),
        *(
            (name, "String", False, CONFIG + "." + name)
            for name in ("siteName", "accessReference", "approachReference")
        ),
    ):
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            value=value,
            multiplicity="[*] ordered nonunique" if sequence else None,
        )
    for name, overrides in (
        ("nearInputs", dict(positionM="(0,300)")),
        ("farInputs", {}),
        ("adverseInputs", dict(currentVelocityXY="(0,-1)")),
        ("unavailableInputs", dict(currentVelocityXY="(0,-3)")),
        ("invertedInputs", dict(capsized="true")),
        (
            "missingInvertedInputs",
            dict(capsized="true", recoveryConfiguration=json.dumps(owner)),
        ),
        (
            "dynamicReserveInputs",
            dict(positionM="(80,0)", currentVelocityXY="(-0.4,0)"),
        ),
        (
            "changingCurrentInputs",
            dict(currentChangeSeconds="(0,20)", currentVelocityXY="(0,0,0,-3)"),
        ),
        (
            "collisionInputs",
            dict(
                trafficTrackSizes="(2)",
                trafficTrackXY="(0,100,1,100)",
                trafficNames='("unseen anchored craft")',
                trafficStartS="(0)",
                trafficSpeedMps="(0)",
                trafficLengthM="(10)",
                trafficBeamM="(5)",
                trafficClearanceM="(0)",
                trafficStationaryS="(3600)",
                trafficKinds='("craft")',
                trafficAisEquipped="(false)",
            ),
        ),
    ):
        fixture(editor, root, name, overrides)
    owner = analysis(editor, root, "positionAndCurrentReserve")
    for name in ("near", "far", "adverse", "unavailable"):
        performance(editor, owner, name, TOOL + "::Plan", root + "::" + name + "Inputs")
    checks(
        editor,
        owner,
        [
            "near.reserveWh#(1) < far.reserveWh#(1)",
            "far.reserveWh#(1) < adverse.reserveWh#(1)",
            "near.planExists and far.planExists and adverse.planExists",
            "not unavailable.planExists",
            "SequenceFunctions::size(unavailable.reserveWh) == 0",
        ],
    )
    owner = analysis(editor, root, "invertedCapability")
    for name, source in (
        ("upright", "farInputs"),
        ("inverted", "invertedInputs"),
        ("missing", "missingInvertedInputs"),
    ):
        performance(editor, owner, name, TOOL + "::Plan", root + "::" + source)
    checks(
        editor,
        owner,
        [
            "Near(inverted.seconds#(1),2*upright.seconds#(1),1e-12,1e-6)",
            "inverted.reserveWh#(1) > upright.reserveWh#(1)",
            "not missing.planExists",
            "SequenceFunctions::size(missing.reserveWh) == 0",
        ],
    )
    for name, source, expressions in (
        (
            "currentExceedsAuthority",
            "changingCurrentInputs",
            [
                'actual.outcome == "recovery_current_exceeds_authority"',
                "actual.seconds == 20",
            ],
        ),
        (
            "undetectedCollision",
            "collisionInputs",
            ['actual.outcome == "recovery_collision"', "actual.collision"],
        ),
    ):
        owner = analysis(editor, root, name)
        performance(editor, owner, "actual", TOOL + "::Integrate", root + "::" + source)
        checks(editor, owner, expressions)
    recovery = dict(recoveryConfiguration=json.dumps(CONFIG))
    for name, events, overrides, expressions in (
        (
            "capsizeWithoutCommunications",
            [(0, "communications_loss", 3600, False), (0, "capsize", 0, False)],
            recovery,
            [
                'outcome == "disqualified"',
                'recovery_outcome#(1) == "recovery_approach_reached"',
                "Near(recovery_position_m#(1),0,1e-12,1e-6)",
                "Near(recovery_position_m#(2),400,1e-12,1e-6)",
                'SequenceFunctions::includes(event_kinds,"abort_alert_queued")',
                'SequenceFunctions::includes(event_kinds,"motor_use")',
                "not SequenceFunctions::includes(history_communications_available,true)",
            ],
        ),
        (
            "refugeHold",
            [(0, "refuge_entry", 0, False)],
            recovery,
            [
                'outcome == "disqualified"',
                'recovery_outcome#(1) == "awaiting_operator_retrieval_or_relocation"',
                'not SequenceFunctions::includes(event_kinds,"motor_use")',
            ],
        ),
        (
            "missingRecoveryModel",
            [(0, "capsize", 0, False)],
            {},
            [
                'outcome == "disqualified"',
                'recovery_outcome#(1) == "recovery_model_unavailable"',
            ],
        ),
        (
            "invalidForecastWithoutLink",
            [
                (0, "communications_loss", 3600, False),
                (0, "forecast_invalidated", 0, False),
            ],
            recovery,
            [
                'outcome == "disqualified"',
                'cause == "forecast_no_longer_applicable"',
                'recovery_outcome#(1) == "recovery_approach_reached"',
                'SequenceFunctions::includes(event_kinds,"abort_alert_queued")',
            ],
        ),
        (
            "manualWeatherUpdate",
            [(0, "manual_weather_update", 0, False)],
            recovery,
            ['outcome == "disqualified"', 'cause == "manual_weather_update"'],
        ),
    ):
        scenario(editor, root, name, disturbances(events, **overrides), expressions)
    fixture(editor, root, "weatherBaselineInputs", recovery, mission=True)
    fixture(
        editor,
        root,
        "weatherOutageInputs",
        disturbances([(0, "weather_service_loss", 3600, False)], **recovery),
        mission=True,
    )
    owner = analysis(editor, root, "weatherServiceOutage")
    for name, source in (
        ("baseline", "weatherBaselineInputs"),
        ("outage", "weatherOutageInputs"),
    ):
        performance(
            editor,
            owner,
            name,
            "BlueDogRegressionMissionTool::Simulate",
            root + "::" + source,
        )
    checks(
        editor,
        owner,
        [
            "baseline.outcome == outage.outcome",
            "baseline.cause == outage.cause",
            "baseline.elapsed_seconds == outage.elapsed_seconds",
        ],
    )
    fixture(
        editor,
        root,
        "dynamicMissionInputs",
        dict(**recovery, energy="(500,500,60,5,0.01,0,0.85,0.9)"),
        mission=True,
    )
    owner = analysis(editor, root, "dynamicReserve")
    performance(
        editor, owner, "reserve", TOOL + "::Plan", root + "::dynamicReserveInputs"
    )
    performance(
        editor,
        owner,
        "actual",
        "BlueDogRegressionMissionTool::Simulate",
        root + "::dynamicMissionInputs",
        overrideStoredEnergy="true",
        storedEnergyWh="reserve.reserveWh#(1) + 0.01",
    )
    checks(
        editor,
        owner,
        [
            'actual.outcome == "disqualified"',
            'actual.cause == "course_recovery_reserve_trigger"',
            'actual.recovery_outcome#(1) == "recovery_approach_reached"',
            "actual.minimum_energy_wh >= " + CONFIG + ".capability#(5)",
        ],
    )


if __name__ == "__main__":
    extend_mission_interface()
    package("recovery-tool.sysml", TOOL, interface)
    package(
        "recovery-execution-cases.sysml", "BlueDogRegressionRecoveryExecution", build
    )
