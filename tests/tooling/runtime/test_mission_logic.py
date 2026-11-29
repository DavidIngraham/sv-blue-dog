"""Native behavior and simulator integration, including a model-policy perturbation."""

import json
import pytest
from tools.boat_analysis.mission.engine import simulate, Event
from tests.tooling.runtime.mission_fixture import fixture


def test_full_supervisory_trace_is_json_serializable():
    """The complete external trace must remain serializable, beyond projected columns."""
    from tools.boat_analysis.mission.native_tool import configured_scene
    from tools.boat_analysis.model.runtime import load_model

    scene = configured_scene(
        load_model(), "BlueDogRegressionMissionSequences::windLossExpiryInputs"
    )
    result = simulate(*scene.arguments, **scene.keywords)
    assert result.logic_trace
    json.dumps(result.logic_trace, allow_nan=False)


def test_unknown_event_fails_explicitly():
    with pytest.raises(ValueError, match="Unknown mission event"):
        simulate(*fixture(), events=[Event(0, "misspelled_event")])


def test_righting_without_capsize_is_invalid():
    """Omitting the model scenario's preceding capsize must surface a native rejection."""
    from tools.boat_analysis.mission.native_tool import configured_scene
    from tools.boat_analysis.model.runtime import load_model

    scene = configured_scene(
        load_model(), "BlueDogRegressionMissionSequences::unassistedRightingInputs"
    )
    scene.keywords["events"] = scene.keywords["events"][1:]
    with pytest.raises(ValueError, match="preceding capsize"):
        simulate(*scene.arguments, **scene.keywords)
