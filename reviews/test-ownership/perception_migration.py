"""Author native observation configurations, schedules and mission objectives.

One-time migration of perception engineering scenarios. All source construction
uses the pinned native editor; the external provider retains random sampling and
geometric projection, without owning the test inputs or acceptance expectations.
"""

import json
from pathlib import Path

from authoring import package
from mission_tool_migration import scenario as mission_scenario
from recovery_execution_migration import checks, performance
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import model_files

TOOL = "BlueDogRegressionPerceptionTool"
ROOT = "BlueDogRegressionPerception"
OUTPUTS = {
    "contactCounts": "Integer",
    "contactNames": "String",
    "contactActorIndices": "Integer",
    "contactQuerySeconds": "Real",
    "contactXYM": "Real",
    "truthXYM": "Real",
    "contactBeamM": "Real",
    "traceSampleSeconds": "Real",
    "traceDeliverySeconds": "Real",
    "traceNames": "String",
    "traceDistanceM": "Real",
}
ENVELOPE = (
    ("craftRangeM", "Real", False, "100"),
    ("lowRangeM", "Real", False, "100"),
    ("weedRangeM", "Real", False, "100"),
    ("cooperativeRangeM", "Real", False, "0"),
    ("samplePeriodSeconds", "Real", False, "1"),
    ("latencySeconds", "Real", False, "0"),
    ("missProbability", "Real", False, "0"),
    ("positionErrorM", "Real", False, "0"),
    ("expirySeconds", "Real", False, "10"),
    ("nightFactor", "Real", False, "1"),
    ("randomSeed", "Integer", False, "0"),
    ("night", "Boolean", False, "false"),
    ("dropoutIntervalsSeconds", "Real", True, "()"),
    ("clearanceAllowanceM", "Real", False, "0"),
    ("observeNavigationFacts", "Boolean", False, "false"),
)
INPUTS = (
    (
        "observationConfiguration",
        "String",
        False,
        json.dumps(TOOL + "::baselineEnvelope"),
    ),
    ("observationSeconds", "Real", True, "(0)"),
    ("querySeconds", "Real", True, "observationSeconds"),
    ("ownPositionM", "Real", True, "(0,0)"),
    ("truthScenarios", "String", True, "()"),
    ("trafficTrackSizes", "Integer", True, "(2)"),
    ("trafficTrackXY", "Real", True, "(0,0,100,0)"),
    ("trafficNames", "String", True, '("target")'),
    ("trafficStartS", "Real", True, "(0)"),
    ("trafficSpeedMps", "Real", True, "(1)"),
    ("trafficLengthM", "Real", True, "(2)"),
    ("trafficBeamM", "Real", True, "(1)"),
    ("trafficClearanceM", "Real", True, "(0)"),
    ("trafficStationaryS", "Real", True, "(0)"),
    ("trafficKinds", "String", True, '("craft")'),
    ("trafficAisEquipped", "Boolean", True, "(false)"),
)


def extend_mission():
    """Expose a named observation configuration and unjudged acquisition times."""
    sources = tuple(
        (str(path), path.read_text(encoding="utf-8")) for path in model_files()
    )

    def extend(editor):
        editor.add_member(
            "BlueDogRegressionMissionTool::Inputs",
            "attribute",
            "observationConfiguration",
            type="String",
            direction="out",
            value='""',
            default=True,
        )
        field = "observation_sample_seconds"
        owner = "BlueDogRegressionMissionTool::Simulate"
        editor.add_member(
            owner,
            "attribute",
            field,
            type="Real",
            direction="out",
            multiplicity="[*] ordered nonunique",
        )
        editor.add_metadata(
            owner + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(field)},
        )
        editor.add_member(
            "BlueDogRegressionMissionTool::Run",
            "attribute",
            field,
            type="Real",
            direction="out",
            multiplicity="[*] ordered nonunique",
            value="actual." + field,
        )

    revised = dict(edit_sources(sources, extend, owner="BlueDogRegressionMissionTool"))
    for name, old in sources:
        if revised[name] != old:
            if Path(name).name != "mission-tool.sysml":
                raise ValueError("Unexpected observation interface edit")
            Path(name).write_text(revised[name], encoding="utf-8")


def configured(editor, root, name, overrides, kind="Inputs"):
    """Declare one independent native fixture or sensor configuration."""
    base = TOOL + "::" + kind
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type=base)
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    sequences = {
        field
        for field, _, sequence, _ in (ENVELOPE if kind == "Envelope" else INPUTS)
        if sequence
    }
    for field, value in overrides.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            redefines=base + "::" + field,
            direction="out",
            value=value,
            multiplicity="[*]" if field in sequences else None,
        )
    return owner


def interface(editor, root):
    """Expose the native tool protocol, sensor configuration and schedule schema."""
    editor.add_member(root, "part", "specimen")
    owner = root + "::Observe"
    editor.add_member(root, "action def", "Observe")
    editor.add_metadata(
        owner,
        "AnalysisTooling::ToolExecution",
        {"toolName": '"BlueDogObservations"', "uri": '"bluedog://perception/observe"'},
        name="execution",
    )
    for field, wire in (
        ("scenario", "scenario"),
        ("expectedModelHash", "expectedModelHash"),
        ("sourceSnapshot", "snapshot"),
    ):
        editor.add_member(owner, "attribute", field, type="String", direction="in")
        editor.add_metadata(
            owner + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(wire)},
        )
    for field, kind in {"executedModelHash": "String", **OUTPUTS}.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity=None
            if field == "executedModelHash"
            else "[*] ordered nonunique",
        )
        editor.add_metadata(
            owner + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(field)},
        )
    for kind, fields, purpose in (
        (
            "Envelope",
            ENVELOPE,
            "Hypothetical sensor configuration: ranges/errors/clearance in metres, clocks and outage pairs in seconds, dimensionless probabilities and night range factors. No physical sensor qualification is asserted.",
        ),
        (
            "Inputs",
            INPUTS,
            "Observation schedule for a stationary observer. Contact counts partition returned coordinates by observation; querySeconds selects when each returned track is evaluated. Empty truthScenarios retains one traffic truth configuration; otherwise name one configuration per observation with unchanged actor ordering.",
        ),
    ):
        owner = root + "::" + kind
        editor.add_member(root, "analysis def", kind, doc=purpose)
        editor.add_member(owner, "subject", "vessel")
        editor.add_metadata(
            owner, "BlueDogRegression::IntendedUse", name="definitionUse"
        )
        for field, typ, sequence, value in fields:
            editor.add_member(
                owner,
                "attribute",
                field,
                type=typ,
                direction="out",
                value=value,
                default=True,
                multiplicity="[*] ordered nonunique" if sequence else None,
            )
    configured(editor, root, "baselineEnvelope", {}, "Envelope")


def analysis(editor, root, name):
    """Declare a native objective over explicitly source-identified observations."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Hypothetical perception "
                + name
                + ": native inputs and independent objectives; external sampling and geometry."
            ),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field in ("executionModelHash", "executionSnapshot"):
        editor.add_member(owner, "attribute", field, type="String", direction="in")
    editor.add_objective(owner, "expected")
    return owner


def observations(editor, root):
    """Preserve latency, truth separation, acquisition, error and reproducibility cases."""
    for name, fields in (
        (
            "latencyEnvelope",
            dict(
                latencySeconds="2", expirySeconds="4", dropoutIntervalsSeconds="(1,10)"
            ),
        ),
        ("wideEnvelope", dict(craftRangeM="1000", lowRangeM="1000", weedRangeM="1000")),
        (
            "cooperationEnvelope",
            dict(
                craftRangeM="10",
                lowRangeM="5",
                weedRangeM="0",
                cooperativeRangeM="1000",
            ),
        ),
        (
            "repeatableEnvelope",
            dict(missProbability="0.3", positionErrorM="5", randomSeed="17"),
        ),
        ("dayEnvelope", dict(positionErrorM="5", nightFactor="0.1")),
        ("nightEnvelope", dict(positionErrorM="5", nightFactor="0.1", night="true")),
    ):
        configured(editor, root, name, fields, "Envelope")
    turning = dict(
        trafficNames='("turner")',
        trafficTrackSizes="(3)",
        trafficTrackXY="(0,0,10,0,10,100)",
    )
    configured(editor, root, "futureTruth", {**turning, "trafficStartS": "(10)"})
    configured(editor, root, "presentTruth", turning)
    for name, fields in (
        (
            "latencyInputs",
            dict(
                observationConfiguration=json.dumps(root + "::latencyEnvelope"),
                observationSeconds="(0,1,2,3,4)",
            ),
        ),
        (
            "futureInputs",
            dict(
                observationConfiguration=json.dumps(root + "::wideEnvelope"),
                observationSeconds="(0,1,2)",
                querySeconds="(0,1,50)",
                truthScenarios=json.dumps(root + "::futureTruth")
                + ","
                + json.dumps(root + "::presentTruth")
                + ","
                + json.dumps(root + "::presentTruth"),
            ),
        ),
        (
            "noncooperativeInputs",
            dict(
                observationConfiguration=json.dumps(root + "::cooperationEnvelope"),
                ownPositionM="(500,0)",
            ),
        ),
        (
            "cooperativeInputs",
            dict(
                observationConfiguration=json.dumps(root + "::cooperationEnvelope"),
                ownPositionM="(500,0)",
                trafficAisEquipped="(true)",
            ),
        ),
        (
            "weedInputs",
            dict(
                observationConfiguration=json.dumps(root + "::cooperationEnvelope"),
                trafficKinds='("weed")',
            ),
        ),
        (
            "repeatableInputs",
            dict(
                observationConfiguration=json.dumps(root + "::repeatableEnvelope"),
                observationSeconds="(0,1,2,3,4,5,6,7,8,9)",
            ),
        ),
        (
            "dayInputs",
            dict(
                observationConfiguration=json.dumps(root + "::dayEnvelope"),
                ownPositionM="(50,0)",
            ),
        ),
        (
            "nightInputs",
            dict(
                observationConfiguration=json.dumps(root + "::nightEnvelope"),
                ownPositionM="(50,0)",
            ),
        ),
    ):
        if "truthScenarios" in fields:
            fields["truthScenarios"] = "(" + fields["truthScenarios"] + ")"
        configured(editor, root, name, fields)
    owner = analysis(editor, root, "latencyExpiryAndDropout")
    performance(editor, owner, "actual", TOOL + "::Observe", root + "::latencyInputs")
    checks(editor, owner, ["actual.contactCounts == (0,0,1,1,0)"])
    owner = analysis(editor, root, "noFutureTruthLeak")
    performance(editor, owner, "actual", TOOL + "::Observe", root + "::futureInputs")
    checks(
        editor,
        owner,
        [
            "actual.contactCounts == (0,1,1)",
            "actual.contactQuerySeconds#(2) == 50",
            "actual.contactXYM#(4) == 0",
        ],
    )
    owner = analysis(editor, root, "rangeCooperationAndWeeds")
    for name in ("noncooperative", "cooperative", "weed"):
        performance(
            editor, owner, name, TOOL + "::Observe", root + "::" + name + "Inputs"
        )
    checks(
        editor,
        owner,
        [
            "noncooperative.contactCounts == (0)",
            "cooperative.contactCounts == (1)",
            "weed.contactCounts == (0)",
        ],
    )
    owner = analysis(editor, root, "seededObservationsRepeat")
    for name in ("firstRun", "secondRun"):
        performance(
            editor, owner, name, TOOL + "::Observe", root + "::repeatableInputs"
        )
    checks(
        editor,
        owner,
        ["firstRun." + field + " == secondRun." + field for field in OUTPUTS],
    )
    owner = analysis(editor, root, "nightRangeAndPositionError")
    for name in ("day", "night"):
        performance(
            editor, owner, name, TOOL + "::Observe", root + "::" + name + "Inputs"
        )
    checks(
        editor,
        owner,
        [
            "night.contactCounts == (0)",
            "day.contactCounts == (1)",
            "Near(RealFunctions::sqrt((day.contactXYM#(1)-day.truthXYM#(1))**2+(day.contactXYM#(2)-day.truthXYM#(2))**2),5,1e-12,1e-6)",
            "day.contactBeamM == (11)",
        ],
    )


def missions(editor, root):
    """Preserve missed-obstacle, weed and common-cause mission outcomes."""
    configured(
        editor,
        root,
        "allMissedEnvelope",
        dict(
            craftRangeM="10000",
            lowRangeM="10000",
            weedRangeM="10000",
            missProbability="1",
        ),
        "Envelope",
    )
    configured(
        editor,
        root,
        "blindEnvelope",
        dict(craftRangeM="0", lowRangeM="0", weedRangeM="0"),
        "Envelope",
    )
    obstacle = dict(
        trafficTrackSizes="(2)",
        trafficTrackXY="(0,0,1,0)",
        trafficNames='("unseen obstruction")',
        trafficStartS="(0)",
        trafficSpeedMps="(0)",
        trafficLengthM="(4000)",
        trafficBeamM="(4000)",
        trafficClearanceM="(0)",
        trafficStationaryS="(14400)",
        trafficKinds='("craft")',
        trafficAisEquipped="(false)",
    )
    for name, fields, objectives in (
        (
            "totalMisses",
            {
                **obstacle,
                "observationConfiguration": json.dumps(root + "::allMissedEnvelope"),
            },
            [
                'outcome == "safety_violation"',
                'cause == "traffic_collision"',
                "elapsed_seconds > 0",
                "SequenceFunctions::size(observation_sample_seconds) == 0",
            ],
        ),
        (
            "oracleObstruction",
            obstacle,
            ['cause == "no_safe_control_in_controller_search"'],
        ),
        (
            "unseenWeed",
            {
                **obstacle,
                "trafficNames": '("weed")',
                "trafficKinds": '("weed")',
                "observationConfiguration": json.dumps(root + "::blindEnvelope"),
            },
            ['outcome == "safety_violation"', 'cause == "weed_contact"'],
        ),
    ):
        mission_scenario(editor, root, name, fields, objectives)
    for kind, name in (
        ("steering_loss", "steeringCommonCause"),
        ("power_loss", "powerCommonCause"),
    ):
        mission_scenario(
            editor,
            root,
            name,
            dict(
                eventSeconds="(0)",
                eventKinds="(" + json.dumps(kind) + ")",
                eventDurationS="(0)",
                eventSafetyConfirmed="(false)",
            ),
            [
                'outcome == "disqualified"',
                'recovery_outcome == ("recovery_unavailable_common_cause")',
                'not SequenceFunctions::includes(event_kinds,"motor_use")',
            ],
        )


if __name__ == "__main__":
    extend_mission()
    package("perception-tool.sysml", TOOL, interface)
    package("perception-observation-cases.sysml", ROOT, observations)
    package(
        "perception-mission-cases.sysml", "BlueDogRegressionPerceptionMission", missions
    )
