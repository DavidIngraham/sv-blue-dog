"""Small-signal AIS receiver screen. Run from the repository root after prepare.

Use RMS power waves referenced to 50 ohms and to the differential resistance
of each receiver. Results are conditional link thresholds, not packet tests.
"""

import json
from functools import lru_cache
import zipfile
from xml.etree import ElementTree as ET
import numpy as np
from .prepare import OUT, ROOT, HERE, digest, REVISION, model_files, source_files

ARCHIVE = "61281768ae41ed6944cc4c61eff128366c9d55568a40a3dd449023aa28841033"
BOARD = ROOT / "projects/vessel/sensors/ais/cad/dual/BlueDog_AIS.kicad_sch"


def db(x):
    """Convert a linear power ratio to dB."""
    return 10 * np.log10(x)


def lin(x):
    """Convert dB to a linear power ratio."""
    return 10 ** (x / 10)


def model_inputs():
    """Return revision A's ordered input vector after validating the model export."""
    cfg = json.loads((OUT / "configuration.json").read_text())
    files = source_files((*model_files(), HERE / "screen.sysml"))
    if (
        cfg["subject"] != "BlueDogRfScreen::revisionA"
        or cfg["revision"] != REVISION
        or cfg["sources"] != {str(p.relative_to(ROOT)): digest(p) for p in files}
    ):
        raise ValueError("Refresh the OpenSysML export")
    return cfg["values"]


def load():
    """Reject stale sources, unsupported hardware and mismatched RF networks."""
    inputs = model_inputs()
    if (
        digest(BOARD)
        != "ca50fcde49f6ee4dcb6a0b6879b396452b42ee1296d6f10d8ada94a32d56755e"
        or digest(OUT / "splitter.zip") != ARCHIVE
    ):
        raise ValueError("Review schematic or splitter revision")
    xml = ET.parse(OUT / "current.xml")
    nets = [
        {n.get("ref") + "." + n.get("pin") for n in net.findall("node")}
        for net in xml.findall("nets/net")
    ]
    for group in [
        "J1.1 D1.1 C1.1",
        "C1.2 L1.1",
        "L1.2 C2.1 L2.1 L3.1",
        "L3.2 C3.1",
        "C3.2 U1.1",
        "U1.3 C10.1",
        "U1.4 C20.1",
        "C10.2 L4.1 U2.2",
        "C11.2 L4.2 U2.3",
        "C20.2 L5.1 U3.2",
        "C21.2 L5.2 U3.3",
    ]:
        if set(group.split()) not in nets:
            raise ValueError(group)
    if not any(
        set("J1.2 D1.2 C2.2 L2.2 C11.1 C21.1 U1.6 U2.21 U3.21".split()) <= g
        for g in nets
    ):
        raise ValueError("Missing RF return")
    parts = {c.get("ref"): c.findtext("value") for c in xml.findall("components/comp")}
    if parts["U1"] != "ADP-2-1W+" or not parts["U2"] == parts["U3"] == "Si4362-C2A-GM":
        raise ValueError("Unsupported fit")

    def value(key):
        s = parts[key]
        return float(s[:-1]) * {"p": 1e-12, "n": 1e-9}[s[-1]]

    values = {k: value(k) for k in "L1 L2 L3 C1 C2 C3 C10 C11 C20 C21 L4 L5".split()}
    return inputs, values


@lru_cache(maxsize=32)
def splitter(f, temp=25):
    """Interpolate complex three-port data at MHz, sum port first, no extrapolation."""
    with zipfile.ZipFile(OUT / "splitter.zip") as z:
        raw = z.read(z.namelist()[{25: 0, 85: 1, -40: 2}[temp]]).decode("ascii")
    rows = np.fromstring(
        " ".join(s for s in raw.splitlines() if not s.startswith(("!", "#"))), sep=" "
    ).reshape(-1, 19)
    if not rows[0, 0] <= f <= rows[-1, 0]:
        raise ValueError("Outside splitter sweep")
    s = 10 ** (rows[:, 1::2] / 20) * np.exp(1j * np.deg2rad(rows[:, 2::2]))
    return np.array([np.interp(f, rows[:, 0], a) for a in s.T]).reshape(3, 3)


def network(f, parts, v, temp=25):
    """Return front S matrix and splitter with both loaded matches transformed to R.

    The high-pass match is a series input capacitor, a shunt coil across
    the differential port and a return capacitor. The two capacitors carry
    the same current. Each L and C has a series resistance |X| / Q.
    """
    r, cl, esd, ql, qc = v[10:15]
    w = 2 * np.pi * f * 1e6

    def z(k):
        if k.startswith("L"):
            return w * parts[k] * (1j + 1 / ql)
        return (1 / qc - 1j) / (w * parts[k])

    def series(a):
        return np.array([[1, a], [0, 1]])

    def shunt(a):
        return np.array([[1, 0], [a, 1]])

    def waves(chain, b):
        a = 50
        (A, B), (C, D) = chain
        x = A * b + B
        y = a * (C * b + D)
        t = 2 * np.sqrt(a * b)
        return np.array([[x - y, t], [t, -A * b + B - a * b * C + a * D]]) / (x + y)

    front = waves(
        shunt(1j * w * esd * 1e-12)
        @ series(z("C1") + z("L1"))
        @ shunt(1 / z("C2") + 1 / z("L2"))
        @ series(z("L3") + z("C3")),
        50,
    )
    s = splitter(f, temp)
    branches = [np.array([[0, 1], [1, 0]])]
    for c, d, l in [("C10", "C11", "L4"), ("C20", "C21", "L5")]:
        branches.append(
            waves(series(z(c) + z(d)) @ shunt(1 / z(l) + 1j * w * cl * 1e-12), r)
        )
    g, t, h = [
        np.diag([j[a, b] for j in branches]) for a, b in [(0, 0), (0, 1), (1, 1)]
    ]
    back = h + t @ np.linalg.solve(np.eye(3) - s @ g, s @ t)
    return front, back


def path(front, back, v, ch, amp=None, source=0j, excess=0):
    """Return gain dB and equivalent input threshold dBm for a given source.

    Source reflection is at J1. Excess is added available noise in units
    of kT above 290 K. Unilateral matched LNA, uncorrelated receiver-added
    noise and room-temperature passive networks. No overload or demodulator.
    """
    rx, rate, eb = v[15:18]
    base = db(1.380649e-23 * 290 * 1000 * rate) + eb
    if abs(source) >= 1 or excess < 0:
        raise ValueError("Invalid source")
    p = front[1, 0] * np.sqrt(1 - abs(source) ** 2) / (1 - front[0, 0] * source)
    rho = front[1, 1] + front[1, 0] * source * front[0, 1] / (1 - front[0, 0] * source)
    b = back[ch, 0]
    if amp is None:
        gain = abs(p * b / (1 - rho * back[0, 0])) ** 2
        reflection = back[ch, ch] + b * rho * back[0, ch] / (1 - rho * back[0, 0])
        noise = lin(rx) - abs(reflection) ** 2
    else:
        g, nf = map(lin, amp)
        gain = abs(p * b) ** 2 * g
        noise = (
            lin(rx)
            - abs(back[ch, ch]) ** 2
            + abs(b) ** 2 * (g * (nf - abs(rho) ** 2) - 1)
        )
    return float(db(gain)), float(base + db(noise / gain + excess))


def main():
    """Sweep mismatch, bias, noise and tolerances. Write JSON and plot to build/analysis."""
    v, parts = load()
    f1, f2, volt, pair, budget, room, eff, span, count, daily = v[:10]
    gain, nf, current, short, swr, mast, mswr, feed = v[18:]
    amp = (gain, nf)
    if count != 2 or not f1 < f2 or not np.isclose(pair + room, budget):
        raise ValueError("Wrong configuration")
    result = {"inputs": v, "wing_m": span, "quarter_m": 299792458 / (2e6 * (f1 + f2))}

    def compare(net, ch=1, source=0j, excess=0):
        return [path(*net, v, ch, a, source, excess) for a in (None, amp)]

    net = network(f1, parts, v)
    result["channels"] = {}
    for i, f in enumerate([f1, f2], 1):
        this = network(f, parts, v)
        split = splitter(f)
        result["channels"][f] = {
            "input_to_lna_db": db(abs(this[0][1, 0]) ** 2),
            "split_db": db(abs(split[i, 0]) ** 2),
            "isolation_db": -db(abs(split[1, 2]) ** 2),
            "paths": compare(this, i),
        }
    result["temperature_C"] = {
        t: compare(network(f1, parts, v, t)) for t in [-40, 25, 85]
    }
    result["rf_sweep"] = {
        f: compare(network(f, parts, v)) for f in [100, 150, 156.8, 162, 170, 200, 324]
    }
    result["gain_sweep"] = {
        g: path(*net, v, 1, (g, nf))[1] for g in [5, 8, 10, 12, 15, 20, 25]
    }
    result["rx_nf"] = {
        n: [path(*net, v[:15] + [n] + v[16:], 1, a)[1] for a in (None, amp)]
        for n in [3, 6, 9, 12]
    }
    result["lna_nf"] = {n: path(*net, v, 1, (gain, n))[1] for n in [1, 2, 3, 5]}
    result["power"] = {
        i: dict(
            added_mw=volt * i,
            remaining_mw=1000 * room - volt * i,
            added_bus_wh=24 * volt * i / 1000 / eff,
        )
        for i in [2.5, current, 5.5, 6, 10, 15, 20]
    }
    # MAX2371 low and high current proxies, 150 MHz evaluation-kit points.
    # Supply current is costed at the board rail, not the characterization voltage.
    result["bias"] = {}
    for bias, g, n, iip3 in [(2.5, 12, 2.1, -4), (3.5, 14.5, 1.8, -1)]:
        result["bias"][bias] = dict(
            threshold=[
                path(*net, v, 1, (g, n), excess=lin(x) - 1)[1] for x in [0, 10, 20]
            ],
            blocker_transfer=path(*network(156.8, parts, v), v, 1, (g, n))[0],
            im3_input_at_minus40=3 * (-40) - 2 * iip3,
        )
    result["noise"] = {}
    for n in [0, 3, 6, 10, 15, 20, 30]:
        a, b = [p[1] for p in compare(net, excess=lin(n) - 1)]
        result["noise"][n] = [a, b, a - b]

    def antenna(eta, vswr, cable=feed):
        # Reference incident power at an ideal 0 dBi co-polar antenna.
        gamma = (vswr - 1) / (vswr + 1) / lin(cable)
        phases = np.exp(1j * np.deg2rad(np.arange(0, 360, 5)))
        loss = (
            cable - db(eta) - db((1 - ((vswr - 1) / (vswr + 1)) ** 2) / (1 - gamma**2))
        )
        samples = np.array(
            [
                [p[1] + loss for p in compare(net, source=gamma * phase)]
                for phase in phases
            ]
        )
        return np.percentile(samples, [0, 50, 100], axis=0)

    result["antennas"] = {
        str(e): antenna(e, swr).tolist() for e in [0.001, short, 0.05, 0.1, 0.2]
    }
    result["mast"] = antenna(mast, mswr).tolist()
    result["mast_break_even_pct"] = 100 * lin(
        antenna(1, mswr)[1, 0] - antenna(short, swr)[1, 1]
    )
    assert np.isclose(
        antenna(result["mast_break_even_pct"] / 100, mswr)[1, 0],
        antenna(short, swr)[1, 1],
    )
    result["detuned"] = antenna(short, 10).tolist()
    result["mast_extra_2dB"] = antenna(mast, mswr, feed + 2).tolist()
    rng = np.random.default_rng(4362)

    def sample():
        # A stress box, not a probability distribution of manufactured units.
        p = {k: x * rng.uniform(0.95, 1.05) for k, x in parts.items()}
        alt = v.copy()
        alt[10:15] = rng.uniform(
            [430, 0.8, 0.1, 25, 200], [640, 1.2, 0.5, 80, 1000]
        ).tolist()
        a, b = compare(network(f1, p, alt))
        return [a[0], a[1], b[1], a[1] - b[1]]

    runs = np.array([sample() for _ in range(4000)])
    result["stress"] = np.percentile(runs, [5, 50, 95], axis=0).tolist()
    result["half_run"] = np.percentile(runs[:2000], [5, 50, 95], axis=0).tolist()
    # Independent matched Friis and ideal splitter limits.
    thru = np.array([[0, 1], [1, 0]])
    ideal = np.array([[0, 1, 1], [1, 0, 0], [1, 0, 0]]) / np.sqrt(2)
    a, b = compare((thru, ideal))
    assert np.isclose(a[0], -db(2))
    assert np.isclose(
        a[1] - b[1], db(2 * lin(v[15]) / (lin(nf) + (2 * lin(v[15]) - 1) / lin(gain)))
    )
    assert np.isclose(path(thru, ideal, v, 1, (0, 0))[1], a[1])
    assert np.isclose(antenna(0.1, 1, 0)[1, 0] - antenna(1, 1, 0)[1, 0], 10)
    assert np.isclose(antenna(1, 1, 0)[1, 0], compare(net)[0][1])
    assert result["noise"][30][2] < 0.1
    assert result["power"][20]["remaining_mw"] < 0
    for invalid in [dict(source=1), dict(excess=-1)]:
        try:
            path(*net, v, 1, **invalid)
        except ValueError:
            continue
        raise AssertionError(invalid)
    assert all(np.linalg.svd(x, compute_uv=False)[0] < 1.0001 for x in net)
    result["fingerprints"] = {
        p.name: digest(p)
        for p in [
            BOARD,
            HERE / "prepare.py",
            HERE / "simulate.py",
            OUT / "configuration.json",
            OUT / "splitter.zip",
            OUT / "current.xml",
        ]
    }
    (OUT / "results.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    plot(result, short, mast)


def plot(data, short, mast):
    """Render the two sensitivities separately so they are not added twice."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 5.3))
    navy, teal, amber = "#16334e", "#007c79", "#ba5425"
    fig.subplots_adjust(left=0.10, right=0.97, top=0.76, bottom=0.22, wspace=0.36)
    fig.text(
        0.04,
        0.92,
        "Antenna efficiency and the value of a shared amplifier",
        fontsize=18,
        weight="bold",
        color=navy,
    )
    fig.text(
        0.04,
        0.855,
        "IC-01   /   161.975 MHz   /   15 dB gain, 2 dB amplifier noise figure   /   Illustrative thresholds",
        fontsize=11,
        color=navy,
    )
    for axis in [ax, bx]:
        axis.spines[["top", "right"]].set_visible(False)
        axis.grid(axis="y", alpha=0.2)
        axis.tick_params(colors=navy)
    for idx, (txt, col) in enumerate([("Passive", navy), ("Shared LNA", teal)]):
        x = [100 * float(k) for k in data["antennas"]]
        y = [a[1][idx] for a in data["antennas"].values()]
        ax.semilogx(x, y, "o-", color=col, label=txt, lw=2)
        ax.scatter(100 * mast, data["mast"][1][idx], marker="D", s=70, color=col)
    ax.set_xticks([0.1, 1, 5, 20, 50], ["0.1", "1", "5", "20", "50"])
    ax.set_xlabel("Radiation efficiency (%)")
    ax.set_ylabel("Required incident power (dBm at 0 dBi)")
    ax.legend(frameon=False)
    ax.set_title(
        "Lower threshold reaches weaker signals", loc="left", fontsize=12, color=navy
    )
    bx.plot(
        list(data["noise"]),
        [a[2] for a in data["noise"].values()],
        "o-",
        lw=2,
        color=amber,
    )
    bx.set_ylim(bottom=0)
    bx.set_xlabel("Total input noise above 290 K (dB)")
    bx.set_ylabel("Sensitivity improvement (dB)")
    bx.set_title(
        "Input noise limits the benefit of gain", loc="left", fontsize=12, color=navy
    )
    fig.text(
        0.04,
        0.05,
        "Left   •   Circles use 4:1 VSWR, diamonds use 1.5:1. Both include 1 dB feed loss.      Right   •   Matched source at J1.",
        color=navy,
    )
    fig.savefig(OUT / "comparison.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
