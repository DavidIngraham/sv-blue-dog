"""Compare total antenna efficiencies at the E1 SMA. All lengths in mm.

PEC wire currents supply surface-loss estimates. An adjustable, finite-Q
L section is fitted separately to each antenna, frozen between channels.
"""

import math, json, csv, hashlib
from pathlib import Path
import numpy as np
from .height160_wire import initial, geometry, c, e, cad, directory

root = directory.parent
out = cad / "RF" / "height160"
out.mkdir(exist_ok=True)
freq = np.array(e["frequencies_MHz"])


def wire(key, trial, material="bronze", factor=2, scan=False):
    """Return rows of radiation resistance, reactance, loss and horizon directivity."""
    body, groups = geometry(**trial)
    assert (directory / (key + ".nec")).read_bytes() == body.encode()
    chunks = (
        (directory / (key + ".out")).read_text().split("ANTENNA INPUT PARAMETERS")[1:]
    )
    fs = np.arange(157, 167.1, 0.5) if scan else freq
    result = []
    for f, chunk in zip(fs, chunks, strict=True):
        r, x = map(float, chunk.splitlines()[3].split()[6:8])
        norm = r * r + x * x
        weighted = 0
        for line in (
            chunk.split("CURRENTS AND LOCATION")[1]
            .split("POWER BUDGET")[0]
            .splitlines()
        ):
            fields = line.split()
            if len(fields) != 10 or not fields[0].isdigit():
                continue
            tag = groups[int(fields[1])]
            if tag in ("case", "neck", "lead"):
                continue
            weight = factor if tag == "coil" else 1
            weighted += (
                weight
                * float(fields[5])
                * 299.792458
                / f
                * float(fields[8]) ** 2
                * norm
            )
        surface = math.sqrt(math.pi * f * 1e6 * 4e-7 * math.pi / c[material + "_S_m"])
        loss = weighted * surface / (2 * math.pi * c["wire_radius_mm"] * 0.001)
        if scan:
            result.append((r, x, loss, 0, 0, 1))
            continue
        sphere = np.array(
            [
                [float(cols[4]), float(cols[2])]
                for line in chunk.split("RADIATION PATTERNS")[1].splitlines()
                if len(cols := line.split()) >= 11 and cols[0].endswith(".00")
            ]
        ).reshape(12, 37, 2)
        mean = (
            np.trapezoid(
                (10 ** (sphere[:, :, 0] / 10)).mean(axis=0)
                * np.sin(np.linspace(0, np.pi, 37)),
                dx=np.pi / 36,
            )
            / 2
        )
        horizon = sphere[:, 18, 1] - 10 * np.log10(mean)
        if r <= 0 or abs(10 * np.log10(mean)) > 0.5:
            raise ValueError((key, r, mean))
        result.append((r * mean, x, loss, min(horizon), max(horizon), mean))
    return np.array(result)


def board(name, pitch, stack):
    """Return the same metrics from FDTD with a trace skin-loss allowance."""
    folder = root / (f"{name}-{pitch}" + (f"-s{stack}" if stack != 26 else ""))
    d = json.loads((folder / "field.json").read_text())
    assert d["freq"][:2] == list(freq)
    r, x = np.array(d["ohm"][:2]).T
    eff = np.array(d["eff"])
    g = np.array(d["gain"]) - 10 * np.log10(eff[:, None])
    squares = {
        "strip": 9,
        "blade": 4,
        "paddle": 9,
        "wide": 9,
        "comb": 28,
        "snake": 36,
        "tee": 15,
        "wire": 15,
    }[name]
    skin = np.sqrt(np.pi * freq * 1e6 * 4e-7 * np.pi / c["copper_S_m"]) * squares
    return np.column_stack(
        (r * eff, x, r * (1 - eff) + skin, g.min(axis=1), g.max(axis=1), eff)
    )


def matching(z, f, series, shunt, q=45):
    """Series reactance then feed-side shunt susceptance at 162 MHz, ohms and S."""
    ratio = f / 162.0
    x = series * np.where(series >= 0, ratio, 1 / ratio)
    y = shunt * np.where(shunt >= 0, ratio, 1 / ratio)
    branch = z + 1j * x + abs(x) / np.where(x >= 0, q, c["capacitor_Q"])
    den = 1 + branch * (1j * y + abs(y) / np.where(y >= 0, c["capacitor_Q"], q))
    tr = 200 * z.real / abs(branch + 50 * den) ** 2
    gamma = (branch - 50 * den) / (branch + 50 * den)
    if np.any(tr + abs(gamma) ** 2 > 1.000001):
        raise ValueError("Nonpassive network")
    return tr, -20 * np.log10(abs(gamma))


def evaluate(data, setting=None, q=45, contact=0.15):
    """Optimize the lower of the two power fractions or evaluate a fixed network."""
    rr, x, loss, gmin, gmax, mean = data.T
    z = rr + loss + contact + 1j * x
    eta = rr / z.real
    if setting is None:
        # Optimize the feed susceptance close to cancellation for each candidate series X.
        xm = np.mean(x)
        series = np.unique(np.r_[0, -xm + np.arange(-65, 65.01, 0.1)])
        branch = (
            np.mean(z)
            + 1j * series
            + abs(series) / np.where(series >= 0, q, c["capacitor_Q"])
        )
        shunt = np.clip(-np.imag(1 / branch), -0.15, 0.15)
        tr, rl = matching(z[:, None], freq[:, None], series, shunt, q)
        idx = np.argmin(np.max(-tr * eta[:, None], axis=0))
        setting = (series[idx], shunt[idx])
    tr, rl = matching(z, freq, *setting, q)
    total = eta * tr
    return dict(
        eff=100 * total.min(),
        rad=100 * eta.min(),
        match=100 * tr.min(),
        rl=rl.min(),
        gain=(gmin + 10 * np.log10(total)).min(),
        ripple=(gmax - gmin).max(),
        r=rr.mean(),
        x=x.mean(),
        loss=loss.mean() + contact,
        series=setting[0],
        shunt=setting[1],
        channels=(total * 100).tolist(),
        balance=mean.tolist(),
    )


def summarize():
    """Evaluate all solved candidates and save a review with solver input hashes."""
    from .height160_wire import refinement, checks

    rows = {}

    def sha(f):
        return hashlib.sha256(f.read_bytes()).hexdigest()

    files = [
        Path(__file__),
        Path(__file__).with_name("height160_fdtd.py"),
        Path(__file__).with_name("height160_wire.py"),
        cad / "height160.json",
        cad / "rf-config.json",
        cad / "Installation.step",
        root.parent.parent / "mast/solver/usr/bin/nec2c",
        root.parent.parent / "em/dist/openEMS/openEMS.dll",
    ]
    trials = {**initial(), **initial(15), **refinement(), **checks()}
    for key, trial in trials.items():
        files.extend([directory / (key + ".nec"), directory / (key + ".out")])
        if trial.get("scan"):
            continue
        d = wire(key, trial, factor=c["coil_loss_factor"])
        assert np.all(np.isfinite(d))
        rows[key] = dict(design=trial, **evaluate(d))
    for stack, step, names in [
        (26, 12, c["variants"]),
        (26, 7, c["variants"]),
        (15, 7, c["direct_variants"]),
        (10, 7, ["blade", "paddle", "wide", "wire"]),
    ]:
        for name in names:
            key = f"{name}-{step}" + (f"-s{stack}" if stack != 26 else "")
            files.extend([root / key / "field.json", root / key / "geometry.xml"])
            a = board(name, step, stack)
            assert np.all((a[:, 5] > 0) & (a[:, 5] < 1.03))
            rows[key] = dict(design=dict(stack=stack, pitch=step), **evaluate(a))
    fields = [
        "eff",
        "rad",
        "match",
        "rl",
        "gain",
        "ripple",
        "r",
        "x",
        "loss",
        "series",
        "shunt",
    ]
    with (out / "comparison.csv").open("w", newline="") as h:
        w = csv.writer(h)
        w.writerow(
            [
                "case",
                "stack_mm",
                "design",
                "total_min_pct",
                "radiation_min_pct",
                "network_min_pct",
                "RL_min_dB",
                "vertical_min_dBi",
                "az_ripple_dB",
                "Rrad_ohm",
                "X_ohm",
                "Rloss_ohm",
                "series_X_ohm",
                "shunt_B_S",
                "A_pct",
                "B_pct",
            ]
        )
        for key, v in rows.items():
            w.writerow(
                [
                    key,
                    v["design"].get("stack", 26),
                    json.dumps(v["design"]),
                    *[v[i] for i in fields],
                    *v["channels"],
                ]
            )
    sensitivity = {}
    for group, key in [("plain", "refine-12-0-90-56"), ("crown", "refine-9-10-76-42")]:
        nominal = rows[key]
        setting = (nominal["series"], nominal["shunt"])
        cases = {}
        for k, t in checks().items():
            if k.startswith(group) and not t.get("scan"):
                cases[k] = wire(k, t)
        for mat, m in [("bronze", 1), ("bronze", 2), ("bronze", 4), ("copper", 2)]:
            cases[f"{mat}-{m}"] = wire(key, trials[key], mat, m)
        result = {}
        for tag, d in cases.items():
            result[tag] = dict(fixed=evaluate(d, setting), tuned=evaluate(d))
        scan = wire(group + "-scan", trials[group + "-scan"], scan=True)
        fs = np.arange(157, 167.1, 0.5)
        z = scan[:, 0] + scan[:, 2] + c["terminal_loss_ohm"] + 1j * scan[:, 1]
        tr, rl = matching(z, fs, *setting)
        result["scan"] = [
            fs.tolist(),
            (100 * scan[:, 0] / z.real * tr).tolist(),
            rl.tolist(),
        ]
        result["nominal"] = nominal
        result["LC"] = [
            setting[0] / (2 * np.pi * 0.162),
            setting[1] / (2 * np.pi * 162e-6),
        ]
        sensitivity[group] = result
        print(
            group,
            "L nH and C pF",
            result["LC"],
            "eff by material",
            [
                (t, round(result[t]["tuned"]["eff"], 1))
                for t in ["bronze-1", "bronze-2", "bronze-4", "copper-2"]
            ],
        )
    for name in ["strip", "blade", "paddle", "comb", "snake", "wide"]:
        sensitivity[name] = {
            q: evaluate(board(name, 7, 15), q=q) for q in [25, 45, 100, 150]
        }
    for tag, count in [("height160", 16), ("short160", 12)]:
        log = root.parent / (tag + ".log")
        assert log.read_text(errors="replace").count("end-criteria of") == count
        files.append(log)
    results = dict(
        sensitivity=sensitivity,
        config=c,
        inputs={str(f): sha(f) for f in files},
        numpy=np.__version__,
        cases=len(trials),
    )
    (out / "checks.json").write_text(json.dumps(results, indent=2, allow_nan=False))
    print("cases", len(trials), len(rows))
    plot(rows, sensitivity)


def plot(rows, sensitivity):
    """Draw a dimensional view and compare the lower of the two channel efficiencies."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle, Ellipse

    ink = "#14314a"
    gold = "#bd641e"
    teal = "#10786d"
    blue = "#4276ab"
    fig = plt.figure(figsize=(14, 8.2), facecolor="white")
    fig.text(
        0.05,
        0.927,
        "AIS    /    160 mm above the enclosure",
        size=23,
        color=ink,
        weight="bold",
    )
    fig.text(
        0.05,
        0.877,
        "Predicted RF efficiency at the antenna connector   •   lower of 161.975 and 162.025 MHz   •   individual matching",
        color=ink,
        size=12,
    )
    a = fig.add_axes([0.045, 0.19, 0.43, 0.61])
    a.set_aspect("equal")
    a.set_xlim(-22, 178)
    a.set_ylim(-18, 172)
    a.axis("off")
    a.axhline(160, color=ink, lw=1, ls="--")
    a.text(-20, 164, "160 mm limit", size=10, color=ink)
    a.add_patch(Rectangle((-22, -9), 200, 9, fc="#34475a"))
    for x, label in [
        (2, "Blade"),
        (52, "Folded trace"),
        (105, "Plain tip"),
        (154, "End ring"),
    ]:
        a.text(x, -16, label, ha="center", color=ink, fontsize=10)
        a.add_patch(Rectangle((x - 4, 0), 8, 15, fc="#a38148"))
        a.plot([x, x], [15, 21], color=ink, lw=1.4)
        if x < 90:
            a.add_patch(Rectangle((x - 12, 15), 24, 141, fc="#d9e8ec", ec=blue, lw=0.8))
            if x == 2:
                a.add_patch(Rectangle((x - 10, 21), 20, 133, fc=blue))
            else:
                for left, y, w, h in [
                    (-10, 21, 4, 133),
                    (-10, 150, 20, 4),
                    (6, 54, 4, 100),
                    (-10, 21, 10, 4),
                ]:
                    a.add_patch(Rectangle((x + left, y), w, h, fc=blue))
        else:
            t = sensitivity["plain" if x == 105 else "crown"]["nominal"]["design"]
            start = t["start"]
            end = start + t["span"]
            theta = np.linspace(0, 2 * np.pi * t["turns"], 800)
            a.plot([x, x, x + 10], [21, start, start], color=gold, lw=1.8)
            a.plot(
                x + 10 * np.cos(theta),
                start + t["span"] * theta / theta[-1] + 1.3 * np.sin(theta),
                lw=1.6,
                color=gold,
            )
            a.plot([x + 10, x, x], [end, end, 154], color=gold, lw=1.8)
            if t["hat"]:
                a.add_patch(Ellipse((x, 154), 20, 4, fill=False, ec=gold, lw=1.6))
                a.plot([x - 10, x + 10], [154, 154], color=gold)
    b = fig.add_axes([0.63, 0.22, 0.32, 0.55])
    labels = [
        "9 turns + end ring",
        "12 turns, plain tip",
        "Folded trace",
        "PCB blade",
        "Top paddle",
        "Wire + ring",
        "PCB strip",
        "Meander",
        "Straight wire",
    ]
    keys = [
        "refine-9-10-76-42",
        "refine-12-0-90-56",
        "comb-7-s15",
        "blade-7-s15",
        "paddle-7-s15",
        "s15-rim",
        "strip-7-s15",
        "snake-7-s15",
        "s15-whip",
    ]
    for i, key in enumerate(keys):
        v = rows[key]["eff"]
        b.barh(i, v, 0.6, color=gold if i in [0, 1, 5, 8] else blue)
        b.text(v + 1, i, f"{v:.1f}%", va="center", color=ink, fontsize=11)
    b.set_yticks(range(len(labels)), labels, color=ink)
    b.set_xlim(0, 80)
    b.invert_yaxis()
    b.set_title("15 mm direct SMA assumption", color=ink, weight="bold", pad=12)
    b.set_xlabel("Efficiency after matching (%)", color=ink)
    b.spines[["top", "right", "left"]].set_visible(False)
    b.tick_params(axis="y", length=0)
    b.set_axisbelow(True)
    b.grid(axis="x", alpha=0.25)
    fig.text(
        0.05,
        0.096,
        "Wire    /    1 mm phosphor bronze, 20 mm mean coil diameter.     PCB    /    24 mm wide, single-sided copper on FR4.",
        size=11,
        color=ink,
    )
    fig.text(
        0.05,
        0.05,
        "Simulation screen only. Each match needs individual trimming. Radome, airframe and cable currents can shift the results.",
        size=10,
        color=ink,
    )
    for ext in ("pdf", "png"):
        fig.savefig(out / ("efficiency." + ext), dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    summarize()
