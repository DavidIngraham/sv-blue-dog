"""Challenge the frozen trial at two other mast stations and across pitch.

This is a post-selection sensitivity, excluded from the search. Preserve all
other dimensions. Compare only the sealed static branch and two hypothetical
shaft moving powers. Do not substitute this estimate into the mission budget.
"""

from pathlib import Path
import argparse
import json
import math

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.evidence.records import source_hashes, validate
from tools.boat_analysis.model.hydrostatic_mesh import (
    equilibrium,
    free_pitch_equilibrium,
)
from tools.boat_analysis.model.runtime import (
    load_model,
    numerical_value,
    analysis_values,
)
from tools.boat_analysis.optimization import wing, rig


def pitch_branches(model, design, recovery):
    """Resolve pitch torque at one-degree intervals on each failed sealed pose.

    Compare the ordinary root search with a denser scan over the same angular
    range. Retain signed torque in N m with heave rebalanced at each pitch.
    Distinguish a falling zero crossing from an unstable rising one. A tangency
    or an unresolved pair of crossings can still be missed.
    """
    branches = []
    angles = list(range(-85, 86))
    for pose in recovery["points"]:
        if pose["stable"]:
            continue
        bodies, m, _, _ = model.configuration(
            design, math.radians(pose["trim"]), resolution=recovery["resolution"]
        )
        args = (
            model.hydro,
            bodies,
            [m[k] for k in ("cgX", "cgY", "cgZ")],
            m["totalMass"],
            pose["heel"],
        )
        rho = model.assumptions.waterDensity
        nominal = free_pitch_equilibrium(*args, density=rho)
        if not math.isclose(nominal["pitch_deg"], pose["pitch"], abs_tol=1e-6):
            raise ValueError("Changed pitch solution")
        torques = [
            equilibrium(*args, a, density=rho)["pitch_torque_Nm"] for a in angles
        ]
        crossings = [
            dict(startDeg=a, endDeg=a + 1, stable=before > after)
            for a, before, after in zip(
                angles[:-1], torques[:-1], torques[1:], strict=True
            )
            if (before <= 0 < after) or (before >= 0 > after)
        ]
        branches.append(
            dict(
                trimDeg=pose["trim"],
                heelDeg=pose["heel"],
                pitchDeg=pose["pitch"],
                stableRootsDeg=nominal["pitch_stable_branches_deg"],
                crossings=crossings,
                torqueNm=torques,
            )
        )
    return dict(pitchDeg=angles, poses=branches)


@execution_session()
def run(folder):
    """Use the actual selection and existing native geometry and power contracts."""
    study = json.loads((folder / "study.json").read_text())
    selection = folder / "wing.json"
    c = loop.configuration()
    selected = wing.selected(selection, c, False)
    w = study["inputs"]
    frozen = study["options"][str(study["leader"])]
    if selected != dict(rig=frozen["rig"], section=frozen["profiles"][0]):
        raise ValueError("Study and selection do not match")
    h = selected["section"]["installation"]
    model = wing.vessel(w, h["edgeRadius"], h["shaftY"])
    p = model.assumptions
    src = source_hashes(
        [
            Path(__file__).resolve(),
            selection.resolve(),
            (folder / "study.json").resolve(),
        ]
    )
    data = dict(
        sources=src,
        runtime=study["provenance"]["runtime"],
        id=study["leader"],
        pitchCheck=pitch_branches(
            model, frozen["design"], study["refinedRecovery"][str(study["leader"])]
        ),
        stations={},
        drivePowerW={},
    )
    for rate in (h["rate"], w["driveRate"]):
        args = [
            h["rating"],
            rate,
            p.motorEfficiency,
            p.gearboxEfficiency,
            p.wingNoLoadW,
            p.wingControllerW,
            p.wingMotorHoldingW,
            p.wingMoveFraction,
            p.wingHoldingFraction,
        ]
        watts = (
            load_model()
            .calc("EnergyActuationCalculations::DrivePower", arguments=args)
            .value
        )
        data["drivePowerW"][str(rate)] = dict(
            inputs=args, averagePeakMoving=numerical_value(watts)
        )
    assert 0 in analysis_values(rig.TRIAL)["mastGrid"]
    for name, x in [("midships", 0.0), ("inherited", c["mast"])]:
        updated = list(frozen["design"])
        updated[model.c["designNames"].index("mast_x_fraction")] = x / c["length"]
        _, mass, _, _ = model.configuration(updated, 0.0, resolution=8)
        if not math.isclose(mass["totalMass"], h["mass"], rel_tol=1e-5):
            raise ValueError("Unexpected mass change")
        candidate = frozen | dict(design=updated)
        check = wing.recover(w, candidate, resolution=16)
        data["stations"][name] = dict(mast=x, cgX=mass["cgX"], sealed=check)
        print(name, check["passed"], flush=True)
    validate(src)
    loop.write(folder / "station-check.json", data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    run(parser.parse_args().folder)
