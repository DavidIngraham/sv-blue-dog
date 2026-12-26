"""Make a searchable A4 bench locator from the verified top placement and pad map."""

import csv
import json
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch


def draw(dest, work, dnp, revision="F"):
    """Show the front in local mm, probe numbers, IC pin one and link assignments."""
    plt.rcParams["pdf.fonttype"] = 42
    ink = "#132f42"
    teal = "#006d72"
    blue = "#154785"
    gold = "#f9be59"
    muted = "#486476"
    fig = plt.figure(figsize=(11.69, 8.27))
    ax = fig.add_axes([0.025, 0.018, 0.644, 0.91])
    ax.set(xlim=(-1.2, 41.2), ylim=(41.2, -1.2), aspect="equal")
    ax.axis("off")
    ax.add_patch(Circle((20, 20), 20, facecolor="#eef4f6", edgecolor=ink, lw=1.3))

    def legend(x, y, t, size=10, color=ink, weight="normal"):
        fig.text(x, y, t, fontsize=size, color=color, weight=weight, va="center")

    legend(
        0.045, 0.953, f"BLUE DOG    /    W1    +    REV {revision}", 13, blue, "bold"
    )
    legend(0.377, 0.953, "COMPONENT SIDE     /     A AT TOP", 10, muted, "bold")
    parts = json.loads((work / "initial.json").read_text())["parts"]
    centers = json.loads((work / "centers.json").read_text())
    with (dest / "Pads.csv").open() as stream:
        nets = {r["Contact"]: r["Net"] for r in csv.DictReader(stream)}
    with (dest / "Placement.csv").open() as stream:
        for r, value, x, y, angle, fp in list(csv.reader(stream))[1:]:
            if r == "SWD1":
                continue
            x, y = float(x), float(y)
            w, h = parts[r][2:]
            if r.startswith("TP"):
                c = gold if nets[r + ".1"] != "GND" else "#c4d2db"
                ax.add_patch(Circle((x, y), 0.42, fc=c, ec=ink, lw=0.6))
                ax.text(
                    x,
                    y,
                    r[2:],
                    color=ink,
                    ha="center",
                    va="center",
                    fontsize=5.7,
                    weight="bold",
                )
                continue
            if r.startswith("J"):
                if revision == "G" and r == "J1":
                    ax.add_patch(Circle((20, 20), 2.6, fc="white", ec=teal, lw=1))
                    ax.add_patch(Circle((20, 20), 2, fc=gold, ec=ink, lw=0.7))
                    ax.text(20, 20, "POST", size=8, ha="center", va="center", color=ink)
                for i, s in enumerate(
                    ["5", "G", "T", "R"] if r == "J1" else ["P", "M"], 1
                ):
                    a, b = centers[f"{r}.{i}"]
                    ax.add_patch(Circle((a, b), 0.68, fc=teal, ec="white"))
                    ax.text(
                        a,
                        b,
                        s,
                        fontsize=8,
                        weight="bold",
                        color="white",
                        ha="center",
                        va="center",
                    )
                continue
            fill = (
                "white"
                if r in dnp
                else ink
                if r.startswith("U")
                else teal
                if r in ["R1", "R2", "R3"]
                else "#cfdfe6"
            )
            c = blue if r in dnp else "white" if fill in (ink, teal) else ink
            ax.add_patch(
                FancyBboxPatch(
                    (x - w / 2 + 0.09, y - h / 2 + 0.09),
                    w - 0.18,
                    h - 0.18,
                    boxstyle="round,pad=0,rounding_size=.12",
                    fc=fill,
                    ec=blue if r in dnp else muted,
                    lw=0.55,
                    ls="--" if r in dnp else "-",
                )
            )
            ax.text(
                x,
                y,
                r,
                rotation=90 if h > w and r[0] in "RC" else 0,
                fontsize=9 if r[0] == "U" else 6.1,
                weight="bold",
                ha="center",
                va="center",
                color=c,
            )
            if r[0] in "UD":
                ax.add_patch(Circle(centers[r + ".1"], 0.14, fc=gold, ec=ink, lw=0.3))
    for a, b, s in [
        (20, -0.64, "A"),
        (40.64, 20, "C"),
        (20, 40.64, "B"),
        (-0.64, 20, "D"),
    ]:
        ax.text(
            a, b, s, fontsize=10, ha="center", va="center", color=teal, weight="bold"
        )
    legend(0.694, 0.946, "Bench locator", 19, ink, "bold")
    legend(0.694, 0.9, "Numbers in circles identify test points.", 9)
    legend(0.694, 0.874, "Gray circles are ground. Dots mark pin 1.", 9)
    legend(0.694, 0.848, "Dashed outlines stay empty.", 9)
    for y, title, rows in [
        (
            0.782,
            "POWER LINKS",
            [
                ("R1", "Whole head   /   TP1 to TP2"),
                ("R2", "Buffer   /   TP2 to TP3"),
                ("R3", "Analog   /   TP4 to TP5"),
            ],
        ),
        (
            0.619,
            "TRANSMIT",
            [
                ("17", "Timing marker"),
                ("18   19", "PWM A and B"),
                ("47   48", "TXP and TXM"),
            ],
        ),
        (
            0.454,
            "RECEIVE     /     CH 1   +   CH 2",
            [
                ("09   39", "Selected P"),
                ("10   40", "Selected M"),
                ("12   42", "Amplifier output"),
                ("13   43", "PGA input"),
                ("14   44", "Reference"),
            ],
        ),
        (
            0.224,
            "WIRING",
            [
                (
                    "J1",
                    "Top 5 V, GND   /   Below TX, RX"
                    if revision == "G"
                    else "5 V, ground, TX, RX from left",
                ),
                ("J2–5", "A, C, B, D clockwise"),
                ("P   M", "Keep both terminals floating"),
            ],
        ),
    ]:
        legend(0.694, y, title, 10, teal, "bold")
        for i, (key, t) in enumerate(rows):
            yy = y - 0.042 - 0.032 * i
            legend(0.694, yy, key, 9, blue, "bold")
            legend(0.771, yy, t, 9)
    legend(0.694, 0.053, "40 mm PCB    /    Enlarged for reference", 8, muted)
    fig.savefig(dest / "W1-Locator.pdf")
    fig.savefig(work / "locator.png", dpi=96)
    plt.close(fig)


if __name__ == "__main__":
    from wind_circuit import DEST, WORK, DNP

    draw(DEST, WORK, DNP)
