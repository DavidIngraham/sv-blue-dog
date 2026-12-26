"""Map two-edge solver results onto the installed wing and compare meshes."""

import math

import numpy as np
from shapely.geometry import Point, Polygon


def curves(panel, rows, policy, stress):
    """Convert the two physical edge solutions into v2 FLU tables, with wake drag.

    The solver reverses the section's x coordinate only. As in WingPolar,
    reversal changes the signs of lift and pitch. The incoming-edge
    convention already expresses incidence in the archive frame.
    """
    i = int(stress)
    tables = {}
    for r in rows:
        sign = -1 if r["reverseChord"] else 1
        v = r["values"]
        tables["forward" if sign == 1 else "reverse"] = [
            [
                a,
                -sign * cl * policy["lift"][i],
                (cd + policy["cd"][i]) * policy["drag"][i],
                sign * cm * policy["moment"],
            ]
            for a, cl, cd, cm in zip(
                v["Alpha"], v["CLtot"], v["CDiw"], v["CMytot"], strict=True
            )
        ]
    if len(rows) != 2 or len(tables) != 2:
        raise ValueError("Need both physical edges")
    if not np.allclose(
        np.asarray(tables["forward"]) * [1, -1, 1, -1],
        tables["reverse"],
        rtol=0,
        atol=1e-6,
    ):
        raise ValueError("Opposite-edge loads fail crescent reflection")
    return dict(
        version=2,
        scale=panel["scale"],
        thickness=panel["thickness"],
        stress=stress,
        shape=[[u, -b or 0.0, -a or 0.0] for u, a, b in panel["points"]],
        **tables,
        low=policy["alphaMin"],
        high=policy["alphaMax"],
        heel=policy["heelLimit"],
        limit=policy["limit"][i],
        nu=policy["nu"],
        minRe=policy["reMin"],
    )


def install(c, wing, pivot):
    """Return axis ordinate in chord units and signed nearest skin distance in m."""
    u, left, right = np.asarray(wing["shape"]).T
    if (
        pivot != 0.5
        or not np.allclose(u + u[::-1], 1.0, rtol=0, atol=1e-12)
        or not np.array_equal(left, left[::-1])
        or not np.array_equal(right, right[::-1])
    ):
        raise ValueError("Require a mirrored crescent with a midchord shaft")
    offset = float(np.interp(pivot, u, (left + right) / 2))
    pt = Point(pivot, offset)
    skin = Polygon([*zip(u, left), *reversed(list(zip(u, right)))])
    gap = skin.boundary.distance(pt) * math.sqrt(c["sail"] / c["aspect"])
    return offset, gap if skin.contains(pt) else -gap


def mesh_delta(rows, policy):
    """Compare discretizations at every nominal angle without clipping bad points."""
    result = {}
    for name in ("CLtot", "CDiw", "CMytot"):
        delta = []
        for reverse in (False, True):
            a, b = sorted(
                [r for r in rows if r["reverseChord"] == reverse],
                key=lambda r: r["level"],
            )
            delta.extend(
                abs(x - y)
                for angle, x, y in zip(
                    a["values"]["Alpha"],
                    a["values"][name],
                    b["values"][name],
                    strict=True,
                )
                if policy["alphaMin"] <= angle <= policy["alphaMax"]
            )
        result[name] = max(delta)
    return result
