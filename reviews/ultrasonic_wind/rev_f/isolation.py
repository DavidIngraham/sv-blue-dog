"""Open a channel beside the D connector for separation from the PWM return-side run."""


def spread(tracks):
    """Fan the four rear traces towards the perimeter on the 50 micrometre grid."""
    edits = {
        ("CA", (1.3, 15.35), (1.3, 25.15)): [
            (1.3, 16.2),
            (0.95, 16.55),
            (0.95, 23.6),
            (1.3, 23.95),
        ],
        ("D_A", (1.5, 24.75), (1.5, 16.25)): [
            (1.5, 23.85),
            (1.15, 23.5),
            (1.15, 16.85),
            (1.5, 16.5),
        ],
        ("PLUS", (3.35, 15.2), (1.7, 16.85)): [(1.35, 17.2)],
        ("MUX_A", (3.35, 24.45), (1.9, 23.0)): [(1.55, 23.3)],
    }
    replace = {
        ("PLUS", (2.95, 24.35)): (2.95, 25.0),
        ("MUX_A", (3.35, 24.45)): (3.35, 25.1),
        ("PLUS", (1.7, 16.85)): (1.35, 17.2),
        ("PLUS", (1.7, 23.1)): (1.35, 23.4),
        ("MUX_A", (1.9, 23.0)): (1.55, 23.3),
        ("MUX_A", (1.9, 16.95)): (1.55, 17.3),
    }
    result = []
    for n, l, a, b in tracks:
        if l != "B.Cu":
            result.append((n, l, a, b))
            continue
        key = n, a, b
        pts = [replace.get((n, a), a), *edits.get(key, []), replace.get((n, b), b)]
        result.extend((n, l, u, v) for u, v in zip(pts, pts[1:]) if u != v)
    return result
