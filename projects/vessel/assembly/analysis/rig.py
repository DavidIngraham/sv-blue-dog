"""Build native parametrically editable SC-01 interchangeable wing subassemblies.

SolidCraft uses millimetres and positive-up hull coordinates. Input dimensions,
densities and eligibility are supplied by the selected science model. The
nominal assembly station at the wing tip is an ownership break in one tube.
"""

from hashlib import sha256
import csv
import json
from math import pi, sqrt
from pathlib import Path
import subprocess

import numpy as np
from shapely.geometry import Polygon
from sysml_python import execution_session

from tools.boat_analysis.model.runtime import ROOT
from tools.boat_analysis.geometry.chassis import measure
from . import (
    integrated as sim,
    rig_lattice as lattice,
    rig_radio as radio,
    rig_sections as sections,
)

WORK = ROOT / "build/analysis/rig"
RIG = "BlueDogScienceHull::buildRig."
FIELDS = """outerM innerM linearKgM bondGapM rootGapM overlapM projectionM
substrateKgM3 printedWallM sleeveWallM sheetWidthM sheetPitchM sheetRiseM
glassKgM2 plies resinRatio skinGaugeM adhesiveKgM3 extrasKg radioKg boardGapM
wireGapM armDiameterM bronzeKgM3""".split()


def parameters(model):
    """Resolve the model configuration and selected crescent section in world millimetres."""
    p = sim.solar.inputs()[0]
    head = sim.wind_head(model)
    pts = head["stations"][0]["points"]
    xy = [(x, a) for x, a, b in pts] + [(x, b) for x, a, b in reversed(pts[1:-1])]
    r = {k: float(model.eval(RIG + k)) for k in FIELDS}
    spans = [
        model.eval("BlueDogScienceHull::" + k + ".spanM")
        for k in ("gorgeCandidate", "stormCandidate")
    ]
    dims = dict(
        MastX=p["mast"],
        DeckZ=p["deck"],
        Chord=sqrt(p["sail"] / p["aspect"]),
        RootGap=r["rootGapM"],
        Skin=r["skinGaugeM"],
        TubeOD=r["outerM"],
        TubeID=r["innerM"],
        Overlap=r["overlapM"],
        Bond=r["bondGapM"],
        Wall=r["printedWallM"],
        Sleeve=r["sleeveWallM"],
        Web=r["sheetWidthM"],
        Pitch=r["sheetPitchM"],
        Rise=r["sheetRiseM"],
        Wire=r["armDiameterM"],
    )
    return dict(
        dims={k: 1000 * v for k, v in dims.items()},
        material=r,
        outline=xy,
        lattice=model.eval(RIG + "latticeSource"),
        board=model.eval(RIG + "n1Board"),
        radioLayout=radio.settings()
        | {k: r[k] * 1000 for k in ("boardGapM", "wireGapM")},
        spans=[1000 * v for v in spans],
        source=model.eval(RIG + "source"),
        head=model.eval(RIG + "head"),
        radio=model.eval(RIG + "radioSource"),
        allocation=model.eval(RIG + "mastRadio"),
    )


def profiles(xy, skin):
    """Miter each straight facet and preserve indexing for dimensional edits."""
    outer = Polygon(xy)
    inner = outer.buffer(-skin, join_style="mitre", mitre_limit=100)
    if (
        not outer.is_valid
        or not outer.contains(inner)
        or len(inner.exterior.coords) != len(xy) + 1
    ):
        raise ValueError("Skin offset changes the foil topology")
    return outer, inner


def materials(d, r):
    """Native appearance, density (kg/m³), metallic and roughness by physical material."""
    area = pi * (d["TubeOD"] ** 2 - d["TubeID"] ** 2) / 4
    return {
        radio.POLYMER: (r["substrateKgM3"], "#C8DCE8", 0, 0.68),
        radio.BRONZE: (r["bronzeKgM3"], "#BD7630", 0.85, 0.43),
        radio.CABLE: (1460.0, "#345366", 0.0, 0.55),
        "E glass laminate": (
            r["glassKgM2"] * r["plies"] * (1 + r["resinRatio"]) / r["skinGaugeM"],
            "#DE9226",
            0,
            0.39,
        ),
        "Cured epoxy": (r["adhesiveKgM3"], "#CC993C", 0, 0.59),
        "Cross ply GFRP": (1e6 * r["linearKgM"] / area, "#324D61", 0, 0.54),
    }


def commands(data, span):
    """Return the native M1-L lattice, RF clearances and species of each material."""
    return lattice.build(data, span, materials(data["dims"], data["material"]))


def generate(data, span, folder):
    """Run an isolated SolidCraft session and return the command report and native path."""
    folder.mkdir(exist_ok=True, parents=True)
    stem = f"Rig{round(span)}"
    native = folder / (stem + ".sc")
    step = native.with_suffix(".step")
    recipe = WORK / (stem + ".json")
    recipe.write_text(json.dumps(dict(commands=commands(data, span)), indent=2))
    result = subprocess.run(
        [
            "solidcraft-cli",
            "run",
            str(recipe),
            "--results",
            "--save",
            str(native),
            "--out",
            str(step),
        ],
        capture_output=True,
        text=True,
        timeout=500,
    )
    if result.returncode:
        raise ValueError(result.stderr[:720] + result.stdout[-550:])
    report = json.loads(result.stdout)
    (WORK / (stem + "-operations.json")).write_text(json.dumps(report))
    return native, report


def expected(data, span, skin=None):
    """Independent bounds and volume of each material group including the root gusset."""
    return sections.expected(data, span, skin)


def verify(data, span, measurements, *, step=False, skin=None):
    """Compare material groups, closed volume and global bounds after a native reopen."""
    checks = expected(data, span, skin)
    bodies = measurements["bodies"]
    if measurements["total"]["open_bodies_skipped"] or any(
        not b["closed"] for b in bodies
    ):
        raise ValueError("Rig needs closed positive volumes")
    cards = materials(data["dims"], data["material"])
    results = {}
    for key, q in checks.items():
        group = [
            b for b in bodies if b["name"] == key or b["name"].startswith(key + " (")
        ]
        if not group:
            raise ValueError(f"Missing {key} on exchange")
        volume = sum(b["volume_mm3"] for b in group)
        bounds = np.r_[
            np.min([b["bbox"]["min"] for b in group], axis=0),
            np.max([b["bbox"]["max"] for b in group], axis=0),
        ]
        if not np.allclose(bounds, q["bounds"], atol=0.001, rtol=0):
            raise ValueError(f"Extent mismatch {key} {bounds} vs {q['bounds']}")
        tolerance = 5e-6 if key == "M1-L crossed sheets" else 1e-6
        if not np.isclose(volume, q["volume"], rtol=tolerance):
            raise ValueError(f"Volume mismatch {key} {volume} vs {q['volume']}")
        material = q["material"]
        rho = cards[material][0]
        for b in group:
            kg = b["volume_mm3"] * rho * 1e-9
            if not step and (
                b["material"] != material
                or not np.isclose(kg, b["mass_g"] * 0.001, rtol=1e-6)
            ):
                raise ValueError("Body lacks physical material " + b["name"])
            results[b["name"]] = dict(
                material=material,
                densityKgM3=rho,
                kg=kg,
                volumeMm3=b["volume_mm3"],
                boundsMm=b["bbox"]["min"] + b["bbox"]["max"],
                cgMm=b["center_of_mass"],
            )
    if len(results) != measurements["body_count"]:
        raise ValueError("Unexpected solid or ambiguous name")
    return results


def fingerprint(p):
    """Fingerprint source text in LF form and binary CAD assets byte-for-byte."""
    content = p.read_bytes()
    if p.suffix.lower() in {".py", ".sysml", ".json", ".csv", ".step", ".kicad_pcb"}:
        content = content.replace(b"\r\n", b"\n")
    return sha256(content).hexdigest()


def check(data, span, native, report):
    """Compare the saved native and exchange files, including an unsaved native edit."""
    collision = report[-1]
    solves = [r for r in report if "planar_dof" in r]
    if len(solves) != (11 if span < 800 else 9) or any(
        r["dof"] or r["status"] != "solved" or not r["profiles"] for r in solves
    ):
        raise ValueError("Unresolved sketch or profile")
    if collision["checked"] != (17 if span < 800 else 13) or any(
        collision[k]
        for k in ["count", "unchecked", "pairs_not_checked", "budget_exceeded"]
    ):
        raise ValueError("Incomplete interference review")
    parts = verify(data, span, measure(native))
    exchange = native.with_suffix(".step")
    verify(data, span, measure(exchange), step=True)
    probe = measure(
        native,
        "--param",
        f"Span={span + 1:.8g}mm",
        "--param",
        f"Skin={data['dims']['Skin'] * 1.05:.8g}mm",
    )
    verify(data, span + 1, probe, skin=data["dims"]["Skin"] * 1.05)
    cut = (
        parts["Spar"]["boundsMm"][5]
        + data["dims"]["Overlap"]
        + 1000 * data["material"]["projectionM"]
    )
    return dict(
        parts=parts,
        kg=sum(v["kg"] for v in parts.values()),
        tubeCutMm=cut,
        sketchDOF=[r["dof"] for r in solves],
        unchecked=0,
        interferences=0,
        stepMatched=True,
        edit=dict(deltaSpanMm=1, skinRatio=1.05, verified=True),
        nativeSha256=fingerprint(native),
        stepSha256=fingerprint(exchange),
    )


URLS = [
    "https://rbjplastics.com/standard-profiles/glass-fibre-tube-cross-ply.html",
    "https://www.prusa3d.com/product/prusament-petg-clear-1kg/",
    "https://www.fibreglast.com/products/4-oz-fabric-50-inch-wide-262",
    "https://www.westsystem.com/eu/products/a-pack-105-206/",
    "https://www.westsystem.com/us/products/g-flex-650-toughened-epoxy/",
]


def bom(path, data, geometries):
    """Write net material use for alternatives. Avoid double-counting the head's upper tube."""
    with path.open("w", encoding="utf8", newline="") as file:
        out = csv.writer(file, lineterminator="\n")
        out.writerow(
            [
                "Kit",
                "Part",
                "Supplier",
                "Identifier",
                "Order",
                "Net use",
                "Installed g in rig file",
                "Notes",
                "Source",
            ]
        )
        for name, g in geometries.items():
            p = g["parts"]

            def row(ident, supplier, pn, order, amount, kg, notes, url):
                out.writerow(
                    [
                        name,
                        ident,
                        supplier,
                        pn,
                        order,
                        amount,
                        round(kg * 1000, 4),
                        notes,
                        url,
                    ]
                )

            total = g["tubeCutMm"]
            row(
                "Spar",
                "RBJ Plastics",
                "Cross-ply 7/8 inch OD 22.2 ID 16.6 mm",
                "1 unspliced tube",
                f"{total:.2f} mm",
                p["Spar"]["kg"],
                "Quote by dimensions. 294 g/m catalog. Upper continuation in Stock.sc is in the cut length but its mass belongs to W1G.",
                URLS[0],
            )

            def subtotal(material):
                return sum(
                    item["kg"] for item in p.values() if item["material"] == material
                )

            printed = subtotal(radio.POLYMER)
            row(
                "M1-L printed shell, seat, caps and crossed sheets",
                "Prusa",
                "Prusament PETG Clear",
                "1 kg reels",
                f"{printed * 1000:.3f} g",
                printed,
                "Dry net material. Weigh printed coupons and section joints, check seam adhesion and closed-cell drainage.",
                URLS[1],
            )
            bronze = subtotal(radio.BRONZE)
            r = data["radioLayout"]
            row(
                "J1 arm continuations",
                "RFQ",
                "C51000 O61",
                f"2 x {r['armCutM']:.2f} mm continuous arms incl N1",
                f"{bronze * 1000:.3f} g",
                bronze,
                "Same unbroken 1 mm conductor as Radio.sc. Confirm annealed temper and strain relief. No extra cut or splice.",
                "../../../../sensors/ais/cad/n1/N1-BOM.csv",
            )
            for label, diameter in [("RF bus extension", 5), ("W1G downlead", 4)]:
                q = p[label]
                row(
                    label,
                    "Unselected",
                    f"Jacket OD {diameter} mm",
                    "Harness allowance",
                    f"{q['boundsMm'][5] - q['boundsMm'][2]:.2f} mm",
                    q["kg"],
                    "Effective occupied density. Verify conductor count, insulation, potting, bend and service slack.",
                    "Radio.sc",
                )
            ratio = data["material"]["resinRatio"]
            glass = p["Wing wrap"]["kg"] / (1 + ratio)
            row(
                "Wing wrap cloth",
                "Fibre Glast",
                "262 Style 1522",
                "4 oz 50 in plain weave",
                f"{glass / data['material']['glassKgM2']:.4f} m²",
                glass,
                "Two continuous plies at model areal weight. Allow cutting waste separately.",
                URLS[2],
            )
            row(
                "Wing wrap matrix",
                "WEST SYSTEM",
                "105/206 A-Pack",
                "1 matched kit",
                f"{glass * ratio * 1000:.2f} g",
                glass * ratio,
                "Assumed cured resin mass relative to dry cloth. Mix resin and hardener per supplier.",
                URLS[3],
            )
            row(
                "Wing bond",
                "WEST SYSTEM",
                "G/flex 650-8",
                "1 matched kit",
                f"{p['Wing bond']['volumeMm3'] * 0.001:.3f} mL",
                p["Wing bond"]["kg"],
                "0.2 mm nominal radial gap. Qualify the printed sleeve, surface preparation, creep and full wet-out.",
                URLS[4],
            )
            row(
                "Rotating electronics, cables and seats",
                "N1, SARA and LoRa",
                data["radio"],
                "1 assembly",
                "Outside native rig solids",
                0,
                f"{data['material']['radioKg'] * 1000:.1f} g loaded bound including cabling. Owned by Radio.sc.",
                "",
            )
            for part, brand, number, spec, link in [
                (
                    "N1",
                    "Blue Dog",
                    "Node_AIS",
                    "24 x 40 x 1.6 mm",
                    "../../../../sensors/ais/cad/n1/N1-BOM.csv",
                ),
                (
                    "LTE-M modem",
                    "u-blox",
                    "SARA-R510S-01B",
                    "Unrouted carrier",
                    "https://content.u-blox.com/sites/default/files/SARA-R5_DataSheet_UBX-19016638.pdf",
                ),
                (
                    "Local radio",
                    "RAKwireless",
                    "RAK3172-T US915",
                    "Unrouted carrier",
                    "https://docs.rakwireless.com/product-categories/wisduo/rak3172-module/datasheet/",
                ),
                (
                    "Cellular flex",
                    "Taoglas",
                    "FXP14.07.0100A",
                    "70 x 20 x 0.2 mm",
                    "https://www.taoglas.com/datasheets/FXP14.07.0100A.pdf",
                ),
                (
                    "LoRa flex",
                    "Taoglas",
                    "FXP290.07.0100A",
                    "75 x 45 x 0.1 mm",
                    "https://www.taoglas.com/datasheets/FXP290.07.0100A.pdf",
                ),
            ]:
                row(
                    part,
                    brand,
                    number,
                    "1 in Radio.sc",
                    spec,
                    0,
                    "Included in Radio.sc only. Check electrical fit and installed RF.",
                    link,
                )
            row(
                "Unallocated allowance",
                "Unassigned",
                "buildRig.extrasKg",
                "Estimate only",
                "Outside native solids",
                0,
                f"{data['material']['extrasKg'] * 1000:.1f} g for finishing, closure and loose details added to analysis once.",
                "",
            )


def build(*, regenerate=False):
    """Recheck installed geometry or explicitly rebuild it, then evaluate SC-028.

    Writes only the two installed rigs on explicit regeneration. A normal audit
    compiles fresh native specimens in analysis output, interrogates checked-in
    solids separately and refreshes the BOM and two JSON evidence files.
    """
    from . import rig_fea as fe

    WORK.mkdir(exist_ok=True, parents=True)
    with execution_session():
        model = sim.science.science_model()
        data = parameters(model)
        p = fe.configuration(model)
    folder = ROOT / data["source"]
    geo = {}
    for span in data["spans"]:
        specimen, report = generate(
            data, span, folder if regenerate else WORK / "review"
        )
        native = folder / specimen.name
        geo[native.stem] = check(data, span, native, report)
        if not regenerate:
            verify(data, span, measure(specimen))
    return finalize(data, p, geo)


def finalize(data, p, geo):
    """Record checked specimens only when every released file and native gate still match."""
    import platform
    import scipy
    import shapely
    from . import rig_fea as fe

    with execution_session():
        model = sim.science.science_model()
        # The qualification flag must remain necessary at resistance equality.
        ratio = "BlueDogScienceHull::structuralScreen.brittleRatio"

        def screen(qualified):
            return model.eval(
                f"BlueDogScienceHull::StructuralMode(1.0,{ratio},{ratio},{str(qualified).lower()})"
            )[0]

        if screen(False) or not screen(True):
            raise ValueError("Native qualification or resistance gate changed")
    folder = ROOT / data["source"]
    if set(geo) != {f"Rig{round(n)}" for n in data["spans"]}:
        raise ValueError("Incomplete rig choice")
    for name, record in geo.items():
        for extension, key in [(".sc", "nativeSha256"), (".step", "stepSha256")]:
            if fingerprint(folder / (name + extension)) != record[key]:
                raise ValueError("Recheck changed geometry")
    head_path = ROOT / data["head"]
    head = fe.head(data, measure(head_path))
    radio_path = ROOT / data["radio"]
    data["radioCad"] = fe.radio(data, measure(radio_path))
    study = fe.evaluate(data, geo, head, p)
    storms = ROOT / "studies/sailing/storm.json"
    peaks = json.loads(storms.read_bytes())["studies"]["matched-Hatchery extreme"][
        "groups"
    ]
    bom(folder / "RigBOM.csv", data, geo)
    inputs = [
        Path(__file__),
        Path(fe.__file__),
        Path(fe.keel.__file__),
        Path(lattice.__file__),
        Path(sections.__file__),
        Path(radio.__file__),
        ROOT / data["board"],
        ROOT / data["lattice"],
        ROOT / p["driveSource"],
        ROOT / "models/science/budget.sysml",
        Path(sim.__file__),
        ROOT / "models/science/hull.sysml",
        ROOT / "models/science/keels.sysml",
        ROOT / "models/science/requirements.sysml",
        head_path,
        radio_path,
        storms,
        folder / "RigBOM.csv",
    ]
    record = dict(
        model="BlueDogScienceHull::buildRig",
        runtime=sim.science.REVISION,
        solidcraft=subprocess.check_output(
            ["solidcraft-cli", "--version"], text=True
        ).strip(),
        sources={
            path.resolve().relative_to(ROOT).as_posix(): fingerprint(path)
            for path in inputs
        },
        textHashes="LF normalized",
        configuration=data,
        geometry=geo,
        head=head,
        hardwareAccepted=False,
    )

    def write(path, obj):
        path.write_text(
            json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
            encoding="utf8",
            newline="\n",
        )

    write(folder / "rig.json", record)
    write(
        folder / "structural.json",
        study
        | dict(
            scenario="SC-028",
            model="BlueDogScienceHull::structuralScreen",
            rigSha256=fingerprint(folder / "rig.json"),
            inputs=p,
            qualificationGateChecked=True,
            hardwareAccepted=False,
            referenceOnly=dict(
                experiment="matched-Hatchery extreme",
                maxMastNm={k: peaks[k]["maxMastNm"] for k in ["960", "storm"]},
            ),
            software=dict(
                python=platform.python_version(),
                numpy=np.__version__,
                scipy=scipy.__version__,
                shapely=shapely.__version__,
            ),
        ),
    )
    return record, study


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--regenerate",
        action="store_true",
        help="Replace native and STEP rigs in the model-selected folder",
    )
    build(**vars(parser.parse_args()))
