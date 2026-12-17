"""Author native surface/strip fixtures and objectives around external numerics.

The pinned editor constructs all model sources. The synthetic mass/hydro arrays
are explicitly distinct from the referenced design geometry and assumptions.
No numerical solver or acceptance evaluation is implemented by this authoring tool.
"""

import argparse
import json

from authoring import package
from recovery_execution_migration import checks, performance

TOOL = "BlueDogRegressionSurfaceNumericsTool"
FIXTURES = "BlueDogRegressionSurfaceNumericsFixtures"
FIELDS = {
    "recordNames": "String",
    "recordValues": "Real",
    "pointHeightsM": "Real",
    "motionCovered": "Boolean",
    "motionContact": "Boolean",
}
INPUTS = {
    "operation": ("String", False, '"surface"'),
    "design": ("Real", True, "BlueDogAnalysisSizing::Inputs.referenceDesign"),
    "parameters": ("Real", True, "BlueDogAnalysisSizing::Inputs.parameterValues"),
    "operatingState": ("Real", True, "(8,1,1,2,50,4,1,-2,0)"),
    "hydro": ("Real", True, "(0,0,1,2,.6,.15,.071973,.85,1.05,1.1,.55,.727)"),
    "mass": (
        "Real",
        True,
        "(1..21)->ControlFunctions::collect { in index : Integer; 1 }",
    ),
    "windPolicy": ("Real", True, "(10,.0002,.05,8)"),
    "shear": ("Boolean", False, "true"),
    "motion": ("Real", True, "()"),
    "motionOriginM": ("Real", True, "(0,0,0)"),
    "requestedFields": ("String", True, "()"),
    "responseConfiguration": ("String", False, '""'),
    "waveHeightM": ("Real", False, "1e-9"),
    "wavePeriodS": ("Real", False, "3"),
    "waveWindAngleRad": ("Real", False, "0"),
    "trains": ("Real", True, "(.2,.3,1,0)"),
    "motionPolicy": ("Real", True, "(1,0,32,.35)"),
    "geometry": ("Real", True, "(1.4,.5,.1,.1,.4)"),
    "observationPointM": ("Real", True, "(0,0,1)"),
}


def interface(editor, root):
    """Declare the stock tool boundary and an explicit hybrid numerical fixture."""
    editor.add_member(
        root,
        "part",
        "specimen",
        doc="Synthetic numerical specimen; referenced design dimensions do not make its invented mass/hydro state a validated candidate.",
    )
    owner = root + "::Evaluate"
    editor.add_member(
        root,
        "action def",
        "Evaluate",
        doc="Run a named model fixture through existing numerical providers. recordNames and recordValues preserve the requested provider fields, or the complete numeric mapping in lexical order when no fields are requested. Existing field names retain their production SI conventions. Point heights are metres; optional motion flags are empty when motion is not requested. No acceptance judgment is returned.",
    )
    editor.add_metadata(
        owner,
        "AnalysisTooling::ToolExecution",
        {"toolName": '"BlueDogSurfaceNumerics"', "uri": '"bluedog://surface/numerics"'},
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
    for name, kind in {"executedModelHash": "String", **FIELDS}.items():
        editor.add_member(
            owner,
            "attribute",
            name,
            type=kind,
            direction="out",
            multiplicity=None
            if name == "executedModelHash"
            else "[*] ordered nonunique",
        )
        editor.add_metadata(
            owner + "::" + name,
            "AnalysisTooling::ToolVariable",
            {"name": json.dumps(name)},
        )
    owner = root + "::Inputs"
    editor.add_member(
        root,
        "analysis def",
        "Inputs",
        doc="Synthetic force-provider fixture using current referenced design dimensions and parameter assumptions with invented operating state, unit mass vector and hydro data. It checks numerical coherence, not force equilibrium or physical validation. Vector order is the generated Design/Parameters/OperatingState/MassProperties/HydroState contract. Requested fields and tolerances belong to the configured native cases.",
    )
    editor.add_member(owner, "subject", "vessel")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="definitionUse")
    for name, (kind, many, value) in INPUTS.items():
        editor.add_member(
            owner,
            "attribute",
            name,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique" if many else None,
            value=value,
            default=True,
        )


def configured(editor, root, name, values):
    """Specialize the common fixture while preserving native column multiplicity."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type=TOOL + "::Inputs")
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=TOOL + "::specimen"
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field, value in values.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            direction="out",
            redefines=TOOL + "::Inputs::" + field,
            value=value,
            multiplicity="[*]" if INPUTS[field][1] else None,
        )


def fixtures(editor, root):
    """Preserve the original numerical states and author fixed response rows natively."""
    uniform = '("surgeResidual","swayResidual","yawResidual","rollResidual","wingTorque","averagePower","wingRe")'
    small = '("surgeResidual","swayResidual","yawResidual","rollResidual","averagePower","rudderTorque")'
    for name, values in (
        (
            "legacyUniform",
            dict(
                operation='"legacy"',
                operatingState="(5,1,1,2,50,4,1,-2,0)",
                requestedFields=uniform,
            ),
        ),
        (
            "stripUniform",
            dict(
                shear="false",
                operatingState="(5,1,1,2,50,4,1,-2,0)",
                requestedFields=uniform,
            ),
        ),
        (
            "uniformDrive",
            dict(
                shear="false", requestedFields='("drive","windRatioMin","windRatioMax")'
            ),
        ),
        (
            "coarseShear",
            dict(requestedFields='("drive","windRatioMin","windRatioMax")'),
        ),
        (
            "fineShear",
            dict(
                windPolicy="(10,.0002,.05,16)",
                requestedFields='("drive","windRatioMin","windRatioMax")',
            ),
        ),
        ("steady", {}),
        ("zeroMotion", dict(motion="(0,0,0,0,0,0)")),
        ("heave", dict(motion="(.2,0,0,0,0,0)", requestedFields='("windRatioMin")')),
        ("steadyWind", dict(requestedFields='("windRatioMin")')),
        (
            "quietIncidence",
            dict(motion="(0,0,0,0,0,0)", requestedFields='("localAlphaMin")'),
        ),
        ("rolling", dict(motion="(0,0,0,0,0,.1)", requestedFields='("localAlphaMin")')),
        ("smallWaveSteady", dict(requestedFields=small)),
        (
            "smallWave",
            dict(
                operation='"wave"',
                responseConfiguration=json.dumps(root + "::quietResponse"),
                requestedFields=small,
            ),
        ),
        (
            "heaveFollowing",
            dict(
                operation='"motion"',
                requestedFields='("minimumWingClearanceM","minimumHullClearanceM")',
            ),
        ),
        (
            "fixedVertical",
            dict(
                operation='"motion"',
                motionPolicy="(0,0,32,.35)",
                requestedFields='("minimumWingClearanceM","minimumHullClearanceM")',
            ),
        ),
        (
            "noWaves",
            dict(
                operation='"motion"',
                trains="()",
                requestedFields='("minimumWingClearanceM","minimumHullClearanceM")',
            ),
        ),
    ):
        configured(editor, root, name, values)
    owner = root + "::quietResponse"
    editor.add_member(
        root,
        "analysis",
        "quietResponse",
        doc="Fixed zero-pose synthetic response for a vanishing-wave numerical limit. Phase sampling and dispersion values are native fixture expressions. This is not a hydrodynamic solution or evidence that a real vessel has zero response.",
    )
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for name, kind, many, value in (
        ("settings", "Real", True, "(16,.04,.2,.05,.05,.5,25,5,.15,.02)"),
        ("speeds", "Real", True, "(0,3)"),
        ("cgM", "Real", True, "(0,0,0)"),
        ("draftM", "Real", False, ".1"),
        ("meshError", "Real", False, "0"),
        ("periodS", "Real", False, "3"),
        (
            "poseValues",
            "Real",
            True,
            "(1..96)->ControlFunctions::collect { in index : Integer; 0 }",
        ),
        (
            "phaseRad",
            "Real",
            True,
            "(0..15)->ControlFunctions::collect { in index : Integer; -2*TrigFunctions::pi*index/16 }",
        ),
        (
            "waveNumberM",
            "Real",
            True,
            "(1..16)->ControlFunctions::collect { in index : Integer; (2*TrigFunctions::pi/periodS)*(2*TrigFunctions::pi/periodS)/9.80665 }",
        ),
        (
            "encounterRadS",
            "Real",
            True,
            "(1..16)->ControlFunctions::collect { in index : Integer; 2*TrigFunctions::pi/periodS }",
        ),
    ):
        editor.add_member(
            owner,
            "attribute",
            name,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique" if many else None,
            value=value,
        )


def analysis(editor, root, name, scenario_names):
    """Declare a snapshot-bound native case and its external numerical performances."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name)
    editor.add_member(owner, "subject", "vessel", value=TOOL + "::specimen")
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Synthetic numerical surface comparison: "
                + name
                + ". No installed or physical qualification."
            ),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field in ("executionModelHash", "executionSnapshot"):
        editor.add_member(owner, "attribute", field, type="String", direction="in")
    editor.add_objective(owner, "expected")
    for label, scenario in scenario_names.items():
        performance(
            editor, owner, label, TOOL + "::Evaluate", FIXTURES + "::" + scenario
        )
    return owner


def parity(editor, owner, absolute, relative):
    """Compare complete ordered observations natively; bind arrays before quantifying."""
    for side in ("left", "right"):
        for suffix, kind in (("Names", "String"), ("Values", "Real")):
            editor.add_member(
                owner,
                "attribute",
                side + suffix,
                type=kind,
                direction="out",
                multiplicity="[*] ordered nonunique",
                value=side + ".record" + suffix,
            )
    checks(
        editor,
        owner,
        [
            "SequenceFunctions::size(leftNames) > 0",
            "SequenceFunctions::size(leftNames) == SequenceFunctions::size(rightNames)",
            "SequenceFunctions::size(leftValues) == SequenceFunctions::size(rightValues)",
            f"(1..SequenceFunctions::size(leftNames))->ControlFunctions::forAll {{ in index : Integer; leftNames#(index) == rightNames#(index) and Near(rightValues#(index),leftValues#(index),{absolute},{relative}) }}",
        ],
    )


def cases(editor, root):
    """Native criteria preserve the numerical scope and tolerances of six old tests."""
    for name, left, right, absolute, relative in (
        ("uniformFlowParity", "legacyUniform", "stripUniform", "1e-10", "1e-10"),
        ("zeroMotionParity", "steady", "zeroMotion", "1e-12", "1e-6"),
        ("smallWaveLimit", "smallWaveSteady", "smallWave", "1e-7", "1e-7"),
    ):
        owner = analysis(editor, root, name, dict(left=left, right=right))
        parity(editor, owner, absolute, relative)
    owner = analysis(
        editor,
        root,
        "stripRefinement",
        dict(uniform="uniformDrive", coarse="coarseShear", fine="fineShear"),
    )
    checks(
        editor,
        owner,
        [
            "coarse.recordValues#(1) < uniform.recordValues#(1)",
            "Near(coarse.recordValues#(1),fine.recordValues#(1),1e-12,.01)",
            "coarse.recordValues#(2) < coarse.recordValues#(3) and coarse.recordValues#(3) < 1",
        ],
    )
    owner = analysis(
        editor, root, "heaveChangesWind", dict(left="steadyWind", right="heave")
    )
    checks(editor, owner, ["right.recordValues#(1) > left.recordValues#(1)"])
    owner = analysis(
        editor,
        root,
        "rollChangesIncidence",
        dict(left="quietIncidence", right="rolling"),
    )
    checks(editor, owner, ["right.recordValues#(1) > left.recordValues#(1)"])
    owner = analysis(
        editor,
        root,
        "waveFollowingClearance",
        dict(follow="heaveFollowing", fixed="fixedVertical", calm="noWaves"),
    )
    editor.add_member(
        owner,
        "attribute",
        "sampledHeightsM",
        type="Real",
        direction="out",
        multiplicity="[*] ordered nonunique",
        value="follow.pointHeightsM",
    )
    checks(
        editor,
        owner,
        [
            "Near(follow.recordValues#(1),.1,1e-12,1e-6)",
            "Near(fixed.recordValues#(1),-.1,1e-12,1e-6)",
            "Near(calm.recordValues#(2),.1,1e-12,1e-6)",
            "Near((sampledHeightsM->ControlFunctions::reduce { in x : Real; in y : Real; NumericalFunctions::max(x,y) })-(sampledHeightsM->ControlFunctions::reduce { in x : Real; in y : Real; NumericalFunctions::min(x,y) }),.4,1e-12,1e-6)",
        ],
    )


def correct_objectives():
    """Re-author changed objectives through the native editor, preserving other members."""
    from navigation_observation_migration import edit

    class Objectives:
        """Forward only objective edits from the authoritative authoring recipe."""

        def __init__(self, editor):
            self.editor = editor

        def add_objective(self, owner, name):
            self.editor.delete(owner + "::" + name)
            self.editor.add_objective(owner, name)

        def add_requirement_constraint(self, *args, **kwargs):
            self.editor.add_requirement_constraint(*args, **kwargs)

        def add_member(self, *args, **kwargs):
            pass

        def add_metadata(self, *args, **kwargs):
            pass

    edit(
        "BlueDogRegressionSurfaceNumerics",
        lambda editor: cases(Objectives(editor), "BlueDogRegressionSurfaceNumerics"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("interface", "fixtures", "cases", "correct"))
    stage = parser.parse_args().stage
    if stage == "interface":
        package("surface-numerics-tool.sysml", TOOL, interface)
    elif stage == "fixtures":
        package("surface-numerics-fixtures.sysml", FIXTURES, fixtures)
    elif stage == "correct":
        correct_objectives()
    else:
        package(
            "surface-numerics-cases.sysml", "BlueDogRegressionSurfaceNumerics", cases
        )
