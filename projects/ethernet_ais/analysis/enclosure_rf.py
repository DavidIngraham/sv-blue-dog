"""E1 antenna and loaded receiver comparison. Run as a module from the repo root.

Fields are power gain in dBi, referenced to accepted antenna power. The model
maps two magnitude-compatible fixture fits onto full-wave deltas. All gains
are vertical co-polar at the horizon with azimuth measured from +x to +y.
"""

from pathlib import Path
import csv, json, hashlib, sys, itertools, platform
import numpy as np
import scipy
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from projects.vessel.sensors.ais.analysis.folded import ref_fit, folded, SRF


cad = Path("projects/ethernet_ais/cad")
data = Path("build/analysis/ais/ethernet")
out = cad / "RF"
out.mkdir(exist_ok=True)
config = json.loads((cad / "rf-config.json").read_text())
freq = np.array(config["frequencies_MHz"])
models, rms = ref_fit()
baseq = config["assumed_Q"]


def digest(file):
    """SHA-256 of exact on-disk bytes."""
    return hashlib.sha256(file.read_bytes()).hexdigest()


def db(x):
    """Convert a positive power ratio to decibels."""
    return 10 * np.log10(x)


def circuit(f, z, parts, q=45, srf=1.0, shift=1.0):
    """Transducer gain and reflection at the C1 line port, MHz/nH/pF.

    Antenna side C2 shunt, series L1, then line side C1 shunt. The inductor
    model uses its unloaded nominal self resonance and effective reactance/Q.
    """
    l, c1, c2 = np.asarray(parts).T
    w = 0.001 * 2 * np.pi * f
    res = np.interp(l, list(SRF), list(SRF.values())) * srf
    xl = w * l * shift / (1 - (f / res) ** 2)
    series = xl * (1j + 1 / q)
    ya, yb = [v * w * 0.001 * (1j + 1 / 500) for v in (c2, c1)]
    branch = 1 + z * ya
    total = z + branch * series
    den = branch + total * yb
    gamma = (total - 50 * den) / (total + 50 * den)
    tr = 200 * z.real / abs(total + 50 * den) ** 2
    if np.any(tr + abs(gamma) ** 2 > 1.000001):
        raise ValueError("active network")
    return tr, gamma


def read(length, step, variant):
    """Load a paired field run and reject mislabeled frequency or geometry."""
    folder = data / f"fdtd-{length}-{step}-{variant}"
    a = json.loads((folder / "field.json").read_text())
    assert (a["length"], a["step"], a["variant"]) == (length, step, variant)
    assert a["scan"][:2] == list(freq)
    g = np.array(a["gain"])
    assert g.shape == (2, 72) and np.isfinite(g).all()
    return (
        np.asarray(a["scan"]),
        np.array(a["ohm"]) @ np.array([1, 1j]),
        g,
        np.array(a["eff"]),
    )


def fields(length, step, variant):
    """Return four reference transports with individually conserved radiation power."""
    f, z, g, eff = read(length, step, variant)
    _, ref, _, _ = read(160, step, "ref")
    for i, model in enumerate(models):
        refz = folded(f, model, baseq)
        for mode, scale in [
            ("series", np.ones_like(f)),
            ("scaled", refz.imag / ref.imag),
        ]:
            za = refz + scale * (z - ref)
            power = scale[:2] * z[:2].real / za[:2].real
            if np.any(za.real <= 0) or np.any(eff * power > 1) or np.any(power <= 0):
                raise ValueError("nonpassive transfer")
            yield str(i) + mode, za, g + db(power[:, None]), eff * power


def path(f, source, length, loss=3.0, offset=0.0, bw=108.0, q=45.0):
    """Power from line plane to chip, normalized to available antenna network power.

    The matched two-port is FL1 with its specified matching networks included.
    The one-way matched coax and printed line transform source reflection.
    """
    w = 2 * np.pi * f * 1e6

    def cap(c):
        return (1 / 500 - 1j) / (w * c * 1e-12)

    def ind(l):
        return (1 / q + 1j) * w * l * 1e-9

    def series(z):
        return np.array([[1, z], [0, 1]], complex)

    def shunt(y):
        return np.array([[1, 0], [y, 1]], complex)

    def ratio(m, load, src):
        a, b, c, d = m.ravel()
        return 4 * src.real * load.real / abs((a + src * c) * load + b + src * d) ** 2

    pre = shunt(1 / cap(0.56)) @ series(cap(100)) @ shunt(1 / ind(100))
    # Matched 50-ohm feed section with assumed total jumper and adapter allowance.
    tl = (0.25 + 0.003 * (length - 34.5)) * np.log(10) / 20 + 1j * w / 299792458 * (
        (length - 34.5) * 0.001 * np.sqrt(3.2) + 0.09 / 0.7
    )
    line = np.array([[np.cosh(tl), 50 * np.sinh(tl)], [np.sinh(tl) / 50, np.cosh(tl)]])
    after = (
        shunt(1 / cap(0.2))
        @ series(cap(8.2) + ind(120))
        @ shunt(1 / cap(100) + 1 / ind(10))
        @ series(ind(120) + cap(8.2) + ind(160))
        @ shunt(1 / cap(3.0))
    )
    rx = 176 - 265j
    delta = 1000 * (f - 162) - offset
    insert = loss + db(1 + (2 * delta / bw) ** 4)
    return (
        db(ratio(line @ pre, 50, 50 * (1 + source) / (1 - source)))
        - insert
        + db(ratio(after, rx, 50))
    )


def scores(n, p, v, choices):
    """Maximin objective across AIS channels, headings and four fixture hypotheses."""
    vals = []
    for _, z, g, _ in fields(n, p, v):
        for i, f in enumerate(freq):
            tr, gm = circuit(f, z[i], choices)
            vals.append(g[i].min() + db(tr) + path(f, gm, n))
    return np.min(vals, axis=0)


def details(n, p, v, choice):
    """Evaluate a frozen match. Keep all channels, fixture hypotheses and azimuths."""
    rows = {}
    for k, z, g, eta in fields(n, p, v):
        f = read(n, p, v)[0]
        tr, gm = circuit(f, z, choice)
        rl = -db(abs(gm) ** 2)
        idx = np.argmin(abs(f[2:] - 162)) + 2
        lo = hi = idx
        while lo > 2 and rl[lo - 1] >= 10:
            lo -= 1
        while hi < len(f) - 1 and rl[hi + 1] >= 10:
            hi += 1
        limits = [float(f[lo]), float(f[hi])] if rl[idx] >= 10 else []
        loaded = np.array([path(f[i], gm[i], n) for i in range(2)])
        realized = g + db(tr[:2, None])
        rows[k] = dict(
            z=[[a.real, a.imag] for a in z[:2]],
            eta=eta.tolist(),
            match_db=db(tr[:2]).tolist(),
            rl=rl[:2].tolist(),
            band=limits,
            realized=realized.tolist(),
            loaded=(realized + loaded[:, None]).tolist(),
            path_db=loaded.tolist(),
        )
    return rows


def stack(rows, key):
    """Collect a result across the four fixture transfers in insertion order."""
    return np.array([a[key] for a in rows.values()])


def writecsv(name, headers, items):
    """Save a single review table with a header row."""
    with (out / name).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(items)


def diagnostic():
    """Read both NEC2 feeds and the 72 vertical power gain samples per channel."""
    results = {}
    for f in sorted((data / "nec").glob("*.out")):
        rows = []
        for block in f.read_text().split("ANTENNA INPUT PARAMETERS")[1:]:
            r, x = map(float, block.splitlines()[3].split()[6:8])
            gains = [
                float(v.split()[2])
                for v in block.split("RADIATION PATTERNS")[1].splitlines()
                if v.strip().startswith("90.00 ")
            ]
            assert len(gains) == 72 and r > 0
            rows.append([r, x, min(gains), max(gains), r * 10 ** (min(gains) / 10)])
        assert len(rows) == 2
        results[f.stem] = rows
    return results


def bound(row, ref, key="realized"):
    """Largest reference advantage at equal azimuth, by channel."""
    return np.max(stack(ref, key) - stack(row, key), axis=(0, 2))


def stats(row):
    """Return gain bounds, ripple, return loss and worst gain through the loaded network."""
    g = stack(row, "realized")
    return [
        g.min(),
        g.max(),
        np.ptp(g, axis=2).max(),
        stack(row, "rl").min(),
        stack(row, "loaded").min(),
    ]


def stress(n, choice):
    """Separate one-at-a-time matching sensitivities. Freeze the antenna model."""
    vals = {}
    for key, q, srf, shift, c in [
        ("nom", 45, 1, 1, 0),
        ("L-5%", 45, 1, 0.95, 0),
        ("L+5%", 45, 1, 1.05, 0),
        ("Q25", 25, 1, 1, 0),
        ("Q65", 65, 1, 1, 0),
        ("SRF-10%", 45, 0.9, 1, 0),
        ("SRF+10%", 45, 1.1, 1, 0),
        ("C2+0.1p", 45, 1, 1, 0.1),
        ("C2-0.1p", 45, 1, 1, -0.1),
    ]:
        x = []
        for _, z, g, _ in fields(n, 8, "base"):
            for i, f in enumerate(freq):
                tr, gm = circuit(f, z[i], choice + [0, 0, c], q, srf, shift)
                x.append([g[i].min() + db(tr) + path(f, gm, n), -db(abs(gm) ** 2)])
        vals[key] = np.min(x, axis=0).tolist()
    return vals


def plots(baseline, rows, summary, tilt):
    """Show absolute co-polar patterns, length trade, elevation and installation changes."""
    ink = "#14304a"
    colors = {171: "#096e68", 155: "#3571bd", 54: "#c05b26"}
    fig = plt.figure(figsize=(14, 10), facecolor="white")
    fig.subplots_adjust(
        top=0.798, bottom=0.12, left=0.083, right=0.95, wspace=0.35, hspace=0.50
    )
    fig.text(
        0.055,
        0.936,
        "E1    /    AIS reception with the coated enclosure",
        size=22,
        weight="bold",
        color=ink,
    )
    fig.text(
        0.055,
        0.895,
        "Modeled vertical polarization   •   161.975 and 162.025 MHz   •   bonded shell, upright in free space unless indicated",
        size=12,
        color=ink,
    )
    a = fig.add_subplot(221, projection="polar")
    b = fig.add_subplot(222)
    c = fig.add_subplot(223)
    d = fig.add_subplot(224)
    phi = np.linspace(0, 2 * np.pi, 73)
    for n, color in colors.items():
        g = stack(baseline[n], "realized")
        lo, hi = np.min(g, axis=(0, 1)), np.max(g, axis=(0, 1))
        a.plot(phi, np.r_[lo, lo[0]], color=color, lw=2, label=f"{n} mm")
        if n != 155:
            a.fill_between(
                phi, np.r_[lo, lo[0]], np.r_[hi, hi[0]], color=color, alpha=0.10
            )
        el = np.arange(90, -91, -5)
        gt = np.array(tilt[str(n)]) + g[:, :, None, :]
        c.plot(el, gt.min(axis=(0, 1, 3)), color=color, lw=2)
    a.set_ylim(-25, -5)
    a.set_yticks([-20, -15, -10, -5])
    a.grid(alpha=0.35)
    a.legend(loc="center left", bbox_to_anchor=(1.19, 0.5), frameon=False)
    a.set_title("Horizon realized gain (dBi)", weight="bold", color=ink, pad=12)
    lengths = list(baseline)
    diffs = [max(bound(baseline[n], baseline[171])) for n in lengths]
    b.plot(lengths, diffs, color=ink, lw=2, marker="o")
    for x, y in zip(lengths, diffs):
        b.annotate(
            f"{y:.2f}",
            (x, y),
            xytext=(0, 9),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )
    for y in [0.5, 1, 2]:
        b.axhline(y, ls="--", color="#a59b88", lw=0.9)
    b.set_xticks(lengths)
    b.set_ylim(-0.2, max(diffs) + 0.8)
    b.set_xlabel("External antenna PCB length (mm)")
    b.set_ylabel("Largest paired loss (dB)")
    b.set_title("Loss relative to the 171 mm control", weight="bold", color=ink, pad=14)
    c.set_title(
        "Elevation cut, weakest bearing (dBi)", weight="bold", color=ink, pad=12
    )
    c.set_xlim(-90, 90)
    c.set_xticks(np.arange(-90, 91, 30))
    c.set_ylim(-36, -6)
    c.set_xlabel("Elevation above horizon (degrees)")
    c.set_ylabel("Vertical realized gain (dBi)")
    for ax in [b, c, d]:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.2)
    keys = ["gap", "wet", "center", "rotate", "standoff", "lead300"]
    labs = [
        "Broken bond",
        "Wet layer",
        "Centered",
        "Board 90°",
        "Lift +35 mm",
        "300 mm lead",
    ]
    for n, delta in [(54, -0.17), (171, 0.17)]:
        vs = [stats(rows[(n, 8, v)])[0] - stats(baseline[n])[0] for v in keys]
        d.barh(np.arange(len(keys)) + delta, vs, height=0.32, color=colors[n])
    d.set_yticks(range(len(keys)), labs)
    d.axvline(0, color=ink, lw=0.9)
    d.set_title("Installation changes, frozen match", weight="bold", color=ink, pad=12)
    d.set_xlabel("Change in minimum realized gain (dB)")
    fig.text(
        0.055,
        0.04,
        "Lines show the lowest prediction across two channels and four reference transfers. Shading spans the 54 and 171 mm model ranges. No physical measurements.",
        size=10,
        color=ink,
    )
    for ext in ["png", "pdf"]:
        fig.savefig(out / ("patterns." + ext), dpi=180)
    plt.close(fig)


def export(baseline, picks, trials, final):
    """Build tabular artifacts with fresh geometry, numerical and design fingerprints."""
    rows = {}
    checks = {}
    raw = {}
    allcases = json.loads((cad / "rf-sweep.json").read_text())
    for key, cases in allcases.items():
        log = (data / f"{key}.log").read_text(errors="replace")
        chunks = log.split("CASE ")[1:]
        if final:
            assert len(chunks) == len(cases), key
        for (n, p, v), chunk in zip(cases, chunks):
            folder = data / f"fdtd-{n}-{p}-{v}"
            if not (folder / "field.json").exists() and not final:
                continue
            assert (
                chunk.startswith(f"{n} {p} {v}")
                and "end-criteria of" in chunk
                and "Traceback" not in chunk
            ), chunk[:60]
            name = folder.name
            checks[name] = [
                digest(folder / "geometry.xml"),
                digest(folder / "field.json"),
            ]
            raw[name] = json.loads((folder / "field.json").read_text())
            if v != "ref":
                rows[(n, p, v)] = details(n, p, v, picks[n])
    summary = []
    for n, r in baseline.items():
        opts = stack(r, "eta") * 100
        summary.append(
            [
                n,
                *picks[n],
                *stats(r),
                opts.min(),
                opts.max(),
                *bound(r, baseline[171]),
                *bound(r, baseline[171], "loaded"),
                trials[n][1],
            ]
        )
    writecsv(
        "trade.csv",
        [
            "mm",
            "L1_nH",
            "C1_pF",
            "C2_pF",
            "gain_min_dBi",
            "gain_max_dBi",
            "max_ripple_dB",
            "min_RL_dB",
            "min_loaded_dB",
            "eff_low_pct",
            "eff_high_pct",
            "loss_A_dB",
            "loss_B_dB",
            "loaded_loss_A_dB",
            "loaded_loss_B_dB",
            "zero_link_loaded_dB",
        ],
        summary,
    )
    scenario = []
    points = []
    for (n, p, v), r in sorted(rows.items()):
        ref = rows.get((171, p, v))
        penalty = list(bound(r, ref)) if ref else ["", ""]
        scenario.append(
            [n, p, v, *stats(r), *penalty, stats(r)[0] - stats(baseline[n])[0]]
        )
        for k, record in r.items():
            for i, f in enumerate(freq):
                for j, (a, c) in enumerate(
                    zip(record["realized"][i], record["loaded"][i])
                ):
                    points.append([n, p, v, k, f, 5 * j, a, c])
    writecsv(
        "scenarios.csv",
        [
            "mm",
            "step",
            "variant",
            "gain_min_dBi",
            "gain_max_dBi",
            "max_ripple_dB",
            "min_RL_dB",
            "min_loaded_dB",
            "loss_A_dB",
            "loss_B_dB",
            "change_dB",
        ],
        scenario,
    )
    writecsv(
        "azimuth.csv",
        [
            "mm",
            "step",
            "variant",
            "transfer",
            "MHz",
            "azimuth_deg",
            "gain_dBi",
            "to_RX_dB",
        ],
        points,
    )
    diagnostics = diagnostic()
    assert 2.1 < diagnostics["0-0-0"][0][2] < 2.25
    controls = [
        json.loads((data.parent / "em" / f"dipole-{i}" / "control.json").read_text())
        for i in [12, 9, 6]
    ]
    tilt = json.loads((data / "elevation.json").read_text())
    provenance = [
        Path(__file__),
        *(
            Path(__file__).parent / f
            for f in [
                "enclosure_fdtd.py",
                "enclosure_cuts.py",
                "enclosure_nec.py",
                "folded.py",
                "enclosure_sweep.ps1",
            ]
        ),
        cad / "rf-config.json",
        cad / "rf-sweep.json",
        cad / "Installation.step",
        data.parent / "mast/solver/usr/bin/nec2c",
        data.parent / "em/dist/openEMS/openEMS.exe",
        data.parent / "em/dist/openEMS/openEMS.dll",
        *cad.glob("*/*.kicad_pcb"),
        *cad.glob("*/source-register.csv"),
        *sorted((data / "nec").glob("*.nec")),
        *sorted((data / "nec").glob("*.out")),
    ]
    if final:
        assert len(rows) == sum(map(len, allcases.values())) - 3
        assert len(diagnostics) == 13
        assert all(0 < e <= 1.05 for v in raw.values() for e in v["eff"])
        assert all(
            a["openEMS"] == "0.37.0"
            and a["solver"] == digest(data.parent / "em/dist/openEMS/openEMS.exe")
            for a in controls
        )
    obj = dict(
        configuration=config,
        hashes={
            str(f.name): digest(f)
            for f in provenance
            if f.name != "source-register.csv"
        },
        registers={
            q: digest(cad / q / "source-register.csv") for q in ["E1", "F4", "F5"]
        },
        fields=checks,
        python=platform.python_version(),
        scipy=scipy.__version__,
        numpy=np.__version__,
        calibration=[models, rms],
        control=controls,
        nec=diagnostics,
        matches={n: ch.tolist() for n, ch in picks.items()},
        baseline=baseline,
        stress={n: stress(n, picks[n]) for n in (54, 155, 171)},
        path_db=[
            [path(f, 0, 54, loss, offset, bw) for f in freq]
            for loss, offset, bw in [(3, 0, 108), (6, -15, 90)]
        ],
    )
    (out / "results.json").write_text(json.dumps(obj, indent=2, allow_nan=False))
    (out / "fields.json").write_text(json.dumps(raw, allow_nan=False))
    (out / "elevation.json").write_text(json.dumps(tilt, allow_nan=False))
    if final:
        plots(baseline, rows, summary, tilt)


def main():
    """Evaluate the design space and save review tables and graphics."""
    lengths = config["pcb_lengths_mm"]
    candidates = np.array(
        list(
            itertools.product(
                [0, 220, 250, 270, 300, 330, 360, 390, 470],
                np.r_[0, np.arange(0.5, 26, 0.5)],
                np.r_[0, np.arange(0.1, 2.01, 0.1)],
            )
        )
    )
    assert candidates.shape == (9828, 3)
    assert np.isclose(circuit(162.0, 50 + 0j, [0.0, 0.0, 0.0])[0], 1)
    assert np.isclose(circuit(162.0, 50 + 0j, [0.0, 0.0, 0.0])[1], 0)
    baseline = {}
    picks = {}
    trials = {}
    for n in lengths:
        s = scores(n, 8, "base", candidates)
        choice = candidates[s.argmax()]
        picks[n] = choice
        rows = baseline[n] = details(n, 8, "base", choice)
        zero = scores(n, 8, "base", np.array([[0, 0, 0]]))[0]
        print(
            n,
            choice,
            round(s.max(), 2),
            round(zero, 2),
            np.round(stack(rows, "realized").min(axis=(1, 2)), 2),
            np.round(stack(rows, "rl").min(axis=1), 1),
            flush=True,
        )
        trials[n] = [s.max(), zero]
    export(baseline, picks, trials, "--partial" not in sys.argv)


if __name__ == "__main__":
    main()
