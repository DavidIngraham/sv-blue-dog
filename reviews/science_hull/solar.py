"""H1 solar quadrature and chronological reserve screen. Run from the repository root."""

from pathlib import Path
from types import SimpleNamespace
import gzip
import json
import hashlib
import numpy as np
from tools.boat_analysis.geometry import science_hull as hull
from tools.boat_analysis.science import science_model, MANIFEST
from tools.boat_analysis.model.runtime import ROOT

HERE = Path(__file__).parent
WEATHER = HERE / "solar-era5.json.gz"
OUT = ROOT / "build/analysis/h1-solar"


def inputs():
    """Resolve SC-01 geometry, duty and provisional PV inputs through pinned OpenSysML."""
    p, provenance = hull.baseline()
    model = science_model()

    def read(prefix, keys):
        return {
            k: float(model.eval("BlueDogScienceSolar::trial." + prefix + k))
            for k in keys.split()
        }

    v = read(
        "",
        """minimumDailyWh assistMinimumDailyWh deckLength deckWidth deckCenterX innerY
    shaftRadius thicknessRatio faceSpan faceWidth axisGap pivot efficiency derating conversion
    rotary limitW awakeW channelW sleepW laminateKgM2 supportKg cells bypassGroups
    bypassCellLoss headingDeg trimDeg lossFactor extraW""",
    )
    v.update(
        read(
            "duty.",
            "days windowsPerDay secondsPerWindow payloadW propulsionW assistedHoursPerDay",
        )
    )
    v.update(read("budget.", "continuousW dailyWh deployableWh"))
    for key in ("days", "windowsPerDay", "cells", "bypassGroups"):
        v[key] = int(v[key])
    provenance["files"] = {
        f.name: hashlib.sha256(f.read_bytes()).hexdigest()
        for f in (Path(__file__), WEATHER, MANIFEST)
    }
    c = SimpleNamespace(**v)
    if (
        24 % c.windowsPerDay
        or c.cells % c.bypassGroups
        or not np.isfinite(list(v.values())).all()
    ):
        raise ValueError("Unequal watch intervals, substring sizes or missing inputs")
    return p, c, provenance


def weather():
    """Read end-stamped hourly means in fixed UTC−8. Return ENU unit sun vectors at interval midpoints."""
    d = json.loads(gzip.decompress(WEATHER.read_bytes()))
    h = d["hourly"]
    time = np.array(h["time"], dtype="datetime64[h]")
    expected = np.arange("2022-01-01T00", "2025-01-02T00", dtype="datetime64[h]")
    if not np.array_equal(time, expected) or d["utc_offset_seconds"] != -28800:
        raise ValueError("Incomplete or shifted weather")
    direct, diffuse, wind = np.array(
        [h[k] for k in ("direct_radiation", "diffuse_radiation", "wind_direction_10m")],
        float,
    )[:, 1:-23]
    if (
        not np.isfinite([direct, diffuse, wind]).all()
        or min(direct.min(), diffuse.min()) < 0
    ):
        raise ValueError("Invalid solar or wind observation")
    dates = time[:-24].astype("datetime64[D]")
    hour = np.arange(len(dates)) % 24 + 0.5
    day = (dates - dates.astype("datetime64[Y]").astype("datetime64[D]")).astype(int)
    g = 2 * np.pi * (day + (hour - 12) / 24) / 365.25
    eq = 229.18 * (
        0.000075
        + 0.001868 * np.cos(g)
        - 0.032077 * np.sin(g)
        - 0.014615 * np.cos(2 * g)
        - 0.040849 * np.sin(2 * g)
    )
    dec = (
        0.006918
        - 0.399912 * np.cos(g)
        + 0.070257 * np.sin(g)
        - 0.006758 * np.cos(2 * g)
        + 0.000907 * np.sin(2 * g)
        - 0.002697 * np.cos(3 * g)
        + 0.00148 * np.sin(3 * g)
    )
    a = np.deg2rad(15 * (hour - 12) + eq / 4 + d["longitude"] + 120)
    lat = np.deg2rad(d["latitude"])
    east = -np.cos(dec) * np.sin(a)
    north = np.cos(lat) * np.sin(dec) - np.sin(lat) * np.cos(dec) * np.cos(a)
    up = np.sin(lat) * np.sin(dec) + np.cos(lat) * np.cos(dec) * np.cos(a)
    # Keep horizontal energy unchanged. Bound the low-sun projection onto vertical faces.
    return dates[::24], SimpleNamespace(
        az=np.arctan2(east, north),
        up=up,
        direct=direct,
        diffuse=diffuse,
        wind=np.deg2rad(wind),
    )


def geometry(p, c):
    """Check gross footprints against the H1 waterline spline and mid-chord foil, in metres."""
    x, y = hull.plan(np.linspace(0, 5, 4097)).T
    along = np.linspace(
        c.deckCenterX - c.deckLength / 2, c.deckCenterX + c.deckLength / 2, 601
    )
    edge = (
        np.min(
            np.interp(
                along, (x - 0.5) * p["length"], y * p["beam"] / 2, left=0, right=0
            )
        )
        - c.innerY
        - c.deckWidth
    )
    chord = np.sqrt(p["sail"] / p["aspect"])
    span = chord * p["aspect"]
    if (
        min(
            edge,
            c.innerY - c.shaftRadius,
            span - c.faceSpan,
            chord * (1 - c.pivot) - c.axisGap - c.faceWidth,
        )
        < 0
    ):
        raise ValueError("Panel outside H1 envelope")
    return dict(
        edgeM=edge,
        chordM=chord,
        spanM=span,
        deckM2=2 * c.deckWidth * c.deckLength,
        wingM2=2 * c.faceWidth * c.faceSpan,
    )


def shadows(x, y, dx, dy, c, g):
    """Intersect panel-to-sun segments with a circular shaft and extruded rectangular foil envelope."""
    # Coordinates in the wing frame. The segment ends at the top of the rig.
    t = np.clip(-(x * dx + y * dy) / np.maximum(dx * dx + dy * dy, 1e-18), 0, 1)
    shaft = (x + t * dx) ** 2 + (y + t * dy) ** 2 <= c.shaftRadius**2

    def slab(origin, delta, lo, hi):
        u = np.where(abs(delta) < 1e-12, 1e-12, delta)
        a, b = (lo - origin) / u, (hi - origin) / u
        return np.minimum(a, b), np.maximum(a, b)

    chord = g["chordM"]
    h = chord * c.thicknessRatio / 2
    a, b = slab(x, dx, -c.pivot * chord, (1 - c.pivot) * chord)
    e, f = slab(y, dy, -h, h)
    foil = np.maximum(0, np.maximum(a, e)) <= np.minimum(1, np.minimum(b, f))
    return shaft, foil


def currents(w, p, c, g, tack, n, refine, orientation):
    """Return deck cell and wing face irradiances in W/m² for an upright heading proxy."""
    # Equal time on both headings, or specified absolute heading and chord bearing.
    if orientation is None:
        heading = w.wind + tack * np.deg2rad(c.headingDeg)
        trim = tack * np.deg2rad(c.trimDeg)
    else:
        heading, trim = np.deg2rad(orientation)
    angle = heading - w.az - trim
    horizontal = np.sqrt(np.maximum(0, 1 - w.up**2))
    wingBeam = (
        horizontal * np.sin(angle) * np.minimum(1000, w.direct / np.maximum(0.05, w.up))
    )
    wingBeam = np.where(w.up > 0, wingBeam, 0)
    wing = w.diffuse[:, None] / 2 + np.maximum(0, wingBeam[:, None] * [1, -1])
    idx = np.flatnonzero((w.direct > 0) & (w.up > 0))
    # Cell stripes run across each strip. Subdivide both axes for shadow area.
    m = n * c.cells
    nx, ny = 2 * refine, 4 * refine
    u = (np.arange(m * nx) + 0.5) / (m * nx) - 0.5
    v = c.innerY + c.deckWidth * (np.arange(ny) + 0.5) / ny
    X, Y = np.meshgrid(
        c.deckCenterX + c.deckLength * u - p["mast"], np.r_[v, -v], indexing="ij"
    )
    x = (X * np.cos(trim) + Y * np.sin(trim)).ravel()
    y = (Y * np.cos(trim) - X * np.sin(trim)).ravel()
    deck = np.broadcast_to(
        (w.direct + w.diffuse)[:, None, None], (len(w.up), 2 * n, c.cells)
    ).copy()
    total = np.zeros(3)
    for start in range(0, len(idx), 256):
        j = idx[start : start + 256]
        r = g["spanM"] * horizontal[j] / w.up[j]
        a, b = shadows(
            x, y, (r * np.cos(angle[j]))[:, None], (r * np.sin(angle[j]))[:, None], c, g
        )
        for k, blocked in enumerate((a, b, a | b)):
            total[k] += w.direct[j] @ blocked.mean(axis=1)
        shade = (
            (a | b).reshape(len(j), m, nx, 2, ny).mean(axis=(2, 4)).transpose(0, 2, 1)
        )
        deck[j] -= w.direct[j, None, None] * shade.reshape(len(j), 2 * n, c.cells)
    return deck, wing, total / (w.direct + w.diffuse).sum()


def curves(cells, c):
    """Piecewise constant panel current at each viable series voltage, normalized to full voltage.

    Each substring is current-limited by its weakest cell. For k active substrings
    use the k-th strongest current and deduct bypass drop for all others.
    """
    groups = c.bypassGroups
    levels = np.arange(1, groups + 1)
    voltage = levels / groups - (groups - levels) * c.bypassCellLoss / c.cells
    weakest = cells.reshape(*cells.shape[:-1], groups, -1).min(axis=-1)
    return np.sort(weakest, axis=-1)[..., ::-1] * voltage


def track(panel, groups):
    """Sum independent global peaks. Parallel branches share voltage and block reverse current."""
    return sum(panel[:, ids, :].sum(axis=1).max(axis=1) for ids in groups)


def simulate(p, c, w, n, refine=1, orientation=None):
    """Return PV watts at the pack boundary, before charger consumption, by circuit grouping."""
    g = geometry(p, c)
    result = {}
    shade = np.zeros(3)
    eta = c.efficiency * c.derating * c.conversion
    area = g["deckM2"] / (2 * n)
    sides = [list(range(n)), list(range(n, 2 * n))]
    for tack in (-1, 1):
        deck, wing, blocked = currents(w, p, c, g, tack, n, refine, orientation)
        shade += blocked / 2
        panels = curves(deck, c) * area * eta
        faces = (
            curves(np.repeat(wing[:, :, None], c.cells, axis=2), c)
            * c.rotary
            * eta
            * g["wingM2"]
            / 2
        )

        def add(name, channels, power):
            result[name] = (channels, result.get(name, (0, 0))[1] + power / 2)

        key = f"D{2 * n}"
        common = track(panels, [list(range(2 * n))])
        pair = track(panels, sides)
        separate = panels.max(axis=2).sum(axis=1)
        add(key + "/1", 1, common)
        add(key + "/2", 2, pair)
        add(key + "/each", 2 * n, separate)
        if n == 4:
            for i in range(2 * n):
                live = [j for j in range(2 * n) if j != i]
                add(f"{key}/open{i}", 1, track(panels, [live]))
            add(key + "/sideLost", 2, track(panels, [sides[0]]))
        add(key + "/noBypass", 1, panels[:, :, -1].sum(axis=1))
        add(key + "/ideal", 1, deck.mean(axis=(1, 2)) * g["deckM2"] * eta)
        add(key + "/clear", 1, (w.direct + w.diffuse) * g["deckM2"] * eta)
        add(
            key + "/series",
            1,
            curves(
                deck.reshape(len(deck), -1),
                SimpleNamespace(
                    cells=c.cells * 2 * n,
                    bypassGroups=c.bypassGroups * 2 * n,
                    bypassCellLoss=c.bypassCellLoss,
                ),
            ).max(axis=1)
            * g["deckM2"]
            * eta,
        )
        both = track(faces, [[0, 1]])
        add("W2/1", 1, both)
        add("W2/2", 2, faces.max(axis=2).sum(axis=1))
        add("W1/1", 1, faces[:, 0, -1])
        add(
            key + "W2/1",
            1,
            track(np.concatenate((panels, faces), axis=1), [list(range(2 * n + 2))]),
        )
        add(key + "W2/2", 2, common + both)
        add(key + "W2/3", 3, pair + both)
        add(key + "W2/each", 2 * n + 2, separate + both)
    return result, shade


def headroom(delta, capacity, hours):
    """Minimum Wh above protected reserve per midnight start. Nonpositive means stop.

    Start full. Maximum drawdown from any preceding high includes spilled energy.
    Continuing arithmetic after first breach only sizes the shortfall.
    """
    if len(delta) < hours or not np.isfinite(delta).all() or capacity <= 0:
        raise ValueError("Missing interval, empty schedule or invalid pack")
    paths = np.lib.stride_tricks.sliding_window_view(delta, hours)[::24]
    net = np.column_stack((np.zeros(len(paths)), paths.cumsum(axis=1)))
    return capacity - (np.maximum.accumulate(net, axis=1) - net).max(axis=1)


def run(
    c,
    dates,
    w,
    channels,
    watts,
    scale=1,
    extra=0,
    assist=False,
    limit=None,
    monthly=False,
):
    """Replay four equally spaced visits daily. Start at midnight, optional motor at noon."""
    hour = np.arange(len(watts)) % 24
    cost = (
        np.where(
            w.direct + w.diffuse > 0,
            c.awakeW + channels * c.channelW,
            channels * c.sleepW,
        )
        if channels
        else 0
    )
    pv = watts * scale - cost
    demand = (
        c.continuousW
        + extra
        + ((hour % (24 // c.windowsPerDay)) == 0)
        * c.payloadW
        * c.secondsPerWindow
        / 3600
    )
    if assist:
        demand += (hour == 12) * c.assistedHoursPerDay * c.propulsionW
    delta = np.minimum(pv - demand, c.limitW if limit is None else limit)
    margin = headroom(delta, c.deployableWh, 24 * c.days)
    starts = dates[: len(margin)]
    month = starts.astype("datetime64[M]").astype(int) % 12 + 1
    if monthly:
        return [float(margin[month == i].min()) for i in range(1, 13)]
    summary = {}
    for season, mask in [
        ("all", month > 0),
        ("JJA", (month >= 6) & (month <= 8)),
        ("DJF", (month <= 2) | (month == 12)),
        ("shoulder", np.isin(month, [3, 4, 5, 9, 10, 11])),
    ]:
        m = margin[mask]
        j = np.argmin(m)
        available = (
            np.lib.stride_tricks.sliding_window_view(pv, 24 * c.days)[::24][mask].sum(
                axis=1
            )
            / c.days
        )
        summary[season] = dict(
            starts=len(m),
            clear=int((m > 0).sum()),
            worstWh=float(m[j]),
            worstStart=str(starts[mask][j]),
            medianWh=float(np.median(m)),
            meanDailyPVWh=float(available.mean()),
        )
    return summary


def loading(p, c, g, deck, wing):
    """Superpose PV mass at deck, wing midspan and charger near machinery. Re-solve upright trim."""
    d = c.laminateKgM2 * g["deckM2"] * deck
    w = c.laminateKgM2 * g["wingM2"] * wing
    s = c.supportKg if d + w else 0
    fixed = p["fixedKg"] + d + s
    rig = p["rigKg"] + w
    q = p | dict(
        fixedKg=fixed,
        structureKg=p["structureKg"] + d + s,
        fixedZ=(p["fixedZ"] * p["fixedKg"] + d * p["deck"] + s * p["machineryZ"])
        / fixed,
        rigKg=rig,
        rigZ=(p["rigZ"] * p["rigKg"] + w * (p["deck"] + g["spanM"] / 2)) / rig,
    )
    r = hull.evaluate(q)
    # Move the deck lump from midships to strip centre, correcting equipment trim.
    travel = r["equipmentXM"] - d * c.deckCenterX / p["equipmentKg"]
    return dict(
        addedKg=d + w + s,
        gmMM=1000 * r["margins"]["initialGMm"],
        freeboardMM=1000 * r["freeboardM"],
        trimM=travel,
        travelMarginM=p["machineryTravel"] - abs(travel),
    )


def chart(rows):
    """Render worst energy margins by launch month. Negative entries are shortfalls in Wh."""
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="390" viewBox="0 0 1120 390" font-family="Segoe UI,Arial,sans-serif" fill="#143448">',
        '<rect width="1120" height="390" rx="14" fill="#f3f7f9"/>',
        '<text x="24" y="40" font-size="26" font-weight="bold">H1   /   Smallest 14-day margin above reserve (Wh)</text>',
        '<text x="24" y="73" font-size="19">Worst start in each month across 2022–24   ·   1,083 overlapping windows   ·   Sail duty</text>',
    ]
    for i, name in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()):
        items.append(
            f'<text x="{207 + 77 * i}" y="118" font-size="18" text-anchor="middle">{name}</text>'
        )
    for j, (label, row) in enumerate(rows.items()):
        y = 130 + 51 * j
        items.append(
            f'<text x="24" y="{y + 30}" font-weight="bold" font-size="19">{label}</text>'
        )
        for i, value in enumerate(row):
            x = 170 + 77 * i
            color = "#0b6c64" if value > 0 else "#963e24"
            items.append(
                f'<rect x="{x}" y="{y}" width="73" height="47" rx="5" fill="{color}"/>'
            )
            items.append(
                f'<text x="{x + 36.5}" y="{y + 31}" text-anchor="middle" font-size="20" fill="white">{value:+.0f}</text>'
            )
    items.append(
        '<text x="24" y="365" font-size="18">Teal stays above reserve. Rust shows how much planned energy was missing. Hourly simulation only.</text></svg>'
    )
    (OUT / "h1-solar.svg").write_text("\n".join(items) + "\n", encoding="utf-8")


def main():
    """Write reproducible results and input fingerprints. No installed energy credit."""
    p, c, provenance = inputs()
    dates, w = weather()
    g = geometry(p, c)
    bank = {"battery": (0, np.zeros_like(w.up))}
    for n in (1, 2, 3, 4, 6):
        arms, shadow = simulate(p, c, w, n)
        if n == 4:
            deck_shadow = shadow
        bank.update(arms)

    def replay(arm, **kwargs):
        return run(c, dates, w, *arm, **kwargs)

    report = {k: replay(v) for k, v in bank.items()}
    stress = {}
    keys = [
        "D2/1",
        "D2/2",
        "D4/1",
        "D4/2",
        "D6/1",
        "D8/1",
        "D8/2",
        "D12/1",
        "W2/1",
        "D4W2/2",
        "D8W2/2",
    ]
    for key in keys:
        a = bank[key]
        stress[key] = dict(
            lower=replay(a, scale=c.lossFactor),
            extra=replay(a, extra=c.extraW),
            adverse=replay(a, scale=c.lossFactor, extra=c.extraW),
            assist=replay(a, assist=True),
            limited=replay(a, limit=c.limitW / 4),
            outage=replay(
                (a[0], np.where((np.arange(len(w.up)) // 24) % c.days < 3, 0, a[1]))
            ),
        )
    for n in (2, 3, 4, 6):
        for label, pose, ref in [
            ("fine", None, 2),
            ("east", (90, 0), 1),
            ("north", (0, 0), 1),
        ]:
            alt, _ = simulate(p, c, w, n, ref, pose)
            for k in keys:
                if k in alt and (k != "W2/1" or n == 2):
                    stress[k][label] = replay(alt[k])
                    if label == "fine":
                        stress[k]["fineLower"] = replay(alt[k], scale=c.lossFactor)
                        stress[k]["fineAdverse"] = replay(
                            alt[k], scale=c.lossFactor, extra=c.extraW
                        )
    placement = {}
    for center in (-0.14, -0.06):
        moved = SimpleNamespace(**(vars(c) | dict(deckCenterX=center)))
        alt, _ = simulate(p, moved, w, 4)
        placement[center] = dict(
            edgeM=geometry(p, moved)["edgeM"], deck=replay(alt["D8/1"])
        )
    # Energy sensitivity only. Hold shading, voltage and electronics fixed.
    thresholds = {}
    for k in ("D4/1", "D8/1", "W2/1", "D8W2/2"):
        thresholds[k] = {}
        for season in ("JJA", "all"):
            lo, hi = 0, 1
            while replay(bank[k], scale=hi)[season]["worstWh"] <= 0 and hi < 16:
                hi *= 2
            if replay(bank[k], scale=hi)[season]["worstWh"] <= 0:
                thresholds[k][season] = None
                continue
            for _ in range(14):
                mid = (lo + hi) / 2
                if replay(bank[k], scale=mid)[season]["worstWh"] > 0:
                    hi = mid
                else:
                    lo = mid
            thresholds[k][season] = hi
    # Symmetric changes in both active face widths. Keep the deck, converters and shade fixed.
    sizing = {}
    for mm in (20, 40, 60, 80, 100):
        fraction = mm / (1000 * c.faceWidth)
        if fraction > 1:
            continue
        a = (2, bank["D8/1"][1] + fraction * bank["W2/1"][1])
        sizing[mm] = dict(
            base=replay(a),
            lower=replay(a, scale=c.lossFactor),
            assist=replay(a, assist=True),
            mass=loading(p, c, g, 1, fraction),
        )
    months = {
        name: replay(bank[key], monthly=True)
        for name, key in [
            ("Battery only", "battery"),
            ("Deck", "D8/1"),
            ("Wing", "W2/1"),
            ("Combined", "D8W2/2"),
        ]
    }
    result = dict(
        provenance=provenance,
        inputs=vars(c),
        geometry=g,
        blocked=deck_shadow.tolist(),
        monthlyWorstWh=months,
        loading={
            k: loading(p, c, g, d, b)
            for k, d, b in [
                ("battery", 0, 0),
                ("deck", 1, 0),
                ("wing", 0, 1),
                ("both", 1, 1),
            ]
        },
        cases=report,
        stress=stress,
        widthMM=sizing,
        placement=placement,
        scaleToClear=thresholds,
    )
    OUT.mkdir(exist_ok=True, parents=True)
    chart(months)
    (OUT / "results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print(g, result["blocked"], result["loading"])
    for k, v in report.items():
        print(
            k,
            *[
                (q["clear"], round(q["worstWh"], 1), round(q["meanDailyPVWh"], 2))
                for q in v.values()
            ],
        )


if __name__ == "__main__":
    main()
