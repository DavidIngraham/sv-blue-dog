"""Author observed-contact integration scenarios through the pinned native editor.

The model owns synthetic scenes, ordered observations and independent expectations.
The external boundary exercises production geometry and navigation transport; it
does not reimplement rule decisions or return regression verdicts.
"""

import json

from authoring import package
from recovery_execution_migration import checks, performance

TOOL = "BlueDogRegressionNavigationIntegrationTool"
FIXTURES = "BlueDogRegressionNavigationIntegrationFixtures"
OUTPUTS = {
    "allowed": "Boolean",
    "memory": "String",
    "approvalCounts": "Integer",
    "trackedApproval": "Boolean",
    "vesselStatusGaps": "Integer",
    "traceCounts": "Integer",
    "trajectoryClear": "Boolean",
    "directClear": "Boolean",
}

# Original explicitly assessed sensitivity assumptions; no claim of qualification.
CONTEXT = {
    "inlandProfile": "yes",
    "ownKind": "sailing",
    "ownExceptionalStatus": "no",
    "restrictedVisibility": "no",
    "channelContext": "no",
    "crossingChannel": "no",
    "proceedingAlongChannel": "no",
    "specialRiverRulesApply": "no",
    "unmodeledSpecialCircumstances": "no",
    "lookoutAdequate": "yes",
    "safeSpeedSupported": "yes",
}
FACTS = {
    "kind": "power",
    "inSight": "yes",
    "exceptionalStatus": "no",
    "underway": "yes",
    "observationsAdequate": "yes",
    "confinedToChannel": "no",
    "navigatingChannel": "no",
    "otherActionAppropriate": "no",
    "giveWayAloneSufficient": "yes",
    "source": "Explicit synthetic observation assumptions; not inferred from future motion",
}
FIELDS = {
    "positionXYM": ("Real", True, "(0,0)"),
    "observationSeconds": ("Real", True, "(0)"),
    "contactPresent": ("Boolean", True, "(true)"),
    "factsPresent": ("Boolean", True, "(true)"),
    "clearMemoryBefore": ("Boolean", True, "(false)"),
    "selectAfter": ("Boolean", True, "(false)"),
    "originalCandidate": ("Integer", True, "(1)"),
    "selectedCandidate": ("Integer", True, "(1)"),
    "intervalSeconds": ("Real", False, "30"),
    "forecastSeconds": ("Real", False, "180"),
    "dimensionsM": ("Real", True, "(1.2,0.43)"),
    "headingsDeg": ("Real", True, "(0,90,270)"),
    "endpointOffsetsM": ("Real", True, "(60,0,0,60,0,-60)"),
    "velocitiesMps": ("Real", True, "(2,0,0,2,0,-2)"),
    "heldVelocityMps": ("Real", True, "(2,0)"),
    "headingDeg": ("Real", False, "0"),
    "permitted": ("Boolean", True, "(true,true,true)"),
    "committed": ("Boolean", False, "false"),
    "useReferenceTrajectory": ("Boolean", False, "false"),
    "segmentDurationsS": ("Real", True, "()"),
    "segmentVelocitiesMps": ("Real", True, "()"),
    "actorTrackXYM": ("Real", True, "(100,0,1000,0)"),
    "actorName": ("String", False, '"target"'),
    "actorIdentity": ("Integer", False, "7"),
    "actorStartSeconds": ("Real", False, "0"),
    "actorSpeedMps": ("Real", False, "1"),
    "actorLengthM": ("Real", False, "6"),
    "actorBeamM": ("Real", False, "2"),
    "actorClearanceM": ("Real", False, "20"),
    **{"context_" + k: ("String", False, json.dumps(v)) for k, v in CONTEXT.items()},
    **{"fact_" + k: ("String", False, json.dumps(v)) for k, v in FACTS.items()},
}


def interface(editor, root):
    """Declare observed-contact session inputs and raw external observations."""
    editor.add_member(root, "part", "specimen")
    action = root + "::Observe"
    editor.add_member(root, "action def", "Observe")
    editor.add_metadata(
        action,
        "AnalysisTooling::ToolExecution",
        {
            "toolName": '"BlueDogNavigationIntegration"',
            "uri": '"bluedog://navigation/observed-session"',
        },
        name="execution",
    )
    for field, wire in (
        ("scenario", "scenario"),
        ("expectedModelHash", "expectedModelHash"),
        ("sourceSnapshot", "snapshot"),
    ):
        editor.add_member(action, "attribute", field, type="String", direction="in")
        editor.add_metadata(
            action + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(wire)},
        )
    for field, kind in {"executedModelHash": "String", **OUTPUTS}.items():
        editor.add_member(
            action,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity=None
            if field == "executedModelHash"
            else "[*] ordered nonunique",
        )
        editor.add_metadata(
            action + "::" + field,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(field)},
        )
    owner = root + "::Inputs"
    editor.add_member(
        root,
        "analysis def",
        "Inputs",
        doc="Synthetic delivered-contact session. Position pairs and observation/event columns have one row per ordered assessment, even when times repeat. Candidate arrays share their order; endpoint offsets are relative to each position. Optional segment durations and velocities describe one candidate trajectory. All coordinates and dimensions are metres, velocities metres per second, angles degrees and times seconds. Candidate selections are one-based. clearMemoryBefore is explicit state injection for stale-approval regression, not a clearance policy. Empty segment arrays mean no piecewise forecast. Context and fact strings are the production native assessment vocabulary; factsPresent=false supplies no assessed vessel facts.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    for field, (kind, multiple, value) in FIELDS.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            value=value,
            default=True,
            multiplicity="[*] ordered nonunique" if multiple else None,
        )


def session(editor, root, name, overrides):
    """Author one independent configuration without copying decision equations."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type=TOOL + "::Inputs")
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field, value in overrides.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            direction="out",
            redefines=TOOL + "::Inputs::" + field,
            value=value,
            multiplicity="[*]" if FIELDS[field][1] else None,
        )


def fixtures(editor, root):
    """Preserve original observation order, geometry and unknown-fact controls."""
    session(editor, root, "unknownStatus", {"factsPresent": "(false)"})
    history = {
        "positionXYM": "(0,0,0,0,200,0)",
        "observationSeconds": "(0,0,0)",
        "contactPresent": "(true,false,true)",
        "factsPresent": "(true,true,true)",
        "clearMemoryBefore": "(false,false,false)",
        "selectAfter": "(false,false,false)",
        "originalCandidate": "(1,1,1)",
        "selectedCandidate": "(1,1,1)",
    }
    session(editor, root, "trackLoss", history)
    pair = {
        "positionXYM": "(0,0,200,0)",
        "observationSeconds": "(0,0)",
        "contactPresent": "(true,true)",
        "factsPresent": "(true,false)",
        "clearMemoryBefore": "(false,false)",
        "selectAfter": "(false,false)",
        "originalCandidate": "(1,1)",
        "selectedCandidate": "(1,1)",
    }
    session(editor, root, "unknownClearance", pair)
    session(
        editor,
        root,
        "channelDuty",
        dict(
            pair,
            positionXYM="(200,0,200,0)",
            contactPresent="(true,false)",
            factsPresent="(true,true)",
            context_channelContext='"yes"',
        ),
    )
    session(
        editor,
        root,
        "staleApproval",
        dict(
            pair,
            positionXYM="(0,0,0,0)",
            contactPresent="(true,false)",
            factsPresent="(true,true)",
            clearMemoryBefore="(false,true)",
            selectAfter="(true,true)",
            selectedCandidate="(2,1)",
        ),
    )
    crossing = {
        "actorName": '"crossing"',
        "actorIdentity": "4",
        "actorTrackXYM": "(-10,0,100,0)",
        "actorLengthM": "1",
        "actorBeamM": "1",
        "actorClearanceM": "0",
        "factsPresent": "(false)",
        "intervalSeconds": "35",
        "forecastSeconds": "35",
        "headingsDeg": "(90)",
        "endpointOffsetsM": "(0,40)",
        "velocitiesMps": "(0,2)",
        "heldVelocityMps": "(0,2)",
        "headingDeg": "90",
        "permitted": "(true)",
        "segmentDurationsS": "(15,20)",
        "segmentVelocitiesMps": "(0,0,0,2)",
    }
    session(
        editor,
        root,
        "driftArrival",
        dict(crossing, committed="true", useReferenceTrajectory="true"),
    )
    session(editor, root, "candidateConflict", crossing)


def cases(editor, root):
    """Keep independent expectations in executable native objectives."""
    objectives = {
        "unknownStatus": [
            "actual.allowed == (false,false,false)",
            "actual.vesselStatusGaps#(1) > 0",
        ],
        "trackLoss": [
            "actual.allowed#(1) or actual.allowed#(2) or actual.allowed#(3)",
            "not actual.allowed#(4) and not actual.allowed#(5) and not actual.allowed#(6)",
            'actual.memory == ("ownDuty","ownDuty","clear")',
        ],
        "unknownClearance": ['actual.memory == ("ownDuty","ownDuty")'],
        "channelDuty": [
            "actual.allowed == (false,false,false,false,false,false)",
            "actual.traceCounts#(1) > 0",
        ],
        "staleApproval": [
            "actual.trackedApproval == (true,false)",
            "actual.approvalCounts#(2) == 0",
        ],
        "driftArrival": [
            "actual.allowed == (false)",
            "actual.trajectoryClear == (false)",
            "actual.directClear == (true)",
            "actual.traceCounts#(1) > 0",
        ],
        "candidateConflict": [
            "actual.allowed == (false)",
            "actual.trajectoryClear == (false)",
            "actual.directClear == (true)",
        ],
    }
    for name, predicates in objectives.items():
        owner = root + "::" + name
        editor.add_member(root, "analysis", name)
        editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
        editor.add_metadata(
            owner,
            "BlueDogRegression::Case",
            {
                "purpose": json.dumps("Observed-contact integration: " + name),
                "requiresExecutionContext": "true",
            },
            name="regression",
        )
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        for field in ("executionModelHash", "executionSnapshot"):
            editor.add_member(owner, "attribute", field, type="String", direction="in")
        editor.add_objective(owner, "expected")
        performance(editor, owner, "actual", TOOL + "::Observe", FIXTURES + "::" + name)
        checks(editor, owner, predicates)


if __name__ == "__main__":
    package("navigation/integration-tool.sysml", TOOL, interface)
    package("navigation/integration-fixtures.sysml", FIXTURES, fixtures)
    package(
        "navigation/integration-cases.sysml",
        "BlueDogRegressionNavigationIntegration",
        cases,
    )
