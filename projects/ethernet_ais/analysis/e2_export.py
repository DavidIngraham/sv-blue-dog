"""Export E2 manufacturing review files with KiCad 10 and check E1 connectivity."""

from pathlib import Path
import subprocess, xml.etree.ElementTree as ET
import csv, json

d = Path("projects/ethernet_ais/cad/E2")
fab = d / "Review"
work = Path("build/analysis/ais/ethernet/E2")
cli = Path("C:/Program Files/KiCad/10.0/bin/kicad-cli.exe")


def export():
    """Regenerate fabrication previews, reports and the installation-coordinate STEP."""
    for folder in (work, fab):
        folder.mkdir(exist_ok=True, parents=True)
    board = d / "E2.kicad_pcb"
    sch = d / "E2.kicad_sch"

    def run(cmd, source, dest):
        subprocess.run(
            [cli, *cmd.split(), "-o", dest, source],
            check=True,
            stdout=subprocess.DEVNULL,
        )

    run("sch erc --severity-all --exit-code-violations", sch, d / "erc.rpt")
    run(
        "pcb drc --severity-all --all-track-errors --schematic-parity --refill-zones --exit-code-violations",
        board,
        d / "drc.rpt",
    )
    run("sch export pdf", sch, d / "schematic.pdf")
    run("pcb export step --force --no-dnp --user-origin 0x-2.5mm", board, d / "E2.step")
    run(
        "pcb export gerbers --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts",
        board,
        str(fab) + "/",
    )
    run("pcb export drill --format excellon --excellon-units mm", board, str(fab) + "/")
    run(
        "pcb export pos --format csv --units mm --exclude-dnp --exclude-fp-th",
        board,
        work / "raw.csv",
    )
    with (
        (work / "raw.csv").open() as source,
        (fab / "placement.csv").open("w", newline="") as target,
    ):
        wr = csv.writer(target)
        for row in csv.reader(source):
            if not row[0].startswith(("FID", "TP", "SH")):
                wr.writerow(row)
    with (
        (d / "source-register.csv").open() as source,
        (fab / "assembly.csv").open("w", newline="") as target,
    ):
        wr = csv.writer(target)
        wr.writerow(["Ref", "Candidate", "Land", "Process", "Release"])
        placed = set()
        for part in csv.DictReader(source):
            r = part["Ref"]
            process = (
                "Board feature"
                if r.startswith(("TP", "H"))
                else "DNP"
                if part["Populate"] == "DNP"
                else "Manual shield"
                if r == "SH1"
                else "Through hole"
                if r.startswith("J") or r == "U3"
                else "Reflow"
            )
            if process == "Reflow":
                placed.add(r)
            wr.writerow(
                [r, part["Candidate"], part["Land"], process, part["Disposition"]]
            )
    with (fab / "placement.csv").open() as stream:
        assert placed == {row["Ref"] for row in csv.DictReader(stream)}
    paste = (fab / "E2-F_Paste.gtp").read_text()
    assert not any(f"%TO.C,{r}*%" in paste for r in ("R2", "C4", "SH1"))
    drills = (fab / "E2.drl").read_text()
    assert "T6C3.200" in drills and drills.split("\nT6\n")[1].splitlines()[:5] == [
        "X74.8Y-71.0",
        "X74.8Y-121.5",
        "X122.0Y-89.0",
        "X122.0Y-121.5",
        "M30",
    ]
    groups = []
    for rev in ("E1", "E2"):
        path = work / (rev + ".xml")
        run(
            "sch export netlist --format kicadxml",
            d.parent / rev / (rev + ".kicad_sch"),
            path,
        )
        tree = ET.parse(path)
        groups.append(
            {
                n.get("name"): sorted(
                    (a.get("ref"), a.get("pin")) for a in n.findall("node")
                )
                for n in tree.findall("./nets/net")
            }
        )
    assert groups[0] == groups[1]
    run(
        "pcb render --width 1050 --height 1250 --side top --zoom 0.86 --quality high",
        board,
        d / "board.png",
    )
    print(len(groups[0]), "matching nets")
    (d / "connectivity.json").write_text(json.dumps(groups[1], indent=1))


if __name__ == "__main__":
    export()

