"""Fixed-design sensitivity and sealed-wing recovery diagnostics for a candidate."""

import argparse
import json
from pathlib import Path
import numpy as np
from .search import Problem
from ..generated import Passage
from ..model.runtime import ROOT
from ..evidence.records import validate, source_hashes
from tools.boat_analysis.model.hydrostatic_mesh import free_pitch_equilibrium


def assess(candidate, destination=None):
    """Evaluate fixed-design sensitivities from a candidate file and write their report.

    The destination defaults to build/analysis. Results document assumptions and
    static limitations; they do not certify the candidate."""
    candidate = Path(candidate).resolve()
    record = json.loads(candidate.read_text())
    validate(record["sourceHashes"])
    hashes = {
        **record["sourceHashes"],
        **source_hashes(
            [
                candidate.relative_to(ROOT).as_posix(),
                "tools/boat_analysis/optimization/credibility.py",
            ]
        ),
    }
    p = Problem()
    z = np.array(record["smallestFeasibleZ"])
    r = p.evaluate(z)
    if not p.feasible(z):
        raise ValueError("Candidate fails current nominal screens")
    sensitivities = []
    nominal = p.context["conceptPolicy"]
    for index, name in enumerate(
        [
            "durationMultiplier",
            "delayHours",
            "batteryInstalledWhM3",
            "equipmentInstalledKgM3",
            "usableHullVolumeFraction",
        ]
    ):
        for value in p.context["conceptSensitivity"][name]:
            policy = list(nominal)
            policy[index] = value
            _, m, g, _ = p.model.configuration(r["design"], 0, resolution=12)
            result = p.concept(
                design=r["design"],
                mass=m,
                geometry=g,
                passage=Passage(
                    duration_h=r["westerlyRoute"][5],
                    averagePower_W=max(row["averagePower"] for row in r["rows"]),
                ),
                policy=policy,
            )
            sensitivities.append(dict(parameter=name, value=value, **result))
    aspect = []
    original = p.context["structure"][10]
    _, m, g, _ = p.model.configuration(r["design"], 0, resolution=12)
    loads = [
        max(row[n] for row in r["rows"])
        for n in ["wingResultant", "keelResultant", "rudderResultant"]
    ]
    for ratio in p.context["conceptSensitivity"]["minimumUnderwaterAspectRatio"]:
        p.context["structure"][10] = ratio
        margins = p.structure(
            design=r["design"],
            parameters=p.model.parameters,
            mass=m,
            geometry=g,
            loads=loads,
            waterline=0.0,
            structure=p.context["structure"],
        )
        aspect.append(
            dict(
                minimumAspectRatio=ratio,
                keel=margins["keelAspectMargin"],
                rudder=margins["rudderAspectMargin"],
            )
        )
    p.context["structure"][10] = original
    # Reuse the model's declared construction sensitivity at fixed geometry.
    from ..evidence.records import input_record

    uncertainty = input_record("coupled-uncertainty-inputs.json")
    hashes.update(source_hashes(["build/analysis/coupled-uncertainty-inputs.json"]))
    parameters = np.array(uncertainty["values"]["construction"])
    bodies, construction_mass, construction_geometry, _ = p.model.configuration(
        r["design"], 0, resolution=12
    )
    construction = p.structure(
        design=r["design"],
        parameters=parameters,
        mass=construction_mass,
        geometry=construction_geometry,
        loads=loads,
        waterline=0.0,
    )
    # Only material stiffness/strength margins are interpreted here; mass and
    # changed sailing equilibria require a fully re-solved uncertainty replay.
    material = {
        n: v for n, v in construction.items() if "Stress" in n or "Deflection" in n
    }
    bounds = [
        dict(
            parameter=name,
            value=float(r["design"][i]),
            lower=float(p.lo[i]),
            upper=float(p.hi[i]),
        )
        for i, name in enumerate(p.model.c["designNames"])
        if min(z[i], 1 - z[i]) < 1e-4
    ]
    recovery = []
    for trim in p.context["recoveryTrims"]:
        bodies, m, _, _ = p.model.configuration(
            r["design"], np.deg2rad(trim), resolution=16
        )
        for heel in p.context["conceptSensitivity"]["recoveryProbeHeels"]:
            try:
                state = free_pitch_equilibrium(
                    p.model.hydro,
                    bodies,
                    [m["cgX"], m["cgY"], m["cgZ"]],
                    m["totalMass"],
                    heel,
                    density=p.model.parameters[31],
                )
                recovery.append(dict(trimDeg=trim, **state))
            except ValueError as error:
                recovery.append(dict(trimDeg=trim, heel_deg=heel, error=str(error)))
        print("Recovery trim", trim, "complete", flush=True)
    validate(hashes)
    result = dict(
        sourceHashes=hashes,
        qualified=False,
        concept=r["concept"],
        sensitivity=sensitivities,
        aspectSensitivity=aspect,
        constructionMaterialMargins=material,
        nearSearchBounds=bounds,
        sealedRecovery=recovery,
        scope="Fixed-design one-at-a-time allocation sensitivity and sparse free-pitch static recovery. No reoptimization, dynamic recovery or physical qualification.",
    )
    destination = Path(destination or ROOT / "build/analysis/concept-credibility.json")
    destination.write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    assess(args.candidate, args.output)
