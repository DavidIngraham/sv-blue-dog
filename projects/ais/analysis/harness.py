"""Screen the installed E1 whip with a bent common-mode conductor in NEC2C."""

import json, subprocess, sys, math, hashlib, csv
from pathlib import Path
import numpy as np
from .height160_wire import cad, c, e, geometry, refinement, directory
from .height160 import evaluate, freq

p = json.loads((cad / "harness.json").read_text())
work = directory.parents[1] / "bent"
out = cad / "RF" / "harness"
left = p["feed_from_left_mm"]
right = e["feed_x_mm"]
nom = p["rise_mm"]
base = refinement()["refine-12-0-90-56"]


def deck(x, length, mode, span=56, sides=12, fine=False, tail=300, radius=1, turns=12):
    """Return ASCII deck and tag map. Coordinates in mm relative to the SMA."""
    assert (
        p["root"] == "bonded"
        and p["far_end"] == "open"
        and mode == ("bond" if length else "none")
    )
    body, g = geometry(**dict(base, turns=turns, span=span, sides=sides))
    lines = body.splitlines()
    stop = next(k for k, v in g.items() if v == "case")
    cards = lines[: stop + 1]
    groups = {k: v for k, v in g.items() if k < stop}

    def add(a, b, kind="shell", radius=0.35, n=1):
        tag = len(groups) + 1
        groups[tag] = kind
        cards.append(
            f"GW {tag} {n} " + " ".join(f"{v / 1000:.9f}" for v in (*a, *b, radius))
        )
        return tag

    w, d, h = e["shell_mm"]
    y = e["feed_y_mm"]
    u = p["harness_from_left_mm"] - x
    v = p["harness_from_back_mm"] - y
    axes = [
        [i - x for i in [0, left, 28, 44, 60, right, p["harness_from_left_mm"], w]],
        sorted(set([-y, -14, 0, v, d - y])),
        [-i * h / 5 for i in range(6)],
    ]
    if fine:
        axes = [
            [k for a, b in zip(t, t[1:]) for k in (a, (a + b) / 2)] + [t[-1]]
            for t in axes
        ]
    for idx in np.ndindex(*(len(t) for t in axes)):
        a = [t[i] for i, t in zip(idx, axes)]
        for j, t in enumerate(axes):
            if idx[j] + 1 < len(t) and any(
                i in (0, len(s) - 1)
                for k, (i, s) in enumerate(zip(idx, axes))
                if k != j
            ):
                b = a.copy()
                b[j] = t[idx[j] + 1]
                add(a, b)

    if length:
        add(
            (u, v, 0),
            (u, v, length),
            "bundle",
            radius,
            round(length / (6 if fine else 10)),
        )
        if tail:
            add(
                (u, v, length),
                (u, v + tail, length),
                "bundle",
                radius,
                round(abs(tail) / (6 if fine else 10)),
            )
    return (
        "\n".join(cards + ["GE 0"] + lines[lines.index("GE 0") + 1 :]) + "\n"
    ).encode(), groups


def cases():
    """Include both placements, controls, build trim and numerical checks."""
    assert p["effective_radius_mm"] == 1
    t = p["tail_mm"]
    for x in (left, right):
        yield (x, 0, "none", 56, 12, False, 0, 1)
        for tail in (0, t, -t):
            for sides, fine in [(12, False), (16, False), (12, True)]:
                yield (x, nom, "bond", 56, sides, fine, tail, 1)
    for tail in (t, -t):
        for span in [48, 50, 52, 54, 55, 56]:
            for rise, run, radius in [
                (nom, tail, 1),
                (nom, tail, 2),
                (nom, tail, 3),
                (180, tail, 1),
                (220, tail, 1),
                (nom, tail * 0.8, 1),
                (nom, tail * 1.2, 1),
            ]:
                if span == 56 and (rise, run, radius) == (nom, tail, 1):
                    continue
                yield (left, rise, "bond", span, 12, False, int(run), radius)

    for turns in (8, 9, 10, 11):
        for tail in (t, -t):
            for sides, fine in [(12, False), (16, False), (12, True)]:
                yield (left, nom, "bond", 56, sides, fine, tail, 1, turns)

    for tail in (t, -t):
        yield (right, nom, "bond", 56, 12, False, tail, 1, 10)
        for rise, run, radius in [
            (nom, tail, 2),
            (nom, tail, 3),
            (180, tail, 1),
            (220, tail, 1),
            (nom, tail * 0.8, 1),
            (nom, tail * 1.2, 1),
        ]:
            yield (left, rise, "bond", 56, 12, False, int(run), radius, 10)
    yield (left, 0, "none", 56, 12, False, 0, 1, 10)


def solve():
    """Run the local WSL solver on the generated cases."""
    work.mkdir(parents=True, exist_ok=True)
    names = []
    for args in cases():
        key = "-".join(map(str, args))
        names.append(key)
        (work / (key + ".nec")).write_bytes(deck(*args)[0])
    subprocess.run(
        [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'set -e;cd build/analysis/ais/ethernet/bent;for f in "$@";do ../../mast/solver/usr/bin/nec2c -i"$f.nec" -o"$f.out";done',
            "harness",
            *names,
        ],
        check=True,
    )


if __name__ == "__main__" and "solve" in sys.argv:
    solve()


def read(args, files):
    """Integrate total gain and separate root dissipation from wire skin loss."""
    key = "-".join(map(str, args))
    raw, groups = deck(*args)
    src = work / (key + ".nec")
    dest = work / (key + ".out")
    files.extend([src, dest])
    assert raw == src.read_bytes()
    rows = []
    peaks = []
    for f, ch in zip(
        freq, dest.read_text().split("ANTENNA INPUT PARAMETERS")[1:], strict=True
    ):
        r, x = map(float, ch.splitlines()[3].split()[6:8])
        eta = float(ch.split("EFFICIENCY")[1].split()[1]) / 100
        loss = 0
        peak = 0
        for line in (
            ch.split("CURRENTS AND LOCATION")[1].split("POWER BUDGET")[0].splitlines()
        ):
            fields = line.split()
            if len(fields) != 10 or not fields[0].isdigit():
                continue
            group = groups[int(fields[1])]
            ratio = float(fields[8]) * math.hypot(r, x)
            if group == "bundle":
                peak = max(peak, ratio)
            if group in ("arm", "coil", "feed"):
                loss += (
                    ratio**2
                    * float(fields[5])
                    * 299.792458
                    / f
                    * (c["coil_loss_factor"] if group == "coil" else 1)
                )
        loss *= (
            math.pi
            * math.sqrt(f * 1e6 * 4e-7 / c["bronze_S_m"])
            / (math.tau * c["wire_radius_mm"] * 0.001)
        )
        sphere = np.array(
            [
                [float(a[4]), float(a[2])]
                for line in ch.split("RADIATION PATTERNS")[1].splitlines()
                if len(a := line.split()) >= 11 and a[0].endswith(".00")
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
        if min(r, mean, eta) <= 0 or abs(10 * np.log10(mean / eta)) > 0.5:
            return None, None
        horizon = sphere[:, 18, 1] - 10 * np.log10(mean)
        rows.append(
            [r * mean, x, loss + r * (1 - eta), min(horizon), max(horizon), mean / eta]
        )
        peaks.append(peak)
    return np.array(rows), max(peaks)


def fit(ds):
    """Maximize worst-channel, worst-case efficiency for a single fixed L network."""
    from scipy.optimize import differential_evolution
    from .height160 import matching

    rr, x, loss = np.array(ds).transpose(2, 0, 1)[:3]
    z = rr + loss + c["terminal_loss_ohm"] + 1j * x

    def objective(pair):
        return -100 * np.min(rr / z.real * matching(z, freq, *pair)[0])

    return min(
        (
            differential_evolution(objective, [(-400, 150), b], seed=42, tol=1e-8)
            for b in [(-0.15, 0), (0, 0.15)]
        ),
        key=lambda r: r.fun,
    ).x


def report():
    """Write repeatable two-channel match and sensitivity results with SHA256 digests."""
    out.mkdir(parents=True, exist_ok=True)
    files = [
        Path(__file__),
        Path(__file__).with_name("height160.py"),
        Path(__file__).with_name("height160_wire.py"),
        cad / "harness.json",
        cad / "height160.json",
        cad / "rf-config.json",
        work.parents[1] / "mast/solver/usr/bin/nec2c",
    ]
    data = {a: read(a, files) for a in cases()}
    settings = {}
    for span in [48, 50, 52, 54, 55, 56]:
        subset = [
            d
            for a, (d, _) in data.items()
            if a[0] == left
            and a[3] == span
            and a[4] == 12
            and not a[5]
            and abs(a[6]) == p["tail_mm"]
            and a[7] == 1
            and a[1] == nom
            and len(a) == 8
            and d is not None
        ]
        pair = fit(subset)
        settings[span] = pair.tolist()
        print(span, pair, [round(evaluate(d, pair)["eff"], 2) for d in subset][:3])
    for turns in [8, 9, 10, 11, 12]:
        ds = [
            d
            for a, (d, _) in data.items()
            if a[0] == left
            and a[1] == nom
            and a[3] == 56
            and abs(a[6]) == p["tail_mm"]
            and a[7] == 1
            and (a[8] if len(a) > 8 else 12) == turns
        ]
        pair = fit(ds)
        settings[str(turns) + "t"] = pair.tolist()
        print(turns, pair, [round(float(evaluate(d, pair)["eff"]), 2) for d in ds])
    rows = []
    for a, (d, peak) in data.items():
        x, l, m = a[:3]
        if d is None:
            print("rejected", a)
            continue
        opt = evaluate(d)
        turns = a[8] if len(a) > 8 else 12
        fixed = evaluate(d, settings[str(turns) + "t"])
        stock = evaluate(d, (math.tau * 162e6 * 24e-9, math.tau * 162e6 * 24e-12))
        row = dict(
            stock_pct=stock["eff"],
            stock_rl=stock["rl"],
            stock_dBi=stock["gain"],
            turns=turns,
            x_mm=x,
            length_mm=l,
            mode=m,
            span_mm=a[3] if len(a) > 3 else 56,
            sides=a[4] if len(a) > 4 else 12,
            fine=a[5],
            tail_mm=a[6],
            radius_mm=a[7],
            peak_ratio=peak,
            fixed_pct=fixed["eff"],
            fixed_A=fixed["channels"][0],
            fixed_B=fixed["channels"][1],
            fixed_RL=fixed["rl"],
            fixed_min_dBi=fixed["gain"],
            retuned_pct=opt["eff"],
            rad_pct=opt["rad"],
            series_ohm=opt["series"],
            shunt_S=opt["shunt"],
            Rrad=opt["r"],
            Rloss=opt["loss"],
            X=opt["x"],
            balance_error_dB=max(abs(10 * np.log10(d[:, 5]))),
        )
        rows.append(row)
    plot(rows)
    with (out / "results.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    (out / "inputs.json").write_text(
        json.dumps(
            dict(
                rejected=[a for a, (d, _) in data.items() if d is None],
                settings=settings,
                sha256={
                    f.as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                    for f in files
                },
            ),
            indent=2,
        )
    )


def plot(rows):
    """Compare fixed and refitted matching networks for the return path sweep."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(9, 4.9), layout="constrained")
    labels = [
        "Nominal   200 + 300",
        "Rise   180 + 300",
        "Rise   220 + 300",
        "Tail   200 + 240",
        "Tail   200 + 360",
        "Shield radius   2 mm",
        "Shield radius   3 mm",
    ]
    for i, (l, t, r) in enumerate(
        [
            (200, 300, 1),
            (180, 300, 1),
            (220, 300, 1),
            (200, 240, 1),
            (200, 360, 1),
            (200, 300, 2),
            (200, 300, 3),
        ]
    ):
        group = [
            a
            for a in rows
            if a["x_mm"] == left
            and a["turns"] == 10
            and a["length_mm"] == l
            and abs(a["tail_mm"]) == t
            and a["radius_mm"] == r
            and not a["fine"]
            and a["sides"] == 12
        ]
        for j, (key, col, label) in enumerate(
            [
                ("stock_pct", "#087d83", "24 nH and 24 pF"),
                ("retuned_pct", "#b5521e", "Refitted each time"),
            ]
        ):
            v = [a[key] for a in group]
            y = i + j * 0.28
            ax.plot(
                v, [y] * 2, "o-", color=col, lw=3, ms=5, label=label if not i else None
            )
    ax.set_yticks(np.arange(7) + 0.14, labels)
    ax.set(
        xlim=(0, 100),
        ylim=(6.8, -0.6),
        xlabel="Lower of the two AIS efficiencies including match (%)",
    )
    ax.grid(axis="x", alpha=0.22)
    ax.spines[:].set_visible(False)
    ax.set_title(
        "E1   /   10 turns     |     Harness rise + tail in mm     |     Both bend directions",
        loc="left",
        pad=38,
    )
    ax.legend(ncol=2, loc="lower left", bbox_to_anchor=(0, 1), frameon=False)
    fig.savefig(out / "routing.png", dpi=160)


if __name__ == "__main__" and "report" in sys.argv:
    report()
