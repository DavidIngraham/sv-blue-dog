"""Record transport and malformed-input boundaries for native surface scenarios."""

import io
import json
import sys

import pytest

from tools.boat_analysis.mission import surface_native_tool as provider
from tools.boat_analysis.mission.native_tool import scenario_values

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("scenario", ["steady", "smallWave"])
def test_surface_typed_records_preserve_array_transport(native_model, scenario):
    """Both adapter representations preserve the same model-owned observation."""
    identity = "BlueDogRegressionSurfaceNumericsFixtures::" + scenario
    array = provider.observe_surface(native_model, identity)
    typed = provider.observe_surface(native_model, identity, typed=True)
    assert typed == array


@pytest.mark.parametrize(
    "column", ["poseValues", "phaseRad", "waveNumberM", "encounterRadS"]
)
def test_prescribed_response_rejects_truncated_columns(native_model, column):
    """An incomplete response cannot silently lose a cycle sample."""
    values = scenario_values(
        native_model, "BlueDogRegressionSurfaceNumericsFixtures::quietResponse"
    )
    values[column] = values[column][:-1]
    with pytest.raises(ValueError, match="aligned complete"):
        provider.PrescribedResponse(values)


def test_prescribed_response_returns_fresh_pose_arrays(native_model):
    """Mutating one consumer's pose cannot corrupt subsequent integration calls."""
    values = scenario_values(
        native_model, "BlueDogRegressionSurfaceNumericsFixtures::quietResponse"
    )
    response = provider.PrescribedResponse(values)
    arguments = (None, values["periodS"], None, None, len(values["phaseRad"]))
    original = next(response.samples(*arguments))[0]
    expected = original.copy()
    original[:] = original + 1
    assert next(response.samples(*arguments))[0].tolist() == expected.tolist()


def test_surface_protocol_rejects_malformed_identity(monkeypatch):
    """A non-string scenario fails without returning numerical observations."""
    request = dict(
        toolName="BlueDogSurfaceNumerics",
        uri="bluedog://surface/numerics",
        inputs={
            name: {"value": "unused"}
            for name in ("scenario", "snapshot", "expectedModelHash")
        },
    )
    request["inputs"]["scenario"] = {"value": None}
    output = io.StringIO()
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(request)))
    monkeypatch.setattr(sys, "stdout", output)
    provider.main()
    reply = json.loads(output.getvalue())
    assert set(reply) == {"error"}
    assert "unitless strings" in reply["error"]
