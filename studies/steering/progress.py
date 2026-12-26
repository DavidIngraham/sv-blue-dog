"""Prepare fixed-wing geometry and the progress and measurement settings."""

import json
from pathlib import Path

from sysml_python import execution_session

from . import steerage
from .reach import e, old

OUT = Path("build/analysis/progress")


def main():
    """Evaluate the matched steering pilot and load the new SysML diagnostics."""
    steerage.OUT = OUT
    steerage.main()
    grid = json.loads((OUT / "fixed.json").read_bytes())
    with execution_session():
        model = e.science_model()
        grid["progress"] = {
            key: model.eval("BlueDogGorgeWaves::progressStudy." + key)
            for key in (
                "normalS",
                "limitS",
                "windowS",
                "gainRad",
                "observeS",
                "headingRad",
                "heelRad",
                "holdS",
            )
        }
    grid["sources"]["studies/steering/progress.py"] = e.source(Path(__file__))
    old.save("fixed.json", grid)
    print(grid["progress"])


if __name__ == "__main__":
    main()
