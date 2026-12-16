"""Compare free-space balanced wire inserts for the IC-01 wing, all lengths in mm."""

import json
import math
import subprocess
import numpy as np
from .prepare import digest, ROOT, HERE, REVISION
from .mast import MAST, read_inputs, deck
from .em_grid import extract

OUT = MAST.parent / "formed"


def wires(arm, turns, sides, p):
    """Return NEC cards for two mirrored arms with a common 8 mm source segment."""
    cards = []

    def line(a, b, n=1):
        cards.append(
            f"GW {len(cards) + 1} {n} "
            + " ".join(f"{x / 1000:.9f}" for x in (*a, *b, p[3]))
        )

    line((0, 0, -4), (0, 0, 4))
    for sign in [-1, 1]:
        end = 110 if turns else arm
        line(
            (0, 0, 4 * sign),
            (0, 0, end * sign),
            round((end - 4) / (8 if sides == 8 else 6)),
        )
        if turns:
            pt = (0, 0, end * sign)
            for i in range(1, turns * sides + 1):
                angle = i * 2 * math.pi / sides
                nxt = (
                    5 * (math.cos(angle) - 1),
                    5 * math.sin(angle),
                    sign * (110 + 5 * i / sides),
                )
                line(pt, nxt)
                pt = nxt
            line(pt, (0, 0, arm * sign), round((arm - 110 - 5 * turns) / 8))
    return cards


def main():
    """Sweep length, check power balance and test the selected tip span at three meshes."""
    v, _, _, p = read_inputs()
    solver = MAST / "solver/usr/bin/nec2c"
    assert (
        digest(solver)
        == json.loads((MAST / "study.json").read_text())["hashes"]["nec2c"]
    )
    OUT.mkdir(exist_ok=True)

    def run(cases, sides):
        tags = {}
        for arm, turns in cases:
            cards = wires(arm, turns, sides, p)
            name = f"n{turns}-{arm}-{sides}"
            text = (
                deck(cards, p, f"2 0 0 {v[0]} {v[1] - v[0]:.8f}")
                .replace(f"LD 5 0 0 0 {p[4]}\n", "")
                .replace("RP 0 1 12 1000 90 0 0 30", "RP 0 37 12 1000 0 0 5 30")
            )
            (OUT / f"{name}.nec").write_bytes(text.encode())
            tags[name] = {
                i: "feed" if i == 1 else "arm" for i in range(1, len(cards) + 1)
            }
        subprocess.run(
            [
                "wsl.exe",
                "-d",
                "Ubuntu-24.04",
                "--exec",
                "bash",
                "-c",
                'set -e; cd build/analysis/ais/formed; for f in "$@"; do ../mast/solver/usr/bin/nec2c -i"$f.nec" -o"$f.out"; done',
                "study",
                *tags,
            ],
            check=True,
            cwd=ROOT,
        )
        for (arm, turns), name in zip(cases, tags, strict=True):
            rows = extract(OUT / f"{name}.out", tags[name], v, p)
            for r in rows:
                assert abs(10 * np.log10(r["mean_gain"])) < 0.5
                rrad = r["ohm"][0] * r["mean_gain"]
                r["eta_loss_scale"] = [
                    rrad / (rrad + r["loss_ohm"] * m) for m in [1, 5, 20]
                ]
                r["RL50_dB"] = -20 * np.log10(
                    abs(
                        (complex(rrad + r["loss_ohm"], r["ohm"][1]) - 50)
                        / (complex(rrad + r["loss_ohm"], r["ohm"][1]) + 50)
                    )
                )
            yield dict(arm=arm, turns=turns, sides=sides, channels=rows)

    chosen = []
    for n in [0, 5, 10, 15]:
        coarse = list(run([(l, n) for l in range(210 if n else 400, 461, 10)], 8))

        def score(x):
            return max(abs(r["ohm"][1]) for r in x["channels"])

        mid = min(coarse, key=score)["arm"]
        fine = list(run([(l, n) for l in range(mid - 12, mid + 13, 2)], 10))
        center = min(fine, key=score)["arm"]
        pick = min(
            run([(l, n) for l in range(center - 6, center + 7, 2)], 12), key=score
        )
        assert abs(pick["arm"] - center) < 6
        check = next(run([(pick["arm"], n)], 8))
        medium = next(x for x in fine if x["arm"] == pick["arm"])
        print(
            n,
            pick["arm"],
            [
                (x["channels"][0]["ohm"], x["channels"][0]["mean_gain"])
                for x in (pick, check)
            ],
            pick["channels"][0]["eta_loss_scale"],
        )
        chosen.append([pick, medium, check])
    report = dict(
        revision=REVISION,
        span_mm=v[7] * 1000,
        channels_MHz=v[:2],
        loss_scale=[1, 5, 20],
        chosen=chosen,
        sources={
            str(x.relative_to(ROOT)): digest(x)
            for x in [
                HERE / "formed.py",
                HERE / "em_grid.py",
                HERE / "mast.py",
                solver,
                MAST / "inputs.json",
            ]
        },
    )
    (OUT / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
