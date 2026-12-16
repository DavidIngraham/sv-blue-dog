"""Audit the released N1 archives and build a local hand-reflow kit.

Run from the repository root after KiCad 10 exports a fresh schematic XML
netlist, ERC and parity DRC reports into build/analysis/n1. No CAD is changed.
"""

import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from markdown_it import MarkdownIt

from .node_release import D, EXPECTED

OUT = Path("build/analysis/n1")


def require(condition, reason):
    """Stop on missing evidence even under optimized Python."""
    if not condition:
        raise ValueError(reason)


def check_cad():
    """Check retained file identity and the independent KiCad connectivity export."""
    manifest = json.loads((D / "manifest.json").read_text())
    for path, digest in manifest.items():
        require(hashlib.sha256((D / path).read_bytes()).hexdigest() == digest, path)
    nets = ET.parse(OUT / "N1.xml").findall("nets/net")
    groups = [
        sorted(f"{p.attrib['ref']}.{p.attrib['pin']}" for p in net.findall("node"))
        for net in nets
    ]
    expected = sorted(sorted(line.split()) for line in EXPECTED.splitlines())
    require(sorted(g for g in groups if len(g) > 1) == expected, "Pin contract")
    require(sum(len(g) == 1 for g in groups) == 33, "Open pins")
    require("Errors 0  Warnings 0" in (OUT / "erc.rpt").read_text(), "ERC")
    drc = (OUT / "drc.rpt").read_text()
    for label in ("DRC violations", "unconnected pads", "Footprint errors"):
        require(f"Found 0 {label}" in drc, label)
    with ZipFile(D / "N1-bare.zip") as board:
        layers = {Path(p).suffix for p in board.namelist()}
        require(
            len(board.namelist()) == 10
            and layers == set(".gtl .gbl .g1 .g2 .gts .gbs .gto .gbo .drl .gm1".split())
            and board.testzip() is None,
            "Bare board layer inventory",
        )


def check_paste(paste, refs):
    """Count flashed apertures in the KiCad 10 top paste Gerber by component."""
    blocks = re.findall(r"%TO\.C,([A-Z]+\d+)\*%(.*?)%TD\*%", paste, re.S)
    counts = {ref: body.count("D03*") for ref, body in blocks}
    require(
        len(blocks) == len(counts) == 31 and set(counts) == refs, "Paste references"
    )
    require(counts.get("U1") == 57 and counts.get("U2") == 10, "QFN windows")
    require(
        min(counts.values()) >= 2 and sum(counts.values()) == paste.count("D03*"),
        "Unassigned paste",
    )


def guide(placements, parts):
    """Locate pad 1 from the released copper, in mm from top left."""
    with ZipFile(D / "N1-bare.zip") as board:
        copper = board.read(
            next(p for p in board.namelist() if p.endswith(".gtl"))
        ).decode()
    require("%FSLAX46Y46*%" in copper and "%MOMM*%" in copper, "Copper coordinates")
    hits = re.findall(
        r"%TO\.P,(U[12]|D1|Y1|T1|J2|TP[1-6]),1,[^\n]+\n(?:%TO\.N,[^\n]+\n)?X(\d+)Y-(\d+)D03\*",
        copper,
    )
    pins = {ref: [int(x) / 1e6 - 100, int(y) / 1e6 - 80] for ref, x, y in hits}
    require(len(hits) == len(pins) == 12, "Oriented and test pads")
    orders = {ref: r["Trial MPN"] for r in parts for ref in r["References"].split()}
    rows = [dict(p, mpn=orders[p["Ref"]]) for p in placements]
    template = Path(__file__).with_name("node_bench.html").read_text(encoding="utf8")
    page = template.replace("__N1_PARTS__", json.dumps(rows)).replace(
        "__N1_PINS__", json.dumps(pins)
    )
    (OUT / "placement.html").write_text(page, encoding="utf8")


def instructions():
    """Render the fabrication and bring-up notes for offline use after extraction."""
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>N1 · Bench instructions</title><style>
body{max-width:880px;margin:auto;padding:22px;color:#163745;font:16px/1.55 system-ui}
a{color:#06695e}h1,h2{line-height:1.15;margin-top:1.5em}h1{border-top:3px solid #138579;padding-top:14px}
table{border-collapse:collapse;font-size:.91em}td,th{padding:.7em;text-align:left;vertical-align:top;
border-bottom:1px solid #bacdce}th{background:#e5f2f2}tr{break-inside:avoid}
img{width:100%;max-width:550px}li{margin:8px 0}nav{font-weight:600}code{overflow-wrap:anywhere}
@media(max-width:620px){table{display:block;overflow:auto}body{padding:10px}}
</style><nav><a href="placement.html">Placement guide</a> · <a href="kit.csv">Parts</a>
 · <a href="traveler.csv">Traveler</a> · <a href="schematic.pdf">Schematic</a></nav>"""
    renderer = MarkdownIt().enable("table")
    for name in ("production.md", "README.md"):
        text = (D / name).read_text(encoding="utf8")
        text = re.sub(r"\[([^\]]+)\]\(\.\./[^)]+\)", r"\1", text)
        text = text.replace("(README.md#rf-assumptions-and-bench-tuning)", "(#tuning)")
        text = text.replace("(README.md)", "(#hardware)").replace(
            "(production.md)", "(#pilot)"
        )
        body = renderer.render(text)
        body = body.replace("<h2>RF assumptions", '<h2 id="tuning">RF assumptions')
        anchor = "pilot" if name == "production.md" else "hardware"
        page += f'<section id="{anchor}">{body}</section>'
    return page + "</html>"


def main():
    """Generate the net parts demand without scrap or unopened spare quantities."""
    check_cad()
    with (D / "reflow.csv").open(newline="") as f:
        placements = list(csv.DictReader(f))
    refs = {p["Ref"] for p in placements}
    require(
        len(placements) == 31 and all(p["Side"] == "top" for p in placements),
        "Top assembly",
    )
    with ZipFile(D / "N1-stencil.zip") as stencil:
        require(stencil.namelist() == ["Node_AIS-F_Paste.gtp"], "Stencil contents")
        check_paste(stencil.read(stencil.namelist()[0]).decode(), refs)
    with (D / "N1-BOM.csv").open(newline="") as f:
        bom = list(csv.DictReader(f))
    fitted = [r for r in bom if r["Assembly"] == "reflow"]
    with Path(__file__).with_name("node_parts.csv").open(newline="") as f:
        parts = list(csv.DictReader(f))
    require(
        [p["References"] for p in parts] == [r["References"] for r in fitted]
        and all(p["Trial MPN"] and p["Source"].startswith("https://") for p in parts),
        "Trial parts must match the release BOM",
    )
    require(
        sorted(ref for r in fitted for ref in r["References"].split()) == sorted(refs),
        "BOM references",
    )
    kit = OUT / "kit.csv"
    with kit.open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Refs",
                "Value",
                "Package",
                "Candidate",
                "First article",
                "Three repeats",
                "Trial MPN",
                "Source",
                "Approved MPN",
                "Supplier / lot",
                "Checked",
            ]
        )
        for row, part in zip(fitted, parts, strict=True):
            qty = int(row["Qty"])
            require(qty == len(row["References"].split()), row["References"])
            writer.writerow(
                [
                    row[k]
                    for k in (
                        "References",
                        "Value",
                        "Footprint",
                        "Candidate or specification",
                    )
                ]
                + [qty, 3 * qty, part["Trial MPN"], part["Source"], "", "", ""]
            )
        writer.writerow(
            ["J1", "Dipole arms", "1 mm", "C51000 O61", 2, 6, "", "", "", "", ""]
        )
        writer.writerow(
            [
                "J2 mate",
                "Cable assembly",
                "JST GH",
                "GHR-04V-S prewired",
                1,
                3,
                "",
                "",
                "",
                "",
                "",
            ]
        )
        (cable,) = [r for r in bom if r["Assembly"] == "shared bench"]
        writer.writerow(
            [
                "VNA",
                "50 ohm SMA plug pair",
                cable["Footprint"],
                cable["Candidate or specification"],
                cable["Qty"],
                0,
                cable["Value"],
                "https://www.digikey.com/en/products/detail/amphenol-rf/135101-02-12-00/2003905",
                "",
                "",
                "",
            ]
        )
    guide(placements, parts)
    (OUT / "START.html").write_text(instructions(), encoding="utf8")
    archive = OUT / "N1-pilot.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        for name in (
            "N1-bare.zip",
            "N1-stencil.zip",
            "N1-BOM.csv",
            "reflow.csv",
            "schematic.pdf",
            "Front.png",
            "Node_AIS.step",
            "Bridge.sc",
            "Bridge.step",
            "N1-KiCad.zip",
            "N1.png",
            "Back.png",
            "Node_AIS.glb",
            "positions.csv",
            "erc.rpt",
            "drc.rpt",
            "Node_AIS.kicad_pcb",
            "traveler.csv",
            "tuning.csv",
        ):
            z.write(D / name, name)
        for name in ("START.html", "kit.csv", "placement.html", "erc.rpt", "drc.rpt"):
            z.write(OUT / name, "checks/" + name if name.endswith(".rpt") else name)
        z.write(D / "manifest.json", "checks/source-manifest.json")
        z.write(Path(__file__).with_name("node_parts.csv"), "trial-parts.csv")
        for name in z.namelist():
            if name.endswith(".zip"):
                with ZipFile(D / name) as nested:
                    require(nested.testzip() is None, name)
    with ZipFile(archive) as z:
        manifest = {
            name: hashlib.sha256(z.read(name)).hexdigest() for name in z.namelist()
        }
    with ZipFile(archive, "a", ZIP_DEFLATED) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=2))
    with ZipFile(archive) as z:
        require(z.testzip() is None, "Pilot ZIP")
    print(f"Checked {len(refs)} top placements and pin contract. Built {archive}")


if __name__ == "__main__":
    main()
