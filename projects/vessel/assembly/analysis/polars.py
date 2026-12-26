"""Solve only the selected crescent shape on the live H1 planform."""

import argparse
from pathlib import Path
from sysml_python import execution_session
from tools.boat_analysis import wing_feedback
from tools.boat_analysis.geometry import science_hull
from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis.optimization import wing_grid


def plan():
    """Keep the native shape, solver settings and provenance, replacing area and aspect."""
    parent, _ = science_hull.baseline()
    candidate = analysis_values(wing_feedback.CANDIDATE)
    grid = wing_grid.plan()
    keys = ("scale", "thickness", "edgeRadius")
    (panel,) = [p for p in grid["panels"] if all(p[k] == candidate[k] for k in keys)]
    grid["panels"] = [panel | dict(area=parent["sail"], aspect=parent["aspect"])]
    return grid


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    with execution_session():
        wing_grid.solve(parser.parse_args().output, 1, study_plan=plan())
