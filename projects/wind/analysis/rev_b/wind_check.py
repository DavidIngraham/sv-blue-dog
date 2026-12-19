"""Audit the W1 KiCad exports and create the assembly list using KiCad 10 Python.

Run after generating the XML netlist and both reports from the current
candidate. Checks every numbered pin against the intended design as well as
specific measurement paths and pad accessibility against the native PCB.
No hardware measurements are taken.
"""

import csv
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

import pcbnew as p

from wind_circuit import DEST, WORK, PROJECT, design


def check():
    """Raise on a stale export or an electrical, assembly, or access mismatch."""
    parts, timing, study = design()
    pcb = DEST / (PROJECT + ".kicad_pcb")
    sch = DEST / (PROJECT + ".kicad_sch")
    xml = WORK / "W1.xml"
    assert xml.stat().st_mtime_ns >= sch.stat().st_mtime_ns
    for name, phrases in [
        ("erc.rpt", ["Errors 0  Warnings 0"]),
        (
            "drc.rpt",
            [
                "Found 0 DRC violations",
                "Found 0 unconnected pads",
                "Found 0 Footprint errors",
            ],
        ),
    ]:
        path = DEST / name
        assert path.stat().st_mtime_ns >= max(
            sch.stat().st_mtime_ns, pcb.stat().st_mtime_ns if name == "drc.rpt" else 0
        )
        assert all(s in path.read_text(encoding="utf-8") for s in phrases)
    root = ET.parse(xml)
    pins = {}
    for net in root.findall("./nets/net"):
        for node in net.findall("node"):
            pad = node.get("ref") + "." + node.get("pin")
            assert pad not in pins, pad
            n = net.get("name").lstrip("/")
            pins[pad] = "-" if n.startswith("unconnected-") else n
    expected = {
        r + "." + str(i): net
        for r, q in parts.items()
        for i, net in enumerate(q.nets, 1)
    }
    assert pins == expected, set(pins.items()) ^ set(expected.items())
    assert {c.get("ref") for c in root.findall("./components/comp")} == set(parts)

    def path(n, contacts):
        assert all(pins[k] == n for k in contacts.split()), (n, contacts)

    path("VIN", "J1.1 R1.1 TP1.1")
    assert {k for k in pins if pins[k] == "VIN"} == {"J1.1", "R1.1", "TP1.1"}
    path("V5", "R1.2 R2.1 U4.1 U4.3 U2.14 TP2.1")
    path("VM", "R2.2 TP3.1 U6.1 C3.1")
    path("V33", "R3.1 U4.5 TP4.1 U1.1 U1.17 U6.8")
    path("AIN", "R3.2 TP5.1 U5.1 C4.1")
    path("AV33", "U5.5 U5.6 U3.4 TP6.1 D9.2 D10.2")
    path("GND", "U1.16 U1.32 U1.33 U2.15 U3.11 U6.9 U7.15 U8.15 U9.11 U1.14 J1.2")
    path("MARK", "U1.26 TP17.1")
    path("MUX_A", "U2.8 TP9.1 C17.1")
    path("MUX_B", "U2.9 TP10.1 C18.1")
    path("G1", "U3.1 TP12.1 C21.1 R16.2")
    path("G2", "U3.7 U3.12 TP13.1 R20.1")
    path("REF", "U3.8 U3.9 TP14.1 R17.2 R19.2")
    path("BUF", "U3.13 U3.14 R23.1")
    path("ADC", "R23.2 TP15.1 C24.1 U1.5")
    path("RUN", "U1.22 U6.7 R60.1")
    path("ADC2", "U1.6 TP45.1 R83.2 C84.1")
    path("TXP", "U6.2 U7.8 TP47.1")
    path("TXM", "U6.3 U7.9 TP48.1")
    path("V5", "U7.14 U8.14")
    path("AV33", "U9.4 D11.2 D12.2")
    for u, controls in [(2, (9, 10, 11)), (7, (19, 20, 21)), (8, (27, 28, 29))]:
        for pin, io in zip((1, 16, 2), controls):
            assert pins[f"U{u}.{pin}"] == pins[f"U1.{io}"]
    for j, ch in enumerate("ACBD"):
        for t in range(2):
            k = j * 2 + t
            path(ch + "_" + str(t + 1), f"U7.{13 - j if t else 4 + j} R{30 + k}.1")
            path(ch + "_" + "PM"[t], f"R{30 + k}.2 J{j + 2}.{1 + t} R{40 + k}.1")
            path(
                ch + "_" + "AB"[t],
                f"R{40 + k}.2 D{1 + k}.3 R{50 + k}.1 TP{21 + k}.1 U2.{13 - j if t else 4 + j} U8.{13 - j if t else 4 + j}",
            )
            assert (
                parts[f"R{30 + k}"].value == "330R"
                and parts[f"R{40 + k}"].value == "1k"
            )
    board = p.LoadBoard(str(pcb))
    assert board.GetCopperLayerCount() == 4
    assert len(board.Zones()) == 2
    assert {z.GetNetname() for z in board.Zones()} == {"/GND", "/V33"}
    outline = [s for s in board.GetDrawings() if s.GetLayer() == p.Edge_Cuts]
    assert len(outline) == 1 and outline[0].GetShape() == p.SHAPE_T_CIRCLE
    assert math.isclose(
        p.ToMM(outline[0].GetRadius()) * 2, timing["pcbDiameterM"] * 1000, abs_tol=0.001
    )
    actual = {}
    bounds = {}
    surfaces = Counter()
    positions = []
    for f in board.GetFootprints():
        r = f.GetReference()
        assert r in parts and f.GetValue() == parts[r].value
        assert not f.IsFlipped()
        x, y = p.ToMM(f.GetPosition())
        w, h = p.ToMM(f.GetCourtyard(p.F_CrtYd).BBox().GetSize())
        bounds[r] = [x - 100, y - 75, w, h]
        positions.append(
            (
                r,
                f.GetValue(),
                x - 100,
                y - 75,
                f.GetOrientationDegrees(),
                parts[r].footprint,
            )
        )
        for a in f.Pads():
            if not a.GetNumber():
                continue
            n = a.GetNetname().lstrip("/")
            k = r + "." + a.GetNumber()
            actual[k] = "-" if n.startswith("unconnected-") else n
            if r.startswith("TP"):
                assert (
                    a.IsOnLayer(p.F_Cu)
                    and a.IsOnLayer(p.F_Mask)
                    and not a.IsOnLayer(p.F_Paste)
                )
                assert p.ToMM(a.GetSize()) == (1, 1)
                surfaces[n] += 1
    assert actual == expected
    assert sum(surfaces.values()) == 47
    with (DEST / "Placement.csv").open("w", newline="") as stream:
        csv.writer(stream).writerows(
            [
                ["Ref", "Value", "X mm right", "Y mm down", "KiCad deg", "Footprint"],
                *sorted(positions),
            ]
        )
    (WORK / "courtyards.json").write_text(json.dumps(bounds))
    bom = defaultdict(list)
    for r, q in parts.items():
        if r.startswith(("TP", "J")):
            continue
        spec = q.role if r.startswith("Y") else ""
        if r[0] == "R":
            spec = (
                "0.1% thin film"
                if q.role.startswith("0.1")
                else ("link" if q.value == "0R" else "1%")
            )
        if r[0] == "C":
            spec = (
                "C0G 5% 16 V minimum"
                if q.value in ["10p", "22p", "100p", "1n", "2n2"]
                else "X7R or X5R 10 V minimum, check DC bias"
            )
        bom[q.value, q.footprint, spec].append(r)
    with (DEST / "W1-BOM.csv").open("w", newline="") as stream:
        wr = csv.writer(stream)
        wr.writerow(["Refs", "Qty", "Value or MPN", "Land", "Selection"])
        for (v, fp, s), refs in bom.items():
            wr.writerow([" ".join(refs), len(refs), v, fp, s])
        wr.writerow(
            [
                "J2 J3 J4 J5",
                4,
                "CUSA-TR65-065-2200-TH68",
                "Off-board",
                "Short isolated pairs",
            ]
        )
        wr.writerow(
            [
                "J1",
                1,
                "4-core pigtail",
                "Wire in",
                "0.8 mm plated holes, provide strain relief",
            ]
        )
    paths = [
        pcb,
        sch,
        xml,
        DEST / "Wind.kicad_sym",
        DEST / (PROJECT + ".kicad_pro"),
        DEST / "erc.rpt",
        DEST / "drc.rpt",
        DEST / "W1-BOM.csv",
        DEST / "Pads.csv",
        DEST / "Placement.csv",
    ]
    result = dict(
        configuration=study["configurations"][-1],
        modelHash=study["modelHash"],
        runtime=study["runtimeRevision"],
        kicad=p.GetBuildVersion(),
        footprints=len(parts),
        numberedPads=len(pins),
        testPoints=sum(surfaces.values()),
        smdParts=sum(map(len, bom.values())),
        vias=sum(isinstance(t, p.PCB_VIA) for t in board.GetTracks()),
        status="Connectivity and design geometry only. No physical evidence.",
        sha256={
            path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
        },
    )
    (DEST / "Checks.json").write_text(json.dumps(result, indent=2) + "\n")
    print({k: v for k, v in result.items() if k != "sha256"})


if __name__ == "__main__":
    check()
