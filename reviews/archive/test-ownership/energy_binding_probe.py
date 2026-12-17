"""Author and probe native mission energy adapters with the pinned editor.

The typed library owns storage efficiency, charging limits and self-discharge.
Scalar adapters preserve the simulator's watt/Wh/second interfaces without
reimplementing the library equation. Prototype sources stay outside the model.
"""

import argparse
import json

from tools.boat_analysis.model.runtime import (
    ROOT,
    model_files,
    numerical_value,
    parse_model,
)


def storage_adapter(editor, root, *, analysis=False):
    """Bind scalar watt observations to the existing typed storage calculation."""
    editor.add_import(root, "ScalarValues::*", visibility="private")
    editor.add_import(root, "SI::*", visibility="private")
    owner = root + "::StorageRateW"
    inputs = [
        ("loadW", "Real"),
        ("solarW", "Real"),
        ("solarFraction", "Real"),
        ("harvestPermitted", "Boolean"),
        ("chargeEfficiency", "Real"),
        ("dischargeEfficiency", "Real"),
        ("chargeLimitW", "Real"),
        ("selfLossW", "Real"),
    ]
    expression = "MarineEnergy::StorageRate(observedInterval,storage)/(1 [W])"
    if analysis:
        editor.add_member(root, "part", "specimen")
        editor.add_member(root, "analysis def", "StorageRateW")
        editor.add_member(owner, "subject", "installation", value=root + "::specimen")
        for name, kind in inputs:
            editor.add_member(owner, "attribute", name, type=kind, direction="in")
        editor.add_member(
            owner, "attribute", "rateW", type="Real", direction="out", value=expression
        )
    else:
        editor.add_calc_def(
            root,
            "StorageRateW",
            inputs=inputs,
            return_type="Real",
            return_expression=expression,
            doc="Scalar watts interface to the authoritative typed storage-rate calculation. This projection does not establish battery validity, installed capacity or peak capability.",
        )
    editor.add_member(owner, "part", "demandBudget", type="MarineEnergy::LoadBudget")
    editor.add_member(
        owner + "::demandBudget",
        "part",
        "observedLoad",
        redefines="MarineEnergy::LoadBudget::loads",
        multiplicity="[1]",
    )
    for field, expression in (
        ("label", '"Observed aggregate bus demand"'),
        ("activePower", "loadW * 1 [W]"),
        ("idlePower", "loadW * 1 [W]"),
        ("activeFraction", "1"),
        ("conversionEfficiency", "1"),
        ("uncertaintyFactor", "1"),
    ):
        editor.add_member(
            owner + "::demandBudget::observedLoad",
            "attribute",
            field,
            redefines="MarineEnergy::ElectricalLoad::" + field,
            value=expression,
        )
    editor.add_member(owner, "part", "observedInterval", type="MarineEnergy::Interval")
    editor.add_member(
        owner + "::observedInterval",
        "ref",
        "budget",
        redefines="MarineEnergy::Interval::budget",
        value="demandBudget",
    )
    for field, expression in (
        ("rawHarvestPower", "solarW * solarFraction * 1 [W]"),
        ("harvestEnabled", "harvestPermitted"),
        ("harvestEfficiency", "1"),
    ):
        editor.add_member(
            owner + "::observedInterval",
            "attribute",
            field,
            redefines="MarineEnergy::Interval::" + field,
            value=expression,
        )
    editor.add_member(owner, "part", "storage", type="MarineEnergy::Battery")
    for field, expression in (
        ("chargeEfficiency", "StorageRateW::chargeEfficiency"),
        ("dischargeEfficiency", "StorageRateW::dischargeEfficiency"),
        ("maxChargePower", "chargeLimitW * 1 [W]"),
        ("selfDischargePower", "selfLossW * 1 [W]"),
    ):
        editor.add_member(
            owner + "::storage",
            "attribute",
            field,
            redefines="MarineEnergy::Battery::" + field,
            value=expression,
        )


def prototype(*, analysis=False):
    """Exercise typed local parts and scalar binding without editing model sources."""
    path = ROOT / "reviews/test-ownership/energy-adapter-probe.sysml"
    sources = (
        (str(path), ""),
        *((str(p), p.read_text(encoding="utf-8")) for p in model_files()),
    )
    editor = parse_model(sources, strict=True).edit()
    root = "BlueDogMissionEnergyProbe"
    editor.add_package("", root)
    storage_adapter(editor, root, analysis=analysis)
    result = editor.apply()
    documents = {d.name: d.content for d in result.documents}
    assert set(documents) == {str(path)}, documents.keys()
    path.write_text(documents[str(path)], encoding="utf-8")
    model = parse_model(((str(path), documents[str(path)]), *sources[1:]), strict=True)
    results = []
    for inputs in ([10, 0, 1, True, 0.8, 0.5, 5, 1], [10, 20, 1, True, 0.8, 0.5, 5, 1]):
        if analysis:
            result = model.run_analysis(root + "::StorageRateW", arguments=inputs)
            value = numerical_value(result.outputs)
        else:
            value = numerical_value(
                model.calc(root + "::StorageRateW", arguments=inputs).value
            )
        results.append(dict(inputs=inputs, result=value))
    print(json.dumps(dict(modelHash=model.hash, observations=results), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("prototype", "prototype-analysis"))
    args = parser.parse_args()
    prototype(analysis=args.stage == "prototype-analysis")
