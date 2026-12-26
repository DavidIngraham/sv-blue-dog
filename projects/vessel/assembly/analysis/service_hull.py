"""Make the load paths, sealed cells and removable SC-01 deck in hull millimetres.

The pressure partitions and local ring frames intersect the same native
inner loft as Skin.sc. This avoids relying on the C1 rail study for a seal
line or manufacturing an approximate profile from a render mesh.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import json
from math import ceil

from . import production as cad

GLASS = "G10 machined stock"
STAINLESS = "A4 stainless hardware"
SEAL = "Closed cell silicone"
RESIN = "Epoxy bedding"
COLOUR = "#367589"


def sheet(a, names, p):
    """Assign laminate stock based on the installed bill of materials."""
    a.stock(GLASS, p["frame"]["glassDensity"] / 1000, COLOUR, names)


def metal(a, names):
    """Use solid screw envelopes for a conservative mass without modeled threads."""
    a.stock(STAINLESS, 8.0, "#b6c5cd", names, metal=0.8)


def fitted(a, inside, p, n, x, y, z, length, width, height, *, bore=None):
    """Trim a native panel to a copy of the interior hull loft."""
    serial = 1000 + len(a.commands) * 10
    last = cad._inner(
        a,
        deepcopy(inside),
        3,
        11,
        serial,
        p["pressureSkinM"] * 1000,
        p["deckGaugeM"] * 1000,
    )
    for cmd in a.commands[-9:-1]:
        f = cmd["params"]["feature"]
        f["name"] = n + " shell profile " + str(last - f["id"])
    f = a.commands[-1]["params"]["feature"]
    f.update(name=n, operation="new_body", body_names=[n], requested_body_names=[n])
    f.pop("participants")
    if bore is None:
        a.box(n + " trim", (x, y, z), (length, width, height), n, "intersect")
    else:
        a.cyl(n + " saddle", x, y, z, width, height, n, "intersect")
        a.cyl(n + " gland clearance", x, y, z - 1, bore, height + 2, n)
    sheet(a, n, p)


def adapters(a, p, mast):
    """Transfer upper bearing thrust through paired box flanges into transverse webs.

    Bottom attachment screws are driven from above through the unobstructed
    corner pockets in the cartridge. Captive tapped plates stay in the boat.
    """
    d = p["frame"]
    m = "wing" if mast else "helm"
    tag = "Mast" if mast else "Helm"
    x0, x1, y, z = [1000 * d[m + k] for k in ["MinX", "MaxX", "HalfY", "FootZ"]]
    g, t = 1000 * d["plateClearanceM"], 1000 * d["plateM"]
    aft, fore = x0 - g, x1 + g
    length = fore - aft
    height = 104 if mast else 100
    flange = 23 if mast else 14
    post = 1000 * d["backingM"]
    for s, side in [(-1, "starboard"), (1, "port")]:
        label = tag + " " + side
        wall = label + " shear cheek"
        low = y + g
        a.box(
            wall,
            (aft, low if s > 0 else -low - t, z - post),
            (length, t, height - z + post),
        )
        # Both mast bearings react. A single upper pair would leave only a
        # 3 mm web at the lower journal. Keep the middle open for drainage.
        for i, h in enumerate([-11, 18, 74, 100] if mast else [-6, 18, 68, 96]):
            a.box(
                label + " cap " + str(i),
                (aft, low + t if s > 0 else -low - t - flange, h),
                (length, flange, t),
                wall,
                "join",
            )
        a.box(
            label + " inspection and weep",
            (aft + 23, -low - t - 1 if s < 0 else low - 1, 25),
            (length - 46, t + 2, 38),
            wall,
        )
        if mast:
            for i, (start, stop) in enumerate([(-8, 18), (77, 100)]):
                a.box(
                    label + " box return " + str(i),
                    (aft, low + flange if s > 0 else -low - flange - t, start),
                    (length, t, stop - start),
                    wall,
                    "join",
                )
            a.box(
                label + " limber",
                (aft + 23, -low - t - 1 if s < 0 else low - 1, z - post - 1),
                (length - 46, t + 2, 35),
                wall,
            )
        sheet(a, wall, p)
        for x, end in [(x0 + 6, "aft"), (x1 - 6, "fore")]:
            title = label + " " + end
            shoe = title + " shoe"
            foot = x - 6 - g if end == "aft" else x - 9
            yc = s * (y - 6)
            a.box(
                shoe, (foot, low - 15 if s > 0 else -low, z - post), (15 + g, 15, post)
            )
            a.cyl(
                shoe + " bolt seat",
                x,
                yc,
                z - post - 0.5,
                1000 * d["mountBoreM"],
                post + 1,
                shoe,
            )
            sheet(a, shoe, p)
            backing = title + " captive nut plate"
            bolt = title + " M4 retention"
            a.box(backing, (x - 5, yc - 5, z - post - 5), (10, 10, 5))
            a.cyl(backing + " tapped", x, yc, z - post - 6, 4, 7, backing)
            a.cyl(bolt, x, yc, z - 9, 4, 14)
            a.cyl(bolt + " cap", x, yc, z + 5, 7, 4, bolt, "join")
            metal(a, [bolt, backing])


def crossheads(a, p, aft):
    """Close the thrust path across both webs, including a protected wire notch.

    Keep the uncut section behind the wire run. Its short centre span sees
    no direct case pressure. The broadside and longitudinal bearing loads
    land on the paired shoulders of the ring, outside the service slot.
    """
    d = p["frame"]
    t = 1000 * d["plateM"]
    c = 1000 * d["plateClearanceM"]
    x = 1000 * d["wingMinX"] - c - t - 23 if aft else 1000 * d["wingMaxX"] + c + t
    for i, (z, h) in enumerate([(-11, 32), (74, 29)]):
        title = "Mast " + ("aft" if aft else "fore") + " crosshead " + str(i)
        a.box(title, (x, -70, z), (23, 140, h))
        a.box(
            title + " drain",
            (x + t if aft else x - 1, -71, z + t),
            (24 - t, 142, h - 2 * t),
            title,
        )
        if not aft and i:
            a.box(title + " lead path", (x - 1, -22, 77), (14, 44, 34), title)
        sheet(a, title, p)


FACE_MM = 2.0
BED_MM = 0.20
FACE_LEVELS = ((-11, -1), (21, 1), (74, -1), (103, 1))


def facing(a, p):
    """Install unspliced G10 transfer rings at the four box faces.

    The slots enter the two transverse half-webs at the centre joint, so
    the installer can slide them in before bonding them into the shell.
    Keep an extra 0.10 mm on the non-bearing side of the slot. All bearing
    faces have a modelled 0.20 mm bond, including the cap ends. The clear
    centre window and the forward lead recess remain open to the deck.
    """
    f = p["frame"]
    gap = 1000 * f["plateClearanceM"]
    wall = 1000 * f["plateM"]
    left = 1000 * f["wingMinX"] - gap
    right = 1000 * f["wingMaxX"] + gap
    radius = wall + 23
    outer = 70
    half = 1000 * f["wingHalfY"] + gap + wall + 0.10
    for z, sign in FACE_LEVELS:
        for key, thick, offset in [("facing", FACE_MM, BED_MM), ("film", BED_MM, 0.0)]:
            top = z + sign * offset
            floor = top if sign > 0 else top - thick
            n = f"Mast {key} {z}"
            a.box(
                n,
                (left - radius, -outer, floor),
                (right - left + 2 * radius, 2 * outer, thick),
            )
            a.box(
                n + " case",
                (left - 0.1, -half, floor - 0.5),
                (right - left + 0.2, 2 * half, thick + 1),
                n,
            )
            if z == 103:
                a.box(
                    n + " breakout",
                    (right - 1, -22.1, floor - 0.5),
                    (wall + 14.1, 44.2, thick + 1),
                    n,
                )
            if key == "facing":
                sheet(a, n, p)
            else:
                a.stock("Structural adhesive trial", 1.18, "#c59f5b", n)


def trunk(a, p):
    """Seal the central dry lab independently of the wet optical tail and keel."""
    c = p["C1"]
    z = c["dryLabFloor"] * 1000
    n = "Lab dry trunk"
    a.box(n, (-136.5, -36.0, z - 2), (163, 72, 118.75 - z + 2))
    a.box("Lab withdrawal", (-134.5, -34, z), (159, 68, 122 - z), n)
    a.stock("Lab PETG shell", c["printDensity"] / 1000, "#168481", n)
    # External blind reinforcement tabs bear on the adjacent floor ties.
    for label, x in [("Aft", -154), ("Fore", 26.5)]:
        tab = label + " root return"
        a.box(tab, (x, -30, -70), (17.5, 60, 3))
        a.box(tab + " flange", (x, -30, -67), (17.5, 3, 40), tab, "join")
        a.box(tab + " return", (x, 27, -67), (17.5, 3, 40), tab, "join")
        sheet(a, tab, p)


def backbone(p):
    """Make three sealed bulkheads and two removable drive wells over K1."""
    base = cad.FRAME.with_name("K1-frame.sc")
    a = cad.Part("Backbone", base)
    names = {b["name"] for b in cad.measure(base)["bodies"]}
    pins = {n for n in names if n.endswith(" lock")}
    for label, x in [("Aft", -155), ("Fore", 45)]:
        a.box(
            label + " floor land",
            (x - 2, -32, -106),
            (4, 64, 2.5),
            "root" + label + " floor tie",
        )
    a.stock("Steel ballast study", 7.8, "#555b60", "Dense insert", metal=0.75)
    metal(a, pins)
    a.stock(
        "TriLux wet head effective",
        190 / (0.001 * cad.pi * 13.25**2 * 140),
        "#284453",
        "Optical probe",
    )
    a.stock("ASA aft fairing effective", 0.32, "#27a0af", "Lab cover")
    a.stock(
        "K1 reinforced socket stock",
        1.7,
        "#406775",
        sorted(names - pins - {"Dense insert", "Optical probe", "Lab cover"}),
    )
    f = p["frame"]
    wall = 1000 * f["bulkheadM"]
    t = 1000 * f["plateM"]
    gap = 1000 * f["plateClearanceM"]
    source = cad.history(cad.K1)
    for label, key in [
        ("Afterpeak", "endX"),
        ("Steering", "sternX"),
        ("Forepeak", "bowX"),
    ]:
        x = 1000 * p["C1"][key]
        for sign, side in [(-1, "starboard"), (1, "port")]:
            boundary = label + " seal " + side
            fitted(
                a,
                source,
                p,
                boundary,
                x - wall / 2,
                -200 if sign < 0 else 0,
                -106,
                wall,
                200,
                232,
            )
            if key != "endX":
                # No opens to the afterpeak. The two side channels use
                # individually potted conductors across both other boundaries.
                a.cyl(
                    boundary + " feedthrough",
                    x - 3,
                    sign * 60,
                    112.8,
                    8,
                    6,
                    boundary,
                    axis="X",
                )
                plug = label + " " + side + " potted feed"
                a.cyl(plug, x - 6, sign * 60, 112.8, 8, 12, axis="X")
                a.stock(RESIN, 1.23, "#db892f", plug)
        strap = label + " joint doubler"
        a.box(strap, (x + wall / 2, -8, 12), (1.5, 16, 105))
        sheet(a, strap, p)
    for is_mast in (True, False):
        tag = "Mast" if is_mast else "Helm"
        k = "wing" if is_mast else "helm"
        for aft in [True, False]:
            x = 1000 * f[k + ("MinX" if aft else "MaxX")] + (-gap - t if aft else gap)
            for s, side in [(-1, "starboard"), (1, "port")]:
                n = tag + (" aft " if aft else " fore ") + side + " ring"
                fitted(a, source, p, n, x, -200 if s < 0 else 0, -106, t, 200, 217)
                if is_mast and aft:
                    a.box(
                        n + " battery opening",
                        (x - 1, 72 if s > 0 else -134, 5),
                        (t + 2, 62, 112),
                        n,
                    )
                a.box(
                    n + " inspection",
                    (x - 1, 9 if s > 0 else -39, 27 if is_mast else 15),
                    (t + 2, 30, 40),
                    n,
                )
                if not aft:
                    reach = 22 if is_mast else 16
                    a.box(
                        n + " harness withdrawal",
                        (x - 1, -reach if s < 0 else 0, 77 if is_mast else 60),
                        (t + 2, reach, 56),
                        n,
                    )
                a.cyl(
                    n + " limber",
                    x - 1,
                    16 * s,
                    -62 if is_mast else 0,
                    18,
                    t + 2,
                    n,
                    axis="X",
                )
                if is_mast:
                    for height, direction in FACE_LEVELS:
                        opening = FACE_MM + BED_MM + 0.10
                        base = height if direction > 0 else height - opening
                        a.box(
                            n + " facing slot " + str(height),
                            (x - 1, -70.15 if s < 0 else 0, base),
                            (t + 2, 70.15, opening),
                            n,
                        )
                    a.cyl(n + " low relief", x - 1, 93 * s, -16, 39, t + 2, n, axis="X")
                    if not aft:
                        a.cyl(
                            n + " outer relief",
                            x - 1,
                            109 * s,
                            60,
                            54,
                            t + 2,
                            n,
                            axis="X",
                        )
                elif not aft:
                    a.cyl(
                        n + " outer relief", x - 1, 94 * s, 67, 42, t + 2, n, axis="X"
                    )
            if is_mast:
                crossheads(a, p, aft)
        adapters(a, p, is_mast)
    facing(a, p)
    # A separate load collector ties the mast's aft ring to the keel root web.
    link = "Mast keel foot"
    a.box(link, (46, -30, -85), (1000 * f["wingMinX"] - gap - t - 46, 60, 60))
    a.box(link + " core", (45, -27, -82), (14, 54, 54), link)
    sheet(a, link, p)
    fitted(a, source, p, "Gland to skin doubler", -520, 0, -45, 52, 52, 32, bore=32)
    trunk(a, p)
    return a.save(interference=True)


@dataclass(frozen=True)
class Hatch:
    """Clear rectangular withdrawal opening, below a wider recessed cover."""

    label: str
    left: float
    right: float
    bottom: float
    top: float
    land: float = 10

    def bounds(self, extra=0.0):
        """Return XY minimum and maximum including an optional rim."""
        return (
            self.left - extra,
            self.right + extra,
            self.bottom - extra,
            self.top + extra,
        )

    def rect(self, a, name, grow, z, h, body=None):
        """Cut or create a block offset about the opening."""
        left, right, bottom, top = self.bounds(grow)
        a.box(name, (left, bottom, z), (right - left, top - bottom, h), body)

    def screws(self):
        """Distribute captive perimeter screws outside the gasket and inside the stop."""
        margin = self.land - 3.4
        x0, x1, y0, y1 = self.bounds(margin)
        steps = max(1, ceil((x1 - x0 - 16) / 105))
        for y in [y0, y1]:
            for i in range(steps + 1):
                yield x0 + 8 + i * (x1 - x0 - 16) / steps, y
        if y1 - y0 > 93:
            for x in [x0, x1]:
                yield x, (y0 + y1) / 2


def openings(p):
    """Keep access trunks independent. Return eight coordinated openings in mm."""
    x = 1000 * p["trayX"]
    y = 1000 * p["trayY"]
    seats = 1000 * p["frame"]["deckSeatM"] - 2
    return [
        Hatch("Port battery", x - 95, x + 95, y - 27, y + 27, seats),
        Hatch("Starboard battery", x - 95, x + 95, -y - 27, -y + 27, seats),
        Hatch("Future pump", -318, -192, 72, 138, seats),
        Hatch("Power service", -319, -181, -125, 41, seats),
        Hatch("Dry lab", -134.5, 24.5, -34, 34, seats),
        Hatch("Steering", -563.5, -434, -45, 45, 8),
        Hatch("Mast service", 57, 194, -48, 48, seats),
        Hatch("Navigation", 299, 405, -53, 53, seats),
    ]


def lane_anchors():
    """Position captive screws over independent deck islands, never through a lid."""
    for y, xx in [
        (31.5, [-406, -164, 40.75, 223]),
        (128.5, [-476, -397, -164, 164, 246]),
    ]:
        for x in xx:
            yield x, y


def service_openings(a, p, skin):
    """Form pressure lid recesses and blind, sealed fastener cups above the shell."""
    for hatch in openings(p):
        hatch.rect(a, hatch.label + " aperture", hatch.land, 120, 7, skin)
    for sign in [-1, 1]:
        for x, y in lane_anchors():
            a.cyl(f"PV blind anchor {x} {sign}", x, sign * y, 121, 4.8, 6, skin)
        a.box("Solar gland " + str(sign), (-175, sign * 147 - 4, 120), (20, 8, 7), skin)


def captive(a, name, x, y, head, length):
    """Model an NBK SSCHS M3 screw with the actual 2.2 mm captive neck.

    Represent the thread by its major diameter and the drive by its
    across-flat bore. Use catalogue mass, since threads are not tessellated.
    """
    a.cyl(name, x, y, head - length, 3, 4)
    a.cyl(name + " neck", x, y, head - length + 4, 2.2, length - 4, name, "join")
    a.cyl(name + " head", x, y, head, 6, 1.3, name, "join")
    a.cyl(name + " hex", x, y, head + 0.4, 1.5, 1.5, name)
    volume = cad.pi * (9 * 4 + 2.2**2 * (length - 4) + 36 * 1.3 - 1.5**2 * 0.9) / 4
    a.stock(
        "SSCHS-M3-" + str(length) + " effective",
        1000 * {8: 0.53, 10: 0.61}[length] / volume,
        "#c2cbcd",
        name,
        metal=0.73,
    )


def mast_ports(a, lid, p):
    """Reach the bonded mast assembly's mounting screws through the closed lid.

    Each turned service plug bears against a stop on a bonded threaded
    insert. Remove on a cradle, fit driver, withdraw the screw vertically.
    Diameters represent the clear passage and the mated thread envelope.
    """
    f = p["frame"]
    for x in (1000 * f["wingMinX"] + 6, 1000 * f["wingMaxX"] - 6):
        for sign in (-1, 1):
            y = sign * (1000 * f["wingHalfY"] - 6)
            name = f"Wing tool {x:.0f} {y:.0f}"
            a.cyl(name + " seat", x, y, 122, 16, 4, lid)
            insert = name + " insert"
            plug = name + " plug"
            seal = name + " seal"
            a.tube(insert, x, y, 120.3, 16, 12, 3.3)
            a.cyl(insert + " seal seat", x, y, 123.05, 14.9, 1, insert)
            a.cyl(plug, x, y, 120.5, 12, 3.1)
            a.cyl(plug + " shoulder", x, y, 123.6, 15.7, 1.3, plug, "join")
            a.cyl(plug + " key", x, y, 121.8, 5, 4, plug)
            a.tube(seal, x, y, 123.05, 14.8, 12.2, 0.55)
            metal(a, [insert, plug])
            a.stock("Plug FKM", 1.8, "#383f47", seal)


def seal_lid(a, p, hatch):
    """Bond an under-deck rim with machined stops and a continuous inboard gasket.

    Screws remain in the cover with captive shoulders. Through-hole nuts are
    excluded here. Each screw terminates in a blind tapped boss.
    """
    label = hatch.label
    frame = p["frame"]
    size = hatch.land
    cover = 1000 * frame["coverM"]
    compression = 1000 * frame["gasketM"] * (1 - frame["sealFraction"])
    seat = 125 - cover - compression
    lid = label + " cover"
    land = label + " coaming"
    seal = label + " gasket"
    stop = label + " hard stop"
    bond = label + " perimeter bond"
    hatch.rect(a, lid, size - 0.25, 125 - cover, cover)
    hatch.rect(a, land, size + 2, seat - 3, 3)
    hatch.rect(a, land + " clearance", 0, seat - 4, 5, land)
    hatch.rect(a, seal, 3.1, seat, compression)
    hatch.rect(a, seal + " window", 0.4, seat - 0.3, compression + 0.6, seal)
    hatch.rect(a, stop, size - 0.35, seat, compression)
    hatch.rect(a, stop + " groove", 3.3, seat - 0.3, compression + 0.6, stop)
    hatch.rect(a, bond, size + 2, seat, 122 - seat)
    hatch.rect(a, bond + " seam", size, seat - 0.3, 1, bond)
    for k, (x, y) in enumerate(hatch.screws(), 1):
        title = f"{label} {k:02d}"
        for target in (land, stop):
            a.cyl(title + " clearance " + target, x, y, seat - 4, 3.35, 10, target)
        a.cyl(title + " retaining tap", x, y, 122, 2.5, 5, lid)
        a.cyl(title + " recess", x, y, 123.6, 6.2, 2, lid)
        boss = title + " blind seat"
        fastener = title + " captive M3"
        a.cyl(boss, x, y, 112.75, 6, 6)
        a.cyl(boss + " tap", x, y, 114.5, 3, 5, boss)
        a.cyl(boss + " relief", x, y, 118, 3.35, 1, boss)
        captive(a, fastener, x, y, 123.6, 8)
        metal(a, boss)
    if label == "Mast service":
        mast_ports(a, lid, p)
        a.cyl("Removable journal gland", 105, 0, 121, p["mastApertureM"] * 1000, 5, lid)
        a.tube("Static gland seam", 105, 0, 122.5, p["mastApertureM"] * 1000, 64, 2.5)
        a.stock("Removable bedding", 1.16, "#375958", "Static gland seam")
    if label == "Navigation":
        a.cyl("Sealed signal window", 385, 39, 121, 8, 5, lid)
    sheet(a, [land, stop], p)
    a.stock("Glass cover laminate", 1.42, "#e5ece8", lid)
    a.stock(SEAL, 0.352 / (1 - frame["sealFraction"]), "#446363", seal)
    a.stock(RESIN, 1.18, "#a1b0ba", bond)


def lanes(a, p):
    """Make two removable PV cassettes with protected side members and plugs."""
    d = p["solar"]
    for sign, side in [(-1, "Starboard"), (1, "Port")]:
        aft = 1000 * d["aftM"]
        length = 1000 * d["sectionM"] * d["perSide"]
        for y, suffix in [(31.5, "inner"), (128.5, "outer")]:
            name = side + " cassette " + suffix
            edge = 37 if suffix == "inner" else 123
            a.box(name, (aft, sign * y - 5.5, 125), (length, 11, 3.35))
            lip = edge + 1 if suffix == "inner" else edge - 1
            a.box(
                name + " lip",
                (aft, sign * lip - 1, 127.25),
                (length, 2, 1.1),
                name,
                "join",
            )
            tape = name + " compliant lip"
            a.box(tape, (aft, sign * lip - 1, 127), (length, 2, 0.25))
            a.stock("Compliant cassette strip", 0.52, "#585f5d", tape)
            for x, band in lane_anchors():
                if y != band:
                    continue
                tag = name + " " + str(x)
                a.cyl(tag + " retaining tap", x, sign * y, 124.9, 2.5, 4, name)
                a.cyl(tag + " recess", x, sign * y, 126.9, 6.2, 2, name)
                screw = tag + " captured screw"
                captive(a, screw, x, sign * y, 126.9, 10)
                nut = tag + " blind socket"
                a.cyl(nut, x, sign * y, 115, 7.5, 7)
                a.cyl(nut + " sleeve", x, sign * y, 122, 4.8, 3, nut, "join")
                a.cyl(nut + " tap", x, sign * y, 115.9, 3, 10, nut)
                a.cyl(nut + " relief", x, sign * y, 119.25, 3.35, 6, nut)
                a.cyl(nut + " runout", x, sign * y, 124.5, 3.35, 1, nut)
                metal(a, nut)
            sheet(a, name, p)
        # Grip end cross ties lie outside the active laminate. No screw exits into the bay.
        for label, x in [("aft", aft - 4), ("fore", aft + length)]:
            cross = side + " lift bridge " + label
            a.box(cross, (x, sign * 80 - 53, 125), (4, 106, 3.35))
            sheet(a, cross, p)
        plug = side + " deck feed"
        a.box(plug, (-175, sign * 147 - 4, 118), (20, 8, 9))
        a.box(plug + " flange", (-177, sign * 147 - 6, 125), (24, 12, 2), plug, "join")
        grip = side + " solar disconnect"
        a.box(grip, (-174, sign * 147 - 3, 127), (18, 6, 8))
        neck = side + " flexible tail"
        a.box(neck, (-169, 134 if sign > 0 else -144, 128.1), (8, 10, 0.2))
        a.stock("Potted connector study", 1.48, "#e69f47", [plug, grip])
        a.stock("Flex circuit ribbon", 2.34, "#b47334", neck)


def deck(p):
    """Build flush lids with serviceable seals, removable solar and brand marks."""
    a = cad.Part("Access")
    for hatch in openings(p):
        seal_lid(a, p, hatch)
    lanes(a, p)
    for face, name, logo, w in [
        ([353, 0, 125], "Navigation", "blue-dog-wide.svg", 85),
        ([-542, 0, 125], "Steering", "blue-dog.svg", 33),
    ]:
        a.add(
            "canvas.decal",
            path=str(cad.ROOT / "brand" / logo),
            name="Blue Dog " + name,
            face=face,
            width=w,
            resolution=1024,
        )
    return a.save(interference=True)


def navigation(a, p):
    """Keep the navigation opening in its own sealed well inside the forepeak."""
    well = "Navigation isolation well"
    a.box(well, (297, -55, 71), (110, 110, 47.75))
    a.box("Navigation opening", (299, -53, 73), (106, 106, 48), well)
    a.stock("Navigation PETG", 1.27, "#457280", well)
    a.box("Alert PCB", (353, 26, 106), (40, 24, 1.6))
    a.cyl("CMI-1295-85T", 363, 39, 107.6, 12, 10.2)
    a.cyl("WP7113ID base", 385, 39, 112.1, 5.8, 1)
    a.cyl("WP7113ID indicator", 385, 39, 113.1, 5, 7.6)
    a.cyl("Flush indicator sight glass", 385, 39, 120.8, 7.6, 4.2)
    a.tube("Signal seal", 385, 39, 122.5, 8, 7.6, 2.5)
    a.stock("Alert FR4", 1.85, "#16576b", "Alert PCB")
    a.stock("Buzzer effective", 1.85, "#15252e", "CMI-1295-85T")
    a.stock("Red epoxy", 1.1, "#e05928", ["WP7113ID indicator", "WP7113ID base"])
    a.stock("Clear PC trial", 1.2, "#dd6638", "Flush indicator sight glass", rough=0.14)
    a.stock(SEAL, 0.52, "#507079", "Signal seal")
    for y in [29, 46]:
        name = "Indicator support " + str(y)
        a.tube(name, 390, y, 76, 4, 1.5, 30)
        a.stock("Navigation PETG", 1.27, "#457280", name)


def packs(a, p):
    """Retain each removable half on saddles independently of the pressure cover."""
    x, z = 1000 * p["trayX"], 1000 * p["trayFloor"]
    for sign, side in [(-1, "Starboard"), (1, "Port")]:
        y = 1000 * p["trayY"] * sign
        for n, mid in enumerate([y - 16, y + 16]):
            for index, (start, end) in enumerate([(-45, 56.85), (59.85, 191.15)]):
                name = f"Cradle {side} {n} {index}"
                a.box(name, (start, mid - 3, z - 17), (end - start, 6, 12))
                a.box(
                    name + " relief",
                    (start + 10, mid - 4, z - 14),
                    (end - start - 20, 8, 6),
                    name,
                )
                sheet(a, name, p)
        tier = side + " rack cross arm"
        a.box(tier, (-45, 36 if sign > 0 else -132, -10), (8, 96, 3))
        a.box(
            tier + " web",
            (-45, 36 if sign > 0 else -132, -21),
            (3, 96, 11),
            tier,
            "join",
        )
        sheet(a, tier, p)
        for letter, at in [("aft", x - 82), ("fore", x + 82)]:
            label = "Cradle " + side + " " + letter
            a.box(label, (at - 6, y - 25, z - 5), (12, 50, 5))
            sheet(a, label, p)
            # Separate textile straps pull the liner into positive locating steps.
            name = side + " retention " + letter
            a.box(name, (at - 5, y - 26, z - 5), (10, 52, 85))
            a.box(name + " inside", (at - 6, y - 25, z - 5), (12, 50, 84), name)
            clasp = side + " buckle " + letter
            a.box(clasp, (at - 6, y - 8, z + 80), (12, 16, 3))
            a.stock("Wet polyester strap", 0.88, "#e59733", name)
            a.stock("Insulating buckle", 1.2, "#282d32", clasp)


def flotation_boxes(p):
    """Return closed rectangular subvolumes in mm with disjoint interiors.

    Mirror about the hull centreline. The aft toe and tower share only a
    face, making one off-boat moulding. No credit above the top of the
    blocks or in the electronics and pump withdrawal columns.
    """
    d = p["frame"]

    def m(key):
        return round(d["insert" + key + "M"] * 1000, 6)

    for side, sign in [("Port", 1), ("Starboard", -1)]:
        for part, left, right, outer, bottom, top in [
            ("toe", "Aft", "ToeFore", "ToeOuter", "ToeBottom", "ToeTop"),
            ("tower", "Aft", "TowerFore", "TowerOuter", "ToeTop", "Top"),
            ("main", "MainAft", "MainFore", "MainOuter", "MainBottom", "Top"),
        ]:
            low, high = sorted((sign * m("Inner"), sign * m(outer)))
            yield side, part, (m(left), m(right), low, high, m(bottom), m(top))


def flotation(a, p):
    """Bed permanent inserts beneath the service shelves and beyond the lab trunk.

    The forward heel meets the transverse rack arm and the aft tower
    beds onto the steering bulkhead. A bridge at the toe joins the two
    inserts, leaving water paths to the centreline and local detector.
    """
    for side, part, (x, end, y, outer, z, top) in flotation_boxes(p):
        first = part == "toe"
        name = side + " reserve " + ("forward" if part == "main" else "aft")
        if part == "tower":
            a.box(
                name + " tower", (x, y, z), (end - x, outer - y, top - z), name, "join"
            )
        else:
            a.box(name, (x, y, z), (end - x, outer - y, top - z))
        if not first:
            a.stock(
                "PU flotation 2 lb nominal",
                p["frame"]["insertDensity"] * 0.001,
                "#f0c771",
                name,
            )
        if first:
            start, stop = end, p["frame"]["insertMainAftM"] * 1000
            z, top = -19, -8
        elif part == "tower":
            start, stop = p["C1"]["sternX"] * 1000 + p["frame"]["bulkheadM"] * 500, x
            z, top = 5, 97
        else:
            start, stop = end, -45
            y, outer = (77, 131) if side == "Port" else (-131, -77)
            z, top = -19, -7
        n = side + " insert " + part + " bedding"
        a.box(n, (start, y, z), (stop - start, outer - y, top - z))
        a.stock(RESIN, 1.18, "#406675", n)


def equipment(p):
    """Install service supports, cable runs and low-point leak access."""
    a = cad.Part("Service")
    navigation(a, p)
    packs(a, p)
    flotation(a, p)
    for sign in [-1, 1]:
        name = "Dry signal run " + str(sign)
        if sign > 0:
            a.box(name, (-374, 58.5, 111.3), (643, 3, 3))
        else:
            # Pass between the expansion and power lifting gauges. Each
            # turn reserves the outboard corner before the hatch edge.
            a.box(name, (-374, -61.5, 111.3), (21, 3, 3))
            for i, (x, y, dx, dy) in enumerate(
                [
                    (-356, -80, 3, 21.5),
                    (-356, -80, 190, 3),
                    (-169, -80, 3, 21.5),
                    (-169, -61.5, 438, 3),
                ]
            ):
                a.box(
                    f"Starboard diversion {i}", (x, y, 111.3), (dx, dy, 3), name, "join"
                )
        a.stock("Jacketed harness effective", 1.95, "#dfb24b", name)
        for start, depth, end in [(-427, 41, "helm"), (281, 12, "fore")]:
            branch = f"{end} run {sign}"
            a.box(branch, (start, sign * 60 - 1.5, 111.3), (depth, 3, 3))
            a.stock("Jacketed harness effective", 1.95, "#dfb24b", branch)
        jumper = "Nav feed " + str(sign)
        a.box(jumper, (290, sign * 60 - 1.5, 98), (3, 3, 13.3))
        a.box(
            jumper + " bend",
            (290, 49 if sign > 0 else -60, 98),
            (3, 11, 3),
            jumper,
            "join",
        )
        a.box(jumper + " return", (290, sign * 49 - 1.5, 98), (7, 3, 3), jumper, "join")
        a.stock("Jacketed harness effective", 1.95, "#dfb24b", jumper)
        connection = "Nav bulkhead " + str(sign)
        a.cyl(
            connection + " penetration",
            296,
            sign * 49,
            99.5,
            6,
            4,
            "Navigation isolation well",
            axis="X",
        )
        a.cyl(connection, 297, sign * 49, 99.5, 6, 4, axis="X")
        a.stock(RESIN, 1.18, "#81888f", connection)
    a.tube("Steering annulus bond", -520, 0, -45.5, 32, 30, 32.5)
    a.stock(RESIN, 1.18, "#81888f", "Steering annulus bond")
    # The external BMS lifts with the power pod. Keep the port pump reserve
    # and the clear starboard expansion shelf outside this exchange path.
    for k, x in enumerate([-301, -203]):
        name = "Electrical saddle " + str(k)
        a.box(name, (x - 5, -125, 5), (10, 164, 4))
        a.box(name + " web", (x - 1.5, -125, -3), (3, 164, 8), name, "join")
        sheet(a, name, p)
    pump = "Pump dry reserve shelf"
    a.box(pump, (-319, 72, 7.5), (128, 66, 2.5))
    for i, x in enumerate([-301, -203]):
        a.box(
            pump + " bracket " + str(i), (x - 1.5, 39, -3), (3, 96, 10.5), pump, "join"
        )
    sheet(a, pump, p)
    for y, label in [(-68, "Starboard"), (28, "Port")]:
        name = label + " service trough support"
        a.box(name, (-378.8, y, -11), (223, 5, 8))
        sheet(a, name, p)
    return a.save(interference=True)
