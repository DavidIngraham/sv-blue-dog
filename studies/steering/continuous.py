"""Bind the fixed-wing, direct-course feathering trials to the prepared live model."""

import json
from pathlib import Path
from sysml_python import execution_session
from . import reach

OUT = Path("build/analysis/continuous")


def main():
    """Rebuild installed mass properties and retain only the specified fixed fit."""
    OUT.mkdir(exist_ok=True, parents=True)
    reach.OUT = reach.old.OUT = OUT
    with execution_session():
        model = reach.e.science_model()
        cfg = reach.e.inputs(model)
        reach.prepare(model, cfg)
        keys = "beamM bladeM wingSpanM mastXM pressureSpeedMps steerageMps windStepMps waveStepFraction minimumFinishes"
        policy = {
            k: model.eval("BlueDogGorgeWaves::featherStudy." + k) for k in keys.split()
        }
    grid = json.loads((OUT / "rigs.json").read_bytes())
    grid["feather"] = policy
    grid["sources"]["studies/steering/continuous.py"] = reach.e.source(Path(__file__))
    grid["sources"]["models/configurations/gorge-waves.sysml"] = reach.e.source(
        Path("models/configurations/gorge-waves.sysml")
    )
    (fit,) = [
        a
        for a in grid.pop("candidates")
        if a["config"]["beam"] == policy["beamM"]
        and a["config"]["rudderSpan"] == policy["bladeM"]
        and a["config"]["mast"] == policy["mastXM"]
        and a["installed"]["spanM"] == policy["wingSpanM"]
    ]
    print(fit["name"], policy)
    reach.old.save("fixed.json", grid | dict(fit=fit))


if __name__ == "__main__":
    main()
