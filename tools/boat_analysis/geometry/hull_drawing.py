"""Render the H1 lines plan from the evaluated SI geometry, never the CAD default mass."""

import numpy as np
from scipy.interpolate import PchipInterpolator

from .science_hull import plan, rings


def draw(out, p, r):
    """Write a dimensioned profile, plan and lab section for one study point."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    ink = "#113848"
    muted = "#446879"
    sea = "#097997"
    pale = "#cfedf1"
    lab = "#d07920"
    green = "#177962"
    fig = plt.figure(figsize=(13, 9), facecolor="white")
    fig.text(
        0.055,
        0.948,
        "BLUE DOG    /    SC-01      +      H1",
        fontsize=11,
        color=sea,
        weight="bold",
    )
    fig.text(
        0.055,
        0.897,
        "Integral keel and workshop lab",
        fontsize=24,
        color=ink,
        weight="bold",
    )
    fig.text(
        0.945,
        0.944,
        "SAIL STUDY     /     FINISHED SURFACE",
        ha="right",
        fontsize=10,
        color=muted,
    )
    fig.text(
        0.945,
        0.902,
        f"{r['massKg']:.2f} kg    •    {r['draftM'] * 1000:.0f} mm draft    •    Fresh water",
        ha="right",
        color=ink,
        fontsize=13,
    )
    side = fig.add_axes([0.045, 0.356, 0.91, 0.50])
    top = fig.add_axes([0.05, 0.069, 0.596, 0.255])
    section = fig.add_axes([0.685, 0.046, 0.257, 0.288])
    for ax in [side, top, section]:
        ax.axis("off")
        ax.set_aspect("equal")
    st = np.asarray(r["stationsM"])
    lines = PchipInterpolator(st[:, 0], st[:, 1:])
    z = np.linspace(st[0, 0], st[-1, 0], 501)
    a, b, w = lines(z).T
    wl = r["waterlineM"]
    for ax, title in [
        (side, "01   PROFILE     /     BOW RIGHT"),
        (top, "02   DECK AND WATERLINES"),
        (section, "03   THROUGH LAB"),
    ]:
        ax.set_title(
            title, loc="left", color=muted, fontsize=10, fontweight="bold", pad=5
        )

    def outline(ax, lft, right):
        ax.fill_betweenx(z, lft, right, color="#edf3f4")
        ax.fill_betweenx(z, lft, right, where=z <= wl, color=pale)
        ax.plot(
            np.r_[lft, right[::-1], lft[0]], np.r_[z, z[::-1], z[0]], color=ink, lw=1.7
        )
        ax.axhline(wl, ls="--", c=sea, lw=1)

    outline(side, a, b)
    side.set_xlim(-0.828, 0.828)
    side.set_ylim(z[0] - 0.045, z[-1] + 0.052)
    x = p["labX"]
    length = p["labLength"]
    bot = p["labBottom"]

    def box(ax, x, y, width, height):
        ax.add_patch(
            Rectangle(
                (x - width / 2, y), width, height, color=lab, alpha=0.20, zorder=3
            )
        )
        ax.add_patch(
            Rectangle(
                (x - width / 2, y), width, height, ec=lab, fill=False, lw=1.6, zorder=4
            )
        )

    box(side, x, bot, length, z[-1] - bot)
    side.annotate(
        "Top access",
        xy=(x, z[-1]),
        xytext=(x + 0.16, 0.145),
        ha="left",
        color=lab,
        arrowprops=dict(arrowstyle="->", color=lab),
    )
    side.annotate(
        f"Lab reserve  {length * 1000:.0f} × {p['labWidth'] * 1000:.0f} mm",
        xy=(x + length / 2, bot),
        xytext=(0.315, -0.164),
        color=lab,
        arrowprops=dict(arrowstyle="-", color=lab),
    )
    side.text(-0.79, wl + 0.014, "Loaded WL", color=sea, fontsize=10)
    side.text(
        -0.59, 0.045, f"{p['length'] * 1000:.0f} mm overall", color=ink, fontsize=12
    )
    side.text(
        0.31,
        0.045,
        f"{r['freeboardM'] * 1000:.0f} mm freeboard",
        color=ink,
        fontsize=11,
    )
    m = (z >= z[0] + p["clearance"]) & (z <= z[0] + p["ballastHeight"])
    side.fill_betweenx(
        z[m], a[m] + p["clearance"], b[m] - p["clearance"], color=green, alpha=0.87
    )
    side.annotate(
        f"{p['ballastKg']:g} kg ballast zone",
        xy=(p["aft"] + 0.015, z[0] + 0.05),
        xytext=(-0.64, z[0] + 0.05),
        va="center",
        color=green,
        arrowprops=dict(arrowstyle="-", color=green),
    )
    side.plot([b[0], p["aft"] + p["rootChord"]], [z[0], -p["depth"]], ls=":", color=sea)
    side.text(
        0.205,
        -0.335,
        f"{p['sweepDeg']:g}° mean sweep\nfrom vertical",
        color=sea,
        fontsize=11,
    )
    side.annotate(
        "Integral keel",
        xy=(p["aft"], -0.256),
        xytext=(-0.57, -0.256),
        color=ink,
        arrowprops=dict(arrowstyle="-", color=muted),
    )
    for h in [z[-1], wl, -p["depth"], z[0]]:
        v = rings(lines, np.array([h]), 96)[0]
        top.fill(
            *v[:, :2].T,
            color=("#edf3f4" if h > wl else pale),
            edgecolor=ink if h > wl else sea,
            lw=1.25,
        )
    box(top, x, -p["labWidth"] / 2, length, p["labWidth"])
    top.plot([x, x], [-0.21, 0.21], ":", color=lab)
    top.text(0.06, -0.212, f"Beam   {1000 * p['beam']:.0f} mm", color=ink)
    q = np.linspace(0, 5, 1000)
    xx, yy = plan(q).T
    radius = w / 2 * np.interp((x - a) / (b - a), xx, yy)
    outline(section, -radius, radius)
    box(section, 0, bot, p["labWidth"], z[-1] - bot)
    section.set_xlim(-0.34, 0.34)
    section.text(0.089, -0.244, "Fixed outer\nfairing", color=ink)
    fig.text(
        0.05,
        0.024,
        "Orange shows reserved installation space. Skin, openings, steering and seals still need detail design.",
        color=muted,
        fontsize=10,
    )
    fig.savefig(out / "lines.png", dpi=160)
    plt.close(fig)
