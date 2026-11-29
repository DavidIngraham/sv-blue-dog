"""External-tool protocol and source identity; engineering objectives live in SysML."""

import io
import json

import pytest

from tools.boat_analysis.model.external_tools import (
    execution_arguments,
    verified_snapshot,
)

pytestmark = pytest.mark.integration


def test_scenario_boundary_preserves_native_shapes_and_rejections():
    """Native analysis execution owns kind checks and scalar/collection semantics."""
    from opensysml.errors import WrongKindError
    from tools.boat_analysis.mission.native_tool import scenario_values
    from tools.boat_analysis.model.runtime import parse_model

    model = parse_model(
        (
            (
                "scenario-boundary.sysml",
                """
        package ScenarioBoundary {
            private import ScalarValues::*;
            part wrongKind;
            analysis inputValues {
                    out attribute scalar : Real = 2;
                    out attribute fixedOne : Real[1] = 2;
                    out attribute singleton : Real[*] ordered nonunique = (2);
                    out attribute absent : Real[*] ordered nonunique = ();
                    out attribute flag : Boolean = false;
            }
        }
        """,
            ),
        ),
        strict=True,
    )
    assert scenario_values(model, "ScenarioBoundary::inputValues") == {
        "scalar": 2,
        "fixedOne": 2,
        "singleton": [2],
        "absent": [],
        "flag": False,
    }
    with pytest.raises(WrongKindError):
        scenario_values(model, "ScenarioBoundary::wrongKind")
    with pytest.raises(ValueError, match="identity is required"):
        scenario_values(model, "")


@pytest.mark.parametrize(
    "field", ["windSpeedsMps", "velocityNodeCounts", "velocityXYMps"]
)
def test_candidate_performance_columns_cannot_truncate(native_model, field):
    """Malformed native columns may not drop wind samples or velocity-hull nodes."""
    from tools.boat_analysis.mission.native_tool import (
        scenario_values,
        performance_from_columns,
    )

    values = scenario_values(
        native_model, "BlueDogRegressionMissionEnergy::performance"
    )
    values[field].pop()
    with pytest.raises(ValueError, match="aligned winds and complete velocity hulls"):
        performance_from_columns(values)


def test_summary_columns_distinguish_absence_from_zero():
    """Optional observations preserve null versus a measured zero on the wire."""
    from tools.boat_analysis.mission.native_tool import summary_columns

    energy = dict(
        mainStoredWh=0,
        recoveryStoredWh=None,
        recoveryInitialWh=None,
        recoveryStandbyW=0,
    )
    original = dict(energy)
    result = summary_columns(energy, {})
    assert result == dict(
        energy_mainStoredWh=[0],
        energy_recoveryStoredWh=[],
        energy_recoveryInitialWh=[],
        energy_recoveryStandbyW=[0],
        navigation_filtered_candidates=[],
    )
    assert summary_columns(energy, {"filteredCandidates": 0})[
        "navigation_filtered_candidates"
    ] == [0]
    assert energy == original


@pytest.mark.parametrize("change", ["missing", "extra"])
def test_summary_schema_cannot_silently_omit_accounting(change):
    """Complete energy parity must reject removed or newly introduced fields."""
    from tools.boat_analysis.mission.native_tool import summary_columns

    energy = dict.fromkeys(
        ("mainStoredWh", "recoveryStoredWh", "recoveryInitialWh", "recoveryStandbyW")
    )
    if change == "missing":
        energy.pop("mainStoredWh")
    else:
        energy["newAccountingField"] = None
    with pytest.raises(ValueError, match="schema differs"):
        summary_columns(energy, {})


def test_timing_columns_preserve_sparse_actual_event_identity(native_model):
    """Planned timestamps cannot become achieved events or shift sparse record indices."""
    from tools.boat_analysis.mission.native_tool import timing_columns
    from tools.boat_analysis.model.runtime import numerical_value

    baseline = "BlueDogRegressionCommandFixtures::baseline."
    seconds = numerical_value(native_model.eval(baseline + "selectedSeconds"))
    reason = native_model.eval(baseline + "cancellationReason")
    columns = timing_columns(
        [
            {"maneuverCompleteSeconds": seconds},
            {"actualManeuverCompleteSeconds": seconds},
            {"interruptedSeconds": seconds, "reason": reason},
        ]
    )
    assert columns["command_completed_indices"] == [2]
    assert columns["command_completed_seconds"] == [seconds]
    assert columns["command_interrupted_indices"] == [3]
    assert columns["command_interrupted_seconds"] == [seconds]
    assert columns["command_interrupted_reasons"] == [reason]
    assert columns["command_record_indices"] == columns["command_status"] == []
    assert columns["maneuver_model"] == columns["maneuver_delta_deg"] == []


def test_scheduled_command_columns_preserve_record_identity(native_model):
    """Planned times remain separate from achieved events and retain source indices."""
    from tools.boat_analysis.mission.native_tool import timing_columns
    from tools.boat_analysis.model.runtime import numerical_value

    seconds = numerical_value(
        native_model.eval("BlueDogRegressionCommandFixtures::baseline.selectedSeconds")
    )
    record = dict(turn=True, appliedSeconds=seconds, maneuverCompleteSeconds=seconds)
    columns = timing_columns([{}, record])
    assert columns["command_scheduled_indices"] == [2]
    assert columns["command_scheduled_turn"] == [record["turn"]]
    assert columns["command_scheduled_applied_seconds"] == [record["appliedSeconds"]]
    assert columns["command_scheduled_complete_seconds"] == [
        record["maneuverCompleteSeconds"]
    ]
    assert columns["command_completed_seconds"] == []
    del record["appliedSeconds"]
    columns = timing_columns([{}, record])
    assert columns["command_scheduled_applied_seconds"] == []
    assert columns["command_scheduled_complete_seconds"] == []
    assert columns["command_incomplete_schedule_indices"] == [2]
    assert columns["command_incomplete_schedule_turn"] == [record["turn"]]


def test_backup_provider_is_fresh_and_separate(native_model):
    """Primary and backup sampling state cannot alias across roles or calls."""
    from tools.boat_analysis.mission.native_tool import configured_scene
    from tools.boat_analysis.model.runtime import model_snapshot, parse_model
    from tests.native_edits import set_values

    identity = "BlueDogRegressionIntegratedMission::powerLossInputs"
    backup = native_model.eval(identity + ".recoveryObservationConfiguration")
    model = parse_model(
        set_values(
            model_snapshot(native_model),
            {
                "BlueDogRegressionMissionTool::Inputs::observationConfiguration": json.dumps(
                    backup
                )
            },
        ),
        strict=True,
    )
    first, second = (configured_scene(model, identity) for _ in range(2))
    primary = first.keywords["observations"]
    reserve = first.keywords["recovery_observations"]
    assert primary is not reserve
    assert primary.envelope == reserve.envelope
    assert second.keywords["recovery_observations"] is not reserve
    assert second.keywords["observations"] is not primary


@pytest.mark.parametrize(
    "scenario,field,expression,message",
    [
        ("blockedTraffic", "trafficTrackSizes", "(3)", "complete tracks"),
        ("blockedTraffic", "trafficStartS", "()", "zip"),
        ("portRounding", "waterExclusionCircles", "(0,0)", "triples"),
    ],
)
def test_scene_boundary_rejects_misaligned_native_columns(
    native_model, scenario, field, expression, message
):
    """Malformed native arrays must fail before constructing a simulator scene."""
    from tests.native_edits import set_values
    from tools.boat_analysis.mission.native_tool import configured_scene
    from tools.boat_analysis.model.runtime import model_snapshot, parse_model

    identity = "BlueDogRegressionMissionGeometry::" + scenario + "Inputs"
    modified = parse_model(
        set_values(model_snapshot(native_model), {identity + "::" + field: expression}),
        strict=True,
    )
    with pytest.raises(ValueError, match=message):
        configured_scene(modified, identity)


def test_external_snapshot_identifies_the_calling_model(native_model):
    """The complete prepared snapshot must round-trip to the caller's native hash."""
    arguments = execution_arguments(native_model)
    assert (
        verified_snapshot(
            arguments["executionSnapshot"], arguments["executionModelHash"]
        ).hash
        == native_model.hash
    )


@pytest.mark.parametrize("change", ["hash", "revision", "source", "missing-source"])
def test_external_snapshot_rejects_different_execution_inputs(
    native_model, tmp_path, change
):
    """Identity, revision and complete-source mismatches must fail before integration."""
    from pathlib import Path

    arguments = execution_arguments(native_model)
    record = json.loads(
        Path(arguments["executionSnapshot"]).read_text(encoding="utf-8")
    )
    if change == "hash":
        record["modelHash"] = "different-native-model"
    elif change == "revision":
        record["runtimeRevision"] = "different-runtime"
    elif change == "source":
        record["sources"][0]["content"] += "\n// unsaved source mutation\n"
    else:
        record["sources"].pop()
    path = tmp_path / "snapshot.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(ValueError, match="snapshot"):
        verified_snapshot(path, arguments["executionModelHash"])


def test_external_snapshot_rejects_unsaved_native_mutation(native_model):
    """An in-memory case edit may not silently execute the older prepared disk model."""
    from tools.boat_analysis.model.runtime import model_snapshot, parse_model
    from tests.native_edits import set_values

    modified = parse_model(
        set_values(
            model_snapshot(native_model),
            {
                "BlueDogRegressionMissionExecution::completion::scenarioIdentity": '"BlueDogRegressionMissionExecution::horizonInputs"'
            },
        ),
        strict=True,
    )
    arguments = execution_arguments(modified)
    with pytest.raises(ValueError, match="prepared on-disk model snapshot"):
        verified_snapshot(
            arguments["executionSnapshot"], arguments["executionModelHash"]
        )


def test_native_performance_propagates_snapshot_failure(native_model):
    """A child-tool source mismatch must fail its native analysis, not yield a verdict."""
    from opensysml.errors import AnalysisRunError

    arguments = execution_arguments(native_model)
    arguments["executionModelHash"] = "different-native-model"
    with pytest.raises(AnalysisRunError, match="snapshot identity differs"):
        native_model.run_analysis(
            "BlueDogRegressionMissionExecution::completion", named_arguments=arguments
        )


def test_native_performance_requires_explicit_execution_context(native_model):
    """Missing provenance inputs may not be filled from ambient current defaults."""
    from opensysml.errors import AnalysisRunError

    with pytest.raises(AnalysisRunError):
        native_model.run_analysis("BlueDogRegressionMissionExecution::completion")


def test_native_performances_bind_fresh_scenarios_when_interleaved(native_model):
    """Repeated calls separated by another scenario must return identical observations."""
    arguments = execution_arguments(native_model)
    first = native_model.run_analysis(
        "BlueDogRegressionMissionExecution::horizon", named_arguments=arguments
    )
    other = native_model.run_analysis(
        "BlueDogRegressionMissionExecution::terminalHistory", named_arguments=arguments
    )
    repeated = native_model.run_analysis(
        "BlueDogRegressionMissionExecution::horizon", named_arguments=arguments
    )
    assert first.satisfied and other.satisfied and repeated.satisfied
    assert first.outputs == repeated.outputs
    assert first.outputs != other.outputs


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {
            "toolName": "BlueDogMissionSimulator",
            "uri": "bluedog://mission/short-course",
            "inputs": {"scenario": {"value": "unknown"}},
        },
        {
            "toolName": "BlueDogMissionSimulator",
            "uri": "bluedog://mission/short-course",
            "inputs": {
                name: {"value": 7}
                for name in ("scenario", "snapshot", "expectedModelHash")
            },
        },
    ],
)
def test_external_protocol_never_manufactures_outputs_for_invalid_requests(
    payload, monkeypatch
):
    """Malformed or incomplete transport requests return explicit tool failure."""
    from tools.boat_analysis.mission.native_tool import main

    stdout = io.StringIO()
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(payload)))
    monkeypatch.setattr("sys.stdout", stdout)
    main()
    reply = json.loads(stdout.getvalue())
    assert set(reply) == {"error"}
    assert "ValueError" in reply["error"]
