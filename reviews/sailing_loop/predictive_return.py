"""Trace the pass and first post-encounter sample on exact paired native jobs."""

import argparse
from math import dist
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

from .predictive import loop, traffic


def events(row):
    """Extract observed mode times and sampled truth at 100 ms frame resolution."""
    trace = row["trace"]
    m = row["metrics"]
    fs = trace["frames"]
    nearest = min(fs, key=lambda f: dist(f["p"][:2], f["actor"][:2]))
    modes = {f["ns"] // 1000000: f["command"]["mode"] for f in fs}
    closest = nearest["ns"] // 1000000
    returns = [
        t
        for t in m["samples_ms"]
        if t > closest and modes[t] in ("Sail", "Tack", "Jibe")
    ]
    first = next(p for p in trace["received"] if p["channel"] == 4 and p["count"])
    return dict(
        firstReportMs=first["received"],
        firstTurnMs=m["avoid_ms"],
        nearestFrameMs=closest,
        closestM=m["min_clearance_m"],
        afterPassSampleMs=returns[0] if returns else None,
        returnedSamples=len(returns),
        terminal=m["terminal"],
        cells=m["cells"],
        elapsedMs=m["time_ms"],
    )


def plot(ax, title, pair):
    """Compare full east/north histories, including drift after retrieval request."""
    normal, candidate = pair
    ax.set_title(title, loc="left", weight="bold", fontsize=12, pad=9, color="#153752")
    ax.set_xlim(-18, 60)
    ax.set_ylim(-16, 25)
    ax.set_aspect("equal")
    ax.axhspan(-12, 12, xmin=18 / 78, xmax=73 / 78, color="#e9f3ef", zorder=0)
    for x in [0, 10, 20, 30, 40, 50, 55]:
        ax.plot([x, x], [-12, 12], lw=0.65, color="#b5cdc6")
    ax.plot([0, 55], [0, 0], ls="--", lw=1, color="#73908c")
    ax.add_patch(Circle((55, 0), 4, ec="#55736c", fill=False, lw=1))
    ax.spines[["right", "top"]].set_visible(False)
    ax.set_xlabel("East (m)")
    ax.set_ylabel("North (m)")
    ax.set_xticks([-10, 0, 10, 20, 30, 40, 50, 55])
    ax.set_yticks([-12, 0, 12, 24])
    fs = candidate["trace"]["frames"]
    nearest = min(fs, key=lambda f: dist(f["p"][:2], f["actor"][:2]))
    ax.plot(
        *zip(*(f["actor"][:2] for f in fs if f["ns"] <= 30e9)),
        color="#754f91",
        lw=1.7,
        ls="--",
        label="Traffic (first 30 s)",
    )
    ax.plot(*nearest["actor"][:2], "D", color="#754f91", ms=5)
    ax.plot(*zip(nearest["p"][:2], nearest["actor"][:2]), lw=1, color="#35365a", ls=":")
    ax.plot(
        *zip(*(f["p"][:2] for f in normal["trace"]["frames"])),
        lw=2,
        color="#c55d38",
        label="Fixed turn",
    )
    ax.plot(
        *zip(*(f["p"][:2] for f in fs)),
        lw=1.6,
        color="#007a73",
        label="Predicted pass and return",
    )
    samples = set(candidate["metrics"]["samples_ms"])
    ax.scatter(
        *zip(*(f["p"][:2] for f in fs if f["ns"] // 1000000 in samples)),
        s=15,
        facecolor="#007a73",
        edgecolor="white",
        lw=0.45,
        zorder=4,
        label="Eligible reading",
    )
    ax.plot(*nearest["p"][:2], "o", color="#153752", ms=5, zorder=5)


def review(folder, binary):
    """Verify every displayed metric before exporting the paired paths."""
    runner = os.path.relpath(binary.resolve(), loop.CRATE).replace("\\", "/")
    summary = traffic.read(folder / "summary.json")
    if traffic.sha(binary) != summary["binary"]:
        raise ValueError("Use the paired runner")
    details = {}
    plt.rcParams.update(
        {"svg.fonttype": "none", "svg.hashsalt": "nr01-passing", "font.size": 9}
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.35))
    for ax, (tag, i, title) in zip(
        axes,
        [
            ("development", 0, "Upwind intercept"),
            ("retained", 131, "Vessel approaching from astern"),
        ],
        strict=True,
    ):
        expected = []
        for policy in ("upwind", "predictive"):
            key = f"{tag}/{policy}-results.json"
            expected.append(traffic.read(folder / key, summary["artifacts"][key])[i])
        jobs = [r["job"] | dict(trace=True) for r in expected]
        key = f"{tag}/predictive-batch.json"
        data = traffic.read(folder / key, summary["artifacts"][key])
        pair = loop.execute(runner, data | dict(jobs=jobs, workers=1))
        if [r["metrics"] for r in pair] != [r["metrics"] for r in expected]:
            raise ValueError("Traced metrics differ")
        details[tag] = dict(index=i, **{r["job"]["policy"]: events(r) for r in pair})
        plot(ax, title, pair)
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        ncol=4,
        loc="lower center",
        frameon=False,
        bbox_to_anchor=(0.5, 0.055),
    )
    fig.text(
        0.5,
        0.025,
        "The dotted line joins the vessels at closest approach in the predictive replay. Shading marks the sampling strip.",
        ha="center",
        color="#395264",
    )
    fig.tight_layout(rect=(0, 0.14, 1, 1), w_pad=2.2)
    fig.savefig(folder / "return.svg", metadata={"Date": None})
    fig.savefig(folder / "return.png", dpi=115)
    loop.write(
        folder / "return.json",
        dict(
            details=details,
            driver=traffic.sha(Path(__file__)),
            plot=traffic.sha(folder / "return.svg"),
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=loop.WORK / "passing-review")
    parser.add_argument(
        "--binary", type=Path, default=loop.WORK / "target/release/river"
    )
    args = parser.parse_args()
    review(args.out, args.binary)
