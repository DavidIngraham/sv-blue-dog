"""Shared model-owned simulator fixture for remaining integration boundaries."""


def fixture():
    """Adapt model-owned vessel and scene inputs for remaining integration checks."""
    from tools.boat_analysis.mission.native_tool import configured_scene
    from tools.boat_analysis.model.runtime import load_model

    scene = configured_scene(
        load_model(), "BlueDogRegressionMissionExecution::completionInputs"
    )
    return scene.arguments
