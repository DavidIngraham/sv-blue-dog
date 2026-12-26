"""Bind the experimental sail assistance to the same fixed-wing progress trial."""

import json
from pathlib import Path

from sysml_python import execution_session

from . import progress
from .reach import e, old

OUT = Path("build/analysis/assist")


def main():
    """Recompute the installation and load the turn cost and helm response."""
    progress.OUT = OUT
    progress.main()
    grid = json.loads((OUT / "fixed.json").read_bytes())
    with execution_session():
        model = e.science_model()
        grid["assist"] = {
            key: model.eval("BlueDogGorgeWaves::assistStudy." + key)
            for key in ("headingRad", "steeringGain", "assistWeight")
        }
    assert grid["assist"]["headingRad"] == grid["progress"]["headingRad"]
    grid["sources"]["studies/steering/assist.py"] = e.source(Path(__file__))
    old.save("fixed.json", grid)
    print(grid["assist"])


if __name__ == "__main__":
    main()
