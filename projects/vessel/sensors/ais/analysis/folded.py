"""Tune the two physical W1/F1 ladders into the IC-01 passive receiver.

All frequencies in MHz, lumped values in nH or pF, impedances in ohms.
The F1 reference is a fit to published magnitude, not measured installed data.
Run from the repository root after the mast input export and KiCad netlist exports.
"""

import argparse
import json
import subprocess
from xml.etree import ElementTree as ET
import numpy as np
from scipy.optimize import least_squares
from .mast import read_inputs, geometry, deck, parse, MAST
from .prepare import ROOT, HERE, OUT, REVISION, digest
from .simulate import network, path, db, lin

DIR = OUT.parent / "folded"
CAD = ROOT / "projects/vessel/sensors/ais/cad"
# Approximate readings from Taoglas SPE-14-8-070-C p6 top plot (HAD.A.10).
POINTS = np.array(
    [
        [158, 2.3],
        [161, 4.1],
        [165, 8.1],
        [167, 11.6],
        [169, 16.1],
        [171, 19.4],
        [173, 16.6],
        [175, 12],
        [177, 8.8],
        [179, 6.8],
        [181, 5.2],
        [185, 3.5],
    ]
)
# Nominal SRF assumptions in MHz. HP catalogue typicals, 470 is a separate scenario.
SRF = {
    68: 2000,
    75: 1900,
    82: 1800,
    91: 1650,
    100: 1700,
    110: 1600,
    120: 1550,
    150: 1350,
    180: 1300,
    200: 1250,
    210: 1200,
    220: 1100,
    250: 1050,
    270: 1050,
    300: 990,
    330: 930,
    360: 930,
    390: 880,
    470: 700,
}


def compare_nets(parts):
    """Reject an unexpected feed, changed receiver or coupled floating pad."""
    groups = []
    for name in ("W1", "F1", "F2", "W2"):
        tree = ET.parse(DIR / (name + ".xml"))
        nodes = {
            frozenset(t.get("ref") + "." + t.get("pin") for t in n.findall("node"))
            for n in tree.findall("nets/net")
        }
        values = {
            c.get("ref"): c.findtext("value") for c in tree.findall("components/comp")
        }
        for k, val in parts.items():
            assert np.isclose(
                float(values[k][:-1]) * {"p": 1e-12, "n": 1e-9}[values[k][-1]],
                val,
                atol=1e-17,
            )
        assert frozenset("L7.2 L8.1 D1.1 C1.1".split()) in nodes
        assert any({"D1.2", "L8.2", "J2.2"} <= n for n in nodes)
        for group in (
            ["AE1.1 L7.1"]
            if name.startswith("W")
            else ["AE1.1 L9.1", "L9.2 L7.1", "AE1.2", "AE1.3"]
        ):
            assert frozenset(group.split()) in nodes
        groups.append(
            {
                frozenset(
                    x for x in g if not x.startswith(("AE1.", "L9.")) and x != "L7.1"
                )
                for g in nodes
            }
        )
    assert all(group == groups[0] for group in groups)


def solve_wire(v, d, p):
    """Repeat the W1 NEC2 run for both actual channels and a local frequency sweep."""
    old = json.loads((MAST / "study.json").read_text())
    if digest(MAST / "solver/usr/bin/nec2c") != old["hashes"]["nec2c"]:
        raise ValueError("Unexpected NEC executable")
    names = []
    for key, step, off, fr in [
        ("band", 10, 0, f"2 0 0 {v[0]} {v[1] - v[0]:.8f}"),
        ("scan", 10, 0, "81 0 0 152 0.25"),
        ("fine", 6, 0, "1 0 0 162 0"),
        ("near", 10, p[7], "1 0 0 162 0"),
        ("far", 10, p[8], "1 0 0 162 0"),
    ]:
        names.append(key)
        (DIR / (key + ".nec")).write_bytes(
            deck(geometry(d[2], d[3], "straight", p, off, step), p, fr).encode()
        )
    subprocess.run(
        [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'set -e; cd build/analysis/ais/folded; for f in "$@"; do ../mast/solver/usr/bin/nec2c -i"$f.nec" -o"$f.out"; done',
            "study",
            *names,
        ],
        cwd=ROOT,
        check=True,
    )
    raw = {key: parse(DIR / (key + ".out")) for key in names}
    assert len(raw["scan"]) == 81 and len(raw["band"]) == 2
    assert abs(raw["scan"][40][0] - complex(*old["cases"]["extended"]["ohm"])) < 0.1
    return raw


def ref_fit():
    """Fit a series resonance. Magnitude admits two exact impedance branches."""
    f, rl = POINTS.T

    def error(t):
        r, l, f0 = t
        z = r + 1j * 2 * np.pi * 0.001 * l * (f - f0 * f0 / f)
        return -20 * np.log10(abs((z - 50) / (z + 50))) - rl

    fit = least_squares(
        error, [40, 660, 171], bounds=([1, 490, 168], [49.99, 5000, 174])
    )
    if not fit.success:
        raise RuntimeError(fit.message)
    r, l, f0 = fit.x
    return [(r, l, f0), (2500 / r, 50 * l / r, f0)], np.sqrt(np.mean(error(fit.x) ** 2))


def folded(f, model, q, shift=0):
    """Remove the nominal 270+220 nH reference at resonance, assuming Q=q."""
    r, l, f0 = model
    # Shift the complete reference resonance to stress a changed counterpoise.
    return (
        r
        - 2 * np.pi * 0.001 * f0 * 490 / q
        + 1j * 2 * np.pi * 0.001 * ((l - 490) * f - l * (f0 + shift) ** 2 / f)
    )


def response(f, z, settings, p, quality=None, scale=(1, 1, 1), srf_factor=1):
    """Return available-to-50-ohm transfer and source reflection for each trial.

    Settings columns contain L9, L7 and shunt L8. Zero denotes absence and
    negative shunt denotes a capacitor in pF. ESR is based on effective X/Q.
    """
    a, b, c = np.asarray(settings).T
    w = 2 * np.pi * 0.001 * f

    def coil(n, m):
        sr = np.interp(n, list(SRF), list(SRF.values())) * srf_factor
        x = w * n * m / (1 - (f / sr) ** 2)
        return x * (1j + 1 / (p[5] if quality is None else quality))

    series = coil(a, scale[0]) + coil(b, scale[1])
    shunt = np.where(
        c > 0,
        1 / coil(np.maximum(1, c), scale[2]),
        -c * w * 0.001 * scale[2] * (1j + 1 / p[6]),
    )
    total = z + series
    gamma = (total * (0.02 - shunt) - 1) / (1 + total * (0.02 + shunt))
    transfer = 200 * np.real(z) / abs(50 + total * (1 + 50 * shunt)) ** 2
    assert (
        np.all(np.real(z) > 0)
        and np.all(transfer > 0)
        and np.all(transfer + abs(gamma) ** 2 <= 1 + 1e-7)
    )
    return transfer, gamma


def limits(v, parts, p, ant, settings, **kw):
    """Calculate both incident thresholds using the shared loaded splitter and receiver.

    The vector calculation is checked against the existing scalar path() implementation.
    Antenna tuples contain complex impedance and pre-match directional gain in dBi.
    """
    scores = []
    for ch, (f, (z, gain)) in enumerate(zip(v[:2], ant), 1):
        t, g = response(f, z, settings, p, **kw)
        g = g / lin(p[10])
        av = t / lin(p[10]) / (1 - abs(g) ** 2)
        front, back = network(f, parts, v)
        thru = front[1, 0] * np.sqrt(1 - abs(g) ** 2) / (1 - front[0, 0] * g)
        rho = front[1, 1] + front[1, 0] * g * front[0, 1] / (1 - front[0, 0] * g)
        b = back[ch, 0]
        received = abs(thru * b / (1 - rho * back[0, 0])) ** 2
        refl = back[ch, ch] + b * rho * back[0, ch] / (1 - rho * back[0, 0])
        base = db(1.380649e-23 * 290 * 1000 * v[16]) + v[17]
        level = base + db((lin(v[15]) - abs(refl) ** 2) / received) - gain - db(av)
        check = path(front, back, v, ch, None, g.flat[0])[1] - gain - db(av.flat[0])
        assert abs(check - level.flat[0]) < 1e-8
        scores.append(level)
    return np.stack(scores, axis=-1)


def candidates(pair):
    """Enumerate realizable two- or three-site fits without a topology change."""
    shunt = [
        0,
        *SRF,
        -0.5,
        -1,
        -1.5,
        -2.2,
        -3.3,
        -4.7,
        -6.8,
        -8.2,
        -10,
        -12,
        -15,
        -18,
        -22,
        -27,
        -33,
        -39,
        -47,
    ]
    return np.array(
        [
            (a, b, c)
            for a in (list(SRF)[:-1] if pair else [0])
            for b in SRF
            if b >= a and (b <= 390 if pair else b >= 330)
            for c in shunt
        ]
    )


def plot(raw, fits, report, p):
    """Plot matched input and the gain needed to close the passive link budget."""
    import matplotlib.pyplot as plt

    a, b = report["cases"].values()
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.6), layout="constrained")
    f = np.linspace(152, 172, 81)

    def rl(z, setting):
        return -20 * np.log10(abs(response(f, z, setting, p)[1]))

    blue, orange = "#12677c", "#be5718"
    left.plot(
        f,
        rl(np.array([row[0] for row in raw["scan"]]), a["pick"]),
        color=blue,
        label="Straight wire model",
    )
    for i, m in enumerate(fits):
        left.plot(
            f,
            rl(folded(f, m, p[5]), b["pick"]),
            color=orange,
            ls="--" if i else "-",
            label=f"Folded fit {i + 1}",
        )
    left.axvspan(161.975, 162.025, color="black", lw=1, alpha=0.5)
    left.set(
        xlabel="Frequency (MHz)",
        ylabel="Return loss (dB)",
        title="Matched antenna at 50 Ω  ·  higher is better",
    )
    g = np.linspace(-18, 4)
    straight = max(a["scenarios"]["nominal"]["channels"])
    fold = np.array([max(s["channels"]) for s in b["scenarios"].values()])
    right.axhline(straight, color=blue, label="Straight wire model")
    right.fill_between(
        g,
        fold.min() - g,
        fold.max() - g,
        color=orange,
        alpha=0.4,
        label="Folded scenario range",
    )
    right.set(
        xlabel="Assumed folded gain before matching (dBi)",
        ylabel="Weaker channel threshold (dBm)",
        title="Incident signal needed  ·  lower is better",
    )
    for ax in (left, right):
        ax.grid(alpha=0.18)
        ax.legend(frameon=False)
        ax.spines[["top", "right"]].set_visible(False)
    fig.savefig(DIR / "comparison.png", dpi=165)
    plt.close(fig)


def main():
    """Write the selected fits, tolerance study and hashes under build/analysis/ais."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--measured", choices=["W2", "F1", "F2"])
    parser.add_argument("--ohms", nargs=4, type=float, metavar=("R1", "X1", "R2", "X2"))
    args = parser.parse_args()
    v, parts, d, p = read_inputs()
    compare_nets(parts)
    if args.measured or args.ohms:
        if (
            not args.measured
            or not args.ohms
            or not np.isfinite(args.ohms).all()
            or min(args.ohms[::2]) <= 0
        ):
            parser.error(
                "Provide a board and two finite R X pairs with positive resistance."
            )
        ant = [(complex(r, x), 0.0) for r, x in zip(args.ohms[::2], args.ohms[1::2])]
        choices = candidates(args.measured.startswith("F"))
        values = limits(v, parts, p, ant, choices)
        print("L9 nH, L7 nH, L8 nH (negative = pF), AIS 1/2 normalized dBm at 0 dBi")
        for i in np.argsort(values.max(axis=1))[:5]:
            print(*choices[i], *np.round(values[i], 3))
        return
    raw = solve_wire(v, d, p)
    fits, rms = ref_fit()
    print("Reference branches", fits, "RMSE", rms, flush=True)
    report = dict(revision=REVISION, fit=fits, rmse=rms, cases={})
    for pair in (False, True):
        key = "F1" if pair else "W1"
        choices = candidates(pair)
        scenarios = {}
        if pair:
            for j, model in enumerate(fits):
                for shift in (0, -5, 5):
                    scenarios[f"branch{j}_{shift}"] = [
                        (folded(f, model, p[5], shift), 0.0) for f in v[:2]
                    ]
        else:
            scenarios["nominal"] = [row[:2] for row in raw["band"]]
            for key2 in ("fine", "near", "far"):
                scenarios[key2] = [raw[key2][0][:2]] * 2
        scores = np.array(
            [
                limits(v, parts, p, ant, choices).max(axis=-1)
                for ant in scenarios.values()
            ]
        )
        best = scores.min(axis=1)
        # Minimize worst penalty relative to an individually tuned fixture.
        use = (scores - best[:, None]).max(axis=0) if pair else scores[0]
        idx = int(np.argmin(use))
        pick = choices[idx]
        info = dict(count=len(choices), pick=pick.tolist(), scenarios={}, ranking=[])
        for i in np.argsort(use)[:5]:
            info["ranking"].append((choices[i].tolist(), scores[0, i], use[i]))
        for i, (name, ant) in enumerate(scenarios.items()):
            setting = choices[scores[i].argmin()]
            nominal = limits(v, parts, p, ant, pick)
            z = ant[0][0]
            frac, gamma = response(v[0], z, pick, p)
            trial = [220, 270, 0] if pair else [0, 470, 82]
            result = dict(
                impedance=[z.real, z.imag],
                channels=nominal.tolist(),
                best=setting.tolist(),
                limit=best[i],
                loss=-db(frac),
                rl=-20 * np.log10(abs(gamma)),
                baseline=limits(v, parts, p, ant, trial).max(),
            )
            info["scenarios"][name] = result
            print(key, name, pick, result, flush=True)
        rng = np.random.default_rng(4362)
        base = next(iter(scenarios.values()))
        for percent in (2, 5):
            scales = 1 + rng.uniform(-percent / 100, percent / 100, (3, 4096))
            penalties = (
                limits(v, parts, p, base, pick, scale=scales).max(axis=-1)
                - scores[0, idx]
            )
            info[str(percent)] = np.percentile(penalties, [5, 50, 95]).tolist()
        info["q25_80"] = [
            limits(v, parts, p, base, pick, quality=q).max() for q in (25, 80)
        ]
        info["srf_scale"] = [
            limits(v, parts, p, base, pick, srf_factor=q).max()
            for q in (0.85, 1.15, 1e6)
        ]
        report["cases"][key] = info
        print(
            key,
            info["ranking"],
            info["2"],
            info["5"],
            info["q25_80"],
            info["srf_scale"],
        )
    plot(raw, fits, report, p)
    report["sources"] = {
        str(f.relative_to(ROOT)): digest(f)
        for f in [
            HERE / "folded.py",
            HERE / "mast.py",
            HERE / "simulate.py",
            MAST / "inputs.json",
            MAST / "study.json",
            MAST / "solver/usr/bin/nec2c",
            OUT / "configuration.json",
            OUT / "splitter.zip",
            DIR / "HA.pdf",
            *(DIR / (key + ".xml") for key in ["F1", "F2", "W1", "W2"]),
            *sorted(DIR.glob("*.nec")),
            *(
                CAD / name / (stem + ext)
                for name, stem in [
                    ("wing", "Wing_AIS"),
                    ("folded", "Folded_AIS"),
                    ("compact", "Compact_AIS"),
                    ("straight", "Straight_AIS"),
                ]
                for ext in (".kicad_sch", ".kicad_pcb")
            ),
        ]
    }
    (DIR / "report.json").write_text(json.dumps(report, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
