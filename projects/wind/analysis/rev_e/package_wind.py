"""Bundle the W1 editable KiCad project, then check an extracted copy.

Run from repository root after wind_check and wind_guide. The sole argument is
the KiCad 10 CLI path. Refuse changed design files, missing libraries, broken
relative README links and ERC or DRC violations. No vendor files are sent.
"""

from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import re
import subprocess
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from wind_circuit import DEST, WORK, PROJECT


def package(cli):
    """Test the exact archived files without relying on the source directory."""
    audit = json.loads((DEST / "Checks.json").read_text())
    report = json.loads((DEST / "Estimate.json").read_text())
    for path, expected in report["sha256"].items():
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, path
    with ZipFile(DEST / "JLC-Gerbers.zip") as gerbers:
        assert gerbers.testzip() is None and len(gerbers.namelist()) == 11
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
            "JLC-Gerbers.zip",
            "JLC-BOM.csv",
            "JLC-CPL.csv",
            "Pin-one.csv",
            "Before-layout.csv",
            "After-layout.csv",
            "Geometry.csv",
            "Routing.csv",
            "W1-Acoustics.png",
            "W1E-Head.sc",
            "W1E-29.step",
            "W1E-33.step",
            "W1E-Fit.json",
            "W1E-Section.pdf",
            "W1E-Section.png",
            "Mechanical.md",
            "Masthead.md",
            "W1E-Masthead.sc",
            "W1E-Mast-29.step",
            "W1E-Mast-24.step",
            "W1E-Mast-Fit.json",
            "W1E-Mast-Section.pdf",
            "W1E-Mast-Section.png",
            "W1E-Mast-Gaps.csv",
            "W1E-5mm-gauge.sc",
            "W1E-5mm-gauge.step",
            "Cost-lines.csv",
            "Estimate.json",
            "Catalog.csv",
            "W1-Frame.csv",
            "W1-Front.png",
            "W1-Schematic.pdf",
            "Checks.json",
        ]
    ]
    files += sorted((DEST / "Wind.pretty").glob("*.kicad_mod"))
    target = DEST / "W1-Wind-RevE.zip"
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
