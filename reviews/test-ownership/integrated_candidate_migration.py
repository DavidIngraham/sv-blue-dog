"""Author integrated-candidate scenarios and raw tool observations natively.

The synthetic 20 Wh bank and hypothetical sensors are independent of IC-01's
installed-design allocations. Numerical integration and route geometry remain
external; this driver authors no executable engineering acceptance in Python.
"""

import argparse
import json

from authoring import package
from navigation_observation_migration import edit, outputs
from recovery_execution_migration import analysis, checks, performance
from tools.boat_analysis.model.runtime import load_model

MISSION = "BlueDogRegressionMissionTool"
RECOVERY = "BlueDogRegressionRecoveryTool"
PERCEPTION = "BlueDogRegressionPerceptionTool"
FIXTURES = "BlueDogRegressionIntegratedFixtures"
TIME = "BlueDogRegressionMissionObservations::Inputs.time"
ENERGY = "BlueDogRegressionMissionObservations::Inputs.energy"
TIMING_OUTPUTS = {
    "command_incomplete_schedule_indices": "Integer",
    "command_incomplete_schedule_turn": "Boolean",
    "command_scheduled_indices": "Integer",
    "command_scheduled_turn": "Boolean",
    "command_scheduled_applied_seconds": "Real",
    "command_scheduled_complete_seconds": "Real",
}
PERCEPTION_OUTPUTS = {
    "contactClearanceM": "Real",
    "truthClearanceM": "Real",
    "nextBoundarySeconds": "Real",
    "sampleCounts": "Integer",
    "providerClearanceAllowanceM": "Real",
}


def mission_interface(editor):
    """Expose an independently configured backup provider and scheduled timestamps."""
    editor.add_member(
        MISSION + "::Inputs",
        "attribute",
        "recoveryObservationConfiguration",
        type="String",
        direction="out",
        value='""',
        default=True,
    )
    outputs(editor, MISSION + "::Simulate", TIMING_OUTPUTS)
    for field, kind in TIMING_OUTPUTS.items():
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
        "Recovery observations use a separate fresh provider, identified by recoveryObservationConfiguration; an empty identity declares no backup observations. Scheduled command columns share one-based source indices and contain planned applied/completion times for records with a turn flag. They do not report achieved completion; actual event columns remain separate.",
        name="backupAndScheduledTransport",
    )


def recovery_interface(editor):
    """Expose optional recovery observations and an absent-or-named destination."""
    editor.add_member(
        RECOVERY + "::Inputs",
        "attribute",
        "observationConfiguration",
        type="String",
        direction="out",
        value='""',
        default=True,
    )
    outputs(editor, RECOVERY + "::Integrate", {"destination": "String"})
    editor.add_comment(
        RECOVERY,
        "A named observationConfiguration supplies a fresh backup provider; empty means no observations. The selected destination is empty when no destination exists. Planner configurations may export one scalar site or aligned ordered siteNames/sitePositionsM/accessReferences/approachReferences columns; geometry remains external.",
        name="backupObservationTransport",
    )


def perception_interface(editor):
    """Expose provider clocks, clearance observations and explicit activation calls."""
    for field in ("activationSeconds", "reactivationSeconds"):
        editor.add_member(
            PERCEPTION + "::Inputs",
            "attribute",
            field,
            type="Real",
            direction="out",
            multiplicity="[*] ordered nonunique",
            value="()",
            default=True,
        )
    outputs(editor, PERCEPTION + "::Observe", PERCEPTION_OUTPUTS)
    editor.add_comment(
        PERCEPTION,
        "activationSeconds and reactivationSeconds each contain zero or one value. Activation precedes the observation schedule; reactivation follows it and exercises the provider's actual reuse rejection. Clock/sample-count/allowance outputs have one row per observation; delivered and truth clearances share the contact rows. No acceptance is calculated by the provider.",
        name="activationTransport",
    )


def configured(editor, root, name, base, fields):
    """Bind an independent configured usage; native declarations own all values."""
    owner = root + "::" + name
    editor.add_member(root, "analysis", name, type=base)
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=MISSION + "::specimen"
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    for field, (multiple, value) in fields.items():
        editor.add_member(
            owner,
            "attribute",
            field,
            redefines=base + "::" + field,
            direction="out",
            multiplicity="[*]" if multiple else None,
            value=value,
        )
    return owner


def fixtures(editor, root):
    """Declare original synthetic bank, guidance, sensors and surveyed-site hypotheses."""
    base = root + "::Candidate"
    editor.add_member(
        root,
        "analysis def",
        "Candidate",
        doc="Synthetic regression candidate: 20 Wh independent bank, not the IC-01 equipment budget. Times are seconds except passage horizon hours in time#(2); energy is Wh, demand W, lengths metres. Guidance weights retain the original integration hypotheses.",
    )
    editor.add_metadata(base, "BlueDogRegression::IntendedUse", name="definitionUse")
    editor.add_member(base, "subject", "vessel")
    for field, kind, value in (
        ("independentRecovery", "Boolean", "true"),
        ("recoveryBatteryWh", "Real", "20"),
        ("recoveryStandbyW", "Real", "0.1"),
        ("planningHorizonSeconds", "Real", "180"),
        ("minimumSailingSpeedMps", "Real", "0.05"),
        ("depowerPenaltyM", "Real", "180"),
        ("captureGateCenters", "Boolean", "true"),
        ("progressGuidance", "Boolean", "true"),
        ("crossTrackWeight", "Real", "0.5"),
        ("maneuverPenaltyM", "Real", "10"),
    ):
        editor.add_member(
            base,
            "attribute",
            field,
            type=kind,
            direction="out",
            value=value,
            default=True,
        )
    overrides = dict(
        continueAfterAbort="true",
        controlPeriodSeconds="1",
        commandLatencySeconds="2",
        time=f"(1,{TIME}#(2),{TIME}#(3),{TIME}#(4),15,{TIME}#(6))",
    )
    for attribute in (
        load_model().get(name=MISSION + "::Inputs").attributes(inherited=False)
    ):
        if attribute.metadata.get("direction") != "out":
            continue
        field = attribute.name
        editor.add_member(
            base,
            "attribute",
            field,
            direction="out",
            type=attribute.metadata["type"],
            value=overrides.get(
                field, "BlueDogRegressionMissionExecution::completionInputs." + field
            ),
            default=True,
            multiplicity="[*] ordered nonunique"
            if attribute.metadata.get("multiplicity")
            else None,
        )
    for name, site_names, positions, capability in (
        ("singleApproach", '("test")', "(80,30)", "(2,50,8,1.2,2,0.5,40)"),
        (
            "alternativeApproaches",
            '("short blocked","alternative")',
            "(80,0,0,120)",
            "(2,50,8,1.2,2)",
        ),
    ):
        owner = root + "::" + name
        editor.add_member(root, "analysis", name)
        editor.add_member(owner, "subject", "vessel", value=MISSION + "::specimen")
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        for field, kind, value in (
            (
                "waterBoundsM",
                "Real",
                "BlueDogRegressionMissionExecution::completionInputs.waterBoundsM",
            ),
            ("siteNames", "String", site_names),
            ("sitePositionsM", "Real", positions),
            ("capability", "Real", capability),
            (
                "accessReferences",
                "String",
                '("synthetic")'
                if name == "singleApproach"
                else '("synthetic","synthetic")',
            ),
            (
                "approachReferences",
                "String",
                '("synthetic")'
                if name == "singleApproach"
                else '("synthetic","synthetic")',
            ),
        ):
            editor.add_member(
                owner,
                "attribute",
                field,
                type=kind,
                direction="out",
                multiplicity="[*] ordered nonunique",
                value=value,
            )
    for name, latency, allowance in (
        ("backupEnvelope", "1", "0"),
        ("handoffEnvelope", "0", "10"),
        ("invalidAllowanceEnvelope", "0", "-1"),
    ):
        configured(
            editor,
            root,
            name,
            PERCEPTION + "::Envelope",
            {
                "craftRangeM": (False, "100"),
                "lowRangeM": (False, "100"),
                "weedRangeM": (False, "100"),
                "latencySeconds": (False, latency),
                "clearanceAllowanceM": (False, allowance),
            },
        )
    configured(editor, root, "baseline", base, {})


def external_case(editor, root, name, kind, fixture, expressions, error=""):
    """Compose actual external observations with independent native objectives."""
    owner = analysis(editor, root, name)
    if error:
        editor.delete(owner + "::regression")
        editor.add_metadata(
            owner,
            "BlueDogRegression::Case",
            {
                "purpose": json.dumps("Synthetic integration rejection: " + name),
                "requiresExecutionContext": "true",
                "expectedEvaluated": "false",
                "expectedHolds": "false",
                "expectedError": json.dumps(error),
            },
            name="regression",
        )
    performance(editor, owner, "actual", kind, fixture)
    checks(editor, owner, expressions)


def mission_cases(editor, root):
    """Cover independent/common-cause banks, standby withdrawals and course guidance."""
    base = FIXTURES + "::Candidate"
    for name, event, overrides, objectives in (
        *[
            (
                name,
                kind,
                {
                    "recoveryObservationConfiguration": (
                        False,
                        json.dumps(FIXTURES + "::backupEnvelope"),
                    )
                },
                [
                    'actual.recovery_outcome == ("recovery_approach_reached")',
                    "actual.energy_mainStoredWh == (" + ENERGY + "#(2))",
                    "actual.energy_recoveryStoredWh#(1) > 0",
                    "actual.energy_recoveryStoredWh#(1) < 20",
                    'actual.outcome != "qualified_completion"',
                ],
            )
            for name, kind in (
                ("powerLoss", "power_loss"),
                ("steeringLoss", "steering_loss"),
                ("capsize", "capsize"),
            )
        ],
        (
            "sharedFault",
            "power_loss",
            {
                "independentRecovery": (False, "false"),
                "time": (True, f"(1,10/3600,{TIME}#(3),{TIME}#(4),15,{TIME}#(6))"),
            },
            ['actual.recovery_outcome == ("recovery_unavailable_common_cause")'],
        ),
        (
            "emptyBank",
            "power_loss",
            {
                "recoveryBatteryWh": (False, "0"),
                "time": (True, f"(1,10/3600,{TIME}#(3),{TIME}#(4),15,{TIME}#(6))"),
            },
            [
                'actual.recovery_outcome != ("recovery_approach_reached")',
                "actual.energy_recoveryStoredWh == (0)",
            ],
        ),
        (
            "standby",
            "",
            {
                "time": (True, f"(1,10/3600,{TIME}#(3),{TIME}#(4),15,{TIME}#(6))"),
                "energy": (
                    True,
                    f"({ENERGY}#(1),{ENERGY}#(2),{ENERGY}#(3),{ENERGY}#(4),{ENERGY}#(5),0,{ENERGY}#(7),{ENERGY}#(8))",
                ),
            },
            [
                "Near(actual.energy_recoveryStoredWh#(1),19.999722222222222,1e-9,0)",
                "actual.energy_mainStoredWh#(1) < " + ENERGY + "#(2)",
            ],
        ),
        (
            "fastGuidance",
            "",
            {
                "recoveryConfiguration": (False, '""'),
                "time": (True, f"(1,4,{TIME}#(3),{TIME}#(4),15,{TIME}#(6))"),
            },
            [
                'actual.outcome == "qualified_completion"',
                "actual.crossing_directions == (-1,-1,1,1)",
                "SequenceFunctions::includes(actual.command_scheduled_turn,true)",
                "not SequenceFunctions::includes(actual.command_incomplete_schedule_turn,true)",
                "(1..SequenceFunctions::size(scheduledTurns))->ControlFunctions::forAll { in i : Integer; not scheduledTurns#(i) or RealFunctions::abs(scheduledCompleteSeconds#(i)-scheduledAppliedSeconds#(i)-15) < 1e-8 }",
            ],
        ),
    ):
        fields = {
            "recoveryConfiguration": (False, json.dumps(FIXTURES + "::singleApproach")),
            **overrides,
        }
        if event:
            fields.update(
                eventSeconds=(True, "(0)"),
                eventKinds=(True, "(" + json.dumps(event) + ")"),
                eventDurationS=(True, "(0)"),
                eventSafetyConfirmed=(True, "(false)"),
            )
        configured(editor, root, name + "Inputs", base, fields)
        external_case(
            editor,
            root,
            name,
            MISSION + "::Simulate",
            root + "::" + name + "Inputs",
            objectives,
        )
        if name == "fastGuidance":
            guidance_columns(editor, root + "::" + name)


def guidance_columns(editor, owner):
    """Bind action observations before the objective's quantified expression."""
    for field, kind, observed in (
        ("scheduledTurns", "Boolean", "turn"),
        ("scheduledAppliedSeconds", "Real", "applied_seconds"),
        ("scheduledCompleteSeconds", "Real", "complete_seconds"),
    ):
        editor.add_member(
            owner,
            "attribute",
            field,
            type=kind,
            direction="out",
            multiplicity="[*] ordered nonunique",
            value="actual.command_scheduled_" + observed,
        )


def recovery_cases(editor, root):
    """Own blockage truth, backup envelope, site alternatives and outcome criteria."""
    for name, planner, track, label, objectives in (
        (
            "blockedApproach",
            "singleApproach",
            "(40,15,41,15)",
            "blocked approach",
            [
                'actual.outcome == "recovery_observed_obstruction"',
                "not actual.collision",
            ],
        ),
        (
            "alternativeApproach",
            "alternativeApproaches",
            "(40,0,41,0)",
            "blocked approach",
            [
                'actual.outcome == "recovery_approach_reached"',
                'actual.destination == ("alternative")',
                "not actual.collision",
                "not actual.clearanceViolated",
            ],
        ),
    ):
        configured(
            editor,
            root,
            name + "Inputs",
            RECOVERY + "::Inputs",
            {
                "recoveryConfiguration": (False, json.dumps(FIXTURES + "::" + planner)),
                "observationConfiguration": (
                    False,
                    json.dumps(FIXTURES + "::backupEnvelope"),
                ),
                "storedEnergyWh": (False, "20"),
                "stepSeconds": (False, "1"),
                "horizonSeconds": (False, "100"),
                "trafficTrackSizes": (True, "(2)"),
                "trafficTrackXY": (True, track),
                "trafficNames": (True, "(" + json.dumps(label) + ")"),
                "trafficStartS": (True, "(0)"),
                "trafficSpeedMps": (True, "(0)"),
                "trafficLengthM": (True, "(10)"),
                "trafficBeamM": (True, "(10)"),
                "trafficClearanceM": (True, "(20)"),
                "trafficStationaryS": (True, "(1000)"),
                "trafficKinds": (True, '("craft")'),
                "trafficAisEquipped": (True, "(false)"),
            },
        )
        external_case(
            editor,
            root,
            name,
            RECOVERY + "::Integrate",
            root + "::" + name + "Inputs",
            objectives,
        )


def perception_cases(editor, root):
    """Keep activation and clearance offsets separate from physical traffic truth."""
    empty = {
        field: (True, "()")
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
    for name, fields, objectives, error in (
        (
            "backupActivation",
            {
                **empty,
                "activationSeconds": (True, "(30)"),
                "observationSeconds": (True, "(30)"),
                "observationConfiguration": (
                    False,
                    json.dumps(FIXTURES + "::backupEnvelope"),
                ),
            },
            [
                "actual.contactCounts == (0)",
                "actual.nextBoundarySeconds == (31)",
                "actual.sampleCounts == (1)",
            ],
            "",
        ),
        (
            "usedProviderRejected",
            {
                **empty,
                "activationSeconds": (True, "(30)"),
                "reactivationSeconds": (True, "(31)"),
                "observationSeconds": (True, "(30)"),
                "observationConfiguration": (
                    False,
                    json.dumps(FIXTURES + "::backupEnvelope"),
                ),
            },
            ["actual.contactCounts == (0)"],
            "Only an unused observation provider",
        ),
        (
            "handoffAllowance",
            {
                "observationConfiguration": (
                    False,
                    json.dumps(FIXTURES + "::handoffEnvelope"),
                ),
                "trafficTrackXY": (True, "(20,0,21,0)"),
                "trafficNames": (True, '("stationary")'),
                "trafficSpeedMps": (True, "(0)"),
                "trafficClearanceM": (True, "(3)"),
                "trafficStationaryS": (True, "(100)"),
            },
            [
                "actual.contactClearanceM == (13)",
                "actual.truthClearanceM == (3)",
                "actual.providerClearanceAllowanceM == (10)",
            ],
            "",
        ),
        (
            "negativeAllowanceRejected",
            {
                "observationConfiguration": (
                    False,
                    json.dumps(FIXTURES + "::invalidAllowanceEnvelope"),
                )
            },
            ["actual.contactCounts == (0)"],
            "Nonnegative observation clearance allowance",
        ),
    ):
        configured(editor, root, name + "Inputs", PERCEPTION + "::Inputs", fields)
        external_case(
            editor,
            root,
            name,
            PERCEPTION + "::Observe",
            root + "::" + name + "Inputs",
            objectives,
            error,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "stage",
        choices=(
            "mission-interface",
            "recovery-interface",
            "perception-interface",
            "fixtures",
            "mission",
            "recovery",
            "perception",
        ),
    )
    stage = parser.parse_args().stage
    if stage.endswith("-interface"):
        owner, build = {
            "mission-interface": (MISSION, mission_interface),
            "recovery-interface": (RECOVERY, recovery_interface),
            "perception-interface": (PERCEPTION, perception_interface),
        }[stage]
        edit(owner, build)
    else:
        root, build = {
            "fixtures": (FIXTURES, fixtures),
            "mission": ("BlueDogRegressionIntegratedMission", mission_cases),
            "recovery": ("BlueDogRegressionIntegratedRecovery", recovery_cases),
            "perception": ("BlueDogRegressionIntegratedPerception", perception_cases),
        }[stage]
        package("integrated/" + stage + ".sysml", root, build)
