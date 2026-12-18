"""Export the SC-01 sail hull grid and passage cases for the article illustrations."""

import json
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

from tools.boat_analysis import science
from tools.boat_analysis.geometry import science_hull as hull


def render(target: Path):
    """Write model-stamped H1 profiles in metres, plus independent mission screens.

    Each profile follows the study's vertical interpolant and contains rows of
    height, stern, bow and full width. The browser draws these precomputed cases
    without predicting passage speed from hull shape or extrapolating a fit.
    """
    base, provenance = hull.baseline()
    report = science.report()
    if any(report[key] != provenance[key] for key in ("runtime", "sources")):
        raise ValueError("Campaign and hull need the same model snapshot")
    rows = []
    for case in hull.grid(base):
        p = hull.variant(base, case["index"])
        stations = hull.stations(hull.dimensions(p))
        lines = PchipInterpolator(stations[:, 0], stations[:, 1:])
        water = stations[0, 0] + case["draftM"]
        heights = np.unique(
            np.r_[
                stations[:, 0], water, np.linspace(stations[0, 0], stations[-1, 0], 80)
            ]
        )
        rows.append(
            dict(
                **case,
                water=water,
                profile=np.column_stack((heights, lines(heights))).round(6).tolist(),
            )
        )
    model = science.science_model()
    for name, journey in report["self_deployment"].items():
        journey["current"] = model.eval(f"BlueDogSciencePassage::{name}.current")
    data = dict(
        configuration=report["configuration"],
        provenance=provenance,
        status=report["status"],
        hulls=rows,
        lab=dict(
            labX=base["labX"],
            labLength=base["labLength"],
            dryFloor=model.eval("BlueDogScience::vessel.chassis.dryLabFloor"),
            **{
                key: model.eval("BlueDogScience::vessel.labCarrier.fairing." + key)
                for key in ("centreX", "centreZ", "length", "height", "opticSide")
            },
        ),
        passages=report["self_deployment"],
        intervalHours=model.eval("BlueDogSciencePassage::probe.intervalHours"),
    )
    target.write_text(json.dumps(data, allow_nan=False) + "\n", encoding="utf8")
