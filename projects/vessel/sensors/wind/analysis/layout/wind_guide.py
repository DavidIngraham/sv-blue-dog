"""Draw a two-page W1 bench and rework map from the audited KiCad geometry."""

from pathlib import Path
import csv
import json
import math

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Circle, FancyBboxPatch

BASE = Path("projects/vessel/sensors/wind/cad/basis/W1E")
WORK = Path("build/analysis/ultrasonic-wind-e")
INK = "#102d3b"
BLUE = "#165994"
TEAL = "#007564"
RUST = "#b1431e"
MUTED = "#476374"
GOLD = "#98630d"


def main():
    """Draw all numbered probes and the placement index, always viewed from above."""
    bounds = json.loads((WORK / "courtyards.json").read_text())
    centers = json.loads((WORK / "centers.json").read_text())
    for coords in (centers, bounds):
        for k, v in coords.items():
            coords[k] = [1.5 * a for a in v]
    with (BASE / "Pads.csv").open() as f:
        contacts = {a["Contact"]: a for a in csv.DictReader(f)}
    assert (
        len(bounds)
        == len(list(csv.reader((BASE / "Placement.csv").read_text().splitlines()))) - 1
        and len(contacts) > 37
    )
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})
    with PdfPages(BASE / "W1-Bench.pdf") as pdf:
        for assembly in [False, True]:
            fig = plt.figure(figsize=(16.54, 11.69), facecolor="white")

            def line(x, y, s, size=11, color=INK, bold=False):
                fig.text(
                    x,
                    y,
                    s,
                    fontsize=size,
                    color=color,
                    weight="bold" if bold else "normal",
                    va="center",
                )

            line(
                0.035,
                0.95,
                "SV BLUE DOG     /     W1 WIND     /     REV E                                      ELECTRONICS      +      BENCH PROTOTYPE",
                11,
                TEAL,
                True,
            )
            line(
                0.035,
                0.902,
                "Component placement and rework"
                if assembly
                else "Probe map and first measurements",
                27,
                INK,
                True,
            )
            line(
                0.035,
                0.861,
                "Component face up    /    Port A at top    /    40 mm diameter    /    Enlarged drawing    /    Dimensions in mm",
                12,
                MUTED,
            )
            ax = fig.add_axes([0.018, 0.065, 0.536, 0.77])
            ax.set_xlim(-2, 62)
            ax.set_ylim(62, -2)
            ax.set_aspect("equal")
            ax.axis("off")
            ax.add_patch(Circle((30, 30), 30, fc="#f4f8f9", ec=INK, lw=1.7))

            def tag(x, y, s, c, size=8, angle=0):
                ax.text(
                    x,
                    y,
                    s,
                    color=c,
                    fontsize=size,
                    ha="center",
                    va="center",
                    weight="bold",
                    rotation=angle,
                )

            for i in range(0, 360, 5):
                x, y = math.cos(math.radians(i)), math.sin(math.radians(i))
                ax.plot(
                    [30 + 29.7 * x, 30 + 30 * x],
                    [30 + 29.7 * y, 30 + 30 * y],
                    lw=0.8,
                    color=MUTED,
                )
            for x, y, d in [
                (30, -1.1, "A"),
                (61.1, 30, "C"),
                (-1.1, 30, "D"),
                (30, 61.1, "B"),
            ]:
                tag(x, y, d, INK, 11)
            for r, (x, y, w, h) in bounds.items():
                if r.startswith(("TP", "J")):
                    continue
                link = r in ("R1", "R2", "R3")
                send = r.startswith("R") and 30 <= int(r[1:]) <= 37
                tap = r.startswith("R") and 40 <= int(r[1:]) <= 47
                active = link or send or tap or r.startswith("U")
                c = GOLD if link else (RUST if send else TEAL if tap else INK)
                fill = c if active else "#dce7eb"
                ax.add_patch(
                    FancyBboxPatch(
                        (x - w / 2 + 0.09, y - h / 2 + 0.09),
                        w - 0.18,
                        h - 0.18,
                        boxstyle="round,pad=0,rounding_size=0.10",
                        facecolor=fill,
                        edgecolor="none",
                    )
                )
                if assembly or active:
                    angle = 90 if h > w * 1.4 else 0
                    tag(
                        x,
                        y,
                        r,
                        "white" if active else INK,
                        11 if r[0] == "U" else 8.1 if min(w, h) > 1.3 else 6.65,
                        angle,
                    )
                if r[0] in "UD" and (assembly or r[0] == "U"):
                    ax.add_patch(
                        Circle(
                            centers[r + ".1"],
                            0.155,
                            fc="white" if active else BLUE,
                            ec="none",
                        )
                    )
            for k, contact in contacts.items():
                r, pin = k.split(".")
                if r.startswith("R"):
                    continue
                x, y = centers[k]
                if r.startswith("J"):
                    ax.add_patch(Circle((x, y), 0.76, facecolor=INK))
                    tag(
                        x,
                        y,
                        ("5", "G", "T", "R")[int(pin) - 1]
                        if r == "J1"
                        else ("P" if pin == "1" else "M"),
                        "white",
                        9,
                    )
                else:
                    i = int(r[2:])
                    c = (
                        MUTED
                        if contact["Net"] == "GND"
                        else GOLD
                        if i <= 6
                        else RUST
                        if 17 <= i <= 19
                        else BLUE
                        if i >= 34
                        else TEAL
                    )
                    ax.add_patch(
                        Circle((x, y), 0.74, fc=c if not assembly else "#c0ced5")
                    )
                    tag(x, y, str(i), "white" if not assembly else INK, 7.5)
            if not assembly:
                groups = [
                    (
                        GOLD,
                        "01    Measure current in series",
                        [
                            "R1    TP1 → TP2     Total 5 V input, including the regulator",
                            "R2    TP2 → TP3     U6 supply only, both gates share VM",
                            "R3    TP4 → TP5     3.3 V into the switch and both amplifiers",
                            "TP6 is the switched rail. Lift one link with power off. Use its",
                            "lands for the shunt. Integrate voltage × current for full seconds.",
                        ],
                    ),
                    (
                        TEAL,
                        "02    Compare simultaneous returns",
                        [
                            "TP17     PA0 marker                 TP18 / 19     PWM A / B",
                            "TP9 / 10     MUX_A / B             TP20     piezo bias, about 2.5 V",
                            "TP12     first gain stage            TP13     PGA input (same net)",
                            "TP14     DAC reference           TP15     PA2 in test mode only",
                            "RX2 adds 30 to TP9-16. TP45 tests PA6. TP47/48 are TXP/M.",
                            "Use short ground springs at TP11 and TP16. Never ground P or M.",
                        ],
                    ),
                    (
                        BLUE,
                        "03    Connect the controller",
                        [
                            "J1 from left    +5 V   /   ground   /   head TX   /   head RX",
                            "TP34–38    GND   /   SWCLK   /   SWDIO   /   NRST   /   V33 sense",
                            "Use 3.3 V UART levels. Disconnect debug before measuring sleep.",
                            "Ground pads    7, 8, 11, 16, 30–34, 41, 46. TP29 is unused.",
                        ],
                    ),
                ]
            else:
                groups = [
                    (
                        INK,
                        "01    Locate the channel",
                        [
                            "Port       Address     TX mux    Drive pair      Tap pair      A / B pads",
                            "J2   A          00             U7          R30, 31          R40, 41        21, 22",
                            "J3   C         01             U7          R32, 33          R42, 43        23, 24",
                            "J4   B          10             U7          R34, 35          R44, 45        25, 26",
                            "J5   D          11             U7          R36, 37          R46, 47        27, 28",
                            "MSB first for all three selectors. Each square transducer land is P.",
                        ],
                    ),
                    (
                        RUST,
                        "02    Separate coupling mechanisms",
                        [
                            "Begin with 2.0 nF across each port in place of the piezo.",
                            "Compare quiet, PWM with RUN low, then a driven dummy.",
                            "Lift both teal resistors to isolate one port from both RX muxes.",
                            "Lift both orange resistors to isolate one port from the TX mux.",
                            "Restore each pair before the next comparison. Power off for rework.",
                            "Use only non-driven ports for reception. Save unsmoothed traces.",
                        ],
                    ),
                    (
                        TEAL,
                        "03    Check for an acoustic arrival",
                        [
                            "Repeat with mounted heads, then compare 29 and 33 mm gaps.",
                            "A later return that follows the change of path supports an acoustic",
                            "origin. The nominal flight time is 180 µs inside a 200 µs drive burst.",
                            "Keep the complete unblanked record, including clipping and decay.",
                        ],
                    ),
                ]
            ypos = 0.80
            for c, title, rows in groups:
                line(0.575, ypos, title, 16, c, True)
                ypos -= 0.046
                for s in rows:
                    line(0.575, ypos, s, 11.25)
                    ypos -= 0.031
                ypos -= 0.037
            line(
                0.035,
                0.036,
                "Pin 1 dots on ICs and diodes   /   Orange drive pairs   /   Teal receive pairs   /   Ochre power links"
                if assembly
                else "Numbers identify test points. Use the assembly map on page 2 to locate the port pairs.",
                10,
                MUTED,
            )
            line(
                0.902,
                0.036,
                "02    /    02" if assembly else "01    /    02",
                10,
                TEAL,
                True,
            )
            pdf.savefig(fig)
            if not assembly:
                fig.savefig(WORK / "bench.png", dpi=90)
            plt.close(fig)


if __name__ == "__main__":
    main()
