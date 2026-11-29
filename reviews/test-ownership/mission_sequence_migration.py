"""Author model-owned expiry, inversion, righting and interacting reserve sequences."""

import json
from pathlib import Path

from authoring import package
from mission_fault_migration import disturbances
from mission_tool_migration import OUTPUTS, scenario
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import model_files


def extend_interface():
    """Expose additional raw simulator observations through native tool parameters."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())

    def extend(editor):
        for name in (
            "recovery_outcome",
            "cycle_capsized",
            "cycle_reserve_threatened",
            "cycle_gate_scoring_permitted",
            "cycle_mode",
        ):
            kind, multiplicity = OUTPUTS[name]
            owner = "BlueDogRegressionMissionTool::Simulate"
            editor.add_member(
                owner,
                "attribute",
                name,
                type=kind,
                multiplicity=multiplicity,
                direction="out",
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
                type=kind,
                multiplicity=multiplicity,
                direction="out",
                value="actual." + name,
            )

    rewritten = dict(
        edit_sources(sources, extend, owner="BlueDogRegressionMissionTool")
    )
    for name, old in sources:
        if rewritten[name] != old:
            if Path(name).name != "mission-tool.sysml":
                raise ValueError("Unexpected cross-file observation edit")
            Path(name).write_text(rewritten[name], encoding="utf-8")


def build(editor, root):
    """Keep temporal expectations independent of the simulator's integration code."""
    scenario(
        editor,
        root,
        "windLossExpiry",
        disturbances(
            [
                (0, "wind_sensor_loss", 25, False),
            ],
            saveEvery="1",
        ),
        [
            'outcome == "qualified_completion"',
            '(1..SequenceFunctions::size(history_time_s))->ControlFunctions::exists { in i : Integer; history_time_s#(i) <= 25 and history_mode#(i) == "degraded_drift" }',
            "not cycle_sailing_permitted#(1)",
            "(1..SequenceFunctions::size(cycle_seconds))->ControlFunctions::exists { in i : Integer; cycle_seconds#(i) == 25 and cycle_sailing_permitted#(i) }",
        ],
    )
    scenario(
        editor,
        root,
        "unassistedRighting",
        disturbances(
            [
                (0, "capsize", 0, True),
                (25, "unassisted_righting", 0, True),
            ],
            saveEvery="1",
        ),
        [
            'outcome == "qualified_completion"',
            "history_time_s->ControlFunctions::exists { in t : Real; t < 25 }",
            '(1..SequenceFunctions::size(history_time_s))->ControlFunctions::forAll { in i : Integer; history_time_s#(i) >= 25 or history_mode#(i) == "capsized_drift" }',
            "(1..SequenceFunctions::size(history_time_s))->ControlFunctions::exists { in i : Integer; history_time_s#(i) == 25 and Near(history_x_m#(i),70,1e-12,1e-6) }",
            "crossing_seconds->ControlFunctions::forAll { in t : Real; t > 25 }",
            'not SequenceFunctions::includes(event_kinds,"motor_use")',
            'not SequenceFunctions::includes(event_kinds,"safety_abort")',
            'recovery_outcome#(1) == "unassisted_righting_observed"',
            "not physically_validated",
        ],
    )
    scenario(
        editor,
        root,
        "unobservedRighting",
        disturbances(
            [
                (0, "capsize", 0, True),
            ],
            saveEvery="1",
            time="(10,0.1,30,80,2,1)",
        ),
        [
            'outcome == "censored"',
            "SequenceFunctions::size(crossing_seconds) == 0",
            'recovery_outcome#(1) == "awaiting_unassisted_righting"',
            '(1..(SequenceFunctions::size(history_mode)-1))->ControlFunctions::forAll { in i : Integer; history_mode#(i) == "capsized_drift" }',
        ],
    )
    scenario(
        editor,
        root,
        "safeCapsizeAndNavigationOutage",
        disturbances(
            [
                (0, "communications_loss", 40, False),
                (0, "capsize", 0, True),
                (5, "navigation_loss", 30, True),
                (25, "unassisted_righting", 0, True),
            ],
            saveEvery="1",
        ),
        [
            'outcome == "qualified_completion"',
            "SequenceFunctions::includes(cycle_capsized,true)",
            "(1..SequenceFunctions::size(cycle_seconds))->ControlFunctions::forAll { in i : Integer; not cycle_capsized#(i) or (not cycle_sailing_permitted#(i) and not cycle_gate_scoring_permitted#(i)) }",
            'SequenceFunctions::includes(cycle_mode,"navigation_degraded")',
            "not SequenceFunctions::includes(cycle_qualification_lost,true)",
            "crossing_seconds->ControlFunctions::forAll { in t : Real; t >= 35 }",
        ],
    )
    for continue_after in (False, True):
        scenario(
            editor,
            root,
            "inversionReserveContinues" if continue_after else "inversionReserveStops",
            disturbances(
                [(0, "communications_loss", 60, False), (0, "capsize", 0, True)],
                saveEvery="1",
                time="(10,0.01,30,80,2,1)",
                energy="(500,60.01,60,5,0.01,0,0.85,0.9)",
                continueAfterAbort=json.dumps(continue_after),
            ),
            [
                'outcome == "disqualified"',
                'cause == "course_recovery_reserve_trigger"',
                'SequenceFunctions::includes(event_kinds,"abort_alert_queued")',
                "SequenceFunctions::size(crossing_seconds) == 0",
                "SequenceFunctions::includes(cycle_reserve_threatened,true)",
            ],
        )


if __name__ == "__main__":
    extend_interface()
    package(
        "mission-observation-sequences.sysml",
        "BlueDogRegressionMissionSequences",
        build,
    )
