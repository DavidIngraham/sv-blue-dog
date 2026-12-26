"""Check fixed Rev E SolidCraft exports and compare flat-mirror acoustic gap trials."""

import csv
import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon

BASE = Path("projects/vessel/sensors/wind/cad/basis/W1E")


def check():
    """Check the CAD snapshot, physical stop surfaces and harness interfaces in mm."""
    record = json.loads((BASE / "W1E-Mast-Fit.json").read_text())
    assert (
        hashlib.sha256((BASE / "W1E_Wind.kicad_pcb").read_bytes()).hexdigest()
        == record["pcbSha256"]
    )
    with ZipFile(BASE / "W1E-Masthead.sc") as z:
        assert z.testzip() is None
        cfg = json.loads(z.read("document.json"))["configs"]
        assert cfg["active"] == "29 mm" and {q["name"] for q in cfg["rows"]} == {
            "29 mm",
            "24 mm",
        }
    with (BASE / "Pads.csv").open() as stream:
        holes = [
            [round(float(q["X mm"]) - 20, 4), round(20 - float(q["Y mm"]), 4), 0.8]
            for q in csv.DictReader(stream)
            if q["Contact"].startswith("J")
        ]
    assert len(holes) == 12 and sorted(holes + [[0, 0, 40]]) == sorted(
        record["bores"]["Rev E PCB"]
    )
    for body, sizes in {
        "Unibody": [43, 40.6, 11.3, 11.3, 11.3, 11.3, 2.5, 5.6],
        "Hollow tie": [3.6, 3.6, 1.8, 2.4],
        "Reflector and foot": [42, 14, 2.5, 8, 10],
        "Compression sleeve": [3, 2.45],
    }.items():
        assert set(sizes) == {q[-1] for q in record["bores"][body]}
    for label, row in record["cases"].items():
        g = int(label)
        p = row["inputs"]
        b = row["zBounds"]
        assert not row["issues"] and row["intersections"] == row["unchecked"] == 0
        assert (
            row["closed"] == row["checked"] == 144 and row["componentEnvelopes"] == 104
        )
        step = (BASE / f"W1E-Mast-{g}.step").read_bytes()
        assert step.count(b"MANIFOLD_SOLID_BREP") == 144 and b"END-ISO-10303-21" in step
        assert p["gap"] == g and b["Compression sleeve"] == [-g, 0]
        assert b["Reflector and foot"] == [-g - 20, -g] and b["Unibody"][0] == 0
        assert b["Hollow tie"] == [-g - 3.25, 6.75] and p["flareOD"] > p["seatBore"]
        assert (
            b["Cable anchor"][0]
            < b["Jacket crimp"][0]
            < b["Jacket crimp"][1]
            < b["Jacketed cable"][1]
        )
        assert (
            b["Anchor neck"][0] == b["Flex tail"][1]
            and b["Anchor neck"][1] == b["Cable anchor"][0]
        )
        assert b["Seal bead"] == [19.2, 19.6] and b["Lap seal"] == [18.4, 19.2]
        assert math.hypot(0.34, 0.34) + 0.30 < p["wireID"] / 2
        print(g, "mm CAD snapshot passed")
    return record["cases"]["29"]["inputs"]


def compare(p):
    """Use the existing 40 kHz Rev E study assumptions and an extra 1 degree tilt case."""
    chord = p["pitchR"] * math.sqrt(2)
    rows = []
    for g in [20, 22, 23, 24, 25, 27, 28, 29, 33]:
        ray = math.degrees(math.atan(chord / (2 * g)))
        stressed = math.atan((chord + 1) / (2 * (g - 1)))
        path = math.hypot(chord, 2 * g)
        arrival = path / 0.343
        cant = math.radians(5)
        angle = math.degrees(
            math.acos(
                math.cos(stressed) * math.cos(cant)
                + math.sin(stressed) * math.sin(cant) / math.sqrt(2)
            )
        )
        rows.append(
            [
                g,
                ray,
                math.degrees(stressed),
                2 * (math.degrees(stressed) + 1),
                angle,
                path,
                arrival,
                (math.hypot(chord, 2 * g + 8) - path) / 0.343,
                arrival - 200,
                arrival - 125,
                arrival - 100,
            ]
        )
    with (BASE / "W1E-Mast-Gaps.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "Gap mm",
                "Ray deg",
                "Stressed deg",
                "Full beam needed incl 1 deg tilt",
                "Stressed with 5 deg inward cant",
                "Path mm",
                "Arrival us",
                "Shift for +4 mm us",
                "After 8 cycles us",
                "After 5 cycles us",
                "After 4 cycles us",
            ]
        )
        w.writerows([[round(x, 4) for x in row] for row in rows])
    assert rows[3][3] < 54 and rows[3][2] > 22.5 and rows[7][2] < 22.5


def draw(p):
    """Illustrate the checked nominal stack and enlarged captive cable exit."""
    ink = "#15344a"
    pale = "#d7e6ec"
    metal = "#95aab8"
    teal = "#138f88"
    gold = "#ea8a38"
    dark = "#334655"
    fig = plt.figure(figsize=(13, 8), facecolor="white")

    def text(x, y, s, size=10, c=ink):
        fig.text(x, y, s, color=c, weight="bold", fontsize=size)

    text(0.045, 0.93, "W1   /   REV E      •      Fixed masthead assembly", 19)
    text(
        0.046,
        0.88,
        "29 mm BUILD     /     AXIAL SECTION     /     DIMENSIONS IN mm     /     SEALING AND RETENTION TRIAL",
        10,
        teal,
    )
    left = fig.add_axes([0.025, 0.086, 0.5, 0.76])
    right = fig.add_axes([0.53, 0.155, 0.44, 0.61])

    def box(x, z, w, h, c):
        ax.add_patch(Rectangle((x, z), w, h, fc=c, ec=ink, lw=0.6))

    def tube(d, b, z, h, c):
        for x in [-d / 2, b / 2]:
            box(x, z, (d - b) / 2, h, c)

    def note(x, z, X, Z, s):
        ax.plot([x, X - 2, X], [z, Z, Z], lw=0.7, c=ink)
        ax.text(X + 0.6, Z, s, fontsize=9.5, va="center", color=ink)

    g = p["gap"]
    for ax in (left, right):
        ax.axis("off")
        ax.set_aspect("equal")
        if ax is left:
            ax.set(xlim=(-29, 65), ylim=(-67, 30))
        else:
            ax.set(xlim=(-11, 32), ylim=(-52, -26))
        tube(42, 2.5, -g - 2, 2, metal)
        tube(14, 2.5, -g - 3, 1, metal)
        tube(14, 10, -g - 16, 13, metal)
        tube(14, 8, -g - 20, 4, metal)
        tube(3, 2.45, -g, g, metal)
        tube(2.4, 1.8, -g - 3, g + 9.5, gold)
        tube(3.6, 1.8, -g - 3.25, 0.25, gold)
        box(-5, -g - 16, 10, 12.75, teal)
        tube(10, 3.6, -g - 3.25, 0.25, teal)
        box(-4, -g - 20, 8, 4, teal)
        ax.add_patch(
            Polygon(
                [(-5, -g - 20), (5, -g - 20), (2.8, -g - 33), (-2.8, -g - 33)],
                fc=dark,
                ec=ink,
            )
        )
        box(-2, -g - 36, 4, 29, dark)
        tube(6.6, 4, -g - 14, 5, gold)
        box(-0.9, -g - 3.25, 1.8, 1.5, teal)
        if ax is left:
            tube(43, 2.5, 0, 6.5, pale)
            tube(43, 5.6, 6.5, 2, pale)
            tube(43, 40.6, 8.5, 10.7, pale)
            tube(43, 40.6, 19.2, 0.4, teal)
            box(-21.5, 19.6, 43, 1.5, pale)
            tube(39.8, 38.4, 18.4, 1.2, pale)
            tube(40.6, 39.8, 18.4, 0.8, teal)
            box(-20, 14.5, 40, 1.6, dark)
            for x in [-15, 15]:
                box(x - 5.65, 0, 11.3, 8.5, teal)
                box(x - 5.5, 0, 11, 8.5, dark)
                box(x - 5, 0, 10, 7, metal)
                box(x - 2.5, 7, 5, 1.5, teal)
            box(-2.8, 6.5, 5.6, 2, teal)
            tube(3.6, 1.8, 6.5, 0.25, gold)
            box(-0.9, 5.25, 1.8, 1.5, teal)
            ax.annotate(
                "",
                xy=(-25, 0),
                xytext=(-25, -29),
                arrowprops=dict(arrowstyle="<->", color=teal),
            )
            ax.text(
                -25,
                -14.5,
                "29",
                ha="center",
                va="center",
                weight="bold",
                color=teal,
                bbox=dict(fc="white", ec="none"),
            )
            ax.text(0, 24, "Ø43", ha="center", color=teal, weight="bold")
            for t in [
                (20, 19.2, 26, 22, "Bonded lap seal"),
                (19, 15, 26, 15, "Ø40 PCB"),
                (15, 5, 26, 7, "Sealed boot"),
                (1.8, 6.5, 26, 1, "Upper head"),
                (1.5, -13, 26, -13, "Ø3 spacer"),
                (20, -30, 26, -29, "Ø42 reflector"),
                (7, -45, 26, -43, "Ø14 clamp land"),
                (4, -55, 26, -54, "Flex boot"),
                (2, -64, 26, -64, "Ø4 cable"),
            ]:
                note(*t)
        else:
            for t in [
                (1.5, -29.8, 10, -28, "One-piece foot"),
                (1.8, -32.1, 10, -31.5, "Formed head"),
                (3.5, -34.8, 10, -35, "Keyed backfill"),
                (3.3, -40, 10, -39.5, "Jacket crimp"),
                (6, -46.5, 10, -45.5, "Retaining shoulder"),
                (4, -50, 10, -50, "Flexible tail"),
            ]:
                note(*t)
        for x in [-0.34, 0.34]:
            box(x - 0.3, -g - 7, 0.6, g + 17, "#f9d79a")
    text(0.539, 0.79, "Below the mirror   /   cable exit", 13)
    text(0.54, 0.18, "The tie captures the reflector. The sleeve sets the gap.", 10)
    text(0.54, 0.132, "The jacket crimp bears on the captured potting plug.", 10)
    text(
        0.045,
        0.042,
        "TEAL   •   SEALANT OR POTTING      /      ORANGE   •   RETAINERS      /      VERIFY SWAGE, SEALS AND CABLE PULL ON HARDWARE",
        9,
        teal,
    )
    for fmt in ["png", "pdf"]:
        fig.savefig(BASE / ("W1E-Mast-Section." + fmt), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    parameters = check()
    compare(parameters)
    draw(parameters)
