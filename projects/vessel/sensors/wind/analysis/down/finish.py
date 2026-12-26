"""Export a native layout for cleanup or apply the checked edits in KiCad 10."""

import csv
import json
import sys

import pcbnew as p
from wind_circuit import DEST, WORK, PROJECT
from legend import decorate


def xy(pt):
    """Return local board coordinates in mm."""
    x, y = p.ToMM(pt)
    return round(x - 100, 6), round(y - 75, 6)


def snapshot(board):
    """Preserve ordered trace endpoints, pad extents, via sites and courtyards."""
    tracks = []
    vias = []
    pads = []
    parts = {}
    for a in board.GetTracks():
        net = a.GetNetname().lstrip("/")
        if isinstance(a, p.PCB_VIA):
            vias.append([net, xy(a.GetPosition())])
        else:
            assert a.GetWidth() == 100000
            tracks.append([net, a.GetLayerName(), xy(a.GetStart()), xy(a.GetEnd())])
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        fp.BuildCourtyardCaches()
        parts[ref] = [
            *xy(fp.GetPosition()),
            *p.ToMM(fp.GetCourtyard(p.F_CrtYd).BBox().GetSize()),
        ]
        for pad in fp.Pads():
            pads.append(
                [
                    ref + "." + pad.GetNumber(),
                    pad.GetNetname().lstrip("/"),
                    *xy(pad.GetPosition()),
                    *p.ToMM(pad.GetBoundingBox().GetSize()),
                ]
            )
    return dict(
        tracks=sorted(tracks), vias=sorted(vias), pads=sorted(pads), parts=parts
    )


def ground_branch(tracks):
    """Join C11.2 directly to the common ground run in mm on Rev F."""
    seen = set()
    changed = {
        # The continuous trace crosses TP41. Drop the redundant overlapping spur.
        ((16.95, 20.65), (17.1, 20.8)): None,
        ((17.1, 20.8), (17.1, 21.25)): None,
        ((21.85, 19.3), (22.4, 19.85)): None,
        ((21.6, 20.55), (21.9, 20.55)): None,
        ((20.35, 19.7), (21.2, 20.55)): ((20.35, 19.7), (20.9, 20.25)),
        ((21.3, 20.25), (21.05, 20.25)): ((20.9, 20.25), (21.05, 20.25)),
        ((21.3, 20.25), (21.6, 20.55)): ((21.05, 20.25), (21.35, 20.55)),
        ((21.2, 20.55), (21.9, 20.55)): ((21.35, 20.55), (21.9, 20.55)),
    }
    for net, layer, a, b in tracks:
        if net == "GND" and layer == "F.Cu":
            pair = tuple(a), tuple(b)
            if pair in seen:
                continue
            seen.add(pair)
            points = changed.get(pair, pair)
            if points is None:
                continue
            a, b = points
        yield net, layer, a, b


def add_swd(board):
    """Add the unpopulated rear connector and local taps on the final Rev F routing."""
    lib = DEST.parents[5] / "libraries/kicad/BlueDog.pretty"
    fp = p.FootprintLoad(str(lib.resolve()), "SWD_Pogo_6")
    fp.SetFPID(p.LIB_ID("BlueDog", "SWD_Pogo_6"))
    fp.SetReference("SWD1")
    board.Add(fp)
    fp.SetPosition(p.VECTOR2I_MM(131.1, 81.9))
    fp.Flip(fp.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)
    fp.Rotate(fp.GetPosition(), p.EDA_ANGLE(180, p.DEGREES_T))
    for pad in fp.Pads():
        name = ("/V33", "/SWDIO", "/GND", "/NRST", "/SWCLK", "/BOOT")[
            int(pad.GetNumber()) - 1
        ]
        pad.SetNet(board.FindNet(name))
    # Only the long selector diagonal changes. Stop on a different baseline.
    (diagonal,) = [
        r
        for r in board.GetTracks()
        if r.GetNetname() == "/MUX_B2"
        and r.GetLayer() == p.B_Cu
        and {xy(r.GetStart()), xy(r.GetEnd())} == {(27.35, 2.5), (38.2, 13.35)}
    ]
    board.Delete(diagonal)

    # Local mm from the bounding box corner. One point denotes a plated via.
    def point(x, y):
        return p.VECTOR2I_MM(100 + x, 75 + y)

    for name, layer, points in [
        ("/V33", None, [(33.55, 9.0)]),
        ("/V33", p.B_Cu, [(33.55, 9.0), (31.6, 9.0), (30.15, 7.55), (29.85, 7.55)]),
        (
            "/SWDIO",
            p.B_Cu,
            [
                (28.9, 8.15),
                (28.9, 6.25),
                (29.55, 5.6),
                (32.65, 5.6),
                (34.55, 7.5),
                (34.55, 8.2),
                (34.3, 8.45),
                (32.0, 8.45),
                (31.1, 7.55),
            ],
        ),
        ("/GND", None, [(34.15, 8.05)]),
        ("/GND", p.B_Cu, [(34.15, 8.05), (33.15, 8.05), (32.65, 7.55), (32.35, 7.55)]),
        (
            "/NRST",
            p.B_Cu,
            [(30.05, 8.7), (29.15, 7.8), (29.15, 7.25), (29.85, 6.55), (29.85, 6.25)],
        ),
        ("/SWCLK", None, [(32.15, 11.0)]),
        ("/SWCLK", None, [(30.6, 6.8)]),
        ("/SWCLK", p.B_Cu, [(30.4, 11.0), (32.15, 11.0)]),
        ("/SWCLK", p.F_Cu, [(32.15, 11.0), (32.15, 8.6), (30.6, 7.05), (30.6, 6.8)]),
        ("/SWCLK", p.B_Cu, [(30.6, 6.8), (30.6, 6.75), (31.1, 6.25)]),
        ("/BOOT", None, [(31.8, 6.8)]),
        ("/BOOT", p.B_Cu, [(31.8, 6.8), (32.35, 6.25)]),
        (
            "/MUX_B2",
            p.B_Cu,
            [
                (38.2, 13.35),
                (34.75, 9.9),
                (34.75, 7.4),
                (32.75, 5.4),
                (30.25, 5.4),
                (27.35, 2.5),
            ],
        ),
    ]:
        net = board.FindNet(name)
        if layer is None:
            via = p.PCB_VIA(board)
            via.SetPosition(point(*points[0]))
            via.SetWidth(450000)
            via.SetDrill(200000)
            via.SetLayerPair(p.F_Cu, p.B_Cu)
            via.SetNet(net)
            board.Add(via)
        else:
            for start, end in zip(points, points[1:]):
                trace = p.PCB_TRACK(board)
                trace.SetStart(point(*start))
                trace.SetEnd(point(*end))
                trace.SetWidth(100000)
                trace.SetLayer(layer)
                trace.SetNet(net)
                board.Add(trace)


def apply(board, changes):
    """Replace simplified paths, move aligned items and refresh probe coordinates."""
    for a in list(board.GetTracks()):
        if (
            not isinstance(a, p.PCB_VIA)
            or [a.GetNetname().lstrip("/"), list(xy(a.GetPosition()))]
            in changes["removed"]
        ):
            board.Delete(a)
    for net, layer, a, b in ground_branch(changes["tracks"]):
        t = p.PCB_TRACK(board)
        t.SetLayer(p.F_Cu if layer == "F.Cu" else p.B_Cu)
        t.SetWidth(100000)
        t.SetStart(p.VECTOR2I_MM(100 + a[0], 75 + a[1]))
        t.SetEnd(p.VECTOR2I_MM(100 + b[0], 75 + b[1]))
        t.SetNet(board.FindNet("/" + net))
        board.Add(t)
    for ref, (x, y) in changes["moves"].items():
        board.FindFootprintByReference(ref).SetPosition(p.VECTOR2I_MM(100 + x, 75 + y))
    decorate(board)
    add_swd(board)
    p.ZONE_FILLER(board).Fill(board.Zones())
    centers = {key: [x, y] for key, _, x, y, _, _ in snapshot(board)["pads"]}
    (WORK / "centers.json").write_text(json.dumps(centers))
    with (DEST / "Pads.csv").open(newline="") as stream:
        rows = list(csv.reader(stream))
    rows = [row for row in rows if not row[0].startswith("SWD1.")]
    for pad in board.FindFootprintByReference("SWD1").Pads():
        rows.append(
            [
                "SWD1." + pad.GetNumber(),
                pad.GetNetname().lstrip("/"),
                0,
                0,
                "Rear SWD fixture",
            ]
        )
    for row in rows[1:]:
        row[2:4] = centers[row[0]]
    with (DEST / "Pads.csv").open("w", newline="") as stream:
        csv.writer(stream).writerows(rows)
    pro = DEST / (PROJECT + ".kicad_pro")
    settings = json.loads(pro.read_text())
    layout = settings["board"]["design_settings"]
    layout["rules"].update(
        min_silk_clearance=0.15,
        min_text_height=1.0,
        min_text_thickness=0.15,
        solder_mask_to_copper_clearance=0.09,
    )
    layout.setdefault("defaults", {}).update(
        silk_line_width=0.15, silk_text_thickness=0.16
    )
    pro.write_text(json.dumps(settings, indent=2) + "\n")
    assert p.SaveBoard(str(DEST / (PROJECT + ".kicad_pcb")), board, True)


if __name__ == "__main__":
    source = WORK / "pre-clean.kicad_pcb"
    board = p.LoadBoard(str(source))
    if sys.argv[1] == "export":
        (WORK / "initial.json").write_text(json.dumps(snapshot(board)))
    elif sys.argv[1] == "apply":
        assert json.loads(json.dumps(snapshot(board))) == json.loads(
            (WORK / "initial.json").read_text()
        )
        apply(board, json.loads((WORK / "clean.json").read_text()))
    else:
        raise ValueError("Use export or apply")
