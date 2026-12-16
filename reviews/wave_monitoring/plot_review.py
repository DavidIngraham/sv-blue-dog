"""Render the archived comparison with legible twelve-category labels.

The campaign's original figure remains immutable. This presentation-only render
uses the same maintained plot function and verified CSV, with smaller tick text.
"""

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt

from reviews.wave_monitoring.summarize import read
from tools.boat_analysis.mission.wave_monitoring_plot import comparison_plot
from tools.boat_analysis.model.runtime import ROOT


def main():
    """Write PNG/SVG and a receipt tying presentation to the archived numerical table."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    style = {"font.size": 9, "xtick.labelsize": 6.5}
    with plt.rc_context(style):
        comparison_plot(read(args.campaign), args.output)
    paths = [
        args.campaign / "summary.csv",
        ROOT / "tools/boat_analysis/mission/wave_monitoring_plot.py",
        Path(__file__),
        *args.output.glob("operating-comparison.*"),
    ]
    receipt = {
        "style": style,
        "files": {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    }
    (args.output / "presentation.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
