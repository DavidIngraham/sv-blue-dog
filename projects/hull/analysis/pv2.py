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


def commands(a):
    """Return independent section envelopes for both removable lanes in hull axes."""
    for side, y in (("Port", a["innerM"]), ("Starboard", -a["innerM"] - a["widthM"])):
        for i in range(a["perSide"]):
            name = f"PV2 {side} {i + 1}"
            yield dict(
                command="solid.box",
                params=dict(
                    name=name,
                    body_name=name,
                    operation="new",
                    corner=[
                        round(v * 1000, 8)
                        for v in (a["aftM"] + i * a["sectionM"], y, a["deckM"])
                    ],
                    length=1000 * a["sectionM"],
                    width=1000 * a["widthM"],
                    height=1000 * a["thicknessM"],
                ),
            )


@execution_session()
def build():
    """Regenerate and reopen the native and STEP overlays before recording hashes."""
    a = design(sim.science.science_model())
    CAD.mkdir(exist_ok=True)
    path = solar.OUT / "pv2.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    sim.loop.write(path, dict(commands=list(commands(a))))
    files = [CAD / "PV2.sc", CAD / "PV2.step"]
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
        if m["body_count"] != a["parallelStrings"] or not all(
            isclose(
                b["volume_mm3"],
                1e9 * a["sectionM"] * a["widthM"] * a["thicknessM"],
                rel_tol=1e-6,
            )
            for b in m["bodies"]
        ):
            raise ValueError(f)
    sim.loop.write(
        CAD / "comparison.json",
        dict(
            design=a,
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
