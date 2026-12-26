"""Prepare the follow-up with speed trend and adverse stern immersion."""

import json
from pathlib import Path

from sysml_python import execution_session

from . import assist
from .reach import e, old

OUT = Path("build/analysis/assist-flow")


def main():
    """Evaluate the current fitted geometry and the model-defined decay time."""
    assist.OUT = OUT
    assist.main()
    grid = json.loads((OUT / "fixed.json").read_bytes())
    with execution_session():
        model = e.science_model()
        grid["assist"]["flowLeadS"] = model.eval(
            "BlueDogGorgeWaves::flowStudy.flowLeadS"
        )
    assert grid["assist"]["flowLeadS"] == grid["reach"]["leadS"]
    grid["sources"]["studies/steering/assist_flow.py"] = e.source(Path(__file__))
    old.save("fixed.json", grid)
    print(grid["assist"])


if __name__ == "__main__":
    main()
