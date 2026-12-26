"""Draw the antenna study concepts and results, without implying a PCB layout."""

import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from .mast_inputs import MAST
from .prepare import ROOT


def main():
    """Regenerate the article illustration from the NEC study output."""
    data = json.loads((MAST / "study.json").read_text())["cases"]
    navy, ink, sea, copper, light = (
        "#102f49",
        "#37556b",
        "#06786e",
        "#b65118",
        "#e7f2ef",
    )
    fig = plt.figure(figsize=(13, 8.2), facecolor="white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 1300), ylim=(820, 0))
    ax.axis("off")

    def text(x, y, s, size=12, col=ink, bold=False, align="left"):
        ax.text(
            x,
            y,
            s,
            fontsize=size,
            color=col,
            weight="bold" if bold else "normal",
            ha=align,
            va="center",
        )

    def box(x, y, w, h, color, edge="none"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=color, edgecolor=edge, lw=1))

    text(42, 39, "One mast board, two ways to make the radiator", 22, navy, True)
    text(
        43,
        78,
        "Concepts shown sideways, with the tip to the right. Both assume 24 mm board width. Parts are schematic.",
        12,
    )
    for y, k, desc in [
        (164, "extended", "A    Straight copper trace"),
        (304, "loaded26", "B    Coil and straight tip"),
    ]:
        a, b = data[k]["extents_mm"]
        unit = 1.84
        start = 66
        end = start + (a + b + 20) * unit
        feed = start + (10 + b) * unit
        text(44, y - 51, desc, 14, navy, True)
        text(end, y - 51, str(a + b + 20) + " mm overall", 12, ink, True, "right")
        box(start, y - 22, end - start, 44, light, sea)
        box(start + 10 * unit, y - 21, unit * b, 42, sea)
        for x, ww, label in [
            (start + 22, 57, "I/O"),
            (start + 86, 48, "3V3"),
            (start + 144, 38, "A"),
            (start + 188, 38, "B"),
            (start + 232, 54, "RF"),
        ]:
            box(x, y - 14, ww, 28, navy)
            text(x + ww / 2, y, label, 10, "white", True, "center")
        ax.plot([feed, end - 10 * unit], [y, y], lw=2.5, color=copper)
        if k == "loaded26":
            x = feed + 20 * unit
            box(x, y - 6, 120 * unit, 12, light)
            phase = np.linspace(0, 52 * np.pi, 1400)
            ax.plot(
                x + 120 * unit * phase / (52 * np.pi),
                y + 11 * np.sin(phase),
                lw=1.5,
                color=copper,
            )
            text(x + 60 * unit, y - 35, "120 mm winding", 11, copper, True, "center")
        ax.scatter(feed, y, s=75, color="#f6cb66", edgecolor=navy, zorder=5)
        text(start + 18, y + 44, f"{b} mm RF return + receiver", 11, sea, True)
        text(
            feed + 20,
            y + 44,
            f"{a} mm radiator zone    /    no ground fill",
            11,
            copper,
            True,
        )
        if k == "loaded26":
            text(end + 25, y - 9, "12 mm mean diameter", 11, navy, True)
            text(end + 25, y + 14, "Allow depth for the coil.", 11)
    box(42, 379, 1216, 1, "#c8d9dd")
    text(42, 412, "How much sensitivity does shortening cost?", 16, navy, True)
    text(
        43,
        444,
        "Passive receiver at 161.975 MHz, relative to the 910 mm reference. Shorter bars are better.",
        12,
    )
    labels = [
        ("extended", "600 mm straight"),
        ("loaded26", "450 mm with 26 turns"),
        ("loaded20", "450 mm with 20 turns"),
        ("strip", "450 mm straight"),
        ("meander12", "300 mm printed meander"),
        ("stub", "200 mm straight"),
    ]
    for i, (k, label) in enumerate(labels):
        y = 488 + i * 39
        penalty = data[k]["channels"][0][0] - data["long"]["channels"][0][0]
        text(43, y, label, 12, navy)
        box(320, y - 10, penalty * 56, 20, copper if "loaded" in k else sea)
        text(333 + penalty * 56, y, f"{penalty:.1f} dB", 11, navy, True)
    text(
        43,
        741,
        "The 26-turn result depends on retuning. Finer wire segmentation moved its fixed-match gain by 3.8 dB.",
        12,
        copper,
        True,
    )
    text(
        43,
        778,
        "Free-space wire models with lossy matching. Mast, board dielectric, harness, enclosure and water remain unmeasured.",
        11,
    )
    fig.savefig(ROOT / "docs/figures/ais-mast.png", dpi=140)
    fig.savefig(MAST / "concept.png", dpi=83)
    plt.close(fig)


if __name__ == "__main__":
    main()
