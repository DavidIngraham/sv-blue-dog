"""Recovery JSON transport; engineering scenarios and objectives live in SysML."""

import json
import pytest
from tools.boat_analysis.mission.engine import simulate


@pytest.mark.parametrize(
    "identity",
    [
        "BlueDogRegressionDriftConsequences::completedRecoveryInputs",
        "BlueDogRegressionIntegratedMission::powerLossInputs",
    ],
)
def test_completed_recovery_result_uses_standard_json(native_model, identity):
    """Preserve recovery and consequence payloads through strict JSON serialization."""
    from dataclasses import asdict
    from tools.boat_analysis.mission.native_tool import configured_scene

    scene = configured_scene(native_model, identity)
    record = asdict(simulate(*scene.arguments, **scene.keywords))
    decoded = json.loads(json.dumps(record, allow_nan=False))
    assert decoded["recovery_summary"] == record["recovery_summary"]
    assert decoded["consequence_summary"] == record["consequence_summary"]
    assert decoded["energy_summary"] == record["energy_summary"]
