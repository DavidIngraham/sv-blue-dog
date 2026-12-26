"""Prepare the compact fixed-wing load and the steerage experiment from SysML."""

import json
from pathlib import Path

from sysml_python import execution_session
from . import continuous
from .reach import e, old

OUT = Path("build/analysis/steerage")


def main():
    """Reuse the current compact equilibrium and load steering and yaw limits."""
    continuous.OUT = OUT
    continuous.main()
    grid = json.loads((OUT / "fixed.json").read_bytes())
    with execution_session():
        model = e.science_model()
        grid["yaw"] = {
            k: model.eval("BlueDogGorgeWaves::yawStudy." + k)
            for k in ("workLimitJ", "turnRateRadS")
        }
        grid["minimumMps"] = model.eval("BlueDogGorgeWaves::steerageStudy.minimumMps")
        assert grid["minimumMps"] == grid["feather"]["steerageMps"]
    grid["sources"]["studies/steering/steerage.py"] = e.source(Path(__file__))
    old.save("fixed.json", grid)
    print(grid["yaw"])


if __name__ == "__main__":
    main()
