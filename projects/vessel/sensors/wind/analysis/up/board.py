"""W1G KiCad 10 layout. Use local mm from the upper left of the 40 mm disc."""

import csv
import json
import hashlib
import math
import re
from pathlib import Path
import shutil
import subprocess
import sys
from collections import defaultdict

import pcbnew as p

ROOT = Path(__file__).resolve().parents[6]
SRC = ROOT / "projects/vessel/sensors/wind/cad/down"
OUT = ROOT / "projects/vessel/sensors/wind/cad/up"
WORK = ROOT / "build/analysis/W1G/stem"
PCB = OUT / "W1G_Wind.kicad_pcb"
HARNESS = [(-3.2, -3.2), (3.2, -3.2), (-3.2, 3.2), (3.2, 3.2)]
SITES = {
    "J1": (20, 20),
    "J2": (20, 5),
    "J3": (35, 20),
    "J4": (20, 35),
    "J5": (5, 20),
    "SWD1": (30, 10),
}


def point(x, y):
    """Convert a local mm pair to a KiCad page position."""
    return p.VECTOR2I_MM(100 + x, 75 + y)


def xy(pt):
    """Return local mm without KiCad's page offset."""
    x, y = p.ToMM(pt)
    return round(x - 100, 6), round(y - 75, 6)


def prepare():
    """Copy the unchanged F circuit and process rules, updating project identity."""
    for file in ("fp-lib-table", "sym-lib-table", "Wind.kicad_sym"):
        (OUT / file).write_text(
            (SRC / file).read_text(encoding="utf8").replace("W1 Wind F", "W1 Wind G"),
            encoding="utf8",
        )
    shutil.copytree(SRC / "Wind.pretty", OUT / "Wind.pretty", dirs_exist_ok=True)
    for suffix in (".kicad_sch", ".kicad_pro", ".kicad_dru"):
        text = (SRC / ("W1F_Wind" + suffix)).read_text(encoding="utf8")
        for a, b in [
            ("W1F_Wind", "W1G_Wind"),
            ('rev "F"', 'rev "G"'),
            ("2026-12-16", "2026-12-19"),
            ("16 DEC 2026", "19 DEC 2026"),
            ("Rev F", "Rev G"),
            ("REV F", "REV G"),
        ]:
            text = text.replace(a, b)
        PCB.with_suffix(suffix).write_text(text, encoding="utf8")
    board = p.LoadBoard(str(SRC / "W1F_Wind.kicad_pcb"))
    # Stop the SOIC outline before the U5 polarity triangle. Preserve both
    # pin-one marks and the exact courtyard, copper and solder mask.
    soic = OUT / "Wind.pretty/SOIC-8_3.9x4.9mm_P1.27mm.kicad_mod"
    silk = soic.read_text()
    amp = board.FindFootprintByReference("U3")
    for item in amp.GraphicalItems():
        if item.GetLayer() != p.F_SilkS or item.GetShape() != p.SHAPE_T_SEGMENT:
            continue
        for read, write in [(item.GetStart, item.SetStart), (item.GetEnd, item.SetEnd)]:
            delta = read() - amp.GetPosition()
            if delta.x == 2060000 and delta.y > 0:
                delta.x = 600000
                write(amp.GetPosition() + delta)
    soic.write_text(
        silk.replace(" 2.06 2.465)", " 0.6 2.465)").replace(" 2.06 2.56)", " 0.6 2.56)")
    )
    harness = board.FindFootprintByReference("J1")
    for pad in harness.Pads():
        x, y = HARNESS[int(pad.GetNumber()) - 1]
        pad.SetPosition(point(28 + x, 34 + y))
    for item in harness.GraphicalItems():
        if item.GetLayer() == p.F_CrtYd:
            item.SetStart(point(23.8, 29.8))
            item.SetEnd(point(32.2, 38.2))
    lib = OUT / "Wind.pretty/Harness.kicad_mod"
    art = lib.read_text()
    for old, (x, y) in zip((-3, -1, 1, 3), HARNESS, strict=True):
        art = art.replace(f"(at {old} 0)", f"(at {x} {y})")
    lib.write_text(
        art.replace("-3.98 -0.98", "-4.2 -4.2").replace("3.98 0.98", "4.2 4.2")
    )
    hole = p.PCB_SHAPE(board)
    hole.SetShape(p.SHAPE_T_CIRCLE)
    hole.SetLayer(p.Edge_Cuts)
    hole.SetCenter(point(20, 20))
    hole.SetEnd(point(22.6, 20))
    hole.SetWidth(50000)
    board.Add(hole)
    for t in list(board.GetTracks()):
        board.Delete(t)
    return board


def placement(board):
    """Keep interface datums fixed while repacking F courtyards and bypass parts."""
    boxes = []
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref in SITES:
            fp.SetPosition(point(*SITES[ref]))
        if ref in ("SWD1", "LOGO1"):
            continue
        fp.BuildCourtyardCaches()
        w, h = p.ToMM(fp.GetCourtyard(p.F_CrtYd).BBox().GetSize())
        if ref == "U1":
            # Lock the actual 10.39 mm courtyard between J2 and the stem.
            # The packer's J prefix denotes a fixed obstacle.
            boxes.append(("J_U1", 27.6, 10.5, w / 2, h / 2, 1))
            continue
        boxes.append((ref, *xy(fp.GetPosition()), w / 2, h / 2, 1))
    for i in [11, *range(11)]:
        data = "".join(" ".join(map(str, row)) + "\n" for row in boxes[i:] + boxes[:i])
        solved = subprocess.run(
            [WORK / "pack.exe"], input=data, text=True, stdout=subprocess.PIPE
        )
        if not solved.returncode:
            break
    solved.check_returncode()
    for line in solved.stdout.splitlines():
        ref, x, y, turn = line.split()
        fp = board.FindFootprintByReference(ref.removeprefix("J_"))
        fp.SetPosition(point(float(x), float(y)))
        if int(turn):
            fp.SetOrientationDegrees(fp.GetOrientationDegrees() + 90)


def jobs(board):
    """Use the wind router format with explicit rear start and destination bits."""
    groups = defaultdict(list)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            groups[pad.GetNetname()].append(
                (fp.GetReference() + "." + pad.GetNumber(), pad)
            )
    rows = []
    # Radial keepout for the routed edge plus 0.5 mm copper clearance.
    # The router already expands rectangles by 0.15 for tracks, 0.325 for vias.
    for step in range(31):
        y = step * 0.1
        rows.append((-1, 2, 20, 20, 2 * math.sqrt(9 - y * y), 2 * (y + 0.1), "stem"))
    tasks = []
    names = ["", *sorted(groups)]
    for idx, n in enumerate(names[1:], 1):
        targets = []
        for key, pad in sorted(groups[n]):
            x, y = xy(pad.GetPosition())
            layer = 2 if pad.GetDrillSize().x else int(key.startswith("SWD"))
            rows.append(
                (idx, layer, x, y, *p.ToMM(pad.GetBoundingBox().GetSize()), key)
            )
            if n in ("/GND", "/V33"):
                if layer != 2:
                    tasks.append(
                        (
                            -80
                            if key.startswith("U1.")
                            else -15
                            if key.startswith("U")
                            else -8,
                            idx,
                            4 + 8 * layer,
                            x,
                            y,
                            x,
                            y,
                            key,
                        )
                    )
            elif n:
                targets.append((x, y, int(layer == 1)))
        tree = targets[:1]
        for _ in targets[1:]:
            dist, a, b = min(
                (math.dist(a[:2], b[:2]), a, b)
                for a in tree
                for b in targets
                if b not in tree
            )
            tree.append(b)
            priority = dist
            if (
                n[1:]
                in "G1 G12 VDDA REF PLUS MINUS PLUS2 MINUS2 CA CB CA2 CB2 MUX_A MUX_B MUX_A2 MUX_B2".split()
            ):
                priority -= 25
            if n in ("/VM", "/V5", "/AV33") and dist < 3:
                priority -= 32
            # The front-only tree refiner must skip every branch on fixture nets.
            code = 35 if any(z for _, _, z in targets) else 3
            tasks.append(
                (priority, idx, code + 8 * a[2] + 16 * b[2], *a[:2], *b[:2], n)
            )
    payload = "".join(
        " ".join(map(str, r)) + "\n" for r in rows + [t[1:] for t in sorted(tasks)]
    )
    return names, payload


def route(board):
    """Route both copper faces, preserving the reference and power planes."""
    names, data = jobs(board)
    source = WORK / "routes.in"
    path = WORK / "routes.out"
    refined = WORK / "refined.out"
    if "--reuse" in sys.argv:
        if source.read_text() != data or not refined.stat().st_size:
            raise ValueError("Changed pad inputs")
    else:
        source.write_text(data)
        for cmd, out in [
            ([WORK / "route.exe"], path),
            ([WORK / "refine.exe", path], refined),
        ]:
            with out.open("w") as stream:
                subprocess.run(
                    cmd, cwd=WORK, input=data, text=True, stdout=stream, check=True
                )
    traces = [
        tuple(map(float, row.split())) for row in refined.read_text().splitlines()
    ]
    rear = {
        (idx, a, b)
        for idx, l, x, y, u, v in traces
        if l == 1
        for a, b in [(x, y), (u, v)]
    }
    for idx, l, x, y, u, v in traces:
        name = names[int(idx)]
        if l == 2:
            if name not in ("/GND", "/V33") and (idx, x, y) not in rear:
                continue
            t = p.PCB_VIA(board)
            t.SetPosition(point(x, y))
            t.SetWidth(450000)
            t.SetDrill(200000)
            t.SetLayerPair(p.F_Cu, p.B_Cu)
        else:
            t = p.PCB_TRACK(board)
            t.SetStart(point(x, y))
            t.SetEnd(point(u, v))
            t.SetLayer(p.F_Cu if l == 0 else p.B_Cu)
            t.SetWidth(100000)
        t.SetNet(board.FindNet(name))
        board.Add(t)


def legend(board):
    """Mark connector polarity on the solder side and update the board revision."""
    # Keep the full-size wordmark below the central harness and the dog above.

    lib = OUT / "Wind.pretty"
    art = (ROOT / "libraries/kicad/BlueDog.pretty/BlueDog_18mm.kicad_mod").read_text()

    def resize(match):
        kind, x, y = match[1], float(match[2]), float(match[3])
        if y == 10:
            return f"({kind} {x} 17.8)"
        return f"({kind} {0.57 * x:.6f} {0.57 * y:.6f})"

    art = re.sub(r"\((xy|start|end) ([-.\d]+) ([-.\d]+)\)", resize, art)
    art = art.replace("BlueDog_18mm", "BlueDog_W1G").replace(
        "18.2 x 21 mm", "split around harness"
    )
    art = art.replace("(at 0 10.0 0)", "(at 0 17.8 0)").replace(
        "(at 0 7.24 0)", "(at 0 14.7 0)"
    )
    (lib / "BlueDog_W1G.kicad_mod").write_text(art)

    logo = p.FootprintLoad(str(lib), "BlueDog_W1G")
    logo.SetFPID(p.LIB_ID("Wind", "BlueDog_W1G"))
    logo.SetReference("LOGO1")
    logo.SetField("PART_NUMBER", "W1")
    logo.SetField("BOARD_REV", "G")
    old_logo = board.FindFootprintByReference("LOGO1")
    board.Delete(old_logo)
    board.Add(logo)
    logo.SetPosition(point(20, 12.7))
    logo.Flip(logo.GetPosition(), p.FLIP_DIRECTION_LEFT_RIGHT)
    for item in list(board.GetDrawings()):
        if item.GetLayer() != p.B_SilkS:
            continue
        if not isinstance(item, p.PCB_TEXT):
            board.Delete(item)
            continue
        x, y = xy(item.GetPosition())
        label = item.GetText()
        if label in ("5V", "G", "TX", "RX"):
            item.SetPosition(
                point(
                    *{
                        "5V": (14.4, 16.8),
                        "G": (25.6, 16.8),
                        "TX": (14.4, 23.2),
                        "RX": (25.6, 23.2),
                    }[label]
                )
            )
        elif label in ("A", "B"):
            item.SetPosition(point(16, 5 if label == "A" else 35))
        else:
            scale = 17.1 if label in ("M", "P") else 12.6
            if abs(x - 20) > 10:
                x = 20 + math.copysign(scale, x - 20)
            else:
                y = 20 + math.copysign(scale, y - 20)
            item.SetPosition(point(x, y))
    for text, x, y in [("SWD", 30, 8), ("1", 27.25, 10.65)]:
        item = p.PCB_TEXT(board)
        item.SetLayer(p.B_SilkS)
        item.SetMirrored(True)
        item.SetText(text)
        item.SetPosition(point(x, y))
        item.SetTextSize(p.VECTOR2I_MM(0.82, 1))
        item.SetTextThickness(p.FromMM(0.17))
        board.Add(item)


def save(board):
    """Recheck F endpoints and write board, pad map and footprint centres."""
    with (SRC / "Pads.csv").open() as f:
        old = {r["Contact"]: r for r in csv.DictReader(f)}
    rows = []
    pads = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref == "LOGO1":
            continue
        rows.append(
            (
                ref,
                fp.GetValue(),
                *xy(fp.GetPosition()),
                fp.GetOrientationDegrees(),
                fp.GetFPID().GetLibItemName(),
            )
        )
        for pad in fp.Pads():
            key = ref + "." + pad.GetNumber()
            r = old.pop(key, {"Purpose": ""})
            pads.append(
                (
                    key,
                    pad.GetNetname().lstrip("/"),
                    *xy(pad.GetPosition()),
                    r["Purpose"],
                )
            )
    assert not old
    for name, body in [("Placement", rows), ("Pads", pads)]:
        with (OUT / (name + ".csv")).open("w", newline="") as f:
            csv.writer(f).writerows(
                [
                    (SRC / (name + ".csv")).read_text().splitlines()[0].split(","),
                    *sorted(body),
                ]
            )
    p.ZONE_FILLER(board).Fill(board.Zones())
    p.SaveBoard(str(PCB), board)


def verify():
    """Compare every native pad and assembly option and snapshot copper in local mm."""

    def endpoints(b):
        return {
            (fp.GetReference(), pad.GetNumber()): (
                pad.GetNetname(),
                fp.GetValue(),
                fp.IsDNP(),
                str(fp.GetFPID().GetLibItemName()),
                tuple(p.ToMM(pad.GetDrillSize())),
            )
            for fp in b.GetFootprints()
            for pad in fp.Pads()
        }

    old = p.LoadBoard(str(SRC / "W1F_Wind.kicad_pcb"))
    board = p.LoadBoard(str(PCB))
    pins = endpoints(board)
    assert pins == endpoints(old)
    circles = [edge for edge in board.GetDrawings() if edge.GetLayer() == p.Edge_Cuts]
    assert sorted(p.ToMM(edge.GetRadius()) for edge in circles) == [2.6, 20.0]
    assert all(xy(edge.GetCenter()) == (20, 20) for edge in circles)
    for pad in board.FindFootprintByReference("J1").Pads():
        x, y = HARNESS[int(pad.GetNumber()) - 1]
        assert math.dist(xy(pad.GetPosition()), (20 + x, 20 + y)) < 0.00001
    assert board.GetCopperLayerCount() == 4 and {
        z.GetNetname() for z in board.Zones()
    } == {"/GND", "/V33"}
    for ref, pos in SITES.items():
        assert xy(board.FindFootprintByReference(ref).GetPosition()) == pos
    tracks = []
    vias = []
    pads = []
    parts = {}
    dnp = []
    for t in board.GetTracks():
        net = t.GetNetname().lstrip("/")
        if isinstance(t, p.PCB_VIA):
            vias.append((net, xy(t.GetPosition())))
        else:
            tracks.append((net, t.GetLayerName(), xy(t.GetStart()), xy(t.GetEnd())))
    for fp in board.GetFootprints():
        fp.BuildCourtyardCaches()
        ref = fp.GetReference()
        if fp.IsDNP():
            dnp.append(ref)
        if ref not in ("LOGO1", "SWD1"):
            parts[ref] = [
                *xy(fp.GetPosition()),
                *p.ToMM(fp.GetCourtyard(p.F_CrtYd).BBox().GetSize()),
            ]
        for pad in fp.Pads():
            key = fp.GetReference() + "." + pad.GetNumber()
            pads.append(
                (
                    key,
                    pad.GetNetname().lstrip("/"),
                    *xy(pad.GetPosition()),
                    *p.ToMM(pad.GetBoundingBox().GetSize()),
                )
            )
    (WORK / "initial.json").write_text(json.dumps(dict(parts=parts, dnp=dnp)))
    (WORK / "centers.json").write_text(
        json.dumps({key: [x, y] for key, _, x, y, _, _ in pads})
    )
    result = dict(
        pcbSha256=hashlib.sha256(PCB.read_bytes()).hexdigest(),
        tracks=sorted(tracks),
        vias=sorted(vias),
        pads=sorted(pads),
    )
    (WORK / "native.json").write_text(json.dumps(result))
    print("Matched pads", len(pins), "vias", len(vias), "segments", len(tracks))


def finish():
    """Install simplified centrelines only on the board from which they came."""
    changes = json.loads((WORK / "gentle.json").read_text())
    assert changes["pcbSha256"] == hashlib.sha256(PCB.read_bytes()).hexdigest()
    layout = p.LoadBoard(str(PCB))
    for item in list(layout.GetTracks()):
        if not isinstance(item, p.PCB_VIA):
            layout.Delete(item)
    for name, layer, start, end in changes["tracks"]:
        item = p.PCB_TRACK(layout)
        item.SetStart(point(*start))
        item.SetEnd(point(*end))
        item.SetWidth(100000)
        item.SetLayer(p.F_Cu if layer == "F.Cu" else p.B_Cu)
        item.SetNet(layout.FindNet("/" + name))
        layout.Add(item)
    save(layout)


if __name__ == "__main__":
    if "--finish" in sys.argv:
        finish()
    elif "--verify" not in sys.argv:
        board = prepare()
        placement(board)
        route(board)
        # Move the ground probe away from U2's pin-one mark along its trace.
        probe = board.FindFootprintByReference("TP46")
        assert xy(probe.GetPosition()) == (3.05, 22)
        probe.SetPosition(point(3.05, 21.85))
        legend(board)
        save(board)
    verify()
