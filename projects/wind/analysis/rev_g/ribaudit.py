"""Compare G-code paths against the curved webs in a section above the H1 root."""

from collections import defaultdict
import math
import re
import zipfile
from shapely import LineString, union_all, get_parts
import numpy as np
from .socket import WORK


def paths(name):
    """Read the verified Studio export, retaining positive model extrusions only."""
    with zipfile.ZipFile(WORK / (name + "-proof.3mf")) as z:
        data = z.read("Metadata/plate_1.gcode").decode(errors="replace")
        pose = re.search(
            r'<item .*?transform="([^"]+)"', z.read("3D/3dmodel.model").decode()
        )[1]
    a, b, _, c, d, _, _, _, _, tx, ty, _ = map(float, pose.split())
    h = 0
    x = y = 0
    feat = "Custom"
    for line in data.splitlines():
        if line.startswith("; Z_HEIGHT:"):
            h = float(line.split()[-1])
        if line.startswith("; FEATURE:"):
            feat = line[11:]
        if not h or not line.startswith(("G1 X", "G1 Y", "G2 X", "G3 X")):
            continue
        arg = {k: float(v) for k, v in re.findall(r"([XYE])([-0-9.]+)", line)}
        u, v = arg.get("X", x + tx) - tx, arg.get("Y", y + ty) - ty
        if arg.get("E", 0) > 0 and feat not in ("Custom", "Brim"):
            # On these P1S plates the machine Y paths are offset by -2 mm
            # from the build transforms. Check via the straight spar webs.
            yield (
                h,
                feat,
                (a * x + b * (y + 2), c * x + d * (y + 2)),
                (a * u + b * (v + 2), c * u + d * (v + 2)),
            )
        x, y = u, v


def audit(name):
    """Test path chord crossings at the web roots and report bridge move lengths."""
    side = name.startswith("Air")
    hits = defaultdict(list)
    bridges = []
    layers = defaultdict(list)
    bridge_lines = defaultdict(list)
    for h, feat, (x, y), (u, v) in paths(name):
        if name == "Web" and h > 39:
            layers[h].append(LineString([(x, y), (u, v)]))
        if "Bridge" in feat:
            bridges.append(math.hypot(u - x, v - y))
            bridge_lines[h].append(LineString([(x, y), (u, v)]))
        if side:
            plane = (20.125 - 1.5) * (1 if name.endswith("Right") else -1)
            if min(x, u) <= plane < max(x, u):
                hits[h].append(y + (v - y) * (plane - x) / (u - x) + 14.8266)
        elif name == "Web":
            for at in (-19, 19):
                if min(x, u) <= at < max(x, u):
                    hits[h, at].append(y + (v - y) * (at - x) / (u - x) + 0.36634)
    gaps = []
    total = 0
    if side or name == "Web":
        for i in range(730 if side else 190):
            z = round(0.2 + i * 0.16, 2)
            if z < 1.1:
                continue
            for height in (-6, 6):
                if side:
                    # Follow each nominal rib until it meets the outside wall.
                    target = 310 - math.sqrt(
                        (310 - height) ** 2 + 26**2 - (26.1 + z - 0.08) ** 2
                    )
                    tests = [(z, target)]
                else:
                    tests = [((z, k), height) for k in (-19, 19)]
                for key, pos in tests:
                    total += 1
                    values = hits[key]
                    if not any(abs(val - pos) < 0.5 for val in values):
                        gaps.append((key, pos, values))
    spans = {}
    for height, lines in bridge_lines.items():
        prior = max(k for k in layers if k < height)
        coverage = union_all([l.buffer(0.2, quad_segs=3) for l in layers[prior]])
        spans[height] = round(
            max(
                (
                    part.length
                    for l in lines
                    for part in get_parts(l.difference(coverage))
                ),
                default=0,
            ),
            3,
        )
    print(name, total, len(gaps), spans)
    assert not gaps
    return dict(
        tests=total,
        misses=len(gaps),
        longestBridgeMoveMm=round(max(bridges, default=0), 3),
        bridgeGapEstimatesMm=spans,
    )


if __name__ == "__main__":
    for name in ("AirLeft", "AirRight", "Web", "Mirror"):
        audit(name)
