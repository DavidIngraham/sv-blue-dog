"""SC-01 rotating radio spine, laid out at the N1 feed plane in millimetres.

The same component locates in both wing lengths. Rig-specific tails continue
the continuous C51000 arms and jacket below this model's drawing boundary.
The N1 critical outlines and references are read from the owner PCB. The new
cellular and LoRa carrier footprints are integration reserves pending artwork.
"""

from math import pi

from sysml_python import execution_session

from . import integrated as sim, production as prod

SPINE = (105.0, 15.8)
LOWER = -220.0
ARM_END = 305.0
BRONZE = "C51000 spring bronze"
CABLE = "Jacketed data cable effective"
POLYMER = "M1-L PETG"


def arc(a, name, start, center, axis, diameter, sign):
    """Form a 90-degree circular conductor, beginning on a plane normal to Z."""
    x, y, z = start
    a.add("sketch.create", name=name + " section", plane="XY", offset=z)
    a.add(
        "sketch.circle.center",
        center=[f"{x:.9f}+0*Wire", f"{y:.9f}+0*Wire"],
        diameter=diameter,
    )
    a.add("sketch.solve")
    a.add("sketch.finish")
    a.add(
        "solid.revolve",
        name=name,
        body_name=name,
        axis={"origin": list(center), "dir": list(axis)},
        operation="new",
        angle=f"{90 * sign} deg",
    )


@execution_session()
def settings():
    """Return drawing coordinates from the authoritative rotating-mast allocation."""
    m = sim.science.science_model()
    path = prod.B
    result = {
        key: float(m.eval(path + key)) * 1000
        for key in "n1XM n1YM lteXM lteYM lteZM loraXM loraYM loraZM armDiameterM armCutM armRadiusM".split()
    }
    result.update(
        bronze=float(m.eval(path + "bronzeKgM3")) * 0.001,
        plastic=float(m.eval(path + "substrateKgM3")) * 0.001,
    )
    if prod.ROOT / m.eval(path + "n1Board") != prod.AIS:
        raise ValueError("Check occupant board source")
    return result


def feeds(r):
    """Return x, y, direction, solder tail and remaining wire length after the common cut."""
    L, W, T, parts = prod.footprint_map(prod.AIS)
    dx, dz = parts["J1"]["at"]
    R = r["armRadiusM"]
    for side, tail, label in [(1, 3.8, "Upper"), (-1, 4.8, "Lower")]:
        x = round(r["n1XM"] + dx + 2.54 * side, 6)
        start = r["n1YM"] + 0.7 if side > 0 else r["n1YM"] - T - 0.7
        y = round(start - side * (tail + R), 6)
        length = r["armCutM"] - tail - pi * R / 2 - (ARM_END - R)
        yield label, x, y, side, start, tail, length


def cavities(r):
    """Return relieved boxes (minima and maxima). Rail lands touch their rear face."""
    x, y = r["n1XM"], r["n1YM"]
    yield "N1", (x, 11.8, -41, x + 24, y + 1.2, 2)
    for tag, x, y, z, L, W, sy in carriers(r):
        yield tag, (x, sy, z, x + L, y + 1.2, z + W)
        yield tag + " link", (x - 4, sy, z + 9, x, 18, z + 17)
    for name, x, z, w, h, t in antennas():
        yield name, (x, 7.4, z, x + w, 8 + t + 0.8, z + h)


def carriers(r):
    """Return daughter-board dimensions and component-side bounding y in mm."""
    yield "LTE", r["lteXM"], r["lteYM"], r["lteZM"], 65.0, 32.0, 6.4
    yield "LoRa", r["loraXM"], r["loraYM"], r["loraZM"], 32.0, 32.0, 5.1


def antennas():
    """Oriented flex antenna footprints and supplier laminate thickness."""
    yield "FXP14", 143.0, -52.0, 70.0, 20.0, 0.2
    yield "FXP290", 148.0, 221.0, 45.0, 75.0, 0.1


def radio(r=None):
    """Return one editable, uncommitted Production Part for both span choices."""
    r = r or settings()
    a = prod.Part("Radio")
    a.add("parameters.add", name="Wire", expression=f"{r['armDiameterM']} mm")
    L, W, T, parts = prod.footprint_map(prod.AIS)
    dz = parts["J1"]["at"][1]
    if (L, W, T, dz) != (24, 40, 1.6, 38):
        raise ValueError("Review physical N1 footprint")
    prod.board(a, prod.AIS, (r["n1XM"], -dz, -r["n1YM"]))
    names = [o["params"]["body_name"] for o in a.commands if "body_name" in o["params"]]
    a.add(
        "solid.move",
        name="N1 feed vertical",
        bodies=names,
        axis=[1, 0, 0],
        angle="90 deg",
    )
    polymer = []
    headers = []
    wires = []
    arms = []

    def block(group, name, lower, size):
        a.box(name, lower, size)
        group.append(name)

    block(polymer, "N1 seat", (r["n1XM"], r["n1YM"], -38), (24, 1.2, 34.5))
    x0 = r["n1XM"] + parts["J2"]["at"][0]
    block(headers, "N1 GH plug", (x0 - 3.35, 12.5, -41), (6.7, 3.7, 3.77))
    R = r["armRadiusM"]
    for tag, x, y, sign, tip, tail, _ in feeds(r):
        pin = tag + " J1 solder"
        turn = tag + " J1 bend"
        leg = tag + " J1 arm"
        a.cyl(pin, x, min(tip, tip - sign * tail), 0, "Wire", tail, axis="Y")
        arc(
            a,
            turn,
            (x, y, sign * R),
            (x, y + sign * R, sign * R),
            (1, 0, 0),
            "Wire",
            -sign,
        )
        a.cyl(leg, x, y, min(sign * ARM_END, sign * R), "Wire", ARM_END - R)
        arms.extend([pin, turn, leg])
    # Tangent entry into the side-facing four-way GH harness. Route in
    # the plane of the offset mast jacket to avoid drilling the pultrusion.
    a.cyl("N1 lead", x0, 14.5, -60, 2.5, 19)
    arc(
        a, "GH service bend", (x0, 14.5, -60), (x0 + 10, 14.5, -60), (0, -1, 0), 2.5, -1
    )
    a.cyl("N1 data", x0 + 10, 14.5, -70, 2.5, 101.5 - x0 - 10, axis="X")
    wires.extend(["N1 lead", "GH service bend", "N1 data"])
    for tag, x, y, z, L, W, sy in carriers(r):
        a.box(tag + " carrier", (x, y - 1.6, z), (L, 1.6, W))
        a.stock("Trial carrier FR4", 2.15, "#135a45", tag + " carrier")
        block(polymer, tag + " seat", (x, y, z), (L, 1.2, W))
        block(headers, tag + " bus header", (x - 4, sy, z + 9), (4, 18 - sy, 8))
        if tag == "LTE":
            component = "SARA-R510S-01B"
            a.box(component, (x + 15, y - 4, z + 3), (16, 2.4, 26))
            a.stock("SARA module effective", 2.7, "#bac8cb", component, metal=0.52)
            block(headers, "LTE feed", (177, 6.7, z + 30), (4, 3.7, 2))
        else:
            component = "RAK3172-T US915"
            a.box(component, (x + 5, y - 4.8, z + 5), (15, 3.2, 15))
            a.stock("LoRa module effective", 2.3, "#acb9c7", component, metal=0.53)
            block(headers, "LoRa feed", (177, 6.6, z + 26), (4, 1.8, 6))
            a.cyl("Factory pigtail socket", 179, 8, z + 26, 1.3, 6.2, "LoRa feed")
            a.cyl("Board feed relief", 179, 8, z + 26, 1.3, 6.2, "LoRa carrier")
        a.cyl(tag + " data", 108.5, 15.8, z + 13, 2.5, x - 4 - 108.5, axis="X")
        wires.append(tag + " data")
    for tag, x, z, w, h, t in antennas():
        block(polymer, tag + " support", (x, 8 + t, z), (w, 0.8, h))
        a.box(tag + " flex", (x, 8, z), (w, t, h))
        a.stock("Copper flex effective", 2.4, "#c47c2d", tag + " flex", metal=0.65)
        coax = tag + " microcoax"
        a.cyl(coax, 179, 8, z - 100, 1.13, 100)
        a.stock("Microcoax effective", 2.2, "#262c33", coax)
    a.cyl("Mast jacket", *SPINE, LOWER, 5, 360)
    wires.append("Mast jacket")
    for tag, z in [("LTE", r["lteZM"] + 13), ("LoRa", r["loraZM"] + 13), ("GH", -70)]:
        collar = tag + " branch overmold"
        block(headers, collar, (101.5, 13, z - 3), (7, 5.6, 6))
        a.cyl(tag + " through data", *SPINE, z - 3.1, 5, 6.2, collar)
    a.stock(BRONZE, r["bronze"], "#bd7630", arms, metal=0.8)
    a.stock(POLYMER, r["plastic"], "#96bcc4", polymer)
    a.stock("PBT connections", 1.25, "#eee5cf", headers)
    a.stock(CABLE, 1.46, "#345366", wires)
    return a
