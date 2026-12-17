"""Draw H1 closure details and equilibrium curves from a checked SC-01 run."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator

from tools.boat_analysis.geometry.chassis import sections

INK = "#17394b"
SEA = "#12796e"
RUST = "#b34b29"
BLUE = "#397ba6"
GOLD = "#f1bc61"
PALE = "#e0eff2"


def closure(folder, data):
    """Show the credited volumes, closure landing and dimensioned butt joint."""
    p, c, r = data["inputs"], data["chassis"], data["geometry"]
    spec = json.loads((folder / "H1/chassis.json").read_text())["space"]["keelClosure"]
    joint = np.array(spec["seamsMm"])
    st = np.array(r["stationsM"]) * 1000
    top = c["capTop"] * 1000
    fig = plt.figure(figsize=(13, 8), layout="constrained")
    grid = fig.add_gridspec(2, 2, height_ratios=[1.3, 1])
    ax = fig.add_subplot(grid[0, :])
    z = np.linspace(st[0, 0], st[-1, 0], 1200)
    a, b, _ = PchipInterpolator(st[:, 0], st[:, 1:])(z).T
    ax.fill_betweenx(z, a, b, color=PALE)
    for lo, hi in [
        (-1000, 1000 * c["endX"]),
        (1000 * c["endX"], 1000 * c["sternX"]),
        (1000 * c["bowX"], 1000),
    ]:
        ax.fill_betweenx(
            z,
            np.maximum(lo, a),
            np.minimum(hi, b),
            where=(a < hi) & (b > lo),
            color=SEA,
            edgecolor="white",
        )
    ax.fill_betweenx(z, a, b, where=z <= top, color=SEA)
    ax.fill_betweenx(
        z, a, b, where=z <= st[0, 0] + p["ballastHeight"] * 1000, color=INK
    )
    ax.plot(np.r_[a[::-1], b, a[-1]], np.r_[z[::-1], z, z[-1]], color=INK)
    ax.add_patch(
        Rectangle(
            (1000 * (p["labX"] - p["labLength"] / 2), 1000 * p["labBottom"]),
            1000 * p["labLength"],
            1000 * (p["deck"] - p["labBottom"]),
            color="#88c5bf",
        )
    )
    ax.plot([np.interp(top, z, a), np.interp(top, z, b)], [top, top], lw=4, color=RUST)
    for x in joint:
        ax.plot([x - spec["lapMm"], x + spec["lapMm"]], [top - 7] * 2, lw=3, color=GOLD)
    for x, label in [(-480, "Steering"), (465, "Forepeak")]:
        ax.text(x, 60, label, ha="center", color="white", weight="bold")
    ax.text(-55, 25, "Lab", ha="center", color=INK, weight="bold")
    ax.text(140, 25, "Main bay", ha="center", color=INK, weight="bold")
    ax.text(-65, -275, "Sealed lower keel", ha="center", color="white", weight="bold")
    ax.text(-120, -426, "Ballast", ha="center", color="white", weight="bold")
    ax.annotate(
        f"Forward wall   +{1000 * c['bowX']:.0f} mm",
        xy=(1000 * c["bowX"], -40),
        xytext=(330, -185),
        color=INK,
        arrowprops=dict(arrowstyle="->", color=INK),
    )
    ax.annotate(
        f"Cap top   {top:.0f} mm",
        xy=(-248, top),
        xytext=(-590, -230),
        color=RUST,
        arrowprops=dict(arrowstyle="->", color=RUST),
    )
    ax.set_aspect("equal")
    ax.set_title(
        "H1   /   Buoyancy left after main-bay flooding",
        loc="left",
        weight="bold",
        fontsize=16,
    )
    ax.axis("off")

    ax = fig.add_subplot(grid[1, 0])
    width = sections(r)
    y = np.linspace(-255, 220, 600)
    half = width(y, top)
    ax.fill_between(y, -half, half, color=PALE, edgecolor=INK)
    for x in joint:
        ax.fill_between(y, -half, half, where=abs(y - x) < spec["lapMm"], color=GOLD)
        ax.plot([x, x], [-62, 63], color=RUST, ls="--", lw=1.4)
        ax.text(
            x,
            74,
            f"{x:+.1f}",
            ha="center",
            color=RUST,
            weight="bold",
            bbox=dict(facecolor="white", edgecolor="none"),
        )
    ax.add_patch(
        Rectangle(
            (1000 * (p["labX"] - p["labLength"] / 2), -500 * p["labWidth"]),
            1000 * p["labLength"],
            1000 * p["labWidth"],
            fill=False,
            edgecolor=SEA,
            lw=2,
        )
    )
    ax.set_aspect("equal")
    ax.set_xlim(-280, 245)
    ax.set_ylim(-110, 110)
    ax.set_title("Cap plane   /   seam stations in mm", loc="left", weight="bold")
    ax.text(-270, -98, "Green outline shows the lab above the lid", color=SEA)
    ax.axis("off")

    ax = fig.add_subplot(grid[1, 1])
    t = c["capGauge"] * 1000
    g = spec["bondMm"]
    lap = spec["lapMm"]
    skin = c["capFinish"] * 1000
    for left in [-23, g / 2]:
        ax.add_patch(Rectangle((left, -t), 23 - g / 2, t, color=RUST))
    for x, y, l, h, col in [
        (-23, 0, 46, skin, SEA),
        (-g / 2, -t, g, t, GOLD),
        (-lap - g / 2, -t - g, 2 * lap + g, g, GOLD),
        (-lap - g / 2, -2 * t - g, 2 * lap + g, t, INK),
    ]:
        ax.add_patch(Rectangle((x, y), l, h, color=col))
    ax.text(
        -22,
        2.3,
        f"Continuous glass   ·   {skin:g} mm allowance",
        color=SEA,
        weight="bold",
    )
    ax.text(
        0,
        -1.9,
        f"{t:g} mm lid                     {t:g} mm lid",
        color="white",
        ha="center",
    )
    ax.text(
        0,
        -t - g - t / 2 - 0.4,
        f"{2 * lap + g:g} mm backing strap",
        color="white",
        ha="center",
    )
    ax.text(
        0,
        -9.5,
        f"{lap:g} mm lap each side   /   {g:g} mm filled joints",
        ha="center",
        color=INK,
    )
    ax.set_title(
        "Joint section   /   up is the flooded side", loc="left", weight="bold"
    )
    ax.set_aspect("equal")
    ax.set_xlim(-24, 24)
    ax.set_ylim(-11, 8)
    ax.axis("off")
    fig.savefig(folder / "c1-closure.png", dpi=165)
    plt.close(fig)


def curves(folder, data):
    """Separate wing sensitivities. Break lines at pitch jumps or missing roots."""
    report = json.loads((folder / "righting.json").read_text())
    if report["fingerprint"] != data["fingerprint"]:
        raise ValueError("Mixed runs")
    cases = report["meshes"]["6"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.7))
    fig.subplots_adjust(top=0.77, bottom=0.22, wspace=0.22, left=0.075, right=0.975)
    fig.text(
        0.075,
        0.914,
        "Can the hull turn back upright?",
        fontsize=20,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.075,
        0.844,
        "Positive arm tends to reduce heel. Each point balances weight and pitch. Scales differ.",
        fontsize=12,
        color=INK,
    )
    for ax, title in zip(axes, ("Wing without air credit", "Sealed trial wing")):
        ax.set_title(title, loc="left", weight="bold", color=INK, pad=10)
        ax.set_xlim(0, 180)
        ax.set_ylim(bottom=0, top=180 if ax is axes[0] else 650)
        ax.set_xticks(range(0, 181, 30))
        ax.set_xlabel("Heel (degrees)")
        ax.set_ylabel("Righting arm (mm)")
        ax.grid(color="#dbe6e9")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        for key, label, color in [
            ("intact", "Intact", BLUE),
            ("main", "Main bay flooded", SEA),
            ("main-retained", "Flooded + 1 kg in wing", RUST),
        ]:
            if key == "main-retained" and ax is axes[1]:
                continue
            name = (
                key if "-" in key else key + ("-vented" if ax is axes[0] else "-sealed")
            )
            rows = cases[name]["curve"]
            line = []
            for row in rows:
                if line and (
                    abs(line[-1][2] - row["pitchDeg"]) > 10
                    or row["rollDeg"] - line[-1][0] > 2
                ):
                    line.append((np.nan,) * 3)
                line.append((row["rollDeg"], 1000 * row["gzM"], row["pitchDeg"]))
            x, y, _ = np.array(line).T
            ax.plot(x, y, color=color, lw=2.5, label=label, marker=".", ms=2.8)
            if cases[name]["missingPitchDeg"]:
                ax.scatter(x[-1], y[-1], color=color, s=30)
        ax.legend(loc="upper left", frameon=False, fontsize=9)
    axes[1].text(150, 270, "No stable trim\nfound here", ha="center", color=INK)
    fig.text(
        0.075,
        0.053,
        "H1 / C1     •     Free heave and pitch     •     Gaps mark changes of trim branch. A static curve cannot predict the capsize trajectory.",
        color=INK,
    )
    fig.savefig(folder / "c1-righting.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    data = json.loads((folder / "H1/candidate.json").read_text())
    plt.rcParams.update(
        {
            "font.size": 11,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
        }
    )
    closure(folder, data)
    curves(folder, data)
