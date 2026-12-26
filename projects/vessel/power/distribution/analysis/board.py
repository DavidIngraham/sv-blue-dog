"""KiCad 10 placement, net binding, laminate configuration and copper import for PD1."""

from circuit import OUT, ROOT, TMP, W, H, parts, uid, LIB
import pcbnew as k
import sys, csv


def pt(x, y):
    """Convert board millimetres to a KiCad vector."""
    return k.VECTOR2I(round(x * 1e6), round(y * 1e6))


b = k.BOARD()
b.SetCopperLayerCount(6)
nets = {}
pads = []
layer = [k.F_Cu, k.In2_Cu, k.In3_Cu, k.B_Cu]


def net(n):
    """Get or register a net on the board."""
    if n not in nets:
        nets[n] = k.NETINFO_ITEM(b, n)
        b.Add(nets[n])
    return nets[n]


cache = {}


def footprint(fp, r, x, y, rot=0):
    """Insert a library footprint at millimetre coordinates and rotation in degrees."""
    lib, name = fp.split(":")
    folder = (
        LIB / (lib + ".pretty") if lib != "BlueDog" else ROOT / "libraries/kicad/BlueDog.pretty"
    )
    if fp not in cache:
        cache[fp] = k.FootprintLoad(str(folder), name)
    f = k.Cast_to_FOOTPRINT(cache[fp].Duplicate(False))
    f.SetFPID(k.LIB_ID(lib, name))
    f.SetReference(r)
    f.SetPosition(pt(x, y))
    f.SetOrientationDegrees(rot)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    b.Add(f)
    return f


def draw(x, y, x1, y1, w=0.16, ly=k.F_SilkS):
    """Draw one straight board segment in millimetres."""
    item = k.PCB_SHAPE(b)
    item.SetShape(k.SHAPE_T_SEGMENT)
    item.SetLayer(ly)
    item.SetStart(pt(x, y))
    item.SetEnd(pt(x1, y1))
    item.SetWidth(round(w * 1e6))
    b.Add(item)


def label(x, y, s, h=1, angle=0):
    """Place a front legend in millimetres."""
    t = k.PCB_TEXT(b)
    t.SetText(s)
    t.SetTextSize(pt(h * 0.86, h))
    t.SetTextThickness(round(max(0.12, h * 0.15) * 1e6))
    t.SetTextAngleDegrees(angle)
    t.SetPosition(pt(x, y))
    t.SetLayer(k.F_SilkS)
    b.Add(t)


def design():
    """Bind footprints and write the copper keepout rectangles in millimetres."""
    points = [(0, 0), (W, 0), (W, H), (0, H), (0, 0)]
    for p, q in zip(points, points[1:]):
        draw(*p, *q, 0.05, k.Edge_Cuts)
    for i, (x, y) in enumerate([(5, 5), (W - 5, 5), (5, H - 5), (W - 5, H - 5)]):
        f = footprint("MountingHole:MountingHole_3.2mm_M3", "H" + str(i + 1), x, y)
        f.SetAttributes(
            k.FP_BOARD_ONLY | k.FP_EXCLUDE_FROM_BOM | k.FP_EXCLUDE_FROM_POS_FILES
        )
        pads.append(("BLOCK", "H" + str(i), x, y, 6, 6, 1))
    f = footprint("BlueDog:BlueDog_18mm", "LOGO1", 61, 62)
    f.SetAttributes(
        k.FP_BOARD_ONLY | k.FP_EXCLUDE_FROM_BOM | k.FP_EXCLUDE_FROM_POS_FILES
    )
    for field, value in [("PART_NUMBER", "PD1"), ("BOARD_REV", "D")]:
        f.GetField(field).SetText(value)
    f.SetPosition(pt(47, 49))
    f.Flip(f.GetPosition(), k.FLIP_DIRECTION_LEFT_RIGHT)
    for r, p in parts.items():
        f = footprint(p["fp"], r, p["x"], p["y"], p["rot"])
        f.SetValue(p["val"])
        f.SetPath(k.KIID_PATH("/" + uid("P%02d" % p["sheet"]) + "/" + uid(r)))
        f.SetDNP(p["dnp"])
        found = set()
        for pad in f.Pads():
            num = pad.GetNumber()
            if not num:
                continue
            i = int(num) - 1
            found.add(i)
            n = p["nets"][i]
            if n == "-":
                n = f"unconnected-({r}{'B' if r == 'U30' else ''}-{p['names'][i]}-Pad{num})"
            pad.SetNet(net(n))
            pad.SetPinFunction(p["names"][i])
            x, y = pad.GetPosition()
            rect = pad.GetBoundingBox()
            pads.append(
                (
                    n,
                    r + "." + num,
                    x / 1e6,
                    y / 1e6,
                    rect.GetWidth() / 1e6,
                    rect.GetHeight() / 1e6,
                    int(pad.GetDrillSizeX() > 0),
                )
            )
        assert len(found) == len(p["nets"]), (r, found)
    (TMP / "pads.txt").write_text(
        "".join(" ".join(map(str, row)) + "\n" for row in pads)
    )
    with (OUT / "Placement.csv").open("w", newline="") as file:
        out = csv.writer(file)
        out.writerow(["Ref", "Description", "X mm", "Y mm", "deg", "Top", "8S4P"])
        for r, p in parts.items():
            out.writerow(
                [
                    r,
                    p["val"],
                    p["x"],
                    p["y"],
                    p["rot"],
                    "F",
                    "omit" if p["dnp"] else "fit",
                ]
            )

    legend()


def legend():
    """Keep port names close to the shell and the harness key readable from below."""
    for x, y, name, angle in [
        (14, 14.05, "PV CUT", 0),
        (43, 9.45, "NTC", 0),
        (60, 7, "4S PACK", 90),
        (73, 7, "ESC CUT", 90),
        (86, 7, "ESC", 90),
        (4.5, 14.5, "PORT", 0),
        (4.5, 46.25, "STBD", 0),
        (4.5, 72.05, "RUN", 0),
        (89, 31.75, "HOST 5V", 0),
        (89, 41.75, "NAV 3V3", 0),
        (89, 51.75, "MAST 5V", 0),
        (14.25, 75.75, "BMS", 0),
        (16, 83.75, "VC1", 0),
        (18, 99, "SWD", 0),
        (39.75, 99, "VM CUT", 0),
        (52, 99, "WING", 0),
        (65, 99, "HELM", 0),
        (79, 99, "LAB", 0),
    ]:
        label(x, y, name, 0.82, angle)
    label(80, 74, "LABORATORY", 1.23)
    label(80, 77, "REC15E-2412SZ", 0.92)
    draw(72, 79, 88, 79, 0.18)
    label(80, 81, "12 V    /    ISOLATED", 0.8)
    label(83, 22.5, "PD1", 1.65)
    label(83, 25, "REV D   /   H1", 0.85)
    label(83, 27.25, "DIRECT  4S", 0.85)

    def back(x, y, s, h=0.92, a=0):
        t = k.PCB_TEXT(b)
        t.SetText(s)
        t.SetLayer(k.B_SilkS)
        t.SetMirrored(True)
        t.SetPosition(pt(W - x, y))
        t.SetTextSize(pt(h * 0.86, h))
        t.SetTextThickness(round(max(0.13, h * 0.16) * 1e6))
        t.SetTextAngleDegrees(a)
        b.Add(t)

    def line(x, y, u, v, w=0.16):
        draw(W - x, y, W - u, v, w, k.B_SilkS)

    for x, s in [
        (14.5, "ESC"),
        (27.5, "ESC CUT"),
        (40.5, "PACK"),
        (51, "NTC"),
        (80, "PV CUT"),
    ]:
        back(x, 13, s)
    for x in (14.5, 40.5):
        for y, s in [(3.75, "+"), (9.25, "-")]:
            back(x + 5.25, y, s, 1.12)
    for i, s in enumerate(["HOST 5V", "NAV 3V3", "MAST 5V"]):
        back(6, 32.5 + 10 * i, s)
        back(9, 35.47 + 10 * i, "+", 1.1)
        back(2.125, 35.47 + 10 * i, "-", 1.1)
    for x, y, s in [
        (15, 98, "LAB"),
        (29, 98, "HELM"),
        (42, 98, "WING"),
        (54.25, 86, "VM CUT"),
        (76, 98, "PS1   /   SWD"),
        (78.5, 91, "VC1"),
        (77.5, 83.25, "PACK DATA"),
    ]:
        back(x, y, s)
    for i in range(8):
        y = 20.5 + (i % 4) * 5 + (32 if i >= 4 else 0)
        back(83, y, ("P" if i < 4 else "S") + str(i % 4 + 1), 1.05)
        back(86.3, y - 1.25, "+", 1)
        back(86.3, y + 1.25, "-", 1)
        line(81, y + 2.5, 87, y + 2.5, 0.14)
    for i, name in enumerate(["RUN", "HEART", "RAIL", "OWNER", "MOTION", "GND"]):
        back(86.05, 75.75 + 2.5 * i, name, 0.8)
    # Solar bearing scale surrounding the common Blue Dog mark.
    from math import sin, cos, pi

    for i in range(61):
        a = pi * (1 + i / 60)
        r = 18.5 if i % 5 else 16.75
        line(
            47 + 20 * cos(a),
            47 + 20 * sin(a),
            47 + r * cos(a),
            47 + r * sin(a),
            0.22 if i % 5 == 0 else 0.14,
        )
    for row in range(4):
        for side in [-1, 1]:

            def wave(x):
                return (
                    47 + side * x,
                    50
                    + 1.16 * row
                    + 0.52 * sin(x * 0.69 + 0.36 * row)
                    + 0.38 * sin(0.32 * x),
                )

            for j in range(60):
                line(*wave(12 + j * 0.375), *wave(12 + (j + 1) * 0.375), 0.16)
    back(47, 19.5, "D E C K     /     P O W E R", 1.76)
    back(47, 23, "S V    B L U E   D O G      +      H 1", 0.93)
    for x in [16, 42]:
        line(x - 10, 70, x + 10, 70, 0.22)
        back(x, 73, "LAB   /   ISO" if x == 16 else "DRIVE   /   VM", 1.14)
        back(x, 76, "12V     /     RTN" if x == 16 else "4S     /     GND", 0.9)
    back(67, 69, "PV ARRAY", 1.14)
    line(56, 70.75, 78, 70.75, 0.22)
    back(67, 73, "8S4P    /    PAIR", 0.94)
    back(67, 75.5, "12S8P    /    SOLO", 0.94)
    back(47, 62, "ISOLATE BOTH SOURCES BEFORE SERVICE", 0.82)


def save():
    """Write KiCad's six-layer nominal stack and blue solder mask for rendering."""
    file = OUT / "PD1.kicad_pcb"
    k.SaveBoard(str(file), b)
    sys.path.insert(0, str(ROOT))
    from libraries.kicad.finish import finish

    finish(file)


def copper():
    """Load routed segments and plated through vias. In1 is the continuous return."""
    rows = (TMP / "tracks.txt").read_text().splitlines()
    used = set()
    for row in rows:
        n, z, x, y, X, Y, w = row.split()
        if z not in ("0", "v"):
            used.update([(n, x, y), (n, X, Y)])
    for row in rows:
        n, z, x, y, X, Y, w = row.split()
        if z == "v" and n != "GND" and (n, x, y) not in used:
            continue
        if z == "v":
            t = k.PCB_VIA(b)
            t.SetPosition(pt(float(x), float(y)))
            t.SetDrill(round((0.25 if float(w) < 0.65 else 0.4) * 1e6))
            t.SetLayerPair(k.F_Cu, k.B_Cu)
        else:
            t = k.PCB_TRACK(b)
            t.SetLayer(layer[int(z)])
            t.SetStart(pt(float(x), float(y)))
            t.SetEnd(pt(float(X), float(Y)))
        t.SetWidth(round(float(w) * 1e6))
        t.SetNet(net(n))
        b.Add(t)

    def pour(ly, n, x1, y1, x2, y2):
        z = k.ZONE(b)
        z.SetLayer(ly)
        z.SetNet(net(n))
        z.SetAssignedPriority(0 if n == "GND" else 1)
        z.SetLocalClearance(180000)
        z.SetMinThickness(160000)
        z.SetPadConnection(k.ZONE_CONNECTION_FULL)
        poly = z.Outline()
        poly.NewOutline()
        boundary = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
        if n == "BANK" and ly == k.In2_Cu:
            boundary = [
                (x1, y1),
                (x2, y1),
                (x2, y2),
                (54, y2),
                (54, 86),
                (45, 86),
                (45, y2),
                (x1, y2),
            ]
        if n == "GND":
            boundary = [
                (x1, y1),
                (x2, y1),
                (x2, 73),
                (66, 73),
                (66, 92),
                (70.5, 92),
                (70.5, H - 0.5),
                (x1, H - 0.5),
            ]
        for x, y in boundary:
            poly.Append(round(x * 1e6), round(y * 1e6))
        b.Add(z)

    for ly in [k.In1_Cu, k.In4_Cu]:
        pour(ly, "GND", 0.5, 0.5, W - 0.5, H - 0.5)
    for args in [
        ("PV_SUM", 27.5, 14, 30.25, 76),
        ("BANK", 52, 2, 64, 11),
        ("SW_A", 41.75, 14, 47, 26),
        ("SW_B", 52, 16, 57, 28),
        ("BUCK_IN", 32, 10, 40, 15),
        ("BOOST_OUT", 59, 12, 67, 16),
        ("PV_IN", 32, 18, 36, 23),
    ]:
        pour(k.F_Cu, *args)
    pour(k.In2_Cu, "BANK", 31, 1, W - 1, 71)
    pour(k.In3_Cu, "PV_SUM", 7, 2, 31, 77)
    # Filled and capped vias beneath the BQ25756E exposed pad.
    for bus, xs, ys in [
        ("GND", (48.4, 49.5, 50.6), (31.15, 32.25, 33.35, 34.45)),
        ("BANK", (49.625,), (70.15, 83.75)),
        ("BANK", (53, 55, 60, 62), (3, 8, 10)),
        ("PV_SUM", (29.75, 28.5), tuple(17 + 7.875 * i + 3 for i in range(8))),
    ]:
        for x, y in [(x, y) for x in xs for y in ys]:
            if bus != "GND" and any(
                abs(x - px) < a / 2 + 0.5 and abs(y - py) < c / 2 + 0.5
                for padnet, _, px, py, a, c, _ in pads
                if padnet != bus or x != 49.625
            ):
                continue
            for row in rows:
                n, z, *values = row.split()
                if n == bus and z != "v":
                    continue
                a, c, u, v, w = map(float, values)
                dx, dy = u - a, v - c
                t = max(
                    0,
                    min(
                        1, ((x - a) * dx + (y - c) * dy) / max(1e-10, dx * dx + dy * dy)
                    ),
                )
                if (x - a - t * dx) ** 2 + (y - c - t * dy) ** 2 < (0.46 + w / 2) ** 2:
                    break
            else:
                t = k.PCB_VIA(b)
                t.SetPosition(pt(x, y))
                t.SetDrill(200000)
                t.SetWidth(500000)
                t.SetNet(net(bus))
                t.SetLayerPair(k.F_Cu, k.B_Cu)
                b.Add(t)
                print(bus, x, y)


if __name__ == "__main__":
    design()
    if "--routed" in sys.argv:
        copper()
    save()
