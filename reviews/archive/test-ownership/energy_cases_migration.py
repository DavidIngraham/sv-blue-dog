"""Author independent native accounting and candidate-storage mission cases."""

import argparse
import json

from authoring import case, package
from integrated_candidate_migration import configured

POLICY = "BlueDogMissionEnergy::"
MISSION = "BlueDogRegressionMissionTool"
MISSION_CASES = "BlueDogRegressionMissionEnergy"


def accounting(editor, root):
    """Cover both accounting conventions, clipping and exact reserve boundaries."""
    rows = [
        ("candidateDischarge", "CandidateRateW(10,0,1,true,.8,.5,5,1)", "-21"),
        ("zeroNetBus", "CandidateRateW(10,10,1,true,.8,.5,5,1)", "-1"),
        ("belowChargeCap", "CandidateRateW(10,12,1,true,.8,.5,5,1)", ".6"),
        ("atChargeCap", "CandidateRateW(10,16.25,1,true,.8,.5,5,1)", "4"),
        ("aboveChargeCap", "CandidateRateW(10,20,1,true,.8,.5,5,1)", "4"),
        ("harvestInhibited", "CandidateRateW(10,30,.5,false,.8,.5,5,1)", "-21"),
        ("candidateHarvest", "CandidateRateW(10,30,.5,true,.8,.5,5,1)", "3"),
        ("conceptualHarvest", "ConceptualRateW(10,30,.5,true,.8,.5)", "-8"),
        ("conceptualDark", "ConceptualRateW(10,30,.5,false,.8,.5)", "-20"),
        ("mainCapacityLimit", "MainStepWh(100,4,10,100)", "100"),
        ("mainExhaustionVisible", "MainStepWh(1,-21,3600,100)", "-20"),
        ("independentBankFloor", "WithdrawalWh(2,36,3600)", "0"),
        ("zeroInterval", "WithdrawalWh(2,36,0)", "2"),
        ("maneuverExhaustionVisible", "EventWithdrawalWh(2,3)", "-1"),
        ("standbyWithdrawal", "WithdrawalWh(20,.1,10)", "19.999722222222222"),
        ("sharedPowerLoss", 'EssentialPowerW("power_loss",false,true,8,10,.5)', "0"),
        (
            "independentPowerLoss",
            'EssentialPowerW("power_loss",true,true,8,10,.5)',
            "8",
        ),
        (
            "unplannedDriftDemand",
            'EssentialPowerW("capsize",false,false,0,10,.5)',
            "20",
        ),
    ]
    for name, invocation, expected in rows:
        owner = case(
            editor,
            root,
            name,
            "Independent synthetic energy worksheet; no installed storage or resource qualification.",
            [f"Near(actual,{expected},1e-9,0)"],
        )
        editor.add_member(
            owner,
            "attribute",
            "actual",
            type="Real",
            direction="out",
            value=POLICY + invocation,
        )
    for name, invocation, expected in (
        ("recoveryReserveEquality", "RecoveryReserveThreatened(10,9,360,10)", "true"),
        ("recoveryReserveAbove", "RecoveryReserveThreatened(10.001,9,360,10)", "false"),
        ("mainReserveEquality", "MainReserveThreatened(10,8,180,.5,10,1)", "true"),
        ("mainReserveAbove", "MainReserveThreatened(10.001,8,180,.5,10,1)", "false"),
    ):
        case(
            editor,
            root,
            name,
            "Exact control-interval reserve trigger boundary; no physical recovery proof.",
            [POLICY + invocation + " == " + expected],
        )
    for name, candidate, recovery, main, bank in (
        (
            "candidateInterval",
            "true",
            "true",
            "79.94166666666667",
            "19.999722222222222",
        ),
        (
            "conceptualInterval",
            "false",
            "true",
            "79.94444444444444",
            "19.999722222222222",
        ),
        ("absentIndependentBank", "true", "false", "79.94166666666667", "0"),
    ):
        owner = case(
            editor,
            root,
            name,
            "One native interval with separate banks and explicit absent-bank presence flag.",
            [
                f"Near(actual.mainNextWh,{main},1e-9,0)",
                f"Near(actual.recoveryNextWh,{bank},1e-9,0)",
            ],
        )
        editor.add_member(owner, "action", "actual", type=POLICY + "Advance")
        for field, value in dict(
            candidateStorage=candidate,
            storedWh="80",
            capacityWh="100",
            loadW="10",
            solarW="0",
            solarFraction="1",
            harvestPermitted="true",
            chargeEfficiency=".8",
            dischargeEfficiency=".5",
            chargeLimitW="5",
            selfLossW="1",
            intervalS="10",
            independentBankPresent=recovery,
            recoveryWh="20",
            standbyW=".1",
        ).items():
            editor.add_member(
                owner + "::actual",
                "attribute",
                field,
                direction="in",
                redefines=POLICY + "Advance::" + field,
                value=value,
            )


def mission(editor, root):
    """Own the original short candidate-storage scenario and interpolation record."""
    for name, fields in (
        (
            "storage",
            {
                "maxChargeW": ("Real", "5", False),
                "selfDischargeW": ("Real", "1", False),
            },
        ),
        (
            "performance",
            {
                "windSpeedsMps": ("Real", "(3,4)", True),
                "velocityNodeCounts": ("Integer", "(4,4)", True),
                "velocityXYMps": (
                    "Real",
                    "(1,1,1,-1,-1,1,-1,-1,1,1,1,-1,-1,1,-1,-1)",
                    True,
                ),
                "scope": (
                    "String",
                    '"Synthetic interpolation hulls; no measured vessel performance"',
                    False,
                ),
            },
        ),
    ):
        owner = root + "::" + name
        editor.add_member(root, "analysis", name)
        editor.add_member(owner, "subject", "vessel", value=MISSION + "::specimen")
        editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
        for field, (kind, value, many) in fields.items():
            editor.add_member(
                owner,
                "attribute",
                field,
                type=kind,
                direction="out",
                value=value,
                multiplicity="[*] ordered nonunique" if many else None,
            )
    fields = {
        "continueAfterAbort": (False, "true"),
        "controlPeriodSeconds": (False, "10"),
        "gateNames": (True, '("eastGate")'),
        "gateDirections": (True, "(1)"),
        "gateApproachM": (False, "20"),
        "time": (True, "(10,10/3600,10,20,0,1)"),
        "energy": (True, "(100,80,10,10,0,0,.8,.5)"),
        "dimensions": (True, "(2,.5,3)"),
        "weather": (True, "(270,7,0,36,.2,.85,0,.15,.8,.08,0,6,18,8)"),
        "angles": (True, "(0,180)"),
        "speedRatios": (True, "(0,0)"),
        "routeXY": (True, "(0,0,-100,0)"),
        "waterBoundsM": (True, "(-200,-100,100,100)"),
        "geometryGateNames": (True, '("eastGate")'),
        "gateSegmentsXY": (True, "(0,-100,0,100)"),
        "saveEvery": (False, "1"),
        "storageConfiguration": (False, json.dumps(root + "::storage")),
        "performanceConfiguration": (False, json.dumps(root + "::performance")),
    }
    configured(editor, root, "missingCoverageInputs", MISSION + "::Inputs", fields)
    owner = root + "::missingCoverage"
    editor.add_member(root, "analysis", "missingCoverage", type=MISSION + "::Run")
    editor.add_member(
        owner, "subject", "vessel", redefines="vessel", value=MISSION + "::specimen"
    )
    editor.add_member(
        owner,
        "attribute",
        "scenarioIdentity",
        direction="in",
        redefines="scenarioIdentity",
        value=json.dumps(root + "::missingCoverageInputs"),
    )
    editor.add_metadata(
        owner,
        "BlueDogRegression::Case",
        {
            "purpose": json.dumps(
                "Synthetic ten-second candidate mission: native net-bus storage accounting and independently expected unsupported-wind exposure; external convex-hull interpolation and motion integration."
            ),
            "requiresExecutionContext": "true",
        },
        name="regression",
    )
    editor.add_metadata(owner, "BlueDogRegression::IntendedUse", name="intendedUse")
    editor.add_objective(owner, "expected")
    for expression in (
        "outside_performance_coverage_seconds == 10",
        "Near(minimum_energy_wh,79.94166666666667,1e-9,0)",
    ):
        editor.add_requirement_constraint(owner + "::expected", "require", expression)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("accounting", "mission"))
    args = parser.parse_args()
    if args.stage == "accounting":
        package(
            "energy-accounting-cases.sysml",
            "BlueDogRegressionEnergyAccounting",
            accounting,
        )
    else:
        package("mission-energy-cases.sysml", MISSION_CASES, mission)
