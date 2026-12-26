"""Check the native Rev C schedule and draw the bench fixture from SI outputs."""

import csv
import json
import math
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.patches import Circle, Rectangle

WORK = Path("build/analysis/ultrasonic-wind-c")
DEST = Path("projects/vessel/sensors/wind/cad/W1C")
INK = "#12344a"
X = "#007c71"
Y = "#b94c24"


def frames(t):
    """Return normal, crossed and sequential port selections, rejecting unsafe paths."""
    ports = "ACBD"
    edges = {"AC", "DB", "AD", "CB"}
    expected = edges | {e[::-1] for e in edges}
    rows = list(zip(t["tx"], t["rx1"], t["rx2"], strict=True))
    if (
        "".join(t["tx"]) != ports
        or {tx + rx for tx, a, b in rows for rx in (a, b)} != expected
    ):
        raise ValueError("Incomplete reciprocal coverage or invalid neighbor")
    result = []
    for mode in ("normal", "swapped", "sequential"):
        for tx, a, b in rows:
            if len({tx, a, b}) != 3:
                raise ValueError("Selector collision")
            for left, right in (
                [(a, b)]
                if mode == "normal"
                else [(b, a)]
                if mode == "swapped"
                else [(a, ""), (b, "")]
            ):
                result.append(
                    [
                        mode,
                        tx,
                        left,
                        right,
                        *[
                            format(ports.index(p), "02b") if p else "OFF"
                            for p in (tx, left, right)
                        ],
                    ]
                )
    return result


def main():
    """Write a fixture drawing, cost table and address schedule after consistency checks."""
    data = json.loads((WORK / "study.json").read_text())
    checks = json.loads((DEST / "Checks.json").read_text())
    assert (data["modelHash"], data["runtimeRevision"]) == (
        checks["modelHash"],
        checks["runtime"],
    )
    outputs = data["outputs"]
    t = outputs["BlueDogAnalysisUltrasonicWindW1C::Timing"]
    p = outputs["BlueDogAnalysisUltrasonicWindW1C::Power"]
    rows = frames(t)
    assert (
        p["shotsPerFrame"] == 4
        and p["directedRecords"] == 8
        and p["bytesPerShot"] == 4096
    )
    assert p["estimatedInputW"][0] < p["sequentialAt1HzW"]
    assert t["stillAirTransitS"] + t["delayStepS"] < p["burstS"]
    with (DEST / "W1-Frame.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Mode", "TX", "RX1", "RX2", "T1 T0", "A1 A0", "B1 B0"])
        writer.writerows(rows)
    shutil.copyfile(WORK / "w1-bom.csv", DEST / "W1-Plan.csv")

    def mm(key):
        return 1000 * t[key]

    d, h = mm("separationM"), mm("gapM")
    r = d / math.sqrt(2)
    face = mm("transducerDiameterM") / 2
    post = mm("postRadiusM")
    corr = mm("corridorM")
    assert (
        r + face < mm("headDiameterM") / 2
        and d / 2 + corr < mm("reflectorDiameterM") / 2
    )
    fig = plt.figure(figsize=(13, 8))

    def title(x, y, string, size=12, color=INK):
        fig.text(
            x,
            y,
            string,
            color=color,
            fontsize=size,
            weight="bold" if size >= 14 else "normal",
        )

    title(
        0.055,
        0.94,
        "SV BLUE DOG    /    W1 WIND    /    REV C                                         FIXTURE STUDY     •     mm",
        12,
        X,
    )
    title(0.055, 0.86, "Four reciprocal paths around one support", 25)
    title(0.055, 0.79, "Top view through the deck", 15)
    title(0.56, 0.79, "Vertical section along A–C", 15)
    ax = fig.add_axes([0.04, 0.19, 0.46, 0.56])
    ax.set(aspect="equal", xlim=(-37, 37), ylim=(-37, 37))
    ax.axis("off")
    for key, style in [("headDiameterM", "-"), ("reflectorDiameterM", "--")]:
        ax.add_patch(Circle((0, 0), mm(key) / 2, fill=False, ec=INK, ls=style))
    ax.add_patch(Circle((0, 0), r, fill=False, ec="#869ca4", ls=":"))
    pts = {"A": (0, r), "C": (r, 0), "B": (0, -r), "D": (-r, 0)}
    for edge, color in [("AC", X), ("DB", X), ("AD", Y), ("CB", Y)]:
        a, b = [pts[c] for c in edge]
        ax.plot(*zip(a, b), color=color, lw=2)
        ax.add_patch(
            Circle(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), corr, fc=color, alpha=0.12)
        )
    for ch, (x, y) in pts.items():
        ax.add_patch(Circle((x, y), face, ec=INK, fc="white", lw=1.6, zorder=4))
        ax.text(
            x,
            y,
            ch,
            ha="center",
            va="center",
            color=INK,
            weight="bold",
            size=14,
            zorder=5,
        )
    ax.add_patch(Circle((0, 0), post, color=INK))
    ax = fig.add_axes([0.54, 0.39, 0.41, 0.36])
    ax.set(aspect="equal", xlim=(-31, 31), ylim=(-7, 33))
    ax.axis("off")
    for x, ch in [(-d / 2, "A"), (d / 2, "C")]:
        ax.add_patch(Rectangle((x - face, h), face * 2, 5, color=INK))
        ax.text(x, h + 2.5, ch, color="white", ha="center", va="center", weight="bold")
    ax.plot([-d / 2, 0, d / 2], [h, 0, h], color=X, lw=2)
    extent = math.sqrt((mm("reflectorDiameterM") / 2) ** 2 - (d / 2) ** 2)
    ax.plot([-extent, extent], [0, 0], color=INK, lw=3)
    ax.annotate("", (24, 0), (24, h), arrowprops={"arrowstyle": "<->"})
    ax.text(25, h / 2, f"{h:g}", color=INK)
    ax.text(
        0,
        -4,
        f"{d:.2f} chord    /    {mm('pathM'):.2f} acoustic path",
        ha="center",
        color=INK,
    )
    title(
        0.56,
        0.355,
        f"Ø{2 * r:g} mounting circle    •    Ø{2 * face:g} faces    •    Ø{post * 2:g} post",
    )
    title(
        0.56,
        0.305,
        f"Ø{mm('reflectorDiameterM'):g} flat reflector    •    Ø{mm('pcbDiameterM'):g} PCB    •    Ø{mm('headDiameterM'):g} cap",
    )
    title(
        0.56,
        0.255,
        f"Parallel faces    •    {math.degrees(math.atan(t['raySlope'])):.1f}° from the face normal",
    )
    title(
        0.56,
        0.205,
        f"Move to {mm('movedGapM'):g} gap    •    predicted delay +{1e6 * t['delayStepS']:.2f} µs",
    )
    title(0.055, 0.15, "+X    A → C  and  D → B", 13, X)
    title(0.29, 0.15, "+Y    A → D  and  C → B", 13, Y)
    title(
        0.055,
        0.085,
        f"Shaded trial spots have {corr:g} mm radius. Remaining radial margin is {mm('clearanceM'):.2f} mm after tolerance. Verify beam spread and post scattering.",
    )
    title(
        0.055,
        0.042,
        "The post lies outside this section. The drawing defines face centers and reflection geometry only. No tooling dimensions.",
        10,
    )
    fig.savefig(DEST / "W1-Geometry.pdf")
    plt.close(fig)


if __name__ == "__main__":
    main()
