"""Compare upright hydrostatics for preserved IC-01 and an explicit sizing trial.

The existing mesh integration and native hydrostatic balance solve waterline and
pitch. This report adds no buoyancy equations or acceptance rules. Coordinates
and waterlines are metres; mass is kg and trim is degrees. This is an upright
static comparison, not a dynamic capsize or seakeeping prediction.
"""

import argparse
import json

import numpy as np

from tools.boat_analysis.evidence.records import (
    digest,
    run_record,
    source_hashes,
    validate,
)
from tools.boat_analysis.generated import Passage, concept
from tools.boat_analysis.model.hydrostatic_mesh import free_pitch_equilibrium
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import ROOT, load_model
from tools.boat_analysis.model.vessel import CoupledModel


def main():
    """Solve both supplied configurations and save their exact inputs and results."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trial", help="Completed review sizing receipt")
    args = parser.parse_args()
    trial_path = ROOT / args.trial
    before_path = ROOT / "evidence/runs/2026-11-29-avoidance-budget/before.json"
    trial = json.loads(trial_path.read_text())
    before = json.loads(before_path.read_text())["allocation"]
    old_design = dict(zip(before["designNames"], before["designValues"], strict=True))
    model = CoupledModel()
    model.parameters = np.array(
        [trial["replay"]["parameters"][name] for name in model.c["parameterNames"]]
    )
    hashes = source_hashes(
        [
            "reviews/avoidance-budget/geometry.py",
            "tools/boat_analysis/model/hydrostatic_mesh.py",
            "tools/boat_analysis/geometry/hydro.py",
            "tools/boat_analysis/model/vessel.py",
        ]
    )
    results = {}
    for name, design in (("before", old_design), ("trial", trial["design"])):
        vector = [design[key] for key in model.c["designNames"]]
        bodies, mass, _, _ = model.configuration(vector, 0, resolution=16)
        state = free_pitch_equilibrium(
            model.hydro,
            bodies,
            [mass["cgX"], mass["cgY"], mass["cgZ"]],
            mass["totalMass"],
            0,
            density=model.parameters[model.c["parameterNames"].index("waterDensity")],
        )
        results[name] = {"design": design, "mass": mass, "upright": state}
    validate(hashes)
    baseline = run_record(
        ROOT / "evidence/runs/2026-10-15-integrated-candidate", "integrated-sizing.json"
    )
    held_exposure = concept(
        design=[trial["design"][key] for key in model.c["designNames"]],
        mass=trial["mass"],
        geometry=trial["geometry"],
        passage=Passage(
            duration_h=baseline["replay"]["westerlyRoute"][5],
            averagePower_W=max(
                row["outputs"]["averagePower"] for row in trial["replay"]["cases"]
            ),
        ),
    ).to_mapping()
    report = {
        "runtimeRevision": REVISION,
        "modelHash": load_model().hash,
        "sourceHashes": hashes,
        "trialHash": digest(trial_path),
        "beforeHash": digest(before_path),
        "results": results,
        "heldPriorPassageConcept": held_exposure,
        "heldPassageSource": "evidence/runs/2026-10-15-integrated-candidate/integrated-sizing.json",
    }
    output = ROOT / "build/analysis/avoidance-budget/upright.json"
    output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                name: {
                    "massKg": value["mass"]["totalMass"],
                    "upright": value["upright"],
                }
                for name, value in results.items()
            }
        )
    )


if __name__ == "__main__":
    main()
