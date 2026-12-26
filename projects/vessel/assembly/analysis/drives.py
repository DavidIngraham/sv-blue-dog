"""Build and screen the replaceable S1 cartridges in vessel millimetres.

The custom direct-drive interfaces are modeled explicitly. A purchased
cartridge is a weighed envelope with its mating surfaces and bores, not
an invented copy of the supplier's planetary internals. Rebuild isolated
files before promoting either assembly or rebinding hull evidence.
"""

from __future__ import annotations

import argparse
import csv
import json
import hashlib
import math
from pathlib import Path
import shutil

from sysml_python import execution_session

from . import production as shop
from .rudder import digest
from tools.boat_analysis.model.runtime import model_snapshot

ROOT = shop.ROOT
OUT = ROOT / "projects/vessel/actuation/servo/cad"
WORK = ROOT / "build/analysis/servo-gear"
V = "BlueDogScienceBudget::servoHardware."
P = "BlueDogScienceHull::productionFit."
R = "BlueDogScienceHull::rudderTrial."
G = "BlueDogScienceHull::buildRig."
S = "BlueDogScience::vessel.hull."


@execution_session()
def resolve():
    """Evaluate the installed drawing, output bearings and controller contract."""
    m = shop.sim.science.science_model()
    if any(
        ROOT / m.eval(V + axis + "Source") != shop.target("Drive-" + name)
        for name, axis in (("Wing", "wing"), ("Rudder", "helm"))
    ):
        raise ValueError("Unexpected S1 installation")
    p = {}
    for group, keys in (
        (
            V,
            "wingRatio helmRatio moduleMm pressureDeg wheelTeeth pinionTeeth faceMm centerMm radioPassageMm radioOffsetMm encoderGapMm wingMountX wingMountEndX wingMountHalfY helmMountX helmMountEndX helmMountHalfY",
        ),
        (P, "lowerBearingZ upperBearingZ mastApertureM mastJournalM"),
        (
            R,
            "stockTopMm upperJournalMm lowerJournalMm stockDiameterMm sleeveTopMm helmRad housingDiameterMm",
        ),
        (G, "innerM outerM bondGapM"),
        (S, "arm mast"),
    ):
        p.update({k: float(m.eval(group + k)) for k in keys.split()})
    critical = [
        p["arm"] * 1000,
        p["mast"] * 1000,
        p["outerM"] * 1000,
        p["mastJournalM"] * 1000,
        p["lowerBearingZ"] * 1000,
        p["upperBearingZ"] * 1000,
        p["centerMm"],
        p["stockTopMm"],
        p["upperJournalMm"],
        p["sleeveTopMm"],
        p["stockDiameterMm"],
        p["wheelTeeth"],
        p["pinionTeeth"],
        p["faceMm"],
    ]
    if not all(
        math.isclose(a, b)
        for a, b in zip(
            critical,
            [520, 105, 22.2, 40, 8, 94, 52, 17, 0, -7, 10, 80, 24, 8],
            strict=True,
        )
    ):
        raise ValueError(f"Recheck journal and coupling fit {critical}")
    if p["mastApertureM"] < 0.0645 or p["helmRad"] > 0.52 or p["encoderGapMm"] != 1.2:
        raise ValueError("Review gland, sensor or operating travel")
    WORK.mkdir(exist_ok=True, parents=True)
    shop.sim.loop.write(
        WORK / "drives.json",
        dict(
            inputs=p,
            runtime=shop.sim.science.REVISION,
            sources={
                Path(n).relative_to(ROOT).as_posix(): hashlib.sha256(
                    s.encode()
                ).hexdigest()
                for n, s in model_snapshot(m)
            },
        ),
    )
    return p


AL = ("7075 T73 trial", 2.81, "#9DACBB")
STEEL = ("Machined steel", 7.80, "#98A9BA")
FAST = ("A2 fasteners", 7.93, "#CED8DE")
NYLON = ("PA12 sealed trial", 1.02, "#226173")
GLASS = ("G10 carrier", 1.85, "#B59360")
BOND = ("Bond reserve", 1.10, "#D99837")
SEAL = ("Gland envelope", 1.9, "#394450")
WIRE = ("Potted wire reserve", 1.65, "#363839")
FR4 = ("FR4 S1", 1.85, "#1E755A")
IC = ("Package reserve", 2.60, "#272F39")
MAG = ("Diametric NdFeB", 7.5, "#928BA7")


class Cartridge(shop.Part):
    """Issue drawing-name bodies, material assignments and optional fitted mass cards."""

    def __init__(self, helm, p):
        super().__init__("Drive-Rudder" if helm else "Drive-Wing")
        self.p = p
        self.helm = helm
        self.x = -1000 * p["arm"] if helm else 1000 * p["mast"]
        self.colors = {}
        self.targets = {}
        self.rotating = []
        self.add(
            "parameters.add",
            name="motorStation",
            expression=f"{self.x if helm else self.x + p['centerMm']} mm",
        )
        self.add("parameters.add", name="halfFlat", expression="19 mm")

    def tag(self, key, name, *, grams=None, moves=False):
        """A measured mass for an unresolved solid sets an effective envelope density."""
        self.colors.setdefault(key, []).append(name)
        if grams:
            self.targets[name] = grams
        if moves:
            self.rotating.append(name)
        return name

    def round(self, key, name, x, y, z, d, h, bore=0, **kwargs):
        """Located cylinder or tube extending from z by h."""
        self.cyl(name, x, y, z, d, h)
        if bore:
            self.cyl(name + " through", x, y, z - 0.1, bore, h + 0.2, name)
        return self.tag(key, name, **kwargs)

    def block(self, key, name, x, y, z, w, d, h, **kwargs):
        """Create a block at a lower corner. All dimensions are millimetres."""
        self.box(name, [x, y, z], [w, d, h])
        return self.tag(key, name, **kwargs)

    def finish(self, weights):
        """Materialize all cards after a dry run established COTS occupied volumes."""
        for (k, rho, col), bodies in self.colors.items():
            for body in bodies:
                if body in self.targets and weights:
                    self.stock(
                        body + " effective",
                        self.targets[body] * 1000 / weights[body],
                        col,
                        body,
                    )
            self.stock(
                k,
                rho,
                col,
                [b for b in bodies if not weights or b not in self.targets],
                metal=0.74 if k in (AL[0], STEEL[0], FAST[0]) else 0,
            )

    def spur(self, wheel):
        """Create matched, phased native gears. Pinion tooth gaps align to +X wheel tooth."""
        x = self.x if wheel else self.x + self.p["centerMm"]
        t = int(self.p["wheelTeeth" if wheel else "pinionTeeth"])
        name = "SW-02 Mast wheel" if wheel else "SW-01 Driving pinion"
        label = f"S1 {t} teeth"
        self.add(
            "gear.insert",
            name=label,
            module=self.p["moduleMm"],
            teeth=t,
            face_width=self.p["faceMm"],
            bore_diameter=40.2 if wheel else 0,
            pressure_angle=self.p["pressureDeg"],
            backlash=0.05,
            flank_points=12,
        )
        self.add(
            "occurrence.move",
            occurrence=label,
            to=dict(
                position=[x, 0, 72], axis=[0, 0, 1], angle=0 if wheel else math.pi / t
            ),
        )
        self.add("body.rename", body="Body2" if wheel else "Body1", name=name)
        self.tag(AL if wheel else STEEL, name, moves=wheel)
        if not wheel:
            self.cyl(
                "Integral nose for outboard bearing", x, 0, 80, 10, 14, name, "join"
            )
        else:
            for i in range(8):
                phi = (i + 0.5) * math.pi / 4
                self.cyl(
                    "Wheel web relief " + str(i),
                    x + 29 * math.cos(phi),
                    29 * math.sin(phi),
                    71,
                    12,
                    10,
                    name,
                )
        return name


def cabin(a):
    """Open-top machined-seats housing, corner feet, bonded lid and potted feedthroughs."""
    helm = a.helm
    group = "helm" if helm else "wing"
    x0, x1, hw = (a.p[group + s] for s in ("MountX", "MountEndX", "MountHalfY"))
    base = -7 if helm else -48
    z = base + 5
    length = x1 - x0 + 12
    width = 2 * hw + 12
    body = a.block(
        NYLON, "S1-10 Service tub", x0 - 6, -hw - 6, z, length, width, 117 - z
    )

    # The floor is between the bolt ears. The four corner chimneys stay open
    # all the way to the deck to admit a socket without opening the case.
    def blank(name, bottom, height, key, planar):
        part = (
            a.block(key, name, x0 - 6, -hw - 6, bottom, length, width, height)
            if planar
            else body
        )
        for i, x in enumerate((x0, x1)):
            for j, y in enumerate((-hw, hw)):
                a.box(
                    name + f" tool well {i}{j}",
                    (x - 6, y - 6, bottom - 1),
                    (12, 12, height + 2),
                    part,
                )
        return part

    blank("Case", z, 117 - z, NYLON, False)
    for i, x in enumerate((x0, x1)):
        for j, y in enumerate((-hw, hw)):
            # Each pad overlaps the bottom projection back into the case,
            # making a continuous load-bearing elbow rather than a loose tab.
            xx = x - 6 if not i else x - 10
            yy = y - 6 if not j else y - 10
            a.box(f"Corner pad {i}{j}", (xx, yy, base), (16, 16, 5), body, "join")
            a.cyl(f"Hull attachment {i}{j}", x, y, base - 1, 4.5, 7, body)

    # Keep a 3 mm shell with solid corners. The second cut opens the side arms.
    def hollow(target, b, h):
        a.box(
            target + " long cavity",
            (x0 - 3, -hw + 9, b),
            (length - 6, 2 * hw - 18, h),
            target,
        )
        a.box(
            target + " broad cavity",
            (x0 + 9, -hw - 3, b),
            (length - 30, 2 * hw + 6, h),
            target,
        )

    hollow(body, z + 3, 118 - z)
    # Mill only the unloaded side-wall bays to 1.8 mm. Leave the journal,
    # reaction bridge, service rim and mounting corners full thickness.
    strips = [(29, 31), (69, 28)] if helm else [(-36, 28), (17, 53)]
    for i, (bottom, height) in enumerate(strips):
        a.box(
            f"Relieve long walls {i}",
            (x0 + 9, -hw - 4.2, bottom),
            (length - 30, 2 * hw + 8.4, height),
            body,
        )
        a.box(
            f"Relieve ends {i}",
            (x0 - 4.2, -hw + 9, bottom),
            (length - 3.6, 2 * hw - 18, height),
            body,
        )
    seal = blank("S1-11 Seam", 117, 0.4, BOND, True)
    hollow(seal, 116, 2)
    lid = blank("S1-12 Service lid", 117.4, 2.6, NYLON, True)
    for k, (y, d) in enumerate(
        [(-15, 8), (0, 7), (15, 6)] if not helm else [(-10, 8), (10, 7)]
    ):
        zz = 65 if helm else 82
        a.cyl(f"Feedthrough {k}", x1 + 2, y, zz, d, 5, body, axis="X")
        name = f"S1-13 Sealed tail {k}"
        a.cyl(name, x1 + 3, y, zz, d, 3, axis="X")
        a.tag(WIRE, name)
    if helm:
        a.cyl("R1 journal entry", a.x, 0, z - 1, 12, 6, body)
    else:
        a.cyl("Upper gland register", a.x, 0, 116, 64, 6, lid)
        # Underfloor instrument bay fits below the four upper hull mounting pads.
        a.box("Encoder pan", (75, -28, -58), (76, 56, 15), body, "join")
        a.box("Service clear well", (78, -25, -55.5), (70, 50, 17), body)
    return body, lid


def ring_case(a, tub):
    """Main mast support, removable cartridge interfaces and protected cable turn."""
    x = a.x
    od = 1000 * a.p["mastJournalM"]
    core = 1000 * a.p["outerM"]
    joint = 1000 * a.p["bondGapM"]
    radio = a.p["radioOffsetMm"]
    mast = a.round(
        AL, "SW-03 Hollow spindle", x, 0, 0, od, 130, core + 2 * joint, moves=True
    )
    a.cyl("Radio riser passage", x, radio, -1, a.p["radioPassageMm"], 132, mast)
    for i in range(1, 6):
        phi = i * math.pi / 3
        a.cyl(
            f"Blind lightening {i}",
            x + 15.7 * math.sin(phi),
            15.7 * math.cos(phi),
            -1,
            6,
            111,
            mast,
        )
    a.round(
        BOND, "SW-04 Spar socket bond", x, 0, 0, core + 2 * joint, 130, core, moves=True
    )
    a.round(BOND, "SW-05 Wheel bedding", x, 0, 72, 40.2, 8, 40, moves=True)
    for k, b in enumerate((4.5, 88)):
        width = 12 if k else 7
        diameter = 62 if k else 52
        clear = 56 if k else 48
        carrier = a.block(
            GLASS, f"SW-06 Bearing bridge {k}", x - 33, -42, b - 2, 66, 84, width + 4
        )
        for side, y in enumerate((-43, 30)):
            a.box(f"Frame corner {k} {side}", (x - 34, y, b - 3), (4, 13, 18), carrier)
        for n, dx in enumerate((-25, 25)):
            for m, dy in enumerate((-33, 33)):
                a.cyl(
                    f"Bridge pocket {k}{n}{m}", x + dx, dy, b - 3, 9, width + 6, carrier
                )
        a.cyl(f"Outer ring lip {k}", x, 0, b - 3, clear, width + 6, carrier)
        # Turn outer seats in opposed faces, lower slips axially.
        a.cyl(
            f"H7 bearing pocket {k}",
            x,
            0,
            b if k else b - 3,
            diameter,
            width + 3,
            carrier,
        )
        a.round(
            STEEL,
            f"SW-07 SKF {61908 if k else 61808}",
            x,
            0,
            b,
            diameter,
            width,
            40,
            grams=108 if k else 31,
        )
        a.round(
            AL,
            f"SW-08 Inner shoulder {k}",
            x,
            0,
            b - 3 if k else b + width,
            44,
            3,
            40,
            moves=True,
        )
    # Seals are installation envelopes. A press fit and seal lip interference
    # cannot be represented by nominal zero-overlap CAD cylinders.
    gland = a.round(GLASS, "SW-09 Gland", x, 0, 102, 64, 23, 50)
    a.cyl("Ground lip seat", x, 0, 110, 55, 16, gland)
    for i, z in enumerate((110, 118)):
        a.round(SEAL, "SW-10 SKF mast seal " + str(i), x, 0, z, 55, 7, 40)
    a.round(GLASS, "SW-11 Spacer", x, 0, 117, 55, 1, 50)
    nose = a.block(GLASS, "SW-12 Nose bridge", x + 36, -30, 85, 38, 60, 11)
    for i, y in enumerate((-42, 30)):
        a.box(f"Outboard reaction {i}", (x + 46, y, 85), (12, 12, 11), nose, "join")
    a.cyl("Nose clear through", x + 52, 0, 84, 21, 13, nose)
    a.cyl("Nose bearing seat", x + 52, 0, 84, 26, 10, nose)
    a.round(STEEL, "SW-13 SKF pinion bearing", x + 52, 0, 86, 26, 8, 10, grams=19)
    # The slip ring spins on its own pilot without taking shaft reactions.
    a.round(IC, "SW-14 ATO hollow rotor", x, 0, -40, 42, 29, 20)
    spindle = a.round(
        AL, "SW-15 Rotary sensor extension", x, 0, -44, 20, 40, moves=True
    )
    a.cyl("Mast spindle shoulder", x, 0, -4, 39.8, 4, spindle, "join")
    a.cyl("Loom drop", x, radio, -5, 6.4, 6, spindle)
    a.cyl("W1G drop and spindle relief", x, 0, -39, 13.8, 40, spindle)
    a.cyl("W1G cutback", x, -21, -5, 5, 21, spindle, axis="Y")
    a.block(NYLON, "SW-16 Floating torque fork", x - 3, 21, -35, 6, 22.2, 7)
    return spindle


def deck(a):
    """Fit the separate S1 power board and independent output sensor."""
    h = a.helm
    x = a.x
    board_z = 22.55 if h else -51.05
    board = a.block(FR4, "S1-01 S1 board", x - 8, -15, board_z, 50, 30, 1.6)
    s = 1 if h else -1
    # Facing down on helm and up on wing. A 180-degree in-plane turn on
    # the latter preserves the component layout handedness from Placement.csv.
    with (OUT / "S1/Placement.csv").open(encoding="utf8") as file:
        placements = {r["Reference"]: r for r in csv.DictReader(file)}
    for ref, w, d, depth in [
        ("U8", 5, 6, 1.75),
        ("U1", 9, 9, 1.6),
        ("U2", 7, 10, 1.8),
        ("Q1", 4.5, 4.5, 2.6),
        ("U9", 3, 3, 1.4),
        ("R33", 4, 1.8, 1),
        ("R34", 4, 1.8, 1),
        ("R35", 4, 1.8, 1),
        ("R36", 4, 1.8, 1),
        ("R37", 4, 1.8, 1),
        ("R38", 4, 1.8, 1),
    ]:
        item = placements[ref]
        px = x + 17 - float(item["X mm from center"])
        py = s * float(item["Y mm up"])
        low = (item["Face"] == "Inward") == h
        a.block(
            IC,
            "S1-02 " + ref,
            px - w / 2,
            py - d / 2,
            board_z - depth if low else board_z + 1.6,
            w,
            d,
            depth,
        )
    a.round(MAG, "S1-03 Output magnet", x, 0, 17 if h else -46.5, 6, 2.5, moves=True)
    # Removable board guides seat only on the bare edge. Final axial shims
    # are selected with actual populated depth, not the nominal support face.
    for i, y in enumerate((-17.5, 15)):
        z = 16.7 if h else -55.5
        if h:
            a.block(NYLON, f"S1-04 Rail leg {i}", x + 22, y, 1, 20, 2.5, 15.7)
        a.block(
            NYLON,
            "S1-04 Instrument seat " + str(i),
            x - 8,
            y,
            z,
            50,
            2.5,
            board_z + 1.6 - z,
        )
        for n, px in enumerate((x + 1, x + 36)):
            a.block(
                NYLON,
                f"S1-04 PCB land {i}{n}",
                px,
                y + 2.5 if not i else y - 1,
                board_z - 1.7,
                5,
                1,
                1.7,
            )
            a.block(
                NYLON,
                f"S1-04 Keeper {i}{n}",
                px,
                y if not i else y - 1,
                board_z + 1.6,
                5,
                3.5,
                1.1,
            )
    for i, (dx, dy, d) in enumerate(
        [(39.85, 1.70, 2.0), (-5.30, 10.60, 2.45), (0.20, -8.20, 2.60)]
    ):
        a.cyl("Actual PCB hole " + str(i), x + dx, s * dy, board_z - 0.5, d, 2.6, board)


def steering(a):
    """Two-part stock clamp and recoil-limited yoke around an independent fixed PCB."""
    x = a.x
    a.round(AL, "SR-01 Upper housing", x, 0, -7, 30, 5, 12)
    a.round(AL, "SR-02 Upper shoulder", x, 0, 1, 22, 4, 12)
    a.round(("H370 trial", 1.66, "#6E929E"), "SR-03 H370 bush", x, 0, -5, 12, 10, 10.04)
    ptfe = ("PTFE thrust", 2.17, "#F4F3D9")
    a.round(ptfe, "SR-07 Thrust shim", x, 0, 5, 20, 0.79, 10.3)
    keeper = a.block(GLASS, "SR-08 Thrust keeper", x + 22, -4, 1, 6, 8, 18.0)
    a.box("Retain shaft axially", (x + 7, -4, 17), (15, 8, 2), keeper, "join")
    a.block(ptfe, "SR-07 Thrust pad", x + 7, -4, 16.21, 5, 8, 0.79)
    # Split on x=0. Both M4 heads face forward into a straight tool
    # corridor below the fixed PCB. The output yoke stays on the aft half.
    clamp = []
    for i, (dx, length) in enumerate([(-21, 20.8), (0.2, 12.8)]):
        half = a.block(
            AL, f"SR-04 Split clamp {i}", x + dx, -12, 6, length, 24, 10, moves=True
        )
        a.cyl(f"Finished clamp half {i}", x, 0, 5, 10, 12, half)
        clamp.append(half)
        for k, y in enumerate((-9, 9)):
            a.cyl(
                f"Clamp bolt {k} half {i}",
                x - 10,
                y,
                11,
                4.4 if i else 4,
                24,
                half,
                axis="X",
            )
    for i, y in enumerate((-9, 9)):
        name = f"SR-05 Clamp M4 {i}"
        a.cyl(name, x - 7, y, 11, 4, 20, axis="X")
        a.cyl(name + " head", x + 13, y, 11, 7, 4, name, "join", axis="X")
        a.tag(FAST, name, moves=True)
    # Only one arm spans the PCB plane, aft of the card even at the stops.
    # A split lower clamp leaves the stock and both shaft seals serviceable.
    cap = clamp[0]
    a.box("C yoke spine", (x - 21, -8.2, 16), (5, 7.8, 12), cap, "join")
    a.box("C yoke roof web", (x - 21, -8.2, 28), (16, 8, 3.5), cap, "join")
    a.cyl("C yoke face", x, 0, 28, 25, 3.5, cap, "join")
    # +/- travel is hard-limited before either corner can reach the PCB.
    # Raised cheeks take the lower clamp corner, independent of encoder.
    for i, y in enumerate((-28, 21.5)):
        a.block(GLASS, f"SR-06 Stop {i}", x - 22, y, 1, 16, 6.5, 14)
    return cap


def bolt(a, name, x, y, z, d, h, hd, hh, up=True, moves=False):
    """Socket fastener simplified to grip and head diameters, no modeled threads."""
    a.cyl(name, x, y, z, d, h)
    a.cyl(name + " head", x, y, z + h if up else z - hh, hd, hh, name, "join")
    a.tag(FAST, name, moves=moves)


def module(a, cap):
    """Build the two variants from the actual motor and REV datum patterns.

    Local coordinate t increases from output face back to the encoder. A
    purchased cartridge is a sealed CAD envelope retaining the six assembly
    bolts, not a second assumed tooth design. Front and rear of FIT1034 have
    different bolt circles. Only the face drives the separate arbor.
    """
    h = a.helm
    x = a.x if h else a.x + a.p["centerMm"]
    z0 = 31.5 if h else 72

    def low(t, d):
        return z0 + t if h else z0 - t - d

    def ring(key, name, t, od, bore, d, **kwargs):
        return a.round(key, name, x, 0, low(t, d), od, d, bore, **kwargs)

    def cut(body, name, dx, dy, t, d, h):
        a.cyl(name, x + dx, dy, low(t, h), d, h, body)

    def shell(name, t, height, mass):
        # The 38 mm across-flats envelope includes the six moulded ears.
        radius = 19 / math.cos(math.pi / 6)
        points = [
            [
                f"motorStation + halfFlat * ({radius * math.cos(i * math.pi / 3) / 19:.12g})",
                f"halfFlat * ({radius * math.sin(i * math.pi / 3) / 19:.12g})",
            ]
            for i in range(6)
        ]
        a.add(
            "sketch.create", name=name + " envelope", plane="XY", offset=low(t, height)
        )
        a.add("sketch.line", points=points, closed=True)
        a.add("sketch.solve")
        a.add("sketch.finish")
        a.add(
            "solid.extrude", name=name, distance=height, operation="new", body_name=name
        )
        return a.tag(SEAL, name, grams=mass)

    output = shell("S1-20 REV-41-1615", 6, 11.3, 66.5)
    a.cyl("Output flange", x, 0, low(0, 6), 21.5, 6, output, "join")
    # Clearance model around the female hex, unused in flange drive.
    cut(output, "Five across flats", 0, 0, -0.2, 5.8, 8)
    # The mounting pattern skips the hole at 180 degrees. The hub remains
    # free of the shaft set screw in the direct face-mount configuration.
    for i in (0, 1, 2, 4, 5):
        d = math.pi * i / 3
        dx = 8 * math.cos(d)
        dy = 8 * math.sin(d)
        cut(output, f"Flange thread {i}", dx, dy, -0.1, 3, 5.1)
        cut(cap, f"Output clamp {i}", dx, dy, -9, 3.3, 10)
        if h:
            cut(cap, f"Flush motion head {i}", dx, dy, -4, 5.8, 2.3)
        length = 6 if h else 12
        bolt(
            a,
            f"S1-21 Output M3 {i}",
            x + dx,
            dy,
            low(-1.7 if h else -8, length),
            3,
            length,
            5.7,
            1.65,
            up=not h,
            moves=h,
        )
    stages = (
        [("1602", 34), ("1603", 36), ("1603", 36)]
        if h
        else [("1601", 35.5), ("1602", 34), ("1603", 36)]
    )
    stack = [output]
    for i, (number, g) in enumerate(stages):
        stack.append(shell(f"S1-22 {i} REV-41-{number}", 17.3 + i * 10, 10, g))
    plate = shell("S1-23 REV-41-1607", 47.3, 5, 33.5)
    cut(plate, "Plate pilot", 0, 0, 47, 13, 6)
    stack.append(plate)
    for i in range(6):
        phi = i * math.pi / 3
        dx = 18.5 * math.cos(phi)
        dy = 18.5 * math.sin(phi)
        for j, b in enumerate(stack):
            cut(b, f"Stage bolt {i} in {j}", dx, dy, 5, 3.25, 49)
        # Counterbored heads bear on the recessed front output land.
        cut(output, f"Cartridge head {i}", dx, dy, 5.9, 5.7, 5.4)
        bolt(
            a, f"S1-24 Stack M3 {i}", x + dx, dy, low(11.3, 40), 3, 40, 5.5, 3, up=not h
        )
    # Press-on 13T supplier pinion and the 1/8-inch journal are complementary.
    cut(stack[3], "Input pinion admission", 0, 0, 41.2, 8.6, 6.5)
    ring(STEEL, "S1-25 Input pinion 13T", 42.3, 8.25, 3.175, 6)
    arbor = ring(STEEL, "S1-26 Rotor arbor", 52.8, 26, 0, 3.5)
    a.cyl("Arbor journal", x, 0, low(42.3, 10.5), 3.175, 10.5, arbor, "join")
    motor = ring(AL, "S1-27 FIT1034", 56.3, 34.5, 6.5, 15, grams=55.6)
    a.cyl("Rotor encoder boss", x, 0, low(71.3, 4.5), 12, 4.5, motor, "join")
    # The front pressure plate drives only the rotating face. The rear
    # plate ties the stator to a fixed housing shelf with an encoder window.
    rear = a.block(AL, "S1-28 Stator plate", x - 18, -30, low(71.3, 5), 36, 60, 5)
    for i, y in enumerate((-39 if h else -42, 30)):
        a.box(
            f"Rear reaction {i}",
            (x - 6, y, low(71.3, 5)),
            (12, 9 if h else 12, 5),
            rear,
            "join",
        )
    cut(rear, "Stator rear pilot", 0, 0, 71, 12.4, 6)
    a.box("Motor exits", (x - 3, -21, low(71, 6)), (6, 12, 6), rear)
    for k in range(4):
        phi = math.pi / 4 + k * math.pi / 2
        for j, r in enumerate((9.5, 8)):
            dx = r * math.cos(phi)
            dy = r * math.sin(phi)
            target = rear if j else arbor
            t = 71.3 if j else 52.8
            depth = 5 if j else 3.5
            cut(target, f"Mount {j} {k}", dx, dy, t - 0.1, 2.7, depth + 0.2)
            cut(motor, f"Motor tap {j} {k}", dx, dy, 68.4 if j else 56.2, 2.5, 3.1)
            if not j:
                cut(arbor, f"Recess {k}", dx, dy, 52.5, 4.9, 2.3)
            length = 7 if j else 4
            bolt(
                a,
                f"S1-29 Motor {j} {k}",
                x + dx,
                dy,
                low(69.3 if j else 54.8, length),
                2.5,
                length,
                4.7,
                2 if not j else 1.4,
                up=h if j else not h,
            )
    # Through-channel alongside the outer rotor connects rear support to
    # the cartridge stator shoulders. Bond only to the fixed housing.
    for i, y in enumerate((-25, 19)):
        a.block(GLASS, f"S1-30 Stator rib {i}", x - 7, y, low(35, 36.3), 14, 6, 36.3)
    ring(FR4, "S1-31 Rotor encoder board", 78.75, 32, 0, 1.6)
    a.block(IC, "S1-32 Rotor AS5600", x - 2.5, -3, low(77, 1.75), 5, 6, 1.75)
    for i, y in enumerate((-14.7, 9.9)):
        a.block(
            WIRE,
            f"S1-33 Rotor connector {i}",
            x - 4.125,
            y,
            low(80.35, 4.35),
            8.25,
            4.8,
            4.35,
        )
    for i, y in enumerate((-16, 13)):
        a.block(
            NYLON, f"S1-34 Encoder saddle {i}", x + 4.5, y, low(76.3, 2.45), 2, 3, 2.45
        )


def build(p=None):
    """Return the two current kits in global coordinates without writing the main assembly."""
    p = p if p is not None else resolve()
    kits = {}
    for h in (True, False):
        a = Cartridge(h, p)
        if not h:
            cap = a.spur(False)
            a.spur(True)
        tub, _ = cabin(a)
        if h:
            cap = steering(a)
        else:
            ring_case(a, tub)
        deck(a)
        module(a, cap)
        kits[a.name] = a
    return kits


def export(a):
    """Check bare volumes, assign catalogue mass, reimport and verify every body."""
    folder = WORK / a.name
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (a.name + ".json")
    sc = path.with_suffix(".sc")
    step = path.with_suffix(".step")
    report = folder / "operations.json"
    shop.sim.loop.write(path, dict(commands=a.commands))
    shop.invoke("eval", path, "--json-out", folder / "bare.json", "--quiet")
    bare = json.loads((folder / "bare.json").read_bytes())
    volumes = {b["name"]: b["volume_mm3"] for b in bare["bodies"]}
    if set(volumes) != {n for b in a.colors.values() for n in b}:
        raise ValueError("Missing material or unmodeled body")
    a.finish(volumes)
    a.add("inspect.interference", budget_s=90)
    shop.sim.loop.write(path, dict(commands=a.commands))
    shop.invoke(
        "run",
        path,
        "--save",
        sc,
        "--out",
        step,
        "--results",
        "--json-out",
        report,
        "--quiet",
    )
    records = json.loads(report.read_bytes())
    test = records[-1]
    if any(x["dof"] for x in records if "planar_dof" in x):
        raise ValueError("Assembly datum not fully constrained")
    if any(
        test[k] for k in ("count", "unchecked", "pairs_not_checked", "budget_exceeded")
    ):
        print(json.dumps(test["interferences"], indent=1)[:1900])
        raise ValueError(f"{a.name} interference {test['count']} see {report}")
    data = shop.measure(sc)["bodies"]
    out = shop.measure(step)["bodies"]
    if any(x["material"] == "Default" or x["mass_g"] <= 0 for x in data):
        raise ValueError("Incomplete material")
    for actual, b in zip(
        sorted(x["volume_mm3"] for x in out), sorted(volumes.values()), strict=True
    ):
        if not math.isclose(actual, b, rel_tol=1e-4, abs_tol=0.01):
            raise ValueError(f"STEP reimport mismatch {actual}, {b}")
    for b in data:
        if b["name"] in a.targets and not math.isclose(
            b["mass_g"], a.targets[b["name"]], rel_tol=1e-5
        ):
            raise ValueError(b)
    categories = {}
    for b in data:
        key = b["name"][:5].strip()
        category = (
            "catalog"
            if key in ("SW-07", "SW-13", "S1-20", "S1-22", "S1-23")
            else "motorKitProxy"
            if key in ("S1-27", "S1-31", "S1-32", "S1-33")
            else "antennaFeedProxy"
            if key == "SW-14"
            else "electronicsAndSealProxies"
            if key in ("S1-01", "S1-02", "S1-13", "SW-10")
            else "fastenersAndSmallParts"
            if key in ("S1-03", "S1-21", "S1-24", "S1-25", "S1-29", "SR-03", "SR-05")
            else "fabricated"
        )
        categories[category] = categories.get(category, 0) + b["mass_g"]
    result = dict(
        subtotalsG=categories,
        bodies=len(data),
        massG=sum(b["mass_g"] for b in data),
        rotating=a.rotating,
        checkedPairs=test["pairs_candidate"],
        clashes=test["count"],
        notChecked=test["pairs_not_checked"],
        output=shop.target(a.name).relative_to(ROOT).as_posix(),
        files={f.suffix: digest(f) for f in (sc, step)},
    )
    shop.sim.loop.write(folder / "bodies.json", data)
    print(a.name, result["bodies"], round(result["massG"], 3), "g", flush=True)
    return result


def main():
    """Validate isolated files first. Require both axes when replacing the current kit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--axis", choices=["Rudder", "Wing"])
    parser.add_argument("--promote", action="store_true")
    parser.add_argument(
        "--cached",
        action="store_true",
        help="For non-promoting local geometry iteration only",
    )
    args = parser.parse_args()
    if args.promote and (args.axis or args.cached):
        parser.error("promote only both fully resolved axes")
    p = (
        json.loads((WORK / "drives.json").read_bytes())["inputs"]
        if args.cached
        else resolve()
    )
    kits = build(p)
    summary = {
        name: export(a)
        for name, a in kits.items()
        if not args.axis or name == "Drive-" + args.axis
    }
    if args.promote:
        for name in kits:
            for suf in (".sc", ".step"):
                shutil.copyfile(
                    WORK / name / (name + suf), shop.target(name).with_suffix(suf)
                )
        meta = json.loads((WORK / "drives.json").read_bytes())
        meta.update(
            axes=summary,
            tool=shop.invoke("--version").strip(),
            sourcesCAD={
                str(f.relative_to(ROOT).as_posix()): digest(f)
                for f in (Path(__file__), OUT / "S1/Placement.csv", OUT / "BOM.csv")
            },
            accepted=False,
        )
        shop.sim.loop.write(OUT / "Mechanical-Checks.json", meta)


if __name__ == "__main__":
    main()
