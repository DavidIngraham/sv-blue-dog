"""Screen a W3 enclosure allowance against the pinned IC-01 wing section in mm."""

import json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from .prepare import ROOT, digest, REVISION
from tools.boat_analysis.geometry import vessel


def main():
    """Save a section drawing and report clearances to the prismatic outer profile."""
    path = Path("build/analysis/ais/wing/section.json")
    data = json.loads(path.read_text())
    assert data["revision"] == REVISION
    for name, sha in data["sources"].items():
        assert digest(ROOT / name) == sha, name
    u, l = np.array(vessel.wing_section(*data["inputs"][3:5])) * data["chord"]
    x = u[:, 0]
    fig, (ax, detail) = plt.subplots(
        2, 1, figsize=(12, 6), height_ratios=[1, 1.5], layout="constrained"
    )
    c = data["trials"]["LTE + ELRS"]
    for board in range(60, 150):
        a, b = board - 11, board + 23
        stations = np.r_[a, x[(x > a) & (x < b)], b]
        low = max(np.interp(stations, x, l[:, 1]))
        high = min(np.interp(stations, x, u[:, 1]))
        if high - low >= 32:
            break
    assert high - low >= 32
    mid = (low + high) / 2
    print(board, mid, low, high, b - a, data["axis"] - b)
    for g in (ax, detail):
        g.fill_between(x, l[:, 1], u[:, 1], color="#ebf2f4", edgecolor="#436178")
        g.add_patch(
            Rectangle((a, mid - 15), 34, 30, facecolor="#b3e6df", edgecolor="#168e84")
        )
        g.set_aspect("equal")
        g.spines[:].set_visible(False)
        g.set_yticks([])
        g.tick_params(length=0, labelcolor="#486579")
    ax.add_patch(
        Rectangle((c["center"] - 33, c["mid"] - 10.5), 66, 21, color="#d7824c")
    )
    ax.axvline(data["axis"], ls="--", color="#536373")
    ax.set(xlim=(-4, 417), ylim=(-10, 110))
    for xpos, label in [
        (board, "AIS"),
        (data["axis"], "Spar axis"),
        (326, "LTE + ELRS"),
    ]:
        ax.text(xpos, 96, label, ha="center")
    detail.set(xlim=(board - 50, board + 90), ylim=(mid - 24, mid + 26))
    detail.add_patch(Rectangle((board - 0.8, mid - 12), 0.8, 24, color="#005d60"))
    detail.add_patch(Rectangle((board - 7, mid - 10), 6.2, 20, color="#49677e"))
    for x0, y0 in [(board + 14, mid + 1.59), (board + 14.056, mid - 3.54)]:
        detail.add_patch(plt.Circle((x0, y0), 5.5, color="#ad5b22", lw=2, fill=False))
    for y0, y1, label in [
        (mid + 10, mid + 17, "34 × 30 mm trial envelope"),
        (mid, mid + 6, "Upper and lower coils projected together"),
        (mid - 12, mid - 10, "24 mm PCB on edge"),
    ]:
        detail.annotate(
            label,
            (board + 22 if y0 > mid else board + 19 if y0 == mid else board, y0),
            (board + 36, y1),
            arrowprops=dict(arrowstyle="-", color="#365577"),
            fontsize=10,
        )
    ax.set_title(
        "IC-01    /    Chord stations in mm     •     W3 receiver and wire arms",
        loc="left",
        fontweight="bold",
    )
    detail.set_xlabel(
        f"Board back face at {board} mm    /    outer skin profile only, internal ribs excluded"
    )
    fig.savefig("projects/vessel/sensors/ais/cad/wire/Section.png", dpi=165)
    Path("projects/vessel/sensors/ais/cad/wire/fit.json").write_text(
        json.dumps(
            dict(
                source=digest(path),
                revision=REVISION,
                board=board,
                mid=mid,
                low=low,
                high=high,
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
