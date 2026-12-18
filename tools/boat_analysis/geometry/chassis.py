"""C1 printed chassis and service envelopes for the selected H1 outer loft.

All study inputs are SI. Only the SolidCraft boundary uses mm. Parameterized
sections inherit their offsets from the numerical hull. Changing a hull or
station requires regeneration. Local gauges, pads and clearances can be
explored in the native timeline.
"""

import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

from .science_hull import plan
from ..science import science_model

PARAMS = """endX sternX bowX aftFrameX midFrameX foreFrameX web railY railBase railHeight flangeWidth flangeGauge stemGauge padLength padDepth pilotDiameter pilotDepth panelInset frameHeight frameGauge tubeRadius tubeWall pumpX pumpY pumpLength pumpWidth pumpHeight stockRadius printLimit printDensity dryLabFloor capTop capGauge jointGap capLap capFinish tabRise wingThicknessRatio retainedWingWaterKg""".split()
COLORS = dict(
    closure="#BD684E",
    panel="#438793",
    rail="#264F68",
    floor="#57AFA4",
    support="#DA9240",
    trunk="#77A6BB",
    pump="#E77E2A",
    access="#F9BE62",
    lab="#69C4BF",
)


def inputs():
    """Retrieve adopted C1 dimensions, refusing an unmodeled active pump."""
    model = science_model()
    base = "BlueDogScience::vessel.chassis."
    if any(model.eval(base + "pumpSpace." + k) for k in ("fitted", "dischargeOpen")):
        raise ValueError("C1 supports only a blank, unfitted pump reserve")
    return {k: float(model.eval(base + k)) for k in PARAMS}


def sections(r):
    """Interpolate the inside half-width probe from H1 finished sections in mm."""
    st = np.array(r["stationsM"]) * 1000
    lines = PchipInterpolator(st[:, 0], st[:, 1:], extrapolate=False)
    x, y = plan(np.linspace(0, 5, 4001)).T

    def width(station, height):
        a, b, w = lines(height).T
        return w / 2 * np.interp((station - a) / (b - a), x, y, left=0, right=0)

    return width


def layout(p, c, r):
    """Check service path, bearing access and joint stock before CAD.

    Return mm dimensions and sampled residuals. The axis-aligned inset is a
    preliminary bond allowance, not an exact surface-normal laminate offset.
    """
    if set(c) != set(PARAMS) or not np.isfinite(list(c.values())).all():
        raise ValueError("Missing or non-finite C1 inputs")
    d = {k: v * 1000 for k, v in c.items()}
    d.update(
        {
            k: p[k] * 1000
            for k in (
                "beam",
                "deck",
                "arm",
                "mast",
                "labX",
                "labBottom",
                "labLength",
                "labWidth",
            )
        }
    )
    if any(
        v <= 0
        for k, v in d.items()
        if k
        not in (
            "endX",
            "sternX",
            "aftFrameX",
            "pumpX",
            "labBottom",
            "labX",
            "capTop",
            "dryLabFloor",
        )
    ):
        raise ValueError("Invalid C1 dimensions")
    if (
        not d["endX"]
        < -d["arm"]
        < d["sternX"]
        < d["aftFrameX"]
        < d["labX"]
        < d["midFrameX"]
        < d["mast"]
        < d["foreFrameX"]
        < d["bowX"]
    ):
        raise ValueError("C1 frame order")
    if not (
        d["pilotDiameter"] < d["flangeWidth"]
        and d["flangeGauge"] < d["pilotDepth"] < d["padDepth"] < d["railHeight"]
        and d["stemGauge"] < d["flangeWidth"]
    ):
        raise ValueError("Blind insert stock")
    if (
        c["capTop"] > p["labBottom"] - p["clearance"] + 1e-10
        or not p["labBottom"] < c["dryLabFloor"] < p["deck"]
        or c["capTop"] + c["capFinish"] >= p["labBottom"]
        or c["capTop"] - 2 * c["capGauge"] - c["jointGap"]
        <= p["ballastHeight"] - p["depth"] - p["span"]
        or c["jointGap"] >= c["capLap"]
    ):
        raise ValueError("Invalid keel closure")
    for key in ("wingThicknessRatio", "retainedWingWaterKg"):
        d.pop(key)
    top = d["deck"] - d["panelInset"]
    seat = d["railBase"] + d["railHeight"] + d["frameGauge"]
    width = sections(r)
    xs = d["pumpX"] + np.array([-1, 1]) * d["pumpLength"] / 2
    ys = d["pumpY"] + np.array([-1, 1]) * d["pumpWidth"] / 2
    room = top - seat - d["pumpHeight"]
    gap = (
        min(width(x, z) - ys[1] for x in xs for z in np.linspace(seat, top, 20))
        - d["panelInset"]
    )
    if (
        min(
            room,
            gap,
            ys[0] - d["railY"] - d["flangeWidth"] / 2,
            xs[0] - d["sternX"] - d["web"] / 2,
            d["aftFrameX"] - xs[1] - d["frameGauge"] / 2,
        )
        <= 0
    ):
        raise ValueError("Blocked pump or extraction corridor")
    d.pop("printDensity")
    return d, dict(
        headroomMm=room,
        sideMarginMm=gap,
        seatMm=seat,
        volumeL=d["pumpLength"] * d["pumpWidth"] * d["pumpHeight"] / 1e6,
    )


def edge(width, x, inset, gauge, z):
    """Conservative half-width at the two sides of a panel and below its edge."""
    return (
        np.minimum(
            width(x - inset - gauge / 2, z - inset),
            width(x + inset + gauge / 2, z - inset),
        )
        - inset
    )


def commands(p, c, r):
    """Return one multi-body print job and a second view with colored keep-outs."""
    d, reserve = layout(p, c, r)
    width = sections(r)
    ops = []
    groups = {}

    def add(command, **params):
        ops.append(dict(command=command, params=params))

    def tag(name, group):
        groups.setdefault(group, []).append(name)
        return dict(name=name, body_name=name, operation="new")

    def box(name, group, corner, length, wide, high):
        add(
            "solid.box",
            corner=corner,
            length=length,
            width=wide,
            height=high,
            **tag(name, group),
        )

    def bore(target, label, base, diameter, height):
        add(
            "solid.cylinder",
            name=target + " " + label,
            operation="cut",
            targets=[target],
            base=base,
            diameter=diameter,
            height=height,
        )

    def sheet(name, group, offset, points, gauge, plane="YZ"):
        add("sketch.create", name=name + " section", plane=plane, offset=offset)
        add("sketch.line", points=points, closed=True)
        add("sketch.solve")
        add("sketch.finish")
        add("solid.extrude", distance=gauge, **tag(name, group))

    def color(group):
        add(
            "appearance.assign",
            bodies=groups[group],
            color=COLORS[group],
            opacity=0.36 if group in ("access", "lab") else 1,
        )

    for k, v in d.items():
        if k not in ("printDensity", "printLimit"):
            add("parameters.add", name=k[0].upper() + k[1:], expression=f"{v:.10g} mm")
    for key, expr in dict(
        RailTop="RailBase + RailHeight",
        DryTop="Deck - PanelInset",
        Shelf="RailTop + FrameGauge",
    ).items():
        add("parameters.add", name=key, expression=expr)
    zero = "0 * Web"

    def half_width(y):
        # Scale the nominal offsets around the seam, retaining the inset.
        # Changes in the outer lines themselves require resampling.
        return f"({(y + d['panelInset']) / d['beam']:.12f} * Beam - PanelInset)"

    # Port and starboard sections meet on the centreline. Equal x offsets
    # on either side of a barrier give flush landings for both rail ends.
    for station, title in [
        ("EndX", "Aft peak"),
        ("SternX", "Steering wall"),
        ("BowX", "Bow wall"),
    ]:
        x = d[station[0].lower() + station[1:]]
        inset = d["panelInset"]
        top = d["deck"] - inset

        def span(z):
            return edge(width, x, inset, d["web"], z)

        foot = brentq(span, -p["depth"] * 1000, top)
        zs = foot + (top - foot) * np.linspace(0, 1, 23) ** 1.6
        for side, sign in [("Port", 1), ("Starboard", -1)]:
            contour = [[zero, f"{foot:.7f} mm + {zero}"]]
            for i, z in enumerate(zs[1:], 1):
                contour.append(
                    [f"{sign} * {half_width(span(z))}", f"DryTop - {top - z:.7f} mm"]
                )
            contour.append([zero, "DryTop"])
            sheet(title + " " + side, "panel", station + " - Web/2", contour, "Web")
    # Transverse floors stop below the longitudinal webs, leaving open
    # drainage under them. Keep the centreline open to the lab between floors.
    for key in ("AftFrameX", "MidFrameX", "ForeFrameX"):
        x = d[key[0].lower() + key[1:]]
        z = np.linspace(d["railBase"] - d["frameHeight"], d["railBase"], 5)
        hw = edge(width, x, d["panelInset"], d["frameGauge"], z)
        for side, sgn in [("Port", 1), ("Starboard", -1)]:
            heights = [f"RailBase - FrameHeight * {(4 - i) / 4:g}" for i in range(5)]
            contour = (
                [[zero, heights[0]]]
                + [[f"{sgn} * {half_width(y)}", h] for y, h in zip(hw, heights)]
                + [[zero, "RailBase"]]
            )
            sheet(
                key[:-1] + " " + side,
                "floor",
                key + " - FrameGauge/2",
                contour,
                "FrameGauge",
            )
    ends = [
        "(SternX + Web/2)",
        "AftFrameX",
        "MidFrameX",
        "ForeFrameX",
        "(BowX - Web/2)",
    ]
    for side, cy in [("Port", "RailY"), ("Starboard", "-RailY")]:
        for i, (start, stop) in enumerate(zip(ends, ends[1:]), 1):
            name = f"{side} rail {i}"
            stem = [
                (cy + " - StemGauge/2", "RailBase"),
                (cy + " + StemGauge/2", "RailBase"),
                (cy + " + StemGauge/2", "RailTop - FlangeGauge"),
                (cy + " + FlangeWidth/2", "RailTop - FlangeGauge"),
                (cy + " + FlangeWidth/2", "RailTop"),
                (cy + " - FlangeWidth/2", "RailTop"),
                (cy + " - FlangeWidth/2", "RailTop - FlangeGauge"),
                (cy + " - StemGauge/2", "RailTop - FlangeGauge"),
            ]
            sheet(name, "rail", start, stem, stop + " - " + start)
            pads = [start + " + PadLength", stop + " - PadLength"]
            if i == 1:
                pads = [
                    "PumpX - PumpLength/2 + PadLength/2",
                    "PumpX + PumpLength/2 - PadLength/2",
                ]
            for j, pad in enumerate(pads):
                add(
                    "solid.box",
                    name=f"{name} pad {j + 1}",
                    operation="join",
                    targets=[name],
                    corner=[
                        pad + " - PadLength/2",
                        cy + " - FlangeWidth/2",
                        "RailTop - PadDepth",
                    ],
                    length="PadLength",
                    width="FlangeWidth",
                    height="PadDepth",
                )
                bore(
                    name,
                    f"blind {j + 1}",
                    [pad, cy, "RailTop - PilotDepth"],
                    "PilotDiameter",
                    "PilotDepth",
                )
    # Narrow bearers transfer the stock bridge loads into the steering walls.
    for side, sgn in [("Port", 1), ("Starboard", -1)]:
        box(
            "Stock bearer " + side,
            "floor",
            [
                "EndX + Web/2",
                f"{sgn} * (RailY - FlangeWidth/2) - FrameGauge/2",
                "RailBase",
            ],
            "SternX - EndX - Web",
            "FrameGauge",
            "RailHeight - FlangeGauge",
        )
    # Tube landings sit on the inside faces. No external hull cuts.
    for station, title, rad, base, level in [
        ("Mast", "Mast", "TubeRadius", "-TubeRadius", "RailTop"),
        ("-Arm", "Rudder", "StockRadius", "-StockRadius/2", "RailTop - FlangeGauge"),
    ]:
        plate = title + " bridge"
        box(
            plate,
            "support",
            [station + " - 1.6 * " + rad, "-RailY - FlangeWidth/2", level],
            "3.2 * " + rad,
            "2 * RailY + FlangeWidth",
            "FrameGauge",
        )
        bore(plate, "tube seat", [station, zero, level], "2 * " + rad, "FrameGauge")
        tube = title + " sleeve"
        add(
            "solid.cylinder",
            base=[station, zero, base],
            radius=rad,
            height="DryTop - (" + base + ")",
            **tag(tube, "support"),
        )
        bore(
            tube,
            "clear bore",
            [station, zero, base],
            "2 * (" + rad + " - TubeWall)",
            "DryTop - (" + base + ")",
        )
        for a in (-1, 1):
            for b in (-1, 1):
                bore(
                    plate,
                    f"clamp {a} {b}",
                    [
                        station + f" + {a} * " + rad,
                        f"{b} * (RailY - FlangeWidth)",
                        level,
                    ],
                    "PilotDiameter",
                    "FrameGauge",
                )
    # Removable shelf and the two reserved volumes use different bodies.
    box(
        "Pump shelf",
        "rail",
        ["PumpX - PumpLength/2", "RailY - FlangeWidth/2", "RailTop"],
        "PumpLength",
        "PumpY + PumpWidth/2 - RailY + FlangeWidth/2",
        "FrameGauge",
    )
    add(
        "solid.box",
        operation="cut",
        targets=["Pump shelf"],
        name="Open pump saddle",
        corner=[
            "PumpX - PumpLength/2 + PadLength",
            "RailY + FlangeWidth/2 + StemGauge",
            "RailTop",
        ],
        length="PumpLength - 2 * PadLength",
        width="PumpY + PumpWidth/2 - RailY - FlangeWidth/2 - 2 * StemGauge",
        height="FrameGauge",
    )
    for i in (-1, 1):
        bore(
            "Pump shelf",
            f"retainer {i}",
            [f"PumpX + {i} * (PumpLength - PadLength)/2", "RailY", "RailTop"],
            "PilotDiameter",
            "FrameGauge",
        )
    # Lay out thirds at the underside. Offset the rounded ends axially
    # as well as transversely. Sample more closely at the two fine ends.
    st = np.array(r["stationsM"]) * 1000
    a, b, _ = PchipInterpolator(st[:, 0], st[:, 1:])(d["capTop"] - d["capGauge"])
    inset = d["panelInset"] / 2
    tip = brentq(
        lambda x: width(x, d["capTop"] - d["capGauge"]) - inset - d["capGauge"] / 2,
        (a + b) / 2,
        b,
    )
    edges = np.linspace(a + inset, tip, 4)
    gap = d["jointGap"]
    half = d["capLap"] + gap / 2
    if min(np.diff(edges)) <= 2 * half or not a < edges[1] < edges[2] < b:
        raise ValueError("Invalid cap seam lands")

    def plate(name, lo, hi, strap=False):
        u = (1 - np.cos(np.linspace(0, np.pi, 5 if strap else 17))) / 2
        x = lo + u * (hi - lo)
        z = d["capTop"] - d["capGauge"] * (2 if strap else 1) - (gap if strap else 0)
        y = width(x, z) - inset
        if min(y) <= 0:
            raise ValueError("Keel closure outside loft")
        pts = [
            [f"{i:.7f} mm + {zero}", f"{j:.7f} mm + {zero}"]
            for i, j in zip(np.r_[x, x[::-1]], np.r_[-y, y[::-1]])
        ]
        offset = "CapTop - 2 * CapGauge - JointGap" if strap else "CapTop - CapGauge"
        sheet(name, "closure", offset, pts, "CapGauge", "XY")

    for i, (lo, hi) in enumerate(zip(edges, edges[1:])):
        plate(
            f"Keel lid {i + 1}",
            lo + (gap / 2 if i else 0),
            hi - (gap / 2 if i < 2 else 0),
        )
    for i, x in enumerate(edges[1:-1], 1):
        plate(f"Keel strap {i}", x - half, x + half, True)
    reserve["keelClosure"] = dict(
        seamsMm=edges[1:-1].tolist(),
        lapMm=d["capLap"],
        bondMm=gap,
        finishedTopMm=d["capTop"] + d["capFinish"],
        returnMm=d["tabRise"],
        labGapMm=d["labBottom"] - d["capTop"] - d["capFinish"],
    )
    add("material.create", name="C1 PETG", density_g_cm3=c["printDensity"] / 1000)
    add("material.assign", bodies=sum(groups.values(), []), material="C1 PETG")
    for group in groups:
        color(group)
    structure = list(ops)
    box(
        "Pump reserve only",
        "pump",
        ["PumpX - PumpLength/2", "PumpY - PumpWidth/2", "Shelf"],
        "PumpLength",
        "PumpWidth",
        "PumpHeight",
    )
    box(
        "Pump lift clearance",
        "access",
        ["PumpX - PumpLength/2", "PumpY - PumpWidth/2", "Shelf + PumpHeight"],
        "PumpLength",
        "PumpWidth",
        "Deck - Shelf - PumpHeight",
    )
    box(
        "Dry tray lift clearance",
        "lab",
        ["LabX - LabLength/2", "-LabWidth/2", "DryLabFloor"],
        "LabLength",
        "LabWidth",
        "Deck - DryLabFloor",
    )
    for group in ("pump", "access", "lab"):
        color(group)
    add("inspect.interference")
    return structure, ops, groups, reserve


def flotation(p, c, r):
    """Upper bound on displacement from intact end compartments in fresh water.

    Integrate whole transverse sections up to deck under complete immersion.
    No credit for keel, lab, contents or trapped air in the flooded main bay.
    This does not solve flooded attitude, openings or residual freeboard.
    """
    from scipy.integrate import cumulative_trapezoid
    from .science_hull import gauss

    st = np.array(r["stationsM"])
    lines = PchipInterpolator(st[:, 0], st[:, 1:])
    z, dz = gauss(st[:-1, 0], st[1:, 0], 16)
    a, b, w = lines(z).T
    x, y = plan(np.linspace(0, 5, 4001)).T
    partial = cumulative_trapezoid(y, x, initial=0)

    def before(at):
        return float(dz @ (w * (b - a) * np.interp((at - a) / (b - a), x, partial)))

    aft = before(c["endX"])
    stern = before(c["sternX"])
    bow = before(p["length"] / 2) - before(c["bowX"])
    return dict(
        afterpeakL=aft * 1000,
        steeringL=(stern - aft) * 1000,
        forepeakL=bow * 1000,
        endsIncludingSteeringL=(stern + bow) * 1000,
        uncoveredL=(r["massKg"] / p["waterDensity"] - stern - bow) * 1000,
    )


def measure(path, *args):
    """Reopen a saved native design or STEP. Fail on any missing or open body."""
    m = json.loads(
        subprocess.check_output(["solidcraft-cli", "run", "--in", str(path), *args])
    )
    if m["total"]["open_bodies_skipped"] or not all(
        b["closed"] and b["volume_mm3"] > 0 for b in m["bodies"]
    ):
        raise ValueError("C1 requires closed positive-volume bodies")
    return m


def build(p, c, r, out):
    """Build the print and fit timelines. Check sketches, clashes, body bounds,
    step exchange, native parameter dependency and the incomplete mass account.
    """
    structure, ops, groups, reserve = commands(p, c, r)
    results = {}
    for stem, commands_list in [("C1", structure), ("C1-fit", ops)]:
        path = out / (stem + ".json")
        path.write_text(json.dumps(dict(commands=commands_list), indent=2))
        export = (
            ["--out", str(out / "C1.step")]
            if stem == "C1"
            else ["--out", str(out / "C1-fit.obj")]
        )
        result = subprocess.run(
            [
                "solidcraft-cli",
                "run",
                str(path),
                "--results",
                "--save",
                str(out / (stem + ".sc")),
                *export,
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise RuntimeError(result.stderr[:600] + result.stdout[-680:])
        report = json.loads(result.stdout)
        solves = [x for x in report if "planar_dof" in x]
        if len(solves) != 25 or any(
            x["dof"] or x["profiles"] != 1 or x["status"] != "solved" for x in solves
        ):
            raise ValueError("Unresolved C1 sketch")
        results[stem] = dict(
            sketches=len(solves), dof=0, exportNotes=result.stderr.strip()
        )
    collision = report[-1]
    if (
        collision["count"]
        or collision["unchecked"]
        or collision["pairs_not_checked"]
        or collision["budget_exceeded"]
    ):
        raise ValueError(f"Unresolved interference: {str(collision)[:450]}")
    native = measure(out / "C1.sc")
    step = measure(out / "C1.step")
    expected = set(
        sum([groups[g] for g in ("panel", "floor", "rail", "support", "closure")], [])
    )
    if (
        set(b["name"] for b in native["bodies"]) != expected
        or step["body_count"] != len(expected)
        or collision["checked"] != len(expected) + 3
    ):
        raise ValueError("Printed or reserved body inventory changed")
    volumes = lambda m: sorted(b["volume_mm3"] for b in m["bodies"])
    if not np.allclose(volumes(native), volumes(step), rtol=1e-5):
        raise ValueError("STEP volume mismatch")
    # Change only panel gauge and verify the web mass actually follows it.
    probe = measure(out / "C1.sc", "--param", f"Web={c['web'] * 1100:.9g}mm")

    def panel_volume(m):
        return sum(b["volume_mm3"] for b in m["bodies"] if b["name"] in groups["panel"])

    if not np.isclose(panel_volume(probe) / panel_volume(native), 1.1):
        raise ValueError("Broken parametric bulkhead thickness")
    # Check the study geometry against its own mass book. Keep shortfalls
    # visible when a variant outgrows an allowance. Never sum keep-outs.
    ledger = dict(printedKg=0.0, mastDriveKg=0.0, steeringKg=0.0)
    parts = []
    for b in native["bodies"]:
        name = b["name"]
        account = "printedKg"
        if name in groups["support"]:
            account = "mastDriveKg" if name.startswith("Mast") else "steeringKg"
        extent = np.subtract(b["bbox"]["max"], b["bbox"]["min"])
        if max(extent) > 1000 * c["printLimit"] + 1e-5:
            raise ValueError(f"{name} exceeds build volume")
        kg = b["volume_mm3"] * c["printDensity"] * 1e-9
        if not np.isclose(b["mass_g"] / 1000, kg):
            raise ValueError(f"{name} incorrect material")
        ledger[account] += kg
        parts.append(
            dict(
                name=name,
                extentMm=extent.tolist(),
                massKg=kg,
                centerMm=b["center_of_mass"],
                account=account,
            )
        )
    # Sample the actual CAD tessellation, including service volumes. Keep the
    # OBJ as a view only. Kernel and exchange checks above use the exact B-rep.
    xyz = np.array(
        [
            list(map(float, line.split()[1:4]))
            for line in (out / "C1-fit.obj").read_text().splitlines()
            if line.startswith("v ")
        ]
    )
    residual = sections(r)(
        xyz[:, 0],
        np.clip(xyz[:, 2], -1000 * (p["depth"] + p["span"]), 1000 * p["deck"] - 1e-6),
    ) - abs(xyz[:, 1])
    if (
        not np.isfinite(residual).all()
        or min(residual) < 0
        or max(xyz[:, 2]) > 1000 * p["deck"] + 1e-6
    ):
        raise ValueError("CAD sample outside H1")
    balance = {k: p[k] - v for k, v in ledger.items()}
    audit = dict(
        configuration="SC-01 H1 / C1",
        version=subprocess.check_output(
            ["solidcraft-cli", "--version"], text=True
        ).strip(),
        geometry=results,
        inventory=groups,
        parts=parts,
        modeledKg=sum(ledger.values()),
        usedKg=ledger,
        unmodeledAllowanceKg=balance,
        space=reserve,
        checkedBodies=collision["checked"],
        collisions=collision["count"],
        minTransverseResidualMm=min(residual),
        stepBodies=step["body_count"],
        floodScreen=flotation(p, c, r),
    )
    (out / "chassis.json").write_text(json.dumps(audit, indent=2, allow_nan=False))
    return audit
