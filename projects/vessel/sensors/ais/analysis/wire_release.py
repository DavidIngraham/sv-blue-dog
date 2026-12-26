"""Check W3 comparison exports against the original receiver and package for review.

Run after KiCad checks, XML, position and Gerber exports. All outputs are local
and intended for inspection before committing to any board order.
"""

import csv
import shutil
import re
from xml.etree import ElementTree as ET
import zipfile
from .prepare import ROOT, OUT, digest

BOARD = ROOT / "projects/vessel/sensors/ais/cad/wire"
WORK = OUT.parent / "wire"


def topology(name):
    """Return exact pin groups and component values for a KiCad XML netlist."""
    xml = ET.parse((WORK if name == "W3" else WORK.parent / "folded") / (name + ".xml"))
    return (
        sorted(
            sorted((n.get("ref"), n.get("pin")) for n in group.findall("node"))
            for group in xml.findall("nets/net")
        ),
        {c.get("ref"): c.findtext("value") for c in xml.findall("components/comp")},
    )


def main():
    """Validate the selected hand-fit parts, paste apertures and physical outline."""

    def shared(name):
        groups, values = topology(name)
        exclude = {"AE1", "J1", "T1"}
        return sorted(
            filter(
                bool,
                [[pin for pin in group if pin[0] not in exclude] for group in groups],
            )
        ), {k: v for k, v in values.items() if k not in exclude}

    assert shared("F3") == shared("W3")
    groups, _ = topology("W3")
    for pair in [
        [("J1", "1"), ("T1", "4")],
        [("J1", "2"), ("T1", "6")],
        [("L9", "1"), ("T1", "3")],
    ]:
        assert pair in groups
    assert any(("T1", "1") in g and ("L8", "2") in g for g in groups)
    drc = (BOARD / "drc.rpt").read_text()
    assert all(
        s in drc
        for s in (
            "0 DRC violations",
            "0 unconnected pads",
            "0 Footprint errors",
            "- None",
        )
    )
    assert "Errors 0  Warnings 0" in (BOARD / "erc.rpt").read_text()
    base = ROOT / "projects/vessel/sensors/ais/cad/wing/prototype/W1-BOM.csv"
    with base.open(newline="", encoding="utf-8-sig") as source:
        rows = [
            row[:5] for row in csv.reader(source) if row[4] in ("Assembly", "reflow")
        ]
    rows.append(["T1", 1, "ADT1-1+", "Mini-Circuits 1:1", "reflow"])
    reflow = {k for row in rows[1:] for k in row[0].split()}
    paste = WORK / "W3-paste/Wire_AIS-F_Paste.gtp"
    assert (
        len(reflow) == 37
        and set(re.findall(r"TO.C,([A-Z]+[0-9]+)", paste.read_text())) == reflow
    )
    with (BOARD / "positions.csv").open(newline="") as f:
        positions = list(csv.reader(f))
    selected = [row for row in positions[1:] if row[0] in reflow]
    assert len(selected) == 37 and {row[0] for row in selected} == reflow
    with (BOARD / "reflow.csv").open("w", newline="") as f:
        csv.writer(f).writerows([positions[0], *selected])
    with (BOARD / "W3-BOM.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerows(rows)
        writer.writerows(
            [
                ["L7 L9", 2, "0 ohm", "0603 trial links", "hand"],
                ["L8", 0, "DNP", "0603 shunt", "omit"],
                ["J1", 2, "C51000 O61", "1 mm arms", "hand"],
            ]
        )
        with (BOARD.parent / "foil/F3-BOM.csv").open() as source:
            writer.writerows(
                row for row in csv.reader(source) if row[0] in {"J2", "SH1", "SH2"}
            )
    fab = WORK / "W3-fab"
    drill = (fab / "Wire_AIS.drl").read_text()
    assert all(v in drill for v in ("C1.350", "X91.46Y-442.9", "X96.54Y-442.9"))
    assert set(
        re.findall(r"X(\d+)Y-(\d+)D0[12]", (fab / "Wire_AIS-Edge_Cuts.gm1").read_text())
    ) == {(str(x * 1000000), str(y * 1000000)) for x in (88, 112) for y in (441, 566)}
    for name, files in [
        ("bare", sorted(f for f in fab.iterdir() if f.suffix != ".gbrjob")),
        ("paste", [paste]),
    ]:
        if name == "bare":
            assert {f.suffix for f in files} == {
                ".gtl",
                ".gbl",
                ".gts",
                ".gbs",
                ".gto",
                ".gbo",
                ".gm1",
                ".drl",
            } and len(files) == 8
        archive = BOARD / f"W3-{name}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for file in files:
                z.write(file, file.name)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
    shutil.copyfile(WORK.parent / "bronze/results.json", BOARD / "bronze-results.json")
    with zipfile.ZipFile(BOARD / "W3-KiCad.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in [
            BOARD.parent / "BlueDog.kicad_sym",
            *BOARD.parent.glob("wing/Wing.pretty/*.kicad_mod"),
            *BOARD.parent.glob("wing/models/*.step"),
            *BOARD.glob("Wire.pretty/*.kicad_mod"),
            *BOARD.glob("Wire_AIS.kicad_*"),
            BOARD / "Wire.kicad_sym",
            BOARD / "ADT1.step",
            BOARD / "fp-lib-table",
            BOARD / "sym-lib-table",
        ]:
            if f.suffix != ".kicad_prl":
                z.write(f, f.relative_to(BOARD.parent))
    with zipfile.ZipFile(BOARD / "W3-KiCad.zip") as z:
        assert z.testzip() is None and "wire/Wire_AIS.kicad_pcb" in z.namelist()
    files = [
        f
        for f in BOARD.rglob("*")
        if f.is_file()
        and f.suffix not in (".kicad_prl", ".lck", ".md")
        and f.name != "SHA256.txt"
    ]
    (BOARD / "SHA256.txt").write_text(
        "".join(
            f"{digest(f)}  {f.relative_to(BOARD).as_posix()}\n" for f in sorted(files)
        )
    )
    print(
        "Shared receiver unchanged. W3 input, 37 reflow parts, J1 and 24 x 125 mm outline verified."
    )


if __name__ == "__main__":
    main()
