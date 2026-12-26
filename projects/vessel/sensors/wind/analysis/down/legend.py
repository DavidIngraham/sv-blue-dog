"""Draw the W1 rear legend in native KiCad primitives, viewed from the solder side."""

from pathlib import Path
import pcbnew as p


def decorate(board):
    """Use a 40 mm back-view square in mm, with A at the top and C at left."""

    def point(x, y):
        return p.VECTOR2I_MM(140 - x, 75 + y)

    def label(value, x, y, height=1, width=None, stroke=None):
        item = p.PCB_TEXT(board)
        item.SetText(value)
        item.SetLayer(p.B_SilkS)
        item.SetMirrored(True)
        item.SetPosition(point(x, y))
        item.SetTextSize(p.VECTOR2I_MM(width or height, height))
        item.SetTextThickness(p.FromMM(stroke or max(0.17, 0.17 * height)))
        board.Add(item)

    def shape(kind, width, filled):
        item = p.PCB_SHAPE(board)
        item.SetShape(kind)
        item.SetLayer(p.B_SilkS)
        item.SetWidth(p.FromMM(width))
        item.SetFilled(filled)
        board.Add(item)
        return item

    def line(*points, w=0.2):
        for a, b in zip(points, points[1:]):
            item = shape(p.SHAPE_T_SEGMENT, w, False)
            item.SetStart(point(*a))
            item.SetEnd(point(*b))

    for item in list(board.GetDrawings()):
        if item.GetLayer() == p.B_SilkS:
            board.Remove(item)
    library = Path(__file__).resolve().parents[6] / "libraries/kicad/BlueDog.pretty"
    logo = p.FootprintLoad(str(library), "BlueDog_18mm")
    logo.SetFPID(p.LIB_ID("BlueDog", "BlueDog_18mm"))
    logo.SetReference("LOGO1")
    logo.SetField("PART_NUMBER", "W1")
    logo.SetField("BOARD_REV", "F")
    board.Add(logo)
    logo.SetPosition(point(20, 17.7))
    logo.Flip(logo.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)

    for name, x, y in [
        ("A", 20, 5.55),
        ("B", 20, 34.45),
        ("C", 5.55, 20),
        ("D", 34.45, 20),
    ]:
        label(name, x, y, 1.45, 1.35, 0.27)
    for x, y, mark in [
        (18.7, 1.18, "P"),
        (21.3, 1.18, "M"),
        (18.7, 38.82, "M"),
        (21.3, 38.82, "P"),
        (1.15, 18.7, "M"),
        (1.15, 21.3, "P"),
        (38.85, 18.7, "P"),
        (38.85, 21.3, "M"),
    ]:
        label(mark, x, y, 1, 0.88)
    for x, t in [(8.9, "RX"), (11, "TX"), (13, "G"), (15, "5V")]:
        label(t, x, 32.05, 1, 0.76)
    line((8, 31.05), (16, 31.05))
    for x in (8, 16):
        line((x, 31.05), (x, 32.55))
