"""Recheck W1G placement and coupling indicators using the project Python environment."""

import csv
import json
import math
from pathlib import Path
import sys
import subprocess

import numpy as np
import trimesh
from shapely import LineString, union_all, Point
from projects.vessel.sensors.wind.analysis.up.masthead import OUT, WORK, PCB, digest, terminals
from projects.vessel.sensors.wind.analysis.down.locator import draw


def envelope(cli):
    """Measure KiCad's installed model envelope in mm about the drill datum."""
    stl = WORK / "pop.stl"
    subprocess.run(
        [
            cli,
            "pcb",
            "export",
            "stl",
            "--force",
            "--user-origin",
            "120x95mm",
            "--subst-models",
            "-o",
            stl,
            PCB,
        ],
        check=True,
    )
    v = trimesh.load(stl, process=False).vertices
    high = v[v[:, 2] > 1.61]
    radius = float(np.linalg.norm(high[:, :2], axis=1).max())
    height = float(high[:, 2].max())
    assert 3 < height < 5.1 and radius < 20 and abs(v[:, 2].min()) < 0.001
    holes = terminals()
    assert max(math.hypot(*pt) for pt in holes.values()) + 1.07 < 18.8
    record = dict(
        componentRadiusMm=radius,
        heightFromBoardBottomMm=height,
        canGapMm=9.5 - height,
        pcbSha256=digest(PCB),
    )
    (OUT / "Envelope.json").write_text(json.dumps(record, indent=2) + "\n")
    print(record)


def proximity(tracks):
    """Screen same-face TX and sensitive RX centrelines within 0.5 mm."""
    tx = "PWMA PWMB DRIVE_A DRIVE_B OUTP OUTM TXP TXM".split()
    rx = "MUX_A MUX_B MUX_A2 MUX_B2 CA CB CA2 CB2 PLUS MINUS PLUS2 MINUS2 G1 G12 REF".split()
    rows = []
    for face in ["F.Cu", "B.Cu"]:

        def copper(names):
            return union_all(
                [
                    LineString([a, b])
                    for n, l, a, b in tracks
                    if l == face and n in names
                ]
            )

        source = copper(tx)
        for n in rx:
            path = copper([n])
            if not path.is_empty and not source.is_empty:
                rows.append(
                    [
                        face,
                        n,
                        round(source.distance(path), 4),
                        round(source.buffer(0.5).intersection(path).length, 4),
                    ]
                )
    with (OUT / "Proximity.csv").open("w", newline="") as f:
        csv.writer(f).writerows(
            [["Layer", "Receiver net", "Minimum mm", "Within 0.5 mm"], *rows]
        )
    print("RX near TX mm", sum(r[-1] for r in rows))


def bypass(data):
    """Measure shortest continuous top copper between supply and bypass pads.

    Node intersecting traces and allow contact anywhere inside the pad. The
    graph excludes layer changes. Report disconnected top paths explicitly.
    """
    import heapq
    from collections import defaultdict
    from shapely import box

    pads = {key: (n, x, y, w, h) for key, n, x, y, w, h in data["pads"]}
    rows = []
    for supply, cap in [
        ("U6.14", "C30"),
        ("U2.14", "C14"),
        ("U7.14", "C32"),
        ("U8.14", "C74"),
        ("U3.8", "C16"),
        ("U1.21", "C10"),
    ]:
        net, *src = pads[supply]
        (target,) = [
            row[1:]
            for key, row in pads.items()
            if key.startswith(cap + ".") and row[0] == net
        ]
        wires = union_all(
            [
                LineString([a, b])
                for n, l, a, b in data["tracks"]
                if n == net and l == "F.Cu"
            ]
        )
        edges = defaultdict(list)
        for line in getattr(wires, "geoms", [wires]):
            for a, b in zip(line.coords, list(line.coords)[1:]):
                edges[a].append(b)
                edges[b].append(a)
        for x, y, w, h in (src, target):
            pad = box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
            for v in list(edges):
                if pad.covers(Point(v)):
                    edges[x, y].append(v)
                    edges[v].append((x, y))
        queue = [(0, tuple(src[:2]))]
        seen = set()
        length = "via or indirect"
        while queue:
            cost, u = heapq.heappop(queue)
            if u in seen:
                continue
            seen.add(u)
            if u == tuple(target[:2]):
                length = round(cost, 3)
                break
            for v in edges[u]:
                if v not in seen:
                    heapq.heappush(queue, (cost + math.dist(u, v), v))
        rows.append(
            [supply, cap, net, round(math.dist(src[:2], target[:2]), 3), length]
        )
    with (OUT / "Bypass.csv").open("w", newline="") as f:
        csv.writer(f).writerows(
            [["Supply pin", "Capacitor", "Net", "Pad centers mm", "Top path mm"], *rows]
        )
    print(rows)


if __name__ == "__main__":
    data = json.loads((WORK / "native.json").read_text())
    if data["pcbSha256"] != digest(PCB):
        raise ValueError("Refresh board snapshot")
    proximity(data["tracks"])
    bypass(data)
    envelope(sys.argv[1])
    draw(OUT, WORK, json.loads((WORK / "initial.json").read_text())["dnp"], "G")
