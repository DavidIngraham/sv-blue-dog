"""Check column integrity and isolation at the observed-navigation tool boundary.

Native fixtures own geometry and acceptance. These tests corrupt transport shapes
or interleave sessions; they do not restate navigation rules or expected masks.
"""

from copy import deepcopy

import pytest

from tools.boat_analysis.mission.native_tool import scenario_values
from tools.boat_analysis.mission.navigation_native_tool import session_observations

pytestmark = pytest.mark.integration
FIXTURES = "BlueDogRegressionNavigationIntegrationFixtures::"


@pytest.fixture(scope="module")
def navigation_sessions(native_model):
    """Share native inputs read-only; mutation probes copy before editing."""
    return {
        name: scenario_values(native_model, FIXTURES + name)
        for name in (
            "trackLoss",
            "staleApproval",
            "driftArrival",
        )
    }


@pytest.mark.parametrize(
    "field",
    [
        "contactPresent",
        "factsPresent",
        "clearMemoryBefore",
        "selectAfter",
        "originalCandidate",
        "selectedCandidate",
        "observationSeconds",
        "contactObservationSeconds",
    ],
)
def test_session_rejects_truncated_events(navigation_sessions, field):
    """No missing observation may silently shorten a persistent session."""
    values = deepcopy(navigation_sessions["trackLoss"])
    values[field].pop()
    with pytest.raises(ValueError, match="aligned"):
        session_observations(values)


@pytest.mark.parametrize("field", ["positionXYM", "endpointOffsetsM", "actorTrackXYM"])
def test_session_rejects_incomplete_geometry(navigation_sessions, field):
    """Partial coordinate pairs must not reach the geometry library."""
    values = deepcopy(navigation_sessions["trackLoss"])
    values[field].pop()
    with pytest.raises(ValueError, match="coordinate rows"):
        session_observations(values)


def test_session_rejects_invalid_segment_transport(navigation_sessions):
    """Parallel duration and velocity columns cannot silently truncate."""
    values = deepcopy(navigation_sessions["driftArrival"])
    values["segmentVelocitiesMps"].pop()
    with pytest.raises(ValueError, match="aligned positive durations"):
        session_observations(values)


@pytest.mark.parametrize("field", ["originalCandidate", "selectedCandidate"])
def test_selection_indices_cannot_wrap(navigation_sessions, field):
    """A zero native index cannot select Python's last entry."""
    values = deepcopy(navigation_sessions["staleApproval"])
    values[field][0] -= values[field][0]
    with pytest.raises(ValueError, match="one-based"):
        session_observations(values)


def test_sessions_are_isolated_and_preserve_sources(navigation_sessions):
    """Persisted memory belongs to one session and source data remain immutable."""
    source = navigation_sessions["trackLoss"]
    before = deepcopy(source)
    first = session_observations(source)
    session_observations(navigation_sessions["staleApproval"])
    assert session_observations(source) == first
    assert source == before
    del before["factsPresent"]
    with pytest.raises(KeyError, match="factsPresent"):
        session_observations(before)


def test_navigation_requires_matching_snapshot(native_model):
    """The external session cannot substitute a different model identity."""
    from opensysml.errors import AnalysisRunError
    from tools.boat_analysis.model.external_tools import execution_arguments

    arguments = execution_arguments(native_model)
    arguments["executionModelHash"] = "different-native-model"
    with pytest.raises(AnalysisRunError, match="snapshot identity differs"):
        native_model.run_analysis(
            "BlueDogRegressionNavigationIntegration::trackLoss",
            named_arguments=arguments,
        )


def test_named_sampling_requires_a_provider(native_model):
    """A named sensor configuration must not silently become direct truth."""
    values = scenario_values(
        native_model, "BlueDogRegressionNavigationObservationFixtures::futureTurn"
    )
    with pytest.raises(ValueError, match="requires its fresh provider"):
        session_observations(values)


def test_configured_sampling_has_fresh_state(native_model):
    """Two calls receive independent mutable sampling state and identical inputs."""
    from tools.boat_analysis.mission.navigation_native_tool import configured_session

    identity = "BlueDogRegressionNavigationObservationFixtures::futureTurn"
    first, first_provider = configured_session(native_model, identity)
    second, second_provider = configured_session(native_model, identity)
    assert first_provider is not second_provider
    original = deepcopy(first)
    assert session_observations(first, first_provider) == session_observations(
        second, second_provider
    )
    assert first == second == original


def test_navigation_context_rejects_scene_fields(native_model):
    """A complete scene cannot accidentally masquerade as a context allocation."""
    from tools.boat_analysis.mission.navigation_native_tool import configured_navigation

    with pytest.raises(ValueError, match="only context fields"):
        configured_navigation(native_model, FIXTURES + "trackLoss")


def test_mission_navigation_requires_observation_provider(native_model):
    """Removing the model's provider must not let navigation consume truth."""
    from tools.boat_analysis.mission.native_tool import configured_scene
    from tools.boat_analysis.mission.engine import simulate

    scene = configured_scene(
        native_model, "BlueDogRegressionNavigationMission::unseenInputs"
    )
    scene.keywords["observations"] = None
    with pytest.raises(ValueError, match="delivered observations"):
        simulate(*scene.arguments, **scene.keywords)
