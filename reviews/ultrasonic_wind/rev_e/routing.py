"""Record trace and via burden by net for receiver layout review."""

from collections import Counter
import csv
import math
import pcbnew as pcb
from wind_circuit import DEST, PROJECT


def report():
    """Read the routed KiCad board, counting summed copper length rather than flight distance."""
    board = pcb.LoadBoard(str(DEST / (PROJECT + ".kicad_pcb")))
    lengths = Counter()
    vias = Counter()
    for item in board.GetTracks():
        key = item.GetNetname().lstrip("/")
        if isinstance(item, pcb.PCB_VIA):
            vias[key] += 1
        else:
            lengths[key] += pcb.ToMM(item.GetLength())
    with (DEST / "Routing.csv").open("w", newline="") as stream:
        table = csv.writer(stream)
        table.writerow(["Net", "Sum of trace lengths mm", "Vias"])
        for n in sorted(lengths.keys() | vias.keys()):
            table.writerow([n, round(lengths[n], 3), vias[n]])
    print(round(math.fsum(lengths.values()), 1), sum(vias.values()))


if __name__ == "__main__":
    report()
