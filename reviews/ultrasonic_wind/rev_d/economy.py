"""Generate Rev D top-only JLC quote inputs and equal-basis small-batch costs.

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
from wind_circuit import DEST, PROJECT, WORK, baseline, design

SOURCE = Path(__file__).with_name("catalog.csv")
PASSIVES = {
    "0R": 21189,
    "100R": 22775,
    "1k": 21190,
    "100k": 25803,
    "1M": 22935,
    "10k": 95204,
    "47R": 23182,
    "47k": 25819,
    "470R": 23179,
    "330R": 23138,
    "4u7": 19666,
    "10u": 15850,
    "1u": 15849,
    "100n": 14663,
    "10n": 57112,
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
                17477
                if land.startswith("R_0805")
                else 122538
                if spec.startswith("0.1") and val == "100k"
                else PASSIVES[val]
            )
            entry = catalog["C" + str(code)]
            if r[0] in "RC":
                assert entry["Package"] in land
        assert entry["JLC Economic"] == "yes" or base == baseline.DEST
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
    """Use shared W1C allowances, plus separate board-level feeder and inspection scenarios."""
    parts, timing, study = design()
    prior = baseline.design()[0]
    catalog = {key: q for q in read(SOURCE) for key in (q["Code"], q["MPN"])}
    # Rev C RN12 has no confirmed listing. Use a nearby value's price only.
    catalog["YC164-FR-0747KL"] = dict(
        catalog["C110021"],
        MPN="YC164-FR-0747KL",
        Code="unquoted RN12",
        Source="Price proxy only C110021",
        **{"JLC Economic": "unknown"},
    )

    def contacts(base):
        return {
            q["Contact"]: (q["Net"], float(q["X mm"]), float(q["Y mm"]))
            for q in read(base / "Pads.csv")
            if q["Contact"].startswith("J")
        }

    assert contacts(DEST) == contacts(baseline.DEST) and len(contacts(DEST)) == 12
    for k, q in prior.items():
        if k not in ("U6", "C31") and k not in baseline.ARRAYS:
            assert parts[k].nets == q.nets and parts[k].value == q.value
    for rn, (members, *_) in baseline.ARRAYS.items():
        for j, r in enumerate(members):
            assert (
                parts[r].nets == [prior[rn].nets[j], prior[rn].nets[7 - j]]
                and parts[r].value == prior[rn].value
            )
    cost = study["outputs"]["BlueDogAnalysisUltrasonicWindW1C::Cost"]
    lines = cost["lineUsd"]
    nonboard = lines[0] + sum(lines[-3:])
    pcb = lines[-4]
    contingency = cost["contingencyUsd"] / cost["subtotalUsd"]
    assert cost["partNumbers"][-4].startswith("60 mm")
    prices = []
    items = []
    for base, p in [(baseline.DEST, prior), (DEST, parts)]:
        bom, line, assigned, joints, fees = population(base, p, catalog)
        assert (len(assigned), joints, fees) == (
            (82, 326, 14) if base == baseline.DEST else (104, 333, 10)
        )
        items += line
        if base == DEST:
            manufacturing(cli, p, assigned, bom)
        unit = sum(q[6] for q in line)
        for n in (2, 5, 10, 20, 30):
            for method in (
                ["Hand", "Economic"] if base == baseline.DEST else ["Economic"]
            ):
                auto = method == "Economic"
                fixed = (8.18 + 1.53 + fees * 3.07) if auto else 0
                xray = (
                    (1.64 if n <= 10 else 0.82) if auto and base == baseline.DEST else 0
                )
                assembly = joints * 0.0016 if auto else 0
                total = unit + pcb + fixed / n + xray + assembly
                prices.append(
                    [
                        base.name,
                        method,
                        n,
                        len(assigned),
                        joints,
                        fees if auto else 0,
                        round(unit, 5),
                        pcb,
                        round(fixed, 2),
                        xray,
                        round(assembly, 5),
                        round(total * n, 4),
                        round(total, 4),
                        round((total + nonboard) * (1 + contingency), 4),
                    ]
                )
    write(
        "Cost-comparison.csv",
        [
            "Board",
            "Assembly",
            "Qty",
            "Placements",
            "SMT pads",
            "Paid feeders",
            "Parts USD each",
            "PCB allowance each",
            "Fixed USD lot",
            "X-ray each",
            "Placement each",
            "Lot USD boards",
            "Board USD each",
            "Complete head each incl contingency",
        ],
        prices,
    )
    write(
        "Cost-lines.csv",
        ["Board", "MPN", "Code", "Class", "Count", "Unit USD", "Line USD", "Basis"],
        items,
    )
    shutil.copyfile(SOURCE, DEST / "Catalog.csv")

    # Pure capacitive comparison, excluding the common selector and source impedances.
    def gain(ohm):
        return 1 / math.hypot(
            1, 2 * math.pi * timing["carrierHz"] * timing["nominalLoadF"] * 2 * ohm
        )

    arm = timing["driveResistanceOhm"]
    assert parts["R26"].value == parts["R27"].value == "330R"
    evidence = dict(
        date="2026-12-16",
        variant=PROJECT,
        sourceConfiguration=study["configurations"][-1],
        modelHash=study["modelHash"],
        runtimeRevision=study["runtimeRevision"],
        status="Screening only. No quote, vendor DFM or hardware measurements.",
        feesUsd=dict(
            setup=8.18,
            stencil=1.53,
            extended=3.07,
            joint=0.0016,
            assumedRevCXrayThrough10=1.64,
            assumedRevCXray11to30=0.82,
        ),
        nonBoardUsd=nonboard,
        pcbUsd=pcb,
        contingency=contingency,
        nominalLoadF=timing["nominalLoadF"],
        carrierHz=timing["carrierHz"],
        supplyHighV=5.25,
        lowToleranceFraction=0.01,
        perArmOhm=arm + 330,
        capacitiveReversalMilliamp=10500 / (2 * (arm + 330) * 0.99),
        relativeDriveDB=20 * math.log10(gain(arm + 330) / gain(arm)),
        sha256={
            str(
                path.relative_to(Path.cwd()) if path.is_absolute() else path
            ): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [
                *sorted(Path(__file__).parent.glob("*.py")),
                SOURCE,
                Path(baseline.__file__),
                baseline.DEST / "W1-BOM.csv",
                baseline.DEST / "Pads.csv",
                DEST / "Checks.json",
                *sorted(DEST.glob("*.csv")),
                DEST / "JLC-Gerbers.zip",
            ]
        },
    )
    (DEST / "Estimate.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(
        "Rev D, 5 units", next(row for row in prices if row[0] == "W1D" and row[2] == 5)
    )


if __name__ == "__main__":
    main(sys.argv[1])
