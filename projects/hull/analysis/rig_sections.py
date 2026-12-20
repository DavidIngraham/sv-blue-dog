"""Cross-check solid volume by integrating the two original diagonal families.

Only the axial integral uses quadrature. Within a horizontal slice the foil,
slots, holes and clipped diagonal strips are integrated by signed trapezoids.
The tiny separated root gusset is part of the measured crossed sheets.
"""

from math import pi
import numpy as np
import shapely as sh

from . import rig_lattice as lattice, rig_radio as rr


def area_below(section):
    """Build the cumulative area A(x) of a polygon left of a vertical cut."""
    section = sh.orient_polygons(section, exterior_cw=True)
    rings = sh.get_rings(sh.get_parts(section))
    points = np.concatenate([sh.get_coordinates(t)[:-1] for t in rings])
    ends = np.concatenate([sh.get_coordinates(t)[1:] for t in rings])
    edges = np.abs(ends[:, 0] - points[:, 0]) > 1e-8
    x, y = points[edges].T
    u, v = ends[edges].T
    k = np.unique(np.r_[x, u])
    slope = (v - y) / (u - x)
    first, last = np.searchsorted(k, x), np.searchsorted(k, u)

    def accumulate(weights):
        return np.cumsum(
            np.bincount(first, weights, len(k)) - np.bincount(last, weights, len(k))
        )

    m = accumulate(slope)
    width = m * k + accumulate(y - slope * x)
    d = np.diff(k)
    base = np.r_[0.0, np.cumsum(d * (width[:-1] + 0.5 * m[:-1] * d))]
    if not np.isclose(base[-1], section.area, rtol=1e-7):
        raise ValueError("Area sweep failed closure")

    def partial(t):
        t = np.clip(t, k[0], k[-1])
        i = np.searchsorted(k, t, side="right") - 1
        dx = t - k[i]
        return base[i] + dx * (width[i] + 0.5 * m[i] * dx)

    return partial


def crossed(data, span, hollow, step=0.035):
    """Integrate the cut sheets by axial midpoints, splitting at each board and cable."""
    d = data["dims"]
    r = data["radioLayout"]
    web = d["Web"]
    pitch = d["Pitch"]
    rise = d["Rise"]
    if not 0 < web < pitch / 2 or rise <= 0:
        raise ValueError("Sheet dimensions")
    L = span - d["RootGap"]
    mid = L / 2
    bore = d["TubeOD"] * 0.5 + d["Bond"] + d["Sleeve"]
    seat = sh.Point(d["MastX"], 0).buffer(bore, quad_segs=256)
    strips = hollow.difference(seat)
    windows = []
    for label, b in [
        ("Spine", (101.9, 12.7, -mid, 108.1, 18.9, 141.0)),
        *lattice.pockets(r, span),
    ]:
        x, y, z, u, v, t = b
        hole = sh.box(x, y, u, v)
        if not strips.contains(hole):
            raise ValueError("Clearance invalid for " + label)
        windows.append((hole, z, t))
    stop = mid - d["Wall"]
    heights = sorted(
        {-stop, stop} | {x for _, z, t in windows for x in (z, t) if -stop < x < stop}
    )
    vol = 0.0
    for a, b in zip(heights, heights[1:]):
        holes = sh.union_all([shape for shape, z, t in windows if z < (a + b) / 2 < t])
        section = strips.difference(holes)
        area = area_below(section)
        n = int(np.ceil((b - a) / step))
        z = mid + a + (np.arange(n) + 0.5) * (b - a) / n
        shift = (z / rise) % 1
        # Both slopes create overlapping strips at crossings. Integrate
        # their union, including the parts left and right of the first web.
        i = np.arange(-2, 10)
        phase = d["MastX"] - 0.5 * d["Chord"] + 7
        x = (
            np.sort(np.hstack((i + shift[:, None], i - shift[:, None])), axis=1) * pitch
            + phase
        )
        R = x + 0.5 * web
        left = x - 0.5 * web
        left[:, 1:] = np.maximum(left[:, 1:], R[:, :-1])
        vol += np.sum(area(R) - area(left)) * (b - a) / n
    return float(vol)


def expected(data, span, skin=None):
    """Derive the dimensions and volumes of independently manufactured parts."""
    from .rig import profiles

    d = data["dims"]
    x = d["MastX"]
    s = d["Skin"] if skin is None else skin
    foot = d["DeckZ"] + d["RootGap"]
    tip = d["DeckZ"] + span
    L = tip - foot
    feed = (tip + foot) / 2
    cap = d["Wall"]
    outer, inner = profiles(data["outline"], s)
    hollow = profiles(data["outline"], s + cap)[1]
    hollow = sh.transform(hollow, lambda points: points + np.array([x, 0]))
    r = d["TubeOD"] / 2
    bond = r + d["Bond"]
    seat = bond + d["Sleeve"]
    bore = d["TubeID"] * 0.5
    if min(r - bore, bore, d["Bond"], s, cap, d["Overlap"]) <= 0 or not hollow.contains(
        sh.Point(x, 0).buffer(seat)
    ):
        raise ValueError("Invalid spar or shell")
    out = {}

    def record(k, volume, bounds, material):
        out[k] = dict(volume=volume, bounds=list(bounds), material=material)

    def profile(k, area, b, z, t, material):
        i, j, u, v = b
        record(k, area * (t - z), (i, j, z, u, v, t), material)

    def tube(k, x, y, z, t, rad, hole, material):
        profile(
            k,
            pi * (rad**2 - hole**2),
            (x - rad, y - rad, x + rad, y + rad),
            z,
            t,
            material,
        )

    for p, q, label, material in [
        (outer, inner, "Wing wrap", lattice.SKIN),
        (inner, hollow, "Printed shell", rr.POLYMER),
    ]:
        l, b, u, v = p.bounds
        profile(label, p.area - q.area, (x + l, b, x + u, v), foot, tip, material)
    tube("Mast seat", x, 0, foot, tip, seat, bond, rr.POLYMER)
    tube("Wing bond", x, 0, foot, tip, bond, r, lattice.EPOXY)
    tube("Spar", x, 0, 0, tip - d["Overlap"], r, bore, lattice.GLASS)
    for key, z, slot in [("Root cap", foot, 3.2), ("Crown cap", tip - cap, 0)]:
        profile(
            key,
            hollow.area - pi * (seat**2 + slot**2),
            hollow.bounds,
            z,
            z + cap,
            rr.POLYMER,
        )
    tube("RF bus extension", *rr.SPINE, 130, feed + rr.LOWER, 2.5, 0, rr.CABLE)
    tube("W1G downlead", x, 0, 0, tip - d["Overlap"], 2, 0, rr.CABLE)
    for tag, cx, y, sign, length, reverse in lattice.tip_runs(
        data["radioLayout"], span
    ):
        z = feed + sign * rr.ARM_END
        t = z + sign * length
        R = d["Wire"] * 0.5
        tube(tag + " continuation", cx, y, min(z, t), max(z, t), R, 0, rr.BRONZE)
        if reverse:
            cr = lattice.FOLD_R
            stop = t + sign * (cr + R)
            record(
                tag + " hairpin",
                pi**2 * R**2 * cr,
                [cx - R, y - R, min(t, stop), cx + 2 * cr + R, y + R, max(t, stop)],
                rr.BRONZE,
            )
            end = t - sign * reverse
            tube(
                tag + " return",
                cx + 2 * cr,
                y,
                min(t, end),
                max(t, end),
                R,
                0,
                rr.BRONZE,
            )
    l, b, u, v = hollow.bounds
    record(
        "M1-L crossed sheets",
        crossed(data, span, hollow),
        [l, b, foot + cap, u, v, tip - cap],
        rr.POLYMER,
    )
    return out
