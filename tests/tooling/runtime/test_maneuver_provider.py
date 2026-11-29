"""Instrument the external performance-provider boundary with model-owned scenarios.

SysML owns the synthetic provider response, achieved-heading expectation, requested
speed objective and scope check. Python only substitutes an observable provider,
runs the external integrator, and returns its raw observations to native analysis.
"""

import numpy as np
import pytest

from tools.boat_analysis.mission.engine import simulate
from tools.boat_analysis.mission.native_tool import configured_scene
from tools.boat_analysis.model.runtime import numerical_value

pytestmark = pytest.mark.integration


def test_native_maneuver_queries_external_provider(native_model, monkeypatch):
    """Submit measured adapter calls and trace fields to the native observation contract."""
    root = "BlueDogRegressionManeuverMissionFixtures"
    provider = {
        member.name: numerical_value(
            native_model.eval(root + "::provider." + member.name)
        )
        for member in native_model.get(name=root + "::provider").children()
    }
    actual_angles = []

    class Candidate:
        """Observable synthetic provider with its response declared in the model."""

        def __init__(self, configuration):
            """Accept the simulator's external configuration interface."""

        def speeds(self, wind, angles):
            """Record scalar achieved-angle queries; return the model's speed in m/s."""
            if np.ndim(angles) == 0:
                actual_angles.append(float(angles))
            return np.zeros_like(np.asarray(angles, dtype=float)) + provider["speedMps"]

        def covered(self, wind):
            """Return the native fixture's declared coverage observation."""
            return provider["covered"]

    monkeypatch.setattr("tools.boat_analysis.mission.candidate.Performance", Candidate)
    scene = configured_scene(native_model, root + "::providerInputs")
    scene.arguments[0]["performance"] = {"scope": provider["scope"]}
    result = simulate(*scene.arguments, **scene.keywords)
    steps = [
        step
        for record in result.timing_trace
        if "maneuverModel" in record
        for step in record["steps"]
    ]
    checked = native_model.run_analysis(
        "BlueDogRegressionManeuverProvider::observedProvider",
        named_arguments={
            "actualAngles": actual_angles,
            "targetSpeeds": [row["inputs"]["targetSpeedMps"] for row in steps],
            "modelScope": result.model_scope,
        },
    )
    assert checked.verdicts and all(v.evaluated for v in checked.verdicts)
    assert checked.satisfied
