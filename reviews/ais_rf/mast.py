"""Compare wire surrogates for the dual AIS antenna, with a fixed lossy L match.

Run with the existing IC-01 export and a checksum-verified Ubuntu NEC2C executable.
Generated decks and output are kept in the study's build folder, never installed.
"""

import json
import math
import re
import subprocess
import numpy as np
from scipy.optimize import minimize
from .prepare import HERE, ROOT, OUT, digest
from .mast_inputs import MAST
from .simulate import load, db, lin, network, path


def read_inputs():
    """Reject stale SysML inputs and use the revision A board's actual netlist."""
    cfg = json.loads((MAST / "inputs.json").read_text())
    if cfg["model"] != digest(HERE / "mast.sysml") or cfg["parent"] != digest(
        OUT / "configuration.json"
    ):
        raise ValueError("Refresh mast inputs")
    v, parts = load()
    d = cfg["values"]
    if d[:10] != v[:10]:
        raise ValueError("Incorrect boat")
    return v, parts, d[10:20], d[20:]


def geometry(top, lower, style, p, offset=0, step=10):
    """Return NEC GW cards and driven segment. Dimensions are millimetres."""
    wires = []

    def wire(a, b, n):
        wires.append(
            f"GW {len(wires) + 1} {n} "
            + " ".join(f"{x / 1000:.8f}" for x in (*a, *b, p[3]))
        )

    start = (0, 0, -lower)
    # Equal segments on each side of the feed, with a center segment straddling z=0.
    length = top if style == "straight" else 20
    wire((0, 0, -step / 2), (0, 0, step / 2), 1)
    wire(start, (0, 0, -step / 2), round(lower / step - 0.5))
    wire((0, 0, step / 2), (0, 0, length), max(1, round(length / step - 0.5)))
    last = (0, 0, length)
    points = []
    if style.startswith("meander"):
        count = int(style.removeprefix("meander") or 6)
        for i in range(count):
            x = 8 * (-1) ** i
            points.extend([(x, 0, 20 + j * 120 / count) for j in (i, i + 1)])
        if top > 140:
            points.extend([(0, 0, 140), (0, 0, top)])
    elif style.startswith("helix"):
        turns = int(style.removeprefix("helix") or 8)
        sections = 10 if step < 10 else 8
        points = [
            (6 * math.cos(a), 6 * math.sin(a), 20 + 120 * a / (2 * turns * math.pi))
            for a in np.linspace(0, 2 * turns * math.pi, sections * turns + 1)
        ]
        if top > 140:
            points.extend([(0, 0, 140), (0, 0, top)])
    elif style != "straight":
        raise ValueError(style)
    for point in points:
        wire(last, point, max(1, round(math.dist(last, point) / step)))
        last = point
    if offset:
        center = (top - lower) / 2
        wire(
            (0, offset, center - p[9] / 2),
            (0, offset, center + p[9] / 2),
            round(p[9] / step),
        )
    return wires


def deck(wires, p, sweep):
    """Generate a free-space, finite-copper NEC2 deck with 12 horizon bearings."""
    return "\n".join(
        [
            "CM Blue Dog AIS free space",
            "CE",
            *wires,
            "GE 0",
            f"LD 5 0 0 0 {p[4]}",
            f"FR 0 {sweep}",
            "EX 0 1 1 0 1 0",
            "RP 0 1 12 1000 90 0 0 30",
            "EN",
            "",
        ]
    )


def parse(file):
    """Read complex impedance in ohms and worst vertical horizon power gain in dBi."""
    result = []
    for chunk in file.read_text().split("ANTENNA INPUT PARAMETERS")[1:]:
        row = chunk.splitlines()[3].split()
        r, x = map(float, row[6:8])
        lines = chunk.split("RADIATION PATTERNS")[1].splitlines()
        gains = [
            float(line.split()[2])
            for line in lines
            if line.strip().startswith("90.00 ")
        ]
        if len(gains) != 12 or r <= 0:
            raise ValueError(file)
        eta = float(re.search(r"EFFICIENCY\s*=\s*([\d.]+)", chunk)[1])
        result.append((complex(r, x), min(gains), eta))
    return result


def tune(z):
    """Solve a lossless series-first match for R<50, shunt-first otherwise.

    Return signed series reactance and shunt susceptance at 162 MHz and whether
    shunt is nearest the antenna. Choose the solution with smaller series |X|
    or shunt |B| respectively. Values are electrical burdens, not a parts list.
    """
    if z.real <= 50:
        x = math.sqrt(z.real * (50 - z.real)) * np.sign(z.imag or 1)
        return x - z.imag, x / (50 * z.real), False
    y = 1 / z
    b = math.sqrt(y.real * (0.02 - y.real)) * np.sign(y.imag or 1)
    return b * 50 / y.real, b - y.imag, True


def match(z, tuning, ratio, ql, qc):
    """Return delivered fraction to 50 ohms and reflection looking into match.

    The passive reciprocal network is driven backwards by a 50 ohm source.
    Series and parallel losses use component Q at the test frequency.
    """
    x, b, shunt_first = tuning
    x *= ratio if x > 0 else 1 / ratio
    b *= ratio if b > 0 else 1 / ratio
    series = abs(x) / (ql if x > 0 else qc) + 1j * x
    shunt = abs(b) / (qc if b > 0 else ql) + 1j * b
    if shunt_first:
        z_in = series + 1 / (shunt + 1 / z)
        i = 1 / (50 + z_in) / (1 + z * shunt)
    else:
        z_in = 1 / (shunt + 1 / (series + z))
        i = z_in / (50 + z_in) / (series + z)
    fraction = 200 * z.real * abs(i) ** 2
    return fraction, (z_in - 50) / (z_in + 50)


def fit(z, p):
    """Maximize delivered power at nominal finite Q from two reactive starting points."""
    x, b, shunt = tune(z)
    assert np.isclose(match(z, (x, b, shunt), 1, np.inf, np.inf)[0], 1)

    def loss(point):
        return -match(z, (point[0] * 50, point[1] / 50, shunt), 1, p[5], p[6])[0]

    starts = [
        (x / 50, b * 50),
        ((-2 * z.imag - x) / 50, -b * 50)
        if not shunt
        else (-x / 50, (-2 * (1 / z).imag - b) * 50),
    ]
    best = min(
        [
            minimize(loss, s, method="Nelder-Mead", options={"maxiter": 800})
            for s in starts
        ],
        key=lambda r: r.fun,
    )
    if not best.success:
        raise ValueError(best.message)
    return best.x[0] * 50, best.x[1] / 50, shunt


def main():
    """Solve both channels, robustness and convergence cases. Write reproducible JSON."""
    v, parts, d, p = read_inputs()
    if (
        digest(MAST / "solver.deb")
        != "200b63737ace725ebf4128388d16c506b3479a3fc41d01375eb0870ad33759ad"
    ):
        raise ValueError("Unexpected Ubuntu package")
    names = ["long", "extended", "strip", "short", "stub"]
    cases = {name: (a, b, "straight") for name, a, b in zip(names, d[::2], d[1::2])}
    cases.update(meander=(140, 140, "meander"), helix=(140, 140, "helix"))
    cases.update(meander12=(140, 140, "meander12"), helix16=(140, 140, "helix16"))
    for count in [12, 20]:
        cases[f"printed{count}"] = (d[4], d[5], f"meander{count}")
    for turns in [8, 12, 16, 20, 22, 24, 26, 28]:
        cases[f"loaded{turns}"] = (d[4], d[5], f"helix{turns}")
    folder = MAST / "decks"
    folder.mkdir(exist_ok=True)
    decks = {}
    for name, (a, b, style) in cases.items():
        for test, off, step in [
            ("base", 0, 10),
            ("fine", 0, 6),
            ("near", p[7], 10),
            ("far", p[8], 10),
            ("band", 0, 10),
        ]:
            wires = geometry(a, b, style, p, off, step)
            sweep = (
                f"2 0 0 {v[0]} {v[1] - v[0]:.8f}" if test == "band" else "3 0 0 158 4"
            )
            decks[name + "_" + test] = deck(wires, p, sweep)
    decks["control"] = deck(
        [
            "GW 1 1 0 0 -0.005 0 0 0.005 0.0005",
            "GW 2 45 0 0 -0.4625 0 0 -0.005 0.0005",
            "GW 3 45 0 0 0.005 0 0 0.4625 0.0005",
        ],
        p,
        "1 0 0 162 0",
    )
    for key, body in decks.items():
        (folder / (key + ".nec")).write_bytes(body.encode())
    subprocess.run(
        [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'set -e; cd build/analysis/ais/mast; for f in "$@"; do solver/usr/bin/nec2c -i"decks/$f.nec" -o"decks/$f.out"; done',
            "mast",
            *decks,
        ],
        cwd=ROOT,
        check=True,
    )
    raw = {k: parse(folder / (k + ".out")) for k in decks}
    if any(
        len(rows) != (1 if k == "control" else 2 if k.endswith("_band") else 3)
        for k, rows in raw.items()
    ):
        raise ValueError("Incomplete NEC sweep")
    control = raw["control"][0]
    print("Reference", control)
    assert (
        70 < control[0].real < 90 and 35 < control[0].imag < 55 and 2 < control[1] < 2.3
    )
    results = {}
    for name, (a, b, style) in cases.items():
        z, g, eta = raw[name + "_base"][1]
        tuning = fit(z, p)

        def realized(row, ratio=1, q=p[5], setting=tuning):
            impedance, gain, _ = row
            power, gamma = match(impedance, setting, ratio, q, p[6])
            if not 0 < power <= 1 - abs(gamma) ** 2 + 1e-7:
                raise ValueError("Nonpassive")
            return gain + db(power) - p[10]

        base = realized((z, g, eta))
        arm_loss = g - base - p[10]
        limits = []
        for channel, (imp, gain, _) in enumerate(raw[name + "_band"], 1):
            freq = v[channel - 1]
            frac, gamma = match(imp, tuning, freq / 162, p[5], p[6])
            gamma /= lin(p[10])
            available = frac / lin(p[10]) / (1 - abs(gamma) ** 2)
            net = network(freq, parts, v)
            limits.append(
                [
                    path(*net, v, channel, amp, gamma)[1] - gain - db(available)
                    for amp in (None, (12, 2.1))
                ]
            )
        fine = raw[name + "_fine"][1]
        result = dict(
            extents_mm=[a, b],
            blank_g=(a + b + 2 * p[11]) * p[0] * p[1] * p[2] / 1000,
            ohm=[z.real, z.imag],
            tune=tuning,
            copper_pct=eta,
            gain=g,
            match_loss=arm_loss,
            realized=base,
            channels=limits,
            coarse_to_fine=realized(fine) - base,
            fine_retuned=realized(fine, setting=fit(fine[0], p)) - base,
            near=realized(raw[name + "_near"][1]),
            far=realized(raw[name + "_far"][1]),
            detune=[realized(row) for row in raw[name + "_base"][::2]],
            q_sweep=[realized((z, g, eta), q=q) for q in [25, 80]],
        )
        results[name] = result
        print(name, json.dumps(result, default=float))
    report = dict(
        cases=results,
        reference=[control[0].real, control[0].imag, control[1]],
        hashes={
            x.name: digest(x)
            for x in [
                MAST / "inputs.json",
                MAST / "solver.deb",
                MAST / "solver/usr/bin/nec2c",
                HERE / "mast.py",
                HERE / "mast_inputs.py",
                HERE / "simulate.py",
                OUT / "current.xml",
                OUT / "splitter.zip",
            ]
        },
    )
    (MAST / "study.json").write_text(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
