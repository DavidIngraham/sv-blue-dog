"""Draw axial sections and installation details from the checked Rev E fit report."""

import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = Path("projects/vessel/sensors/wind/cad/basis/W1E")
INK = "#173449"
TEAL = "#057678"
BODY = "#ccdade"
METAL = "#8fa6b5"
ORANGE = "#dc762b"
GOLD = "#efb332"
WHITE = "#ffffff"


def draw():
    """Use the measured Z extents of each part, with wire paths shown schematically."""
    fit = json.loads((ROOT / "W1E-Fit.json").read_text())
    fig = plt.figure(figsize=(13.4, 8.1), facecolor=WHITE)

    def label(x, y, t, size=10, c=INK):
        fig.text(x, y, t, fontsize=size, weight="bold", color=c)

    label(0.044, 0.929, "W1   /   REV E      •      Masthead assembly", 20)
    label(
        0.045,
        0.88,
        "SECTION THROUGH D AND C     /     DIMENSIONS IN mm     /     COMPONENTS PROJECTED     /     BENCH DESIGN",
        10,
        TEAL,
    )
    ax = fig.add_axes([0.02, 0.084, 0.54, 0.76])
    ax.set(xlim=(-33, 59), ylim=(-57, 28), aspect="equal")
    ax.axis("off")
    bounds = fit["settings"]["29"]["bounds"]

    def block(x, y, w, h, c):
        ax.add_patch(Rectangle((x, y), w, h, fc=c, ec=INK, lw=0.75))

    def part(name, color, bore=0):
        (x, y, z), (u, v, w) = bounds[name]
        if bore:
            block(x, z, -bore / 2 - x, w - z, color)
            block(bore / 2, z, u - bore / 2, w - z, color)
        else:
            block(x, z, u - x, w - z, color)

    part("Face carrier", BODY)
    part("Tube gland", INK)
    for ch in "DC":
        part(ch + " boot", INK)
        part(ch + " 40 kHz", METAL)
        x = 15 if ch == "C" else -15
        block(x - 2.5, 7, 5, 1.5, WHITE)
        ax.text(x, 3.5, ch, ha="center", va="center", weight="bold", color=WHITE)
        ax.plot(
            [x, x, x * 17 / 15, x * 17 / 15], [7, 10, 12, 16.8], color=ORANGE, lw=1.7
        )
    part("Upper shell", BODY, 40.6)
    part("Seal bead", INK, 40.6)
    part("Service cover", BODY)
    part("Rev E PCB", TEAL)
    for k in ("U2", "U3", "U8"):
        part(k, INK)
    part("Center mast", METAL, 2.2)
    block(-1.1, 0, 2.2, 9.5, WHITE)
    ax.plot([0, 0, 4, 8, 8], [-51.5, 10.5, 12, 12.8, 14.5], lw=1.5, color=ORANGE)
    part("Reflector", METAL, 3.2)
    part("Slide guide", ORANGE, 3.1)
    part("Friction washer", INK, 3)
    part("Setting fork", GOLD, 3.6)
    part("Mount ferrule", METAL, 3)

    def dim(x, y, u, v, t):
        ax.annotate(
            "",
            xy=(x, y),
            xytext=(u, v),
            arrowprops=dict(arrowstyle="<->", lw=1, color=TEAL),
        )
        ax.text(
            (x + u) / 2,
            (y + v) / 2,
            t,
            ha="center",
            va="center",
            color=TEAL,
            fontsize=11,
            weight="bold",
            bbox=dict(fc=WHITE, ec="none", pad=2),
        )

    dim(-21.5, 25, 21.5, 25, "Ø43")
    dim(-25.7, 0, -25.7, -29, "29")
    for x, z, end, t in [
        (21.5, 20.3, 21, "Bonded lid"),
        (20, 15.3, 15.3, "Ø40 PCB"),
        (16, 5, 6, "Ø10 × 7 can"),
        (20.65, 1, 0, "Boot"),
        (1.5, -14, -14, "Ø3 tube"),
        (21, -30, -28, "Ø42 mirror"),
        (4.5, -33, -33, "Guide"),
        (4.5, -37, -37, "Grip"),
        (5, -39.5, -41.5, "4 mm fork"),
        (5, -47, -47, "Ø10 ferrule"),
    ]:
        ax.plot([x, 24, 27], [z, end, end], c=INK, lw=0.75)
        ax.text(28, end, t, va="center", fontsize=10, color=INK)
    label(0.564, 0.79, "Set the gap from the transducer faces", 14)
    for i, g in enumerate(["29", "33"]):
        a = fig.add_axes([0.558 + i * 0.198, 0.445, 0.18, 0.29])
        a.set(xlim=(-12, 12), ylim=(-46, -25), aspect="equal")
        a.axis("off")
        bounds = fit["settings"][g]["bounds"]
        ax = a
        part("Center mast", METAL, 2.2)
        part("Reflector", METAL, 3.2)
        part("Slide guide", ORANGE, 3.1)
        part("Friction washer", INK, 3)
        part("Mount ferrule", METAL, 3)
        if i == 0:
            part("Setting fork", GOLD, 3.6)
        a.axhline(-29, lw=0.9, ls=":", color=TEAL)
        a.set_title(
            g + " mm   /   " + ("fork fitted" if not i else "fork removed"),
            weight="bold",
            fontsize=11,
            color=TEAL,
        )
    label(
        0.565, 0.39, "Pull the fork sideways. Slide the guide down to the ferrule.", 10
    )
    label(0.565, 0.339, "Lift the guide and refit the fork to return to 29 mm.", 10)
    label(0.565, 0.245, "Nominal clearances", 13)
    for j, s in enumerate(
        [
            "0.30 radial at the PCB     •     1.76 above components",
            "5.00 from tube end to PCB     •     2.20 bore for four wires",
            "0.85 outer skin beside each isolation boot",
        ]
    ):
        fig.text(0.566, 0.195 - 0.046 * j, s, fontsize=10.5, color=INK)
    label(
        0.044,
        0.04,
        "ORANGE LINES INDICATE WIRING ROUTES ONLY     /     VERIFY SEALING, SLIDE FIT AND RETENTION ON HARDWARE",
        9,
        TEAL,
    )
    for ext in ("pdf", "png"):
        fig.savefig(ROOT / ("W1E-Section." + ext), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    draw()
