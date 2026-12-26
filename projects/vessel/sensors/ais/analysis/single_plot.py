"""Plot the stored single-radio trial counts, rejecting stale source fingerprints."""

import json
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from .single import DEST, ROOT, digest


def main():
    """Compare acquisition, quantizer sensitivity and a deliberate LO shift."""
    record = json.loads((DEST / "trials.json").read_text())
    if any(digest(ROOT / p) != h for p, h in record["hashes"].items()):
        raise RuntimeError("Refresh trials")
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.9))
    fig.subplots_adjust(left=0.062, right=0.985, bottom=0.19, top=0.74, wspace=0.22)
    fig.text(
        0.06,
        0.907,
        "Can one radio read both AIS channels?",
        size=20,
        weight="bold",
        color="#14344a",
    )
    fig.text(
        0.06,
        0.836,
        "Simulated frame recovery   /   256 paired trials per setting   /   125 ksample/s complex input",
        color="#476579",
        size=11,
    )
    colors = ["#037c74", "#c3552a", "#4766ae", "#774783"]

    def line(i, k, label, group, field="weak", **filters):
        rows = [
            r
            for r in record["rows"]
            if r["group"] == group and all(r[key] == v for key, v in filters.items())
        ]
        assert rows
        axes[i].plot(
            [r["eb" if i == 0 else "gap"] for r in rows],
            [r[field] / r["n"] for r in rows],
            color=colors[k],
            marker=["o", "s", "^", "D"][k],
            markersize=4,
            linewidth=2,
            label=label,
        )

    line(0, 0, "A alone", "noise", alone=True)
    line(0, 1, "Both correct", "noise", "both", alone=False)
    for i, b in enumerate((8, 10, 12, 16)):
        line(1, i, f"{b} bits", "range", bits=b)
    line(2, 1, "Centered", "mirror", image=40)
    line(2, 0, "Shifted, A weak", "shift", side=0)
    line(2, 2, "Shifted, B weak", "shift", side=1)
    for i, (ax, title) in enumerate(
        zip(
            axes,
            [
                "Equal signal powers",
                "Weak frame by quantizer",
                "40 dB mirror suppression",
            ],
            strict=True,
        )
    ):
        ax.set_title(title, loc="left", color="#14344a", weight="bold", pad=12)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_ylim(-0.035, 1.05)
        ax.set_xlabel(
            "Energy per bit / noise density (dB)"
            if not i
            else "Signal power difference (dB)"
        )
        ax.spines[:].set_visible(False)
        ax.grid(axis="y", color="#dbe4ea")
        ax.tick_params(length=0, labelcolor="#476579")
        ax.legend(
            frameon=False,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.15),
            fontsize=9,
            ncol=2,
        )
    fig.savefig(DEST / "recovery.png", dpi=160, bbox_inches="tight")


if __name__ == "__main__":
    main()
