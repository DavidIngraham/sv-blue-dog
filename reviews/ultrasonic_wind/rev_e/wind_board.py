"""Regenerate the 40 mm W1 Wind E KiCad board from the checkout root.

Use KiCad 10 Python with pack, relax and refine. Replaces the candidate
PCB and project tables. KiCad DRC and the independent net export are required
after routing. Board coordinates use the upper-left of the enclosing square.
"""

from pathlib import Path
import math
import json
import csv
import os
import subprocess
import shutil
import pcbnew as p
from wind_circuit import DEST, WORK, PROJECT, uid, design

STOCK = Path(
    os.environ.get(
        "KICAD10_FOOTPRINT_DIR", "C:/Program Files/KiCad/10.0/share/kicad/footprints"
    )
)
LIB = DEST / "Wind.pretty"
parts, timing, study = design()
board = p.BOARD()
board.SetCopperLayerCount(4)
board.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
nets = {}
conn = {}
centers = {}


def point(x, y):
    """Map a local coordinate pair in mm to the KiCad page."""
    return p.VECTOR2I_MM(100 + x, 75 + y)


def library():
    """Write plated harness lands, paste-free probes and project library tables."""
    LIB.mkdir(exist_ok=True, parents=True)
    for kind, ext in [("fp", "pretty"), ("sym", "kicad_sym")]:
        (DEST / (kind + "-lib-table")).write_text(
            f'({kind}_lib_table\n (version 7)\n (lib (name "Wind") (type "KiCad") (uri "${{KIPRJMOD}}/Wind.{ext}") (options "") (descr "W1 Wind E"))\n)\n'
        )
    for name, pads, hw, hh in [
        ("Harness", [(-3, 0), (-1, 0), (1, 0), (3, 0)], 3.98, 0.98),
        ("Pair", [(0, -1.3), (0, 1.3)], 1, 2.3),
        ("Probe", [(0, 0)], 0.42, 0.42),
    ]:
        s = f'(footprint "{name}"(version 20260206)(generator "pcbnew")(layer "F.Cu")'
        if name == "Probe":
            s += '(attr exclude_from_pos_files exclude_from_bom)(pad "1" smd circle (at 0 0)(size 0.60 0.60)(layers "F.Cu" "F.Mask"))'
        else:
            s += "(attr through_hole exclude_from_pos_files exclude_from_bom)"
            for i, (x, y) in enumerate(pads, 1):
                shape = "rect" if i == 1 else "circle"
                s += f'(pad "{i}" thru_hole {shape} (at {x} {y})(size 1.5 1.5)(drill 0.8)(layers "*.Cu" "*.Mask"))'
        s += f'(fp_rect(start {-hw} {-hh})(end {hw} {hh})(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd")))'
        (LIB / (name + ".kicad_mod")).write_text(s)
    for q in parts.values():
        if ":" in q.land:
            file = q.footprint + ".kicad_mod"
            shutil.copyfile(
                STOCK / (q.land.split(":")[0] + ".pretty") / file, LIB / file
            )

    # Place the pin-one triangle over the pad row, inside the package width.
    land = LIB / "TSSOP-16_4.4x5mm_P0.65mm.kicad_mod"
    art = land.read_text(encoding="utf8")
    for a, b in [
        ("-3.86 -2.28", "-3.2 -2.62"),
        ("-4.19 -2.04", "-2.98 -2.85"),
        ("-4.19 -2.52", "-3.42 -2.85"),
    ]:
        assert art.count(a) == 1
        art = art.replace(a, b)
    land.write_text(art, encoding="utf8")


def spread():
    """Relax nearby courtyard overlaps around the fixed radial placement targets."""
    boxes = {}
    for r, q in parts.items():
        f = p.FootprintLoad(str(LIB), q.footprint)
        f.SetOrientationDegrees(q.angle)
        f.BuildCourtyardCaches()
        w, h = p.ToMM(f.GetCourtyard(p.F_CrtYd).BBox().GetSize())
        strength = 0.05 if r.startswith(("U", "J")) else 1
        if r in ["R1", "R2", "R3", "Y1"] or r.startswith(
            ("TP34", "TP35", "TP36", "TP37", "TP38")
        ):
            strength = 0.2
        if r.startswith("J"):
            strength = 0.000001
        boxes[r] = [q.x, q.y, w / 2, h / 2, strength]
    boxes["U1"][2:4] = [5.55, 5.55]
    payload = "".join(
        f"{r} {x} {y} {w} {h} {weight}\n" for r, (x, y, w, h, weight) in boxes.items()
    )
    (WORK / "placement.in").write_text(payload)
    solved = subprocess.run(
        [str(WORK / "pack.exe")], input=payload, text=True, capture_output=True
    )
    print(solved.stderr, flush=True)
    for line in solved.stdout.splitlines():
        r, x, y, rotate = line.split()
        boxes[r][:2] = float(x), float(y)
        parts[r].angle += 90 * int(rotate)
    solved.check_returncode()
    for r, (x, y, *_) in boxes.items():
        q = parts[r]
        q.x, q.y = round(x * 20) / 20, round(y * 20) / 20


def place():
    """Place parts, bind each numbered land and retain the original package art."""
    edge = p.PCB_SHAPE(board)
    edge.SetShape(p.SHAPE_T_CIRCLE)
    edge.SetLayer(p.Edge_Cuts)
    edge.SetCenter(point(20, 20))
    edge.SetEnd(point(20 + 500 * timing["pcbDiameterM"], 20))
    edge.SetWidth(50000)
    board.Add(edge)
    for r, q in parts.items():
        f = p.FootprintLoad(str(LIB), q.footprint)
        f.SetFPID(p.LIB_ID("Wind", q.footprint))
        f.SetReference(r)
        f.SetValue(q.value)
        f.SetPosition(point(q.x, q.y))
        f.SetOrientationDegrees(q.angle)
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        path = p.KIID_PATH()
        for j in ["", r]:
            path.push_back(p.KIID(uid(j)))
        f.SetPath(path)
        board.Add(f)
        actual = set()
        for pad in f.Pads():
            if not pad.GetNumber():
                continue
            i = int(pad.GetNumber()) - 1
            actual.add(i)
            n = q.nets[i]
            label = q.pins[i]
            nc = n == "-"
            owner = {"U1": "U1A", "U6": "U6B"}.get(r, r)
            key = f"unconnected-({owner}-{label}-Pad{i + 1})" if nc else "/" + n
            if key not in nets:
                nets[key] = p.NETINFO_ITEM(board, key)
                board.Add(nets[key])
            pad.SetNet(nets[key])
            pad.SetPinFunction(label if label != "~" else "")
            pad.SetPinType(q.types[i] + ("+no_connect" if nc else ""))
            conn.setdefault(key, []).append(pad)
            x, y = p.ToMM(pad.GetPosition())
            centers[r + "." + str(i + 1)] = (round(x - 100, 5), round(y - 75, 5))
        assert actual == set(range(len(q.pins))), (r, actual)
    with (WORK / "centers.json").open("w") as stream:
        json.dump(centers, stream)


def plane(layer, name):
    """Fill one unbroken inner reference plane within the board profile."""
    zone = p.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(nets["/" + name])
    zone.SetPadConnection(p.ZONE_CONNECTION_FULL)
    zone.SetLocalClearance(180000)
    zone.SetMinThickness(160000)
    poly = p.SHAPE_LINE_CHAIN()
    for v in [(-1, -1), (61, -1), (61, 61), (-1, 61)]:
        poly.Append(point(*v))
    poly.SetClosed(True)
    zone.AddPolygon(poly)
    board.Add(zone)


def route():
    """Prioritize the ADC inputs, short active loops, analog nodes and MCU fanout."""
    rows = []
    jobs = []
    names = list(nets)
    for n, pads in conn.items():
        idx = names.index(n) + 1
        groups = []
        for pad in pads:
            r = pad.GetParentFootprint().GetReference()
            key = r + "." + pad.GetNumber()
            x, y = centers[key]
            w, h = p.ToMM(pad.GetBoundingBox().GetSize())
            thru = pad.GetDrillSize().x > 0
            rows.append((idx, 2 if thru else 0, x, y, w, h, key))
            if n in ["/GND", "/V33"]:
                if thru:
                    continue
                jobs.append(
                    (
                        -80 if r == "U1" else -15 if r.startswith("U") else -8,
                        idx,
                        4,
                        x,
                        y,
                        x,
                        y,
                        key,
                    )
                )
            else:
                groups.append((x, y))
        if not groups:
            continue
        tree = groups[:1]
        for _ in range(len(groups) - 1):
            delta, a, b = min(
                (math.dist(a, b), a, b) for a in tree for b in groups if b not in tree
            )
            priority = delta
            if n[1:] in ("G1", "G12"):
                priority -= 45
            if (
                n[1:]
                in "MINUS PLUS MINUS2 PLUS2 REF CA CB MUX_A MUX_B CA2 CB2 MUX_A2 MUX_B2 VDDA".split()
            ):
                priority -= 20
            if (
                n[1:]
                in "SEL A0 A1 AFE_EN PWMA PWMB MARK SWDIO SWCLK TXD RXD NRST BOOT".split()
            ):
                priority -= 5
            if n == "/NRST":
                priority -= 22
            if n in ["/SWCLK", "/SWDIO"]:
                priority -= 10
            if n in ["/DRIVE_A", "/DRIVE_B"] and delta < 9:
                priority -= 12
            if n == "/DRIVE_B" and delta > 10:
                priority -= 6
            jobs.append((priority, idx, 3, *a, *b, n))
            tree.append(b)
    data = "".join(
        " ".join(map(str, line)) + "\n" for line in rows + [t[1:] for t in sorted(jobs)]
    )
    source = WORK / "routes.in"
    target = WORK / "routes.out"
    if os.getenv("W1E_REPLAY") == "1":
        assert source.read_text() == data
        result = target.read_text()
    else:
        result = subprocess.run(
            [str(WORK / "relax.exe")],
            input=data,
            text=True,
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
        source.write_text(data)
        target.write_text(result)
    result = subprocess.run(
        [str(WORK / "refine.exe"), str(target)],
        input=data,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    (WORK / "refined.out").write_text(result)
    # Discard unused fanout if no rear-layer trace needs it.
    traces = [tuple(map(float, row.split())) for row in result.splitlines()]
    rear = {
        (net, a, b)
        for net, layer, x, y, u, v in traces
        if layer == 1
        for a, b in ((x, y), (u, v))
    }
    for net, layer, x, y, u, v in traces:
        if (
            layer == 2
            and names[int(net) - 1] not in ("/GND", "/V33")
            and not any(
                net == k and math.hypot(x - a, y - b) < 0.05 for k, a, b in rear
            )
        ):
            continue
        n = nets[names[int(net) - 1]]
        if layer == 2:
            t = p.PCB_VIA(board)
            t.SetPosition(point(x, y))
            t.SetWidth(450000)
            t.SetDrill(200000)
            t.SetLayerPair(p.F_Cu, p.B_Cu)
        else:
            t = p.PCB_TRACK(board)
            t.SetLayer(p.F_Cu if layer == 0 else p.B_Cu)
            t.SetStart(point(x, y))
            t.SetEnd(point(u, v))
            t.SetWidth(100000)
        t.SetNet(n)
        board.Add(t)
    for layer, n in [(p.In1_Cu, "GND"), (p.In2_Cu, "V33")]:
        plane(layer, n)
    return 0


def silk(text, x, y, size=0.8, angle=0, back=False):
    """Add a board legend at its optical center."""
    t = p.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(point(x, y))
    t.SetLayer(p.B_SilkS if back else p.F_SilkS)
    t.SetMirrored(back)
    t.SetTextSize(p.VECTOR2I_MM(size, size))
    t.SetTextThickness(p.FromMM(round(0.15 * size, 3)))
    t.SetTextAngleDegrees(angle)
    board.Add(t)


def main():
    """Export the connected board, project settings and probe coordinates."""
    library()
    spread()
    place()
    silk("BLUE DOG   /   W1 E", 20, 17, 1.2, back=True)
    silk("DUAL RX", 20, 22, 1.1, back=True)
    for i, ch in enumerate("ACBD"):
        q = parts[f"J{i + 2}"]
        silk(
            ch, q.x + (3 if i % 2 == 0 else 0), q.y + (3 if i % 2 else 0), 1, back=True
        )
    for i, ch in enumerate("5GTR"):
        silk(ch, parts["J1"].x - 3 + 2 * i, parts["J1"].y - 2, 0.85, back=True)
    failed = route()
    p.ZONE_FILLER(board).Fill(board.Zones())
    p.SaveBoard(str(DEST / (PROJECT + ".kicad_pcb")), board)
    settings = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.1,
                    "min_track_width": 0.1,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.2,
                    "min_hole_to_hole": 0.25,
                    "min_via_diameter": 0.45,
                    "min_through_hole_diameter": 0.2,
                    "min_via_annular_width": 0.1,
                    "min_text_height": 0.8,
                    "min_text_thickness": 0.08,
                    "min_silk_clearance": 0.1,
                },
                "meta": {"version": 2},
            }
        },
        "meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {
            "classes": [
                {
                    "name": "Default",
                    "clearance": 0.1,
                    "track_width": 0.1,
                    "via_diameter": 0.45,
                    "via_drill": 0.2,
                }
            ],
            "meta": {"version": 5},
        },
    }
    (DEST / (PROJECT + ".kicad_pro")).write_text(json.dumps(settings, indent=2) + "\n")
    with (DEST / "Pads.csv").open("w", newline="") as stream:
        out = csv.writer(stream)
        out.writerow(["Contact", "Net", "X mm", "Y mm", "Purpose"])
        for k, (x, y) in centers.items():
            ref, num = k.split(".")
            if ref.startswith(("TP", "J", "R")):
                q = parts[ref]
                out.writerow([k, q.nets[int(num) - 1], x, y, q.role])
    if failed:
        raise RuntimeError("Open routes, inspect DRC")


if __name__ == "__main__":
    main()
