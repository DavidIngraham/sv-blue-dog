"""Route S1 on its fixed mechanical datums with the KiCad Python interpreter."""

from pathlib import Path
import pcbnew as k
import sys, csv

ROOT = Path(__file__).resolve().parents[5]
D = ROOT / "projects/vessel/actuation/servo/cad/S1"
FILE = D / "S1_Servo.kicad_pcb"
TMP = ROOT / "build/analysis/pd1/servo"
TMP.mkdir(exist_ok=True, parents=True)
b = k.LoadBoard(str(FILE))
b.SetCopperLayerCount(6)
tracks = b.GetTracks()
for t in list(tracks):
    b.Remove(t)
zones = b.Zones()
for z in list(zones):
    b.Remove(z)
with (D / "JLC-BOM.csv").open() as f:
    parts = {
        ref: (row["Comment"], list(row.values())[-1])
        for row in csv.DictReader(f)
        for ref in row["Designator"].split(",")
    }
pads = []
nets = {}
for f in b.GetFootprints():
    r = f.GetReference()
    if r in ("R14", "R15", "R16", "R17", "R18", "R19", "C24", "C25", "C26"):
        x = (
            113.55
            if r in ("R14", "R15", "R16")
            else 115.1
            if r.startswith("C")
            else 116.65
        )
        f.SetPosition(k.VECTOR2I(round(x * 1e6), f.GetPosition().y))
    if r in ("C17", "C18", "C20", "C21"):
        f.SetPosition(
            k.VECTOR2I(
                round((102.45 if r in ("C17", "C18") else 100.45) * 1e6),
                f.GetPosition().y,
            )
        )
    if r in parts:
        f.SetValue(parts[r][0])
        f.GetField("LCSC").SetText(parts[r][1])
    if f.GetField("BOARD_REV"):
        f.GetField("BOARD_REV").SetText("D.3")
    for pad in f.Pads():
        box = pad.GetBoundingBox()
        x, y = pad.GetPosition()
        n = pad.GetNetname().lstrip("/") or "BLOCK"
        nets[n] = pad.GetNet()
        pads.append(
            [
                n,
                ("B_" if f.IsFlipped() else "") + r + "." + pad.GetNumber(),
                x / 1e6 - 95,
                y / 1e6 - 75,
                box.GetWidth() / 1e6,
                box.GetHeight() / 1e6,
                int(pad.GetDrillSizeX() > 0),
            ]
        )
for x, y, dia in [(2.15, 13.3, 3.1), (41.8, 23.2, 3.7), (47.3, 4.4, 3.55)]:
    pads.append(["BLOCK", "hole", x, y, dia, dia, 1])
if "--routed" not in sys.argv:
    with (TMP / "pads.txt").open("w") as f:
        for row in pads:
            print(*row, file=f)
if "--routed" not in sys.argv:
    sys.exit()


def point(x, y):
    """Convert local upper-left millimetres to the servo board datum."""
    return k.VECTOR2I(round((float(x) + 95) * 1e6), round((float(y) + 75) * 1e6))


rows = [r.split() for r in (TMP / "tracks.txt").read_text().splitlines()]
used = {
    (n, a, c)
    for n, z, x, y, u, v, w in rows
    if z not in ("0", "v")
    for a, c in [(x, y), (u, v)]
}
for row in rows:
    n, z, x, y, u, v, w = row
    if z == "v" and n != "GND" and (n, x, y) not in used:
        continue
    if z == "v":
        t = k.PCB_VIA(b)
        t.SetPosition(point(x, y))
        t.SetDrill(300000)
        t.SetLayerPair(k.F_Cu, k.B_Cu)
    else:
        t = k.PCB_TRACK(b)
        t.SetStart(point(x, y))
        t.SetEnd(point(u, v))
        t.SetLayer([k.F_Cu, k.In2_Cu, k.In3_Cu, k.B_Cu][int(z)])
    t.SetWidth(round(float(w) * 1e6))
    t.SetNet(nets[n])
    b.Add(t)
z = k.ZONE(b)
layers = k.LSET()
layers.AddLayer(k.In1_Cu)
layers.AddLayer(k.In4_Cu)
z.SetLayerSet(layers)
z.SetNet(nets["GND"])
z.SetLocalClearance(230000)
z.SetPadConnection(k.ZONE_CONNECTION_FULL)
poly = z.Outline()
poly.NewOutline()
for x, y in [(0.6, 0.6), (49.4, 0.6), (49.4, 29.4), (0.6, 29.4)]:
    pt = point(x, y)
    poly.Append(pt.x, pt.y)
b.Add(z)
k.SaveBoard(str(FILE), b)
sys.path.insert(0, str(ROOT))
from libraries.kicad.finish import finish

finish(FILE)
