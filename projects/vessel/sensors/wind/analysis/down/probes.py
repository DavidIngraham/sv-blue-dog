"""Shorten dead-end probe branches by finding accessible sites on through routes."""

from collections import defaultdict
import math
from shapely import LineString, Point, STRtree


def trim(data, tracks, moves):
    """Remove only leaf chains, stopping at the first branch or another terminal."""
    parts = data["parts"]
    gone = set()
    vias = {(n, tuple(v)) for n, v in data["vias"]}
    adjacency = defaultdict(set)
    edges = {}
    for i, (n, layer, a, b) in enumerate(tracks):
        u, v = (n, layer, tuple(a)), (n, layer, tuple(b))
        edges[i] = (u, v)
    for n, v in vias:
        edges[n, v] = ((n, "F.Cu", v), (n, "B.Cu", v))
    for i, (a, b) in edges.items():
        adjacency[a].add(i)
        adjacency[b].add(i)
    # Split out mid-segment branch points before pruning.
    for i, (a, b) in list(edges.items()):
        if not isinstance(i, int):
            continue
        n, l, pt = a
        dx, dy = b[2][0] - pt[0], b[2][1] - pt[1]
        count = round(max(abs(dx), abs(dy)) * 20)
        for step in range(1, count):
            branch = (
                n,
                l,
                (
                    round(pt[0] + dx * step / count, 5),
                    round(pt[1] + dy * step / count, 5),
                ),
            )
            if branch in adjacency:
                adjacency[branch].add(i)
                adjacency[a].add(("stop", i))
                adjacency[b].add(("stop", i))
                break
    front = [
        (i, n, LineString([a, b]))
        for i, (n, l, a, b) in enumerate(tracks)
        if l == "F.Cu"
    ]
    index = STRtree([g for i, n, g in front])
    occupied = set()
    for key, n, x, y, w, h in data["pads"]:
        if not key.startswith("TP"):
            occupied.update(
                node
                for node in adjacency
                if node[0] == n
                and node[1] == "F.Cu"
                and abs(node[2][0] - x) <= w / 2 + 0.05
                and abs(node[2][1] - y) <= h / 2 + 0.05
            )

    def available(ref, n, pt, discard):
        x, y = pt
        if math.hypot(x - 20, y - 20) > 19.05:
            return False
        if any(
            r != ref and abs(a - x) < w / 2 + 0.44 and abs(b - y) < h / 2 + 0.44
            for r, (a, b, w, h) in parts.items()
        ):
            return False
        if any(
            abs(x - v[0]) < 0.64
            and abs(y - v[1]) < 0.64
            and (m, v) not in discard
            and (m, v) not in gone
            for m, v in vias
        ):
            return False
        probe = Point(pt)
        return all(
            front[j][0] in gone or front[j][1] == n
            for j in index.query(probe, predicate="dwithin", distance=0.46)
        )

    for key, n, x, y, w, h in data["pads"]:
        if not key.startswith("TP") or n in ("GND", "V33", "MAG_INT"):
            continue
        ref = key.split(".")[0]
        start = (n, "F.Cu", (round(x * 20) / 20, round(y * 20) / 20))
        node = start
        cut = set()
        length = 0
        while node not in occupied:
            next_edges = adjacency[node] - cut - gone
            if len(next_edges) != 1:
                break
            i = next(iter(next_edges))
            if i not in edges or node not in edges[i]:
                break
            u, v = edges[i]
            node = u if v == node else v
            length += math.dist(u[2], v[2])
            cut.add(i)
        if length < 1 or not cut:
            continue
        options = []
        for i, m, g in front:
            if m != n or i in cut or i in gone:
                continue
            a, b = g.coords
            steps = round(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 20)
            for j in range(0, steps + 1, 2):
                pt = tuple(round(u + (v - u) * j / steps, 3) for u, v in zip(a, b))
                for dx, dy in [(0, 0), (0.15, 0), (-0.15, 0), (0, 0.15), (0, -0.15)]:
                    near = round(pt[0] + dx, 3), round(pt[1] + dy, 3)
                    if available(ref, n, near, cut):
                        options.append(
                            (math.dist(near, node[2]) + 10 * math.hypot(dx, dy), near)
                        )
        if not options:
            continue
        pt = min(options)[1]
        if ref == "TP27" and "TP26" in moves:
            aligned = (moves["TP26"][0], pt[1])
            if abs(pt[0] - aligned[0]) < 0.06 and available(ref, n, aligned, cut):
                pt = aligned
        gone.update(cut)
        moves[ref] = pt
        parts[ref][:2] = pt
        occupied.add((n, "F.Cu", pt))
        print(ref, n, round(length, 2), pt)
    return [row for i, row in enumerate(tracks) if i not in gone], sorted(vias & gone)
