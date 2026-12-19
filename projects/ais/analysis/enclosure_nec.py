"""Sensitivity to helical current paths using thin-wire NEC2C, outside FDTD.

The proxy wire is intentionally thinner than the physical spring. Do not use
its impedance to select parts. All construction dimensions in mm.
"""

import json, math
from pathlib import Path

root = Path("build/analysis/ais/ethernet/nec")
cfg = json.loads(Path("projects/ais/cad/ethernet/rf-config.json").read_text())


def deck(length, turns, sides):
    """Generate a connected PEC cage, return grid and regularized helical pair."""
    cards = []

    def wire(a, b, n=1, r=0.25):
        cards.append(
            f"GW {len(cards) + 1} {n} "
            + " ".join(f"{v / 1000:.9f}" for v in (*a, *b, r))
        )

    if length == 0:
        wire((0, 0, -462.64), (0, 0, 462.64), 61, 0.5)
    else:
        g = length - cfg["clear_mm"]
        top = -g - cfg["projection_mm"]
        gap = cfg["gap_mm"]
        s = cfg["spring_separation_mm"] / 2
        rad = (cfg["coil_od_mm"] - cfg["wire_diameter_mm"]) / 2
        wire((s, 0, 0), (s, 0, gap), 3, 0.08)
        for x in (s, -s):
            pts = []
            for j in range(turns * sides + 1):
                theta = 2 * math.pi * j / sides
                pts.append(
                    (
                        x + rad * math.sin(theta),
                        rad * (1 - math.cos(theta)),
                        gap + cfg["bridge_mm"] * j / (turns * sides),
                    )
                )
            for a, b in zip(pts, pts[1:]):
                wire(a, b, 1, 0.08)
        wire((-s, 0, gap + 25), (s, 0, gap + 25), 9, 0.08)
        xx = [-12, -s, 0, s, 12]
        zz = [-g * j / round(g / 9) for j in range(round(g / 9) + 1)]
        for z in zz:
            for a, b in zip(xx, xx[1:]):
                wire((a, 0, z), (b, 0, z))
        for x in xx:
            for a, b in zip(zz, zz[1:]):
                wire((x, 0, a), (x, 0, b))
        wire((0, 0, -g), (0, 0, top), 3)
        xs = [-77, -58, -39, -19, 0, 23]
        ys = [-29, -14, 0, 11]
        zs = [top - i * 20 for i in range(6)]
        for i, x in enumerate(xs):
            for j, y in enumerate(ys):
                for k, z in enumerate(zs):
                    a = (x, y, z)
                    if (j in (0, 3) or k in (0, 5)) and i < 5:
                        wire(a, (xs[i + 1], y, z))
                    if (i in (0, 5) or k in (0, 5)) and j < 3:
                        wire(a, (x, ys[j + 1], z))
                    if (i in (0, 5) or j in (0, 3)) and k < 5:
                        wire(a, (x, y, zs[k + 1]))
    return "\n".join(
        [
            "CM E1 thin wire diagnostic",
            "CE",
            *cards,
            "GE 0",
            "FR 0 2 0 0 161.975 0.05",
            f"EX 0 1 {2 if length else 31} 0 1 0",
            "RP 0 1 72 1000 90 0 0 5",
            "EN",
            "",
        ]
    )


def main():
    """Write deterministic diagnostic decks for WSL nec2c."""
    root.mkdir(parents=True, exist_ok=True)
    for n in [0, 54, 140, 155, 171]:
        for t, k in [(22, 6), (22, 8), (18, 6)] if n else [(0, 0)]:
            (root / f"{n}-{t}-{k}.nec").write_bytes(deck(n, t, k).encode())


if __name__ == "__main__":
    main()
