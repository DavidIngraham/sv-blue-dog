"""Check the N1 prototype's KiCad 10 outputs, then bundle local review files.

Run after exporting N1.xml, four copper gerbers, masks, silks, outline, drill,
top paste and positions. Fail on disagreement with the pin contract before
creating archives. The tests cover CAD consistency only.
"""

import csv
import hashlib
import json
from pathlib import Path
import re
import zipfile
import xml.etree.ElementTree as ET

D = Path("projects/vessel/sensors/ais/cad/n1")
W = Path("build/analysis/ais/node")
EXPECTED = """C15.1 C6.1 C7.1 C8.1 C9.1 L7.2 TP1.1 U1.21 U1.27 U1.3 U1.37 U2.6
C14.1 J2.1 U2.2 U2.3
C16.1 D1.1 R4.1 T1.3
C1.1 C17.1 R4.2
R1.1 TP5.1 U1.10
C10.1 TP4.1 U1.36
C5.1 L4.2 U1.23
R3.1 U1.12
TP3.1 U1.2
TP2.1 U1.1
R2.1 U1.11
C10.2 C11.2 C12.2 C13.2 C14.2 C15.2 C16.2 C17.2 C2.2 C4.2 C5.2 C6.2 C7.2 C8.2 C9.2 D1.2 J2.2 L2.2 R1.2 T1.1 TP6.1 U1.24 U1.39 U1.49 U2.1 U2.4 U2.5 U2.9 Y1.2 Y1.4
C1.2 L1.1
C2.1 L1.2 L2.1 L3.1
C3.1 L3.2
C3.2 C4.1 L4.1
J1.2 T1.6
J1.1 T1.4
J2.4 R3.2
J2.3 R2.2
L5.1 L6.2
U1.29 Y1.1
U1.28 Y1.3
C11.1 U1.41
C12.1 C13.1 L6.1 U1.40
L5.2 U1.38
L7.1 U2.7"""
CANDIDATES = {
    "U1": "ST STM32WL33CCV6A only - 169 MHz grade, 48 pin",
    "U2": "TI TPS62162DSGR fixed 3.3 V",
    "J2": "JST SM04B-GHS-TB(LF)(SN) horizontal 1.25 mm, GHR-04V-S mate",
    "T1": "Mini-Circuits ADT1-1+",
    "D1": "TI TPD1E01B04DPYT",
    "Y1": "Eaton E9X480081G09 48 MHz 8 pF, check trim and drift",
    "L1 L3": "Murata LQW18ANR12 series 120 nH high Q, verify SRF and Q",
    "L2": "Murata LQW18AN10N series high Q",
    "L4": "160 nH trial, LQW18ANR16 series or tune from adjacent values",
    "L5": "Murata LQW18ANR27J80D 270 nH, verify DCR and peak current",
    "L6": "TDK MLZ2012M100HT000 10 uH, check bias and ripple at 4 MHz",
    "L7": "Murata DFE252012P-2R2M=P2 2.2 uH shielded",
    "C1 C3": "C0G 8.2 pF +/-0.1 pF",
    "C2": "C0G 100 pF 2%",
    "C5": "C0G 3.0 pF +/-0.1 pF trial, reduce for parasitics",
    "C6 C8 C10 C13": "X7R 100 nF 10 V",
    "C7": "X7R 100 nF 10 V 0402",
    "C9 C12": "X5R 4.7 uF 10 V, check DC bias",
    "C11": "X7R 220 nF 10 V",
    "C14": "X5R 10 uF 16 V, check DC bias",
    "C15": "X5R 22 uF 10 V, check DC bias",
    "R1": "10 kohm 1% boot pull-down",
    "R4": "0 ohm removable RF link, Yageo RC0603JR-070RL",
    "R2 R3": "47 ohm 1% UART series",
}


def bundle(name, paths):
    """Create a flat fab ZIP or preserve local libraries for KiCad."""
    with zipfile.ZipFile(D / name, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(paths):
            if f.name == "fp-lib-table":
                logo = D.parents[3] / "libraries/kicad/BlueDog.pretty/BlueDog_18mm.kicad_mod"
                z.write(logo, logo.relative_to(D.parents[1]))
                swd = logo.with_name("SWD_Pogo_6.kicad_mod")
                z.write(swd, swd.relative_to(D.parents[1]))
                z.writestr(
                    f.name,
                    f.read_text().replace("../../../../../../libraries/kicad/BlueDog.pretty", "BlueDog.pretty"),
                )
            else:
                z.write(f, f.relative_to(D) if f.is_relative_to(D) else f.name)
    with zipfile.ZipFile(D / name) as z:
        assert z.testzip() is None


def main():
    """Check all connected pin groups and compare assembly, paste and fab references."""
    xml = ET.parse(W / "N1.xml")
    groups = [
        frozenset(n.get("ref") + "." + n.get("pin") for n in net.findall("node"))
        for net in xml.findall("nets/net")
    ]
    assert {g for g in groups if len(g) > 1} == {
        frozenset(line.split()) for line in EXPECTED.splitlines()
    }
    assert sum(len(g) == 1 for g in groups) == 33
    assert "Errors 0  Warnings 0" in (D / "erc.rpt").read_text()
    assert all(
        v in (D / "drc.rpt").read_text()
        for v in [
            "0 DRC violations",
            "0 unconnected pads",
            "0 Footprint errors",
            "- None",
        ]
    )
    fab = W / "fab"
    files = [f for f in fab.iterdir() if f.suffix != ".gbrjob"]
    assert len(files) == 10 and {f.suffix for f in files} == set(
        ".gtl .gbl .g1 .g2 .gts .gbs .gto .gbo .drl .gm1".split()
    )
    assert set(
        re.findall(r"X(\d+)Y-(\d+)D0[12]", (fab / "Node_AIS-Edge_Cuts.gm1").read_text())
    ) == {(str(x * 1000000), str(y * 1000000)) for x in (100, 124) for y in (80, 120)}
    drill = (fab / "Node_AIS.drl").read_text()
    assert "T1C0.300" in drill and "T2C1.350" in drill
    assert drill.split("\nT2\n")[1].splitlines()[:2] == [
        "X103.71Y-82.0",
        "X108.79Y-82.0",
    ]
    # Pin 1 of each shunt doubles as the probe signal. Verify the separate
    # exposed braid returns against both artwork layers at the RF1 coordinates.
    cu = (fab / "Node_AIS-F_Cu.gtl").read_text()
    mask = (fab / "Node_AIS-F_Mask.gts").read_text()
    for ref, net, x in (("C16", "/ANT", 113050000), ("C17", "/RX_IN", 115400000)):
        assert f"%TO.P,{ref},1,~_1*%\n%TO.N,{net}*%\nX{x}Y-87150000D03*" in cu
        assert f"X{x}Y-87150000D03*" in mask
    for x, y, X, Y, mx, my in [
        (111750000, 87490000, 111750000, 86280000, 111410000, 86800000),
        (114225000, 87490000, 114225000, 86280000, 113885000, 86800000),
        (116700000, 87490000, 116700000, 86280000, 116360000, 86800000),
        (111460000, 92100000, 110220000, 92100000, 110745000, 91750000),
    ]:
        stroke = f"X{x}Y-{y}D02*\nX{X}Y-{Y}D01*"
        assert stroke in cu and cu.split(stroke)[0].rsplit("%TO.N,", 1)[1].startswith(
            "GND*%"
        )
        assert f"X{mx}Y-{my}D02*" in mask
    paste = W / "paste/Node_AIS-F_Paste.gtp"
    reflow = {r for key in CANDIDATES for r in key.split()}
    apertures = set(re.findall(r"TO\.C,([A-Z]+\d+)\*", paste.read_text()))
    assert len(reflow) == 31 and apertures == reflow, apertures ^ reflow
    with (D / "positions.csv").open(newline="") as f:
        head, *rows = csv.reader(f)
    selected = [row for row in rows if row[0] in reflow]
    assert {r[0] for r in selected} == reflow and len(selected) == 31
    with (D / "reflow.csv").open("w", newline="") as f:
        csv.writer(f).writerows([head, *selected])
    with (D / "N1-BOM.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "References",
                "Qty",
                "Value",
                "Footprint",
                "Candidate or specification",
                "Assembly",
            ]
        )
        for group, part in CANDIDATES.items():
            r = group.split()
            values = {(a[1], a[2]) for a in selected if a[0] in r}
            assert len(values) == 1
            writer.writerow([group, len(r), *values.pop(), part, "reflow"])
        writer.writerows(
            [
                ["C4", 0, "DNP", "0603", "Receiver shunt", "omit"],
                [
                    "C16 C17",
                    0,
                    "DNP",
                    "0603",
                    "A and B shunts and temporary probe lands",
                    "omit",
                ],
                [
                    "VNA",
                    2,
                    "135101-02-12.00",
                    "12 in RG-174",
                    "Amphenol RF 50 ohm SMA male to male, halve for four leads per pilot",
                    "shared bench",
                ],
                ["J1", 2, "C51000 O61", "Arms", "1 mm wire, strain relieve", "hand"],
                [
                    "SH1",
                    1,
                    "Bridge",
                    "Rails",
                    "Formed 0.2 mm plated sheet",
                    "optional hand",
                ],
            ]
        )
    pcb = D / "Node_AIS.kicad_pcb"
    layout = json.loads(pcb.with_name("JLC-layout.json").read_text())
    if (
        layout["issues"]
        or layout["sha256"] != hashlib.sha256(pcb.read_bytes()).hexdigest()
    ):
        raise ValueError("Refresh tools/jlc_layout.py checks before packaging")
    for ext in (".kicad_pro", ".kicad_dru"):
        if (
            hashlib.sha256(pcb.with_suffix(ext).read_bytes()).hexdigest()
            != layout["ruleHashes"][ext]
        ):
            raise ValueError("JLC layout rules changed")
    bundle("N1-bare.zip", files)
    bundle("N1-stencil.zip", [paste])
    bundle(
        "N1-KiCad.zip",
        [
            D / "fp-lib-table",
            D / "JLC-layout.json",
            D / "sym-lib-table",
            D / "Node.kicad_sym",
            *D.glob("Node.pretty/*.kicad_mod"),
            *(D / ("Node_AIS.kicad_" + ext) for ext in ["sch", "pcb", "pro", "dru"]),
            *(D / (s + ".step") for s in ["WL33", "TPS62162", "TPD1E01", "ADT1"]),
        ],
    )
    manifest = {
        p.relative_to(D).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(D.rglob("*"))
        if p.is_file() and p.suffix not in [".md", ".kicad_prl", ".lck", ".json"]
    }
    (D / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(
        "Checked 27 pin groups, 33 intentional open pins, 31 placements and paste references, four layers and 24 x 40 mm outline."
    )


if __name__ == "__main__":
    main()
