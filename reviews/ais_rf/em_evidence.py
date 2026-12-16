"""Validate the completed IC-01 sweeps and emit a compact antenna decision record.

All thresholds are incident dBm. Positive paired changes are worse than F2.
Mesh deltas compare the same channel, bearing, hypothesis and wetness.
"""

import json
import numpy as np
from matplotlib import pyplot as plt
from .prepare import ROOT, HERE, REVISION, digest
from .em_transfer import EM, transfer as apply_fit
from .folded import ref_fit, POINTS, folded, limits, candidates, response
from .mast import read_inputs


def span(x):
    """Return minimum and maximum of a numeric array."""
    return [float(np.min(x)), float(np.max(x))]


def plot(results):
    """Compare relative thresholds, horizon patterns and 50-ohm port bandwidth."""
    fig = plt.figure(figsize=(12, 8.6))
    ax = fig.add_axes([0.08, 0.59, 0.89, 0.35])
    polar = fig.add_axes([0.06, 0.075, 0.4, 0.345], projection="polar")
    rl = fig.add_axes([0.55, 0.09, 0.42, 0.33])
    labels = [
        "100 mm foil¹",
        "130 mm foil",
        "130 mm wire",
        "150 mm foil",
        "150 mm F3",
        "171 mm F2",
        "214 mm F1",
    ]
    keys = [
        "foil-100-bare",
        "foil-130",
        "wire-130",
        "foil-150",
        "board-150",
        "board-171",
        "board-214",
    ]
    for i, (weather, color) in enumerate([("Dry", "#07586b"), ("Wet", "#c05c25")]):
        label = "wet" + str(i)
        values = [results[k]["penalty_dB"][label][1] for k in keys]
        bars = ax.bar(
            np.arange(len(keys)) + (i - 0.5) * 0.36,
            values,
            0.35,
            color=color,
            label=weather,
        )
        ax.bar_label(bars, fmt="%+.2f", padding=3, fontsize=9)
        cases = results["board-150"]["cases"]
        row = cases[label + "-p3-series-0"]
        pattern = np.min(row["realized_dBi"], axis=0)
        polar.plot(
            np.deg2rad(np.arange(0, 361, 15)), np.r_[pattern, pattern[0]], color=color
        )
        curves = np.array(
            [r["scan_rl_dB"] for k, r in cases.items() if k.startswith(label)]
        )
        f = np.linspace(150, 180, 121)
        rl.fill_between(
            f, curves.min(axis=0), curves.max(axis=0), color=color, alpha=0.16
        )
        rl.plot(f, row["scan_rl_dB"], color=color)
    ax.set(
        xticks=np.arange(len(keys)),
        xticklabels=labels,
        ylabel="Extra incident signal (dB)",
        ylim=(-2.5, 3.2),
        title="Largest paired change from F2 across AIS channels, bearings, meshes and fit hypotheses",
    )
    ax.axhline(1, ls="--", color="#8d5948", lw=1)
    ax.axhline(0, color="#808990", lw=0.8)
    ax.legend(ncols=2, frameon=False)
    ax.set_xlabel(
        "¹ 100 mm folded model omits both cans.  Dashed line marks the 1 dB study target.",
        fontsize=9,
    )
    rl.axhline(10, ls="--", lw=0.9, color="gray")
    rl.axvspan(161.975, 162.025, color="#333333", lw=1)
    rl.set(
        xlabel="Frequency (MHz)",
        ylabel="Return loss (dB)",
        title="F3 fixed match   /   shaded scenario range",
    )
    polar.set_title(
        "F3 horizon gain (dBi)   /   3 mm, lower-R series fit", pad=18, fontsize=11
    )
    polar.set_ylim(-40, 0)
    polar.set_yticks([-30, -20, -10])
    for a in [ax, rl]:
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", alpha=0.16)
    fig.savefig(EM / "installed.png", dpi=160)
    plt.close(fig)


def tolerance(results, fits):
    """Stress the F3 trial BOM against nominal F2 at every paired bearing.

    Keep each draw fixed across all environmental cases. Use the maximum
    difference over both channels, both grids and all 24 bearings per draw.
    """
    v, parts, _, p = read_inputs()
    trial = results["board-150"]
    reference = results["board-171"]["cases"]
    rng = np.random.default_rng(4362)
    draws = rng.uniform(-1, 1, (3, 4096))
    all_penalties = []
    match = []
    mesh = {}
    for label, row in trial["cases"].items():
        wet, pitch, method, branch = label.split("-")
        field = json.loads((EM / row["field"] / "field.json").read_text())
        ref = json.loads(
            (EM / f"ref-160.1-wet0-can0-{pitch}" / "field.json").read_text()
        )
        z, gain, _ = apply_fit(field, ref, fits[int(branch)], method, p)
        ant = [(a, float(min(b))) for a, b in zip(z[:2], gain, strict=True)]
        base = limits(v, parts, p, ant, trial["parts"])
        diff = np.array(row["threshold_dBm"]) - np.array(
            reference[label]["threshold_dBm"]
        )
        mesh[label] = diff
        penalties = []
        for tol in [0.02, 0.05]:
            perturbed = limits(v, parts, p, ant, trial["parts"], scale=1 + tol * draws)
            penalties.append(np.max(perturbed - base + diff.max(axis=1), axis=1))
        all_penalties.append(penalties)
        for f, a in zip(v[:2], z[:2], strict=True):
            match.append(-20 * np.log10(abs(response(f, a, candidates(True), p)[1])))
    worst = np.max(all_penalties, axis=0)
    convergence = max(
        np.max(abs(d - mesh[k.replace("p3", "p4")]))
        for k, d in mesh.items()
        if "p3" in k
    )
    return dict(
        percentiles=[5, 50, 95],
        tolerances_pct=[2, 5],
        draws=draws.shape[1],
        worst_penalty_dB=np.percentile(worst, [5, 50, 95], axis=1).T.tolist(),
        paired_mesh_delta_dB=convergence,
        best_worst_RL_dB=np.max(np.min(match, axis=0)),
    )


def main():
    """Reject incomplete simulations before writing review files."""
    v, _, _, p = read_inputs()
    transfer = json.loads((EM / "transfer.json").read_text())
    results = transfer["results"]
    for file, sha in transfer["sources"].items():
        assert digest(ROOT / file) == sha, file
    logs = {}
    for log in EM.glob("*.log"):
        raw = log.read_text(errors="replace")
        if raw.startswith("{'case':"):
            assert (
                "end-criteria of -50.00dB reached" in raw and "Traceback" not in raw
            ), log
            logs[log.name] = raw
    files = list(EM.glob("*/field.json"))
    assert len(files) == len(logs) == 37, (len(files), len(logs))
    for f in files:
        row = json.loads(f.read_text())
        assert any(row["geometry"] in s for s in logs.values()), f
        assert np.shape(row["vertical_dBi"]) == (2, 24)
    controls = []
    for n in [12, 9, 6]:
        r = json.loads((EM / f"dipole-{n}/control.json").read_text())
        assert r["source"] == digest(HERE / "em_control.py")
        assert (
            "end-criteria of -60.00dB reached" in (EM / f"control-{n}.log").read_text()
        )
        assert max(abs(np.array(r["directivity_dBi"]) - 2.15)) < 0.1
        assert min(r["efficiency"]) > 0.98 and max(r["efficiency"]) < 1.02
        controls.append(r)
    fits, rms = ref_fit()
    f, obs = POINTS.T
    for fit in fits:
        z = folded(f, fit, p[5]) + 2 * np.pi * 0.001 * 490 * (1j * f + fit[2] / p[5])
        prediction = -20 * np.log10(abs((z - 50) / (z + 50)))
        assert abs(np.sqrt(np.mean((prediction - obs) ** 2)) - rms) < 1e-8
    study = {}
    for key, design in results.items():
        record = study[key] = dict(
            parts=design["parts"], regret=design["regret_dB"], states={}
        )
        for wet, delta in design["penalty_dB"].items():
            cases = {k: r for k, r in design["cases"].items() if k.startswith(wet)}
            paired = []
            for label, r in cases.items():
                other = cases.get(label.replace("-p3-", "-p4-"))
                if "-p3-" in label and other:
                    paired.append(
                        np.abs(
                            np.array(r["threshold_dBm"])
                            - np.array(other["threshold_dBm"])
                        )
                    )
            record["states"][wet] = dict(
                relative=delta,
                mesh_dB=float(np.max(paired)) if paired else None,
                efficiency=span([r["eta"] for r in cases.values()]),
                realized_dBi=span([r["realized_dBi"] for r in cases.values()]),
                thresholds=[
                    span([r["threshold_dBm"][ch] for r in cases.values()])
                    for ch in range(2)
                ],
                rl_dB=span([r["rl_dB"] for r in cases.values()]),
                band10_MHz=[r["band_MHz"] for r in cases.values()],
            )
        worst = max(x[1] for x in design["penalty_dB"].values())
        record["passes_dB"] = (
            [tol for tol in (0.5, 1, 2) if worst <= tol]
            if len(record["states"]) == 2
            else None
        )
    grid = json.loads((EM / "grid/results.json").read_text())
    assert len(grid["cases"]) == 134
    for key in [
        "board-171",
        "foil-150",
        "board-150",
        "foil-130",
        "foil-100",
        "separate-100",
    ]:
        data = [r for step in (7, 10) for r in grid["cases"][f"{key}-{step}-installed"]]
        study[key if key != "foil-100" else "foil-100-bare"]["currents"] = {
            part: span([r["current_ratio"][part] for r in data])
            for part in ["harness", "spar", "comms"]
        }
    assert len(results["foil-150"]["cases"]) == 16
    for key in [
        "foil-150",
        "board-150",
        "foil-130",
        "wire-130",
        "foil-100-bare",
        "separate-100",
    ]:
        assert all(s["mesh_dB"] is not None for s in study[key]["states"].values())
    report = dict(
        revision=REVISION,
        channels_MHz=v[:2],
        controls=controls,
        reference_rms_dB=rms,
        f3_tolerance=tolerance(results, fits),
        study=study,
        sources=transfer["sources"],
        artifacts={
            str(f.relative_to(ROOT)): digest(f)
            for f in [
                HERE / "em_evidence.py",
                EM / "transfer.json",
                EM / "grid/results.json",
                EM.parent / "folded/HA.pdf",
            ]
        },
    )
    plot(results)
    (EM / "installed.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    for k, r in study.items():
        print(
            k,
            r["parts"],
            r["passes_dB"],
            [round(v["relative"][1], 3) for v in r["states"].values()],
        )


if __name__ == "__main__":
    main()
