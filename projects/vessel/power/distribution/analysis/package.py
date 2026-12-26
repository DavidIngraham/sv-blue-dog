"""Package and reopen the editable review projects. Requires current CLI exports and KiCad 10."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import subprocess
import re
from circuit import OUT, TMP, ROOT
from check import read

CLI = Path("C:/Program Files/KiCad/10.0/bin/kicad-cli.exe")


def package(mode, source, prefix):
    """Bundle the selected population and recheck a clean extraction with the project library."""
    name = OUT / f"PD1-{mode}.zip"
    rel = OUT.relative_to(ROOT)
    with ZipFile(name, "w", ZIP_DEFLATED) as z:
        for f in sorted(source.iterdir()):
            if f.stem in ("PowerDistribution", "ServoPower"):
                continue
            if f.suffix in (
                ".kicad_pcb",
                ".kicad_sch",
                ".kicad_pro",
                ".kicad_sym",
                ".pdf",
                ".csv",
                ".png",
            ) or f.name.endswith("lib-table"):
                z.write(f, rel / f.name)
        for f in ["erc.rpt", "drc.rpt"]:
            z.write(TMP / (prefix + f), rel / f)
        z.write(
            ROOT / "libraries/kicad/BlueDog.pretty/BlueDog_18mm.kicad_mod",
            "libraries/kicad/BlueDog.pretty/BlueDog_18mm.kicad_mod",
        )
        z.write(
            ROOT / "libraries/kicad/BlueDog.pretty/REC15E-2412SZ.kicad_mod",
            "libraries/kicad/BlueDog.pretty/REC15E-2412SZ.kicad_mod",
        )
        for view in ("PowerDistribution", "ServoPower"):
            for ext in ("svg", "dot", "png"):
                z.write(OUT / f"{view}.{ext}", rel / f"{view}.{ext}")
        z.write(OUT / "supplier-inquiry.md", rel / "supplier-inquiry.md")
        msg = (OUT / "README.md").read_text(encoding="utf-8")
        msg = re.sub(r"\[([^\]]+)\]\((?:\.\./[^)]+|PD1-[^)]+\.zip)\)", r"\1", msg)
        z.writestr(
            (rel / "README.md").as_posix(),
            f"**This archive is populated for {mode} solar.**\n\n" + msg,
        )
    dest = TMP / "unpacked" / mode
    with ZipFile(name) as z:
        assert not z.testzip()
        assert len([f for f in z.namelist() if f.endswith("kicad_sch")]) == 7
        z.extractall(dest)
    project = dest / rel
    sch = project / "PD1.kicad_sch"
    output = TMP / ("unpacked-" + mode)
    subprocess.run(
        [
            CLI,
            "sch",
            "erc",
            "--exit-code-violations",
            "-o",
            output.with_suffix(".erc"),
            sch,
        ],
        check=True,
    )
    subprocess.run(
        [
            CLI,
            "pcb",
            "drc",
            "--refill-zones",
            "--schematic-parity",
            "--exit-code-violations",
            "-o",
            output.with_suffix(".drc"),
            project / "PD1.kicad_pcb",
        ],
        check=True,
    )
    subprocess.run(
        [
            CLI,
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadxml",
            "-o",
            output.with_suffix(".xml"),
            sch,
        ],
        check=True,
    )
    assert read(output.name) == read("PD1" if not prefix else mode)
    print(mode, "reopened and matched")


def package_servo():
    """Bundle S1 with its local libraries, reopen it and verify the exported pins."""
    rel = Path("projects/vessel/actuation/servo/cad/S1")
    source = ROOT / rel
    name = source / "S1-RevD3.zip"
    with ZipFile(name, "w", ZIP_DEFLATED) as z:
        for f in source.rglob("*"):
            if f.is_file() and (
                f.suffix
                in {
                    ".kicad_pro",
                    ".kicad_dru",
                    ".kicad_sch",
                    ".kicad_pcb",
                    ".kicad_sym",
                    ".kicad_mod",
                    ".csv",
                    ".pdf",
                    ".json",
                    ".rpt",
                    ".png",
                }
                or f.name.endswith("lib-table")
            ):
                z.write(f, f.relative_to(ROOT))
        for path in sorted((ROOT / "projects/vessel/actuation/servo/firmware").iterdir()):
            if path.suffix in {".c", ".h", ".sh", ".md"}:
                if path.suffix == ".md":
                    z.writestr(
                        path.relative_to(ROOT).as_posix(),
                        re.sub(
                            r"\[([^\]]+)\]\(\.\./[^)]+\)",
                            r"\1",
                            path.read_text(encoding="utf8"),
                        ),
                    )
                else:
                    z.write(path, path.relative_to(ROOT))
        msg = (source / "README.md").read_text(encoding="utf8")
        z.writestr(
            (rel / "README.md").as_posix(),
            re.sub(r"\[([^\]]+)\]\(\.\./[^)]+\)", r"\1", msg),
        )
    dest = TMP / "unpacked/S1"
    with ZipFile(name) as z:
        assert not z.testzip()
        z.extractall(dest)
    project = dest / rel
    for kind, action, suffix in (("sch", "erc", "sch"), ("pcb", "drc", "pcb")):
        subprocess.run(
            [
                CLI,
                kind,
                action,
                str(project / f"S1_Servo.kicad_{suffix}"),
                "--exit-code-violations",
                *(["--schematic-parity", "--refill-zones"] if kind == "pcb" else []),
                "-o",
                str(TMP / f"unpacked-S1.{action}"),
            ],
            check=True,
        )
    subprocess.run(
        [
            CLI,
            "sch",
            "export",
            "netlist",
            "--format",
            "kicadxml",
            "-o",
            str(TMP / "unpacked-S1.xml"),
            str(project / "S1_Servo.kicad_sch"),
        ],
        check=True,
    )
    assert read("S1") == read("unpacked-S1")
    print("S1 reopened and matched")


if __name__ == "__main__":
    package_servo()
    package("8S4P", OUT, "")
    package("12S8P", TMP / "12S8P/projects/vessel/power/distribution/cad", "alt-")
