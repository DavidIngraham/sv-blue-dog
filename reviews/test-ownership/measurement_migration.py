"""Author measurement accounting and synthetic cohorts with the pinned editor.

The retained candidate screen is explicitly historical. Reference statistics are
independent synthetic expectations, not measured equipment performance.
"""

import argparse
import json

from authoring import case, package
from recovery_execution_migration import checks, performance

POLICY = "BlueDogAnalysisMeasurementAccounting"
TOOL = "BlueDogRegressionMeasurementTool"
FIXTURES = "BlueDogRegressionMeasurementFixtures"
OUTPUTS = {
    "averageBusW": "Real",
    "observedPeakBusW": "Real",
    "maximumPowerSampleGapS": "Real",
    "maximumObservedLatencyS": "Real",
    "latencyP95S": "Real",
    "targetPresentFrames": "Integer",
    "missedFrames": "Integer",
    "missFraction": "Real",
    "incrementalBusW": "Real",
    "remainingCandidateWh": "Real",
    "fixedPassageCapacityLowerBoundWh": "Real",
    "physicalQualification": "Boolean",
    "hardwareSelected": "Boolean",
    "evidenceType": "String",
}
OPTIONAL = {"maximumObservedLatencyS", "latencyP95S"}


def calculation(editor, root, name, parameters, kind, expression):
    """Declare a native calculation with positional inputs and one return."""
    owner = root + "::" + name
    editor.add_member(root, "calc def", name)
    for field, field_kind in parameters:
        editor.add_member(owner, "attribute", field, type=field_kind, direction="in")
    editor.add_return(owner, "result", type=kind, value=expression)


def policy(editor, root):
    """Preserve existing accounting policy against its identified archived subject."""
    editor.add_documentation(
        root,
        "Measurement replacement accounting against the explicitly historical candidate allocation. Ingestion never selects or qualifies installed hardware.",
        replace=True,
    )
    editor.add_comment(
        root,
        "Installed-stack ingestion provides descriptive statistics and a historical fixed-passage screen against the retained 440 Wh candidate. It does not establish current design capacity, detection capability, hardware selection or physical qualification. Replacing an allocation requires an identified scope; no independent component split is established.",
        name="intendedScope",
    )
    for name, kind, value in (
        (
            "baselineElectronicsW",
            "Real",
            "BlueDogAnalysisCandidateEnergy::electronics.averageBusW",
        ),
        ("physicalQualification", "Boolean", "false"),
        ("hardwareSelected", "Boolean", "false"),
        (
            "resizingStatus",
            "String",
            json.dumps(
                "requires coupled mass, packaging, peak and passage replay; fixed-passage capacity is not a feasible resized design"
            ),
        ),
        (
            "screenConfiguration",
            "String",
            '"BlueDogAnalysisCandidateEnergy::Reconciliation"',
        ),
    ):
        editor.add_member(root, "attribute", name, type=kind, value=value)
    calculation(
        editor,
        root,
        "ReplacementAllowed",
        [("replacedW", "Real")],
        "Boolean",
        "replacedW >= 0 and replacedW <= baselineElectronicsW",
    )
    calculation(
        editor,
        root,
        "ScopeDeclared",
        [("replacedW", "Real"), ("scopePresent", "Boolean")],
        "Boolean",
        "replacedW == 0 or scopePresent",
    )
    calculation(
        editor,
        root,
        "MissFraction",
        [("missedFrames", "Integer"), ("targetPresentFrames", "Integer")],
        "Real",
        "1.0 * missedFrames / targetPresentFrames",
    )


def interface(editor, root):
    """Declare raw ingestion results; optional latencies preserve absence."""
    editor.add_member(root, "part", "specimen")
    owner = root + "::Ingest"
    editor.add_member(root, "action def", "Ingest")
    editor.add_metadata(
        owner,
        "AnalysisTooling::ToolExecution",
        {"toolName": '"BlueDogMeasurements"', "uri": '"bluedog://measurements/ingest"'},
        name="execution",
    )
    for name, wire in (
        ("scenario", "scenario"),
        ("expectedModelHash", "expectedModelHash"),
        ("sourceSnapshot", "snapshot"),
    ):
        editor.add_member(owner, "attribute", name, type="String", direction="in")
        editor.add_metadata(
            owner + "::" + name,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(wire)},
        )
    for name, kind in {"executedModelHash": "String", **OUTPUTS}.items():
        editor.add_member(
            owner,
            "attribute",
            name,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique" if name in OPTIONAL else None,
        )
        editor.add_metadata(
            owner + "::" + name,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(name)},
        )


def fixtures(editor, root):
    """Typed synthetic records; decision times exist only for detected frames."""
    common = {
        "powerSeconds": ("Real", True, "(0,10,20)"),
        "voltageV": ("Real", True, "(5,5,5)"),
        "currentA": ("Real", True, "(1,3,1)"),
        "frameSeconds": ("Real", True, "(0,5,10)"),
        "targetPresent": ("Boolean", True, "(true,true,true)"),
        "detected": ("Boolean", True, "(true,false,true)"),
        "decisionSeconds": ("Real", True, "(2,13)"),
        **{
            "meta_" + key: ("String", False, json.dumps(value))
            for key, value in {
                "installationId": "synthetic",
                "pipelineRevision": "test",
                "conditions": "fixture",
                "clockBasis": "shared",
                "instrument": "fixture",
                "operator": "test",
                "measuredOn": "2026-10-15",
                "measurementBoundary": "regulated-bus",
                "evidenceType": "synthetic-test",
                "replacementScope": "declared fixture functions",
            }.items()
        },
        "meta_replacedBaseElectronicsW": ("Real", False, "4.5"),
    }
    for name, overrides in (
        ("nominal", {}),
        ("excessReplacement", {"meta_replacedBaseElectronicsW": "5"}),
        ("noDetection", {"detected": "(false,false,false)", "decisionSeconds": "()"}),
        ("missingReplacementScope", {"meta_replacementScope": '""'}),
    ):
        owner = root + "::" + name
        editor.add_member(root, "analysis", name)
        editor.add_member(owner, "subject", "installation", value=TOOL + "::specimen")
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        for field, (kind, multiple, value) in common.items():
            editor.add_member(
                owner,
                "attribute",
                field,
                type=kind,
                direction="out",
                multiplicity="[*] ordered nonunique" if multiple else None,
                value=overrides.get(
                    field, value if name == "nominal" else root + "::nominal." + field
                ),
            )


def cases(editor, root):
    """Independent accounting, missing-observation and rejection objectives."""
    for name, expression in (
        ("zeroReplacement", POLICY + "::ReplacementAllowed(0)"),
        (
            "allocationBoundary",
            POLICY + "::ReplacementAllowed(" + POLICY + "::baselineElectronicsW)",
        ),
        ("negativeReplacement", "not " + POLICY + "::ReplacementAllowed(-1)"),
        (
            "aboveAllocation",
            "not "
            + POLICY
            + "::ReplacementAllowed("
            + POLICY
            + "::baselineElectronicsW + 0.000001)",
        ),
        ("scopeNotNeededWithoutReplacement", POLICY + "::ScopeDeclared(0,false)"),
    ):
        case(
            editor,
            root,
            name,
            "Historical replacement-accounting boundary; no physical evidence.",
            [expression],
        )
    for name, fixture, error, objectives in (
        (
            "recordedStatistics",
            "nominal",
            "",
            [
                "actual.averageBusW == 10",
                "actual.observedPeakBusW == 15",
                "actual.maximumPowerSampleGapS == 10",
                "actual.incrementalBusW == 5.5",
                "actual.maximumObservedLatencyS == (3)",
                "Near(actual.latencyP95S#(1),2.95,0.000000001,0)",
                "Near(actual.missFraction,1.0/3,0.000000001,0)",
                "actual.targetPresentFrames == 3",
                "actual.missedFrames == 1",
                "not actual.physicalQualification",
                "not actual.hardwareSelected",
                'actual.evidenceType == "synthetic-test"',
            ],
        ),
        (
            "absentLatency",
            "noDetection",
            "",
            [
                "actual.maximumObservedLatencyS == ()",
                "actual.latencyP95S == ()",
                "actual.missFraction == 1",
            ],
        ),
        ("excessReplacementRejected", "excessReplacement", "Replacement exceeds", []),
        (
            "undeclaredReplacementRejected",
            "missingReplacementScope",
            "Identify exactly",
            [],
        ),
    ):
        owner = root + "::" + name
        editor.add_member(root, "analysis", name)
        metadata = {
            "purpose": json.dumps(
                "Synthetic measurement ingestion with native accounting and objectives; no equipment qualification."
            ),
            "requiresExecutionContext": "true",
        }
        if error:
            metadata.update(
                expectedEvaluated="false",
                expectedHolds="false",
                expectedError=json.dumps(error),
            )
        editor.add_metadata(
            owner, "BlueDogRegression::Case", metadata, name="regression"
        )
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        editor.add_objective(owner, "expected")
        checks(editor, owner, objectives or ["actual.averageBusW >= 0"])
        editor.add_member(owner, "subject", "installation", value=TOOL + "::specimen")
        for field in ("executionModelHash", "executionSnapshot"):
            editor.add_member(owner, "attribute", field, type="String", direction="in")
        performance(
            editor, owner, "actual", TOOL + "::Ingest", FIXTURES + "::" + fixture
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("policy", "interface", "fixtures", "cases"))
    stage = parser.parse_args().stage
    path, root, build = {
        "policy": ("../../../analyses/measurement-accounting.sysml", POLICY, policy),
        "interface": ("measurement-tool.sysml", TOOL, interface),
        "fixtures": ("measurement-fixtures.sysml", FIXTURES, fixtures),
        "cases": ("measurement-cases.sysml", "BlueDogRegressionMeasurements", cases),
    }[stage]
    package(path, root, build)
