"""Check F3 comparison exports against the original receiver and package for review.

Run after KiCad checks, XML, position and Gerber exports. All outputs are local
and intended for inspection before committing to any board order.
"""

import csv
import json
import re
from xml.etree import ElementTree as ET
import zipfile
from .prepare import ROOT, OUT, digest

BOARD = ROOT / "projects/vessel/sensors/ais/cad/foil"
WORK = OUT.parent / "folded"


def topology(name):
    """Return exact pin groups and component values for a KiCad XML netlist."""
    xml = ET.parse(WORK / (name + ".xml"))
    return (
        sorted(
            sorted((n.get("ref"), n.get("pin")) for n in group.findall("node"))
            for group in xml.findall("nets/net")
        ),
        {c.get("ref"): c.findtext("value") for c in xml.findall("components/comp")},
    )


def main():
    """Validate the selected hand-fit parts, paste apertures and physical outline."""
    assert topology("F2") == topology("F3")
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
    reflow = {k for row in rows[1:] for k in row[0].split()}
    paste = WORK / "F3-paste/Foil_AIS-F_Paste.gtp"
    assert (
        len(reflow) == 36
        and set(re.findall(r"TO.C,([A-Z]+[0-9]+)", paste.read_text())) == reflow
    )
    with (BOARD / "positions.csv").open(newline="") as f:
        positions = list(csv.reader(f))
    selected = [row for row in positions[1:] if row[0] in reflow]
    assert len(selected) == 36 and {row[0] for row in selected} == reflow
    with (BOARD / "reflow.csv").open("w", newline="") as f:
        csv.writer(f).writerows([positions[0], *selected])
    report = json.loads((OUT.parent / "em/transfer.json").read_text())
    setting = report["results"]["board-150"]["parts"]
    with (BOARD / "F3-BOM.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)
        for ref, value in zip(["L9", "L7", "L8"], setting, strict=True):
            writer.writerow(
                [
                    ref,
                    1,
                    f"{abs(value):g} " + ("nH" if value > 0 else "pF")
                    if value
                    else "DNP",
                    "0603 simulated trial only",
                    "hand after measurement",
                ]
            )
        writer.writerows(
            [
                ["AE1", 2, "HA.10.A", "Two springs per board", "hand"],
                [
                    "J2",
                    1,
                    "2x10 male header",
                    "2 mm right angle THT (check sample)",
                    "hand",
                ],
                [
                    "SH1",
                    1,
                    "Shield_RX",
                    "custom formed tin-plated sheet",
                    "optional hand",
                ],
                [
                    "SH2",
                    1,
                    "Shield_PS",
                    "custom formed tin-plated sheet",
                    "optional hand",
                ],
                [
                    "CP1",
                    1,
                    "Foil return",
                    "12 mm copper strip with 3 mm neck",
                    "leave open on first build",
                ],
            ]
        )
    fab = WORK / "F3-fab"
    mask = (fab / "Foil_AIS-B_Mask.gbs").read_text()
    assert "4.000000X1.300000" in mask and "X91500000Y-564750000D03" in mask
    assert set(
        re.findall(r"X(\d+)Y-(\d+)D0[12]", (fab / "Foil_AIS-Edge_Cuts.gm1").read_text())
    ) == {(str(x * 1000000), str(y * 1000000)) for x in (88, 112) for y in (416, 566)}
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
        archive = BOARD / f"F3-{name}.zip"
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for file in files:
                z.write(file, file.name)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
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
        "F2/F3 topology identical, 36 reflow parts, CP1 mask and 24 x 150 mm outline verified."
    )


if __name__ == "__main__":
    main()
