"""Build a 12S8P copy of Rev D in the review directory with KiCad 10 Python."""

import csv
import shutil
import pcbnew
import schematic
from circuit import OUT, ROOT, TMP, parts


def main():
    """Reuse master copper and change only population, placement list and sheet legend."""
    dest = TMP / "12S8P/projects/vessel/power/distribution/cad"
    dest.mkdir(exist_ok=True, parents=True)
    logos = TMP / "12S8P/libraries/kicad/BlueDog.pretty"
    logos.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "libraries/kicad/BlueDog.pretty/BlueDog_18mm.kicad_mod", logos)
    shutil.copy(ROOT / "libraries/kicad/BlueDog.pretty/REC15E-2412SZ.kicad_mod", logos)
    with (OUT / "Population.csv").open() as f:
        omit = {r["Ref"] for r in csv.DictReader(f) if r["12S8P"] == "omit"}
    for ref, p in parts.items():
        p["dnp"] = ref in omit
    schematic.OUT = dest
    schematic.main()
    shutil.copy(OUT / "Population.csv", dest)
    root = dest / "PD1.kicad_sch"
    root.write_text(root.read_text().replace("4S8P PACK", "12S8P PV   /   4S8P PACK"))
    board = pcbnew.LoadBoard(str(OUT / "PD1.kicad_pcb"))
    for fp in board.GetFootprints():
        if fp.GetReference() in parts:
            fp.SetDNP(fp.GetReference() in omit)
    pcbnew.SaveBoard(str(dest / "PD1.kicad_pcb"), board)
    with (
        (OUT / "Placement.csv").open() as f,
        (dest / "Placement.csv").open("w", newline="") as g,
    ):
        writer = csv.writer(g)
        for row in csv.reader(f):
            row[-1] = (
                "12S8P" if row[0] == "Ref" else ("omit" if row[0] in omit else "fit")
            )
            writer.writerow(row)


if __name__ == "__main__":
    main()
