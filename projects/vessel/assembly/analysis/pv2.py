"""PV2 primary deck fit, H1 coordinates in metres and SolidCraft exchange in mm."""

from math import isclose
import subprocess
from sysml_python import execution_session
from . import deck_cells, integrated as sim, solar

CAD = sim.CAD / "PV2"


def design(model):
    """Reject incompatible cell cuts, hot input dropout or overhanging lanes."""
    p, c, d, _ = deck_cells.design()
    fit = deck_cells.layout(d, True)
    a = {
        k: model.eval("BlueDogScience::vessel.deckSolar." + k)
        for k in "arrayId peakW thicknessM cellsInSeries parallelStrings".split()
    }
    hot = fit["sectionV"] * d.hotFraction - d.blockingV
    if (
        a["arrayId"] != "PV2"
        or a["cellsInSeries"] != fit["cells"]
        or a["parallelStrings"] != 2 * d.perSide
        or not isclose(a["peakW"], fit["arrayW"])
        or hot <= d.minimumInputV
        or fit["sectionV"] > d.maximumInputV
        or a["thicknessM"] <= 0
    ):
        raise ValueError("Review PV2 cut, envelope or PD1 input range")
    g = solar.geometry(p, c)
    return a | dict(
        sectionM=d.sectionLengthM,
        widthM=d.sectionWidthM,
        perSide=d.perSide,
        aftM=c.deckCenterX - c.deckLength / 2,
        innerM=c.innerY,
        deckM=p["deck"],
        deckM2=g["deckM2"],
        edgeM=g["edgeM"],
        hotV=hot,
        effectiveW=a["peakW"]
        * (1 - d.blockingV / fit["sectionV"])
        * c.derating
        * c.conversion,
    )


def commands(a, d):
    """Lay up the PV2 trial using model cut width, length, pitch and section margins.

    Stack from deck in mm: 1.15 carrier, 0.20 adhesive, 0.05 buried circuit,
    0.18 silicon, 0.42 clear face. Edge lands reserve three external bypass
    connections, with no claim that a diode fits a flat encapsulated seam.
    """
    fit = deck_cells.layout(d, True)
    length, width, blade, gap, end, edge = [
        1000 * v
        for v in (
            d.sectionLengthM,
            d.sectionWidthM,
            d.narrowWidthM,
            d.gapM,
            fit["endM"],
            fit["edgeM"],
        )
    ]
    n = a["cellsInSeries"]
    if abs(a["thicknessM"] - 0.002) > 1e-9 or edge < 2.5 or end < 2.0 or n != 12:
        raise ValueError("Review PV2 laminate, seal lands and bypass takeoffs")
    cards = {
        "PV2 support trial": (1.02, "#1b455a", 1.0),
        "PV2 adhesive film": (1.12, "#426889", 1.0),
        "PV2 patterned flex effective": (2.9, "#203c5b", 1.0),
        "PV2 silicon": (2.33, "#122c59", 1.0),
        "PV2 clear cover": (1.45, "#6492b4", 0.18),
        "PV2 copper": (8.96, "#ba7141", 1.0),
    }
    names = {key: [] for key in cards}

    def layer(key, suffix, dx, dy, dz, L, W, t):
        name = prefix + " " + suffix
        names[key].append(name)
        return dict(
            command="solid.box",
            params=dict(
                name=name,
                body_name=name,
                operation="new",
                corner=[round(x + dx, 8), round(y + dy, 8), round(z + dz, 8)],
                length=round(L, 8),
                width=round(W, 8),
                height=t,
            ),
        )

    for side, ys in (("Port", a["innerM"]), ("Starboard", -a["innerM"] - a["widthM"])):
        for i in range(a["perSide"]):
            x, y, z = 1000 * a["aftM"] + length * i, 1000 * ys, 1000 * a["deckM"]
            prefix = f"PV2 {side} {i + 1}"
            yield layer("PV2 support trial", "carrier", 0, 0, 0, length, width, 1.15)
            yield layer("PV2 adhesive film", "bond", 0, 0, 1.15, length, width, 0.2)
            yield layer(
                "PV2 patterned flex effective",
                "circuit",
                0,
                0,
                1.35,
                length,
                width,
                0.05,
            )
            for j in range(n):
                yield layer(
                    "PV2 silicon",
                    f"cut {j + 1:02d}",
                    end,
                    edge + j * (blade + gap),
                    1.4,
                    1000 * d.lengthM,
                    blade,
                    0.18,
                )
            for j in range(4):
                # Four taps define the three adjacent groups of four cells.
                yield layer(
                    "PV2 copper",
                    f"tap {j}",
                    0.25,
                    edge + 4 * j * (blade + gap) - 1.2,
                    1.4,
                    1.8,
                    2,
                    0.18,
                )
            yield layer("PV2 clear cover", "face", 0, 0, 1.58, length, width, 0.42)
    for key, (rho, color, opacity) in cards.items():
        yield dict(
            command="material.create",
            params=dict(name=key, density_g_cm3=rho, color=color, opacity=opacity),
        )
        yield dict(
            command="material.assign", params=dict(material=key, bodies=names[key])
        )
        yield dict(
            command="appearance.assign",
            params=dict(bodies=names[key], color=color, opacity=opacity),
        )


def verify(m, a, d, *, native):
    """Check every body and aggregate each removable section independently."""
    count = a["parallelStrings"]
    width = a["widthM"] * 1000
    length = a["sectionM"] * 1000
    groups = [[] for _ in range(count)]
    for b in m["bodies"]:
        x, y, _ = b["center_of_mass"]
        side = int(y < 0)
        i = int((x - a["aftM"] * 1000) // length)
        if i < 0 or i >= a["perSide"] or not b["closed"]:
            raise ValueError(b["name"])
        groups[i + side * a["perSide"]].append(b)
    volume = (
        length * width * 1.82
        + 12 * 1e6 * d.lengthM * d.narrowWidthM * 0.18
        + 4 * 1.8 * 2 * 0.18
    )
    for group in groups:
        if len(group) != 20 or not isclose(
            sum(b["volume_mm3"] for b in group), volume, rel_tol=1e-6
        ):
            raise ValueError("PV2 section material volume mismatch")
        if (
            native
            and sum(b["material"] == "PV2 silicon" for b in group) != a["cellsInSeries"]
        ):
            raise ValueError("PV2 silicon not allocated")
    return len(groups)


@execution_session()
def build(output=CAD):
    """Regenerate and reopen the native and STEP overlays before recording hashes."""
    a = design(sim.science.science_model())
    _, _, cut, _ = deck_cells.design()
    output.mkdir(exist_ok=True, parents=True)
    path = solar.OUT / "pv2.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    sim.loop.write(path, dict(commands=list(commands(a, cut))))
    files = [output / "PV2.sc", output / "PV2.step"]
    subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(path),
            "--save",
            str(files[0]),
            "--out",
            str(files[1]),
        ],
        check=True,
        stdout=subprocess.PIPE,
    )
    for f in files:
        m = sim.chassis.measure(f)
        sections = verify(m, a, cut, native=f.suffix == ".sc")
    sim.loop.write(
        output / "comparison.json",
        dict(
            design=a,
            assemblies=sections,
            solids=m["body_count"],
            sha256={f.name: sim.hull_study.digest(f) for f in files},
            tool=subprocess.check_output(
                ["solidcraft-cli", "--version"], text=True
            ).strip(),
            runtime=sim.science.REVISION,
        ),
    )
    print(a)


if __name__ == "__main__":
    build()
