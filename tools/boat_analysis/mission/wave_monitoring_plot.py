"""Plot recorded paired operating values without re-evaluating vessel physics."""

from pathlib import Path


def comparison_plot(rows, directory):
    """Write a labeled static comparison for the 0.8 m, 5 s west-wind cases.

    Bars show diagnostic numerical values; hatching denotes missing observation
    eligibility. The full CSV is authoritative for the sweep's actual values and
    coverage flags. No aggregate score or physical winner is computed here.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np

    subset = [
        r
        for r in rows
        if r["waveHeightM"] == 0.8
        and r["wavePeriodS"] == 5
        and r["windFromDeg"] == 270
        and r["task"] != "station"
    ]
    keys = sorted({(r["windMps"], r["currentMps"], r["task"]) for r in subset})
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True, layout="constrained")
    for offset, modality, color in (
        (-0.18, "electric", "#3267a8"),
        (0.18, "motorSailing", "#d27b27"),
    ):
        selected = [
            next(
                r
                for r in subset
                if (r["windMps"], r["currentMps"], r["task"]) == key
                and r["modality"] == modality
            )
            for key in keys
        ]
        for ax, metric in zip(axes, ("motorW", "groundProgressMps"), strict=True):
            bars = ax.bar(
                np.arange(len(keys)) + offset,
                [r[metric] for r in selected],
                width=0.36,
                color=color,
                label="Electric" if modality == "electric" else "Motor-sailing",
            )
            for bar, row in zip(bars, selected, strict=True):
                if not row["observationEligible"]:
                    bar.set_hatch("///")
                    bar.set_edgecolor("#333333")
                if not row["modelCovered"]:
                    bar.set_alpha(0.3)
            ax.grid(axis="y", alpha=0.2)
    axes[0].set_ylabel("Motor bus power (W)")
    axes[1].set_ylabel("Ground progress (m/s)")
    axes[1].set_xticks(
        range(len(keys)),
        [f"{w:g} m/s wind\n{u:g} m/s current\n{t}" for w, u, t in keys],
    )
    axes[0].legend(ncol=2, loc="upper left")
    axes[0].set_title(
        "Conditional operating comparison: 0.8 m regular waves, 5 s period, waves and wind upriver"
    )
    fig.supxlabel(
        "Hatching: provisional sampling-motion limit not met. Faded: outside model guards. Uncalibrated mechanism screen."
    )
    for suffix in ("svg", "png"):
        fig.savefig(Path(directory) / f"operating-comparison.{suffix}", dpi=160)
    plt.close(fig)
