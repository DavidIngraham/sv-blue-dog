"""SolidCraft fit models and mass comparison for the SC-01 sealed keel trade.

Run with an output directory. Native design inputs are SI. CAD and envelope
checks use mm. Displacement solids are never charged as solid fabrication.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy.interpolate import PchipInterpolator
from . import chassis, science_hull as hull
from ..science import science_model

LENGTHS = """rootZ shoeZ rootAft rootFore shoeAft shoeFore rootEngagement shoeEngagement
keyLength keyWidth wall gap pin bore sleeve plug splitTravel capGauge probeX probeZ
probeLength probeDiameter tailTop tailEnd tailSeat tailWidth bondBand extraWidth""".split()
VALUES = "laminateDensity hardwareDensity fittingsKg replacedLidKg netTargetKg probeKg coreChordRatio".split()


def inputs():
    """Read the H1 parent and the two-joint sensitivity from one native load."""
    p, source = hull.baseline()
    model = science_model()
    d = {
        k: float(model.eval("BlueDogKeels::trial." + k)) * (1000 if k in LENGTHS else 1)
        for k in LENGTHS + VALUES
    }
    for k in ("gravity", "transverseFactor"):
        d[k] = float(model.eval("BlueDogFairing::comparison." + k))
    return p, chassis.inputs(), hull.evaluate(p), d, source


def section_lines(r):
    """Return H1 stern x, bow x and overall width vs z in millimetres."""
    st = np.array(r["stationsM"]) * 1000
    return PchipInterpolator(st[:, 0], st[:, 1:], extrapolate=False)


def core(p, r, d):
    """Size a continuous dense insert inside the transferable shoe.

    Shrink the H1 toe chord about its area centroid. Solve the transverse
    scale for the requested core mass. Check the remaining lateral stock at
    the sampled skin. Axis clearances are not cured laminate thicknesses.
    """
    lines = section_lines(r)
    margin = p["clearance"] * 1000
    low = lines.x[0] + margin
    high = d["shoeZ"] - margin
    if high <= low:
        raise ValueError("No ballast height")
    z, w = hull.gauss(low, high, 48)
    a, b, width = lines(z).T
    x = a + (b - a) * hull.XC
    ratio = d["coreChordRatio"]
    if not 0 < ratio < 1:
        raise ValueError("Invalid core chord")
    chord = (b - a) * ratio
    dv = chord * width * hull.CP * w
    scale = p["ballastKg"] * 1e9 / (p["ballastDensity"] * dv.sum())
    t = np.linspace(0, 5, 401)
    u, v = hull.plan(t).T
    probe = chassis.sections(r)
    sections = []
    space = []
    for level in np.linspace(low, high, 41):
        a, b, width = lines(level)
        x0 = a + (b - a) * (1 - ratio) * hull.XC
        x1 = x0 + ratio * (b - a)
        space.append(np.min(probe(x0 + u * (x1 - x0), level) - v * scale * width / 2))
        sections.append([level, x0, x1, width * scale])
    if not np.isfinite(scale) or min(space) < d["wall"]:
        raise ValueError("Insufficient ballast shoe clearance")
    return dict(
        cgMm=[x @ dv / dv.sum(), 0, z @ dv / dv.sum()],
        sideStockMm=min(space),
        rows=sections[::10],
    )


def joints(d, r):
    """Check joint packaging and return one entry per independently locked key."""
    width = chassis.sections(r)
    a, b, t = d["keyLength"], d["keyWidth"], d["wall"]
    if (
        not 0 < d["pin"] < d["bore"] < d["sleeve"] < min(a, b) - 2 * t
        or min(t, d["gap"], d["plug"]) <= 0
    ):
        raise ValueError("Invalid key or pin stack")
    if (
        not d["shoeZ"] + d["shoeEngagement"] + d["gap"] + t
        < d["rootZ"] - d["rootEngagement"] - d["gap"] - t
    ):
        raise ValueError("Opposed sockets overlap")
    out = []
    for end, sign in [("root", -1), ("shoe", 1)]:
        depth = d[end + "Engagement"]
        z = d[end + "Z"]
        if depth >= d["splitTravel"] or depth < 3 * d["sleeve"]:
            raise ValueError("Insufficient withdrawal or edge distance")
        for side in ["Aft", "Fore"]:
            x = d[end + side]
            xx, zz = np.meshgrid(
                x + np.linspace(-1, 1, 11) * (a / 2 + t + d["gap"]),
                np.linspace(z, z + sign * (depth + d["gap"] + t), 11),
            )
            stock = width(xx.ravel(), zz.ravel()).min() - b / 2 - t - d["gap"]
            h = z + sign * depth / 2
            pinHalf = width(x, h) - d["plug"]
            if (
                not np.isfinite(stock)
                or stock <= d["plug"]
                or pinHalf <= b / 2 + t + d["gap"]
            ):
                raise ValueError("Socket breaks skin")
            out.append(
                dict(
                    name=end + side,
                    x=x,
                    z=z,
                    sign=sign,
                    h=h,
                    pinHalf=pinHalf,
                    depth=depth,
                    sideMm=stock,
                )
            )
    if (
        d["tailTop"] - d["probeZ"] <= d["probeLength"]
        or d["tailWidth"] <= d["probeDiameter"] + 2 * t
        or d["tailSeat"] >= d["rootAft"] - a / 2 - t
    ):
        raise ValueError("Tail envelope")
    return out


class Assembly:
    """Build native timelines, keeping displacement, mechanism and wet lab separate."""

    def __init__(self, d):
        self.ops = []
        self.groups = {}
        for name, k in [
            ("Kpin", "pin"),
            ("Kbore", "bore"),
            ("Kprobe", "probeDiameter"),
        ]:
            self.add("parameters.add", name=name, expression=f"{d[k]} mm")

    def add(self, command, **params):
        """Append one command in SolidCraft execution order."""
        self.ops.append(dict(command=command, params=params))

    def part(self, name, group, target):
        """Track every named new body independently from its cutting tools."""
        if target:
            return dict(name=name, operation="cut", targets=[target])
        self.groups.setdefault(group, []).append(name)
        return dict(name=name, body_name=name, operation="new")

    def box(self, name, x, y, z, size, group=None, target=None):
        """Place a box using its minimum coordinates."""
        self.add(
            "solid.box",
            corner=[x, y, z],
            length=size[0],
            width=size[1],
            height=size[2],
            **self.part(name, group, target),
        )

    def rod(self, name, base, dia, length, group=None, target=None, axis="Y"):
        """Place a positive-axis cylinder or cut the indicated target."""
        self.add(
            "solid.cylinder",
            base=base,
            axis=axis,
            diameter=dia,
            height=length,
            **self.part(name, group, target),
        )

    def skin(self, name, rows, group):
        """Loft closed, fully constrained H1 waterlines in increasing z."""
        sections = []
        for i, (z, a, b, w) in enumerate(rows):
            label = f"{name} line {i}"
            self.add("sketch.create", name=label, plane="XY", offset=float(z))
            for side in (1, -1):
                pts = [
                    [
                        f"{a + (b - a) * x:.10f} mm + 0*Kpin",
                        f"{w * side * y / 2:.10f} mm + 0*Kpin",
                    ]
                    for x, y in hull.CONTROL
                ]
                self.add(
                    "sketch.spline.control_knots",
                    points=pts,
                    degree=3,
                    knots=hull.KNOTS.tolist(),
                )
            self.add("sketch.solve")
            self.add("sketch.finish")
            sections.append(dict(sketch=label))
        self.add("solid.loft", sections=sections, **self.part(name, group, None))

    def hardware(self, j, d, detail):
        """Hollow key with cross tube, blind receiver and transverse pin."""
        x, z, s, h, l, e, n = (
            j[k] for k in ("x", "z", "sign", "h", "pinHalf", "depth", "name")
        )
        a, b, t, g = d["keyLength"], d["keyWidth"], d["wall"], d["gap"]
        key = n + " key"
        sleeve = n + " bridge"
        lo = min(z, z + s * e)
        self.box(key, x - a / 2, -b / 2, lo, [a, b, e], "key")
        self.box(
            n + " hollow",
            x - a / 2 + t,
            -b / 2 + t,
            lo + t,
            [a - 2 * t, b - 2 * t, e - 2 * t],
            target=key,
        )
        self.rod(n + " key passage", [x, -b / 2 - 1, h], d["sleeve"], b + 2, target=key)
        self.rod(sleeve, [x, -b / 2, h], d["sleeve"], b, "key")
        self.rod(n + " bush bore", [x, -b / 2 - 1, h], "Kbore", b + 2, target=sleeve)
        self.rod(n + " lock", [x, -l, h], "Kpin", 2 * l, "metal")
        start = min(z, z + s * (e + g))
        mouth = [x - a / 2 - g, -b / 2 - g, start - (1 if s > 0 else 0)]
        size = [a + 2 * g, b + 2 * g, e + g + 1]
        if not detail:
            self.box(n + " wet recess", *mouth, size, target="Sealed blade")
            self.rod(
                n + " wet passage",
                [x, -2 * l, h],
                "Kbore",
                4 * l,
                target="Sealed blade",
            )
            return
        socket = n + " socket"
        self.box(
            socket,
            x - a / 2 - g - t,
            -b / 2 - g - t,
            start - (t if s < 0 else 0),
            [a + 2 * (g + t), b + 2 * (g + t), e + g + t],
            "socket",
        )
        self.box(n + " inside", *mouth, size, target=socket)
        self.rod(
            n + " transverse sleeve seat", [x, -l, h], d["sleeve"], 2 * l, target=socket
        )
        for i, y in enumerate([-l, b / 2 + g]):
            length = l - b / 2 - g
            name = n + f" sleeve {i}"
            self.rod(name, [x, y, h], d["sleeve"], length, "socket")
            self.rod(name + " hole", [x, y - 1, h], "Kbore", length + 2, target=name)

    def tail(self, d):
        """External tapered aft fairing with a down-facing removable probe."""
        x = d["probeX"]
        z = d["probeZ"]
        y = d["tailWidth"] / 2
        a = d["tailEnd"]
        b = d["tailSeat"]
        pts = [(a, -2), (x - 18, -y), (b, -y), (b, y), (x - 18, y), (a, 2), (a, -2)]
        self.add("sketch.create", name="Tail section", plane="XY", offset=z)
        self.add(
            "sketch.line",
            points=[[f"{u} mm + 0*Kpin", f"{v} mm + 0*Kpin"] for u, v in pts],
        )
        self.add("sketch.solve")
        self.add("sketch.finish")
        self.add(
            "solid.extrude",
            distance=d["tailTop"] - z,
            **self.part("Lab cover", "tail", None),
        )
        self.rod(
            "Probe well",
            [x, 0, z - 1],
            "Kprobe + 1 mm",
            d["tailTop"] - z + 2,
            target="Lab cover",
            axis="Z",
        )
        self.rod(
            "Optical probe", [x, 0, z], "Kprobe", d["probeLength"], "optic", axis="Z"
        )

    def finish(self):
        """Colour the assembly and run the native interference check."""
        colors = dict(
            hull="#AEC4CB",
            blade="#236480",
            shoe="#CE8445",
            tail="#269884",
            optic="#54D8C9",
            key="#E4AB47",
            metal="#A45C43",
            socket="#4D7994",
            core="#787F8B",
            web="#376171",
        )
        for k, names in self.groups.items():
            self.add("appearance.assign", bodies=names, color=colors[k])
        self.add("inspect.interference")
        return self


def design(p, c, r, d, case):
    """K0 integral, K1 modular exterior, or K1-frame with internal load hardware."""
    if case == "K1-C1":
        # Substitute the closed hull floor for the five C1 lid pieces.
        cad = design(p, c, r, d, "K1-frame")
        _, fixture, groups, _ = chassis.commands(p, c, r)
        old = groups.pop("closure")
        first = next(
            i
            for i, t in enumerate(fixture)
            if t["params"].get("name") == old[0] + " section"
        )
        tail = next(
            i for i, t in enumerate(fixture) if t["command"] == "material.create"
        )
        retained = fixture[:first]
        for op in fixture[tail:-1]:
            bodies = op["params"].get("bodies")
            if bodies:
                op["params"]["bodies"] = [n for n in bodies if n not in old]
                if not op["params"]["bodies"]:
                    continue
            retained.append(op)
        cad.ops = retained + cad.ops
        cad.groups.update({"C1-" + k: v for k, v in groups.items()})
        return cad
    if case not in ("K0", "K1", "K2", "K1-frame"):
        raise ValueError("Unknown keel")
    cad = Assembly(d)
    lines = section_lines(r)
    root, shoe = d["rootZ"], d["shoeZ"]
    frame = case == "K1-frame"

    def body(name, start, end, group):
        z = np.unique(np.clip(np.r_[start, lines.x, end], start, end))
        rows = np.column_stack([z, lines(z)])
        if case == "K2" and group == "blade":
            u = (z - shoe) / (root - shoe)
            rows[:, 3] += d["extraWidth"] * np.sin(np.pi * u) ** 2
        cad.skin(name, rows, group)

    if frame:
        cad.skin("Dense insert", core(p, r, d)["rows"], "core")
        for k in ("rootAft", "rootFore"):
            cad.box(
                k + " floor tie",
                d[k] - d["wall"] / 2,
                -d["keyWidth"],
                root,
                [
                    d["wall"],
                    2 * d["keyWidth"],
                    (c["railBase"] - c["frameHeight"]) * 1000 - root,
                ],
                "web",
            )
    else:
        body("Closed hull", root, lines.x[-1], "hull")
        if case != "K0":
            body("Ballast shoe", lines.x[0], shoe, "shoe")
        body("Sealed blade", shoe if case != "K0" else lines.x[0], root, "blade")
        cad.box(
            "Tail flat",
            d["tailEnd"] - 1,
            -100,
            d["probeZ"],
            [d["tailSeat"] - d["tailEnd"] + 1, 200, d["tailTop"] - d["probeZ"]],
            target="Sealed blade",
        )
    if case != "K0":
        for j in joints(d, r):
            cad.hardware(j, d, frame)
    cad.tail(d)
    return cad.finish()


def build(out, case, cad):
    """Reopen both exchanges and reject unsolved sketches, clashes or volume errors."""
    path = out / (case + ".json")
    path.write_text(json.dumps(dict(commands=cad.ops)), encoding="utf8")
    sc = path.with_suffix(".sc")
    step = path.with_suffix(".step")
    proc = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(path),
            "--save",
            str(sc),
            "--out",
            str(step),
            "--out",
            str(path.with_suffix(".obj")),
            "--chord",
            "0.12",
            "--results",
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode:
        raise ValueError(proc.stderr[:700] + proc.stdout[-600:])
    checks = json.loads(proc.stdout)
    solves = [t for t in checks if "planar_dof" in t]
    if not solves or any(
        t["dof"] or t["profiles"] != 1 or t["status"] != "solved" for t in solves
    ):
        raise ValueError("Sketch constraint")
    clash = checks[-1]
    if any(
        clash[k] for k in ("count", "unchecked", "pairs_not_checked", "budget_exceeded")
    ):
        raise ValueError(str(clash)[:800])
    native = chassis.measure(sc)
    exchange = chassis.measure(step)
    volumes = {b["name"]: b["volume_mm3"] for b in native["bodies"]}
    if set(volumes) != set(sum(cad.groups.values(), [])) or clash["checked"] != len(
        volumes
    ):
        raise ValueError("Body inventory")
    if not np.allclose(
        sorted(volumes.values()),
        sorted(b["volume_mm3"] for b in exchange["bodies"]),
        rtol=1e-5,
    ):
        raise ValueError("STEP volume mismatch")
    return dict(
        bodies=len(volumes),
        sections=len(solves),
        clashes=clash["count"],
        groups=cad.groups,
        mm3=volumes,
    )


def main():
    """Export both variants and the internal detail assembly."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    out.mkdir(parents=True, exist_ok=True)
    p, c, r, d, source = inputs()
    slug = core(p, r, d)
    print("Core side clearance mm", slug["sideStockMm"], flush=True)
    results = {}
    for case in ("K1-frame", "K1-C1", "K0", "K1", "K2"):
        info = build(out, case, design(p, c, r, d, case))
        results[case] = info
        print(case, info["bodies"], info["sections"], info["clashes"], flush=True)
        (out / "cases.json").write_text(json.dumps(results, indent=2), encoding="utf8")


if __name__ == "__main__":
    main()
