"""Verify Rev F against the Rev E wind board, then export only populated parts."""

import subprocess
import hashlib
import json
import math
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import pcbnew as p
from wind_circuit import base, DEST, WORK, PROJECT, DNP, design, SNAPSHOT

sys.path.append(str(Path(base.__file__).parent))
from layout import economy, routing
import screen


def net(name):
    """Normalize isolated KiCad endpoints while preserving all signal names."""
    return "-" if name.startswith("unconnected-") else name.removeprefix("/")


def board_pins(board):
    """Return one named net per numbered terminal on the native PCB."""
    return {
        (fp.GetReference(), int(a.GetNumber())): net(a.GetNetname())
        for fp in board.GetFootprints()
        for a in fp.Pads()
        if a.GetNumber() and fp.GetReference() != "SWD1"
    }


def schematic():
    """Compare XML groups with the design, including unstuffed pins and NCs."""
    root = ET.parse(WORK / "W1.xml")
    pins = {}
    for group in root.findall("./nets/net"):
        for node in group.findall("node"):
            key = node.get("ref"), int(node.get("pin"))
            assert key not in pins
            pins[key] = net(group.get("name"))
    parts, _, _ = design()
    expected = {(r, i): n for r, q in parts.items() for i, n in enumerate(q.nets, 1)}
    assert pins == expected, pins.items() ^ expected.items()
    assert {
        c.get("ref")
        for c in root.findall("./components/comp")
        if c.find("property[@name='dnp']") is not None
    } == DNP
    old = p.LoadBoard(str(base.DEST / "W1E_Wind.kicad_pcb"))
    before = board_pins(old)
    changes = {k: v for k, v in before.items() if pins[k] != v}
    assert changes == {("U1", i): "-" for i in (22, 25, 26)}
    assert {r for r, i in pins.keys() - before.keys()} == DNP | {"TP49"}
    for signal, contacts in {
        "MAG_SCL": "U1.22 U9.1 R90.2",
        "MAG_SDA": "U1.25 U9.16 R91.2",
        "MAG_INT": "U1.26 TP49.1",
        "MAG_CAP": "U9.10 C94.1",
    }.items():
        assert {f"{r}.{i}" for (r, i), n in pins.items() if n == signal} == set(
            contacts.split()
        )
    print(len(pins), "schematic pins checked")
    return pins, old


def verify(cli):
    """Check board and stencil geometry in mm and regenerate the quote files."""
    pins, old = schematic()
    parts, t, study = design()
    for domain, cmd, opts in [
        ("sch", "erc", []),
        ("pcb", "drc", ["--refill-zones", "--schematic-parity"]),
    ]:
        subprocess.run(
            [
                cli,
                domain,
                cmd,
                *opts,
                "--exit-code-violations",
                "-o",
                str(DEST / (cmd + ".rpt")),
                str(DEST / (PROJECT + ".kicad_" + domain)),
            ],
            check=True,
        )
    pcb = DEST / (PROJECT + ".kicad_pcb")
    board = p.LoadBoard(str(pcb))
    assert pins == board_pins(board)
    assert board.GetCopperLayerCount() == 4
    assert {z.GetNetname() for z in board.Zones()} == {"/GND", "/V33"}
    edges = [a for a in board.GetDrawings() if a.GetLayer() == p.Edge_Cuts]
    assert len(edges) == 1 and edges[0].GetShape() == p.SHAPE_T_CIRCLE
    assert (
        p.ToMM(edges[0].GetCenter()) == (120, 95) and p.ToMM(edges[0].GetRadius()) == 20
    )

    def contacts(b):
        return {
            (fp.GetReference(), a.GetNumber()): p.ToMM(a.GetPosition())
            for fp in b.GetFootprints()
            if fp.GetReference().startswith("J")
            for a in fp.Pads()
        }

    assert contacts(old) == contacts(board)
    rows = []
    paste = 0
    holes = [
        (*p.ToMM(v.GetPosition()), p.ToMM(v.GetDrillValue()) / 2)
        for v in board.GetTracks()
        if isinstance(v, p.PCB_VIA)
    ]
    clearance = math.inf
    for fp in board.GetFootprints():
        r = fp.GetReference()
        if r == "LOGO1":
            assert (
                fp.IsFlipped()
                and fp.IsExcludedFromBOM()
                and fp.IsExcludedFromPosFiles()
            )
            assert not list(fp.Pads()) and fp.GetFieldText("PART_NUMBER") == "W1"
            assert fp.GetFieldText("BOARD_REV") == "F"
            continue
        if r == "SWD1":
            assert (
                fp.IsFlipped()
                and fp.IsExcludedFromBOM()
                and fp.IsExcludedFromPosFiles()
            )
            assert {a.GetNumber(): a.GetNetname() for a in fp.Pads()} == dict(
                zip(
                    "123456",
                    ("/V33", "/SWDIO", "/GND", "/NRST", "/SWCLK", "/BOOT"),
                    strict=True,
                )
            )
            continue
        q = parts[r]
        assert not fp.IsFlipped() and fp.IsDNP() == (r in DNP)
        assert (
            fp.GetValue() == q.value
            and str(fp.GetFPID().GetLibItemName()) == q.footprint
        )
        x, y = p.ToMM(fp.GetPosition())
        rows.append(
            [
                r,
                q.value,
                round(x - 100, 5),
                round(y - 75, 5),
                fp.GetOrientationDegrees(),
                q.footprint,
            ]
        )
        for a in fp.Pads():
            assert not a.IsOnLayer(p.B_Paste)
            printed = a.IsOnLayer(p.F_Paste)
            assert printed == (r not in DNP and not r.startswith(("J", "TP")))
            paste += printed
            if r.startswith("TP"):
                assert a.IsOnLayer(p.F_Mask) and p.ToMM(a.GetSize()) == (0.6, 0.6)
            if printed or r in DNP:
                x, y = p.ToMM(a.GetPosition())
                w, h = p.ToMM(a.GetBoundingBox().GetSize())
                clearance = min(
                    clearance,
                    min(
                        math.hypot(
                            max(abs(i - x) - w / 2, 0), max(abs(j - y) - h / 2, 0)
                        )
                        - rad
                        for i, j, rad in holes
                    ),
                )
    assert clearance > 0 and paste == 333
    header = ["Ref", "Value", "X mm right", "Y mm down", "KiCad deg", "Footprint"]
    economy.write("Placement.csv", header, sorted(rows))
    economy.write("DNP.csv", header, sorted(row for row in rows if row[0] in DNP))
    for name in ["W1-BOM.csv", "W1-Frame.csv"]:
        shutil.copyfile(base.DEST / name, DEST / name)
    routing.report()
    for rev, article in [("E", old), ("F", board)]:
        traces = [
            [
                a.GetNetname()[1:],
                a.GetLayerName(),
                p.ToMM(a.GetStart()),
                p.ToMM(a.GetEnd()),
            ]
            for a in article.GetTracks()
            if not isinstance(a, p.PCB_VIA)
        ]
        (WORK / f"tracks{rev}.json").write_text(json.dumps(traces))
    audit = dict(
        variant="Rev F wind only",
        inheritedSnapshot=SNAPSHOT,
        modelHash=study["modelHash"],
        runtime=study["runtimeRevision"],
        kicad=p.GetBuildVersion(),
        numberedPads=len(pins) + 6,
        schematicPins=len(pins),
        rearSwdContacts=6,
        testPoints=sum(r.startswith("TP") for r in parts),
        frontPastePads=paste,
        rearPastePads=0,
        minViaDrillToFrontAssemblySmdBoxMm=round(clearance, 4),
        vias=len(holes),
        dnp=sorted(DNP),
        smdParts=104,
        sha256={
            file.name: hashlib.sha256(file.read_bytes()).hexdigest()
            for file in [
                pcb,
                DEST / (PROJECT + ".kicad_sch"),
                WORK / "W1.xml",
                DEST / "erc.rpt",
                DEST / "drc.rpt",
            ]
        },
    )
    (DEST / "Checks.json").write_text(json.dumps(audit, indent=2) + "\n")
    screen.ROOT = DEST
    economy.design = lambda: (
        {r: q for r, q in parts.items() if r not in DNP},
        t,
        study,
    )
    economy.main(cli)
    print(audit)


if __name__ == "__main__":
    verify(sys.argv[1])
