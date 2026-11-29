"""Author short-course scenarios and objectives through the pinned native editor.

This one-time migration keeps numerical integration external. The model owns all
fixture values, disturbances and acceptance objectives; execution context only
identifies the complete prepared source snapshot used by the external adapter.
"""

import json
import argparse
from pathlib import Path

from authoring import package
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import model_files, load_model

OUTPUTS = {
    "recovery_outcome": ("String", "[*] ordered nonunique"),
    "cycle_capsized": ("Boolean", "[*] ordered nonunique"),
    "cycle_reserve_threatened": ("Boolean", "[*] ordered nonunique"),
    "cycle_gate_scoring_permitted": ("Boolean", "[*] ordered nonunique"),
    "cycle_mode": ("String", "[*] ordered nonunique"),
    "executedModelHash": ("String", None),
    "outcome": ("String", None),
    "cause": ("String", None),
    "elapsed_seconds": ("Real", None),
    "minimum_energy_wh": ("Real", None),
    "distance_m": ("Real", None),
    "physically_validated": ("Boolean", None),
    "outside_performance_coverage_seconds": ("Real", None),
    **{
        name: ("Real", "[*] ordered nonunique")
        for name in (
            "history_time_s",
            "history_x_m",
            "history_y_m",
            "history_energy_wh",
            "crossing_seconds",
            "cycle_seconds",
        )
    },
    **{
        name: ("String", "[*] ordered nonunique")
        for name in ("history_mode", "crossing_names", "event_kinds")
    },
    **{
        name: ("Boolean", "[*] ordered nonunique")
        for name in (
            "history_communications_available",
            "cycle_abort_latched",
            "cycle_sailing_permitted",
            "cycle_qualification_lost",
        )
    },
    "crossing_directions": ("Integer", "[*] ordered nonunique"),
}


def contracts():
    """Extend native discovery with a transport-context marker, defaulting false."""
    source = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())

    def edit(editor):
        editor.add_member(
            "BlueDogRegression::Case",
            "attribute",
            "requiresExecutionContext",
            type="ScalarValues::Boolean",
            value="false",
            default=True,
        )
        editor.delete("BlueDogRegression::Cases")
        columns = [
            ("Expected evaluated", "expectedEvaluated"),
            ("Expected holds", "expectedHolds"),
            ("Expected error", "expectedError"),
            ("Purpose", "purpose"),
            ("Execution context", "requiresExecutionContext"),
        ]
        expression = (
            "DocumentQueries::Project(source = DocumentQueries::WhereMetadata(source = DocumentQueries::Descendants(source = DocumentQueries::Named(qualifiedName = packageNames)), 'metadata' = \"BlueDogRegression::Case\"), columns = ("
            + ",".join(
                f'DocumentQueries::Column(name = "{label}", path = "BlueDogRegression::Case::{field}")'
                for label, field in columns
            )
            + "))"
        )
        editor.add_member(
            "BlueDogRegression",
            "calc def",
            "Cases",
            specializes="DocumentQueries::Query",
            expression=expression,
        )
        editor.add_member(
            "BlueDogRegression::Cases",
            "attribute",
            "packageNames",
            type="ScalarValues::String",
            multiplicity="[1..*]",
            direction="in",
        )

    revised = edit_sources(source, edit, owner="BlueDogRegression")
    for (name, old), (_, new) in zip(source, revised, strict=False):
        if old != new:
            Path(name).write_text(new, encoding="utf-8")


def interface(editor, root):
    """Declare the native external performance and its typed scalar/sequence wire."""
    editor.add_member(
        root,
        "part",
        "specimen",
        doc="Synthetic mission specimen; no physical validation is asserted.",
    )
    tool = root + "::Simulate"
    editor.add_member(root, "action def", "Simulate")
    editor.add_metadata(
        tool,
        "AnalysisTooling::ToolExecution",
        {
            "toolName": '"BlueDogMissionSimulator"',
            "uri": '"bluedog://mission/short-course"',
        },
        name="execution",
    )
    for name, wire in (
        ("scenario", "scenario"),
        ("expectedModelHash", "expectedModelHash"),
        ("sourceSnapshot", "snapshot"),
    ):
        editor.add_member(tool, "attribute", name, type="String", direction="in")
        editor.add_metadata(
            tool + "::" + name,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(wire)},
        )
    for name, (kind, multiplicity) in OUTPUTS.items():
        editor.add_member(
            tool,
            "attribute",
            name,
            type=kind,
            multiplicity=multiplicity,
            direction="out",
        )
        editor.add_metadata(
            tool + "::" + name,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(name)},
        )

    owner = root + "::Run"
    editor.add_member(
        root,
        "analysis def",
        "Run",
        doc="Execute the declared scenario against the same prepared source snapshot. Model hashes are transport identity, not engineering inputs; stale or unsaved source snapshots must fail before integration.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    for name in ("executionModelHash", "executionSnapshot", "scenarioIdentity"):
        editor.add_member(owner, "attribute", name, type="String", direction="in")
    editor.add_member(owner, "action", "actual", type="Simulate")
    for name, value in (
        ("scenario", "scenarioIdentity"),
        ("expectedModelHash", "executionModelHash"),
        ("sourceSnapshot", "executionSnapshot"),
    ):
        editor.add_member(
            owner + "::actual",
            "attribute",
            name,
            redefines=name,
            value=value,
            direction="in",
        )
    for name, (kind, multiplicity) in OUTPUTS.items():
        editor.add_member(
            owner,
            "attribute",
            name,
            type=kind,
            multiplicity=multiplicity,
            direction="out",
            value="actual." + name,
        )
    editor.add_objective(owner, "sameSources")
    editor.add_requirement_constraint(
        owner + "::sameSources",
        "require",
        "actual.executedModelHash == executionModelHash",
    )

    owner = root + "::Inputs"
    editor.add_member(
        root,
        "analysis def",
        "Inputs",
        doc="Synthetic short-course fixture: geometry in metres, time in seconds and energy in watt-hours. Base arrays use the documented mission simulator order. Empty event arrays declare no disturbances.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    source = load_model().get(name="BlueDogRegressionMissionObservations::Inputs")
    for member in source.children():
        if member.metadata.get("direction") != "out":
            continue
        editor.add_member(
            owner,
            "attribute",
            member.name,
            type=member.type_facts.resolved_id,
            direction="out",
            multiplicity="[*] ordered nonunique"
            if "multiplicity" in member.metadata
            else None,
            value="BlueDogRegressionMissionObservations::Inputs." + member.name,
            default=True,
        )
    for name, kind, sequence, value in (
        ("routeXY", "Real", True, "(0,0,-1000,0)"),
        ("waterBoundsM", "Real", True, "(-1500,-500,500,500)"),
        ("geometryGateNames", "String", True, '("eastGate","westGate")'),
        ("gateSegmentsXY", "Real", True, "(0,100,0,-100,-1000,100,-1000,-100)"),
        ("eventSeconds", "Real", True, "()"),
        ("eventKinds", "String", True, "()"),
        ("eventDurationS", "Real", True, "()"),
        ("eventSafetyConfirmed", "Boolean", True, "()"),
        ("saveEvery", "Integer", False, "10"),
    ):
        editor.add_member(
            owner,
            "attribute",
            name,
            type=kind,
            direction="out",
            value=value,
            multiplicity="[*] ordered nonunique" if sequence else None,
            default=True,
        )


def scenarios(editor, root):
    """Move the former core simulator tests into independent native objectives."""
    for name, overrides, checks in (
        (
            "completion",
            {},
            [
                'outcome == "qualified_completion"',
                "crossing_directions == (-1,-1,1,1)",
                "minimum_energy_wh > 60",
                "not physically_validated",
            ],
        ),
        (
            "communicationsLoss",
            dict(
                eventSeconds="(0)",
                eventKinds='("communications_loss")',
                eventDurationS="(3600)",
                eventSafetyConfirmed="(false)",
            ),
            [
                'outcome == "qualified_completion"',
                "SequenceFunctions::includes(history_communications_available, false)",
            ],
        ),
        (
            "operatorIntervention",
            dict(
                eventSeconds="(0)",
                eventKinds='("operator_intervention")',
                eventDurationS="(0)",
                eventSafetyConfirmed="(false)",
            ),
            ['outcome == "disqualified"'],
        ),
        (
            "motorUse",
            dict(
                eventSeconds="(0)",
                eventKinds='("motor_use")',
                eventDurationS="(0)",
                eventSafetyConfirmed="(false)",
            ),
            ['outcome == "disqualified"'],
        ),
        (
            "horizon",
            dict(time="(10,0.01,30,80,2,1)"),
            ['outcome == "censored"', 'cause == "computational_horizon"'],
        ),
        (
            "noHarvest",
            dict(energy="(500,500,60,5,0.01,0,0.85,0.9)"),
            [
                'outcome == "qualified_completion"',
                "history_energy_wh#(SequenceFunctions::size(history_energy_wh)) < 500",
            ],
        ),
        (
            "reserveDepletion",
            dict(energy="(500,61,60,5,0.01,0,0.85,0.9)"),
            [
                'outcome == "disqualified"',
                'cause == "course_recovery_reserve_trigger"',
                "SequenceFunctions::includes(cycle_abort_latched, true)",
            ],
        ),
        (
            "terminalHistory",
            dict(energy="(500,60.01,60,5,0.01,0,0.85,0.9)"),
            [
                "history_time_s#(SequenceFunctions::size(history_time_s)) == elapsed_seconds",
                "history_energy_wh#(SequenceFunctions::size(history_energy_wh)) == minimum_energy_wh",
            ],
        ),
        (
            "windSensorLoss",
            dict(
                eventSeconds="(0)",
                eventKinds='("wind_sensor_loss")',
                eventDurationS="(14400)",
                eventSafetyConfirmed="(false)",
            ),
            [
                'outcome == "incomplete"',
                'cause == "no_safe_control_in_controller_search"',
                "distance_m > 100",
            ],
        ),
    ):
        scenario(editor, root, name, overrides, checks)


def scenario(editor, root, name, overrides, checks):
    """Queue one typed synthetic fixture and its native regression objectives."""
    fixture = name + "Inputs"
    editor.add_member(
        root, "analysis", fixture, type="BlueDogRegressionMissionTool::Inputs"
    )
    editor.add_member(
        root + "::" + fixture,
        "subject",
        "vessel",
        redefines="vessel",
        value="BlueDogRegressionMissionTool::specimen",
    )
    editor.add_metadata(
        root + "::" + fixture, "BlueDogRegression::IntendedUse", name="intendedUse"
    )
    for field, value in overrides.items():
        editor.add_member(
            root + "::" + fixture,
            "attribute",
            field,
            redefines="BlueDogRegressionMissionTool::Inputs::" + field,
            direction="out",
            value=value,
            multiplicity="[*]"
            if field
            not in (
                "saveEvery",
                "continueAfterAbort",
                "controlPeriodSeconds",
                "gateApproachM",
                "recoveryConfiguration",
                "observationConfiguration",
                "maneuverConfiguration",
                "commandLatencySeconds",
            )
            else None,
        )
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type="BlueDogRegressionMissionTool::Run")
    editor.add_member(
        owner,
        "subject",
        "vessel",
        redefines="vessel",
        value="BlueDogRegressionMissionTool::specimen",
    )
    editor.add_member(
        owner,
        "attribute",
        "scenarioIdentity",
        redefines="scenarioIdentity",
        direction="in",
        value=json.dumps(root + "::" + fixture),
    )
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Synthetic short-course "
                + name
                + ": model-owned scenario and objectives; external continuous integration."
            ),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    editor.add_objective(owner, "expected")
    for check in checks:
        editor.add_requirement_constraint(owner + "::expected", "require", check)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("contracts", "interface", "scenarios"))
    stage = parser.parse_args().stage
    if stage == "contracts":
        contracts()
    elif stage == "interface":
        paths = model_files()
        targets = [p for p in paths if p.name == "mission-tool.sysml"]
        if not targets:
            package("mission-tool.sysml", "BlueDogRegressionMissionTool", interface)
        else:
            sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in paths)

            def rebuild(editor):
                """Rebuild only the authored interface through native member operations."""
                root = "BlueDogRegressionMissionTool"
                editor.delete(root)
                editor.add_member("", "package", root)
                editor.add_import(root, "ScalarValues::*", visibility="private")
                interface(editor, root)

            revised = dict(
                edit_sources(sources, rebuild, owner="BlueDogRegressionMissionTool")
            )
            for name, old in sources:
                if revised[name] != old:
                    if Path(name) != targets[0]:
                        raise ValueError("Unexpected cross-file interface edit")
                    Path(name).write_text(revised[name], encoding="utf-8")
    else:
        package(
            "mission-execution-cases.sysml",
            "BlueDogRegressionMissionExecution",
            scenarios,
        )
