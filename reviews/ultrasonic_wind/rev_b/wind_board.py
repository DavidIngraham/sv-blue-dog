"""Regenerate the 60 mm W1 Wind B KiCad board from the checkout root.

Use KiCad 10 Python and the wind_route executable. Replaces the candidate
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
            f'({kind}_lib_table\n (version 7)\n (lib (name "Wind") (type "KiCad") (uri "${{KIPRJMOD}}/Wind.{ext}") (options "") (descr "W1 Wind B"))\n)\n'
        )
    for name, pads, hw, hh in [
        ("Harness", [(-3, 0), (-1, 0), (1, 0), (3, 0)], 3.98, 0.98),
        ("Pair", [(0, -1.3), (0, 1.3)], 1, 2.3),
        ("Probe", [(0, 0)], 0.68, 0.68),
    ]:
        s = f'(footprint "{name}"(version 20260206)(generator "pcbnew")(layer "F.Cu")'
        if name == "Probe":
            s += '(attr exclude_from_pos_files exclude_from_bom)(pad "1" smd circle (at 0 0)(size 1 1)(layers "F.Cu" "F.Mask"))'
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
            # Display-only proxy for the missing DSG body, retaining its pad geometry.
            if q.ref == "U6":
                model = "WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm"
                src = (LIB / file).read_text(encoding="utf-8")
                (LIB / file).write_text(
                    src.replace(q.footprint + ".step", model + ".step"),
                    encoding="utf-8",
                )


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
        boxes[r] = [q.x, q.y, w / 2, h / 2, strength]
    boxes["U1"][2:4] = [4.65, 4.85]
    boxes["U1"][4] = 0.001
    for r in ("U2", "U7", "U8"):
        boxes[r][2] += 1.7
    boxes["U6"][2] += 1.3
    boxes["U5"][2] += 0.9
    for step in range(450):
        stuck = 0
        for i, (r, a) in enumerate(boxes.items()):
            for b in list(boxes.values())[:i]:
                overlaps = [
                    a[k + 2] + b[k + 2] + 0.18 - abs(a[k] - b[k]) for k in range(2)
                ]
                k = 0 if overlaps[0] < overlaps[1] else 1
                if overlaps[k] <= 0:
                    continue
                stuck = max(stuck, overlaps[k])
                change = math.copysign(overlaps[k] + 0.001, a[k] - b[k]) / (a[4] + b[4])
                a[k] += change * a[4]
                b[k] -= change * b[4]
            rad = math.hypot(abs(a[0] - 30) + a[2], abs(a[1] - 30) + a[3])
            if rad > 29.55:
                for k in range(2):
                    a[k] -= (a[k] - 30) * (rad - 29.55) / rad
        if stuck < 0.005:
            break
    for r, (x, y, *_) in boxes.items():
        q = parts[r]
        q.x, q.y = round(x * 20) / 20, round(y * 20) / 20


def place():
    """Place parts, bind each numbered land and retain the original package art."""
    edge = p.PCB_SHAPE(board)
    edge.SetShape(p.SHAPE_T_CIRCLE)
    edge.SetLayer(p.Edge_Cuts)
    edge.SetCenter(point(30, 30))
    edge.SetEnd(point(30 + 500 * timing["pcbDiameterM"], 30))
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
            key = f"unconnected-({r}-{label}-Pad{i + 1})" if nc else "/" + n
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
    fanout = {}
    holes = set()
    for j in (
        5,
        6,
        7,
        8,
        9,
        10,
        11,
        12,
        13,
        18,
        19,
        20,
        21,
        22,
        23,
        24,
        26,
        27,
        28,
        29,
    ):
        k = f"U1.{j}"
        x, y = centers[k]
        d = 4.5 if j % 2 == 0 else 3.5
        u, v = parts["U1"].x, parts["U1"].y
        fanout[k] = (
            (u - d, y)
            if j <= 8
            else (x, v + d)
            if j <= 13
            else (u + d, y)
            if j <= 24
            else (x, v - d)
        )
        if j in (6, 8, 10, 12, 20, 22, 28):
            holes.add(k)
    for r in ("U2", "U7", "U8"):
        for j in range(4, 14):
            k = f"{r}.{j}"
            x, y = centers[k]
            fanout[k] = (
                x + (-1 if j <= 8 else 1) * (1.6 if j in (5, 7, 10, 12) else 1.05),
                y,
            )
            if j in (5, 7, 10, 12):
                holes.add(k)
    for j in (2, 3, 5, 6, 7):
        k = f"U6.{j}"
        x, y = centers[k]
        fanout[k] = (x + (1 if j < 4 else -1) * (1.35 if j in (3, 6) else 0.75), y)
        if j in (3, 6):
            holes.add(k)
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
                if key == "C7.1":
                    jobs.append((-95, idx, 3, x, y, *centers["U1.17"], key))
                elif r == "U1" and key == "U1.33":
                    for j in ("16", "32"):
                        jobs.append((-100, idx, 3, x, y, *centers["U1." + j], key))
                elif r in ["U6"] and pad.GetNumber() == "9":
                    jobs.append((-100, idx, 3, x, y, *centers[r + ".4"], key))
                else:
                    jobs.append(
                        (
                            -80 if r == "U1" else -15 if r.startswith("U") else 2.4,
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
                if key in fanout:
                    dest = fanout[key]
                    jobs.append((-110, idx, 3, x, y, *dest, key))
                    if key in holes:
                        jobs.append((-120, idx, 5, *dest, 0, 0, key))
                    x, y = dest
                groups.append((x, y))
        if not groups:
            continue
        tree = groups[:1]
        for _ in range(len(groups) - 1):
            delta, a, b = min(
                (math.dist(a, b), a, b) for a in tree for b in groups if b not in tree
            )
            priority = delta
            if n[1:] in ("ADC", "ADC2"):
                priority -= 45
            if (
                n[1:]
                in "MINUS PLUS G1 G2 HALF AC2 FB2 BUF CA CB MUX_A MUX_B ADC VDDA".split()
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
    boosts = {
        "/VB": 15,
        "/A0": 21,
        "/SEL": 24,
        "/A_B": 11,
        "/C_1": 31,
        "/T0": 18,
        "/T1": 12,
        "/B0": 17,
        "/B_1": 34,
        "/B_2": 36,
        "/B_B": 19,
        "/RXD": 18,
        "/NRST": 10,
        "/BOOT": 24,
        "/TXD": 19,
        "/TXM": 39,
        "/TXP": 35,
        "/AIN": 12,
        "/RUN": 13,
        "/TEN": 16,
        "/DRIVE_A": 25,
        "/DRIVE_B": 23,
        "/AFE_EN": 14,
        "/A1": 14,
        "/B1": 14,
        "/C_2": 21,
        "/D_2": 28,
        "/A_1": 7,
        "/D_1": 21,
        "/A_2": 7,
        "/V5": 7,
        "/B_A": 14,
        "/C_B": 14,
        "/VM": 7,
        "/SEL2": 21,
        "/D_B": 7,
        "C10.2": 7,
        "/A_A": 21,
        "/MARK": 7,
        "/C_A": 14,
    }
    for attempt in range(18):
        queue = sorted(jobs, key=lambda job: job[0] - boosts.get(job[-1], 0))
        data = "".join(
            " ".join(map(str, line)) + "\n" for line in rows + [t[1:] for t in queue]
        )
        (WORK / "routes.in").write_text(data)
        res = subprocess.run(
            [str(WORK / "wind_route.exe")], input=data, text=True, capture_output=True
        )
        if not res.stderr and not res.returncode:
            break
        print(attempt, res.stderr, flush=True)
        for failure in res.stderr.splitlines():
            if not failure.startswith("Blocked "):
                raise RuntimeError(failure)
            key = failure.split()[1]
            boosts[key] = boosts.get(key, 0) + 7
    else:
        raise RuntimeError(res.stderr)
    (WORK / "priorities.json").write_text(json.dumps(boosts))
    (WORK / "routes.out").write_text(res.stdout)
    # Fanout reserves some vias which the final path reaches entirely on top.
    traces = [tuple(map(float, row.split())) for row in res.stdout.splitlines()]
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
            t.SetWidth(125000)
        t.SetNet(n)
        board.Add(t)
    for layer, n in [(p.In1_Cu, "GND"), (p.In2_Cu, "V33")]:
        plane(layer, n)
    return res.returncode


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
    """Write the draft even on a blocked route so DRC can identify affected pads."""
    library()
    spread()
    place()
    silk("BLUE DOG   /   W1 B", 30, 26, 1.5, back=True)
    silk("DUAL RX", 30, 31, 1.4, back=True)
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
                    "min_clearance": 0.125,
                    "min_track_width": 0.125,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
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
                    "clearance": 0.125,
                    "track_width": 0.125,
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
