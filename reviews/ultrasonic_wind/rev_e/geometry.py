"""Draw plan and unfolded chord section for the compact wind bench fixture."""

import math
from matplotlib import pyplot as plt
from matplotlib.patches import Circle, Rectangle
from screen import ROOT, screen


def draw():
    """Show the trial corridor and the wider transverse Fresnel scale in mm."""
    t = screen()

    def mm(key):
        return t[key] * 1000

    r = mm("mountingCircleM") / 2
    h = mm("gapM")
    a = mm("separationM") / 2
    ink, blue, red = "#153049", "#007d82", "#ba5228"
    fig, (ax, side) = plt.subplots(1, 2, figsize=(12, 6.6))
    fig.subplots_adjust(top=0.83, bottom=0.17, left=0.045, right=0.955, wspace=0.08)
    fig.text(
        0.05,
        0.91,
        "W1    /    REV E      •      43 mm acoustic fixture",
        color=ink,
        fontsize=19,
        weight="bold",
    )
    for panel in [ax, side]:
        panel.set_aspect("equal")
        panel.axis("off")
    ax.set(xlim=(-24, 24), ylim=(-24, 24))
    ax.add_patch(Circle((0, 0), mm("headDiameterM") / 2, fc="#f3f7f9", ec=ink, lw=1.8))
    ax.add_patch(
        Circle((0, 0), mm("reflectorDiameterM") / 2, fill=False, ls="--", ec=blue)
    )
    ax.plot([0, r, 0, -r, 0], [r, 0, -r, 0, r], c=blue, lw=2)
    for x, y, s in [(0, r, "A"), (r, 0, "C"), (0, -r, "B"), (-r, 0, "D")]:
        ax.add_patch(
            Circle((x, y), mm("canDiameterM") / 2, fc="white", ec=ink, lw=1.5, zorder=3)
        )
        ax.text(
            x,
            y,
            s,
            ha="center",
            va="center",
            color=ink,
            weight="bold",
            size=14,
            zorder=6,
        )
    ax.add_patch(
        Circle((r / 2, r / 2), mm("postAllowanceM"), ec=blue, fc="#00978816", lw=1.6)
    )
    fresnel = math.sqrt(1000 * t["soundSpeedMps"] / t["carrierHz"] * mm("pathM") / 4)
    ax.plot(
        [r / 2 - fresnel / 2**0.5, r / 2 + fresnel / 2**0.5],
        [r / 2 - fresnel / 2**0.5, r / 2 + fresnel / 2**0.5],
        color=red,
        ls="--",
        lw=1.8,
    )
    ax.add_patch(Circle((0, 0), mm("tubeDiameterM") / 2, ec=red, fc="white", lw=2))
    ax.scatter(r / 2, r / 2, s=25, color=blue)
    side.set(xlim=(-23, 23), ylim=(-37, 10))
    for x, s in [(-a, "A"), (a, "C")]:
        side.add_patch(Rectangle((x - 5, 0), 10, 7, ec=ink, fc="#e8eef3"))
        side.text(
            x, 3.5, s, ha="center", va="center", weight="bold", color=ink, size=13
        )
        side.plot([x, x], [0, -h], lw=1, ls=":", color=ink)
        side.plot([x, 0], [0, -h], lw=2.3, color=blue)
        side.plot([x, 0], [0, -h - mm("gapStepM")], lw=1, ls="--", color=red)
    side.text(0, 3, "21.21 mm", ha="center", color=ink)
    side.text(0, -7, "20.1°", ha="center", color=blue, weight="bold")
    for gap, col in [(h, blue), (h + mm("gapStepM"), red)]:
        side.plot([-18, 18], [-gap, -gap], color=col, lw=2)
        side.text(
            8, -gap - 2.1, f"{gap:.0f} mm gap", ha="center", color=col, weight="bold"
        )
    fig.text(
        0.055,
        0.105,
        "Plan   /   10 mm cans on a 30 mm circle",
        color=ink,
        weight="bold",
        size=12,
    )
    fig.text(
        0.055,
        0.061,
        "8 mm trial radius in teal. The first Fresnel zone reaches the post.",
        color=ink,
        size=10,
    )
    fig.text(
        0.54,
        0.105,
        "A–C section   /   61.76 mm reflected path",
        color=ink,
        weight="bold",
        size=12,
    )
    fig.text(
        0.54,
        0.061,
        "Move the reflector 4 mm and look for a 22.1 µs shift on both channels.",
        color=ink,
        size=10,
    )
    fig.savefig(ROOT / "W1-Acoustics.png", dpi=175)
    plt.close(fig)


if __name__ == "__main__":
    draw()
