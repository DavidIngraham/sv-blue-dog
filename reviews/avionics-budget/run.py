"""Record component power, energy chronology and recovery-exempt native checks.

All equations, equipment selection and objectives execute in SysML. Python saves
the outputs and their source identity; this is not a sizing search or installed
hardware acceptance. Run after the repository's pinned native preparation.
"""

import json
from time import monotonic

import numpy as np

from tools.boat_analysis.evidence.records import source_hashes
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    ROOT,
    load_model,
    numerical_value,
    scalar_outputs,
    source_files,
)
from tools.boat_analysis.model.vessel import CoupledModel
from tools.boat_analysis.optimization.installation import assess_installation


def main():
    """Write current native outputs, verdicts and provenance without expected values."""
    started = monotonic()
    model = load_model(
        (*source_files(), ROOT / "reviews/no-powered-recovery/study.sysml")
    )
    groups = {
        "BlueDogAnalysisInstalledEquipment": ("Budgets",),
        "BlueDogAnalysisAvionicsPower": (
            "CurrentNight",
            "CurrentDay",
            "TargetNight",
            "TargetDay",
            "BusyNight",
        ),
        "BlueDogAnalysisInstallationClosure": ("IC01", "NR01", "ReferenceLamp"),
        "BlueDogAnalysisEquipmentAccounting": ("RecoveryExemption",),
        "BlueDogAnalysisConfigurationMass": ("IC01", "IC03", "NR01"),
        "BlueDogAnalysisConfigurationEnergy": (
            "IC01",
            "IC03Sun",
            "IC03NoHarvest",
            "IC01AllLights",
            "NR01",
            "EfficientTarget",
            "NR01RestrictedVisibility",
        ),
        "BlueDogReviewNoPoweredRecovery": ("Inputs",),
    }
    cases = {}
    for package, names in groups.items():
        for name in names:
            qualified = package + "::" + name
            result = model.run_analysis(qualified)
            cases[qualified] = dict(
                outputs=numerical_value(
                    scalar_outputs(model, qualified, result.outputs)
                ),
                satisfied=result.satisfied,
                verdicts=[v.explain() for v in result.verdicts],
                diagnostics=[str(d) for d in result.diagnostics],
            )
            print(qualified, result.satisfied, flush=True)
    # Exercise the same parameter boundary used by the numerical search, against
    # the independent native analysis case. No expected component masses live here.
    inputs = cases["BlueDogReviewNoPoweredRecovery::Inputs"]["outputs"]
    coupled = CoupledModel()
    coupled.parameters = np.asarray(inputs["parameters"])
    _, mass, _, _ = coupled.configuration(inputs["initialDesign"], 0, resolution=16)
    native_mass = cases["BlueDogAnalysisConfigurationMass::NR01"]["outputs"][
        "totalMassKg"
    ]
    adapter_check = dict(
        adapterMassKg=float(mass["totalMass"]),
        nativeMassKg=native_mass,
        matches=bool(
            np.isclose(mass["totalMass"], native_mass, rtol=1e-12, atol=1e-12)
        ),
        scope="Search input parameter binding and compiled/native mass parity at unchanged geometry; no sailing equilibrium or geometry optimization",
    )
    if not adapter_check["matches"]:
        raise ValueError(
            f"NR-01 search adapter disagrees with native mass: {adapter_check}"
        )
    # IC-01's ordinary mission adapter must carry the selected pack specific
    # energy as well as fixed mass and power. Compare that public input path to
    # the independent native mass case, without reconstructing its budget here.
    from tools.boat_analysis.mission.integrated_sizing import named_configuration

    configured, design = named_configuration()
    coupled = CoupledModel()
    for key, value in zip(
        configured["parameterNames"], configured["parameterValues"], strict=True
    ):
        coupled.parameters[coupled.c["parameterNames"].index(key)] = value
    vector = [design[key] for key in coupled.c["designNames"]]
    _, integrated_mass, _, _ = coupled.configuration(vector, 0, resolution=16)
    native_integrated_mass = cases["BlueDogAnalysisConfigurationMass::IC01"]["outputs"][
        "totalMassKg"
    ]
    integrated_adapter_check = dict(
        adapterMassKg=float(integrated_mass["totalMass"]),
        nativeMassKg=native_integrated_mass,
        matches=bool(
            np.isclose(
                integrated_mass["totalMass"],
                native_integrated_mass,
                rtol=1e-12,
                atol=1e-12,
            )
        ),
        scope="Public IC-01 mission input adapter and compiled/native mass parity; no sailing or physical installation claim",
    )
    if not integrated_adapter_check["matches"]:
        raise ValueError(f"IC-01 mass input mismatch: {integrated_adapter_check}")
    report = dict(
        modelHash=model.hash,
        runtimeRevision=REVISION,
        sourceHashes=source_hashes(
            [
                "reviews/no-powered-recovery/study.sysml",
                "reviews/avionics-budget/run.py",
                "evidence/sensing/2026-11-29-installation/sources.json",
            ]
        ),
        elapsedSeconds=monotonic() - started,
        cases=cases,
        searchAdapterCheck=adapter_check,
        integratedAdapterCheck=integrated_adapter_check,
        searchAdmission={
            context: {
                mode: assess_installation(context, allocation_study=conditional)
                for mode, conditional in (
                    ("installation", False),
                    ("allocationStudy", True),
                )
            }
            for context in ("Reference", "IC01", "NR01")
        },
        scope="Selected installation engineering estimates and model consistency; no measured pipeline power, new optimized geometry or physical qualification",
    )
    output = ROOT / "build/analysis/avionics-budget/results.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(output, flush=True)


if __name__ == "__main__":
    main()
