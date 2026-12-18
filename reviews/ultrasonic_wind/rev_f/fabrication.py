"""Audit the Rev F vendor exports against the native KiCad 10 geometry."""

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from zipfile import ZipFile
import pcbnew as p
from wind_circuit import DEST, PROJECT, WORK, DNP


def catalog():
    """Record the SMT eligibility shown on each public part page, excluding stock."""
    with (DEST / "Catalog.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    report = []
    for row in rows:
        code = row["Code"]
        path = WORK / f"supplier-{code}.txt"
        s = path.read_text(encoding="utf-8")
        match = re.search(
            r"MFR.Part # (.+?) JLCPCB Part # (\w+) Package (.+?) Description", s
        )
        assert (
            match
            and match[1] == row["MPN"]
            and match[2] == code
            and match[3] == row["Package"]
        ), row
        assert "Assembly Type SMT Assembly PCBA Type Economic and Standard" in s
        report.append(
            [
                code,
                match[1],
                match[3],
                "SMT",
                "Economic and Standard",
                row["Source"],
                hashlib.sha256(path.read_bytes()).hexdigest(),
            ]
        )
    with (DEST / "Assembly-options.csv").open(
        "w", newline="", encoding="utf-8"
    ) as stream:
        csv.writer(stream).writerows(
            [
                [
                    "Code",
                    "Part",
                    "Package",
                    "Assembly",
                    "Service",
                    "Public page",
                    "Page text SHA256",
                ],
                *report,
            ]
        )


def flashes(s):
    """Parse explicit flashes in KiCad 10 absolute 4.6 mm Gerbers."""
    assert "%FSLAX46Y46*%" in s and "%MOMM*%" in s and "G36*" not in s
    coords = re.findall(r"X(-?\d+)Y(-?\d+)D03\*", s)
    assert len(coords) == s.count("D03*")
    return Counter((int(x), -int(y)) for x, y in coords)


def audit():
    """Fail on a stencil, drill, population or placement discrepancy before packaging."""
    board = p.LoadBoard(str(DEST / (PROJECT + ".kicad_pcb")))
    fps = {fp.GetReference(): fp for fp in board.GetFootprints()}

    logo = fps.pop("LOGO1")
    assert logo.IsExcludedFromBOM() and logo.IsExcludedFromPosFiles()
    assert not list(logo.Pads()) and all(
        i.GetLayer() == p.B_SilkS for i in logo.GraphicalItems()
    )
    assert {
        i.GetShownText(True) for i in logo.GraphicalItems() if isinstance(i, p.PCB_TEXT)
    } == {"BLUE DOG", "W1  /  REV F"}

    def table(name):
        with (DEST / name).open(encoding="utf-8-sig") as stream:
            return list(csv.DictReader(stream))

    codes = {r["Code"]: r["Part"] for r in table("Assembly-options.csv")}
    bom = table("JLC-BOM.csv")
    assert len(codes) == len(bom) == 26
    refs = []
    for row in bom:
        assert codes[row["LCSC Part #"]] == row["Comment"]
        refs.extend(row["Designator"].split(","))
    assert len(refs) == len(set(refs)) == 104
    assert set(refs) == {r for r in fps if not r.startswith(("J", "TP"))} - DNP - {
        "SWD1"
    }
    cpl = table("JLC-CPL.csv")
    assert Counter(r["Designator"] for r in cpl) == Counter(refs)
    for r in cpl:
        fp = fps[r["Designator"]]
        assert not fp.IsFlipped() and r["Layer"] == "Top"
        pos = fp.GetPosition()
        assert abs(float(r["Mid X"]) - p.ToMM(pos.x)) < 0.00001
        assert abs(float(r["Mid Y"]) + p.ToMM(pos.y)) < 0.00001
        assert (float(r["Rotation"]) - fp.GetOrientationDegrees()) % 360 == 0
    with ZipFile(DEST / "JLC-Gerbers.zip") as z:
        assert z.testzip() is None and len(z.namelist()) == 11
        files = {k.split(".")[-1]: z.read(k).decode() for k in z.namelist()}
    assert set(files) == set("gtl gbl g1 g2 gto gbo gts gbs gtp gm1 drl".split())
    assert "X100000000Y-95000000I-20000000J0D01*" in files["gm1"]
    assert "X140000000Y-95000000I20000000J0D01*" in files["gm1"]
    assert files["gbo"].count("G36*") >= 2

    def xy(obj):
        v = obj.GetPosition()
        return v.x, v.y

    for ext, layer, count in [
        ("gtp", p.F_Paste, 333),
        ("gts", p.F_Mask, 417),
        ("gbs", p.B_Mask, 18),
    ]:
        expected = Counter(
            xy(pad) for fp in fps.values() for pad in fp.Pads() if pad.IsOnLayer(layer)
        )
        assert len(expected) == count
        assert flashes(files[ext]) == expected, ext
    drill = files["drl"].replace("\r", "")
    assert "METRIC" in drill and "T1C0.200" in drill and "T2C0.800" in drill
    vias = [a for a in board.GetTracks() if isinstance(a, p.PCB_VIA)]
    assert all(
        a.GetDrillValue() == 200000 and a.GetWidth(p.F_Cu) == 450000 for a in vias
    )
    contacts = [pad for fp in fps.values() for pad in fp.Pads() if pad.GetDrillSize().x]
    assert len(contacts) == 12 and all(a.GetDrillSize().x == 800000 for a in contacts)
    for tool, items in [(1, vias), (2, contacts)]:
        text = drill.split(f"\nT{tool}\n")[1].split("\nT")[0]
        actual = Counter(
            (round(float(x) * 1e6), round(-float(y) * 1e6))
            for x, y in re.findall(r"X([\d.-]+)Y([\d.-]+)", text)
        )
        expected = Counter(tuple(round(v, -3) for v in xy(item)) for item in items)
        assert actual == expected, (
            len(actual),
            len(expected),
            list((actual - expected))[:5],
            list((expected - actual))[:5],
        )
    names = [
        "JLC-Gerbers.zip",
        "JLC-BOM.csv",
        "JLC-CPL.csv",
        "Pin-one.csv",
        "Assembly-options.csv",
        "Checks.json",
        PROJECT + ".kicad_pcb",
        PROJECT + ".kicad_sch",
    ]
    report = dict(
        status="Local export checks only. Supplier orientation, availability and first article pending.",
        codes=len(codes),
        placements=len(cpl),
        paste=333,
        maskTop=417,
        maskBottom=18,
        vias=len(vias),
        platedWireHoles=12,
        sha256={n: hashlib.sha256((DEST / n).read_bytes()).hexdigest() for n in names},
    )
    (DEST / "Fabrication.json").write_text(json.dumps(report, indent=2) + "\n")
    print({k: v for k, v in report.items() if k != "sha256"})


if __name__ == "__main__":
    if "--catalog" in sys.argv:
        catalog()
    audit()
