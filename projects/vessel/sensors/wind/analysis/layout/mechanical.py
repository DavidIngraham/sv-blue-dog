"""Measure the populated Rev E KiCad envelope and construct SolidCraft package proxies."""

import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
import numpy as np
import trimesh

ROOT = Path("projects/vessel/sensors/wind/cad/basis/W1E")
WORK = Path("build/analysis/ultrasonic-wind-e")
PCB = ROOT / "W1E_Wind.kicad_pcb"


def vertices(cli, ref=None):
    """Return STL vertices in mm with origin below the center of the PCB."""
    path = WORK / ("pop" + (ref or "") + ".stl")
    cmd = [
        cli,
        "pcb",
        "export",
        "stl",
        "--force",
        "--user-origin",
        "120x95mm",
        "--subst-models",
        "-o",
        str(path),
    ]
    if ref:
        cmd += ["--no-board-body", "--component-filter", ref]
    subprocess.run(cmd + [str(PCB)], check=True, stdout=subprocess.DEVNULL)
    return trimesh.load(path, process=False).vertices


def measure(cli):
    """Measure overall extents and one library model per footprint in placement orientation."""
    v = vertices(cli)
    assert abs(v[:, 2].min()) < 0.001 and v[:, 2].max() < 5.1
    max_r = float(np.linalg.norm(v[v[:, 2] > 1.61, :2], axis=1).max())
    assert max_r < 20.3
    dims = {}
    records = []
    with (ROOT / "Placement.csv").open() as stream:
        for r, val, x, y, deg, fp in list(csv.reader(stream))[1:]:
            if r.startswith(("TP", "J")):
                continue
            turn = round(float(deg) / 90) % 2
            if fp not in dims:
                pts = vertices(cli, r)
                lo, hi = pts.min(axis=0), pts.max(axis=0)
                assert abs(lo[2] - 1.6) < 0.12, (fp, lo, hi)
                size = hi - lo
                dims[fp] = [size[turn], size[1 - turn], hi[2] - 1.6]
            w, d, h = dims[fp]
            if turn:
                w, d = d, w
            records.append(
                [r, *[round(t, 4) for t in (float(x) - 20, 20 - float(y), w, d, h)]]
            )
    assert len(records) == 104
    result = dict(
        source=hashlib.sha256(PCB.read_bytes()).hexdigest(),
        height=float(v[:, 2].max()),
        radius=max_r,
        packages=records,
    )
    (WORK / "population.json").write_text(json.dumps(result, indent=2))
    fit = json.loads((ROOT / "W1E-Fit.json").read_text())
    assert np.isclose(fit["componentRadius"], max_r)
    assert np.isclose(fit["populatedHeight"], result["height"])


def verify():
    """Cross-check the recorded SolidCraft measurements against the saved design files."""
    fit = json.loads((ROOT / "W1E-Fit.json").read_text())
    assert hashlib.sha256(PCB.read_bytes()).hexdigest() == fit["source"]
    with ZipFile(ROOT / "W1E-Head.sc") as archive:
        assert archive.testzip() is None
        cfg = json.loads(archive.read("document.json"))["configs"]
        assert cfg["active"] == "29 mm"
        assert {r["name"]: r["cells"] for r in cfg["rows"]} == {
            "29 mm": ["maxGap - stroke"] + ["false"] * 3,
            "33 mm": ["maxGap"] + ["true"] * 3,
        }
    with (ROOT / "Pads.csv").open() as stream:
        holes = [
            [round(float(r["X mm"]) - 20, 4), round(20 - float(r["Y mm"]), 4), 0.8]
            for r in csv.DictReader(stream)
            if r["Contact"].startswith("J")
        ]
    assert len(holes) == 12 and sorted(holes + [[0, 0, 40]]) == sorted(
        fit["bores"]["Rev E PCB"]
    )
    assert sorted(fit["bores"]["Face carrier"]) == sorted(
        [
            [0, 0, 43],
            [0, 0, 4.8],
            [0, 15, 11.3],
            [0, -15, 11.3],
            [15, 0, 11.3],
            [-15, 0, 11.3],
        ]
    )
    for gap in (29, 33):
        case = fit["settings"][str(gap)]
        assert case["count"] == case["unchecked"] == 0
        assert case["closed"] == case["checked"] == (128 if gap == 29 else 127)
        assert case["componentEnvelopes"] == 104
        step = (ROOT / f"W1E-{gap}.step").read_bytes()
        assert step.count(b"MANIFOLD_SOLID_BREP") == case["closed"]
        assert b"END-ISO-10303-21" in step
        b = case["bounds"]
        assert b["Reflector"][1][2] == -gap
        assert b["Slide guide"][1][2] == b["Reflector"][0][2]
        assert b["Slide guide"][0][2] == b["Friction washer"][1][2]
        assert ("Setting fork" in b) == (gap == 29)
        if gap == 29:
            assert b["Setting fork"][0][2] == b["Mount ferrule"][1][2]
            assert b["Setting fork"][1][2] == b["Friction washer"][0][2]
        else:
            assert b["Friction washer"][0][2] == b["Mount ferrule"][1][2]
        assert b["Rev E PCB"][0][2] - b["Center mast"][1][2] == 5
        assert (
            b["Service cover"][0][2] - b["Rev E PCB"][0][2] - fit["populatedHeight"]
            > 1.75
        )
        for name in ("NE", "NW", "SE", "SW"):
            lo, hi = b[name + " board foot"]
            assert hi[2] == b["Rev E PCB"][0][2]
            for x, y, _ in holes:
                assert (
                    np.hypot(x - (hi[0] + lo[0]) / 2, y - (hi[1] + lo[1]) / 2)
                    > 2.5 + 0.75
                )
    print(
        "Saved fit records, assembly counts, stop stack, board holes and support locations agree."
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        measure(sys.argv[1])
    verify()
