"""Simplify short detours on a routed two-surface board without moving vias."""

import json
import math
from collections import defaultdict
from shapely import Point, LineString, box, STRtree

TX = set("PWMA PWMB DRIVE_A DRIVE_B OUTP OUTM TXP TXM".split())
RX = set(
    "MUX_A MUX_B MUX_A2 MUX_B2 CA CB CA2 CB2 PLUS MINUS PLUS2 MINUS2 G1 G12 REF".split()
)


def candidates(a, b):
    """Yield direct and diagonal-first or last paths with 45 degree bends."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = min(abs(dx), abs(dy))
    if d < 1e-6 or abs(abs(dx) - abs(dy)) < 1e-6:
        yield [a, b]
    else:
        for c, sign in [(a, 1), (b, -1)]:
            yield [
                a,
                tuple(
                    round(x + sign * math.copysign(d, v), 6)
                    for x, v in zip(c, (dx, dy))
                ),
                b,
            ]

        # Split an axial leg to route a chamfer between parallel runs.
        axis = int(abs(dy) > abs(dx))
        slack = abs(abs(dx) - abs(dy))
        for ratio in (0.5, 0.25, 0.75):
            split = round(slack * ratio * 20) / 20
            if min(split, slack - split) < 0.18:
                continue
            u, v = list(a), list(b)
            u[axis] = round(u[axis] + math.copysign(split, (dx, dy)[axis]), 6)
            v[axis] = round(v[axis] - math.copysign(slack - split, (dx, dy)[axis]), 6)
            yield [a, tuple(u), tuple(v), b]


def gentle(path):
    """Reject turns sharper than 45 degrees."""
    for a, b, c in zip(path, path[1:], path[2:]):
        u, v = math.dist(a, b), math.dist(b, c)
        if math.dist(a, c) ** 2 < u * u + v * v + 1.41 * u * v - 1e-6:
            return False
    return True


def rect(x, y, w, h):
    """Convert center coordinates and full dimensions in mm to a pad envelope."""
    return box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def simplify(data, layer):
    """Keep chain endpoints at pads, vias and branches and test all new copper."""
    tracks = [(n, tuple(a), tuple(b)) for n, l, a, b in data["tracks"] if layer == l]
    obs = [(n, LineString([a, b]), 0.2) for n, a, b in tracks]
    obs.extend((n, Point(pt), 0.375) for n, pt in data["vias"])
    for center, radius in data.get("cutouts", []):
        obs.append((None, Point(center).buffer(radius, quad_segs=128), 0.551))
    obs.extend(
        (n, rect(*dims), 0.15)
        for key, n, *dims in data["pads"]
        if layer == "F.Cu" or key.startswith(("J", "SWD"))
    )
    index = STRtree([g for _, g, _ in obs])
    neighbors = defaultdict(list)
    for i, (n, a, b) in enumerate(tracks):
        for v in (a, b):
            neighbors[n, v].append(i)

    def fixed(n, v):
        ids = neighbors[n, v]
        if len(ids) != 2:
            return True
        return any(
            i not in ids and obs[i][0] == n
            for i in index.query(Point(v), predicate="dwithin", distance=0.05)
        )

    done = set()
    extra = []
    out = []
    for (n, start), ids in neighbors.items():
        if not fixed(n, start):
            continue
        sensitive = TX if n in RX else RX if n in TX else set()
        for i in ids:
            if i in done:
                continue
            path = [start]
            while i not in done:
                done.add(i)
                _, a, b = tracks[i]
                path.append(b if path[-1] == a else a)
                if fixed(n, path[-1]):
                    break
                i = next(k for k in neighbors[n, path[-1]] if k != i)
            # A same-net T midway along a segment needs its original copper.
            old = LineString(path)
            touched = index.query(old, predicate="intersects")
            if any(
                obs[j][0] == n
                and not old.intersection(obs[j][1])
                .difference(
                    Point(start).buffer(0.001).union(Point(path[-1]).buffer(0.001))
                )
                .is_empty
                and j not in done
                for j in touched
            ):
                out.extend((n, layer, a, b) for a, b in zip(path, path[1:]))
                continue
            k = 0
            while k + 2 < len(path):
                changed = False
                for end in range(min(len(path) - 1, k + 7), k + 1, -1):
                    for sub in candidates(path[k], path[end]):
                        if any(math.dist((20, 20), pt) > 19.4 for pt in sub):
                            continue
                        if len(sub) >= end - k + 1 or sub[0] == sub[-1]:
                            continue
                        if not gentle(
                            path[max(0, k - 1) : k] + sub + path[end + 1 : end + 2]
                        ):
                            continue
                        g = LineString(sub)
                        if any(
                            m != n
                            and g.distance(other)
                            < (0.56 if m in sensitive else gap) - 1e-7
                            for j in index.query(g, predicate="dwithin", distance=0.56)
                            for m, other, gap in [obs[j]]
                        ):
                            continue
                        if any(
                            m != n
                            and g.distance(other)
                            < (0.56 if m in sensitive else 0.2) - 1e-7
                            for m, other in extra
                        ):
                            continue
                        extra.append((n, g))
                        path[k : end + 1] = sub
                        changed = True
                        break
                    if changed:
                        break
                if not changed:
                    k += 1
            out.extend((n, layer, a, b) for a, b in zip(path, path[1:]))
    out.extend((n, layer, a, b) for i, (n, a, b) in enumerate(tracks) if i not in done)
    return out


def align(data, tracks):
    """Snap nearby parallel passives into rows where copper and courtyards permit."""
    parts = data["parts"]
    moves = {}
    obstacles = [(n, LineString([a, b]), 0.15) for n, l, a, b in tracks if l == "F.Cu"]
    obstacles.extend((n, Point(pt), 0.325) for n, pt in data["vias"])
    index = STRtree([g for _, g, _ in obstacles])
    for r, (x, y, w, h) in sorted(parts.items()):
        if r[0] not in "RC" or r in {"R90", "R91", "C93", "C94"}:
            continue
        axis = int(w > h)

        def near(a, b, c, d):
            return (w > h) == (c > d) and math.hypot(x - a, y - b) < 5.1

        group = [
            v[axis] for t, v in parts.items() if t[0] in "RC" and t != r and near(*v)
        ]
        old = (x, y)[axis]
        if old in group:
            continue
        for target in sorted(
            set(group), key=lambda z: (-group.count(z), abs(z - old), z)
        ):
            if abs(target - old) > 0.151:
                continue
            u, v = (x, target) if axis else (target, y)
            if any(
                t != r
                and abs(u - a) < (w + c) / 2 - 0.075
                and abs(v - b) < (h + d) / 2 - 0.075
                for t, (a, b, c, d) in parts.items()
            ):
                continue
            if math.hypot(abs(u - 20) + w / 2, abs(v - 20) + h / 2) > 19.56:
                continue
            ok = True
            for key, n, a, b, c, d in data["pads"]:
                if key.split(".")[0] != r:
                    continue
                g = rect(a + u - x, b + v - y, c, d)
                for j in index.query(g, predicate="dwithin", distance=0.325):
                    m, item, gap = obstacles[j]
                    if (
                        item.distance(g)
                        < (gap if n != m else (0.225 if gap > 0.3 else 0)) - 1e-7
                    ):
                        ok = False
            if ok:
                moves[r] = [u, v]
                parts[r][:2] = [u, v]
                break
    return moves


if __name__ == "__main__":
    from wind_circuit import WORK

    data = json.loads((WORK / "initial.json").read_text())
    tracks = simplify(data, "F.Cu") + simplify(data, "B.Cu")
    moves = align(data, tracks)
    from probes import trim

    tracks, removed = trim(data, tracks, moves)
    # The TP25 branch crosses D5.3 before terminating inside the pad.
    # After the probe move, remove the short tail, keeping the incoming leg.
    if "TP25" in moves:
        tail = ("B_A", "F.Cu", (6.0, 19.25), (6.35, 19.6))
        if tail in tracks:
            tracks.remove(tail)
    from isolation import spread

    tracks = spread(tracks)
    print(len(data["tracks"]), len(tracks), moves)
    (WORK / "clean.json").write_text(
        json.dumps(dict(tracks=tracks, moves=moves, removed=removed))
    )
