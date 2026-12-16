"""Render the folded sensitivity envelope, separating installation from antenna area."""

import json
import numpy as np
from matplotlib import pyplot as plt
from .em_grid import DIR, LENGTHS
from .prepare import digest, ROOT


def main():
    """Plot same-bearing threshold changes in dB and save a compact evidence table."""
    data = json.loads((DIR / "comparison.json").read_text())
    for name, sha in data["inputs"].items():
        if digest(ROOT / name) != sha:
            raise ValueError(f"Stale comparison input {name}")
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    fixed = data["fixed"]
    lengths = sorted(i for i in LENGTHS if i < 171)
    for style, name, color in [
        ("board", "On-board return", "#29516f"),
        ("wire", "Wire extension", "#b65d16"),
        ("foil", "Foil extension", "#03836f"),
    ]:
        y = np.array([fixed[f"{style}-{length}"]["installed"] for length in lengths])
        left.plot(lengths, y[:, 1], color=color, marker="o", label=name)
        left.fill_between(lengths, y[:, 0], y[:, 1], alpha=0.12, color=color)
    left.set(
        xticks=lengths,
        xlabel="PCB length (mm)",
        ylabel="Extra signal required versus F2 (dB)",
        title="Folded pair with cable and passive conductors",
        ylim=(0, 2.6),
    )
    for tol in [0.5, 1, 2]:
        left.axhline(tol, ls="--", lw=0.85, color="#778899")
    left.legend(frameon=False)
    x = np.arange(3)
    for offset, style, color in [
        (-0.19, "foil-100", "#29516f"),
        (0.19, "foil-130", "#03836f"),
    ]:
        series = [fixed[style][mode][1] for mode in ["free", "cable", "installed"]]
        bars = right.bar(
            x + offset, series, 0.35, color=color, label=style.split("-")[1] + " mm"
        )
        right.bar_label(bars, fmt="%+.2f", padding=3, fontsize=9)
    right.set(
        xticks=x,
        xticklabels=["Free space", "Cable", "Cable +\nconductors"],
        title="Same foil design across three environments",
        ylim=(-2.2, 2.6),
    )
    right.axhline(0, color="#59626c", lw=0.8)
    right.axhline(1, ls="--", lw=0.85, color="#778899")
    right.legend(frameon=False, ncols=2, loc="upper left")
    for ax in [left, right]:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.12)
    fig.suptitle(
        "AIS counterpoise screen   /   fixed matching, worst paired bearing and channel",
        fontsize=15,
    )
    fig.savefig(DIR / "counterpoise.png", dpi=160)
    plt.close(fig)
    data.pop("results")
    (DIR / "screen.json").write_text(json.dumps(data, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
