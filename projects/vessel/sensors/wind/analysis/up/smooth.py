"""Shorten 45-degree detours while retaining pad, junction and via locations."""

import json
from collections import defaultdict
from shapely import LineString, get_parts, union_all
from projects.vessel.sensors.wind.analysis.down.clean import simplify
from projects.vessel.sensors.wind.analysis.up.masthead import WORK


def main():
    """Write candidate edits for the native --finish step, in local millimetres."""
    data = json.loads((WORK / "native.json").read_text())
    data["cutouts"] = [((20, 20), 2.6)]
    groups = defaultdict(list)
    for name, layer, a, b in data["tracks"]:
        groups[name, layer].append(LineString([a, b]))
    # Multiple escapes can share a trunk. Node all branch points before
    # shortening chains and retain each physical run only once.
    data["tracks"] = [
        (name, layer, a, b)
        for (name, layer), lines in groups.items()
        for line in get_parts(union_all(lines, grid_size=0.000001))
        for a, b in zip(line.coords, list(line.coords)[1:])
    ]
    tracks = simplify(data, "F.Cu") + simplify(data, "B.Cu")
    # Keep the straight ground trunk across C30.2. Two shorter parallel
    # escapes and their links are entirely redundant within this span.
    tracks = [
        (name, layer, a, b)
        for name, layer, a, b in tracks
        if not (
            (name, layer) == ("GND", "F.Cu")
            and all(6.35 <= x <= 7.85 and 9.1 <= y <= 9.2 for x, y in (a, b))
            and max(a[1], b[1]) > 9.1
        )
    ]
    print(len(data["tracks"]), len(tracks))
    (WORK / "gentle.json").write_text(
        json.dumps(dict(pcbSha256=data["pcbSha256"], tracks=tracks))
    )


if __name__ == "__main__":
    main()
