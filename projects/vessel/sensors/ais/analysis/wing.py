"""Screen two removable trays against the H1 reference section, in mm."""

import json
import subprocess
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from tools.boat_analysis.geometry import vessel
from .prepare import (
    ROOT,
    HERE,
    OUT,
    REVISION,
    native,
    digest,
    binary_path,
    model_files,
    source_files,
)


def main():
    """Export projected clearances and the section drawing with configuration provenance."""
    version = subprocess.check_output(
        [binary_path(), "--version"], stderr=subprocess.STDOUT, text=True
    )
    if REVISION not in version:
        raise RuntimeError(version)
    files = list(model_files()) + [
        HERE / "screen.sysml",
        HERE / "mast.sysml",
    ]
    expr = [
        "BlueDogScience::vessel.hull.sail",
        "BlueDogScience::vessel.hull.aspect",
        "BlueDogScienceSimulation::Crescent::pivot",
        "BlueDogScienceSimulation::Crescent::scale",
        "BlueDogScienceSimulation::Crescent::thickness",
    ]
    expr += [
        "BlueDogMastAntennaStudy::mastCoupons." + k for k in ("straight", "parameters")
    ]
    data = json.loads(
        native("-e", "(" + ",".join(expr) + ")", models=files).rsplit("  = ", 1)[1]
    )
    area, ar, pivot, camber, t = data[:5]
    chord, span = 1000 * np.sqrt([area / ar, area * ar])
    axis = pivot * chord
    upper, lower = np.array(vessel.wing_section(camber, t)) * chord
    x = upper[:, 0]
    margin = data[-1]
    lengths = [sum(data[i : i + 2]) + 2 * margin for i in (5, 7)]
    # Compare the same populated stack with a provisional allowance on all sides.
    stack, allowance = 10, 3
    comparison = {}
    for orientation, w, h in (
        ("flat", data[15], stack),
        ("edge_on", stack, data[15]),
        ("comms", 60, 15),
    ):
        width = w + 2 * allowance
        depth = h + 2 * allowance
        scan = range(int(np.ceil(width / 2)), int(axis))
        if orientation == "comms":
            scan = range(int(chord - width / 2), int(axis), -1)
        for center in scan:
            a, b = center - width / 2, center + width / 2
            stations = np.r_[a, x[(x > a) & (x < b)], b]
            base = np.interp(stations, x, lower[:, 1]).max()
            if np.interp(stations, x, upper[:, 1]).min() - base >= depth:
                comparison[orientation] = dict(
                    width=width, depth=depth, first_center=center
                )
                break
        else:
            raise ValueError(orientation)
    print(comparison)

    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.fill_between(x, lower[:, 1], upper[:, 1], color="#e7eff4", edgecolor="#33516a")
    ax.axvline(axis, color="#33516a", ls="--")
    ax.text(axis, 103, "Spar station", ha="center")
    results = {}
    for name, key, inset, color in (
        ("AIS  /  90 deg", "edge_on", 5, "#006c71"),
        ("LTE + ELRS", "comms", -5, "#a6411c"),
    ):
        trial = comparison[key]
        center = trial["first_center"] + inset
        width, height = trial["width"], trial["depth"]
        a, b = center - width / 2, center + width / 2
        stations = np.r_[a, x[(x > a) & (x < b)], b]
        base = np.interp(stations, x, lower[:, 1]).max()
        room = np.interp(stations, x, upper[:, 1]).min() - base
        assert room >= height
        mid = base + room / 2
        results[name] = dict(
            center=center, mid=mid, width=width, height=height, room=room
        )
        ax.add_patch(
            Rectangle(
                (a, mid - height / 2), width, height, fc="none", ec=color, ls="--"
            )
        )
        ax.add_patch(
            Rectangle(
                (a + allowance, mid - height / 2 + allowance),
                width - 2 * allowance,
                height - 2 * allowance,
                fc=color,
            )
        )
        ax.text(center, 103, name, ha="center", color=color, weight="bold")
        ax.text(center, -9, f"x = {center} mm", ha="center", color=color)
    print(results)
    ax.set(
        xlim=(-5, chord + 5),
        ylim=(-18, 119),
        aspect="equal",
        xlabel="Distance from edge A (mm)",
        yticks=[],
    )
    ax.spines[:].set_visible(False)
    ax.set_title(
        "IC-01   /   Radio trays with 3 mm installation allowances",
        loc="left",
        weight="bold",
        fontsize=15,
    )
    folder = OUT.parent / "wing"
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / "section.png", dpi=160, bbox_inches="tight")
    sources = [
        *source_files(files),
        vessel.input_path("wing-geometry.json"),
        HERE / "wing.py",
        ROOT / "tools/boat_analysis/geometry/vessel.py",
    ]
    record = dict(
        configuration="IC-01",
        revision=REVISION,
        excluded=None,
        inputs=data,
        sources={str(p.relative_to(ROOT)): digest(p) for p in sources},
        span=span,
        chord=chord,
        axis=axis,
        trials=results,
        orientation_trials=comparison,
        spare_span=[span - v for v in lengths],
    )
    (folder / "section.json").write_text(json.dumps(record, indent=2))
    print(span, chord, axis, results, record["spare_span"])


if __name__ == "__main__":
    main()
