"""Compose SolidCraft snapshots at a full-span and three detail scales."""

import matplotlib.pyplot as plt
from .node_dipole import D


def main():
    """Save a high-resolution overview and printable review sheet in the N1 project."""
    fig = plt.figure(figsize=(16, 11), facecolor="white")

    def label(x, y, t, size=13, color="#193849", weight="normal"):
        fig.text(x, y, t, fontsize=size, color=color, weight=weight, va="center")

    def show(name, x, y, w, h):
        ax = fig.add_axes([x, y, w, h])
        ax.imshow(plt.imread(D / (name + ".png")))
        ax.set_axis_off()

    label(
        0.04,
        0.952,
        "BLUE DOG    /    AIS RECEIVER                                      N1     •     WIRE STUDY",
        12,
        "#995024",
        "bold",
    )
    label(0.04, 0.896, "Five-turn phosphor-bronze dipole", 27, weight="bold")
    label(0.752, 0.899, "768 mm tip to tip", 19, "#995024", "bold")
    show("FullSpan", 0.04, 0.692, 0.92, 0.16728)
    label(0.04, 0.663, "Lower arm", 11)
    label(0.442, 0.663, "Feed at midspan", 11)
    label(0.887, 0.663, "Upper arm", 11)
    for i, (name, title, caption) in enumerate(
        [
            ("SolidCraft", "01    Receiver", "40 × 24 mm    /    JST GH at the root"),
            (
                "Return",
                "02    Rear lead routing",
                "6 mm bend radius    /    9 mm rear offset",
            ),
            ("Coil", "03    Loading section", "10 mm mean diameter    /    5 mm pitch"),
        ]
    ):
        x = 0.04 + 0.312 * i
        show(name, x, 0.167, 0.296, 0.4736)
        label(x, 0.134, title, 15, weight="bold")
        label(x, 0.101, caption, 11)
    label(
        0.04,
        0.045,
        "C51000 O61    •    Ø1 mm wire    •    532 mm per arm along the wire    •    7.4 g for the pair",
        12,
        "#995024",
        "bold",
    )
    label(0.82, 0.045, "SolidCraft   /   CAD study", 10)
    for suffix in ("png", "pdf"):
        fig.savefig(D / ("N1-Overview." + suffix), dpi=195)


if __name__ == "__main__":
    main()
