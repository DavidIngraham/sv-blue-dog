"""Bundle the W1 editable KiCad project, then check an extracted copy.

Run from repository root after wind_check and wind_guide. The sole argument is
the KiCad 10 CLI path. Refuse changed design files, missing libraries, broken
relative README links and ERC or DRC violations. No vendor files are sent.
"""

import csv
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from wind_circuit import DEST, WORK, PROJECT


def check_fit(audit):
    """Compare the saved SolidCraft envelope and measured gap sweeps with the audited board."""
    report = json.loads((DEST / "W1-Fit.json").read_text())
    assert report["modelHash"] == audit["modelHash"]
    for n, digest in report["sha256"].items():
        assert hashlib.sha256((DEST / n).read_bytes()).hexdigest() == digest
    with ZipFile(DEST / "W1-Head.sc") as archive:
        assert archive.testzip() is None
        doc = json.loads(archive.read("document.json"))
    t = json.loads((WORK / "study.json").read_text())["outputs"][
        "BlueDogAnalysisUltrasonicWindW1C::Timing"
    ]
    expected = dict(
        pcbOD=t["pcbDiameterM"],
        headOD=t["headDiameterM"],
        postOD=2 * t["postRadiusM"],
        faceOD=t["transducerDiameterM"],
        mirrorOD=t["reflectorDiameterM"],
        pitchRadius=t["separationM"] / math.sqrt(2),
        gap=t["gapM"],
    )
    params = {q["name"]: q["expr"] for q in doc["params"]}
    for key, val in expected.items():
        assert math.isclose(float(params[key].removesuffix(" mm")), 1000 * val)
    cuts = {
        q["name"]: q
        for q in doc["features"]
        if q.get("participants") == ["Rev C PCB"] and not q["suppressed"]
    }
    with (DEST / "Pads.csv").open() as stream:
        pads = [row for row in csv.DictReader(stream) if row["Contact"].startswith("J")]
    assert len(cuts) == len(pads) == 12
    for row in pads:
        feature = cuts[row["Contact"] + " " + row["Net"]]
        x, y, z = feature["base"]
        assert feature["operation"] == "cut" and z == "boardZ - 1"
        assert (
            math.dist((x, y), (float(row["X mm"]) - 30, 30 - float(row["Y mm"]))) < 1e-6
        )
        assert math.hypot(abs(x) + 0.75, abs(y) + 0.75) < 29
    for key in ("gapM", "movedGapM"):
        gap = 1000 * t[key]
        bodies = {q[0]: q for q in report["boundsByGapMm"][f"{gap:g}"]}
        assert len(bodies) == 15 and all(q[1] and q[-1] > 0 for q in bodies.values())
        for ch in "ACBD":
            face = bodies[ch + " transducer"]
            assert math.isclose(face[4] - bodies["Reflector"][7], gap)
            assert bodies["Rev C PCB"][4] - face[7] >= 6
        assert math.isclose(
            bodies["Rev C PCB"][-1], math.pi * (30**2 - 12 * 0.4**2) * 1.6, abs_tol=1e-5
        )
    assert (DEST / "W1-Head.step").read_bytes().count(b"MANIFOLD_SOLID_BREP(") == 15


def package(cli):
    """Test the exact archived files without relying on the source directory."""
    audit = json.loads((DEST / "Checks.json").read_text())
    check_fit(audit)
    files = [DEST / n for n in audit["sha256"] if n != "W1.xml"]
    for path in files:
        assert (
            hashlib.sha256(path.read_bytes()).hexdigest() == audit["sha256"][path.name]
        )
    files += [
        DEST / n
        for n in [
            "fp-lib-table",
            "sym-lib-table",
            "README.md",
            "W1-Bench.pdf",
            "W1-Geometry.pdf",
            "W1-Head.sc",
            "W1-Head.step",
            "W1-Fit.json",
            "W1-Plan.csv",
            "W1-Frame.csv",
            "W1-Front.png",
            "W1-Schematic.pdf",
            "Checks.json",
        ]
    ]
    files += sorted((DEST / "Wind.pretty").glob("*.kicad_mod"))
    target = DEST / "W1-Wind-RevC.zip"
    with TemporaryDirectory(dir=WORK) as folder:
        temp = Path(folder)
        archive = temp / target.name
        with ZipFile(archive, "w", compression=ZIP_DEFLATED) as z:
            for p in files:
                z.write(p, Path(PROJECT) / p.relative_to(DEST))
        with ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(temp)
        root = temp / PROJECT
        for link in re.findall(
            r"\]\(([^)]+)\)", (root / "README.md").read_text(encoding="utf-8")
        ):
            if "://" not in link:
                assert (root / link).is_file(), link
        for domain, test, ext, opts in [
            ("sch", "erc", "sch", []),
            ("pcb", "drc", "pcb", ["--schematic-parity", "--refill-zones"]),
        ]:
            subprocess.run(
                [
                    cli,
                    domain,
                    test,
                    *opts,
                    "--exit-code-violations",
                    "-o",
                    str(WORK / ("archive-" + test + ".rpt")),
                    str(root / (PROJECT + ".kicad_" + ext)),
                ],
                check=True,
            )
        archive.replace(target)
    print(target, len(files), "files", hashlib.sha256(target.read_bytes()).hexdigest())


if __name__ == "__main__":
    package(sys.argv[1])
