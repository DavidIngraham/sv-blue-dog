"""Draw the workshop sheets and append the three existing wall patterns."""

from pathlib import Path
import math
from io import BytesIO

from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from pypdf import PdfReader, PdfWriter
from .stand_plates import pages, VIEWS, ROOF, MINI, FRAME

ROOT = Path(__file__).resolve().parents[4]
DEST = ROOT / "projects/test_equipment/flow_stand/cad"
INK = "#103A42"
MUTED = "#41646A"
T = "#00796A"
OR = "#B44A21"
P = "#E9F4F0"
LINE = "#BCCFC9"
WHITE = "#FFFFFF"
data = BytesIO()
c = Canvas(data, pagesize=landscape(letter))


def text(x, y, s, sz=10, col=INK, b=False, center=False):
    """Label with the baseline in millimetres."""
    c.setFont("Helvetica-Bold" if b else "Helvetica", sz / mm)
    c.setFillColor(HexColor(col))
    (c.drawCentredString if center else c.drawString)(x, y, s)


def line(x, y, u, v, col=INK, w=0.35):
    """Draw a dimension or edge."""
    c.setStrokeColor(HexColor(col))
    c.setLineWidth(w)
    c.line(x, y, u, v)


def rect(x, y, w, h, col=P):
    """Fill a rectangular feature."""
    c.setFillColor(HexColor(col))
    c.rect(x, y, w, h, stroke=0, fill=1)


def ring(x, y, r, col=INK, w=0.3):
    """Draw an unfilled hole or outline."""
    c.setStrokeColor(HexColor(col))
    c.setLineWidth(w)
    c.circle(x, y, r)


def page(i, title, sub):
    """Open a landscape sheet."""
    c.scale(mm, mm)
    text(15, 198, "BLUE DOG    /    W1F     +     TEMPORARY FLOW STAND", 9, T, True)
    text(233, 198, f"SHEET    {i:02} / 12", 9, T, True)
    text(15, 184, title, 22, INK, True)
    text(15, 175, sub, 11, MUTED)
    line(15, 20, 264, 20, LINE)
    text(
        15,
        13,
        "W1F   /   Workshop trial     +     Dimensions in mm     +     Verify fits and power isolation before assembly.",
        9,
        MUTED,
    )


def block(x, y, title, lines):
    """Set a short heading and its manually wrapped notes."""
    text(x, y, title, 12, T, True)
    for i, s in enumerate(lines):
        text(x, y - 8 - 5.4 * i, s, 9.6)


def layout():
    """Draw the duct and its sheet stock."""
    page(
        9,
        "Optional   /   Add the curved inlet",
        "Reuse boxes for the walls. Keep the 200 square test lane straight and the fan on its own rigid support.",
    )
    # Side elevation with a common axis and smoothstep half-width.
    k = 0.18

    def X(s):
        return 17 + s * k

    def half(s):
        u = min(1, max(0, (s - 260) / 380))
        return k * (200 - 100 * u * u * (3 - 2 * u))

    for sign in (-1, 1):
        for s in range(0, 1240, 5):
            line(
                X(s), 128 + sign * half(s), X(s + 5), 128 + sign * half(s + 5), INK, 0.6
            )
    for a in (260, 640, 1040, 1240):
        line(X(a), 128 - half(a), X(a), 128 + half(a), LINE)
    for y in range(93, 164, 2):
        line(20, y, 28, y, T, 0.18)
    for x in (33, 42):
        line(x, 92, x, 164, T, 1)
    rect(X(840) - 0.9, 110, 1.8, 16, OR)
    rect(X(840) - 4, 124, 8, 1, OR)
    rect(X(840) - 4, 131, 8, 2.5, OR)
    rect(X(840) - 12, 108, 24, 2, OR)
    rect(X(1240), 110, 23.25, 36, P)
    for i in (0, 15, 23):
        line(X(1240) + i, 110, X(1240) + i, 146, T, 0.85)
    line(250, 114, 246, 142, OR, 1.5)
    for x, w, s in [
        (0, 260, "260 inlet"),
        (260, 380, "380 contraction"),
        (640, 400, "400 test lane"),
        (1040, 200, "200 buffer"),
    ]:
        text(X(x + w / 2), 84, s, 10, INK, True, True)
    text(174, 155, "Gap 100 above disc", 10, OR, True, True)
    text(208, 126, "Airflow  >>>", 9, T, True)
    text(252, 153, "129.2", 10, T, True, True)
    block(
        15,
        71,
        "01   /   Corrugated box",
        [
            "For inside width W and length L, cut",
            "two W x L walls and two (W + 2t) x L.",
            "Use measured card thickness t.",
            "Inlet W400, L260. Both downstream",
            "boxes W200, lengths 400 and 200.",
            "Tape seams outside. Lift off the test",
            "lane roof for changes.",
        ],
    )
    block(
        101,
        71,
        "02   /   Thin card",
        [
            "Use four 400 x 396 blanks. The last",
            "three pages form one half pattern.",
            "Butt the teal lines. Flip at the centre",
            "and trace twice for a full panel.",
            "Dry-fit over temporary square forms.",
            "Tape to external collars. Pull the forms",
            "out before running.",
        ],
    )
    block(
        187,
        71,
        "03   /   Keep it simple",
        [
            "Try the empty inlet first. Use four printed",
            "12 tiles on a cross support only",
            "only if mapping shows improvement.",
            "Keep exhaust away from the intake.",
            "Use sheet 5 for the bypass and caps.",
            "Seal the buffer to the fan with a soft",
            "joint and a square card mask.",
        ],
    )
    c.showPage()


def wheel():
    """Draw a true-size top view and two sensor mounts."""
    page(
        1,
        "Start with a wheel and two feet",
        "Print 03 and two 09. Use a stiff box about 200 wide x 200 high x 400 long. Leave the ESC disconnected.",
    )
    x, y = 89, 98
    for r in (65, 9):
        ring(x, y, r)
    c.setStrokeColor(HexColor(T))
    c.setLineWidth(0.28)
    c.setDash(2, 1)
    c.rect(x - 63, y - 11, 126, 22, fill=0, stroke=1)
    c.setDash()
    line(x - 12, y, x + 12, y, OR)
    line(x, y - 12, x, y + 12, OR)
    for i in range(12):
        a = math.radians(i * 30)

        def point(r):
            return x + r * math.sin(a), y + r * math.cos(a)

        ring(*point(50), 1.7, LINE)
        line(*point(61), *point(67), T, 0.7)
        text(*point(71), str(i * 30 if i <= 6 else i * 30 - 360), 9, T, True, True)
    for k in [-50, 50]:
        ring(x + k, y, 1.7, OR, 0.5)
    text(x, y + 27, "NOTCH AT ZERO", 11, T, True, True)
    text(x, y + 20, "Rotate clockwise from above", 9, MUTED, False, True)
    text(x, y - 20, "Cut the centre only  /  18 mm", 10, OR, True, True)
    text(x, y - 28, "For 10 cut the 126 x 22 rectangle instead", 9, MUTED, False, True)
    block(
        169,
        160,
        "01   /   Mark and mount",
        [
            "Print this sheet at 100%. Transfer the",
            "centre and angle marks to the middle",
            "of the floor. Zero faces incoming air.",
            "Cut one cable hole. Raise the box on",
            "two printed trestles 09, feet down.",
            "Feed bare leads through 03 and floor.",
        ],
    )
    block(
        169,
        111,
        "02   /   Fit W1F",
        [
            "Tape the disc rim firmly at four points.",
            "Seat the 10 mm ferrule 9 deep. Shim",
            "and secure the ferrule, never the tube.",
            "Align AC with the notch. Leave slack.",
            "Seal the cable exit around the leads.",
        ],
    )
    block(
        169,
        69,
        "03   /   First readings",
        [
            "Close the box. Use BENCH mode with",
            "ESC unplugged. Log 30 s after settling.",
            "Open both ends for a gentle breeze",
            "from a separate guarded room fan.",
            "For the 6030, use the locks on sheet 2.",
        ],
    )
    line(169, 29, 219, 29)
    text(224, 28, "50 mm check", 9)
    c.showPage()


def fan():
    """Show the through-stack, mounting face and two sets of fasteners."""
    page(
        3,
        "05 to 08   /   Guarded suction cassette",
        "Exploded section. The motor screws to the upstream face of 08. Its shaft points toward the inlet.",
    )
    for x, s in [
        (23, "05"),
        (78, "06  /  80"),
        (151, "08"),
        (200, "07  /  36"),
        (239, "05"),
    ]:
        text(x, 159, s, 12, T, True, True)
    for x in (23, 239):
        for y in range(97, 151, 3):
            rect(x - 1, y, 2, 1.2, T)
        line(x, 97, x, 151, T, 0.3)
    for x, w in [(41, 75), (182, 36)]:
        for y in (98, 149):
            rect(x, y, w, 2, INK)
    rect(149, 95, 4, 58, INK)
    rect(134, 118, 15, 12, OR)
    line(126, 124, 134, 124, INK, 1)
    line(127, 103, 131, 145, OR, 2)
    text(61, 122, "Airflow   >>>", 10, T, True)
    text(185, 122, "Wires  >>>", 9, MUTED)
    for x in (135, 166):
        line(x, 94, x, 154, LINE, 0.25)
    text(79, 88, "Long sleeve  /  diagonal bosses", 9, INK, True, True)
    text(201, 88, "Short sleeve  /  cardinal bosses", 9, INK, True, True)
    for j in range(8):
        a = j * math.pi / 4
        ring(
            47 + 24 * math.cos(a), 54 + 24 * math.sin(a), 1.2, OR if j % 2 else T, 0.65
        )
    ring(47, 54, 22, INK)
    for x in (25, 69):
        for y in (32, 76):
            ring(x, y, 1, INK)
    text(82, 73, "08   /   200 square bridge", 11, INK, True)
    text(82, 64, "Orange   Long sleeve 06", 10, OR, True)
    text(82, 57, "Green     Short sleeve 07", 10, T, True)
    for i, s in enumerate(
        [
            "Corners: four M3 x 25 through 08, 11",
            "then block 13. Insert faces exhaust.",
            "Fit inserts in both ends of each sleeve",
            "boss. Use 16 socket-head M3 x 10.",
        ]
    ):
        text(82, 49 - 5 * i, s, 9.5)
    block(
        177,
        74,
        "Before fitting the prop",
        [
            "Verify the bolt spacing and motor screw",
            "depth on the actual motor. Check rotation",
            "without a prop. Isolate power, fit and turn",
            "by hand. Fit both guards. The print limits",
            "contact only. Use independent fragment",
            "shielding and a wired power cutoff.",
        ],
    )
    c.showPage()


def wiring():
    """Draw independent supply branches and the logic-enable loop."""
    page(
        4,
        "ESP32   /   Remote station control",
        "Classic ESP32 DevKit pin plan. Confirm your actual board, ESC logic levels, signal return and supply ratings.",
    )
    for x, y, w, h, name in [
        (15, 130, 51, 25, "USB power"),
        (100, 110, 65, 50, "ESP32"),
        (209, 132, 55, 26, "W1F  /  5 V"),
        (15, 87, 51, 25, "Enable switch"),
        (209, 86, 55, 26, "ESC"),
        (15, 51, 51, 20, "Motor supply"),
        (99, 51, 67, 20, "Fuse + cutoff"),
        (209, 51, 55, 20, "FPV motor"),
    ]:
        rect(x, y, w, h, P)
        text(x + w / 2, y + h / 2 - 1.5, name, 11, INK, True, True)
    line(66, 142, 100, 142, T, 0.7)
    for y, s in [(151, "16   <   TX"), (138, "17   >   RX")]:
        line(165, y, 209, y, T, 0.5)
        text(187, y + 2, s, 9, INK, True, True)
    line(66, 100, 83, 100, T, 0.7)
    line(83, 100, 83, 120, T, 0.7)
    line(83, 120, 100, 120, T, 0.7)
    text(78, 124, "27 to GND", 9)
    line(165, 117, 182, 117, T, 0.7)
    line(182, 117, 182, 101, T, 0.7)
    line(182, 101, 209, 101, T, 0.7)
    text(172, 92, "18   DShot300", 10, T, True)
    line(66, 61, 99, 61, OR, 0.9)
    line(166, 61, 191, 61, OR, 0.9)
    line(191, 61, 191, 86, OR, 0.9)
    line(191, 86, 209, 90, OR, 0.9)
    for x in (232, 237, 242):
        line(x, 86, x, 71, OR, 0.65)
    text(
        15,
        38,
        "Use a common signal ground. Keep the ESC high-current return out of the ESP32 and sensor leads. No battery or BEC feed to GPIO.",
        10,
        INK,
        True,
    )
    text(
        15,
        29,
        "The hardware enable is a logic input. Open the independent motor power cutoff before changing yaw. Wait for full stop.",
        10,
        OR,
        True,
    )
    c.showPage()


def bypass():
    """Dimension the removable card parts, with the sensor at lane midspan."""
    page(
        5,
        "Low flow and still air",
        "Card and printed plate 20   /   Sketches at 1:4   /   Stop, isolate power and wait for rest before each change.",
    )
    for x, label in [
        (15, "Spacer end"),
        (101, "Buffer side  x 2"),
        (187, "Sealed lane"),
    ]:
        text(x, 162, label, 12, T, True)
        rect(x, 105, 50, 50, INK)
        rect(x + 0.35, 105.35, 49.3, 49.3, P)
    for x in (22.5, 47.5):
        for y in (112.5, 137.5):
            rect(x, y, 10, 10, OR)
    rect(111, 112.5, 30, 35, OR)
    rect(111, 112.5, 15, 35, MUTED)
    for i in range(5):
        x = 141 - i * 7.5
        line(x, 147.5, x, 150)
        text(x, 151, str(i * 30), 7, INK, False, True)
    rect(187, 105, 2, 50, T)
    rect(235, 105, 2, 50, T)
    line(212, 105, 212, 130)
    ring(212, 130, 5)
    text(15, 98, "20   /   Four printed openings", 10, OR, True)
    text(101, 98, "60 open toward fan  >", 10, OR, True)
    text(187, 98, "End caps shown schematically", 10, OR, True)
    block(
        15,
        87,
        "01   /   Fit the low-speed insert",
        [
            "Use a 200 clear square x 94 spacer",
            "between the two open frames 21.",
            "The exit frame adds 6 to the lane.",
            "Print 20 once. Seat the raised rim",
            "inside the spacer. The smooth face",
            "points toward the fan. Tape the four",
            "outer edges and seal the buffer joint.",
            "Sensor to plate = 300. Remove both",
            "spacer and plate for normal flow.",
        ],
    )
    block(
        101,
        87,
        "02   /   Adjust both sides",
        [
            "On each 200 square clear side cut a",
            "centred 120 long x 140 high window.",
            "Keep the top and bottom intact.",
            "Use 150 x 170 external covers. Tape",
            "in place with equal openings from",
            "the fan end. Crease excess back and",
            "secure it flat. Keep guards clear.",
            "Start fully open with plate fitted.",
            "Seal both for normal flow.",
        ],
    )
    block(
        187,
        87,
        "03   /   Still air only",
        [
            "Disconnect motor supply physically.",
            "Detach the entire 400 lane from both",
            "ends. Retain the head and deck.",
            "Tape solid outside-size caps across",
            "both ends. Seal roof, post and leads.",
            "Keep electronics outside. Let the",
            "temperature settle before logging.",
            "Remove both caps before reconnecting",
            "the tunnel. Never power a sealed rig.",
        ],
    )
    c.showPage()


def carton():
    """Show a flat net, the simplified screw stack and the upgrade path."""
    page(
        2,
        "Keep the same box for every test",
        "Use a carton if you have one. Otherwise tape three flat panels into a U and add a lid. All dimensions in mm.",
    )
    for i, label in enumerate(["Side", "Floor", "Side"]):
        x = 15 + 40 * i
        rect(x, 88, 39.5, 80, P)
        text(x + 20, 151, label, 11, T, True, True)
        text(x + 20, 143, "200 x 400", 9, MUTED, False, True)
    ring(75, 128, 13, INK)
    ring(75, 128, 1.8, OR)
    for a in (65, 85):
        ring(a, 128, 0.6, OR)
    text(75, 92, "Tape outside, then fold sides up", 9, INK, True, True)
    rect(159, 122, 100, 6, P)
    rect(166, 128, 86, 2.2, T)
    rect(168, 122, 82, 6, INK)
    for a in (170, 240):
        rect(a, 112, 8, 10, INK)
    for x in (176, 242):
        rect(x - 1, 123, 2, 10, OR)
        rect(x - 2, 130, 4, 3, OR)
    rect(204, 130, 10, 26, T)
    rect(206, 116, 6, 40, WHITE)
    text(159, 160, "Bolted option  /  section", 11, T, True)
    text(159, 145, "03 above", 10, T, True)
    text(159, 138, "Two M3 screws", 9, OR, True)
    text(209, 108, "03 bolts straight to 10", 10, INK, True, True)
    text(209, 100, "10 flush with card   /   inserts up", 10, INK, False, True)
    text(209, 92, "Support the floor clear of the wires.", 9, MUTED, False, True)
    block(
        15,
        76,
        "Box and lid",
        [
            "Leave 200 clear between the sides.",
            "Trace the outside width onto a lid",
            "400 long. Tape one long edge as a",
            "hinge. Trace one end twice for caps.",
            "Keep the flaps if using a carton.",
            "Tape seams closed for still air.",
            "Open both ends fully for flow.",
        ],
    )
    block(
        101,
        76,
        "Add the two locks",
        [
            "Cut the sheet 1 slot across the floor.",
            "Fit two inserts in 10. Seat the top",
            "flush in the slot. Tape the feet down.",
            "Use two M3 x 8 screws through 03",
            "into 10. Leave wires clear of legs.",
            "Lock both before running. Isolate",
            "power and wait for rest to adjust.",
        ],
    )
    block(
        187,
        76,
        "Add only what you need",
        [
            "Calypso replaces W1F on saddle 04.",
            "Secure the saddle and head. Match",
            "gap heights. Keep air paths clear.",
            "6030 fan and power     /     3 and 4",
            "Low flow and templates    /    5 to 8",
            "Optional curved inlet    /    9 to 12",
            "Clamp both 11 feet at the desk edge.",
        ],
    )
    c.showPage()


def spreader_sheet():
    """Show the print orientation, locating rim and taped joint."""
    page(
        7,
        "20   /   Printed four-hole plate",
        "One PETG print   /   216 wide x 208 high   /   No support, hardware or hand-cut openings",
    )
    c.drawImage(
        str(ROOT / "build/analysis/flowstand/views/spreader.png"),
        15,
        66,
        164,
        164 * 1060 / 1800,
    )
    block(
        187,
        151,
        "Print flat",
        [
            "Use 20-spreader.3mf once.",
            "Smooth face on the bed. Leave the",
            "rim and central ribs facing up.",
            "Let the plate cool flat before lifting.",
            "Remove the brim. Check all corners.",
        ],
    )
    block(
        187,
        107,
        "Dry-fit the rim",
        [
            "The 196 square rim seats 4 deep",
            "in the spacer. Keep both side tabs",
            "outside. The four 40 square ports",
            "are on 100 centres. Check that all",
            "four are clear of strings and tape.",
        ],
    )
    text(
        15,
        54,
        "AIR IN     >     400 lane + 21     >     94 spacer     >     20 ribs | flat     >     21 + 200 buffer     >     guarded fan",
        11,
        T,
        True,
    )
    text(
        15,
        42,
        "Power off. Tape 20 to the spacer. Butt its flat face to the buffer frame. Tape the bare spacer end to the lane frame. Seal both seams.",
        10,
    )
    text(
        15,
        32,
        "Start with both vents open and both guards fitted. For normal flow remove spacer and plate. Tape the two flat frame faces together.",
        10,
    )
    c.showPage()


def pattern(i, title, notes):
    """Draw a centred transfer pattern at paper scale, keeping margins clear."""
    c.scale(mm, mm)
    x, y = 109, 108
    text(206, 192, f"FLOW STAND    /    {i:02} of 12", 9, T, True)
    text(206, 179, title, 14, INK, True)
    for j, note in enumerate(notes):
        text(206, 167 - 5.5 * j, note, 9.5)
    for a, b in ((-1, 0), (1, 0), (0, 1), (0, -1)):
        line(x + 76 * a, y + 76 * b, x + 93 * a, y + 93 * b, LINE)
    line(x - 6, y, x + 6, y, T)
    line(x, y - 6, x, y + 6, T)
    if i == 8:
        ring(x, y, 87, OR, 0.3)
    else:
        c.setLineWidth(0.3)
        c.setStrokeColor(HexColor(OR))
        c.rect(x - 60, y - 70, 120, 140, stroke=1, fill=0)
        if i == 6:
            for a in range(0, 121, 30):
                line(x + 60 - a, y + 70, x + 60 - a, y + 74, INK)
                text(x + 60 - a, y + 77, str(a), 9, INK, True, True)
            text(x, y - 81, "OPEN FROM THE FAN END   >>>", 10, T, True, True)
    line(248, 20, 248, 120, T)
    for b in (20, 120):
        line(245, b, 251, b, T)
    text(206, 72, "100 mm", 11, T, True)
    text(206, 65, "Check scale", 9, INK)
    text(206, 59, "Print at 100%", 9, INK)
    c.showPage()


def joint_sheet():
    """Draw a dimensioned assembly section for the single fastener repeated four times."""
    data = BytesIO()
    page = Canvas(data, pagesize=landscape(letter))
    page.scale(mm, mm)

    def label(x, y, s, size=10, colour=INK, bold=False):
        page.setFillColor(HexColor(colour))
        page.setFont("Helvetica-Bold" if bold else "Helvetica", size / mm)
        page.drawString(x, y, s)

    def panel(x, y, w, h, col):
        page.setFillColor(HexColor(col))
        page.rect(x, y, w, h, stroke=0, fill=1)

    label(15, 198, "BLUE DOG    /    PRINT AND ASSEMBLY     +     DETAIL A", 9, T, True)
    label(15, 182, "Fan bracket   /   Four identical joints", 22, INK, True)
    label(
        15,
        172,
        "Side section, enlarged. Air moves to the right. The M3 x 25 head bears on 08. Heat-set the insert from the exhaust end.",
        11,
    )
    # Scale 7:1. Include the clearance between plastic and the M3 shank.
    x = 48
    for n, t, col in [("08", 4.4, T), ("11", 12, INK), ("13", 8, "#44828A")]:
        panel(x, 103, t * 7 - 0.35, 50, col)
        label(x + 5, 141, n, 14, WHITE, True)
        label(x + 2, 94, f"{t} mm", 10, col, True)
        x += 7 * t
    panel(48, 115, 171, 26, WHITE)
    panel(x - 39.9, 111, 39.9, 34, "#D79836")
    panel(48, 117.5, 175, 21, "#94A6AB")
    panel(27, 108.4, 21, 39.2, "#607A80")
    for i in range(10):
        panel(x - 38 + 3.5 * i, 117.5, 0.7, 21, "#42575A")
    label(225, 142, "Brass insert", 10, OR, True)
    label(225, 134, "flush here", 10, OR, True)
    label(225, 115, "0.6 mm tip", 10)
    label(225, 108, "projection", 10)
    label(
        15,
        82,
        "08   Motor bridge                  11   Printed side bracket                  13   Loose backing block, 16 x 16 x 8",
        11,
        T,
        True,
    )
    for i, (heading, lines) in enumerate(
        [
            (
                "1   Print one 13 first",
                [
                    "Print flat. Seat one M3 x 5.7 insert",
                    "from the top. Check for splitting,",
                    "spin and a raised lip after cooling.",
                    "The opposite face rests on 11.",
                    "Do not put inserts into 11.",
                ],
            ),
            (
                "2   Check the pair",
                [
                    "Print both 11 parts on their broad",
                    "outside faces. Inspect at Z = 33.",
                    "Pass the screw through each roofed",
                    "hole by hand. Reject warp or cracks.",
                    "Place both long toes downstream.",
                ],
            ),
            (
                "3   Seat and lock",
                [
                    "Hold 13 square. Start all four screws",
                    "loosely, then seat evenly. Check both",
                    "feet lie flat. Secure each toe with a",
                    "clamp clear of the diagonal rib.",
                    "Check the joint again after use.",
                ],
            ),
        ]
    ):
        a = 15 + 85 * i
        label(a, 68, heading, 12, T, True)
        for j, value in enumerate(lines):
            label(a, 59 - 6 * j, value, 10)
    label(
        15,
        21,
        "Retire the original M3 x 10 bracket joint. Keep M3 x 10 screws for the sleeves and grilles only.",
        11,
        OR,
        True,
    )
    label(
        15,
        12,
        "No load rating. Fit independent restraint, shielding and a physical motor cutoff. Isolate power before every adjustment.",
        9,
        INK,
    )
    page.showPage()
    page.save()
    return PdfReader(data)


def roof_template():
    """Full-scale transfer marks and the inverted coordinate check."""
    stream = BytesIO()
    sheet = Canvas(stream, pagesize=landscape(letter))
    sheet.scale(mm, mm)

    def note(x, y, value, bold=False, size=10):
        sheet.setFillColor(HexColor(T if bold else INK))
        sheet.setFont("Helvetica-Bold" if bold else "Helvetica", size / mm)
        sheet.drawString(x, y, value)

    note(13, 194, "Roof template    /    W1F", True, 19)
    note(
        13,
        183,
        "Print at 100% on landscape US Letter. Top of page points upstream. Mark the centre of the lid at 200 mm along the lane.",
    )
    x, y = 87, 96
    sheet.setStrokeColor(HexColor(INK))
    sheet.setLineWidth(0.3)
    sheet.circle(x, y, 65)
    for i in range(12):
        a = math.radians(30 * i)

        def mark(r):
            return x + r * math.sin(a), y + r * math.cos(a)

        sheet.line(*mark(63), *mark(69))
        sheet.drawCentredString(*mark(74), str(i * 30 if i <= 6 else i * 30 - 360))
    sheet.setStrokeColor(HexColor(OR))
    sheet.circle(x, y, 27)
    sheet.drawCentredString(x, y, "Cut 54 mm")
    sheet.line(184, 28, 234, 28)
    note(185, 20, "Check 50 mm")
    for j, (title, body) in enumerate(
        [
            (
                "01   /   Cut only the orange circle",
                [
                    "Mark the outer ticks beyond the wheel.",
                    "Set beam 15 across the lid, centred on",
                    "the hole. Fit inserts from above.",
                ],
            ),
            (
                "02   /   Seat wheel 14",
                [
                    "Feed leads through the wheel and fit",
                    "the head before lowering through 15.",
                    "Secure the sling, tie and reflector.",
                    "Tug-test above padding before use.",
                ],
            ),
            (
                "03   /   Check direction",
                [
                    "Viewed from above, clockwise stays positive.",
                    "Keep raw X. Negate raw Y once before using",
                    "the upright direction formula. Check zero",
                    "and +90 degrees with a gentle breeze.",
                ],
            ),
        ]
    ):
        note(174, 164 - 44 * j, title, True, 11)
        for i, value in enumerate(body):
            note(174, 155 - 44 * j - 6 * i, value)
    sheet.showPage()
    sheet.save()
    return PdfReader(stream)


def main():
    """Write the quick build, fan sheets, transfer templates and inlet appendix."""
    wheel()
    carton()
    fan()
    wiring()
    bypass()
    pattern(
        6,
        "Side vent",
        [
            "Centre on each buffer wall.",
            "Right edge faces the fan.",
            "Cut orange 120 x 140.",
            "Copy ticks to the card.",
            "Marks show open length.",
            "Use twice, one per side.",
        ],
    )
    spreader_sheet()
    pattern(
        8,
        "Fan mask",
        [
            "Trace the outer box end.",
            "Centre on the clear bore.",
            "Cut the orange circle,",
            "174 diameter. Check fit",
            "against the inlet grille.",
            "Keep screw heads clear.",
        ],
    )
    layout()
    c.save()
    pdf = PdfWriter()
    pdf.append(PdfReader(data))
    pdf.append(PdfReader(Path(__file__).with_name("Flow-stand.pdf")), pages=(0, 3))
    pdf.write(DEST / "Templates.pdf")
    guide = PdfWriter()
    guide.append(pages(ROOT / "build/analysis/flowstand/views"))
    guide.append(PdfReader(DEST / "Templates.pdf"))
    for index, (_, title, _) in enumerate(VIEWS):
        guide.add_outline_item(title=title, page_number=index)
    for start, title in [
        (1, "Start and wheel template"),
        (3, "Fan and wiring"),
        (5, "Bypass and cutting templates"),
        (9, "Optional curved inlet"),
    ]:
        guide.add_outline_item(title=title, page_number=len(VIEWS) + start - 1)
    guide.append(joint_sheet())
    guide.add_outline_item(title="Detail A - fan bracket section", page_number=20)
    roof = PdfWriter()
    roof.append(pages(ROOT / "build/analysis/flowstand/views", ROOF))
    roof.append(roof_template())
    roof.append(pages(ROOT / "build/analysis/flowstand/views", MINI))
    roof.append(pages(ROOT / "build/analysis/flowstand/views", FRAME))
    roof.write(DEST / "Roof.pdf")
    guide.append(PdfReader(DEST / "Roof.pdf"))
    guide.add_outline_item(title="Flat floor - inverted W1F", page_number=21)
    guide.add_outline_item(title="Swap W1F and Calypso Mini", page_number=25)
    guide.add_outline_item(title="21 - Inlet stiffener", page_number=28)
    guide.add_outline_item(title="22 - Integrated grid", page_number=29)
    guide.write(DEST / "Workshop.pdf")


if __name__ == "__main__":
    main()
