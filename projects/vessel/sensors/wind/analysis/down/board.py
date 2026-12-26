"""Reuse the Rev E routing flow with an unpasted compass option."""

import sys
import re
import pcbnew as p
from wind_circuit import DNP, DEST, WORK
from layout import wind_board as board


def refine_silk(data):
    """Keep pin markers clear of mask openings and omit tiny 0402 body ticks."""

    def adjust(m):
        t = m[0]
        if '(layer "F.SilkS")' not in t:
            return t
        if "(fp_line" in t and ("0.153641" in t or "0.107836" in t):
            return ""
        if "(fp_poly" in t and "(xy -3.2 -2.62)" in t:
            t = t.replace(" -2.62)", " -2.71)").replace(" -2.85)", " -2.94)")
        if "(fp_poly" in t and "(xy -1.18 -1.09)" in t:
            t = (
                t.replace("-1.18 ", "-1.29 ")
                .replace("-1.32 ", "-1.43 ")
                .replace("-1.04 ", "-1.15 ")
            )
        if "(fill yes)" not in t:
            t = t.replace("(width 0.12)", "(width 0.15)")
        return t

    return re.sub(
        r"(?m)^(\t+)\(fp_(?:line|circle|arc|rect|poly)\n(?s:.*?)^\1\)\n", adjust, data
    )


def library():
    """QST Rev E figure 7, top view, pads 1 to 4 down the left side."""
    original_library()
    s = '(footprint "QMC5883P_LGA16"(version 20260206)(generator "pcbnew")(layer "F.Cu")(attr smd)'
    for i in range(16):
        x, y = -1.3, (i % 4 - 1.5) * 0.5
        w, h = 0.4, 0.25
        for _ in range(i // 4):
            x, y = y, -x
            w, h = h, w
        s += f'(pad "{i + 1}" smd rect(at {x} {y})(size {w} {h})(layers "F.Cu" "F.Mask"))'
    for size, layer in [(1.8, "F.CrtYd"), (1.5, "F.Fab")]:
        s += f'(fp_rect(start -{size} -{size})(end {size} {size})(stroke(width 0.05)(type default))(fill none)(layer "{layer}"))'
    s += '(fp_circle(center -1.32 -1.32)(end -1.22 -1.32)(stroke(width 0.12)(type default))(fill yes)(layer "F.SilkS")))'
    (board.LIB / "QMC5883P_LGA16.kicad_mod").write_text(s)
    for ref in sorted(DNP - {"U9"}):
        q = board.parts[ref]
        source = q.footprint.removesuffix("_NoPaste")
        path = board.LIB / (source + ".kicad_mod")
        name = q.footprint
        data = (
            path.read_text(encoding="utf8")
            .replace('footprint "' + source + '"', 'footprint "' + name + '"')
            .replace('"F.Paste"', "")
        )
        (board.LIB / (name + ".kicad_mod")).write_text(data, encoding="utf8")
        q.land = name
    for file in board.LIB.glob("*.kicad_mod"):
        data = file.read_text(encoding="utf8")
        if refine_silk(data) != data:
            file.write_text(refine_silk(data), encoding="utf8")
    for kind in ["fp", "sym"]:
        path = DEST / (kind + "-lib-table")
        table = path.read_text().replace("Wind E", "Wind F")
        if kind == "fp":
            table = (
                table.rstrip()[:-1].rstrip()
                + "\n"
                + ' (lib (name "BlueDog") (type "KiCad") (uri "${KIPRJMOD}/../../../../../../libraries/kicad/BlueDog.pretty") (options "") (descr "Blue Dog silkscreen"))'
                + "\n)\n"
            )
        path.write_text(table)


def place():
    """Exclude optional parts from placement exports and mark DNP in native CAD."""
    # Equal-size 0603 courtyards. Put the reservoir at U9 pin 10.
    link, cap = board.parts["R1"], board.parts["C94"]
    assert (link.x, link.y, cap.x, cap.y) == (36.35, 16.1, 35.15, 20.5)
    link.x, link.y, cap.x, cap.y = cap.x, cap.y, link.x, link.y
    link.angle, cap.angle = -90, -90
    # Reserve the pin escapes for the local 100 nF and VDDA bypasses.
    sites = {
        "R10": (5.75, 9.4, 90),
        "C30": (7.1, 9.95, 90),
        "R36": (13.7, 17.85, 180),
        "C32": (16.05, 11.85, 90),
        "R62": (11.6, 5.35, 180),
        "C14": (11.2, 24.0, 90),
        "TP12": (1.4, 19.2, 0),
        "C16": (21.15, 23.75, 180),
        "C10": (27.1, 17.05, 180),
        "D4": (27.1, 19.3, 0),
        "C5": (26.5, 27.75, 180),
        "C11": (21.05, 19.75, -90),
        "C92": (14.8, 26.0, 180),
        "C91": (29.6, 20.35, -90),
        "R73": (31.15, 20.0, 0),
        "R52": (30.7, 21.6, -90),
        "R13": (32.25, 21.1, 0),
    }
    for ref, site in ({} if "--seed" in sys.argv else sites).items():
        q = board.parts[ref]
        q.x, q.y, q.angle = site
    original_place()
    for fp in board.board.GetFootprints():
        if fp.GetReference() in DNP:
            fp.SetDNP(True)
            fp.SetExcludedFromPosFiles(True)


def silk(text, *args, **kwargs):
    """Identify the physical revision."""
    original_silk(text.replace("W1 E", "W1 F"), *args, **kwargs)


if __name__ == "__main__":
    original_library, original_place, original_silk = (
        board.library,
        board.place,
        board.silk,
    )
    board.library, board.place, board.silk = library, place, silk
    WORK.mkdir(parents=True, exist_ok=True)
    board.main()
