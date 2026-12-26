"""Screen Blue Dog four-layer green boards against JLCPCB process geometry.

Run with the project Python and pass the KiCad 10 Python path as argument.
KiCad exports physical polygons in mm. Shapely screens pairwise gaps in addition
to native DRC, including same-footprint artwork and the two drill directions.
"""

from pathlib import Path
import sys, json, subprocess, hashlib


def extract(filename):
    """Read a board with KiCad Python and emit front and back mask and legend geometry."""
    import pcbnew as p

    board = p.LoadBoard(filename)
    if (
        board.GetCopperLayerCount() != 4
        or abs(p.ToMM(board.GetDesignSettings().GetBoardThickness()) - 1.6) > 0.001
    ):
        raise ValueError("Expected a four-layer 1.6 mm board")
    items = []

    def poly(obj, layer, kind, ref, expansion=0):
        shape = p.SHAPE_POLY_SET()
        obj.TransformShapeToPolygon(shape, layer, expansion, 500, p.ERROR_OUTSIDE)
        for i in range(shape.OutlineCount()):
            line = shape.COutline(i)
            points = [p.ToMM(line.CPoint(j)) for j in range(line.PointCount())]
            if len(points) >= 3:
                items.append([kind, ref, points])

    holes = []
    pitches = []
    swd = board.FindFootprintByReference("SWD1")
    fixture_centres = {"W1F_Wind": (131.1, 81.9), "W1G_Wind": (130.0, 85.0)}
    wind = Path(filename).stem in fixture_centres
    if swd or wind or Path(filename).stem == "Node_AIS":
        assert (
            swd
            and swd.IsFlipped()
            and swd.IsExcludedFromBOM()
            and swd.IsExcludedFromPosFiles()
        )
        names = [
            "/V33" if wind else "+3V3",
            "/SWDIO",
            "/GND" if wind else "GND",
            "/NRST",
            "/SWCLK",
            "/BOOT",
        ]
        assert len(list(swd.Pads())) == 6
        for i, name in enumerate(names):
            a = swd.FindPadByNumber(str(i + 1))
            assert a and a.GetNetname() == name and p.ToMM(a.GetSize()) == (1.0, 1.0)
            assert set(a.GetLayerSet().Seq()) == {p.B_Cu, p.B_Mask}
            x, y = fixture_centres.get(Path(filename).stem, (112.0, 112.3))
            k = -1
            assert p.ToMM(a.GetPosition()) == (
                round(x + k * 1.27 * (1 - i % 3), 3),
                round(y + k * 0.635 * (2 * (i // 3) - 1), 3),
            )
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        pins = []
        for pad in fp.Pads():
            key = ref + "." + pad.GetNumber()
            xy = p.ToMM(pad.GetPosition())
            if pad.GetDrillSize().x:
                holes.append(
                    [
                        key,
                        *xy,
                        p.ToMM(pad.GetDrillSize().x) / 2,
                        p.ToMM(min(pad.GetSize().x, pad.GetSize().y)) / 2,
                        pad.GetNetname(),
                    ]
                )
            items.append(["net", key, pad.GetNetname()])
            if pad.GetNumber() and pad.GetAttribute() == p.PAD_ATTRIB_SMD:
                items.append(["land", key, [*p.ToMM(pad.GetSize()), pad.GetNetname()]])
                for cu, side in ((p.F_Cu, "F"), (p.B_Cu, "B")):
                    if pad.IsOnLayer(cu):
                        poly(pad, cu, side + "copper", key)
                if ref.startswith("U") and not fp.IsDNP():
                    pins.append(xy)
            for layer, side in [(p.F_Mask, "F"), (p.B_Mask, "B")]:
                if pad.IsOnLayer(layer):
                    poly(
                        pad,
                        layer,
                        side + "mask",
                        key,
                        pad.GetSolderMaskExpansion(layer),
                    )
        if len(pins) > 1:
            import math

            pitches.append(
                (
                    min(
                        math.dist(a, b)
                        for i, a in enumerate(pins)
                        for b in pins[i + 1 :]
                    ),
                    ref,
                )
            )
    for tr in board.GetTracks():
        if isinstance(tr, p.PCB_VIA):
            holes.append(
                [
                    "via",
                    *p.ToMM(tr.GetPosition()),
                    p.ToMM(tr.GetDrillValue()) / 2,
                    p.ToMM(tr.GetWidth(p.F_Cu)) / 2,
                    tr.GetNetname(),
                ]
            )
        else:
            items.append(
                [
                    "trace",
                    tr.GetNetname(),
                    [
                        board.GetLayerName(tr.GetLayer()),
                        *p.ToMM(tr.GetStart()),
                        *p.ToMM(tr.GetEnd()),
                        p.ToMM(tr.GetWidth()),
                    ],
                ]
            )
    for ref, group in [("board", board.GetDrawings())] + [
        (fp.GetReference(), fp.GraphicalItems()) for fp in board.GetFootprints()
    ]:
        for item in group:
            layer = item.GetLayer()
            if layer in [p.F_SilkS, p.B_SilkS, p.F_Mask, p.B_Mask]:
                if (
                    layer in [p.F_SilkS, p.B_SilkS]
                    and isinstance(item, p.PCB_SHAPE)
                    and item.GetFillMode() == p.FILL_T_NO_FILL
                ):
                    items.append(["stroke", ref, p.ToMM(item.GetWidth())])
                kind = {
                    p.F_SilkS: "Fsilk",
                    p.B_SilkS: "Bsilk",
                    p.F_Mask: "Fmask",
                    p.B_Mask: "Bmask",
                }[layer]
                poly(item, layer, kind, ref)
    print(json.dumps([items, holes, pitches]))


def check(filename, python):
    """Return minima in mm, reporting each process limit independently."""
    import math
    from shapely import Polygon, STRtree, Point, LineString
    from collections import defaultdict

    rows, holes, pitches = json.loads(
        subprocess.check_output([python, __file__, "--extract", str(filename)])
    )
    groups = defaultdict(list)
    runs = defaultdict(list)
    nets = {}
    checks = {}

    def test(name, value, limit, ref):
        if name not in checks or value < checks[name][0]:
            checks[name] = (round(value, 5), limit, ref)

    for k, ref, data in rows:
        if k == "stroke":
            test("unfilled legend stroke", data, 0.15, ref)
        elif k == "net":
            nets[ref] = data
        elif k == "land":
            nets[ref] = data[2]
            test("SMD land", min(data[:2]), 0.25, ref)
        elif k == "trace":
            layer, x, y, u, v, w = data
            test("track", w, 0.1, ref)
            runs[layer, ref].append((LineString([(x, y), (u, v)]), w))
            groups[layer].append((ref, LineString([(x, y), (u, v)]).buffer(w / 2)))
        else:
            groups[k].append((ref, Polygon(data).buffer(0)))
    for (layer, ref), items in runs.items():
        for i, (a, w) in enumerate(items):
            x, y = a.coords[0]
            dx, dy = [(k - l) / a.length for k, l in zip(a.coords[1], a.coords[0])]
            for b, h in items[:i]:
                low, high = sorted((u - x) * dx + (v - y) * dy for u, v in b.coords)
                if (
                    abs(high - low - b.length) > 1e-7
                    or min(high, a.length) - max(low, 0) < 1e-6
                ):
                    continue
                dist = a.distance(b)
                if dist < 1e-7:
                    raise ValueError(f"overlapping centerlines {ref}: {a}, {b}")
                if dist > (w + h) / 2:
                    test(
                        "parallel same-net tracks",
                        dist - (w + h) / 2,
                        0.25,
                        layer + " " + ref,
                    )
    for pitch, ref in pitches:
        test("IC pitch", pitch, 0.4, ref)
    for i, (key, x, y, r, R, net) in enumerate(holes):
        via = key == "via"
        test("via drill" if via else "pad drill", 2 * r, 0.2, key)
        test(
            "via annulus" if via else "pad annulus", R - r, 0.075 if via else 0.15, key
        )
        for other, u, v, d, D, net2 in holes[i + 1 :]:
            dist = math.hypot(x - u, y - v)
            pair = key + " " + other
            both = not via and other != "via"
            test(
                "pad drills" if both else "via drills",
                dist - r - d,
                0.45 if both else 0.2,
                pair,
            )
            if via != (other == "via") and net != net2:
                test(
                    "PTH drill to via copper",
                    dist - (R + d if via else r + D),
                    0.30,
                    pair,
                )
                test(
                    "via drill to PTH copper",
                    dist - (r + D if via else R + d),
                    0.20,
                    pair,
                )
        if via:
            groups["via"].append((net, Point(x, y).buffer(r)))

    def pairs(a, b, label, limit):
        targets = groups[b]
        tree = STRtree([g for _, g in targets])
        bad = set()
        for i, (left, g) in enumerate(groups[a]):
            for j in tree.query(
                g,
                predicate="dwithin",
                distance=5.0 if a.endswith("silk") or a == b else 0.6,
            ):
                if a == b and j <= i:
                    continue
                right, h = targets[j]
                if a.endswith("copper") and nets[left] and nets[left] == nets[right]:
                    continue
                distance = g.distance(h)
                if (
                    a.endswith("mask")
                    and b.endswith(".Cu")
                    and (
                        nets.get(left) == right or (left == "board" and right == "GND")
                    )
                ):
                    continue
                test(label, distance, limit, left + " " + right)
                if distance < limit - 0.00001:
                    bad.add((left, right, round(distance, 5)))
        if bad:
            print(label, len(bad), sorted(bad)[:10])

    for side in "FB":
        pairs(side + "silk", side + "mask", side + " silk to mask", 0.15)
        pairs(side + "mask", side + "mask", side + " mask web", 0.1)
        pairs(side + "mask", side + ".Cu", side + " mask to adjacent trace", 0.09)
        pairs(side + "copper", side + "copper", "SMD pad gap", 0.15)
    pairs("via", "Fmask", "via drill to front opening", 0.001)
    pairs("via", "Bmask", "via drill to rear opening", 0.001)
    if (
        not {
            "F silk to mask",
            "B silk to mask",
            "SMD pad gap",
            "parallel same-net tracks",
            "unfilled legend stroke",
            "IC pitch",
        }
        <= checks.keys()
    ):
        raise ValueError("Unexpected board geometry")
    return dict(
        board=filename.name,
        sha256=hashlib.sha256(filename.read_bytes()).hexdigest(),
        checks=checks,
    )


if __name__ == "__main__":
    if sys.argv[1] == "--extract":
        extract(sys.argv[2])
    else:
        for file in sys.argv[2:] or [
            "projects/vessel/sensors/ais/cad/n1/Node_AIS.kicad_pcb",
            "projects/vessel/sensors/wind/cad/down/W1F_Wind.kicad_pcb",
        ]:
            result = check(Path(file), sys.argv[1])
            result["ruleHashes"] = {
                ext: hashlib.sha256(
                    Path(file).with_suffix(ext).read_bytes()
                ).hexdigest()
                for ext in [".kicad_pro", ".kicad_dru"]
            }
            result["source"] = "https://jlcpcb.com/capabilities/pcb-capabilities"
            result["process"] = (
                "FR4 4-layer, 1 oz outside, green mask, 1.6 mm, routed, top Economy"
            )
            result["columns"] = ["minimum observed mm", "screen floor mm", "location"]
            result["issues"] = [
                name
                for name, (actual, limit, _) in result["checks"].items()
                if actual < limit - 1e-5
            ]
            print(file, result["issues"])
            print(
                {
                    k: v
                    for k, v in result["checks"].items()
                    if "silk" in k or "same-net" in k
                }
            )
            if result["issues"]:
                raise SystemExit(1)
            Path(file).with_name("JLC-layout.json").write_text(
                json.dumps(result, indent=2) + "\n"
            )
