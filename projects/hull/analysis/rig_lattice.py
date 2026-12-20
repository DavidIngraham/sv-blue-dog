"""Dimensional reconstruction of the M1-L crossed-sheet construction.

Coordinates are millimetres. Every cutout is centered on the N1 feed plane in
local z. Each span has a specific tip winding. Root and crown close the cells.
"""

from math import pi

from . import production as prod, rig_radio as rr

FOLD_Z = 330.0
FOLD_R = 18.0
SKIN = "E glass laminate"
EPOXY = "Cured epoxy"
GLASS = "Cross ply GFRP"


def pockets(r, span):
    """Yield min/max xyz clearances at feed datum. Seat rear faces contact the sheets."""
    g = r["boardGapM"]
    w = r["wireGapM"]
    for tag, (x, y, z, u, v, t) in rr.cavities(r):
        yield (
            tag + " seat clearance",
            (
                x - g,
                y - g,
                z - g,
                u + g,
                v + (g if tag.endswith("link") else 0.0),
                t + g,
            ),
        )
    yield "Aerial terminals", (-1.45, 7.75, -7.12, 5.94, 27.65, 7.12)
    yield "N1 lead", (11.65, 12.65, -72, 25.4, 16.35, -40.9)
    yield "N1 bus", (22, 12.65, -71.85, 102, 16.35, -68.15)
    for tag, x, y, z, L, W, sy in rr.carriers(r):
        yield tag + " bus", (107.5, 13.95, z + 11.15, x - 3, 17.65, z + 14.85)
    for name, z in [("LTE", r["lteZM"] + 13), ("LoRa", r["loraZM"] + 13), ("N1", -70)]:
        yield (
            name + " overmold",
            (101.5 - w, 13 - w, z - 3 - w, 108.5 + w, 18.6 + w, z + 3 + w),
        )
    for tag, z in [("LoRa", 120), ("LTE", -153)]:
        R = 0.565 + w
        yield tag + " feed line", (179 - R, 8 - R, z, 179 + R, 8 + R, z + 102)
    for tag, x, y, s, *_ in rr.feeds(r):
        R = 0.5 * r["armDiameterM"] + w
        extent = FOLD_Z + FOLD_R + R if span < 800 else 462.0
        yield (
            tag + " conductor",
            (x - R, y - R, min(s * extent, 0.0), x + R, y + R, max(s * extent, 0.0)),
        )
        if span < 800:
            lo, hi = sorted([s * 240.0, s * extent])
            yield (
                tag + " folded return",
                (x - R, y - R, lo, x + FOLD_R * 2 + R, y + R, hi),
            )


def tip_runs(r, span):
    """Partition the exact developed C51000 material length without double-counting the feed."""
    for label, x, y, s, tip, tail, remaining in rr.feeds(r):
        if span < 800:
            upright = FOLD_Z - rr.ARM_END
            reverse = remaining - upright - pi * FOLD_R
            if reverse < 5:
                raise ValueError("No straight return margin")
            yield label, x, y, s, upright, reverse
        else:
            yield label, x, y, s, remaining, 0.0


def build(data, span, card):
    """Create one complete installed-height drawing using only native features."""
    d = data["dims"]
    r = data["radioLayout"]
    a = prod.Part(f"Rig{round(span)}")
    for k, v in (d | dict(Span=span)).items():
        a.add("parameters.add", name=k, expression=f"{v:.12g} mm")
    for k, v in {
        "FoilRoot": "DeckZ+RootGap",
        "FoilLength": "Span-RootGap",
        "TubeLength": "DeckZ+Span-Overlap",
        "FoilBore": "TubeOD+2*Bond",
        "SeatOD": "FoilBore+2*Sleeve",
        "FeedZ": "FoilRoot+FoilLength/2",
    }.items():
        a.add("parameters.add", name=k, expression=v)
    points = data["outline"]
    from .rig import profiles

    inside = profiles(points, d["Skin"])[1]
    hollow = profiles(points, d["Skin"] + d["Wall"])[1]

    def outline(template, amount, setting):
        coords = []
        for x, y in template:
            u, v = min(points, key=lambda p: (p[0] - x) ** 2 + (p[1] - y) ** 2)
            coords.append(
                [
                    f"MastX+Chord*({u / d['Chord']:.14g})+({setting})*({(x - u) / amount:.13g})",
                    f"Chord*({v / d['Chord']:.14g})+({setting})*({(y - v) / amount:.13g})",
                ]
            )
        a.add("sketch.line", closed=True, points=coords)

    def shell():
        outline(inside.exterior.coords[:-1], d["Skin"], "Skin")

    def cavity():
        outline(hollow.exterior.coords[:-1], d["Skin"] + d["Wall"], "Skin+Wall")

    def section(name, z):
        a.add("sketch.create", name=name + " profile", plane="XY", offset=z)

    def circle(diameter, x="MastX", y="0*MastX"):
        a.add("sketch.circle.center", center=[x, y], diameter=diameter)

    def solid(name, distance):
        a.add("sketch.solve")
        a.add("sketch.finish")
        a.add(
            "solid.extrude",
            distance=distance,
            name=name,
            body_name=name,
            operation="new",
        )

    def mid(z):
        return f"FeedZ+({z:.10g} mm)"

    xbody = "M1-L crossed sheets"
    section(xbody, "FoilRoot+Wall")
    cavity()
    circle("SeatOD")
    solid(xbody, "FoilLength-2*Wall")
    # A box relief for the jacket is printable; the cap carries a close round
    # opening. This keeps the entire RF harness outside the uncut spar.
    a.box(
        "Offset bus slot",
        (101.9, 12.7, "FoilRoot"),
        (6.2, 6.2, "FeedZ+141 mm-FoilRoot"),
        xbody,
    )
    for name, (x, y, z, u, v, t) in pockets(r, span):
        a.box(name, (x, y, mid(z)), (u - x, v - y, t - z), xbody)
    a.add("sketch.create", name="M1-L X openings", plane="XZ", offset=-32)
    lower = -0.5 * d["Chord"] + d["MastX"] + 7
    length = span - d["RootGap"]
    # A closed diamond leaves one full extrusion width in either family.
    # Never round the crossing intersection into a lattice of open triangles.
    for j in range(int(length / (0.5 * d["Rise"])) + 2):
        for i in range(-1, 9):
            step = i + 0.5 + 0.5 * (j % 2)
            x = lower + d["Pitch"] * step
            if -85 < x < 296:
                X = f"MastX-Chord/2+7 mm+Pitch*({step})"
                Y = f"-FoilRoot-Rise*({0.5 * j})"
                dx = "(Pitch-Web)/2"
                dy = "Rise*(1-Web/Pitch)/2"
                a.add(
                    "sketch.line",
                    closed=True,
                    points=[
                        [X + "-" + dx, Y],
                        [X, Y + "+" + dy],
                        [X + "+" + dx, Y],
                        [X, Y + "-" + dy],
                    ],
                )
    a.add("sketch.solve")
    a.add("sketch.finish")
    a.add(
        "solid.extrude",
        distance=90,
        participants=[xbody],
        operation="cut",
        name="Open M1-L cells",
    )
    section("Printed shell", "FoilRoot")
    shell()
    cavity()
    solid("Printed shell", "FoilLength")
    section("Wing wrap", "FoilRoot")
    outline(points, 1, "Skin")
    shell()
    solid("Wing wrap", "FoilLength")
    for name, z, od, bore, length in [
        ("Mast seat", "FoilRoot", "SeatOD", "FoilBore", "FoilLength"),
        ("Wing bond", "FoilRoot", "FoilBore", "TubeOD", "FoilLength"),
        ("Spar", "0*MastX", "TubeOD", "TubeID", "TubeLength"),
    ]:
        section(name, z)
        circle(od)
        circle(bore)
        solid(name, length)
    for name, z in [
        ("Root cap", "FoilRoot"),
        ("Crown cap", "FoilRoot+FoilLength-Wall"),
    ]:
        section(name, z)
        cavity()
        circle("SeatOD")
        if name == "Root cap":
            circle("6.4 mm+0*Wire", "MastX", "15.8 mm+0*MastX")
        solid(name, "Wall")
    a.cyl("RF bus extension", *rr.SPINE, 130.0, 5, "FeedZ-350 mm")
    a.cyl("W1G downlead", 105, 0, 0, 4, "TubeLength")
    arms = []
    for tag, x, y, s, run, reverse in tip_runs(r, span):
        first = s * rr.ARM_END
        last = first + s * run
        leg = tag + " continuation"
        a.cyl(leg, x, y, mid(min(first, last)), "Wire", run)
        arms.append(leg)
        if reverse:
            crown = tag + " hairpin"
            tip = tag + " return"
            # A 180-degree return bend with 18 mm centre radius fits the
            # approved physical cut. Its RF impedance must be remeasured.
            a.add(
                "sketch.create", name=crown + " section", plane="XY", offset=mid(last)
            )
            circle("Wire", f"{x:.9g} mm+0*Wire", f"{y:.9g} mm+0*Wire")
            a.add("sketch.solve")
            a.add("sketch.finish")
            a.add(
                "solid.revolve",
                name=crown,
                body_name=crown,
                axis={"origin": [x + FOLD_R, y, mid(last)], "dir": [0, 1, 0]},
                angle=f"{180 * s} deg",
                operation="new",
            )
            a.cyl(
                tip,
                x + 2 * FOLD_R,
                y,
                mid(min(last, last - s * reverse)),
                "Wire",
                reverse,
            )
            arms.extend([crown, tip])
    groups = {
        rr.POLYMER: [
            xbody,
            xbody + " (1)",
            "Printed shell",
            "Mast seat",
            "Root cap",
            "Crown cap",
        ],
        GLASS: ["Spar"],
        SKIN: ["Wing wrap"],
        EPOXY: ["Wing bond"],
        rr.CABLE: ["RF bus extension", "W1G downlead"],
        rr.BRONZE: arms,
    }
    for name, bodies in groups.items():
        rho, color, metal, rough = card[name]
        a.stock(name, rho / 1000.0, color, bodies, metal=metal, rough=rough)
    a.add("inspect.interference", budget_s=160)
    return a.commands
