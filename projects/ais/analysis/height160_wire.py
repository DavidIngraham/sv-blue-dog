"""Generate and solve thin-wire monopoles on the E1 enclosure, in mm.

Use WSL nec2c to solve the same feed, cage and conductor diameter for each
case. The matching study integrates conductor loss over the resulting currents.
"""

import json, math, sys, subprocess
from pathlib import Path

cad = Path("projects/ais/cad/ethernet")
e = json.loads((cad / "rf-config.json").read_text())
c = json.loads((cad / "height160.json").read_text())
directory = Path("build/analysis/ais/ethernet/height160/nec")


def geometry(
    turns=0,
    radius=0,
    start=0,
    span=0,
    hat=0,
    sides=8,
    mesh=1,
    lead=0,
    tip=154,
    scan=False,
    stack=26,
):
    """Construct a 6 mm source, vertical arm, optional in-line coil and end ring."""
    lines = []
    group = {}

    def wire(a, b, n=1, kind="arm", r=c["wire_radius_mm"]):
        tag = len(lines) + 1
        lines.append(
            f"GW {tag} {n} " + " ".join(f"{v / 1000:.9f}" for v in (*a, *b, r))
        )
        group[tag] = kind

    def straight(a, b, kind="arm"):
        wire(
            (0, 0, a), (0, 0, b), max(1, round((b - a) / (6 if mesh == 1 else 4))), kind
        )

    z = stack
    b = z + c["root_gap_mm"]
    assert tip + c["wire_radius_mm"] <= c["above_mm"] - c["tip_clearance_mm"]
    wire((0, 0, z), (0, 0, b), 1, "feed")
    straight(0, z, "neck")
    if turns:
        assert start >= b + 6 and start + span <= tip - 6 and span / turns >= 2.5
        straight(b, start)
        pt = (radius, 0, start)
        wire((0, 0, start), pt, 1, "coil")
        for i in range(1, sides * turns + 1):
            theta = i * math.tau / sides
            nxt = (
                radius * math.cos(theta),
                radius * math.sin(theta),
                start + span * i / (sides * turns),
            )
            wire(pt, nxt, 1, "coil")
            pt = nxt
        wire(pt, (0, 0, start + span), 1, "coil")
        straight(start + span, tip)
    else:
        straight(b, tip)
    if hat:
        ring = [
            (hat * math.cos(i * math.pi / 4), hat * math.sin(i * math.pi / 4), tip)
            for i in range(8)
        ]
        for j, a in enumerate(ring):
            wire(a, ring[(j + 1) % 8], max(1, round(hat / 10)))
            if j % 2 == 0:
                wire((0, 0, tip), a, max(1, round(hat / 6)))
    w, t, h = e["shell_mm"]
    x, y = e["feed_x_mm"], e["feed_y_mm"]
    xs = [-x, -58, -39, -19, 0, w - x]
    ys = [-y, -14, 0, t - y]
    zs = [-i * h / 5 for i in range(6)]
    if mesh == 2:

        def refine(a):
            return [v for i, j in zip(a, a[1:]) for v in [i, (i + j) / 2]] + [a[-1]]

        xs, ys, zs = map(refine, [xs, ys, zs])
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            for k, z in enumerate(zs):
                a = (x, y, z)
                ix = i in (0, len(xs) - 1)
                iy = j in (0, len(ys) - 1)
                iz = k in (0, len(zs) - 1)
                if (iy or iz) and i + 1 < len(xs):
                    wire(a, (xs[i + 1], y, z), 1, "case", 0.35)
                if (ix or iz) and j + 1 < len(ys):
                    wire(a, (x, ys[j + 1], z), 1, "case", 0.35)
                if (ix or iy) and k + 1 < len(zs):
                    wire(a, (x, y, zs[k + 1]), 1, "case", 0.35)
    if lead:
        wire((0, 0, -h), (0, 0, -h - abs(lead)), round(abs(lead) / 10), "lead")
    fr = "FR 0 21 0 0 157 .5" if scan else "FR 0 2 0 0 161.975 .05"
    rp = "RP 0 1 1 1000 90 0 0 0" if scan else "RP 0 37 12 1000 0 0 5 30"
    return "\n".join(
        [
            "CM E1 standalone vertical",
            "CE",
            *lines,
            "GE 0",
            fr,
            "EX 0 1 1 0 1 0",
            rp,
            "EN",
            "",
        ]
    ), group


def initial(stack=26):
    """Bound the coil space for a 24 mm envelope. Include wider hat diagnostics."""
    trials = {"whip": {}, "rim": dict(hat=10), "rim40": dict(hat=19)}
    for r in [7, 10]:
        for span in [32, 56]:
            for start in [42, round((186 - span) / 2), 142 - span]:
                for turns in range(4, min(16, int(span / 2.5)) + 1, 2):
                    for hat in [0, 10]:
                        trials[f"coil-{r}-{start}-{span}-{turns}-{hat}"] = dict(
                            radius=r, start=start, span=span, turns=turns, hat=hat
                        )
    if stack == 26:
        return trials
    short = {}
    for name, row in trials.items():
        t = dict(row, stack=stack)
        if "start" in row:
            t["start"] = round(
                stack
                + 16
                + (row["start"] - 42)
                * (142 - row["span"] - stack - 16)
                / (100 - row["span"])
            )
        short[f"s{stack}-{name}"] = t
    return short


def refinement():
    """Explore 20 mm diameter coils at 15 mm feed projection with finer discretization."""
    trials = {}
    for turns, hat, spans in [
        (8, 10, range(24, 43, 3)),
        (9, 10, range(36, 55, 3)),
        (10, 10, range(48, 67, 3)),
        (10, 0, range(32, 51, 3)),
        (11, 0, range(38, 57, 3)),
        (12, 0, range(44, 63, 3)),
    ]:
        for span in spans:
            for start in [62, 76, 90]:
                if start + span > 146:
                    continue
                trials[f"refine-{turns}-{hat}-{start}-{span}"] = dict(
                    turns=turns,
                    hat=hat,
                    start=start,
                    span=span,
                    radius=10,
                    stack=15,
                    sides=12,
                )
    return trials


def checks():
    """Vary build, leads and mesh around two finalists without retuning geometry."""
    checks = {}
    for name, key in [("plain", "refine-12-0-90-56"), ("crown", "refine-9-10-76-42")]:
        t = refinement()[key]
        for tag, changes in {
            "p8": {"sides": 8},
            "p16": {"sides": 16},
            "fine": {"mesh": 2},
            "rlo": {"radius": 9.75},
            "rhi": {"radius": 10.25},
            "tlo": {"tip": 153},
            "thi": {"tip": 155},
            "slo": {"span": t["span"] - 1},
            "shi": {"span": t["span"] + 1},
            "stack10": {"stack": 10},
            "stack26": {"stack": 26},
            "lead150": {"lead": 150},
            "lead300": {"lead": 300},
            "scan": {"scan": True},
        }.items():
            checks[name + "-" + tag] = dict(t, **changes)
    return checks


def run(cases):
    """Save solver decks and run only named cases in the checked-out analysis tree."""
    directory.mkdir(parents=True, exist_ok=True)
    for key, trial in cases.items():
        body, _ = geometry(**trial)
        (directory / (key + ".nec")).write_bytes(body.encode())
    subprocess.run(
        [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "bash",
            "-c",
            'set -e;cd build/analysis/ais/ethernet/height160/nec;for f in "$@";do ../../../mast/solver/usr/bin/nec2c -i"$f.nec" -o"$f.out";done',
            "height160",
            *cases,
        ],
        check=True,
    )


if __name__ == "__main__":
    run(
        {**initial(), **initial(15), **refinement(), **checks()}
        if len(sys.argv) == 1
        else json.loads(Path(sys.argv[1]).read_text())
    )
