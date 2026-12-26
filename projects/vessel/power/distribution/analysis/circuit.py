"""PD1 Rev D bench design. KiCad sources are editable. Coordinates in mm."""

from pathlib import Path
import csv, json, uuid

ROOT = Path(__file__).resolve().parents[5]
OUT = ROOT / "projects/vessel/power/distribution/cad"
TMP = ROOT / "build/analysis/pd1"
LIB = Path("C:/Program Files/KiCad/10.0/share/kicad/footprints")
W, H = 94, 100
parts = {}
G = "GND"
A = "AON_3V3"
B = "BANK"
SO = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
S5 = "Package_TO_SOT_SMD:SOT-23-5"
S6 = "Package_TO_SOT_SMD:SOT-23-6"
S3 = "Package_TO_SOT_SMD:SOT-23"
DRB = "Package_DFN_QFN:Texas_DRB0008A"
mini = "Connector_Molex:Molex_Mini-Fit_Jr_5566-04A_2x02_P4.20mm_Vertical"
sheets = [
    (
        "01",
        "Solar matrix",
        "P1 to P4 and S1 to S4 run aft to forward. Open links are deliberate. Fit one strap set only.",
    ),
    (
        "02",
        "Solar converter",
        "Four-switch boost / buck stage. Charge disabled at reset. Keep all four shunt pickups Kelvin.",
    ),
    (
        "03",
        "PS1 interlock",
        "Local 3.3 V island. ANY missing permit clears the drive latch. A fresh ARM edge is required.",
    ),
    (
        "04",
        "PS1 computing",
        "Internal clock. Nonvolatile journal, pack monitor, supervisory telemetry and service pads.",
    ),
    (
        "05",
        "Service rails",
        "Protected 4S input. Switched 5 V and 3.3 V service branches. No load power from AON.",
    ),
    (
        "06",
        "Drive and laboratory",
        "Physical stop link after the drive switch. Lab return stays isolated. Fit external branch protection.",
    ),
]


def uid(name):
    """Return a stable ID shared by project sheets and PCB footprints."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "bluedog-pd1-a/" + str(name)))


def part(ref, val, fp, x, y, nets, names="", rot=0, dnp=False):
    """Register a unique part with nets and names in numeric pad order."""
    if isinstance(nets, str):
        nets = nets.split()
    if not names:
        names = " ".join(str(i + 1) for i in range(len(nets)))
    assert ref not in parts and len(nets) == len(names.split()), (ref, nets, names)
    parts[ref] = dict(
        ref=ref,
        val=val,
        fp=fp,
        x=x,
        y=y,
        nets=nets,
        names=names.split(),
        rot=rot,
        dnp=dnp,
        sheet=page,
        block=block,
    )


def two(ref, val, a, b, x, y, rot=0, size="0805", dnp=False):
    """Select a passive footprint by type and size and bind pins one and two."""
    k = ref[0]
    if k in "RC":
        dim = {"0603": "1608", "0805": "2012", "1206": "3216", "2512": "6332"}[size]
        fp = ("Capacitor" if k == "C" else "Resistor") + f"_SMD:{k}_{size}_{dim}Metric"
    elif k == "D":
        fp = "Diode_SMD:D_" + ("SOD-123" if size == "0805" else size)
    elif k == "F":
        fp = "Fuse:Fuse_1206_3216Metric"
    else:
        fp = size
    part(ref, val, fp, x, y, [a, b], "K A" if k == "D" else "1 2", rot, dnp)


def jack(num, val, x, y, nets, rot=0, heavy=False):
    """Add a vertical header with nets listed in pin order."""
    n = len(nets.split())
    fp = mini if heavy else f"Connector_JST:JST_XH_B{n}B-XH-A_1x{n:02}_P2.50mm_Vertical"
    part("J" + str(num), val, fp, x, y, nets, rot=rot)


def cap(num, x, y, net=A, val="100n", rot=0, size="0603", g=G):
    """Connect a capacitor between the given rail and its local return."""
    two(f"C{num}", val, net, g, x, y, rot, size)


def fet(num, x, y, s, gate, d, n=False, rot=0):
    """Bind the eight pads of the selected power MOSFET."""
    part(
        "Q" + str(num),
        "AOSP36326C" if n else "AO4407A",
        SO,
        x,
        y,
        [s] * 3 + [gate] + [d] * 4,
        "S S S G D D D D",
        rot,
    )


def logic(num, val, x, y, nets, names):
    """Place a five-pin logic device."""
    part("U" + str(num), val, S5, x, y, nets, names)


page = 1
for t, side in enumerate("PS"):
    block = side + "  /  " + ("Port" if t == 0 else "Starboard")
    jack(
        10 + t,
        side + " SOLAR",
        6,
        15 + 61 * t,
        " ".join(f"{side}{k}P {side}{k}N" for k in range(1, 5)),
        -90,
    )
    for i in range(4):
        h = t * 4 + i
        tag = f"{side}{i + 1}"
        neg = tag + "N" if i % 2 else G
        pos = tag + "P"
        if i % 2 == 0:
            parts[f"J{10 + t}"]["nets"][2 * i + 1] = G
        y = 15 + t * 61 + i * 14
        block = tag + "   /   " + ("Selectable return" if i % 2 else "Selectable tap")
        two(f"D{100 + h}", "SS24", pos, neg, 14, y, 90, "SMA")
        if i % 2:
            two(f"R{110 + h}", "0R  PAIR", f"{side}{i}P", neg, 18, y - 6, 90, "1206")
            two(f"R{120 + h}", "0R  SOLO", neg, G, 18, y, 90, "1206", True)
        two(f"F{100 + h}", "1.5A 32V", pos, tag + "F", 22, y, 0, "1206", i % 2 == 0)
        part(
            f"U{100 + h}",
            "LTC4412",
            "Package_TO_SOT_SMD:TSOT-23-6",
            28,
            y,
            [tag + "F", G, G, "-", tag + "G", "PV_SUM"],
            "VIN GND CTL STAT GATE SENSE",
        )
        cap(100 + h, 26, y - 3, tag + "F", "1u 25V")
        fet(100 + h, 36, y, "PV_SUM", tag + "G", tag + "F", rot=180)
        two(f"R{100 + h}", "470k", tag + "F", G, 26, y + 3)
block = "Solar isolation / service loop"
jack(12, "PV ISOLATE", 44.4, 12, "PV_SUM PV_SUM PV_LINK PV_LINK", heavy=True)
fet(12, 49, 27, "PV_MID", "PV_GATE", "PV_LINK", rot=180)
fet(13, 58, 27, "PV_MID", "PV_GATE", "PV_IN")
two("R132", "47k", "PV_MID", "PV_GATE", 52, 31.5)
two("D110", "10V", "PV_MID", "PV_GATE", 52, 34)
two("R133", "1k", "PV_GATE", "PV_PULL", 52, 36.5)
part("Q14", "2N7002", S3, 48, 36, "CHG_ALLOW GND PV_PULL", "G S D")
two("R134", "100k", "CHG_ALLOW", G, 48, 39)
page = 2
block = "MPPT / four-switch charge control"
part(
    "U20",
    "BQ25756ERRVR",
    "Package_DFN_QFN:QFN-36-1EP_5x6mm_P0.5mm_EP3.6x4.6mm",
    76,
    36,
    "CH_SCL CH_SDA CH_INT ST1 ST2 PV_OK CE_N TS ICHG ILIM FBG FB BAT_SNS OUT_SNS - - GND SW_B GH_B BST_B GL_B GND REGN REGN GL_A BST_A GH_A SW_A IN_SNS PV_SNS - PV_IN PV_IN PV_IN OV FREQ GND",
    "SCL SDA INT# STAT1 STAT2 PG# CE# TS ICHG ILIM FBG FB SRN SRP NC NC PGND SW2 HIDRV2 BTST2 LODRV2 PGND DRV_SUP REGN LODRV1 BTST1 HIDRV1 SW1 ACN ACP NC VAC VAC ACUV ACOV FSW EP",
)
block = "Power bridge / low ESR"
# High-side source is the switching node, low-side source is return.
fet(20, 65, 13, "SW_A", "GH_A", "BUCK_IN", True, 180)
fet(21, 65, 21, "GND", "GL_A", "SW_A", True)
fet(22, 87, 13, "SW_B", "GH_B", "BOOST_OUT", True)
fet(23, 87, 21, G, "GL_B", "SW_B", True, 180)
two(
    "L20",
    "10uH XAL7070",
    "SW_A",
    "SW_B",
    76,
    17,
    0,
    "Inductor_SMD:L_Coilcraft_XAL7070-XXX",
)
for i, x in enumerate((61, 66, 86, 91)):
    cap(200 + i, x, 7, "BUCK_IN" if i < 2 else "BOOST_OUT", "22u 35V", 0, "1206")
cap(204, 59, 16, "BUCK_IN", "100n 50V")
cap(205, 93, 16, "BOOST_OUT", "100n 50V")
two("R200", "2m 1%", "PV_IN", "BUCK_IN", 56, 11, 90, "2512")
two("R201", "5m 1%", "BOOST_OUT", "BAT_CHG", 97, 11, -90, "2512")
block = "Kelvin filter / output and input"
for i, (net, out, x, y) in enumerate(
    [
        ("PV_IN", "PV_SNS", 52.9, 14),
        ("BUCK_IN", "IN_SNS", 52.9, 8),
        ("BAT_CHG", "BAT_SNS", 100.1, 14),
        ("BOOST_OUT", "OUT_SNS", 100.1, 8),
    ]
):
    two(
        "R" + str(202 + i),
        "0R sense",
        net,
        out,
        x,
        y,
        90 if i % 2 == 0 else -90,
        "0603",
    )
two("C206", "470n 25V", "PV_SNS", "IN_SNS", 76, 31, 0, "0603")
two("C207", "470n 25V", "BAT_SNS", "OUT_SNS", 76, 41, 0, "0603")
cap(208, 72, 30, "PV_SNS", "100n 50V")
cap(209, 79.5, 42, "OUT_SNS", "100n 50V")
cap(210, 72, 27.8, "PV_IN", "1u 35V")
cap(211, 81, 35, "REGN", "4u7 16V", 90, "0805")
cap(212, 83, 35, "REGN", "4u7 16V", 90, "0805")
two("C213", "100n 16V", "BST_A", "SW_A", 81, 31, 90, "0603")
two("C214", "100n 16V", "BST_B", "SW_B", 81, 39, -90, "0603")
block = "Regulation / temperature"
for i, (v, a, b, x, y) in enumerate(
    [
        ("133k", "FREQ", G, 72, 25.5),
        ("100k", "PV_IN", "OV", 76, 26),
        ("10k", "OV", G, 76, 28),
        ("24k9", "ICHG", G, 70, 41),
        ("11k", "ILIM", G, 70, 43),
        ("240k 0.1%", "BAT_SNS", "FB", 75, 46),
        ("24k9 0.1%", "FB", "FBG", 75, 44),
        ("5k23", "REGN", "TS", 66, 42),
        ("30k1", "TS", G, 66, 44),
        ("10k", "REGN", "CE_N", 65, 38),
        ("22k", "CE_N", G, 65, 36),
    ]
):
    two("R" + str(210 + i), v, a, b, x, y, 0, "0603")
jack(20, "PACK NTC", 57, 46, "TS GND")
part("Q24", "2N7002", S3, 60, 37, "CHG_ALLOW GND CE_N", "G S D")
two("F20", "3A 32V", "BAT_CHG", B, 104, 11, 0, "1206")
block = "Supervisory interface"
for i, n in enumerate("CH_SCL CH_SDA CH_INT ST1 ST2 PV_OK".split()):
    two("R" + str(230 + i), "10k", A, n, 68, 31 + i * 1.55, 0, "0603")
logic(
    21,
    "SN74LVC1G08",
    50,
    45,
    "CHG_REQ PACK_PERMIT GND CHG_ALLOW AON_3V3",
    "A B GND Y VCC",
)
cap(215, 50, 42)
two("R236", "100k", "CHG_REQ", G, 48, 49)
two("R237", "100k", "PACK_PERMIT", G, 52, 49)
page = 3
block = "Always-on regulator"
part(
    "U1",
    "TPS62177DQC",
    "Package_DFN_QFN:TDFN-10-1EP_2x3mm_P0.5mm_EP0.9x2mm",
    112,
    31,
    [G, B, B, G, G, G, "RESET_N", A, "SW_PS", A, G],
    "PGND VIN EN NC FB AGND PG SLEEP SW VOS EP",
)
cap(1, 108, 31, B, "10u 50V", 90, "1206")
two("L1", "10uH LPS4018", "SW_PS", A, 117, 31, 0, "Inductor_SMD:L_Coilcraft_LPS4018")
cap(2, 122, 31, A, "22u 10V", 90, "1206")
block = "Brownout / reset"
part(
    "U2",
    "TPS3808G01",
    S6,
    109,
    42,
    "BUS_OK GND RESET_N - VSENSE AON_3V3",
    "RESET# GND MR# CT SENSE VDD",
)
cap(3, 109, 39)
for i, (v, a, b, x, y) in enumerate(
    [
        ("47k", A, "RESET_N", 116, 37),
        ("267k 0.1%", B, "VSENSE", 114, 41),
        ("10k 0.1%", "VSENSE", G, 114, 43),
        ("47k", A, "BUS_OK", 104, 42),
        ("100k", "KICK", G, 119, 48),
    ]
):
    two(f"R{i + 1}", v, a, b, x, y)
block = "Independent scan and host watchdogs"
for k, (num, x, wd, out, en) in enumerate(
    [(3, 120, "KICK", "RESET_N", A), (7, 130, "HEART", "HOST_WD", "HOST_EN")]
):
    part(
        "U" + str(num),
        "TPS3431SDRB",
        DRB,
        x,
        43,
        [A, "-", en, G, A, wd, out, "-", G],
        "VDD CWD EN GND SET1 WDI WDO# ENOUT EP",
    )
    cap(4 if not k else 8, x, 40)
two("R14", "47k", A, "HOST_WD", 130, 47)
two("R15", "100k", "HEART", G, 134, 49)
logic(8, "SN74LVC1G08", 137, 43, "HOST_WD HOST_EN GND HOST_OK AON_3V3", "A B GND Y VCC")
cap(9, 137, 40)
block = "Reset-dominant hardware permit"
part(
    "U4",
    "SN74HCS21PW",
    "Package_SO:TSSOP-14_4.4x5mm_P0.65mm",
    113,
    55,
    "BUS_OK RESET_N - LOCAL_RUN HOST_OK OK_A GND OK_B RAIL_OK OWNER_OK - MOTION_OK PS1_OK AON_3V3",
    "A1 B1 NC C1 D1 Y1 GND Y2 A2 B2 NC C2 D2 VCC",
)
logic(5, "SN74LVC1G08", 122, 55, "OK_A OK_B GND CLEAR_N AON_3V3", "A B GND Y VCC")
part(
    "U6",
    "SN74LVC1G74DCT",
    "Package_SO:SSOP-8_2.95x2.8mm_P0.65mm",
    130,
    55,
    "ARM AON_3V3 - GND DRIVE_EN CLEAR_N AON_3V3 AON_3V3",
    "CLK D Q# GND Q CLR# PRE# VCC",
)
for i, x in enumerate([113, 122, 130]):
    cap(5 + i, x, 50.5)
for i, n in enumerate(
    "LOCAL_RUN HOST_OK RAIL_OK OWNER_OK MOTION_OK PS1_OK ARM DRIVE_EN".split()
):
    two(f"R{i + 6}", "100k" if i < 7 else "10k", n, G, 107 + i * 4, 61, 90, "0603")
jack(3, "PERMITS", 140, 53, "LOCAL_RUN HEART RAIL_OK OWNER_OK MOTION_OK GND", -90)
page = 4
block = "PS1 / internal clock"
mcu = "VBAT PC13 PC14 PC15 PH0 PH1 NRST PC0 PC1 PC2 PC3 VSSA VDDA PA0 PA1 PA2 PA3 VSS VDD PA4 PA5 PA6 PA7 PB0 PB1 PB2 PB10 VLXSMPS VDDSMPS VSSSMPS VDD11 VSS VDD PB13 PB14 PB15 PC6 PC7 PC8 PC9 PA8 PA9 PA10 PA11 PA12 PA13 VSS VDDUSB PA14 PA15 PC10 PC11 PC12 PD2 PB3 PB4 PB5 PB6 PB7 PH3 PB8 VDD11 VSS VDD"
part(
    "U30",
    "STM32U575RIT6Q",
    "Package_QFP:LQFP-64_10x10mm_P0.5mm",
    76,
    82,
    "AON_3V3 PACK_ALERT PV_OK ST1 ST2 CH_INT RESET_N ADC_BANK ADC_5 ADC_3 ADC_AXIS GND AON_3V3 ADC_VM ADC_ESC KICK BUS_OK GND AON_3V3 FR_CS FR_CLK FR_DI FR_DO HOST_EN NAV_EN RADIO_EN LAB_EN LX AON_3V3 GND CORE11 GND AON_3V3 LOGIC_EN PS1_OK ARM CHG_REQ ESC_EN HOST_OK LOCAL_RUN MOTION_OK HOST_TX HOST_RX RAIL_OK OWNER_OK SWDIO GND AON_3V3 SWCLK PACK_PERMIT DRIVE_EN - - - - - - CH_SCL CH_SDA BOOT - CORE11 GND AON_3V3".split(),
    mcu,
)
# Pack telemetry uses separate software I2C.
parts["U30"]["nets"][51:53] = ["PACK_SCL", "PACK_SDA"]
for i, (x, y, a) in enumerate(
    [
        (66.8, 77, 0),
        (66.8, 84, 0),
        (72, 91, 90),
        (81, 91, 90),
        (85, 86, 0),
        (80, 73, 90),
        (71, 73, 90),
    ]
):
    cap(300 + i, x, y, A, "100n", a)
cap(307, 66.8, 79, "RESET_N", "100n")
cap(308, 66.8, 86, A, "1u")
cap(309, 67, 74, A, "4u7 10V", 0, "0805")
two("L30", "2u2 0.6A", "LX", "CORE11", 77, 91, 0, "Inductor_SMD:L_0805_2012Metric")
cap(310, 78, 94, "CORE11", "2u2 10V", 0, "0805")
cap(311, 73.5, 73, "CORE11", "2u2 10V", 90, "0805")
two("R300", "47k", "BOOT", G, 77.4, 72)
block = "SPI journal / local debug"
part(
    "U31",
    "FM25V02A",
    SO,
    70,
    101,
    "FR_CS FR_DI AON_3V3 GND FR_DO FR_CLK AON_3V3 AON_3V3",
    "CS# SO WP# GND SI SCK HOLD# VDD",
)
# PA6 MISO, PA7 MOSI
cap(312, 70, 97)
two("R301", "47k", A, "FR_CS", 65, 97)
jack(30, "PS1 SWD", 57, 120, "AON_3V3 SWDIO GND RESET_N SWCLK BOOT")
jack(31, "VC1 UART", 77, 109, "HOST_TX HOST_RX GND HEART")
jack(32, "BMS LOCAL", 53, 101, "PACK_SCL PACK_SDA PACK_ALERT PACK_PERMIT GND")
for i, n in enumerate(["PACK_SCL", "PACK_SDA", "PACK_ALERT"]):
    two("R" + str(302 + i), "4k7", A, n, 57, 106 + 2 * i)
block = "Load verification / telemetry"
for i, k in enumerate(["BANK", "5", "3", "AXIS", "VM", "ESC"]):
    net = [B, "HOST5", "NAV3", "AXIS_4S", "VM", "ESC"][i]
    y = 68 + 5 * i
    for j, (a, b, v) in enumerate(
        [
            (net, "ADC_" + k, "150k" if k in ("5", "3") else "300k"),
            ("ADC_" + k, G, "22k" if k in ("5", "3") else "33k"),
        ]
    ):
        two("R" + str(310 + i * 2 + j), v, a, b, 49 + 4 * j, y)
    cap(320 + i, 57, y, "ADC_" + k, "10n")
page = 5
block = "Protected pack interface"
jack(1, "4S PACK", 112, 9, "BANK BANK GND GND", heavy=True)
two("D40", "SMBJ17A", B, G, 123, 13, 90, "SMB")
cap(400, 127, 13, B, "22u 35V", 90, "1206")
jack(40, "ESC SAFE LOOP", 136, 9, "ESC_SW ESC_SW ESC ESC", heavy=True)
jack(41, "ESC OUT", 154, 9, "ESC ESC GND GND", heavy=True)


def switch(num, x, y, a, b, en, rating, gatecap=False):
    """Fuse, normally-off high side and gate clamp. Rated current is a fuse proposal."""
    gate = f"G{num}"
    src = f"S{num}"
    pull = f"PD{num}"
    two(f"F{num}", rating + " 32V", a, src, x - 6, y, 90, "1206")
    fet(num, x, y, src, gate, b)
    part("Q" + str(num + 40), "2N7002", S3, x + 6, y, [en, G, pull], "G S D")
    two(
        "R" + str(num * 10),
        "100k" if num in (50, 51) else "47k",
        src,
        gate,
        x - 4,
        y + 4.3,
        0,
        "0603",
    )
    two(
        "R" + str(num * 10 + 1),
        "47k" if num == 50 else "22k" if num in (51, 52) else "4k7",
        gate,
        pull,
        x + 0.2,
        y + 4.3,
        0,
        "0603",
    )
    two("R" + str(num * 10 + 2), "100k", en, G, x + 5, y + 4.3, 0, "0603")
    if gatecap:
        two("C" + str(num * 10), "22n 50V", gate, b, x, y - 4, 0, "0603")
    if a == B or num == 52:
        two("D" + str(num), "10V", src, gate, x - 4.3, y - 4)


switch(41, 148, 24, B, "ESC_SW", "ESC_EN", "5A")
block = "Host / navigation / mast"
for i, (n, v, x, y) in enumerate(
    [
        (42, "5", "HOST5", "HOST_EN"),
        (43, "3", "NAV3", "NAV_EN"),
        (44, "5", "MAST5", "RADIO_EN"),
    ]
):
    switch(n, 163, 41 + i * 15, "BUS" + v, x, y, "1A" if i == 1 else "1.5A")
    jack(n, x, 178, 41 + i * 15, x + " GND")
    cap(410 + i, 172, 45 + i * 15, x, "10u 16V", 90, "0805")
block = "DC service conversion"
for i in range(2):
    n = 40 + i
    bus = ["BUS5", "BUS3"][i]
    sw, fb, boot, ss = [key + str(n) for key in ("SW", "FB", "BST", "SS")]
    part(
        f"U{n}",
        "TPS62932DRLR",
        "Package_TO_SOT_SMD:SOT-583-8",
        0,
        0,
        ["-", ["EN5", "NAV_EN"][i], B, G, sw, boot, ss, fb],
        "RT EN VIN GND SW BST SS FB",
    )
    two(f"L{n}", "10uH", sw, bus, 0, 0, 0, "Inductor_SMD:L_Bourns_SRP6060FA")
    cap(420 + i, 0, 0, B, "10u 35V", 0, "1206")
    cap(422 + i, 0, 0, bus, "22u 16V", 0, "1206")
    cap(424 + i, 0, 0, bus, "22u 16V", 0, "1206")
    cap(426 + i, 0, 0, boot, "100n", 0, "0603", sw)
    cap(428 + i, 0, 0, ss, "10n")
    two(f"R{450 + 2 * i}", ["105k 0.1%", "62k4 0.1%"][i], bus, fb, 0, 0, 0, "0603")
    two(f"R{451 + 2 * i}", "20k 0.1%", fb, G, 0, 0, 0, "0603")
for i, en in enumerate(["HOST_EN", "RADIO_EN"]):
    two(f"D{42 + i}", "1N4148W", "EN5", en, 0, 0)
two("R454", "100k", "EN5", G, 0, 0, 0, "0603")
page = 6
block = "Drive supply and local interruption"
switch(50, 114, 78, B, "AXIS_4S", "LOGIC_EN", "4A", True)
switch(51, 141, 78, B, "LAB_IN", "LAB_EN", "2A", True)
switch(52, 96, 99, "AXIS_4S", "VM_SW", "DRIVE_EN", "3A")
jack(50, "VM STOP", 93, 115, "VM_SW VM_SW VM VM", heavy=True)
for i in (0, 1):
    jack(51 + i, ["WING", "HELM"][i], 86 + 14 * i, 133, "AXIS_4S GND VM GND")
jack(53, "LAB ISO", 165, 132, "LAB12 LAB_RTN")
two("D59", "SMBJ18A", "VM", G, 106, 118, 90, "SMB")
block = "Direct 4S and isolated payload"
part(
    "U51",
    "REC15E-2412SZ",
    "BlueDog:REC15E-2412SZ",
    0,
    0,
    "LAB_IN GND - LAB_RTN - LAB12",
    "VIN RTN CTRL COM TRIM OUT",
)
cap(530, 0, 0, "AXIS_4S", "22u 35V", 0, "1206")
cap(531, 0, 0, "LAB_IN", "22u 35V", 0, "1206")
for j in (0, 1):
    cap(534 + j, 0, 0, "VM", "22u 35V", 0, "1206")
    cap(536 + j, 0, 0, "LAB12", "22u 25V", 0, "1206", "LAB_RTN")
two("F53", "1.25A 32V", "LAB12", "LAB_F", 165, 126, 0, "1206")
parts["J53"]["nets"][0] = "LAB_F"

# Rev D datum is the upper left corner. Footprint anchors are in mm.
with (ROOT / "projects/vessel/power/distribution/analysis/compact.csv").open() as placement:
    locations = list(csv.DictReader(placement))
    assert len(parts) == len(locations) and set(parts) == {r["Ref"] for r in locations}
    for row in locations:
        parts[row["Ref"]].update(
            x=float(row["X"]), y=float(row["Y"]), rot=int(row["Rotation"])
        )

# Catalog strings leave the odd tap fuse open. Remove its entire idle branch.
for tap in (100, 102, 104, 106):
    for prefix in "UQCR":
        parts[f"{prefix}{tap}"]["dnp"] = True
