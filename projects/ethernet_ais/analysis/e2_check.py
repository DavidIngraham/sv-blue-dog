"""Compare routed E2 receiver tracks to E1 and cross-check enclosure geometry in mm."""

from pathlib import Path
import json, hashlib
import pcbnew as p

root = Path("projects/ethernet_ais/cad")
out = root / "E2"
work = Path("build/analysis/ais/ethernet/E2")


def inspect():
    """Require identical RF segments, clearance at drill centres and coax depth."""
    boards = [p.LoadBoard(str(root / n / (n + ".kicad_pcb"))) for n in ("E1", "E2")]

    def route(b, n):
        return sorted(
            (t.GetLayer(), t.GetWidth(), *p.ToMM(t.GetStart()), *p.ToMM(t.GetEnd()))
            for t in b.GetTracks()
            if t.GetNetname() == "/" + n
        )

    counts = {}
    for n in "COAX PRE SAW_IN SAW_OUT ANT LC1 LC2 LC3 LC4 RF".split():
        a, b = [route(board, n) for board in boards]
        assert a and a == b, n
        counts[n] = len(a)
    board = boards[-1]
    pads = list(board.GetPads())
    vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
    assert not any(
        a.HitTest(t.GetPosition(), t.GetDrillValue() // 2) for t in vias for a in pads
    )
    bodies = json.loads((work / "Left.json").read_text())["bodies"]
    part = {b["name"]: b for b in bodies}
    positions = {}
    for i, boss in enumerate(["Boss55", "Boss59", "Boss57", "Boss61"], 1):
        ref = f"H{i}"
        pad = list(board.FindFootprintByReference(ref).Pads())[0]
        assert pad.GetDrillSize().x == 3200000
        x, y = p.ToMM(pad.GetPosition())
        screw = {1: 1, 2: 3, 3: 2, 4: 4}[i]
        for name in [boss, f"Screw{screw}", f"Head{screw}"]:
            box = part[name]["bbox"]
            assert all(
                abs((lo + hi) / 2 - centre) < 0.001
                for lo, hi, centre in zip(box["min"], box["max"], [x, -y - 2.5])
            )
        positions[ref] = [round(x - 71, 3), round(y - 50, 3)]
    gap = part["ServiceLoop"]["bbox"]["min"][2] - max(
        b["bbox"]["max"][2] for b in bodies[bodies.index(part["E2_PCB"]) :]
    )
    assert gap > 6.8
    files = [
        *out.glob("*.kicad_*"),
        *out.glob("*.step"),
        *out.glob("*.rpt"),
        *out.glob("Review/*"),
        root / "E1/E1.kicad_pcb",
        root / "E1/E1.kicad_sch",
        *Path("projects/vessel/sensors/ais/analysis").glob("e2_*.py"),
        *[
            Path("projects/vessel/sensors/ais/analysis") / i
            for i in [
                "ethernet.py",
                "ethernet_route.cpp",
                "harness_cad.py",
                "harness_shell.json",
            ]
        ],
    ]
    (out / "validation.json").write_text(
        json.dumps(
            dict(
                kicad=p.GetBuildVersion(),
                identical_segments=counts,
                via_count=len(vias),
                mounts_mm=positions,
                loop_gap_mm=gap,
                sha256={
                    str(f): hashlib.sha256(f.read_bytes()).hexdigest()
                    for f in files
                    if f.suffix != ".kicad_prl"
                },
            ),
            indent=2,
        )
    )


if __name__ == "__main__":
    inspect()

