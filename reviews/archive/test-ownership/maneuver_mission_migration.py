"""Author model-owned maneuver mission configurations, disturbances and objectives.

Native authoring extends the existing stock external-simulation boundary with raw
timing columns. No mission outcome, motion equation or acceptance decision is
implemented by this review driver.
"""

import json
from pathlib import Path

from authoring import case, package
from maneuver_migration import COEFFICIENTS
from mission_tool_migration import scenario
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import model_files

TOOL = "BlueDogRegressionMissionTool"
FIXTURES = "BlueDogRegressionManeuverMissionFixtures"
OUTPUTS = {
    "maneuver_model": "String",
    "maneuver_physical_validation": "Boolean",
    "maneuver_delta_deg": "Real",
    "maneuver_interval_seconds": "Real",
    "maneuver_speed_mps": "Real",
    "maneuver_turn_rate_deg_s": "Real",
    "maneuver_target_speed_mps": "Real",
    "command_record_indices": "Integer",
    "command_status": "String",
    "command_interrupted_indices": "Integer",
    "command_interrupted_seconds": "Real",
    "command_interrupted_reasons": "String",
    "command_completed_indices": "Integer",
    "command_completed_seconds": "Real",
}


def extend_interface():
    """Add a named dynamics allocation and unjudged, sparse trace observations."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())

    def extend(editor):
        for name, kind, value in (
            ("maneuverConfiguration", "String", '""'),
            ("commandLatencySeconds", "Real", "0"),
        ):
            editor.add_member(
                TOOL + "::Inputs",
                "attribute",
                name,
                type=kind,
                direction="out",
                value=value,
                default=True,
            )
        for name, kind in OUTPUTS.items():
            editor.add_member(
                TOOL + "::Simulate",
                "attribute",
                name,
                type=kind,
                direction="out",
                multiplicity="[*] ordered nonunique",
            )
            editor.add_metadata(
                TOOL + "::Simulate::" + name,
                "AnalysisTooling::ToolVariable",
                {"name": json.dumps(name)},
            )
            editor.add_member(
                TOOL + "::Run",
                "attribute",
                name,
                type=kind,
                direction="out",
                multiplicity="[*] ordered nonunique",
                value="actual." + name,
            )
        editor.add_comment(
            TOOL,
            "Maneuver arrays contain executed component steps. Command status and actual interruption/completion columns carry one-based command record indices; absent actual events have no row. A legacy scheduled completion is not an achieved completion. Angles are degrees, speed metres/second and time seconds. These observations do not establish physical maneuver capability.",
            name="timingObservationContract",
            about=[TOOL + "::Simulate", TOOL + "::Run"],
        )

    revised = dict(edit_sources(sources, extend, owner=TOOL))
    for name, old in sources:
        if revised[name] != old:
            if Path(name).name != "mission-tool.sysml":
                raise ValueError("Unexpected native interface edit")
            Path(name).write_text(revised[name], encoding="utf-8")


def fixtures(editor, root):
    """Declare independent synthetic initial states and the external provider probe."""
    definition = root + "::Configuration"
    editor.add_member(
        root,
        "analysis def",
        "Configuration",
        doc="Unvalidated synthetic maneuver allocation; heading degrees, speed metres/second, rudder fraction dimensionless. All coefficients reference the named component hypothesis.",
    )
    editor.add_member(definition, "subject", "vessel")
    editor.add_metadata(
        definition, "BlueDogRegression::IntendedUse", name="definitionUse"
    )
    fields = {
        "initialHeadingDeg": "90",
        "initialSpeedMps": "1",
        "rudderFraction": "1",
        **{
            name: "BlueDogAnalysisManeuverDynamics::hypothesis." + name
            for name in COEFFICIENTS
        },
    }
    for name, value in fields.items():
        editor.add_member(
            definition,
            "attribute",
            name,
            type="Real",
            direction="out",
            value=value,
            default=True,
        )
    for name, speed in (("underway", "1"), ("stopped", "0")):
        owner = root + "::" + name
        editor.add_member(root, "analysis", name, type=definition)
        editor.add_member(
            owner, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
        )
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        editor.add_member(
            owner,
            "attribute",
            "initialSpeedMps",
            redefines=definition + "::initialSpeedMps",
            direction="out",
            value=speed,
        )
    editor.add_member(root, "part", "provider")
    for name, kind, value in (
        ("speedMps", "Real", ".7"),
        ("firstActualAngleDeg", "Real", "-90"),
        ("scope", "String", '"identified synthetic performance provider"'),
        ("covered", "Boolean", "true"),
    ):
        editor.add_member(
            root + "::provider", "attribute", name, type=kind, value=value
        )
    # This fixture is consumed by the Python provider-instrumentation boundary.
    owner = root + "::providerInputs"
    editor.add_member(root, "analysis", "providerInputs", type=TOOL + "::Inputs")
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for name, value, multiplicity in (
        ("time", short_time("2"), "[*]"),
        ("maneuverConfiguration", json.dumps(root + "::underway"), None),
    ):
        editor.add_member(
            owner,
            "attribute",
            name,
            redefines=TOOL + "::Inputs::" + name,
            direction="out",
            value=value,
            multiplicity=multiplicity,
        )


def short_time(seconds):
    """Reference unchanged baseline time fields while authoring the scenario horizon."""
    base = "BlueDogRegressionMissionObservations::Inputs.time"
    return (
        "(.5,"
        + seconds
        + "/3600,"
        + ",".join(base + "#(" + str(i) + ")" for i in range(3, 7))
        + ")"
    )


def missions(editor, root):
    """Preserve the old independent synthetic mission objectives in native cases."""
    moving = dict(
        time=short_time("8"), maneuverConfiguration=json.dumps(FIXTURES + "::underway")
    )
    scenario(
        editor,
        root,
        "dynamicSteps",
        dict(moving, commandLatencySeconds="2"),
        [
            'maneuver_model == ("bounded-rate-hypothesis")',
            "maneuver_physical_validation == (false)",
            "not SequenceFunctions::isEmpty(maneuver_delta_deg)",
            "SequenceFunctions::size(maneuver_delta_deg) == SequenceFunctions::size(maneuver_interval_seconds)",
            "(1..SequenceFunctions::size(maneuver_delta_deg))->ControlFunctions::forAll { in i : Integer; RealFunctions::abs(maneuver_delta_deg#(i)) <= 6*maneuver_interval_seconds#(i)+1e-9 }",
        ],
    )
    scenario(
        editor,
        root,
        "legacySteps",
        dict(time=short_time("8"), commandLatencySeconds="2"),
        [
            "SequenceFunctions::isEmpty(maneuver_model)",
            "SequenceFunctions::isEmpty(maneuver_delta_deg)",
        ],
    )
    weather = "BlueDogRegressionMissionObservations::Inputs.weather"
    calm = (
        "("
        + weather
        + "#(1),0,.4,"
        + ",".join(weather + "#(" + str(i) + ")" for i in range(4, 15))
        + ")"
    )
    scenario(
        editor,
        root,
        "calmCurrent",
        dict(
            time=short_time("8"),
            weather=calm,
            maneuverConfiguration=json.dumps(FIXTURES + "::stopped"),
        ),
        [
            "not SequenceFunctions::isEmpty(maneuver_speed_mps)",
            "maneuver_speed_mps->ControlFunctions::forAll { in speed : Real; speed == 0 }",
            "maneuver_turn_rate_deg_s->ControlFunctions::forAll { in rate : Real; rate == 0 }",
            "Near(history_x_m#(SequenceFunctions::size(history_x_m)),76.8,1e-9,0)",
            "Near(history_y_m#(SequenceFunctions::size(history_y_m)),0,1e-9,0)",
            "Near(distance_m,3.2,1e-9,0)",
        ],
    )
    scenario(
        editor,
        root,
        "capsizeRestoration",
        dict(
            moving,
            eventSeconds="(1,3)",
            eventKinds='("capsize","unassisted_righting")',
            eventDurationS="(0,0)",
            eventSafetyConfirmed="(true,true)",
        ),
        [
            "command_record_indices#(1) == 1",
            'command_status#(1) == "interrupted"',
            "command_interrupted_indices#(1) == 1",
            "command_interrupted_seconds#(1) == 1",
            'command_interrupted_reasons#(1) == "capsize"',
            "not SequenceFunctions::includes(command_completed_indices,1)",
            'SequenceFunctions::includes(history_mode,"capsized_drift")',
            'SequenceFunctions::includes(event_kinds,"unassisted_righting")',
        ],
    )


def provider(editor, root):
    """Evaluate raw external-provider observations with native nonvacuous objectives."""
    formula = (
        "not SequenceFunctions::isEmpty(actualAngles) and not SequenceFunctions::isEmpty(targetSpeeds)"
        " and Near(actualAngles#(1),"
        + FIXTURES
        + "::provider.firstActualAngleDeg,1e-9,0)"
        " and targetSpeeds->ControlFunctions::forAll { in speed : Real; Near(speed,"
        + FIXTURES
        + "::provider.speedMps,1e-9,0)#(1) }"
        " and StringFunctions::Substring(modelScope,1,StringFunctions::Length("
        + FIXTURES
        + "::provider.scope)) == "
        + FIXTURES
        + "::provider.scope"
    )
    editor.add_calc_def(
        root, "ObservationsAgree", return_type="Boolean", return_expression=formula
    )
    parameters = (
        ("actualAngles", "Real", "[*] ordered nonunique"),
        ("targetSpeeds", "Real", "[*] ordered nonunique"),
        ("modelScope", "String", None),
    )
    for owner in (root + "::ObservationsAgree", root + "::EvaluateProvider"):
        if owner.endswith("EvaluateProvider"):
            editor.add_member(root, "analysis def", "EvaluateProvider")
            editor.add_member(owner, "subject", "vessel")
            editor.add_metadata(
                owner, "BlueDogRegression::IntendedUse", name="definitionUse"
            )
        for name, kind, multiplicity in parameters:
            editor.add_member(
                owner,
                "attribute",
                name,
                type=kind,
                direction="in",
                multiplicity=multiplicity,
            )
    owner = root + "::EvaluateProvider"
    editor.add_objective(owner, "expected")
    editor.add_requirement_constraint(
        owner + "::expected",
        "require",
        "ObservationsAgree(actualAngles,targetSpeeds,modelScope)",
    )
    editor.add_member(root, "analysis", "observedProvider", type=owner)
    editor.add_member(
        root + "::observedProvider",
        "subject",
        "vessel",
        redefines="vessel",
        value=TOOL + "::specimen",
    )
    editor.add_metadata(
        root + "::observedProvider",
        "BlueDogRegression::IntendedUse",
        name="intendedUse",
    )
    for name, angles, speeds, positive in (
        ("referenceObservations", "(-90)", "(.7,.7)", True),
        ("missingAngles", "()", "(.7)", False),
        ("missingSpeeds", "(-90)", "()", False),
        ("commandedInsteadOfAchieved", "(0)", "(.7)", False),
        ("wrongProviderSpeed", "(-90)", "(.8)", False),
    ):
        expression = (
            "ObservationsAgree("
            + angles
            + ","
            + speeds
            + ","
            + FIXTURES
            + '::provider.scope+"; appended scope")'
        )
        case(
            editor,
            root,
            name,
            "Synthetic reference for the external achieved-heading provider observation contract.",
            [expression if positive else "not " + expression],
        )


if __name__ == "__main__":
    extend_interface()
    package("maneuver-mission-fixtures.sysml", FIXTURES, fixtures)
    package(
        "maneuver-mission-cases.sysml", "BlueDogRegressionManeuverMission", missions
    )
    package(
        "maneuver-provider-cases.sysml", "BlueDogRegressionManeuverProvider", provider
    )
