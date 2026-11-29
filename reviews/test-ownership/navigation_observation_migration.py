"""Author model-owned navigation perception and mission comparisons natively.

Extends existing stock tool interfaces with raw observations, then declares
independent synthetic scenarios. No rule or acceptance logic executes in Python.
"""

import argparse
import json
from pathlib import Path

from authoring import package
from navigation_integration_migration import CONTEXT, FACTS, FIELDS, TOOL, session
from perception_migration import configured as envelope
from recovery_execution_migration import checks, performance
from tests.native_edits import edit_sources
from tools.boat_analysis.model.runtime import model_files

FIXTURES = "BlueDogRegressionNavigationObservationFixtures"
MISSION = "BlueDogRegressionMissionTool"
EXTRA_INPUTS = {
    "observationConfiguration": ("String", False, '""'),
    "contactObservationSeconds": ("Real", True, "observationSeconds"),
    "warmupSeconds": ("Real", True, "()"),
    "warmupPositionM": ("Real", True, "(0,0)"),
}
FACT_OUTPUTS = {
    "contactCounts": "Integer",
    "deliveredFactCounts": "Integer",
    "deliveredFactNames": "String",
    "deliveredFactValues": "String",
}
ENERGY_OUTPUTS = {
    "energy_" + field: "Real"
    for field in (
        "mainStoredWh",
        "recoveryStoredWh",
        "recoveryInitialWh",
        "recoveryStandbyW",
    )
}
MISSION_OUTPUTS = {**ENERGY_OUTPUTS, "navigation_filtered_candidates": "Integer"}


def edit(owner, configure):
    """Persist only the owning document returned by the pinned native editor."""
    sources = tuple((str(p), p.read_text(encoding="utf-8")) for p in model_files())
    result = dict(edit_sources(sources, configure, owner=owner))
    for name, old in sources:
        if result[name] != old:
            Path(name).write_text(result[name], encoding="utf-8")


def outputs(editor, action, fields):
    """Expose ordered stock ToolVariable columns without a result ontology."""
    for field, kind in fields.items():
        editor.add_member(
            action,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique",
        )
        editor.add_metadata(
            action + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(field)},
        )


def extend_observations(editor):
    """Bind independent sampling and assessment clocks and raw fact transport."""
    for field, (kind, multiple, value) in EXTRA_INPUTS.items():
        editor.add_member(
            TOOL + "::Inputs",
            "attribute",
            field,
            type=kind,
            direction="out",
            default=True,
            value=value,
            multiplicity="[*] ordered nonunique" if multiple else None,
        )
    outputs(editor, TOOL + "::Observe", FACT_OUTPUTS)
    editor.add_comment(
        TOOL,
        "Sampling and assessment clocks are independent. Warmup observations initialize the provider and are discarded. contactCounts partitions deliveries by assessment; deliveredFactCounts partitions lexically sorted fact name/value columns by contact. Empty facts are unknown, never inherited from truth. A provider assigns actor identities by supplied list position.",
        name="samplingContract",
        about=[TOOL + "::Observe"],
    )


def extend_mission(editor):
    """Expose native navigation configuration and complete energy summary columns."""
    for field, kind, value in (
        ("navigationConfiguration", "String", '""'),
        ("retainCurrentHeadingCandidate", "Boolean", "false"),
    ):
        editor.add_member(
            MISSION + "::Inputs",
            "attribute",
            field,
            type=kind,
            direction="out",
            default=True,
            value=value,
        )
    outputs(editor, MISSION + "::Simulate", MISSION_OUTPUTS)
    for field, kind in MISSION_OUTPUTS.items():
        editor.add_member(
            MISSION + "::Run",
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique",
            value="actual." + field,
        )
    editor.add_comment(
        MISSION,
        "Energy summary columns preserve Wh/W and optional absence as empty sequences; measured zero is a one-element sequence. Navigation filter observations are absent when no navigation adapter is configured. Enabling navigation requires a delivered-observation provider.",
        name="navigationObservationContract",
        about=[MISSION + "::Simulate"],
    )


def fixtures(editor, root):
    """Declare explicit versus hidden facts and geometrically identical early tracks."""
    wide = dict(craftRangeM="1000", lowRangeM="1000", weedRangeM="1000")
    envelope(editor, root, "hiddenFactsEnvelope", wide, "Envelope")
    envelope(
        editor,
        root,
        "explicitFactsEnvelope",
        dict(wide, observeNavigationFacts="true"),
        "Envelope",
    )
    envelope(
        editor,
        root,
        "delayedFactsEnvelope",
        dict(wide, observeNavigationFacts="true", latencySeconds="2"),
        "Envelope",
    )
    FIELDS.update(EXTRA_INPUTS)
    session(
        editor,
        root,
        "hiddenFacts",
        {"observationConfiguration": json.dumps(root + "::hiddenFactsEnvelope")},
    )
    session(
        editor,
        root,
        "delayedFacts",
        {
            "observationConfiguration": json.dumps(root + "::delayedFactsEnvelope"),
            "observationSeconds": "(0,1,2)",
            "positionXYM": "(0,0,0,0,0,0)",
            "contactPresent": "(true,true,true)",
            "factsPresent": "(true,true,true)",
            "clearMemoryBefore": "(false,false,false)",
            "selectAfter": "(false,false,false)",
            "originalCandidate": "(1,1,1)",
            "selectedCandidate": "(1,1,1)",
        },
    )
    common = {
        "observationSeconds": "(1)",
        "observationConfiguration": json.dumps(root + "::explicitFactsEnvelope"),
        "contactObservationSeconds": "(1)",
        "warmupSeconds": "(0)",
    }
    session(editor, root, "straight", common)
    session(
        editor, root, "futureTurn", dict(common, actorTrackXYM="(100,0,110,0,110,1000)")
    )
    owner = root + "::assessedContext"
    editor.add_member(root, "analysis", "assessedContext")
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field in CONTEXT:
        editor.add_member(
            owner,
            "attribute",
            "context_" + field,
            type="String",
            direction="out",
            value="BlueDogRegressionNavigationIntegrationFixtures::trackLoss.context_"
            + field,
        )


def analysis(editor, root, name):
    """Declare a provenance-bound native comparison with nonempty objectives."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps("Synthetic navigation observation boundary: " + name),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field in ("executionModelHash", "executionSnapshot"):
        editor.add_member(owner, "attribute", field, type="String", direction="in")
    editor.add_objective(owner, "expected")
    return owner


def observation_cases(editor, root):
    """Acceptance distinguishes absent facts from delayed explicit observations."""
    owner = analysis(editor, root, "factsTravelWithObservations")
    for name in ("hiddenFacts", "delayedFacts"):
        performance(editor, owner, name, TOOL + "::Observe", FIXTURES + "::" + name)
    keys = sorted(FACTS)
    checks(
        editor,
        owner,
        [
            "hiddenFacts.contactCounts == (1)",
            "hiddenFacts.deliveredFactCounts == (0)",
            "SequenceFunctions::size(hiddenFacts.deliveredFactNames) == 0",
            "SequenceFunctions::size(hiddenFacts.deliveredFactValues) == 0",
            "delayedFacts.contactCounts == (0,0,1)",
            "delayedFacts.deliveredFactCounts == (10)",
            "delayedFacts.deliveredFactNames == ("
            + ",".join(json.dumps(k) for k in keys)
            + ")",
            "delayedFacts.deliveredFactValues == ("
            + ",".join(FIXTURES + "::delayedFacts.fact_" + k for k in keys)
            + ")",
        ],
    )
    owner = analysis(editor, root, "futureTruthCannotChangePermission")
    for name in ("straight", "futureTurn"):
        performance(editor, owner, name, TOOL + "::Observe", FIXTURES + "::" + name)
    checks(
        editor,
        owner,
        [
            "straight.contactCounts == (1)",
            "futureTurn.contactCounts == (1)",
            "SequenceFunctions::size(straight.allowed) == 3",
            "straight.allowed == futureTurn.allowed",
            "straight.deliveredFactValues == futureTurn.deliveredFactValues",
        ],
    )


def mission_fixture(editor, root, name, overrides):
    """Bind a complete independent native mission configuration."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type=MISSION + "::Inputs")
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=MISSION + "::specimen"
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    scalar = {
        "navigationConfiguration",
        "observationConfiguration",
        "retainCurrentHeadingCandidate",
    }
    for field, value in overrides.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            direction="out",
            redefines=MISSION + "::Inputs::" + field,
            value=value,
            multiplicity=None if field in scalar else "[*]",
        )


def mission_cases(editor, root):
    """Compare complete histories and accounting; truth remains consequence-only."""
    navigation = json.dumps(FIXTURES + "::assessedContext")
    baseline = {
        "observationConfiguration": '"BlueDogRegressionPerceptionTool::baselineEnvelope"',
        "retainCurrentHeadingCandidate": "true",
    }
    mission_fixture(editor, root, "baselineInputs", baseline)
    mission_fixture(
        editor,
        root,
        "navigationInputs",
        dict(baseline, navigationConfiguration=navigation),
    )
    obstacle = {
        field: "BlueDogRegressionPerceptionMission::totalMissesInputs." + field
        for field in (
            "trafficTrackSizes",
            "trafficTrackXY",
            "trafficNames",
            "trafficStartS",
            "trafficSpeedMps",
            "trafficLengthM",
            "trafficBeamM",
            "trafficClearanceM",
            "trafficStationaryS",
            "trafficKinds",
            "trafficAisEquipped",
        )
    }
    mission_fixture(
        editor,
        root,
        "unseenInputs",
        dict(
            obstacle,
            observationConfiguration='"BlueDogRegressionPerceptionMission::blindEnvelope"',
            navigationConfiguration=navigation,
        ),
    )
    owner = analysis(editor, root, "unseenTargetRemainsHazard")
    performance(
        editor, owner, "actual", MISSION + "::Simulate", root + "::unseenInputs"
    )
    checks(
        editor,
        owner,
        [
            'actual.cause == "traffic_collision"',
            "actual.navigation_filtered_candidates == (0)",
        ],
    )
    owner = analysis(editor, root, "emptySceneParity")
    for name in ("baseline", "navigation"):
        performance(
            editor, owner, name, MISSION + "::Simulate", root + "::" + name + "Inputs"
        )
    checks(
        editor,
        owner,
        [
            "SequenceFunctions::size(baseline.history_time_s) > 0",
            *[
                "baseline." + field + " == navigation." + field
                for field in (
                    "history_time_s",
                    "history_x_m",
                    "history_y_m",
                    "history_energy_wh",
                    "history_mode",
                    "history_communications_available",
                    *ENERGY_OUTPUTS,
                )
            ],
        ],
    )


def align_decision_clock(editor):
    """Make the future-track comparison causal after its one-second sample."""
    for name in ("straight", "futureTurn"):
        editor.add_member(
            FIXTURES + "::" + name,
            "attribute",
            "observationSeconds",
            direction="out",
            redefines=TOOL + "::Inputs::observationSeconds",
            value="(1)",
            multiplicity="[*]",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=(
            "align-decision-clock",
            "observation-interface",
            "mission-interface",
            "fixtures",
            "observations",
            "missions",
        ),
    )
    stage = parser.parse_args().stage
    if stage == "align-decision-clock":
        edit(FIXTURES, align_decision_clock)
    elif stage == "observation-interface":
        edit(TOOL, extend_observations)
    elif stage == "mission-interface":
        edit(MISSION, extend_mission)
    elif stage == "fixtures":
        package("navigation/observation-fixtures.sysml", FIXTURES, fixtures)
    elif stage == "observations":
        package(
            "navigation/observation-cases.sysml",
            "BlueDogRegressionNavigationObservations",
            observation_cases,
        )
    else:
        package(
            "navigation/mission-cases.sysml",
            "BlueDogRegressionNavigationMission",
            mission_cases,
        )
