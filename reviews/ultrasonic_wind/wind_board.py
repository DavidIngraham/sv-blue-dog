"""Regenerate the 50 mm W1 Wind A KiCad board from the checkout root.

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
            f'({kind}_lib_table\n (version 7)\n (lib (name "Wind") (type "KiCad") (uri "${{KIPRJMOD}}/Wind.{ext}") (options "") (descr "W1 Wind A"))\n)\n'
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
            # Stock 10.0.8 lacks these two STEP names. These display proxies
            # have the right nominal body and pitch. Land geometry is unchanged.
            if q.ref in ["U1", "U6", "U7", "U8", "U9"]:
                model = (
                    "QFN-32-1EP_5x5mm_P0.5mm_EP3.45x3.45mm"
                    if q.ref == "U1"
                    else "WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm"
                )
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
    for step in range(220):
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
            rad = math.hypot(abs(a[0] - 25) + a[2], abs(a[1] - 25) + a[3])
            if rad > 24.65:
                for k in range(2):
                    a[k] -= (a[k] - 25) * (rad - 24.65) / rad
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
    edge.SetCenter(point(25, 25))
    edge.SetEnd(point(25 + 500 * timing["pcbDiameterM"], 25))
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
    for v in [(-1, -1), (51, -1), (51, 51), (-1, 51)]:
        poly.Append(point(*v))
    poly.SetClosed(True)
    zone.AddPolygon(poly)
    board.Add(zone)


def route():
    """Prioritize the crystal, short active loops, analog nodes and MCU fanout."""
    rows = []
    jobs = []
    names = list(nets)
    fanout = {
        "U1.18": (37.25, 19.4),
        "U1.19": (38.35, 18.9),
        "U1.20": (37.05, 18.4),
        "U1.21": (38.15, 17.9),
        "U1.22": (37.05, 17.4),
        "U1.23": (38.3, 16.9),
        "U1.24": (37.05, 16.4),
        "U1.9": (31.75, 21.7),
        "U1.10": (32.25, 22.75),
        "U1.11": (32.75, 21.7),
        "U1.12": (33.25, 22.75),
        "U1.13": (33.75, 21.7),
        "U1.14": (34.25, 22.75),
        "U1.15": (34.75, 21.7),
    }
    holes = {"U1." + str(j) for j in (20, 22, 10, 12, 14)}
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
                elif r in ["U6", "U7", "U8", "U9"] and pad.GetNumber() == "9":
                    jobs.append((-100, idx, 3, x, y, *centers[r + ".4"], key))
                else:
                    jobs.append(
                        (-15 if r.startswith("U") else 2.4, idx, 4, x, y, x, y, key)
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
            if n[1:] in "XI XO".split():
                priority -= 45
            if (
                n[1:]
                in "MINUS PLUS G1 G2 HALF AC2 FB2 BUF CA CB MUX_A MUX_B ADC VDDA".split()
            ):
                priority -= 20
            if (
                n[1:]
                in "RUN_W RUN_E RUN_S RUN_N SEL A0 A1 AFE_EN PWMA PWMB MARK SWDIO SWCLK TXD RXD NRST BOOT".split()
            ):
                priority -= 5
            if n == "/NRST":
                priority -= 22
            if n in ["/RUN_W", "/RUN_S", "/RUN_N", "/W_B", "/E_B", "/S_B", "/E_A"]:
                priority -= 14
            if n in ["/SWCLK", "/SWDIO"]:
                priority -= 10
            if n in ["/DRIVE_A", "/DRIVE_B"] and delta < 9:
                priority -= 12
            if n == "/DRIVE_B" and delta > 10:
                priority -= 6
            jobs.append((priority, idx, 3, *a, *b, n))
            tree.append(b)
    boosts = {"/TXD": 12, "/DRIVE_A": 8}
    queue = sorted(jobs, key=lambda job: job[0] - boosts.get(job[-1], 0))
    rows.extend(t[1:] for t in queue)
    data = "".join(" ".join(map(str, line)) + "\n" for line in rows)
    (WORK / "routes.in").write_text(data)
    res = subprocess.run(
        [str(WORK / "wind_route.exe")], input=data, text=True, capture_output=True
    )
    if res.stderr:
        raise RuntimeError(res.stderr)
    (WORK / "routes.out").write_text(res.stdout)
    for row in res.stdout.splitlines():
        net, layer, x, y, u, v = map(float, row.split())
        n = nets[names[int(net) - 1]]
        if layer == 2:
            t = p.PCB_VIA(board)
            t.SetPosition(point(x, y))
            t.SetWidth(550000)
            t.SetDrill(300000)
            t.SetLayerPair(p.F_Cu, p.B_Cu)
        else:
            t = p.PCB_TRACK(board)
            t.SetLayer(p.F_Cu if layer == 0 else p.B_Cu)
            t.SetStart(point(x, y))
            t.SetEnd(point(u, v))
            t.SetWidth(150000)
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
    for label, x, y in [
        ("N", 21.8, 3),
        ("S", 28.2, 47),
        ("W", 2.4, 22.1),
        ("E", 47.6, 27.9),
    ]:
        silk(label, x, y, 1)
    for label, x, y in [
        ("R1", 34.4, 42),
        ("R2", 11.4, 41),
        ("R3", 33, 27.6),
        ("5", 34.8, 38.45),
        ("G", 36.8, 38.45),
        ("T", 38.8, 38.45),
        ("R", 40.8, 38.45),
        ("1", 37, 41.9),
        ("2", 30.6, 43.8),
        ("3", 15, 44.2),
        ("4", 30.1, 25.35),
        ("5", 35.3, 27.9),
        ("6", 37, 31.6),
        ("G", 12.1, 44.2),
        ("G", 34, 32.5),
        ("9", 17.35, 20.25),
        ("10", 23.8, 22.2),
        ("G", 22.2, 24.7),
        ("12", 18, 26.6),
        ("13", 22.2, 36.7),
        ("14", 25.1, 36.7),
        ("15", 28.3, 23.1),
        ("G", 26.6, 25.6),
        ("17", 38.4, 25.05),
        ("18", 34.1, 22.2),
        ("19", 38.6, 26.6),
        ("20", 15, 18),
        ("21", 46.3, 32.3),
        ("22", 46.3, 17.7),
        ("23", 3.7, 17.7),
        ("24", 3.3, 32.2),
        ("25", 32.4, 3.4),
        ("26", 17.8, 3.9),
        ("27", 17.8, 46.1),
        ("28", 33.35, 45.55),
        ("G", 43.1, 22.7),
        ("G", 6.9, 27.3),
        ("G", 22.7, 6.9),
        ("G", 27.3, 43.1),
        ("G", 31.6, 9.25),
        ("C", 34.4, 9),
        ("D", 36.3, 9),
        ("R", 38.5, 9),
        ("V", 40.7, 9),
        ("W1 WIND  A", 12.9, 11.2),
    ]:
        silk(label, x, y)
    silk("BLUE DOG", 25, 20, 2, back=True)
    silk("W1   /   WIND   A", 25, 24, 1.4, back=True)
    for i, s in enumerate(["5", "G", "T", "R"]):
        silk(s, 34.8 + i * 2, 38.35, 0.8, back=True)
    silk("5V REG     UART 3V3", 25, 29, 1, back=True)
    failed = route()
    p.ZONE_FILLER(board).Fill(board.Zones())
    p.SaveBoard(str(DEST / (PROJECT + ".kicad_pcb")), board)
    settings = {
        "board": {
            "design_settings": {
                "rules": {
                    "min_clearance": 0.15,
                    "min_track_width": 0.15,
                    "min_copper_edge_clearance": 0.5,
                    "min_hole_clearance": 0.25,
                    "min_hole_to_hole": 0.25,
                    "min_via_diameter": 0.55,
                    "min_through_hole_diameter": 0.3,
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
                    "clearance": 0.15,
                    "track_width": 0.15,
                    "via_diameter": 0.55,
                    "via_drill": 0.3,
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
