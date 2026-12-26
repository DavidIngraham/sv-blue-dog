"""Rebuild the E1, F4 and F5 KiCad review projects from the checkout with KiCad 10 Python.

Compile ethernet_route.cpp into build/analysis/ais/ethernet/router.exe first.
Running this replaces the candidate native designs, reports are generated separately.
All board coordinates in mm from the top left. Net lists follow pin-number order.
"""

import math, shutil, subprocess, uuid, csv
from pathlib import Path
import pcbnew as p

base = Path("projects/vessel/sensors/ais/cad")
work = Path("build/analysis/ais/ethernet")
stock = Path("C:/Program Files/KiCad/10.0/share/kicad/footprints")
src = p.LoadBoard(str(base / "n1/Node_AIS.kicad_pcb"))


def uid(s):
    """Return a stable project-scoped KiCad identifier."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, project + s))


def pt(x, y):
    """Map local millimetres to the sheet coordinate system in nanometres."""
    return p.VECTOR2I_MM(x + 70, y + 50)


def init(name, width, height):
    """Initialize a blank four-layer design and a project-local library."""
    global project, d, lib, parts, b, w, h, nets, conn
    project = name
    w, h = width, height
    d = Path("projects/ethernet_ais/cad") / name
    lib = d / "Local.pretty"
    lib.mkdir(parents=True, exist_ok=True)
    parts = {}
    nets = {}
    conn = {}
    b = p.BOARD()
    b.SetCopperLayerCount(4)
    b.GetDesignSettings().SetBoardThickness(p.FromMM(1.6))
    for ext in ["fp", "sym"]:
        t = "fp" if ext == "fp" else "sym"
        (d / (t + "-lib-table")).write_text(
            "("
            + t
            + '_lib_table (version 7) (lib (name "Local")(type "KiCad")(uri "${KIPRJMOD}/Local.'
            + ("pretty" if t == "fp" else "kicad_sym")
            + '")(options "")(descr "E1 candidate")))'
        )
    left = 1 if name == "E2" else 0
    for x, y, u, v in [
        (left, 0, w, 0),
        (w, 0, w, h),
        (w, h, left, h),
        (left, h, left, 0),
    ]:
        a = p.PCB_SHAPE(b)
        a.SetLayer(p.Edge_Cuts)
        a.SetStart(pt(x, y))
        a.SetEnd(pt(u, v))
        a.SetWidth(50000)
        b.Add(a)


def custom(name, pads, box=None, model=None):
    """Create local land patterns from pad rectangles, optional finished hole in mm."""
    s = f'(footprint "{name}"(version 20260206)(generator "pcbnew")(layer "F.Cu")'
    for i, x, y, u, v, *hole in pads:
        typ = "thru_hole circle" if hole else "smd rect"
        layers = (
            f'(drill {hole[0]})(layers "*.Cu" "*.Mask")'
            if hole
            else '(layers "F.Cu" "F.Mask"'
            + ("" if name == "Can" else ' "F.Paste"')
            + ")"
        )
        s += f'(pad "{i}" {typ}(at {x} {y})(size {u} {v}){layers})'
    if name == "Can":
        for u in (-20, 20):
            for v in (-16, 16):
                s += f'(fp_rect(start {u - 1} {v - 1})(end {u + 1} {v + 1})(stroke(width 0.05)(type default))(fill none)(layer "F.CrtYd"))'
    if box:
        for layer, ofs in [("F.Fab", 0), ("F.CrtYd", 0.25)]:
            x, y, u, v = box
            s += f'(fp_rect(start {x - ofs} {y - ofs})(end {u + ofs} {v + ofs})(stroke(width 0.05)(type default))(fill none)(layer "{layer}"))'
    if model:
        s += (
            '(model "${KIPRJMOD}/'
            + model
            + '.step"(offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))'
        )
    (lib / (name + ".kicad_mod")).write_text(s + ")")


def add(r, val, fp, ns, x, y, a=0, names="", section="RF"):
    """Bind ordered pin nets and place the footprint at a local coordinate in mm."""
    if ":" in fp:
        k, t = fp.split(":")
        shutil.copyfile(
            stock / (k + ".pretty") / (t + ".kicad_mod"), lib / (t + ".kicad_mod")
        )
        if project == "E2" and r == "R2":
            # This land is reserved for manual SAW bypass experiments.
            file = lib / (t + ".kicad_mod")
            file.write_text(file.read_text().replace(' "F.Paste"', ""))
        if r in ["J1", "L12"] and project in ("E1", "E2"):
            file = lib / (t + ".kicad_mod")
            file.write_text(
                file.read_text().replace(
                    "${KICAD10_3DMODEL_DIR}/" + k + ".3dshapes/" + t + ".step",
                    "${KIPRJMOD}/" + ("SMA" if r == "J1" else "CMC") + ".step",
                )
            )
    else:
        t = fp
    f = p.FootprintLoad(str(lib), t)
    f.SetFPID(p.LIB_ID("Local", t))
    f.SetReference(r)
    f.SetValue(val)
    # Keep the N1-derived RF geometry and compact the other functional groups
    # around the existing shield. H1–H4 are already in final board coordinates.
    if project in ("E1", "E2") and not r.startswith("H"):
        if section == "RF":
            x -= 1
            y -= 5
            if r.startswith("TP"):
                x = 6 + int(r[2:]) * 3
        elif section == "LAN":
            x -= 21
            y += 2
            if r == "T1":
                x = 40
            elif r in ("C25", "C26", "C27", "R5", "R6"):
                x, y, a = {
                    "C25": (34, 36, 180),
                    "C26": (38, 36, 0),
                    "C27": (27.5, 36, 180),
                    "R5": (42, 36, 180),
                    "R6": (46, 36, 0),
                }[r]
            elif r == "J3":
                y = 74
            elif r in ("D4", "D5"):
                y = 71
                a = 0
            elif r in ("R14", "R15"):
                x = 31.6 if r == "R14" else 48.4
                y = 70
                a = -90
            elif r == "C34":
                x = 26
        else:
            x -= 12
            y -= 2
            if r in ("C46", "J2", "C47"):
                x += 5
                if r == "C46":
                    x = 12
                    y = 68.5
            elif r == "F1":
                x = 8.2
            elif r in ("U3", "C44", "C45"):
                x -= 3
            elif r in ("C42", "C43"):
                x -= 1.5
    if project == "E2":
        x, y, a = compact(r, section, x, y, a)
    f.SetPosition(pt(x, y))
    f.SetOrientationDegrees(a)
    f.Reference().SetVisible(False)
    f.Value().SetVisible(False)
    f.SetExcludedFromBOM(project == "E2" and r.startswith(("H", "TP")))
    f.SetDNP(val.startswith("DNP"))
    path = p.KIID_PATH()
    for j in ["", r]:
        path.push_back(p.KIID(uid(j)))
    f.SetPath(path)
    b.Add(f)
    ns = ns.split() if isinstance(ns, str) else ns
    labels = names.split() if names else ["~"] * len(ns)
    assert len(labels) == len(ns), (r, labels, ns)
    parts[r] = (f, val, t, ns, labels, section)
    for pad in f.Pads():
        if not pad.GetNumber():
            continue
        j = int(pad.GetNumber()) - 1
        n = ns[j]
        if n == "-":
            n = (
                "unconnected-("
                + r
                + "-"
                + (labels[j] + "-" if labels[j] != "~" else "")
                + "Pad"
                + str(j + 1)
                + ")"
            )
        else:
            n = "/" + n
        if n not in nets:
            net = p.NETINFO_ITEM(b, n)
            b.Add(net)
            nets[n] = net
        pad.SetNet(nets[n])
        pad.SetPinFunction("" if labels[j] == "~" else labels[j])
        pad.SetPinType("passive" if ns[j] != "-" else "passive+no_connect")
        conn.setdefault(n, []).append(pad)


def sm(r, val, ns, x, y, a=0, size="0603", sec="RF"):
    """Place a metric two-terminal passive from an imperial package size."""
    k = r[0]
    group = {"R": "Resistor", "C": "Capacitor", "L": "Inductor", "F": "Fuse"}[k]
    metric = {
        "0603": "1608",
        "0805": "2012",
        "1206": "3216",
        "1812": "4532",
        "0402": "1005",
    }[size]
    add(r, val, f"{group}_SMD:{k}_{size}_{metric}Metric", ns, x, y, a, section=sec)


def radio():
    """Adapt N1 radio pin groups for coax input and Ethernet SPI."""
    for j in ["WL33", "Tune", "TPD1E01"]:
        shutil.copy(base / ("n1/Node.pretty/" + j + ".kicad_mod"), lib)
    for j in ["WL33", "TPD1E01"]:
        shutil.copy(base / ("n1/" + j + ".step"), d)
    mapping = {
        "Net-(C1-~-Pad2)": "LC1",
        "Net-(C2-~-Pad1)": "LC2",
        "Net-(C3-~-Pad1)": "LC3",
        "Net-(C3-~-Pad2)": "LC4",
        "Net-(L5-~-Pad1)": "SMPS",
        "+3V3": "V_RF",
    }
    for f in sorted(src.GetFootprints(), key=lambda z: z.GetReference()):
        r = f.GetReference()
        if r in "J1 T1 U2 L7 C14 C15 J2 R2 R3 SH1".split():
            continue
        pads = sorted(
            [a for a in f.Pads() if a.GetNumber()], key=lambda a: int(a.GetNumber())
        )
        ns = [
            mapping.get(
                a.GetNetname(),
                a.GetNetname().lstrip("/").replace("Net-(U1-", "").rstrip(")"),
            )
            if not a.GetNetname().startswith("unconnected")
            else "-"
            for a in pads
        ]
        x, y = p.ToMM(f.GetPosition())
        x -= 70
        y -= 75
        labels = ""
        if r == "U1":
            ns[10:12] = ["-", "-"]
            ns[41:45] = ["CS", "SCK_IN", "MISO", "MOSI_IN"]
            ns[3] = "IRQ"
            labels = " ".join(a.GetPinFunction().split("_")[0] for a in pads)
        if r.startswith("TP"):
            x = 21 + int(r[2:]) * 3
            y = 42
        if r == "C11":
            x = 48
            y = 29.5
        add(
            r,
            f.GetValue(),
            f.GetFPIDAsString().replace("Node:", ""),
            ns,
            x,
            y,
            f.GetOrientationDegrees(),
            labels,
        )
    add(
        "J1",
        "132134",
        "Connector_Coaxial:SMA_Amphenol_132134_Vertical",
        "COAX GND",
        7,
        15.44,
        0,
        "RF SH",
    )
    for i, y in enumerate([13.7, 17.18]):
        add(
            "D" + str(2 + i),
            "BAT15-03W",
            "Diode_SMD:D_SOD-323",
            "COAX GND" if i == 0 else "GND COAX",
            13.3,
            y,
            90 if i == 0 else -90,
            "K A",
        )
    sm("C14", "100p C0G", "COAX PRE", 16.65, 15.44)
    sm("L7", "100n", "PRE GND", 18.1, 12.7, 90)
    sm("L8", "180n", "PRE SAW_IN", 20.15, 15.44)
    sm("C15", "2p C0G", "SAW_IN GND", 21.8, 18.2, -90)
    custom(
        "TB0436A",
        [
            (1, -1.27, -2, 0.8, 1),
            (2, 0, -2, 0.8, 1),
            (3, 1.27, -2, 0.8, 1),
            (4, 3, -1.27, 1, 0.8),
            (5, 3, 1.27, 1, 0.8),
            (6, 1.27, 2, 0.8, 1),
            (7, 0, 2, 0.8, 1),
            (8, -1.27, 2, 0.8, 1),
            (9, -3, 1.27, 1, 0.8),
            (10, -3, -1.27, 1, 0.8),
        ],
        [-3.5, -2.5, 3.5, 2.5],
        "SAW",
    )
    add(
        "FL1",
        "TB0436A",
        "TB0436A",
        "GND GND GND SAW_OUT GND GND GND GND SAW_IN GND",
        26.5,
        14.17,
        0,
        "G1 G2 G3 OUT RET2 G6 G7 G8 IN RET1",
    )
    sm("C16", "2p C0G", "SAW_OUT GND", 31.25, 10.35, 90)
    sm("L9", "180n", "SAW_OUT ANT", 33.4, 12.9)
    sm("R2", "DNP 0R", "PRE ANT", 27, 20, 0, "1206")
    sm("L10", "600R@100M", "V33 V_RF", 18, 33, 0, "0805")
    sm("C17", "10u", "V_RF GND", 21, 34, -90, "0805")
    sm("R3", "33R", "SCK_IN SCK", 42, 36.2, -90)
    sm("R4", "33R", "MOSI_IN MOSI", 44, 36.2, -90)
    custom(
        "Can",
        [(1, i, y, 3, 1.3) for y in (-16, 16) for i in range(-18, 19, 6)]
        + [
            (1, x, i, 1.3, 3)
            for x in (-20, 20)
            for i in range(-12, 13, 6)
            if not (x < 0 and i == -6)
        ],
        model="Shield",
    )
    add("SH1", "40x32x6 tin", "Can", "GND", 35, 23)


def ethernet():
    """Place the controller and isolated interface with both winding polarities reversed."""
    e = "LAN"
    add(
        "U2",
        "ENC424J600-I/PT",
        "Package_QFP:TQFP-44_10x10mm_P0.8mm",
        "GND XO XI V_PHY - - - - - - BIAS V_PHY GND GND V_PHY RIP RIN V_PHY GND TOP TON GND - IRQ - - - - - - - GND GND CS SO MOSI SCK - - - - GND CAP V33",
        61,
        42,
        0,
        "VSSOSC OSC2 OSC1 VDDOSC AD4 AD5 AD6 AD7 LEDB LEDA RBIAS VDDPLL VSSPLL VSSRX VDDRX TPIN+ TPIN- VDDTX VSSTX TPOUT+ TPOUT- VSSTX CLKOUT INT/SPISEL AD8 AD9 AD10 AD11 AD12 AD13 AD14 PSPCFG0 VSS CS SO SI SCK AD0 AD1 AD2 AD3 VSS VCAP VDD",
        e,
    )

    def m(r, val, n, x, y, a=0, s="0603"):
        sm(r, val, n, x, y, a, s, e)

    m("R5", "33R", "SO MISO", 64, 33, 90)
    m("R6", "10k", "CS V33", 66, 33, 90)
    m("R7", "10k", "IRQ V33", 70, 45.2)
    m("R8", "12.4k 1%", "BIAS GND", 52, 46, 180)
    m("L11", "120R@100M", "V33 V_PHY", 52, 51, -90, "0805")
    for i, (x, y, a) in enumerate(
        [(52.6, 41, 90), (55, 50, 180), (59, 50, 0), (62, 50, 180), (54, 54, 0)]
    ):
        m(
            "C" + str(20 + i),
            "100n" if i != 4 else "10u",
            "V_PHY GND",
            x,
            y,
            a,
            "0603" if i != 4 else "0805",
        )
    m("C25", "100n", "V33 GND", 56, 33, 180)
    m("C26", "22u 10V", "CAP GND", 59.5, 33, 0, "0805")
    m("C27", "10u", "V33 GND", 56, 30, 0, "0805")
    add(
        "Y2",
        "25MHz CL12",
        "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
        "XI GND XO GND",
        51.7,
        37.75,
        0,
        section=e,
    )
    m("C28", "18p", "XI GND", 50, 41.8, -90)
    m("C29", "18p", "XO GND", 52, 34, 90)
    for i, (x, y, n, a) in enumerate(
        [
            (56, 52, "RIP RXCT", 180),
            (60, 52, "RIN RXCT", 0),
            (63, 52, "TOP V_PHY", 180),
            (67, 52, "TON V_PHY", 0),
        ]
    ):
        m("R" + str(9 + i), "49.9R 1%", n, x, y, a)
    m("C30", "10n", "RXCT GND", 61.5, 54.5)
    m("C31", "6.8n", "RIP RP", 56.55, 55, -90)
    m("C32", "6.8n", "RIN RN", 59.1, 55, -90)
    m("R13", "10R 1%", "V_PHY TXCT", 65, 55, -90)
    m("C33", "10n", "TXCT GND", 67.3, 55, -90)
    custom(
        "HX",
        [
            (
                i,
                (-4.445 + 1.27 * (i - 1)) if i <= 8 else (4.445 - 1.27 * (i - 9)),
                4.265 if i <= 8 else -4.265,
                0.76,
                1.67,
            )
            for i in range(1, 17)
        ],
        [-6.35, -5.1, 6.35, 5.1],
        "Pulse",
    )
    add(
        "T1",
        "H1102NL",
        "HX",
        "TON TXCT TOP - - RN - RP RX_P CT_R RX_N - - TX_P CT_T TX_N",
        68,
        62.5,
        180,
        "TD1 TC TD2 NC4 NC5 RD1 RC RD2 RX2 RCT RX1 NC12 NC13 TX2 TCT TX1",
        e,
    )
    m("R14", "75R", "CT_R BOB", 57.825, 69.8, -90)
    m("R15", "75R", "CT_T BOB", 64.175, 69.8, -90)
    m("C34", "1n 2kV", "BOB GND", 49, 69, 180, "1812")
    for i, (x, ns) in enumerate([(57.825, "RX_P RX_N"), (64.175, "TX_P TX_N")]):
        add(
            "D" + str(4 + i),
            "RClamp0521H",
            "Diode_SMD:D_SOD-323",
            ns,
            x,
            73,
            0,
            section=e,
        )
    add(
        "J3",
        "5-103635-3",
        "MTE4",
        "RX_P RX_N TX_P TX_N",
        57.19,
        76,
        0,
        "RX+ RX- TX+ TX-",
        e,
    )


def power():
    """Place input protection and the nonisolated regulator."""
    e = "DC"
    add("J2", "5-103635-1", "MTE2", "RAW RETURN", 18, 76, 0, "12V RTN", e)
    add(
        "F1",
        "750mA 32V",
        "Fuse:Fuse_1206_3216Metric",
        "RAW FUSED",
        18,
        70,
        90,
        section=e,
    )
    add("D6", "SS16", "Diode_SMD:D_SMA", "PROT FUSED", 18, 64, 90, "K A", e)
    add("D7", "SMBJ15A", "Diode_SMD:D_SMB", "PROT RETURN", 24.5, 63.4, 0, "K A", e)
    add(
        "L12",
        "DLW5BTM501SQ2L",
        "Inductor_SMD:L_CommonModeChoke_Murata_DLW5BTMxxxSQ2x_5x5mm",
        "PROT RETURN GND DC",
        23,
        54,
        90,
        "P1 N1 N2 P2",
        e,
    )
    for i, (n, x, y, s) in enumerate(
        [
            ("PROT RETURN", 23, 58.5, "0805"),
            ("DC GND", 23, 49.6, "0805"),
            ("VIN GND", 30, 49, "1206"),
            ("VIN GND", 30, 51.4, "0805"),
            ("V33 GND", 38, 49, "1206"),
            ("V33 GND", 38, 51.4, "0805"),
            ("RAW GND", 14, 72, "1206"),
            ("RETURN GND", 24, 72, "1206"),
        ]
    ):
        sm(
            "C" + str(40 + i),
            [
                "100n 50V",
                "1u 50V",
                "10u 50V",
                "100n 50V",
                "22u 10V",
                "100n",
                "1n 1kV",
                "1n 1kV",
            ][i],
            n,
            x,
            y,
            0,
            s,
            e,
        )
    sm("L13", "120R@100M", "DC VIN", 25.8, 46.2, 0, "1206", e)
    add(
        "U3",
        "TSR 1-2433",
        "Converter_DCDC:Converter_DCDC_TRACO_TSR-1_THT",
        "VIN GND V33",
        35,
        59,
        0,
        "IN RTN OUT",
        e,
    )


def text(x, y, s, sz=1):
    """Add a front silkscreen legend at the given millimetre position."""
    t = p.PCB_TEXT(b)
    t.SetText(s)
    t.SetPosition(pt(x, y))
    t.SetLayer(p.F_SilkS)
    t.SetTextSize(p.VECTOR2I_MM(sz, sz))
    t.SetTextThickness(p.FromMM(0.16))
    b.Add(t)


def plane(layer, n, pts):
    """Create a net-specific polygon from millimetre vertices."""
    z = p.ZONE(b)
    z.SetLayer(layer)
    z.SetAssignedPriority(1 if n == "V_RF" else 0)
    z.SetNet(nets["/" + n])
    z.SetPadConnection(p.ZONE_CONNECTION_FULL)
    z.SetLocalClearance(180000)
    z.SetMinThickness(160000)
    poly = p.SHAPE_LINE_CHAIN()
    for v in pts:
        poly.Append(pt(*v))
    poly.SetClosed(True)
    z.AddPolygon(poly)
    b.Add(z)


def track(net, a, c, width=0.2, layer=0):
    """Add one straight surface segment of the specified width in mm."""
    t = p.PCB_TRACK(b)
    t.SetNet(nets["/" + net])
    t.SetLayer(p.F_Cu if layer == 0 else p.B_Cu)
    t.SetStart(pt(*a))
    t.SetEnd(pt(*c))
    t.SetWidth(p.FromMM(width))
    b.Add(t)


def via(n, x, y):
    """Insert a plated 0.3 mm through drill with 0.5 mm land."""
    t = p.PCB_VIA(b)
    t.SetNet(nets["/" + n])
    t.SetPosition(pt(x, y))
    t.SetWidth(500000)
    t.SetDrill(300000)
    t.SetLayerPair(p.F_Cu, p.B_Cu)
    b.Add(t)


def route():
    """Route the receiver with the compiled grid search and add reference planes."""
    rows = []
    jobs = []
    cols = list(nets)
    for n, pads in conn.items():
        i = cols.index(n) + 1
        pts = []
        for a in pads:
            bb = a.GetBoundingBox()
            x, y = p.ToMM(a.GetPosition())
            x -= 70
            y -= 50
            u, v = p.ToMM(bb.GetSize())
            thru = a.GetDrillSize().x > 0
            rows.append((i, 2 if thru else 0, x, y, u, v, "pad"))
            if n in ("/GND", "/V33", "/V_RF"):
                if (
                    n == "/V_RF"
                    and a.GetParentFootprint().GetReference() == "U1"
                    and a.GetNumber() == "3"
                ):
                    jobs.append((-34, i, 3, x, y, 46.3, 20.225, n))
                elif not thru:
                    jobs.append((1 if n == "/V_RF" else 5, i, 4, x, y, x, y, n))
            else:
                pts.append((x, y))
        # Stagger the four bottom-edge MCU escapes before routing longer connections.
        escapes = {"/MISO": 42.6, "/CS": 41.1, "/MOSI_IN": 43.35, "/SCK_IN": 41.85}
        if n in escapes:
            pts.sort(key=lambda a: a[1])
            x, y = pts[0]
            dest = (escapes[n] - 1, 24.9)
            jobs.append((-100, i, 3, x, y, *dest, n))
            pts[0] = dest
        tree = pts[:1]
        todo = pts[1:]
        while todo:
            delta, start, end = min((math.dist(a, c), a, c) for a in tree for c in todo)
            priority = (
                -20
                if n[1:]
                in "NRST VLXSD VCAP SCK_IN CS MISO MOSI_IN IRQ VFBSD SWCLK SWDIO TOP TON RIP RIN RP RN RX_P RX_N TX_P TX_N RF OSCIN OSCOUT LC1 LC2 LC3 LC4 ANT COAX SAW_IN SAW_OUT PRE XI XO".split()
                else 0
            )
            if n in ["/MISO", "/CS", "/IRQ"]:
                priority = -32
            if n == "/VFBSD":
                priority = -29
            jobs.append((delta + priority, i, 3, *start, *end, n))
            tree.append(end)
            todo.remove(end)
    rows += [(-1, 2, x, y, 6.4, 6.4, "hole") for x, y in MOUNTS]
    # Reserve a copper-free band between the two transformer windings.
    if project == "E2":
        rows.extend([(-1, 2, x, y, 2.4, 2.4, "fid") for x, y in FIDS])
    if project == "E2":
        rows.append((-1, 2, 0, h / 2, 2.8, h, "edge"))
    rows += [(-1, 2, 40, h - 13.5, 18, 5, "gap")]
    rows += [
        (-1, 2, w + 1, h / 2, 2.8, h, "edge"),
        (-1, 2, w / 2, h + 1, w, 2.8, "edge"),
    ]
    rows += [j[1:] for j in sorted(jobs)]
    data = "".join(" ".join(map(str, r)) + "\n" for r in rows)
    out = subprocess.run(
        [str(work / "router.exe")],
        input=data,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    if out.stderr:
        raise RuntimeError(out.stderr)
    for line in out.stdout.splitlines():
        i, l, x, y, u, v = map(float, line.split())
        n = cols[int(i) - 1][1:]
        if l == 2:
            via(n, x, y)
        else:
            track(n, (x, y), (u, v), 0.15, int(l))
    outline = [
        (0, 0),
        (w, 0),
        (w, h),
        (49, h),
        (49, h - 15),
        (31, h - 15),
        (31, h),
        (0, h),
    ]
    plane(
        p.In2_Cu,
        "V_RF",
        [
            (16.8, 7),
            (52, 7),
            (52, 33.5),
            (14, 33.5),
            (14, 40),
            (7, 40),
            (7, 32),
            (16.8, 32),
        ],
    )
    for layer, n in [
        (p.In1_Cu, "GND"),
        (p.In2_Cu, "V33"),
        (p.B_Cu, "GND"),
        (p.F_Cu, "GND"),
    ]:
        plane(layer, n, outline)


def schematic():
    """Draw orthogonal circuits on a 50 mil grid, then split wires at real branches."""
    libs = []
    body = []
    pins = {}
    lines = []
    placed = set()

    def mm(x):
        return round(1.27 * x, 5)

    def xy(x, y):
        return f"{mm(x)} {mm(y)}"

    def note(s, x, y, h=1.8):
        body.append(
            f'(text "{s}"(exclude_from_sim no)(at {xy(x, y)} 0)(effects(font(size {h} {h}))(justify left bottom))(uuid "{uid(s + str(x) + str(y))}"))'
        )

    def label(n, x, y, left=False):
        body.append(
            f'(label "{n}"(at {xy(x, y)} {180 if left else 0})(effects(font(size 1.1 1.1))(justify {"right" if left else "left"} bottom))(uuid "{uid(n + str(x) + str(y))}"))'
        )

    def line(n, *points):
        for a, c in zip(points, points[1:]):
            if a != c:
                assert a[0] == c[0] or a[1] == c[1], (n, a, c)
                lines.append((n, a, c))

    def rail(n, y, x, u):
        line(n, (x, y), (u, y))
        label(n, x, y)

    def prop(k, v, x, y, hidden=False, side=False):
        return (
            f'(property "{k}" "{v}"(at {xy(x, y)} 0)(effects(font(size 1.14 1.14))'
            + ("(hide yes)" if hidden else "")
            + ("(justify left)" if side else "")
            + "))"
        )

    def rect(a, c, u, v):
        return f"(rectangle(start {xy(a, -c)})(end {xy(u, -v)})(stroke(width 0.23)(type default))(fill(type background)))"

    def path(*pts):
        return (
            "(polyline(pts"
            + "".join(f"(xy {xy(a, -c)})" for a, c in pts)
            + ")(stroke(width 0.24)(type default))(fill(type none)))"
        )

    def emit(r, x, y, coords, art, tx, ty, small=False, side=False):
        assert r not in placed
        placed.add(r)
        f, v, t, ns, names, group = parts[r]
        assert set(coords) == set(range(1, len(ns) + 1)), r
        hdr = (
            prop("Reference", r.rstrip("0123456789"), tx, -ty, side=side)
            + prop("Value", v, tx, -ty - 1.6, side=side)
            + prop("Footprint", "Local:" + t, 0, 0, True)
        )
        sym = (
            f'(symbol "Local:{r}"(in_bom {"no" if f.IsExcludedFromBOM() else "yes"})(on_board yes)(pin_names(offset 0.7)'
            + ("(hide yes)" if small else "")
            + ")"
            + ("(pin_numbers(hide yes))" if small else "")
            + hdr
            + f'(symbol "{r}_1_1"'
            + art
        )
        ids = ""
        for j, (n, nm) in enumerate(zip(ns, names), 1):
            u, q, ang = coords[j]
            typ = "passive"
            if r == "U2" and n in ("SO", "IRQ"):
                typ = "output"
            if r == "U2" and n in ("SCK", "CS", "MOSI"):
                typ = "input"
            if r == "U1" and n in ("SCK_IN", "CS", "MOSI_IN"):
                typ = "output"
            if r == "U1" and n in ("IRQ", "MISO"):
                typ = "input"
            if r == "U3" and n == "V33":
                typ = "power_out"
            if r == "U2" and n == "V33":
                typ = "power_in"
            sym += f'(pin {typ} line(at {xy(u, -q)} {ang})(length 2.54)(name "{nm}"(effects(font(size 1 1))))(number "{j}"(effects(font(size .85 .85)))))'
            ids += f'(pin "{j}"(uuid "{uid(r + ":" + str(j))}"))'
            a, c = x + u, y + q
            if n == "-":
                body.append(
                    f'(no_connect(at {xy(a, c)})(uuid "{uid(r + "nc" + str(j))}"))'
                )
            else:
                pins[(a, c)] = (n, r, j)
        libs.append(sym + "))")
        props = (
            prop("Reference", r, x + tx, y + ty, side=side)
            + prop("Value", v, x + tx, y + ty + 1.6, side=side)
            + prop("Footprint", "Local:" + t, x, y, True)
        )
        body.append(
            f'(symbol(lib_id "Local:{r}")(at {xy(x, y)} 0)(unit 1)(in_bom {"no" if f.IsExcludedFromBOM() else "yes"})(on_board yes)(dnp {"yes" if f.IsDNP() else "no"})(uuid "{uid(r)}"){props}{ids}(instances(project "{project}"(path "/{uid("")}"(reference "{r}")(unit 1)))))'
        )

    def block(r, x, y, w, h, left, right, base=()):
        coords = {i: (-w - 2, z - y, 0) for i, z in left}
        coords.update({i: (w + 2, z - y, 180) for i, z in right})
        coords.update({i: (z - x, h + 2, 90) for i, z in base})
        emit(r, x, y, coords, rect(-w, -h, w, h), 0, -h - 3.6)

    def passive(r, x, y, vert=False, rev=False):
        def draw(*ps):
            return path(*[(v, u) if vert else (u, v) for u, v in ps])

        a = (0, -4, 270) if vert else (-4, 0, 0)
        c = (0, 4, 90) if vert else (4, 0, 180)
        art = draw((-2, 0), (-0.45, 0)) + draw((0.45, 0), (2, 0))
        if r[0] == "C":
            art += draw((-0.45, -1.5), (-0.45, 1.5)) + draw((0.45, -1.5), (0.45, 1.5))
        elif r[0] == "L":
            art = draw(
                (-2, 0),
                *[
                    (-2 + j / 10, -abs(math.sin(j * math.pi / 10)))
                    for j in range(1, 41)
                ],
            )
        elif r[0] == "D":
            k = 1 if rev else -1
            art = (
                draw((2 * k, 0), (k, 0))
                + draw((-2 * k, 0), (-k, 0))
                + draw((k, -1.25), (k, 1.25))
                + draw((-k, -1.25), (k, 0), (-k, 1.25), (-k, -1.25))
            )
            if r in ["D1", "D4", "D5"]:
                art = draw((-2, 0), (2, 0)) + draw(
                    (-1, -1.2), (1, 1.2), (1, -1.2), (-1, 1.2), (-1, -1.2)
                )
        else:
            art = rect(-0.8, -2, 0.8, 2) if vert else rect(-2, -0.8, 2, 0.8)
        emit(
            r,
            x,
            y,
            {1: c if rev else a, 2: a if rev else c},
            art,
            2 if vert else 0,
            -0.8 if vert else -3.7,
            True,
            vert,
        )

    def drop(r, x, y, z, rev=False):
        mid = {
            "R7": 39,
            "R12": 40,
            "C33": 65,
            "C30": 104,
            "C10": 117,
            "R15": 73,
            "R13": 40,
            "R8": 117,
        }.get(r, (y + z) // 2)
        passive(r, x, mid, True, rev)
        n, m = parts[r][3][:: (-1 if rev else 1)]
        line(n, (x, y), (x, mid - 4))
        line(m, (x, mid + 4), (x, z))

    def tp(r, x, y):
        emit(
            r,
            x,
            y,
            {1: (0, 0, 90)},
            "(circle(center 0 3.81)(radius 1.27)(stroke(width .25)(type default))(fill(type none)))",
            0,
            -7,
            True,
        )

    def osc(r, x, y):
        emit(
            r,
            x,
            y,
            {1: (-5, 0, 0), 2: (-2, 5, 90), 3: (5, 0, 180), 4: (2, 5, 90)},
            rect(-1, -2, 1, 2)
            + path((-3, 0), (-2, 0))
            + path((2, 0), (3, 0))
            + path((-2, -2.5), (-2, 3))
            + path((2, -2.5), (2, 3)),
            0,
            -6,
            True,
        )

    if project in ("E1", "E2"):
        note(
            project
            + "     /     AIS receiver     •     12 V     +     10/100 Ethernet",
            16,
            19,
            3.3,
        )
        note("01    /    Coax protection, 162 MHz selection and matching", 16, 29)
        block("J1", 21, 62, 5, 11, [], [(1, 55), (2, 70)])
        rail("COAX", 55, 28, 53)
        for r, x in [("D2", 32), ("D3", 45)]:
            drop(r, x, 55, 77, r == "D3")
        line("GND", (28, 70), (29, 70), (29, 77))
        rail("GND", 77, 29, 188)
        passive("C14", 57, 55)
        rail("PRE", 55, 61, 72)
        drop("L7", 65, 55, 77)
        passive("L8", 76, 55)
        rail("SAW_IN", 55, 80, 90)
        drop("C15", 84, 55, 77)
        block(
            "FL1",
            102,
            58,
            10,
            11,
            [(9, 55)],
            [(4, 55)],
            list(zip([1, 2, 3, 5, 6, 7, 8, 10], range(95, 110, 2))),
        )
        for xx in range(95, 110, 2):
            line("GND", (xx, 71), (xx, 77))
        rail("SAW_OUT", 55, 114, 125)
        drop("C16", 117, 55, 77)
        passive("L9", 129, 55)
        rail("ANT", 55, 133, 143)
        drop("D1", 135, 55, 77)
        passive("R2", 101, 37)
        line("PRE", (69, 55), (69, 37), (97, 37))
        line("ANT", (105, 37), (138, 37), (138, 55))
        passive("C1", 147, 55)
        rail("LC1", 55, 151, 156)
        passive("L1", 160, 55)
        rail("LC2", 55, 164, 181)
        drop("C2", 166, 55, 77)
        drop("L2", 175, 55, 77)
        passive("L3", 185, 55)
        rail("LC3", 55, 189, 193)
        passive("C3", 197, 55)
        rail("LC4", 55, 201, 211)
        drop("C4", 203, 55, 77)
        line("GND", (188, 77), (203, 77))
        passive("L4", 215, 55)
        rail("RF", 55, 219, 230)
        drop("C5", 221, 55, 77)
        line("GND", (203, 77), (221, 77))
        note(
            "For a loss comparison, isolate FL1 by lifting L8 and L9 before fitting R2.",
            18,
            85,
            1.5,
        )
        note("02    /    Radio supply and decoupling", 16, 105)
        passive("L10", 65, 119)
        rail("V33", 119, 49, 61)
        rail("V_RF", 119, 69, 222)
        for r, x in zip(["C17", "C6", "C7", "C8", "C9"], [81, 103, 125, 147, 169]):
            drop(r, x, 119, 137)
        rail("GND", 137, 81, 210)
        tp("TP1", 180, 119)
        tp("TP6", 198, 137)
        left = [
            (23, 55),
            (29, 85),
            (28, 98),
            (3, 110),
            (21, 113),
            (27, 116),
            (37, 119),
            (24, 128),
            (39, 131),
            (49, 134),
            (38, 150),
            (40, 162),
            (41, 173),
        ]
        right = [
            (42, 46),
            (43, 52),
            (45, 58),
            (44, 64),
            (4, 70),
            (1, 82),
            (2, 91),
            (36, 100),
            (10, 110),
        ]
        used = {i for i, y in left + right}
        for j, i in enumerate([k for k in range(1, 50) if k not in used]):
            if j < 12:
                left.append((i, 59 + 2 * j))
            else:
                right.append((i, 117 + 3 * (j - 12)))
        block("U1", 243, 110, 11, 69, left, right)
        for y in [110, 113, 116, 119]:
            line("V_RF", (222, y), (230, y))
        line("V_RF", (222, 110), (222, 119))
        for y in [128, 131, 134]:
            line("GND", (210, y), (230, y))
        line("GND", (210, 128), (210, 137))
        osc("Y1", 196, 91)
        line("OSCIN", (191, 91), (186, 91), (186, 85), (230, 85))
        label("OSCIN", 213, 85)
        line("OSCOUT", (201, 91), (206, 91), (206, 98), (230, 98))
        label("OSCOUT", 213, 98)
        for x in (194, 198):
            line("GND", (x, 96), (x, 102))
        rail("GND", 102, 194, 198)
        passive("L5", 211, 150)
        passive("L6", 190, 150)
        rail("VLXSD", 150, 215, 230)
        rail("SMPS", 150, 194, 207)
        line("VFBSD", (186, 150), (161, 150), (161, 162), (230, 162))
        label("VFBSD", 178, 162)
        rail("VCAP", 173, 206, 230)
        drop("C11", 206, 173, 187)
        for r, x in [("C12", 161), ("C13", 180)]:
            drop(r, x, 162, 187)
        rail("GND", 187, 161, 206)
        for r, y in [("TP2", 82), ("TP3", 91), ("TP4", 100), ("TP5", 110)]:
            tp(r, 279, y)
            rail(parts[r][3][0], y, 256, 279)
        drop("C10", 266, 100, 122)
        line("GND", (266, 122), (266, 128))
        drop("R1", 279, 110, 128)
        rail("GND", 128, 266, 279)

        note("03    /    SPI1 and interrupt", 253, 29)
        note("04    /    PHY termination and isolated pairs", 332, 29)
        left = [(34, 46), (37, 52), (36, 58), (35, 64), (24, 70), (44, 145), (43, 157)]
        right = [
            (20, 46),
            (21, 60),
            (16, 84),
            (17, 98),
            (11, 112),
            (2, 126),
            (3, 137),
            (4, 151),
            (12, 154),
            (15, 157),
            (18, 160),
        ]
        right += list(zip([1, 13, 14, 19, 22, 32, 33, 42], range(166, 182, 2)))
        used = {i for i, y in left + right}
        for j, i in enumerate([i for i in range(1, 45) if i not in used]):
            left.append((i, 77 + 3 * j))
        block("U2", 307, 111, 11, 72, left, right)
        rail("CS", 46, 256, 294)
        rail("IRQ", 70, 256, 294)
        for r, y, n, m, x in [
            ("R3", 52, "SCK_IN", "SCK", 269),
            ("R4", 58, "MOSI_IN", "MOSI", 269),
            ("R5", 64, "MISO", "SO", 282),
        ]:
            passive(r, x, y, False, r == "R5")
            rail(n, y, 256, x - 4)
            rail(m, y, x + 4, 294)
        drop("R6", 275, 33, 46, True)
        drop("R7", 288, 33, 70, True)
        rail("V33", 33, 275, 288)
        rail("V33", 145, 244 + 16, 294)
        drop("C25", 271, 145, 167)
        drop("C27", 260, 145, 167)
        rail("CAP", 157, 282, 294)
        drop("C26", 282, 157, 167)
        rail("GND", 167, 260, 282)
        block(
            "T1",
            386,
            72,
            10,
            32,
            [(3, 46), (2, 53), (1, 60), (4, 68), (5, 72), (8, 84), (7, 91), (6, 98)],
            [
                (14, 46),
                (15, 53),
                (16, 60),
                (12, 68),
                (13, 72),
                (9, 84),
                (10, 91),
                (11, 98),
            ],
        )
        block("J3", 445, 72, 8, 32, [(3, 46), (4, 60), (1, 84), (2, 98)], [])
        for n, y in [("TOP", 46), ("TON", 60)]:
            rail(n, y, 320, 374)
        drop("R11", 332, 34, 46, True)
        drop("R12", 344, 34, 60, True)
        drop("R13", 358, 34, 53)
        rail("V_PHY", 34, 332, 358)
        rail("TXCT", 53, 358, 374)
        drop("C33", 358, 53, 69)
        rail("GND", 69, 352, 358)
        for r, y, n, m in [("C31", 84, "RIP", "RP"), ("C32", 98, "RIN", "RN")]:
            passive(r, 359, y)
            rail(n, y, 320, 355)
            rail(m, y, 363, 374)
        passive("R9", 329, 91, True)
        passive("R10", 343, 91, True, True)
        line("RIP", (329, 84), (329, 87))
        line("RIN", (343, 95), (343, 98))
        line("RXCT", (329, 95), (329, 96), (339, 96), (339, 87), (343, 87))
        label("RXCT", 339, 87)
        drop("C30", 350, 94, 109)
        line("RXCT", (339, 94), (350, 94))
        rail("GND", 109, 345, 350)
        for n, y in [("TX_P", 46), ("TX_N", 60), ("RX_P", 84), ("RX_N", 98)]:
            rail(n, y, 398, 435)
        drop("D5", 424, 46, 60)
        drop("D4", 424, 84, 98)
        rail("CT_T", 53, 398, 409)
        rail("CT_R", 91, 398, 404)
        drop("R14", 404, 91, 116)
        drop("R15", 409, 53, 116)
        rail("BOB", 116, 404, 422)
        drop("C34", 422, 116, 134)
        rail("GND", 134, 415, 422)
        rail("BIAS", 112, 320, 328)
        drop("R8", 328, 112, 126)
        rail("GND", 126, 324, 328)
        osc("Y2", 362, 131)
        line("XO", (320, 126), (320, 122), (373, 122), (373, 131), (367, 131))
        label("XO", 341, 122)
        line("XI", (320, 137), (349, 137), (349, 131), (357, 131))
        label("XI", 337, 137)
        for x in (360, 364):
            line("GND", (x, 136), (x, 145))
        drop("C28", 349, 131, 145)
        drop("C29", 373, 131, 145)
        rail("GND", 145, 349, 373)
        for y in [151, 154, 157, 160]:
            line("V_PHY", (320, y), (336, y))
        line("V_PHY", (336, 151), (336, 160))
        for y in range(166, 182, 2):
            line("GND", (320, y), (330, y))
        line("GND", (330, 166), (330, 183))
        rail("V_PHY", 160, 336, 420)
        rail("GND", 183, 330, 410)
        for i in range(5):
            drop("C" + str(20 + i), 346 + 16 * i, 160, 183)
        passive("L11", 424, 160, False, True)
        line("V33", (428, 160), (440, 160))
        label("V33", 440, 160, True)
        note(
            "05    /    Protected input, common-mode choke and conversion", 16, 206, 2.2
        )
        block("J2", 25, 244, 9, 20, [], [(1, 229), (2, 259)])
        rail("RAW", 229, 36, 61)
        passive("F1", 65, 229)
        rail("FUSED", 229, 69, 83)
        passive("D6", 87, 229, False, True)
        rail("PROT", 229, 91, 142)
        rail("RETURN", 259, 36, 142)
        for r, x in [("D7", 102), ("C40", 124)]:
            drop(r, x, 229, 259)
        drop("C46", 47, 229, 276)
        drop("C47", 62, 259, 276)
        rail("GND", 276, 47, 62)
        block("L12", 154, 244, 10, 20, [(1, 229), (2, 259)], [(4, 229), (3, 259)])
        rail("DC", 229, 166, 190)
        passive("L13", 194, 229)
        rail("VIN", 229, 198, 245)
        for r, x in [
            ("C41", 177),
            ("C42", 208),
            ("C43", 226),
            ("C44", 287),
            ("C45", 306),
        ]:
            drop(r, x, 229, 259)
        block("U3", 259, 236, 12, 13, [(1, 229)], [(3, 229)], [(2, 259)])
        line("GND", (259, 251), (259, 259))
        rail("GND", 259, 166, 306)
        rail("V33", 229, 273, 306)
        note("06    /    Shield and chassis bond lands", 336, 206, 2)
        for j, r in enumerate(["SH1", "H1", "H2", "H3", "H4"]):
            x = 344 + j * 21
            block(r, x, 235, 6, 5, [], [], [(1, x)])
            line("GND", (x, 242), (x, 259))
        rail("GND", 259, 344, 428)
        note(
            "The input return joins circuit ground through L12. Verify the exterior RF bond at the SMA flange and control the mounting hardware bonds.",
            17,
            294,
            1.7,
        )
        note(
            "Engineering review only    /    No source release    /    See the installation drawing and acceptance plan before assembly.",
            17,
            302,
            1.7,
        )
    else:
        note(
            project + "     /     Folded spring antenna     •     162 MHz", 16, 21, 2.8
        )
        note("01    /    SMA feed and adjustable matching network", 17, 36)
        block("J1", 29, 77, 9, 22, [], [(1, 63), (2, 92)])
        rail("LINE", 63, 40, 93)
        passive("L1", 97, 63)
        rail("FEED", 63, 101, 166)
        drop("C1", 67, 63, 92)
        drop("C2", 132, 63, 92)
        rail("GND", 92, 40, 132)
        block("AE1", 180, 77, 12, 22, [(1, 63), (2, 78), (3, 92)], [])
        note(
            "Fit the series link for measurement. Tune in the final enclosure with the cable, harness and radome installed.",
            17,
            115,
            1.6,
        )
        note(
            "Feed spring 1. Leave spring 2 open at the root. Solder both tips to isolated bridge land 3.",
            17,
            123,
            1.6,
        )
    assert placed == set(parts), placed ^ set(parts)
    points = set(pins) | {a for n, a, c in lines} | {c for n, a, c in lines}
    from collections import Counter

    degree = Counter()
    seen = set()
    for n, a, c in lines:
        start, end = sorted([a, c])
        cuts = sorted(
            v
            for v in points
            if start[0] <= v[0] <= end[0] and start[1] <= v[1] <= end[1]
        )
        for left, right in zip(cuts, cuts[1:]):
            if (left, right) in seen:
                continue
            seen.add((left, right))
            for v in (left, right):
                degree[v] += 1
                if v in pins:
                    assert pins[v][0] == n, (v, pins[v], n)
            body.append(
                f'(wire(pts(xy {xy(*left)})(xy {xy(*right)}))(stroke(width 0)(type default))(uuid "{uid(str(left) + str(right))}"))'
            )
    for v in pins:
        assert degree[v], (v, pins[v])
        degree[v] += 1
    for v, num in degree.items():
        if num >= 3:
            body.append(
                f'(junction(at {xy(*v)})(diameter 0)(color 0 0 0 0)(uuid "{uid("J" + str(v))}"))'
            )
    header = f'(kicad_sch(version 20260306)(generator "eeschema")(uuid "{uid("")}")(paper "{"A2" if project in ("E1", "E2") else "A4"}")(title_block(title "{project}    /    AIS")(rev "A - review"))'
    (d / "Local.kicad_sym").write_text(
        '(kicad_symbol_lib(version 20251024)(generator "kicad_symbol_editor")'
        + "".join(libs)
        .replace('"Local:', '"')
        .replace('(property "Footprint" "', '(property "Footprint" "Local:')
        + ")"
    )
    (d / (project + ".kicad_sch")).write_text(
        header
        + "(lib_symbols"
        + "".join(libs)
        + ")"
        + "".join(body)
        + '(sheet_instances(path "/"(page "1"))))'
    )


def save():
    """Write the review design and candidate register, preserving reviewed evidence."""
    schematic()
    p.ZONE_FILLER(b).Fill(b.Zones())
    p.SaveBoard(str(d / (project + ".kicad_pcb")), b)
    (d / (project + ".kicad_pro")).write_text(
        (base / "n1/Node_AIS.kicad_pro").read_text().replace("Node_AIS", project)
    )
    if (d / "source-register.csv").exists() and any(
        row.get("Evidence") or row.get("Lot") or row.get("Disposition") != "HOLD"
        for row in csv.DictReader((d / "source-register.csv").read_text().splitlines())
    ):
        raise ValueError("Preserve reviewed register before rebuilding")
    with (d / "source-register.csv").open("w", newline="") as fp:
        wr = csv.writer(fp)
        wr.writerow(
            "Ref Candidate Land Populate Manufacturer MPN Ownership WaferFab Assembly Test Lot AuthorizedChannel CofC Evidence Disposition".split()
        )
        makers = {
            "U1": "STMicroelectronics",
            "U2": "Microchip",
            "U3": "TRACO Power",
            "D1": "Texas Instruments",
            "D2": "Infineon",
            "D3": "Infineon",
            "D4": "Semtech",
            "D5": "Semtech",
            "FL1": "TAI-SAW",
            "J1": "Amphenol RF",
            "J2": "TE Connectivity",
            "J3": "TE Connectivity",
            "L12": "Murata",
            "AE1": "Taoglas",
            "T1": "Pulse Electronics",
        }
        for r, (f, v, t, ns, names, g) in parts.items():
            maker = makers.get(r, "")
            mpn = ("HA.10.A" if r == "AE1" else v) if maker else ""
            wr.writerow(
                [r, v, t, "DNP" if f.IsDNP() else "YES", maker, mpn]
                + [""] * 8
                + ["HOLD"]
            )


MOUNTS = [(4, 21), (52, 39), (4, 74), (52, 74)]


FIDS = [(11, 2.6), (4, 40.5), (52, 51)]


def fiducials():
    """Add three asymmetric optical registration marks outside the shield."""
    name = "Fiducial_1mm_Mask2mm"
    shutil.copy(stock / "Fiducial.pretty" / (name + ".kicad_mod"), lib)
    for i, (x, y) in enumerate(FIDS, 1):
        f = p.FootprintLoad(str(lib), name)
        f.SetFPID(p.LIB_ID("Local", name))
        f.SetReference("FID" + str(i))
        f.SetBoardOnly(True)
        f.SetExcludedFromBOM(True)
        f.SetExcludedFromPosFiles(True)
        f.SetPosition(pt(x, y))
        f.Reference().SetVisible(False)
        f.Value().SetVisible(False)
        b.Add(f)


def compact(r, section, x, y, a):
    """Preserve E1 RF coordinates while shortening the LAN and DC sections."""
    if section == "LAN":
        if r in ("C31", "C32", "C30", "R13", "C33"):
            return (
                33.9 + 3.25 * ("C31", "C32", "C30", "R13", "C33").index(r),
                55.35,
                0,
            )
        if r in ("R9", "R10", "R11", "R12"):
            y = 53.65
        elif r in ("C21", "C22", "C23"):
            y = 51.8
        elif r == "C24":
            x, y = 30.6, 56
        elif r in ("T1", "J3", "C34", "D4", "D5", "R14", "R15"):
            y -= 2.5
    elif section == "DC" and not r.startswith("H"):
        y -= 2.5
        if r == "F1":
            x = 9.0
        if r == "C46":
            x = 13
        if r == "C47":
            x = 18.2
    return x, y, a


def receiver(revision="E1"):
    """Generate the compact receiver without modifying the antenna projects."""
    global MOUNTS
    small = revision == "E2"
    MOUNTS = (
        [(4.8, 21), (52, 39), (4.8, 71.5), (52, 71.5)]
        if small
        else [(4, 21), (52, 39), (4, 74), (52, 74)]
    )
    init(revision, 56, 75.5 if small else 78)
    if small:
        for name in ["CMC", "MTE2", "MTE4", "Pulse", "SAW", "Shield", "SMA"]:
            shutil.copy(Path("projects/ethernet_ais/cad/E1") / (name + ".step"), d)

    for i in (2, 4):
        custom(
            "MTE" + str(i),
            [(j + 1, j * 2.54, 0, 1.85, 1.85, 1.02) for j in range(i)],
            [-2, -1.7, (i - 1) * 2.54 + 2, 8],
            "MTE" + str(i),
        )
    radio()
    ethernet()
    power()
    for j, (x, y) in enumerate(MOUNTS):
        add(
            "H" + str(j + 1),
            "M3 bond",
            "MountingHole:MountingHole_3.2mm_M3_Pad",
            "GND",
            x,
            y,
            section="DC",
        )
    if small:
        fiducials()
    text(7, 28, revision + "  AIS", 1.25)
    text(7, 31, "10/100")
    text(6, 3, "J1   RF")
    text(21, h - 3, "J2 + -")
    text(28, h - 3, "RX  TX")
    text(16.5, 38.9 if small else 39, "3V   IO   CK   NR   BT   G", 0.8)
    route()
    save()


def main():
    """Create the receiver and both antenna review projects."""
    receiver()
    for name, length in [("F4", 171), ("F5", 54)]:
        antenna(name, length)


def antenna(name, length):
    """Build the folded spring board with the given overall length in mm."""
    init(name, 24, length)
    end = length - 3.1
    shutil.copy(base / "folded/Fold.pretty/HA_pair.kicad_mod", lib)
    shutil.copy(base / "folded/HA10.step", d)
    add("AE1", "2x HA.10.A", "HA_pair", "FEED - -", 12, 30, 0, "DRIVE OPEN BRIDGE")
    add(
        "J1",
        "132289",
        "Connector_Coaxial:SMA_Amphenol_132289_EdgeMount",
        "LINE GND",
        12,
        end,
        -90,
        "RF SH",
    )
    sm("L1", "0R link", "LINE FEED", 16.5, 36, 90)
    sm("C1", "DNP tune", "LINE GND", 19.3, 38)
    sm("C2", "DNP tune", "FEED GND", 19.3, 35)
    for n, a, c in [
        ("LINE", (12, end), (12, 44)),
        ("LINE", (12, 44), (16.5, 39.5)),
        ("LINE", (16.5, 39.5), (16.5, 36.8)),
        ("FEED", (16.5, 35.2), (16.5, 30)),
        ("FEED", (16.5, 35), (18.525, 35)),
        ("LINE", (16.5, 38), (18.525, 38)),
    ]:
        track(n, a, c, 0.32)
    for l in [p.F_Cu, p.In1_Cu, p.In2_Cu, p.B_Cu]:
        plane(l, "GND", [(0, 34.5), (24, 34.5), (24, length), (0, length)])
    for x in [3, 21]:
        for y in range(36, length - 1, 6):
            via("GND", x, y)
    for x in [6, 18]:
        for y in [length - 7, length - 4, length - 1]:
            via("GND", x, y)
    text(6, 41, project)
    text(7, 44, "162 MHz", 0.8)
    save()


if __name__ == "__main__":
    import sys

    if "--e2" in sys.argv:
        receiver("E2")
    else:
        main()
