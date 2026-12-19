"""Report FEM mesh sensitivity, channel cuts and reproducible archive for E2."""

from pathlib import Path
import csv, json, hashlib, zipfile
import numpy as np
import matplotlib.pyplot as plt

root = Path("build/analysis/ais/ethernet/fem")
out = Path("projects/ais/cad/ethernet/E2/FEM")
cases = [
    "dipole1.0",
    "dipole0.75",
    "test1.0",
    "facets1.0",
    "facets0.75",
    "facets0.55",
    "wide0.75",
    "nine1.0",
    "nine0.75",
]


def report():
    """Save linear and dBi cuts with explicit E2 STEP and solver fingerprints."""
    out.mkdir(exist_ok=True)
    files = [
        Path(__file__).relative_to(Path.cwd()).with_name("e2_" + k + ".py") for k in ["mesh", "fem", "pattern"]
    ] + [out.parent / "Left.step"]

    def sha(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    rows = []
    cuts = []
    data = {}
    for key in cases:
        meta = root / (key + ".json")
        files.extend([meta, root / (key + ".msh")])
        m = json.loads(meta.read_text())
        assert m["step"] == sha(out.parent / "Left.step")
        for freq in (
            [162.0] if key.startswith(("dipole", "test")) else [161.975, 162.025]
        ):
            path = root / (key + "-" + str(freq) + ".json")
            files.append(path)
            d = json.loads(path.read_text())
            h = np.array(d["co_dBi"])
            assert (
                np.isfinite(h).all()
                and abs(d["flux"] - 1) < 1e-5
                and np.all(np.array(d["total"]) + 1e-8 >= np.array(d["vertical"]))
            )
            data[key, freq] = d
            rows.append(
                dict(
                    case=key,
                    MHz=freq,
                    tetra=m["tetra"],
                    unknowns=d["ndof"],
                    R=d["ohm"][0],
                    X=d["ohm"][1],
                    flux_ratio=d["flux"],
                    far_ratio=d["far"],
                    minimum=h.min(),
                    maximum=h.max(),
                    weak_deg=h.argmin() * 5,
                    peak_deg=h.argmax() * 5,
                )
            )
            for j, v in enumerate(h):
                cuts.append([key, freq, 5 * j, v, d["total"][18][j]])
    with (out / "convergence.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    with (out / "horizon.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case", "MHz", "azimuth_deg", "vertical_dBi", "total_linear"])
        w.writerows(cuts)
    fig, (ax, bx) = plt.subplots(
        1, 2, figsize=(11, 5.5), subplot_kw={"projection": "polar"}
    )
    fig.subplots_adjust(top=0.78, bottom=0.19, wspace=0.32)
    fig.suptitle(
        "E2   /   Installed AIS directivity at 161.975 MHz", fontsize=16, y=0.975
    )
    for a in (ax, bx):
        a.set_ylim(-9, 4)
        a.set_yticks([-9, -6, -3, 0, 3])
        a.set_rlabel_position(45)
        a.tick_params(labelsize=8)
        a.grid(alpha=0.35)
    ax.set_thetagrids([0, 90, 180, 270], ["Right", "Hatch", "Left", "Rear"])
    bx.set_thetagrids([0, 90, 180, 270], ["Hatch", "Up", "Rear", "Down"])
    ax.set_title("Horizon   /   vertical polarization", pad=24)
    bx.set_title("Elevation   /   total field", pad=24)
    for key, label, color, ls in [
        ("wide0.75", "10 turns, larger domain", "#116d77", "-"),
        ("facets0.55", "10 turns, finer mesh", "#dc7128", "--"),
        ("nine0.75", "9 turns, medium mesh", "#614899", ":"),
    ]:
        d = data[key, 161.975]
        h = d["co_dBi"]
        ax.plot(
            np.deg2rad(np.arange(0, 361, 5)),
            h + h[:1],
            ls,
            color=color,
            lw=2.4,
            label=label,
        )
        a = np.array(d["total"])
        bx.plot(
            np.deg2rad(np.arange(-90, 271, 5)),
            10 * np.log10(np.r_[a[::-1, 18], a[1:, 54]]),
            ls,
            color=color,
            lw=2.4,
        )
    fig.legend(loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.052))
    fig.text(
        0.5,
        0.02,
        "dBi relative to mean total radiation   /   Lossless exterior model   /   Curves clipped at -9 dBi",
        ha="center",
        fontsize=9,
    )
    fig.savefig(out / "pattern.png", dpi=130)
    (out / "hashes.json").write_text(
        json.dumps({f.as_posix(): sha(f) for f in files}, indent=2)
    )
    with zipfile.ZipFile(root.parent / "E2-FEM.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in files + list(out.iterdir()):
            z.write(f)


if __name__ == "__main__":
    report()

