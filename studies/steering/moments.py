"""Prepare the installed moment forecast comparison under the flow study."""

import json
from pathlib import Path

from sysml_python import execution_session

from . import assist_flow
from .reach import e, old

OUT = Path("build/analysis/moments")


def main():
    """Rebuild the fit and bind the finite rudder lift slope per radian."""
    assist_flow.OUT = OUT
    assist_flow.main()
    grid = json.loads((OUT / "fixed.json").read_bytes())
    with execution_session():
        grid["bladeSlope"] = e.science_model().eval(
            "BlueDogGorgeWaves::momentStudy.bladeSlope"
        )
    grid["sources"]["studies/steering/moments.py"] = e.source(Path(__file__))
    old.save("fixed.json", grid)
    print(grid["bladeSlope"])


if __name__ == "__main__":
    main()
