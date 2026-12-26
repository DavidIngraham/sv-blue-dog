"""Screen common-mode series loads in E2 using NEC2C basis solutions in SI units."""

from pathlib import Path
import math, sys, subprocess, json, csv
import numpy as np
from .harness import deck, cad, c, freq
from .height160 import evaluate

work = Path("build/analysis/ais/ethernet/choke")
out = cad / "E2/Choke"
work.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)


def geometry(sides=12, radius=2, turns=10):
    """Return base deck and 10 mm wire segment indices in increasing arclength."""
    raw, g = deck(12, 200, "bond", 56, sides, False, -300, radius, turns)
    seg = []
    for line in raw.decode().splitlines():
        if line.startswith("GW"):
            _, tag, num, *_ = line.split()
            seg.extend((g[int(tag)], int(tag), j + 1) for j in range(int(num)))
    return raw.decode(), seg


def run(jobs):
    """Write named decks and invoke the installed NEC solver without altering E1."""
    for key, body in jobs.items():
        (work / (key + ".nec")).write_bytes(body.encode())
    subprocess.run(
        [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'set -e;cd build/analysis/ais/ethernet/choke;for f in "$@";do ../../mast/solver/usr/bin/nec2c -i"$f.nec" -o"$f.out";done',
            "choke",
            *jobs,
        ],
        check=True,
    )


def basis(turns=10):
    """Excite the antenna and individual harness segments for load synthesis."""
    raw, seg = geometry(turns=turns)
    raw = raw.replace("37 12 1000 0 0 5 30", "19 36 1000 0 0 10 10")
    jobs = {"base": raw}
    for j, (_, tag, n) in enumerate(seg[-50:]):
        if j in (0, 19, 20, 49):
            continue
        jobs[f"b{j}"] = raw.replace("EX 0 1 1 ", f"EX 0 {tag} {n} ")
    run({("t12" if turns == 12 else "") + k: v for k, v in jobs.items()})


if __name__ == "__main__" and "basis" in sys.argv:
    basis()
    basis(12)


def read(key, sides=12, turns=10):
    """Return currents, conductor loss weights and complex far fields for both channels."""
    seg = geometry(sides, 2, turns)[1]
    currents = []
    weights = []
    field = []
    for f, ch in zip(
        freq,
        (work / (key + ".out")).read_text().split("ANTENNA INPUT PARAMETERS")[1:],
        strict=True,
    ):
        ci = []
        wi = []
        for line in (
            ch.split("CURRENTS AND LOCATION")[1].split("POWER BUDGET")[0].splitlines()
        ):
            a = line.split()
            if len(a) != 10 or not a[0].isdigit():
                continue
            group, tag, _ = seg[len(ci)]
            assert int(a[1]) == tag
            ci.append(complex(float(a[6]), float(a[7])))
            surf = math.sqrt(math.pi * f * 1e6 * 4e-7 * math.pi / c["bronze_S_m"])
            wi.append(
                float(a[5])
                * 299.792458
                / f
                * surf
                / (math.tau * 0.0005)
                * {"arm": 1, "feed": 1, "coil": 2}.get(group, 0)
            )
        currents.append(ci)
        weights.append(wi)
        rows = np.array(
            [
                [float(v) for v in a[-4:]]
                for line in ch.split("RADIATION PATTERNS")[1].splitlines()
                if len(a := line.split()) >= 11 and a[0].endswith(".00")
            ]
        )
        field.append(rows[:, ::2] * np.exp(1j * np.deg2rad(rows[:, 1::2])))
    return np.array(currents), np.array(weights), np.array(field)


def measure(a, b=None, j=0, z=0j, step=10):
    """Close the second port with a lumped load and integrate radiated power per feed ampere."""
    i, w, e = a
    if b is not None:
        ib, _, eb = b
        v = -z * i[:, j - 50] / (1 + z * ib[:, j - 50])
        i = i + v[:, None] * ib
        e = e + v[:, None, None] * eb
    zin = 1 / i[:, 0]
    i = i * zin[:, None]
    e = e * zin[:, None, None]
    power = (4 * np.pi / 376.73 * abs(e) ** 2).reshape(
        2, 360 // step, 180 // step + 1, 2
    )
    rr = (
        np.trapezoid(
            power.sum(-1).mean(1) * np.sin(np.deg2rad(np.arange(0, 181, step))),
            dx=np.deg2rad(step),
            axis=1,
        )
        / 2
    )
    loss = (w * abs(i) ** 2).sum(1)
    ferrite = z.real * abs(i[:, j - 50]) ** 2
    balance = 10 * np.log10((rr + ferrite) / zin.real)
    direct = power / rr[:, None, None, None]
    h = 10 * np.log10(direct[:, :, 90 // step, 0])
    data = np.column_stack([rr, zin.imag, loss + ferrite, h.min(1), h.max(1), balance])
    fit = evaluate(data)
    stock = evaluate(
        data, setting=(math.tau * 162e6 * 24e-9, math.tau * 162e6 * 24e-12)
    )
    row = dict(
        mm=10 * j + 5 if z else 0,
        R=z.real,
        X=z.imag,
        mag=abs(z),
        phase=np.angle(z, deg=True),
        gain=fit["gain"],
        fixed_gain=stock["gain"],
        eff=fit["eff"],
        fixed_eff=stock["eff"],
        rad=fit["rad"],
        core_pct=max(100 * ferrite / (rr + loss + ferrite + 0.15)),
        peak_current=abs(i[:, -50:]).max(),
        Rrad=rr.mean(),
        Xin=zin.imag.mean(),
        series=fit["series"],
        shunt=fit["shunt"],
        err=max(abs(balance)),
    )
    return row, direct * np.array(fit["channels"])[:, None, None, None] / 100


def save(name, rows):
    """Write the ranked screen or direct check table."""
    with (out / (name + ".csv")).open("w", newline="") as stream:
        wr = csv.DictWriter(stream, fieldnames=rows[0])
        wr.writeheader()
        wr.writerows(rows)


def sweep(turns=10):
    """Rank common-mode impedances by minimum realized vertical horizon gain."""
    prefix = "t12" if turns == 12 else ""
    a = read(prefix + "base", 12, turns)
    rows = [measure(a)[0]]
    for j in range(1, 49):
        if j in (19, 20):
            continue
        b = read(prefix + f"b{j}", 12, turns)
        for mag in (
            25,
            50,
            75,
            100,
            125,
            150,
            200,
            250,
            300,
            400,
            600,
            800,
            1000,
            1500,
            2000,
        ):
            for phase in (0, 15, 30, 45, 60, 75):
                z = mag * np.exp(1j * np.deg2rad(phase))
                rows.append(measure(a, b, j, z)[0])
    save("screen" + str(turns), rows)
    for r in [
        rows[0],
        max(rows[1:], key=lambda r: r["gain"]),
        max(
            [r for r in rows if 100 <= r["mag"] <= 300.1 and r["phase"] <= 45.1],
            key=lambda r: r["gain"],
        ),
        max(rows[1:], key=lambda r: r["fixed_gain"]),
    ]:
        print({k: round(float(v), 3) for k, v in r.items()})


if __name__ == "__main__" and "sweep" in sys.argv:
    sweep()
    sweep(12)


def checks():
    """Specify direct checks as arclength index, magnitude, phase, turns, sides, shield radius."""
    samples = {
        "best": (3, 2000, 75),
        "near": (1, 2000, 75),
        "far": (4, 2000, 75),
        "lower": (3, 1000, 75),
        "bare": (0, 0, 0),
        "single": (2, 125, 15),
        "double": (3, 250, 15),
        "high": (3, 2000, 30),
        "limit": (2, 2000, 75),
        "end": (48, 100, 45),
        "openlimit": (2, 10000, 30),
    }
    for key, args in samples.items():
        for turns in [10, 11, 12, 13] if key not in ("end",) else [10]:
            for sides, radius in (
                [(12, 2), (16, 2), (12, 1)]
                if turns in (10, 12) and key not in ("end", "openlimit")
                else [(12, 2)]
            ):
                yield f"{key}-{turns}-{sides}-{radius}", (*args, turns, sides, radius)


def direct():
    """Solve explicit LD4 series impedances at five degree resolution."""
    jobs = {}
    for key, (j, mag, phase, turns, sides, radius) in checks():
        raw, g = deck(12, 200, "bond", 56, sides, False, -300, radius, turns)
        txt = raw.decode().replace("37 12 1000 0 0 5 30", "37 72 1000 0 0 5 5")
        tag = [t for t in g if g[t] == "bundle"][int(j >= 20)]
        n = j + 1 if j < 20 else j - 19
        z = mag * np.exp(1j * np.deg2rad(phase))
        if mag:
            txt = txt.replace(
                "EX 0", f"LD 4 {tag} {n} {n} {z.real:.6f} {z.imag:.6f} 0\nEX 0"
            )
        jobs[key] = txt
    run(jobs)


if __name__ == "__main__" and "direct" in sys.argv:
    direct()


def report():
    """Compare direct LD4 fields and the two-source prediction at the same load."""
    import matplotlib.pyplot as plt

    screens = {
        t: list(csv.DictReader((out / f"screen{t}.csv").open())) for t in (10, 12)
    }
    rows = []
    plots = {}
    for key, (j, m, p, t, s, r) in checks():
        z = m * np.exp(1j * np.deg2rad(p))
        row, field = measure(read(key, s, t), j=j, z=z, step=5)
        err = None
        if t in screens and s == 12 and r == 2 and m <= 2000:
            check = next(
                a
                for a in screens[t]
                if int(a["mm"]) == row["mm"]
                and round(float(a["mag"])) == m
                and round(float(a["phase"])) == p
            )
            err = row["gain"] - float(check["gain"])
        rows.append(dict(key=key, turns=t, sides=s, radius=r, delta_dB=err, **row))
        if s == 12 and r == 2:
            plots[key] = np.round(field, 7).tolist()
    save("direct", rows)
    (out / "field.json").write_text(json.dumps(plots, separators=(",", ":")))
    print(
        "max delta",
        max(abs(a["delta_dB"] or 0) for a in rows),
        "balance",
        max(a["err"] for a in rows),
    )
    fig, axes = plt.subplots(2, 1, figsize=(10, 6), sharex=True, layout="constrained")
    for t, mag, ph, col in [
        (10, 125, 15, "#ab532e"),
        (10, 250, 15, "#cc8a1f"),
        (10, 2000, 75, "#3579a3"),
        (12, 2000, 75, "#097b62"),
    ]:
        subset = [
            a
            for a in screens[t]
            if round(float(a["mag"])) == mag and round(float(a["phase"])) == ph
        ]
        for ax, metric in zip(axes, ["gain", "eff"]):
            for lo, hi in [(0, 200), (200, 500)]:
                pts = [
                    (float(a["mm"]), float(a[metric]))
                    for a in subset
                    if lo < float(a["mm"]) < hi
                ]
                ax.plot(
                    *zip(*pts),
                    color=col,
                    marker=".",
                    label=f"{t} turns   {mag} Ω ∠{ph}°" if not lo else None,
                )
    for ax, metric, unit in zip(
        axes,
        ["gain", "eff"],
        ["Minimum vertical gain (dBi)", "Total RF efficiency (%)"],
    ):
        ax.axhline(
            float(screens[10][0][metric]),
            color="#182739",
            ls="--",
            label="10 turns   no core",
        )
        ax.axvline(200, color="#7f8893", ls=":")
        ax.set(ylabel=unit, xlim=(0, 500))
        ax.grid(alpha=0.15)
        ax.spines[:].set_visible(False)
    axes[0].legend(
        ncol=3, fontsize=9, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1)
    )
    axes[1].set_xlabel(
        "Distance along harness from shell (mm)     /     Bend at 200 mm"
    )
    fig.savefig(out / "trade.png", dpi=155)


if __name__ == "__main__" and "report" in sys.argv:
    report()
