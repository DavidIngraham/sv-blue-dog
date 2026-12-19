"""Replay a reserved upwind case with its exact estimator observations and plot gaps."""

import argparse
import math
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from tools.boat_analysis import sailing_loop as loop
from . import avoidance_challenge as traffic


def plot(out, row):
    """Plot time in seconds, preserving missing intervals rather than filling with zero."""
    frames = row["trace"]["frames"]
    grants = [f["ns"] / 1e9 for f in frames]
    current = row["job"]["scenario"]["current"]
    matches = [f["current_match"] for f in frames]
    times = [m["capture_ms"] / 1000 if m else float("nan") for m in matches]
    score = row["metrics"]["current"]
    if sum(m is not None for m in matches) != score["comparisons"]:
        raise ValueError("Trace must include all capture-aligned current matches")

    navy, green, amber, light = "#153752", "#00796f", "#b55327", "#d6eee9"
    plt.rcParams.update(
        {"svg.fonttype": "none", "svg.hashsalt": "w105-current", "font.size": 10}
    )
    fig, axes = plt.subplots(4, 1, sharex=True, figsize=(11, 6.6))
    fig.text(
        0.09,
        0.955,
        "Which headings constrain the current?",
        fontsize=16,
        weight="bold",
        color=navy,
    )
    fig.text(
        0.09,
        0.916,
        f"NR-01-W105   /   seed {row['job']['seed']}   /   {row['metrics']['tacks']} tacks   /   "
        f"{score['comparisons']:,} current estimates in {score['grants']:,} control cycles",
        color=navy,
    )
    axes[0].plot(grants, [math.degrees(f["yaw"]) for f in frames], c=navy, lw=1.5)
    axes[0].set_ylabel("Heading\n(deg)")
    for i, (k, label) in enumerate((("east_mps", "East"), ("north_mps", "North"))):
        ax = axes[i + 1]
        truth = current[i]
        err = [m["estimate"][k] if m else float("nan") for m in matches]
        ax.axhline(truth, c=amber, lw=1.4, ls="--", label="Simulated flow")
        ax.plot(times, err, c=green, lw=1.6, label="Conditional fit")
        ax.set_ylabel(f"{label} flow\n(m/s)")
        bottom, top = ax.get_ylim()
        ax.set_ylim(min(bottom, truth - 0.1), max(top, truth + 0.1))
    for side, color, ls in (("truth", amber, "--"), ("estimate", green, "-")):
        leeway = [
            math.degrees(m[side]["leeway_rad"])
            if m and m[side]["leeway_rad"] is not None
            else float("nan")
            for m in matches
        ]
        axes[3].plot(times, leeway, c=color, lw=1.4, ls=ls)
    axes[3].set_ylabel("Leeway\n(deg)")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#b4c8cf")
        ax.grid(axis="y", color="#e1e8ec", lw=0.6)
        ax.tick_params(colors=navy)
        ax.set_xlim(0, grants[-1])
        ax.fill_between(
            grants,
            0,
            1,
            where=[m is not None for m in matches],
            color=light,
            transform=ax.get_xaxis_transform(),
            lw=0,
            zorder=-2,
            step="mid",
        )
    axes[-1].set_xlabel("Time since launch (s)")
    fig.legend(
        *axes[1].get_legend_handles_labels(),
        loc="upper right",
        bbox_to_anchor=(0.991, 0.984),
        frameon=False,
    )
    fig.text(
        0.09,
        0.031,
        "Shading marks a valid current readout. Leeway uses paired captures only. Positive angles are toward port.",
        color=navy,
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.036, 0.99, 0.91), h_pad=0.65)
    fig.savefig(out / "current.svg", metadata={"Date": None})
    fig.savefig(out / "current.png", dpi=125)
    plt.close(fig)


def replay(study, out, binary, index=9):
    """Enable trace for a specified trial job and verify every saved metric before plotting."""
    provenance = traffic.read(study / "provenance.json")

    def read(name):
        return traffic.read(study / name, provenance["artifacts"][name])

    if traffic.sha(binary) != provenance["build"]["sha256"]:
        raise ValueError("Use the executable recorded with the comparison")
    batch = read("batch.json")
    expected = read("results.json")[index]
    job = batch["jobs"][index]
    if (
        job != expected["job"]
        or job["scenario"]["name"] != "beat"
        or not job.get("estimation_trial")
        or job["trace"]
    ):
        raise ValueError("Expected a headless upwind estimator trial")
    batch = batch | dict(workers=1, jobs=[job | dict(trace=True)])
    runner = os.path.relpath(binary.resolve(), loop.CRATE).replace("\\", "/")
    (row,) = loop.execute(runner, batch)
    if row["metrics"] != expected["metrics"] or row["job"] != batch["jobs"][0]:
        raise ValueError("Traced upwind result diverged from the paired run")
    out.mkdir(parents=True, exist_ok=False)
    loop.write(out / "batch.json", batch)
    loop.write(out / "results.json", [row])
    plot(out, row)
    loop.write(
        out / "provenance.json",
        dict(
            jobIndex=index,
            parent=traffic.sha(study / "provenance.json"),
            executable=traffic.sha(binary),
            driver=traffic.sha(Path(__file__)),
            artifacts={p.name: traffic.sha(p) for p in out.iterdir() if p.is_file()},
        ),
    )
    print(out.resolve(), row["metrics"]["current"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--index", type=int, default=9)
    parser.add_argument("--binary", type=Path, default=traffic.DEFAULT)
    options = parser.parse_args()
    replay(options.study, options.output, options.binary, options.index)
