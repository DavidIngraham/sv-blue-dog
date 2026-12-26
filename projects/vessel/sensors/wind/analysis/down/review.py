"""Screen package bounds and same-side trace proximity. No field solver or hardware data."""

import csv
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import subprocess

from shapely import LineString, union_all
from wind_circuit import DEST, PROJECT, WORK, base
from layout import mechanical
import numpy as np


def housing(cli):
    """Compare populated STL coordinates in mm with both Rev E masthead settings."""
    mechanical.PCB = DEST / (PROJECT + ".kicad_pcb")
    mechanical.WORK = WORK
    points = mechanical.vertices(cli)
    high = points[points[:, 2] > 1.61]
    radius = float(np.linalg.norm(high[:, :2], axis=1).max())
    height = float(high[:, 2].max())
    master = base.DEST / "W1E-Mast-Fit.json"
    fit = json.loads(master.read_text())
    assert 3 < height < 5.1 and radius < 20.3
    for row in fit["cases"].values():
        dims = row["inputs"]
        assert dims["headOD"] == 43 and dims["pcbOD"] == 40
        gap = dims["lidZ"] - dims["pcbZ"] - height
        assert gap > 0
    return dict(
        componentRadiusMm=radius,
        heightFromBoardBottomMm=height,
        lidGapMm=gap,
        mastheadRecord=hashlib.sha256(master.read_bytes()).hexdigest(),
    )


def proximity(rev):
    """Measure unique RX centerline within 0.5 mm of selected TX centerlines per layer."""
    tracks = json.loads((WORK / f"tracks{rev}.json").read_text())
    tx = "PWMA PWMB DRIVE_A DRIVE_B OUTP OUTM TXP TXM".split()
    rx = "MUX_A MUX_B MUX_A2 MUX_B2 CA CB CA2 CB2 PLUS MINUS PLUS2 MINUS2 G1 G12 REF".split()
    rows = []
    for side in sorted({layer for _, layer, *_ in tracks}):

        def lines(names):
            return union_all(
                [
                    LineString([a, b])
                    for n, layer, a, b in tracks
                    if layer == side and n in names and a != b
                ]
            )

        source = lines(tx)
        if source.is_empty:
            continue
        region = source.buffer(0.5)
        for name in rx:
            victim = lines([name])
            if not victim.is_empty:
                rows.append(
                    [
                        rev,
                        side,
                        name,
                        round(source.distance(victim), 4),
                        round(victim.intersection(region).length, 4),
                    ]
                )
    assert rows
    print(rev, sum(r[-1] for r in rows))
    return rows


def package(cli):
    """Check the extracted project including local libraries and native parity."""
    estimate = json.loads((DEST / "Estimate.json").read_text())
    for filename, digest in estimate["sha256"].items():
        assert hashlib.sha256(Path(filename).read_bytes()).hexdigest() == digest, (
            filename
        )
    pcb = DEST / (PROJECT + ".kicad_pcb")
    layout = json.loads(pcb.with_name("JLC-layout.json").read_text())
    if (
        layout["issues"]
        or layout["sha256"] != hashlib.sha256(pcb.read_bytes()).hexdigest()
    ):
        raise ValueError("Refresh tools/jlc_layout.py checks before packaging")
    for ext in (".kicad_pro", ".kicad_dru"):
        if (
            hashlib.sha256(pcb.with_suffix(ext).read_bytes()).hexdigest()
            != layout["ruleHashes"][ext]
        ):
            raise ValueError("JLC layout rules changed")
    target = DEST / "W1-Wind-RevF.zip"
    with TemporaryDirectory(dir=WORK) as tmp:
        path = Path(tmp) / target.name
        with ZipFile(path, "w", ZIP_DEFLATED) as z:
            for file in sorted(DEST.rglob("*")):
                if file.is_file() and (
                    file.suffix
                    in {
                        ".kicad_sch",
                        ".kicad_pcb",
                        ".kicad_pro",
                        ".kicad_dru",
                        ".kicad_mod",
                        ".kicad_sym",
                        ".md",
                        ".csv",
                        ".json",
                        ".pdf",
                        ".png",
                        ".rpt",
                    }
                    or file.name in {"fp-lib-table", "sym-lib-table", "JLC-Gerbers.zip"}
                ):
                    member = Path(PROJECT) / file.relative_to(DEST)
                    if file.name == "fp-lib-table":
                        logo = DEST.parents[5] / "libraries/kicad/BlueDog.pretty/BlueDog_18mm.kicad_mod"
                        z.write(logo, Path(PROJECT) / logo.parent.name / logo.name)
                        swd = logo.with_name("SWD_Pogo_6.kicad_mod")
                        z.write(swd, Path(PROJECT) / swd.parent.name / swd.name)
                        z.writestr(
                            member.as_posix(),
                            file.read_text().replace(
                                "../../../../../../libraries/kicad/BlueDog.pretty", "BlueDog.pretty"
                            ),
                        )
                    else:
                        z.write(file, member)
        with ZipFile(path) as z:
            assert z.testzip() is None
            z.extractall(tmp)
        root = Path(tmp) / PROJECT
        audit = json.loads((root / "Fabrication.json").read_text())
        for name, digest in audit["sha256"].items():
            assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, (
                name
            )
        with ZipFile(root / "JLC-Gerbers.zip") as z:
            assert z.testzip() is None and len(z.namelist()) == 11
        for domain, test, opts in [
            ("sch", "erc", []),
            ("pcb", "drc", ["--refill-zones", "--schematic-parity"]),
        ]:
            subprocess.run(
                [
                    cli,
                    domain,
                    test,
                    *opts,
                    "--exit-code-violations",
                    "-o",
                    str(WORK / f"archive-{test}.rpt"),
                    str(root / (PROJECT + ".kicad_" + domain)),
                ],
                check=True,
            )
        path.replace(target)


if __name__ == "__main__":
    cli = sys.argv[1]
    if "--package" in sys.argv:
        package(cli)
    else:
        result = housing(cli)
        print(result)
        (DEST / "Envelope.json").write_text(json.dumps(result, indent=2) + "\n")
        with (DEST / "Proximity.csv").open("w", newline="") as stream:
            csv.writer(stream).writerows(
                [
                    [
                        "Revision",
                        "Layer",
                        "RX",
                        "Nearest TX centerline mm",
                        "RX length within 0.5 mm",
                    ],
                    *proximity("E"),
                    *proximity("F"),
                ]
            )
