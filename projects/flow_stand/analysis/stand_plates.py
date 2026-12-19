"""Annotated desk views for the workshop guide. Marker coordinates use a 550 x 324 preview."""

from io import BytesIO
from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from pypdf import PdfReader

VIEWS = [
    (
        "whole",
        "How the stand sits on the desk",
        [
            (
                100,
                280,
                "Two printed feet",
                "Tape 09 across the underside at each end of the box. Add two under the buffer. Secure the feet to the desk. The lead exits between them.",
            ),
            (
                317,
                147,
                "Cardboard air path",
                "Air enters at left. Fit 21 or 22 at the inlet. Use open 21 at the lane exit and buffer entrance. Use the box alone first.",
            ),
            (
                423,
                169,
                "Independent fan support",
                "Clamp both printed 11 brackets at the exhaust edge. Allow 900 x 236 mm plus clearance, clamps and shielding.",
            ),
        ],
    ),
    (
        "starter",
        "Start here   /   Wheel 03 and two feet 09",
        [
            (
                203,
                155,
                "Hinged lid",
                "Use a carton roughly 400 long and 200 square inside. Tape one long lid edge as a hinge. Fit 21 or 22 at the inlet before testing.",
            ),
            (
                264,
                206,
                "Print wheel 03",
                "Tape the teal disc to the floor at four points. Fit W1F to the post. Use template 1 for the cable hole and yaw marks.",
            ),
            (
                314,
                260,
                "Lead to the ESP32",
                "Feed bare leads through the post and floor before fitting connectors. Route out sideways between the feet. Keep the ESC disconnected.",
            ),
        ],
    ),
    (
        "closed",
        "Still air   /   Close the same box",
        [
            (
                154,
                162,
                "Two end caps",
                "Use the carton flaps or trace both ends onto scrap card. Seal the perimeter of each cap and the lid seams with tape.",
            ),
            (
                278,
                75,
                "Keep heat outside",
                "Leave the controller and regulator outside. Use the bench firmware. Let readings settle and save a 30 second log before zeroing.",
            ),
            (
                340,
                249,
                "Clear cable route",
                "Seal around the cable at the floor. For a breeze check, remove both caps and use a separate guarded fan. No 6030 is connected here.",
            ),
        ],
    ),
    (
        "under",
        "Under the floor   /   Where the cable goes",
        [
            (
                152,
                74,
                "Trestle 09",
                "Look up from below. The flat 188 mm span touches the carton. Centre each trestle 28 mm from its nearest end. Feet sit on the desk.",
            ),
            (
                300,
                135,
                "Locking pedestal 10",
                "For the bolted mount the top face comes through the slot flush with the floor. Install two M3 inserts facing up. Tape the feet to the desk.",
            ),
            (
                300,
                87,
                "Lead clearance",
                "Route down the centre. Turn toward the inlet first and then sideways around the leg. Leave slack for hand indexing.",
            ),
        ],
    ),
    (
        "mount",
        "Two screws for repeatable angles",
        [
            (
                226,
                182,
                "Wheel lifted for clarity",
                "The wheel sits flat on the floor in use. Its 3.2 mm disc raises the W1F gap centre to about 103 mm above the floor.",
            ),
            (
                304,
                150,
                "Two M3 x 8 screws",
                "Fasten wheel 03 straight to pedestal 10. No card between them. Lock both screws before every 6030 run.",
            ),
            (
                310,
                291,
                "Height adjustment",
                "The pedestal stands 44 mm high. Use 4 mm card on the 40 mm trestles, or shim to match. The fan axis is 144 mm above the desk.",
            ),
        ],
    ),
    (
        "inside",
        "Low flow   /   Near wall and lid removed",
        [
            (
                163,
                188,
                "Sensor in the middle",
                "The fan draws air from left to right. The head sits halfway along the 400 mm lane. Restore both walls and the roof before running.",
            ),
            (
                302,
                128,
                "Removable spacer and plate",
                "Print plate 20 flat. Fit its guides over the 94 mm spacer, 300 mm behind the head. Remove both for normal flow.",
            ),
            (
                382,
                148,
                "Side air enters here",
                "One window on each side admits room air. Here each is half open. Set both equally with power isolated. See sheets 6 and 7.",
            ),
        ],
    ),
    (
        "rear",
        "Rear view   /   Support the fan independently",
        [
            (
                204,
                82,
                "Printed pair 11",
                "Pass four M3 x 25 through 08 and 11 into four separate blocks 13. Each insert opens toward the exhaust. Keep toes downstream.",
            ),
            (
                362,
                219,
                "Clamp both feet",
                "Place both long toes just inside the desk edge. Seat one clamp on each flat pad. Check for rocking and movement before fitting the prop.",
            ),
            (
                252,
                186,
                "Unpowered view",
                "Wiring and independent restraint and shielding omitted. Keep both guards fitted. See sheets 3 and 4 and the assembly notes before power.",
            ),
        ],
    ),
    (
        "honeycomb",
        "Inlet frame 21   /   Optional honeycomb 12",
        [
            (
                172,
                140,
                "Slide 12 through 21",
                "Fit frame 21 first (page 29). Print 12 with passages vertical. Slide it flush with the card mouth, 6 mm behind the frame face.",
            ),
            (
                266,
                186,
                "Hexagonal passages",
                "198 mm square, 36 deep, 16 pitch. About 90% open. Check for strings and missing walls. Keep both round fan grilles installed.",
            ),
            (
                329,
                94,
                "Retain the rim",
                "Centre with card shims. Tape card stops around both faces of the rim so it cannot slide in. Compare readings with and without the tile.",
            ),
        ],
    ),
]


ROOF = [
    (
        "roof-cut",
        "Flat floor   /   W1F hangs from the roof",
        [
            (
                110,
                243,
                "No hardware underneath",
                "Set a 400 mm long, 200 square clear carton on the desk. Use 4 mm card. The near wall is hidden here. Leave the floor intact.",
            ),
            (
                176,
                120,
                "Print 14 and 15",
                "The wheel rests on a beam across both walls. Use two M3 x 8 screws and two inserts. The cable comes straight out on top. Label logs ROOF.",
            ),
            (
                461,
                181,
                "Lower the separate fan",
                "Use 16 near and far at the exhaust edge in place of 11. Keep both clamps, four 13 blocks, guards, restraint, shielding and power cutoff.",
            ),
        ],
    ),
    (
        "roof",
        "Hand indexing from above",
        [
            (
                157,
                130,
                "Set zero",
                "Mark the clock on top of the lid. Point the notch and positive AC upstream. Loosen and remove both screws before turning. Retighten both.",
            ),
            (
                194,
                168,
                "Bridge both side walls",
                "Tape both beam ends over the walls. Secure the lid. Lift the complete lid off for access. Keep cable slack and keep the inlet clear.",
            ),
            (
                419,
                175,
                "Before moving anything",
                "Stop the drive, isolate motor power and wait for rest. For still air detach the fan and buffer, close both ends and unplug the ESC.",
            ),
        ],
    ),
    (
        "roof-detail",
        "Inverted head   /   Secure it before use",
        [
            (
                262,
                155,
                "Grip the ferrule only",
                "Seat the 10 mm ferrule 9 mm deep. Cinch a narrow cable tie around the split tip over the ferrule. Reject slip, twisting or cracked fingers.",
            ),
            (
                285,
                177,
                "Secure the reflector",
                "Retain the fork and lock the sliding hub. Gravity now pulls the reflector away from the fork. Verify the 29 mm gap all around after inversion.",
            ),
            (
                294,
                262,
                "Independent backup",
                "Attach a light safety sling around the closed housing through both small holes in 14. Keep it outside the acoustic paths. Do not hang by leads.",
            ),
        ],
    ),
]


MINI = [
    (
        "mini-swap",
        "One roof   /   Two interchangeable heads",
        [
            (
                342,
                76,
                "Leave 15 installed",
                "Use the same 52 mm opening and both M3 x 8 locks. The wheel lifts out from above. Leave the lid, beam, bypass and fan fixed.",
            ),
            (
                271,
                129,
                "Print 17 and 18",
                "Assemble once. Keep the tripod screw in the Mini and the W1F leads connected. Support the spare wheel on a second box with a hole.",
            ),
            (
                251,
                183,
                "Match the sensor height",
                "The Mini is schematic. Measure the gap centre from the tripod face. Use the next sheet to match the W1F centre. Check inverted readings against upright.",
            ),
        ],
    ),
    (
        "mini-parts",
        "Assemble once   /   Section through stem 18",
        [
            (
                218,
                40,
                "Inner screws stay fitted",
                "Fit two standard M3 inserts in the top of 18. Bolt 17 to 18 through any 19 rings. Choose screw length for 4 to 5 mm of engagement past the disc and rings.",
            ),
            (
                308,
                88,
                "Choose rings 19 in mm",
                "Stack = 32 minus measured base-to-gap distance. Use 1, 2, 4 and 8 as needed. Example only: 24 mm to gap, 8 mm ring, two M3 x 16. Check the result.",
            ),
            (
                301,
                218,
                "Tripod hardware",
                "Feed a 1/4-20 UNC screw down the centre. Seat is 3.2 mm thick. Check thread projection and socket depth first. Never bottom out. Align the direction mark to the notch.",
            ),
        ],
    ),
    (
        "mini-top",
        "Swap heads   /   Only the two outer screws move",
        [
            (
                296,
                32,
                "Remove the outer pair",
                "Isolate motor power and wait for rest. Hold the rim. Remove the two M3 x 8 screws 100 mm apart, top and bottom here. Lift straight out by the disc.",
            ),
            (
                348,
                157,
                "Leave inner pair alone",
                "The screws 32 mm apart and the central tripod screw stay on the carrier. Use the two small sling holes. Seal the centre after assembly.",
            ),
            (
                120,
                135,
                "Set the same yaw",
                "Start with both notches upstream, left here. Refit both outer locks. Select the new head in the panel. Check zero and a +90 degree turn before comparing angles.",
            ),
        ],
    ),
]


FRAME = [
    (
        "frame",
        "21   /   Square the open end before fitting the roof",
        [
            (
                165,
                242,
                "Thin edge down",
                "Print flat with the tabs up. Trim the brim. Stand the 4 mm rail on the desk. The 8 mm rail goes at the top.",
            ),
            (
                266,
                156,
                "Tabs outside",
                "Push the frame against the carton. The flared tabs slide 12 mm over both sides. Smooth bulky seams. Shim loose sides equally with card.",
            ),
            (
                304,
                86,
                "Tape both sides",
                "Match diagonals. Tape tabs to walls. Turn another 21 around for the outlet, thin rail down. Keep the lid free. Cap both faces for still air.",
            ),
        ],
    ),
    (
        "grid",
        "22   /   Honeycomb and inlet frame in one print",
        [
            (
                188,
                166,
                "Choose one inlet",
                "Use 22 instead of the front 21 and loose tile 12. Print with the flat face down, passages vertical and tabs up. No supports or brim.",
            ),
            (
                267,
                168,
                "Guide the card",
                "Set the narrow rail down. Slip the card between the grid rim and the outside tabs. Seat all four edges. Avoid forcing thick seams.",
            ),
            (
                327,
                159,
                "Keep the same outlet",
                "Tape both tabs and seal the edges. Leave the open 21 at the exit. Check the grid for strings and broken cells before each run.",
            ),
        ],
    ),
]


def pages(folder, views=VIEWS):
    """Return landscape illustration pages with keys linked to the rendered features."""
    stream = BytesIO()
    c = Canvas(stream, pagesize=landscape(letter))
    ink = "#12363B"
    teal = "#00675F"

    def label(x, y, value, size, colour=ink, bold=False, centre=False):
        c.setFillColor(HexColor(colour))
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size / mm)
        (c.drawCentredString if centre else c.drawString)(x, y, value)

    for i, (name, title, notes) in enumerate(views, 1):
        c.scale(mm, mm)
        label(10, 204, title, 19, ink, True)
        label(
            211,
            205,
            f"W1F    /    RENDER    {i:02}   OF   {len(views):02}",
            9,
            teal,
            True,
        )
        w = 259
        h = w * 1060 / 1800
        encoded = BytesIO()
        with Image.open(folder / (name + ".png")) as photo:
            photo.convert("RGB").save(encoded, "JPEG", quality=94, subsampling=0)
        encoded.seek(0)
        c.drawImage(ImageReader(encoded), 10, 197 - h, w, h)
        for j, (u, v, heading, body) in enumerate(notes, 1):
            x = 10 + 87 * j - 87
            mx, my = 10 + u / 550 * w, 197 - v / 324 * h
            c.setStrokeColor(HexColor("#FFFFFF"))
            c.setFillColor(HexColor(teal))
            c.setLineWidth(0.65)
            c.circle(mx, my, 4.4, stroke=1, fill=1)
            label(mx, my - 1.35, str(j), 11, "#FFFFFF", True, True)
            label(x, 37, f"{j}    {heading}", 11, teal, True)
            lines = simpleSplit(body, "Helvetica", 9.5, 81 * mm)
            assert len(lines) <= 5, (name, lines)
            for k, line in enumerate(lines):
                label(x, 31 - 4.35 * k, line, 9.5)
        label(
            10,
            6,
            "BLUE DOG    /    Assembly illustration    +    Dimensions in mm    +    Hardware and sensor details simplified",
            8,
            ink,
        )
        label(
            210,
            6,
            "Roof template on next sheet"
            if views is ROOF and i == 3
            else "Roof mount   /   W1F only"
            if views is ROOF
            else "Mini    /    Bench trial only"
            if views is MINI
            else "Fits both wind heads"
            if views is FRAME
            else "Print templates from PDF page 9",
            8,
            teal,
            True,
        )
        c.showPage()
    c.save()
    return PdfReader(stream)
