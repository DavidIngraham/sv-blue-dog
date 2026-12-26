"""Build N1 RF1 quote candidates and compare USD lot costs with hand reflow.

Run from the checkout root with python -m projects.vessel.sensors.ais.analysis.node_economy.
Only the assembly split changes. Keep the released copper, mask and drills.
"""

import csv
import hashlib
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED

from .node_pilot import check_paste, require
from .node_release import D

HERE = Path(__file__).parent
OUT = Path("build/analysis/n1")
CAT = HERE / "node_jlc.csv"
QUOTE = HERE / "N1-quote.html"
BARE = D / "N1-bare.zip"
STENCIL = D / "N1-stencil.zip"
POS = D / "reflow.csv"


def table(header, rows):
    """Serialize rows with quoted multi-reference groups for JLC import."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue()


def paste_subset(paste, selected):
    """Keep aperture selections modal across blocks, omitting only unplaced flashes."""

    def subset(m):
        if m[1] in selected:
            return m[0]
        return re.sub(r"X-?\d+Y-?\d+D03\*", "", m[2])

    result = re.sub(r"%TO\.C,([A-Z]+\d+)\*%(.*?)%TD\*%", subset, paste, flags=re.S)

    def flashes(text):
        active = ref = None
        hits = []
        for line in text.splitlines():
            if re.fullmatch(r"D\d+\*", line):
                active = line
            elif line.startswith("%TO.C,"):
                ref = line[6:-2]
            elif line == "%TD*%":
                ref = None
            elif "D03*" in line:
                require(
                    active and ref and line.startswith("X"), "Unexpected paste format"
                )
                hits.append((ref, active, line))
        return hits

    expected = [hit for hit in flashes(paste) if hit[0] in selected]
    require(
        flashes(result) == expected and {hit[0] for hit in expected} == selected,
        "Paste split",
    )
    return result, len(expected)


def buying():
    """Read hand-purchase defaults, replacing U1 and T1 with dated available sources."""
    prices = {}
    for line in QUOTE.read_text(encoding="utf8").splitlines():
        match = re.search(
            r'aria-label="([^"]+) buy" value="(\d+)".*?cost" value="([\d.]+)"', line
        )
        if match:
            prices[match[1]] = (int(match[2]), float(match[3]))
    prices.update(U1=(4, 6.04), T1=(4, 7.1374))
    return prices


def main():
    """Check release inputs and emit separate quote ZIPs plus a four/five build comparison."""
    OUT.mkdir(exist_ok=True, parents=True)
    manifest = json.loads((D / "manifest.json").read_text())
    for f in [POS, BARE, STENCIL, D / "N1-BOM.csv"]:
        require(hashlib.sha256(f.read_bytes()).hexdigest() == manifest[f.name], f.name)
    pos = {p["Ref"]: p for p in csv.DictReader(POS.read_text().splitlines())}
    groups = {
        r["References"]
        for r in csv.DictReader((D / "N1-BOM.csv").read_text().splitlines())
        if r["Assembly"] == "reflow"
    }
    require(
        len(pos) == 31 and all(p["Side"] == "top" for p in pos.values()), "Top side"
    )
    require(
        set(pos) == set(" ".join(groups).split()) and len(groups) == 24, "N1 population"
    )
    with ZipFile(STENCIL) as z:
        (name,) = z.namelist()
        paste = z.read(name).decode("ascii")
    check_paste(paste, set(pos))
    cat = list(csv.DictReader(CAT.read_text(encoding="utf8").splitlines()))
    basic = {r["Group"] for r in cat if r["Class"] == "Basic"}
    core = basic | {"T1", "U2", "D1"}
    mapped = {r["Group"] for r in cat}
    require(len(mapped) == len(cat) == 18 and mapped <= groups, "Part mapping")
    require(
        {r["Group"]: r["MPN"] for r in cat if r["Group"] in {"U1", "T1"}}
        == {"U1": "STM32WL33CCV6A", "T1": "ADT1-1+"},
        "RF identity",
    )
    prices = buying()
    trial = {
        r["References"]: r["Trial MPN"]
        for r in csv.DictReader((HERE / "node_parts.csv").read_text().splitlines())
    }
    require(set(trial) == groups, "Hand part coverage")
    rows = []
    detail = []
    for label, chosen in [
        ("Hand", set()),
        ("Hybrid", core),
        ("Core", core | {"U1"}),
        ("Max", mapped),
    ]:
        parts = [r for r in cat if r["Group"] in chosen]
        refs = set(" ".join(chosen).split())
        manual = set(pos) - refs
        filtered, count = paste_subset(paste, refs)
        paid = len(chosen - basic)
        if chosen:
            bom = table(
                ["Comment", "Designator", "Footprint", "LCSC Part #"],
                [
                    (
                        r["MPN"],
                        r["Group"].replace(" ", ","),
                        pos[r["Group"].split()[0]]["Package"],
                        r["Code"],
                    )
                    for r in parts
                ],
            )
            cpl = table(
                ["Designator", "Mid X", "Mid Y", "Layer", "Rotation"],
                [
                    (
                        r,
                        pos[r]["PosX"],
                        pos[r]["PosY"],
                        "Top",
                        float(pos[r]["Rot"]) % 360,
                    )
                    for r in sorted(refs)
                ],
            )
            require(
                set(
                    ",".join(
                        r["Designator"] for r in csv.DictReader(io.StringIO(bom))
                    ).split(",")
                )
                == refs
                == {r["Designator"] for r in csv.DictReader(io.StringIO(cpl))},
                "BOM vs CPL",
            )
            fab = io.BytesIO()
            with ZipFile(BARE) as original, ZipFile(fab, "w", ZIP_DEFLATED) as z:
                for member in original.namelist():
                    z.writestr(member, original.read(member))
                z.writestr(name, filtered)
            path = OUT / f"N1-{label}-quote.zip"
            with ZipFile(path, "w", ZIP_DEFLATED) as z:
                z.writestr("Gerbers.zip", fab.getvalue())
                z.writestr("BOM.csv", bom)
                z.writestr("CPL.csv", cpl)
                z.writestr(
                    "Hand.csv",
                    table(
                        ["Reference", "Value", "Package", "Trial MPN"],
                        [
                            (r, pos[r]["Val"], pos[r]["Package"], trial[group])
                            for group in sorted(groups - chosen)
                            for r in group.split()
                        ],
                    ),
                )
                z.writestr(
                    "READ-ME.txt",
                    f"Quote only. N1 RF1, top Economic, 4 layers, green 1.6 mm ENIG. Check stock, rotations, pin 1, solder paste and supplier CAM. No substitutions. Hand-fit {len(manual)} SMT parts after assembly plus antenna. Preserve J1, SH1, probes and C4/C16/C17 unpopulated at JLC. See projects/vessel/sensors/ais/analysis/node_economy.md.",
                )
            with (
                ZipFile(path) as z,
                ZipFile(io.BytesIO(z.read("Gerbers.zip"))) as inner,
            ):
                require(
                    z.testzip() is None
                    and inner.testzip() is None
                    and len(inner.namelist()) == 11,
                    "Quote ZIP",
                )
                with ZipFile(BARE) as original:
                    require(
                        all(
                            inner.read(n) == original.read(n)
                            for n in original.namelist()
                        ),
                        "Bare fabrication changed",
                    )
                require(
                    inner.read(name).count(b"D03*") == count
                    and {
                        r["Reference"]
                        for r in csv.DictReader(
                            io.StringIO(z.read("Hand.csv").decode())
                        )
                    }
                    == manual,
                    "Archive assembly split",
                )
        for qty in (4, 5):
            hand = machine = 0
            short = []
            for group in sorted(groups):
                needed = qty * len(group.split())
                if group in chosen:
                    row = next(r for r in parts if r["Group"] == group)
                    buy = max(int(row["Min"]), needed + int(row["Loss"]))
                    unit = float(row["USD"])
                    if int(row["Stock"]) < buy:
                        short.append(group)
                    machine += buy * unit
                    source = row["Code"]
                else:
                    minimum, unit = prices[group]
                    buy = max(needed, minimum)
                    hand += buy * unit
                    source = "Hand"
                detail.append(
                    [qty, label, group, source, needed, buy, unit, round(buy * unit, 4)]
                )
            # Use paste flashes as a joint proxy, including split thermal windows.
            setup = 8.18 + 1.53 + 0.45 + paid * 3.07 if chosen else 0
            smt = count * qty * 0.0016
            xray = 1.64 * qty * len(refs & {"U1", "U2"})
            stencil = 8.07 if "U1" not in refs else 0
            costs = [24.80, stencil, hand, machine, setup, smt, xray]
            total = sum(costs)
            rows.append(
                [
                    qty,
                    label,
                    len(refs),
                    len(manual),
                    paid,
                    ",".join(short) or "-",
                    *[round(x, 2) for x in costs + [total, total / qty]],
                ]
            )
    results = table(
        "Built,Plan,JLC per PCB,Hand per PCB,Paid codes,Short,Five bare,Local stencil,Hand parts,JLC parts,Setup feeders stencil preview,SMT,Xray,Lot,Per built".split(
            ","
        ),
        rows,
    )
    (OUT / "N1-cost.csv").write_bytes(results.encode())
    (OUT / "N1-lines.csv").write_bytes(
        table("Built,Plan,Refs,Source,Need,Buy,Unit,Line".split(","), detail).encode()
    )
    (OUT / "N1-cost-sources.json").write_text(
        json.dumps(
            {
                f.name: hashlib.sha256(f.read_bytes()).hexdigest()
                for f in [
                    CAT,
                    HERE / "node_parts.csv",
                    QUOTE,
                    POS,
                    BARE,
                    STENCIL,
                    Path(__file__),
                    D / "manifest.json",
                ]
            },
            indent=2,
        )
    )
    print(results)


if __name__ == "__main__":
    main()
