"""US Letter templates for the cardboard W1F flow stand concept, in mm."""

import math
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

INK, TEAL, ORANGE, PALE = "#173441", "#00756F", "#AE4917", "#BBCED0"


def wall():
    """Develop half of one smooth square contraction wall along its centreline."""
    points = []
    run = 0
    for i in range(3801):
        u = i / 3800
        radius = 200 - 100 * u**2 * (3 - 2 * u)
        if points:
            run += math.hypot(0.1, radius - points[-1][1])
        points.append((run, radius))
    return points


def main():
    """Draw three adjoining half-panel templates and a rotary station pattern."""
    pdf = Canvas(
        str(Path(__file__).with_name("Flow-stand.pdf")), pagesize=landscape(letter)
    )
    pdf.setTitle("W1F | Cardboard contraction and rotary station")

    def label(x, y, text, size=10, color=INK, bold=False, center=False):
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size / mm)
        pdf.setFillColor(HexColor(color))
        (pdf.drawCentredString if center else pdf.drawString)(x, y, text)

    def line(x, y, a, b, c=INK, w=0.24):
        pdf.setLineWidth(w)
        pdf.setStrokeColor(HexColor(c))
        pdf.line(x, y, a, b)

    def ring(x, y, r, c=INK):
        pdf.setStrokeColor(HexColor(c))
        pdf.setLineWidth(0.25)
        pdf.circle(x, y, r)

    def page(n, title):
        pdf.scale(mm, mm)
        label(
            17,
            199,
            f"W1F    /    AIRFLOW FIXTURE      +      {n}  OF  4",
            9,
            TEAL,
            True,
        )
        label(17, 188, title, 20, INK, True)
        label(
            17,
            12,
            "US LETTER    /    ACTUAL SIZE    /    Check 100 mm before cutting.",
            9,
        )
        line(157, 14, 257, 14)
        for k in range(11):
            line(157 + k * 10, 14, 157 + k * 10, 14 + (4 if k % 5 == 0 else 2))

    points = wall()
    total = points[-1][0]
    assert 395 < total < 397
    for n, (lo, hi) in enumerate([(0, 1300), (1300, 2500), (2500, 3800)], 1):
        page(
            n,
            [
                "Inlet   /   Half wall",
                "Middle   /   Half wall",
                "Outlet   /   Half wall",
            ][n - 1],
        )
        label(
            17,
            180,
            "Trace both sides of the centreline by flipping the assembled pattern. Make four identical panels.",
            10,
        )
        start = points[lo][0]
        end = points[hi][0]

        def xy(i):
            s, r = points[i]
            return 36 + r, 172 - (s - start)

        x0, y0 = xy(lo)
        x1, y1 = xy(hi)
        line(36, y0, x0, y0, TEAL if lo else INK)
        line(36, y1, x1, y1, TEAL if hi < 3800 else INK)
        line(36, y0, 36, y1, ORANGE, 0.45)
        path = pdf.beginPath()
        path.moveTo(x0, y0)
        for i in range(lo + 5, hi + 1, 5):
            path.lineTo(*xy(i))
        pdf.setStrokeColor(HexColor(INK))
        pdf.setLineWidth(0.45)
        pdf.drawPath(path)
        for i in range(lo, hi + 1, 100):
            x, y = xy(i)
            line(36, y, 39, y, ORANGE)
            if i % 500 == 0 and lo < i < hi:
                line(39, y, x, y, PALE, 0.15)
        for x in (48, 124):
            for y, sign in ((y0, -1), (y1, 1)):
                line(x, y, x, y + sign * 4, TEAL)
        label(48, 163, ["400 mm inlet", "Join A", "Join B"][n - 1], 11, TEAL, True)
        label(48, y1 + 5, ["Join A", "Join B", "200 mm outlet"][n - 1], 11, TEAL, True)
        label(48, 115, "CENTRELINE AT LEFT", 10, ORANGE, True)
        label(48, 105, "Cut the black outer edge.", 10)
        label(48, 98, "Butt the teal lines together.", 10)
        label(48, 91, "Match the two registration ticks.", 10)
        label(48, 78, f"Flat length of this piece   {end - start:.2f} mm", 10, TEAL)
        label(48, 71, f"Full flat wall length   {total:.2f} mm", 10, TEAL)
        label(48, 64, "Assembled axial length   380 mm", 10, TEAL)
        label(
            17,
            24,
            "Use thin bendable card. Tape seams outside. The shape describes the inside surface and excludes material thickness.",
            9,
        )
        pdf.showPage()
    page(4, "Manual yaw dial   /   Future S1 belt drive")
    label(
        17,
        179,
        "Cut out the dial. Bond it to a rigid disc below the tunnel floor. Set a fixed pointer and verify zero after each remount.",
        10,
    )
    x, y = 83, 107
    for r in (6, 50, 65):
        ring(x, y, r, PALE if r == 50 else INK)
    for i in range(360):
        a = math.radians(i)

        def polar(r):
            return x + r * math.sin(a), y + r * math.cos(a)

        heavy = i % 30 == 0
        line(
            *polar(59 if heavy else 61 if i % 5 == 0 else 63),
            *polar(65),
            TEAL if heavy else INK,
            0.45 if heavy else 0.17,
        )
        if heavy:
            label(*polar(55), str(i), 9, TEAL, True, True)
            ring(*polar(50), 1.6, ORANGE)
    for dx, dy in [(1, 0), (0, 1)]:
        line(x - 9 * dx, y - 9 * dy, x + 9 * dx, y + 9 * dy)
    label(x, y + 21, "W1F    /    30 DEG", 13, INK, True, True)
    label(x, y - 20, "12 mm spindle guide", 10, INK, False, True)
    label(x, y - 28, "100 mm pitch circle", 10, ORANGE, False, True)
    label(157, 160, "Manual fixture", 13, TEAL, True)
    for j, t in enumerate(
        [
            "Use a 130 mm disc. Transfer the 12 centres",
            "for a removable 3 mm pin. Fit-test holes before",
            "drilling the disc. Keep the pointer fixed.",
            "Read from the printed side. Check angle sign",
            "against the head viewed from above.",
        ]
    ):
        label(157, 151 - 6 * j, t)
    label(157, 111, "Drive plane below dial", 13, TEAL, True)
    for j, t in enumerate(
        [
            "Two 40-tooth pulleys, 2 mm pitch.",
            "240 mm pitch length, 80 mm axis spacing.",
            "Remove the index pin before powered motion.",
            "Verify shaft fits, clearance and cable travel.",
        ]
    ):
        label(157, 103 - 6 * j, t)
    for cx in (171, 251):
        ring(cx, 56, 40 / math.pi, TEAL)
        ring(cx, 56, 6 if cx == 171 else 4)
        line(cx - 2, 56, cx + 2, 56)
        line(cx, 54, cx, 58)
    for dy in (-40 / math.pi, 40 / math.pi):
        line(171, 56 + dy, 251, 56 + dy, TEAL)
    label(171, 36, "Hollow spindle", 9, INK, True, True)
    label(251, 36, "S1 shaft", 9, INK, True, True)
    label(
        17,
        24,
        "Drive pitch diagram at full scale. It shows a separate plane below the dial. Confirm pulley hub and bearing dimensions before fabrication.",
        9,
    )
    pdf.showPage()
    pdf.save()


if __name__ == "__main__":
    main()
