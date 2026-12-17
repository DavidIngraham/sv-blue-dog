"""Draw the fixed-roll flooding sensitivity directly from the two H1 case records."""

import argparse
import json

from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import PchipInterpolator


def draw(folder):
    """Plot the two pitch roots at the same scale. Fail on mixed baselines."""
    data = json.loads((folder / "H1/candidate.json").read_text())
    analysis = json.loads((folder / "flood.json").read_text())
    if data["fingerprint"] != analysis["fingerprint"]:
        raise ValueError("Flooding study and hull differ")
    st = np.asarray(data["geometry"]["stationsM"])
    shape = PchipInterpolator(st[:, 0], st[:, 1:])
    z = np.linspace(st[0, 0], st[-1, 0], 600)
    a, b, _ = shape(z).T
    stern = data["chassis"]["sternX"]
    dark = "#153647"
    fig, axes = plt.subplots(1, 2, figsize=(14.4, 6.2), facecolor="#f8faf9")
    fig.subplots_adjust(left=0.04, right=0.96, wspace=0.07, bottom=0.26, top=0.75)
    fig.text(
        0.044,
        0.92,
        "BLUE DOG    /    SC-01    +    C1",
        fontsize=11,
        color="#086e72",
        weight="bold",
    )
    fig.text(
        0.043,
        0.839,
        "If the main equipment bay floods",
        fontsize=24,
        color=dark,
        weight="bold",
    )
    fig.text(
        0.955,
        0.865,
        f"{data['geometry']['massKg']:.2f} kg   /   fresh water   /   pump off",
        ha="right",
        fontsize=13,
        color=dark,
    )
    for ax, case, station in zip(
        axes,
        [analysis, analysis["trial"]],
        [data["chassis"]["bowX"], analysis["trial"]["bowXmm"] / 1000],
        strict=True,
    ):
        row = case["cases"]["up to lab clearance"][-1]
        tilt = np.deg2rad(row["pitchBowDownDeg"])
        c, s = np.cos(tilt), np.sin(tilt)

        def xy(x, h):
            return x * c + h * s, h * c - x * s

        waterline = c * st[-1, 0] - s * st[-1, 2] - row["bowMm"] / 1000
        ax.axhspan(-0.6, waterline, color="#cbe3ee", alpha=0.75)
        X, Y = xy(np.r_[a, b[::-1], a[0]], np.r_[z, z[::-1], z[0]])
        ax.fill(X, Y, color="#fff7ec")
        for u, v in [(a, np.clip(stern, a, b)), (np.clip(station, a, b), b)]:
            ax.fill(*xy(np.r_[u, v[::-1]], np.r_[z, z[::-1]]), color="#49a09c")
        m = z <= row["capM"]
        ax.fill(*xy(np.r_[a[m], b[m][::-1]], np.r_[z[m], z[m][::-1]]), color="#49a09c")
        ax.plot(X, Y, color=dark, lw=1.7)
        ax.axhline(waterline, color="#1170a1", ls="--", lw=1.6)
        ax.set_xlim(-0.74, 0.74)
        ax.set_ylim(-0.59, 0.40)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(
            f"Forward wall at +{1000 * station:.0f} mm",
            loc="left",
            color=dark,
            weight="bold",
            fontsize=14,
        )
        ax.text(
            0.02,
            -0.085,
            f"Bow clearance  {row['bowMm']:+.0f} mm",
            transform=ax.transAxes,
            weight="bold",
            fontsize=12,
            color="#156753" if row["bowMm"] > 0 else "#a03a18",
        )
        ax.text(
            0.02,
            0.028,
            f"{row['pitchBowDownDeg']:.1f}° bow down",
            transform=ax.transAxes,
            color=dark,
            fontsize=11,
        )
    fig.text(
        0.045,
        0.122,
        "Teal shows the credited end compartments and lower keel. The dashed line shows the static water surface.",
        color=dark,
        fontsize=12,
    )
    fig.text(
        0.045,
        0.064,
        "Assumes a sealed keel to 6 mm below the lab, fixed dry mass and centre of gravity, and zero roll. Flooded stability remains unverified.",
        color="#486879",
        fontsize=11,
    )
    fig.savefig(folder / "flood.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    draw(parser.parse_args().folder)
