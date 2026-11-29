"""Author shared native energy arithmetic and the scalar mission execution boundary.

The existing typed library and mission adapters share one storage equation.
All model edits use the pinned OpenSysML editor. This script never evaluates
engineering acceptance in Python and refuses to overwrite the new package.
"""

import argparse

from navigation_observation_migration import edit
from tools.boat_analysis.model.runtime import ROOT, model_files, parse_model

POLICY = "BlueDogMissionEnergy"
RATE_INPUTS = [
    ("loadW", "Real"),
    ("solarW", "Real"),
    ("solarFraction", "Real"),
    ("harvestPermitted", "Boolean"),
    ("chargeEfficiency", "Real"),
    ("dischargeEfficiency", "Real"),
    ("chargeLimitW", "Real"),
    ("selfLossW", "Real"),
]
STEP_INPUTS = [
    ("candidateStorage", "Boolean"),
    ("storedWh", "Real"),
    ("capacityWh", "Real"),
    *RATE_INPUTS,
    ("intervalS", "Real"),
    ("independentBankPresent", "Boolean"),
    ("recoveryWh", "Real"),
    ("standbyW", "Real"),
]


def library(editor):
    """Extract shared primitives without changing the existing typed interfaces."""
    root = "MarineEnergy"
    editor.add_calc_def(
        root,
        "HarvestPower",
        inputs=[
            ("enabled", "Boolean"),
            ("rawPower", "PowerValue"),
            ("efficiency", "Real"),
        ],
        return_type="PowerValue",
        return_expression="if enabled ? rawPower * efficiency else 0 [W]",
    )
    editor.add_calc_def(
        root,
        "NetBusPower",
        inputs=[("harvestPower", "PowerValue"), ("loadPower", "PowerValue")],
        return_type="PowerValue",
        return_expression="harvestPower - loadPower",
    )
    editor.add_calc_def(
        root,
        "StoragePowerRate",
        inputs=[
            ("netBusPower", "PowerValue"),
            ("chargeEfficiency", "Real"),
            ("dischargeEfficiency", "Real"),
            ("maxChargePower", "PowerValue"),
            ("selfDischargePower", "PowerValue"),
        ],
        return_type="PowerValue",
        return_expression=(
            "if netBusPower >= 0 [W] ? NumericalFunctions::min(netBusPower * chargeEfficiency / (1 [W]), maxChargePower / (1 [W])) * 1 [W] - selfDischargePower else netBusPower / dischargeEfficiency - selfDischargePower"
        ),
        doc="Single storage-rate equation for typed budget intervals and live scalar observations; positive net bus power charges subject to the declared cap, negative power incurs discharge loss, and self-discharge applies in both branches.",
    )
    editor.set_value(
        root + "::Interval::busHarvestPower",
        "HarvestPower(harvestEnabled,rawHarvestPower,harvestEfficiency)",
    )
    editor.set_value(
        root + "::Interval::netBusPower",
        "NetBusPower(busHarvestPower,budget.averagePower)",
    )
    # Replace StorageRate's body through the native workspace buffer API after
    # these declarations exist; this editor has no calculation-body edit verb.
    # Deleting/recreating it is correctly refused because existing users refer to it.


def policy(editor, root):
    """Preserve the two declared conventions and move interval/reserve rules native."""
    editor.add_import(root, "ScalarValues::*", visibility="private")
    editor.add_import(root, "SI::*", visibility="private")
    editor.add_calc_def(
        root,
        "CandidateRateW",
        inputs=RATE_INPUTS,
        return_type="Real",
        return_expression=(
            "MarineEnergy::StoragePowerRate(MarineEnergy::NetBusPower(MarineEnergy::HarvestPower(harvestPermitted,solarW*solarFraction*1 [W],1),loadW*1 [W]),chargeEfficiency,dischargeEfficiency,chargeLimitW*1 [W],selfLossW*1 [W])/(1 [W])"
        ),
        doc="Configured candidate: harvesting and demand meet on the bus before charge/discharge efficiency, the charging cap and battery self-discharge. Inputs are watts and dimensionless factors.",
    )
    editor.add_calc_def(
        root,
        "BatteryLoadW",
        inputs=[("loadW", "Real"), ("dischargeEfficiency", "Real")],
        return_type="Real",
        return_expression="-MarineEnergy::StoragePowerRate(-loadW*1 [W],1,dischargeEfficiency,0 [W],0 [W])/(1 [W])",
    )
    editor.add_calc_def(
        root,
        "ConceptualRateW",
        inputs=RATE_INPUTS[:6],
        return_type="Real",
        return_expression=(
            "MarineEnergy::HarvestPower(harvestPermitted,solarW*solarFraction*1 [W],chargeEfficiency)/(1 [W])-BatteryLoadW(loadW,dischargeEfficiency)"
        ),
        doc="Preserve the conceptual vessel's separate harvest/discharge paths. The legacy energy-vector slot named chargeEfficiency at this interface is conceptualVessel.solarEfficiency here. No charging cap or self-discharge is declared by that legacy configuration; this is not the configured candidate convention.",
    )
    definitions = [
        (
            "EventWithdrawalWh",
            [("storedWh", "Real"), ("withdrawalWh", "Real")],
            "Real",
            "storedWh-withdrawalWh",
        ),
        (
            "IntervalEnergyWh",
            [("powerW", "Real"), ("intervalS", "Real")],
            "Real",
            "powerW*intervalS/3600",
        ),
        (
            "MainStepWh",
            [
                ("storedWh", "Real"),
                ("rateW", "Real"),
                ("intervalS", "Real"),
                ("capacityWh", "Real"),
            ],
            "Real",
            "NumericalFunctions::min(capacityWh,storedWh+IntervalEnergyWh(rateW,intervalS))",
        ),
        (
            "WithdrawalWh",
            [("storedWh", "Real"), ("powerW", "Real"), ("intervalS", "Real")],
            "Real",
            "NumericalFunctions::max(0,storedWh-IntervalEnergyWh(powerW,intervalS))",
        ),
        (
            "RecoveryReserveThreatened",
            [
                ("storedWh", "Real"),
                ("reserveWh", "Real"),
                ("standbyW", "Real"),
                ("controlPeriodS", "Real"),
            ],
            "Boolean",
            "storedWh <= reserveWh+IntervalEnergyWh(standbyW,controlPeriodS)",
        ),
        (
            "MainReserveThreatened",
            [
                ("storedWh", "Real"),
                ("reserveWh", "Real"),
                ("loadW", "Real"),
                ("dischargeEfficiency", "Real"),
                ("controlPeriodS", "Real"),
                ("maneuverWh", "Real"),
            ],
            "Boolean",
            "storedWh <= reserveWh+IntervalEnergyWh(BatteryLoadW(loadW,dischargeEfficiency),controlPeriodS)+maneuverWh",
        ),
        (
            "EssentialPowerW",
            [
                ("cause", "String"),
                ("independentActive", "Boolean"),
                ("recoveryPlannerPresent", "Boolean"),
                ("recoveryEssentialW", "Real"),
                ("loadW", "Real"),
                ("dischargeEfficiency", "Real"),
            ],
            "Real",
            'if cause == "power_loss" and not independentActive ? 0 else if recoveryPlannerPresent ? recoveryEssentialW else BatteryLoadW(loadW,dischargeEfficiency)',
        ),
    ]
    for name, inputs, kind, expression in definitions:
        editor.add_calc_def(
            root, name, inputs=inputs, return_type=kind, return_expression=expression
        )
    owner = root + "::Advance"
    editor.add_action_def(
        root,
        "Advance",
        inputs=STEP_INPUTS,
        outputs=[
            ("netRateW", "Real"),
            ("mainNextWh", "Real"),
            ("recoveryNextWh", "Real"),
        ],
        doc="One piecewise-constant numerical interval, supplied by the external integrator. Main storage is capped at capacity but may report negative energy; independent recovery withdrawal floors at zero. recoveryNextWh is meaningful only when independentBankPresent; its absent-bank placeholder is zero. Powers are W, energy Wh and interval seconds. No physical battery validation, solar availability or reserve sufficiency is implied.",
    )
    editor.add_first(owner, "start")
    editor.add_then(owner, action="account")
    rate_args = ",".join(name for name, _ in RATE_INPUTS)
    legacy_args = ",".join(name for name, _ in RATE_INPUTS[:6])
    for index, (field, expression) in enumerate(
        [
            (
                "netRateW",
                f"if candidateStorage ? CandidateRateW({rate_args}) else ConceptualRateW({legacy_args})",
            ),
            ("mainNextWh", "MainStepWh(storedWh,netRateW,intervalS,capacityWh)"),
            (
                "recoveryNextWh",
                "if independentBankPresent ? WithdrawalWh(recoveryWh,standbyW,intervalS) else 0",
            ),
        ]
    ):
        editor.add_assign(owner + "::account", field, expression, then=index > 0)
    editor.add_then(owner, ref="done")
    editor.add_member(root, "action", "accounting", type=owner)
    editor.add_allocation(
        root,
        root + "::accounting",
        "BlueDogArchitectureLogical::vessel.energy",
        name="energyAccounting",
    )
    editor.add_comment(
        root,
        "The virtual mission uses current supplied bus demand, resource observations and independently configured bank allocation. Reserve trigger allowances preserve the existing control-interval and maneuver hypotheses; they do not demonstrate installed peak capability or accepted recovery energy. The typed sustained-operation study and the live candidate both call MarineEnergy::StoragePowerRate.",
        name="scope",
        about=[
            owner,
            "BlueDogRequirements::recoveryEnergy",
            "BlueDogRequirementsEnergy::sustainedReserveProtection",
            "BlueDogAnalysisEnergy::SustainedOperation",
        ],
    )


def production():
    """Create the mission energy package through the native editor."""
    path = ROOT / "models/analyses/mission-energy.sysml"
    if path.exists():
        raise ValueError(f"Refusing to overwrite {path}")
    sources = (
        (str(path), ""),
        *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
    )
    editor = parse_model(sources, strict=True).edit()
    editor.add_package(
        "",
        POLICY,
        doc="Executable energy accounting for virtual mission configurations. Uses the shared typed library equation and preserves separately declared conceptual-vessel and configured-candidate conventions. External software supplies time intervals, environmental observations, numerical motion and serializable state; this model owns deterministic energy and reserve arithmetic.",
    )
    policy(editor, POLICY)
    result = editor.apply()
    documents = {d.name: d.content for d in result.documents}
    assert set(documents) == {str(path)}, documents.keys()
    path.write_text(documents[str(path)], encoding="utf-8")
    print("Authored", path.relative_to(ROOT))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("library", "production"))
    args = parser.parse_args()
    if args.stage == "library":
        edit("MarineEnergy", library)
    else:
        production()
