"""Generate Rev E top-only JLC quote inputs and equal-basis small-batch costs.

Run after the native KiCad audits. Use the absolute KiCad origin for every
export. Reject missing placements, changed source files, unexpected pad counts
or inconsistent wire locations. No network requests or supplier submission.
"""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import csv
import hashlib
import json
import math
import shutil
import subprocess
import sys
from wind_circuit import DEST, PROJECT, WORK, design
from screen import costs

SOURCE = Path(__file__).with_name("catalog.csv")
PASSIVES = {
    "0R": 17168,
    "100R": 25076,
    "1k": 11702,
    "100k": 25741,
    "1M": 22935,
    "10k": 95204,
    "47R": 23182,
    "47k": 25792,
    "470R": 25117,
    "330R": 25104,
    "4u7": 19666,
    "10u": 96446,
    "1u": 52923,
    "100n": 1525,
    "10n": 15195,
    "1n": 106246,
    "22p": 1653,
    "BAS70-04": 7502687,
}


def read(p):
    """Read a checked-in table with its header preserved."""
    with p.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(name, header, rows):
    """Write a supplier or review table alongside the CAD project."""
    with (DEST / name).open("w", newline="", encoding="utf-8") as stream:
        w = csv.writer(stream)
        w.writerow(header)
        w.writerows(rows)


def population(base, parts, catalog):
    """Match each BOM row by complete device or passive specification."""
    bom = []
    line = []
    assigned = set()
    for row in read(base / "W1-BOM.csv"):
        refs = row["Refs"].split()
        r = refs[0]
        if r.startswith("J"):
            continue
        assert len(refs) == int(row["Qty"]) and not assigned.intersection(refs)
        assigned.update(refs)
        val, land, spec = [row[k] for k in ("Value or MPN", "Land", "Selection")]
        assert all(parts[k].value == val and parts[k].footprint == land for k in refs)
        if r.startswith("RN") or r.startswith("U"):
            mpn = spec.split()[0] if r.startswith("RN") else val
            entry = catalog[mpn]
        else:
            code = (
                21189
                if val == "0R" and land.startswith("R_0603")
                else 122538
                if spec.startswith("0.1") and val == "100k"
                else PASSIVES[val]
            )
            entry = catalog["C" + str(code)]
            if r[0] in "RC":
                assert entry["Package"] in land
        assert entry["JLC Economic"] == "yes"
        amount = len(refs) * float(entry["USD"])
        bom.append([entry["MPN"], ",".join(refs), land, entry["Code"]])
        line.append(
            [
                base.name,
                entry["MPN"],
                entry["Code"],
                entry["Class"],
                len(refs),
                entry["USD"],
                round(amount, 5),
                entry["Source"],
            ]
        )
    assert assigned == {k for k in parts if not k.startswith(("J", "TP"))}
    joints = sum(len(parts[r].nets) for r in assigned)
    fees = len({q[2] for q in line if q[3] == "Extended"})
    return bom, line, assigned, joints, fees


def manufacturing(cli, parts, assigned, bom):
    """Cross-check the top-only CPL against the placement audit and zip bare-board layers."""
    pcb = str(DEST / (PROJECT + ".kicad_pcb"))
    pos = WORK / "pos.csv"
    subprocess.run(
        [
            cli,
            "pcb",
            "export",
            "pos",
            "--format",
            "csv",
            "--units",
            "mm",
            "--smd-only",
            "--exclude-dnp",
            "-o",
            str(pos),
            pcb,
        ],
        check=True,
    )
    placements = {q["Ref"]: q for q in read(DEST / "Placement.csv")}
    cpl = []
    for row in read(pos):
        r = row["Ref"]
        assert row["Side"] == "top" and r in assigned
        p = placements[r]
        x, y, a = [float(row[k]) for k in ("PosX", "PosY", "Rot")]
        assert (
            math.dist(
                (x - 100, -y - 75), (float(p["X mm right"]), float(p["Y mm down"]))
            )
            < 1e-5
        )
        assert (a - float(p["KiCad deg"])) % 360 == 0 and row["Package"] == parts[
            r
        ].footprint
        cpl.append([r, f"{x:.5f}", f"{y:.5f}", "Top", a % 360])
    assert Counter(r[0] for r in cpl) == Counter(assigned)
    write("JLC-BOM.csv", ["Comment", "Designator", "Footprint", "LCSC Part #"], bom)
    write("JLC-CPL.csv", ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"], cpl)
    centers = json.loads((WORK / "centers.json").read_text())
    orientation = []
    for r, x, y, _, a in cpl:
        if not r.startswith(("U", "D")):
            continue
        px, py = centers[r + ".1"]
        orientation.append(
            [
                r,
                parts[r].value,
                a,
                round(px + 100 - float(x), 4),
                round(-py - 75 - float(y), 4),
                parts[r].nets[0],
            ]
        )
    assert len(orientation) == 20
    write(
        "Pin-one.csv",
        [
            "Designator",
            "MPN",
            "KiCad CCW degrees",
            "Pin 1 dx right mm",
            "Pin 1 dy up mm",
            "Pin 1 net",
        ],
        orientation,
    )
    with TemporaryDirectory(dir=WORK) as temp:
        layers = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,Edge.Cuts"
        subprocess.run(
            [
                cli,
                "pcb",
                "export",
                "gerbers",
                "-l",
                layers,
                "--no-x2",
                "--no-netlist",
                "-o",
                temp,
                pcb,
            ],
            check=True,
        )
        subprocess.run([cli, "pcb", "export", "drill", "-o", temp, pcb], check=True)
        files = [p for p in Path(temp).iterdir() if p.suffix != ".gbrjob"]
        assert len(files) == 11 and all(p.stat().st_size > 100 for p in files), files
        drill = next(p for p in files if p.suffix == ".drl")
        holes = [s for s in drill.read_text().splitlines() if s.startswith("X")]
        assert len(holes) == json.loads((DEST / "Checks.json").read_text())["vias"] + 12
        with ZipFile(DEST / "JLC-Gerbers.zip", "w", ZIP_DEFLATED) as archive:
            for p in files:
                archive.write(p, p.name)


def main(cli):
    """Check the JLC data and estimate the full landed head cost by lot."""
    parts, t, study = design()
    catalog = {key: q for q in read(SOURCE) for key in (q["Code"], q["MPN"])}
    bom, line, assigned, joints, fees = population(DEST, parts, catalog)
    assert (len(assigned), joints, fees) == (104, 333, 10)
    assert {q[2] for q in line} == {q["Code"] for q in read(SOURCE)}
    manufacturing(cli, parts, assigned, bom)
    shutil.copyfile(SOURCE, DEST / "Catalog.csv")
    write(
        "Cost-lines.csv",
        ["Revision", "MPN", "Code", "Class", "Count", "Unit USD", "Line USD", "Source"],
        line,
    )
    unit = sum(q[6] for q in line)
    fixed = 8.18 + 1.53 + fees * 3.07
    pcb = study["outputs"]["BlueDogAnalysisUltrasonicWindW1C::Cost"]["lineUsd"][-4]
    variable = unit + joints * 0.0016
    rows = costs(t, {n: variable + pcb + fixed / n for n in (5, 10)}, "After-layout")
    report = dict(
        modelHash=study["modelHash"],
        runtime=study["runtimeRevision"],
        parts=unit,
        paidCodes=fees,
        setupAndFeeders=fixed,
        assembly=joints * 0.0016,
        bareBoardAllowance=pcb,
        ceilingFiveBare=rows[0][-1] - variable - fixed / 5,
        notes="Planning only. Verify quantities, stock, orientation, duty and freight at quote.",
    )
    report["sha256"] = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [
            SOURCE,
            Path(__file__),
            DEST / "Checks.json",
            *DEST.glob("*.csv"),
            DEST / "JLC-Gerbers.zip",
        ]
    }
    (DEST / "Estimate.json").write_text(json.dumps(report, indent=2) + "\n")
    print({k: v for k, v in report.items() if k != "sha256"})


if __name__ == "__main__":
    main(sys.argv[1])
