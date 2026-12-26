"""Build and proof-slice the roof stand as one editable Bambu Studio PLA project."""

import json
import subprocess
import zipfile
import re
import sys
from collections import Counter
from hashlib import sha256
from xml.etree import ElementTree
from .stand_dfm import honeycomb
from .stand_slice import APP, BASE, CAD, OUT

LIGHT = "--light" in sys.argv
COMPACT = LIGHT or "--compact" in sys.argv
WORK = OUT / ("pla-light" if LIGHT else "pla-compact" if COMPACT else "pla")
JOB = (
    "FlowStand-P1S-PLA"
    + ("-Light" if LIGHT else "-Compact" if COMPACT else "")
    + ".3mf"
)
PLATES = [
    ("Fit first", ["01-coupon"] + ["13-backing"] * 4),
    ("Lane exit", ["21-frame"]),
    ("W1F and beam", ["14-roof-wheel", "15-roof-beam"]),
    (
        "Mini and shims",
        ["17-mini-wheel", "18-tripod"] + [f"19-shim-{i}" for i in (1, 2, 4, 8)],
    ),
    ("Inlet A - grid", ["22-grid"]),
    ("Inlet B - open", ["21-frame"]),
    ("Buffer entry", ["21-frame"]),
    ("Low speed", ["20-spreader"]),
    ("Front guard", ["05-grille"]),
    ("Rear guard", ["05-grille"]),
    ("Fan inlet", ["06-inlet"]),
    ("Fan outlet", ["07-outlet"]),
    ("Near clamp", ["16-near"]),
    ("Far clamp", ["16-far"]),
    *[(f"Pick one {v}", [f"08-motor-{v}"]) for v in ("16x16", "16x19", "19x19")],
]

# Centres in bed mm and rotation about Z. The open frame aperture is 2 mm
# right of its bounding centre. Park other prints in that clear square.
LAYOUT = [
    (
        "Fit and beam",
        [
            ("21-frame", 130, 128, 0),
            ("15-roof-beam", 132, 128, 45),
            ("01-coupon", 81, 207, 0),
            ("18-tripod", 191, 65, 0),
            *[("13-backing", x, y, 0) for x in (53, 81) for y in (148, 175)],
        ],
    ),
    (
        "W1F and inlet",
        [
            ("21-frame", 130, 128, 0),
            ("06-inlet", 132, 128, 0),
            ("14-roof-wheel", 132, 128, 0),
        ],
    ),
    (
        "Mini and outlet",
        [
            ("07-outlet", 128, 128, 0),
            ("17-mini-wheel", 128, 128, 0),
            *[
                (f"19-shim-{v}", x, y, 0)
                for v, x, y in [(1, 45, 42), (2, 214, 42), (4, 45, 214), (8, 214, 214)]
            ],
        ],
    ),
    ("Both clamps", [("16-near", 102, 108.5, 0), ("16-far", 168, 147.5, 180)]),
    *[
        (title, [(names[0], 130, 128, 0)])
        for title, names in (PLATES[4:6] + PLATES[7:10] + PLATES[14:])
    ],
]
if LIGHT:
    LAYOUT = [
        LAYOUT[0],
        ("Front and buffer", [("21-frame", 130, 128, 0), ("06-front", 132, 128, 0)]),
        (
            "Wheels and shims",
            [
                ("14-roof-wheel", 76, 180, 0),
                ("17-mini-wheel", 180, 76, 0),
                *[
                    (item[0], x, y, 0)
                    for item, (x, y) in zip(
                        LAYOUT[2][1][2:],
                        [(45, 46), (98, 26), (211, 210), (158, 230)],
                        strict=True,
                    )
                ],
            ],
        ),
        *LAYOUT[3:7],
        ("Rear with grille", [("07-rear", 128, 128, 0)]),
        *LAYOUT[-3:],
    ]
    PLATES = [
        (title, [n for n in names if n not in ("05-grille", "06-inlet", "07-outlet")])
        for title, names in PLATES
    ] + [("Fused", ["06-front", "07-rear"])]
if COMPACT:
    compact = [(title, [p[0] for p in items]) for title, items in LAYOUT]
    assert Counter(n for _, names in compact for n in names) == Counter(
        n for _, names in PLATES for n in names
    )
    PLATES = compact


def place(items):
    """Check projected solid spacing and return CLI offsets from STL origins."""
    import numpy as np
    import shapely
    import trimesh

    result = {}
    hulls = []
    for name, x, y, angle in items:
        path = CAD / "parts" / (name + ".stl")
        if LIGHT and name[:2] in ("06", "07", "20", "21", "22"):
            path = CAD / "Light" / path.name
        mesh = trimesh.load_mesh(path)
        if angle:
            mesh.apply_transform(
                trimesh.transformations.rotation_matrix(np.radians(angle), [0, 0, 1])
            )
            mesh.apply_translation(-mesh.bounds[0])
            path = WORK / path.name
            mesh.export(path)
        offset = np.array([x, y]) - mesh.bounds.mean(0)[:2]
        xy = mesh.triangles[mesh.face_normals[:, 2] < -1e-6, :, :2] + offset
        outline = shapely.union_all(shapely.polygons(xy))
        for previous, shape in hulls:
            gap = outline.distance(shape)
            assert gap >= 9, (name, previous, gap)
        hulls.append((name, outline))
        obj = result.setdefault(
            name, dict(path=str(path), pos_x=[], pos_y=[], pos_z=[])
        )
        for k, v in zip(("pos_x", "pos_y", "pos_z"), (*offset, 0)):
            # Bambu offsets subsequent copies from the first instance.
            obj[k].append(float(v) - (obj[k][0] if obj[k] else 0))
    return result


def pla():
    """Flatten the installed Generic PLA profile, including its parent defaults."""
    folder = APP.parent / "resources/profiles/BBL/filament"
    name = "Generic PLA"
    data = {}
    while name:
        profile = json.loads(
            next(folder.rglob(name + ".json")).read_text(encoding="utf-8-sig")
        )
        name = profile.pop("inherits", None)
        data = profile | data
    assert (
        data["filament_type"] == ["PLA"]
        and "Bambu Lab P1S 0.4 nozzle" in data["compatible_printers"]
    )
    return data


def run(log, *args):
    """Run installed Bambu Studio headlessly, preserving diagnostics in the work directory."""
    with (WORK / log).open("wb") as stream:
        subprocess.run(
            [APP, *args],
            cwd=WORK,
            stdout=stream,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
            check=True,
            timeout=600,
        )


def main():
    """Use native assembly placement to generate named plates and local object settings."""
    WORK.mkdir(exist_ok=True, parents=True)
    process = json.loads((BASE / "solid.json").read_text())
    process.update(
        wall_loops="4",
        sparse_infill_density="25%",
        sparse_infill_pattern="gyroid",
        top_shell_layers="5",
        bottom_shell_layers="5",
        brim_width="4",
        brim_type="outer_only",
        wall_generator="arachne",
    )
    if LIGHT:
        process.update(
            layer_height="0.28",
            wall_loops="3",
            sparse_infill_density="15%",
            top_shell_layers="3",
            bottom_shell_layers="3",
            top_shell_thickness="0.84",
        )
    plates = []
    for index, (title, names) in enumerate(PLATES):
        positions = place(LAYOUT[index][1]) if COMPACT else {}
        objs = []
        for name in dict.fromkeys(names):
            params = {}
            if name.startswith(("20-", "21-", "22-")):
                params.update(
                    wall_loops="2",
                    sparse_infill_density="10%",
                    top_shell_layers="3",
                    bottom_shell_layers="3",
                )
            if name == "22-grid":
                params.update(brim_type="no_brim", brim_width="0")
            if name.startswith(("16-", "08-")):
                params.update(wall_loops="6", sparse_infill_density="40%")
            if name == "13-backing":
                params.update(wall_loops="12")
            if LIGHT:
                if name.startswith(("06-", "07-")):
                    params.update(
                        outer_wall_line_width="0.53", inner_wall_line_width="0.53"
                    )
                if name.startswith("08-"):
                    params.update(
                        top_shell_layers="5",
                        bottom_shell_layers="5",
                        top_shell_thickness="1",
                    )
                if name.startswith("16-"):
                    params.update(wall_loops="4", sparse_infill_density="20%")
                if name.startswith(
                    ("19-", "14-", "17-", "08-", "01-", "13-", "18-", "15-")
                ):
                    params.update(layer_height="0.2")
            objs.append(
                dict(
                    path=str(CAD / "parts" / (name + ".stl")),
                    count=names.count(name),
                    filaments=[1],
                    print_params=params,
                )
            )
            objs[-1].update(positions.get(name, {}))
        plates.append(dict(plate_name=title, need_arrange=not COMPACT, objects=objs))
    for filename, data in (
        ("pla", pla()),
        ("process", process),
        ("assembly", dict(plates=plates)),
    ):
        (WORK / (filename + ".json")).write_text(json.dumps(data, indent=2))
    (WORK / "machine.json").write_bytes((BASE / "machine.json").read_bytes())
    run(
        "build.log",
        "--load-settings",
        "machine.json;process.json",
        "--load-filaments",
        "pla.json",
        "--orient",
        "0",
        *(["--arrange", "0"] if COMPACT else []),
        "--load-assemble-list",
        "assembly.json",
        "--export-3mf",
        JOB,
    )
    if COMPACT:
        with zipfile.ZipFile(WORK / JOB) as z:
            tree = ElementTree.fromstring(z.read("3D/3dmodel.model"))
            actual = Counter(
                tuple(round(float(n), 2) for n in node.get("transform").split()[9:11])
                for node in tree.findall(".//{*}component")
            )
            planned = Counter((x, y) for _, items in LAYOUT for _, x, y, _ in items)
            assert actual == planned, (actual - planned, planned - actual)
    run("proof.log", "--slice", "0", "--export-3mf", "proof.3mf", JOB)
    verify()


def verify():
    """Release only editable geometry after auditing the reloaded project and all proof plates."""
    with zipfile.ZipFile(WORK / JOB) as z:
        assert not z.testzip() and not any(k.endswith(".gcode") for k in z.namelist())
        root = ElementTree.fromstring(z.read("Metadata/model_settings.config"))
        settings = json.loads(z.read("Metadata/project_settings.config"))
        assert settings["filament_settings_id"] == ["Generic PLA"]
        assert (
            settings["wall_generator"] == "arachne"
            and settings["enable_support"] == "0"
        )
        assert settings["filament_type"] == ["PLA"] and settings["layer_height"] == (
            "0.28" if LIGHT else "0.2"
        )
        assert len(root.findall("plate")) == len(PLATES)
        for obj in root.findall("object"):
            meta = {m.get("key"): m.get("value") for m in obj.findall("metadata")}
            name = meta["name"][:2]
            loops, density = (
                ("2", "10%")
                if name in ("20", "21", "22")
                else ("6", "40%")
                if name in ("08", "16")
                else ("12", "25%")
                if name == "13"
                else ("4", "25%")
            )
            if LIGHT and name not in ("20", "21", "22", "08"):
                loops, density = (
                    ("4", "20%")
                    if name == "16"
                    else ("12", "15%")
                    if name == "13"
                    else ("3", "15%")
                )
            assert meta.get("wall_loops", settings["wall_loops"]) == loops
            assert (
                meta.get("sparse_infill_density", settings["sparse_infill_density"])
                == density
            )
            if LIGHT and name in ("06", "07"):
                assert (
                    meta["outer_wall_line_width"]
                    == meta["inner_wall_line_width"]
                    == "0.53"
                )
            if LIGHT and name in ("01", "08", "13", "14", "15", "17", "18", "19"):
                assert meta["layer_height"] == "0.2"
            if name == "22":
                assert meta["brim_type"] == "no_brim"
    rows = []
    totals = []
    with zipfile.ZipFile(WORK / "proof.3mf") as proof:
        for i, (title, names) in enumerate(PLATES, 1):
            plate = root.findall("plate")[i - 1]
            assert plate.find("metadata[@key='plater_name']").get("value") == title
            prefix = f"Metadata/plate_{i}"
            data = json.loads(proof.read(prefix + ".json"))
            assert sorted(
                o["name"].rsplit("_", 1)[0] for o in data["bbox_objects"]
            ) == sorted(names)
            x, y, u, v = data["bbox_all"]
            assert 0 <= x < u <= 256 and 0 <= y < v <= 256
            # A diagonal pair can straddle the keep-out without either brim touching it.
            for obj in data["bbox_objects"]:
                left, bottom, _, _ = obj["bbox"]
                assert left >= 18 or bottom >= 28
            g = proof.read(prefix + ".gcode").decode(errors="replace")
            for key, val in (
                ("filament_type", "PLA"),
                ("nozzle_volume_type", "Standard"),
                ("printer_settings_id", "Bambu Lab P1S 0.4 nozzle"),
                ("curr_bed_type", "Textured PEI Plate"),
            ):
                assert f"; {key} = {val}\n" in g
            assert "; FEATURE: Support" not in g
            assert (
                any(n.startswith("16-") for n in names)
                or "; FEATURE: Overhang wall" not in g
            )
            if "22-grid" in names:
                layers = g.split("; Z_HEIGHT: ")[1:]
                assert len(layers) == (79 if LIGHT else 180)
                for k in (1, len(layers) // 2, len(layers) - 1):
                    honeycomb(layers[k], 2 if k == 1 else 0)
            grams = float(re.search(r"total filament weight \[g\] : ([\d.]+)", g)[1])
            duration = re.search(r"total estimated time: (.+)", g)[1]
            seconds = sum(
                int(n) * {"h": 3600, "m": 60, "s": 1}[unit]
                for n, unit in re.findall(r"(\d+)([hms])", duration)
            )
            totals.append((grams, seconds))
            contents = ", ".join(
                f"{name} x{count}" if count > 1 else name
                for name, count in Counter(names).items()
            )
            rows.append(f"| {i} | {title} | {contents} | {grams:.2f} | {duration} |")
    grams, seconds = map(sum, zip(*totals[:-2]))
    instructions = (
        """**Compact layout • 12 plates, 10 runs for both inlets.** Keep the saved positions and print by layer. Auto-arrange can pull the nested parts out of the frames. Allow the plate to cool before lifting the separate pieces.

1. Print 1 first. Check the coupon, four blocks and frame fit. Use this frame at the lane exit. Keep the beam for both heads and the tripod stem for the Mini.
2. Use the frame on 2 at the buffer entrance. The W1F wheel sits inside the fan inlet sleeve. Plate 3 puts the Mini wheel inside the outlet sleeve with shims in the corners. Fit only the shims needed. See [Roof.pdf](Roof.pdf).
3. Print both brackets together on 4. Choose 5 for the integrated inlet or 6 for the open inlet. Print both for comparison. For low speed use 7 with the 94 mm spacer.
4. Include both guards on 8 and 9. Measure the motor and print exactly one of 10, 11 or 12 to match its bolt pattern."""
        if COMPACT
        else """**Start with 1 and 2.** Check the insert fit, flatness and cardboard guides. Plate 3 includes the shared beam. Plate 4 adds the Calypso Mini and all shim sizes. Fit only the shims needed. See [Roof.pdf](Roof.pdf) for assembly and retention.

**Select plates individually.** Use 5 for the integrated grid or 6 for an open mouth. Print both for comparisons. Keep 2 on the lane exit and 7 at the buffer. Add 8 with the 94 mm spacer for low speed. Plates 9 and 10 are both required for the fan assembly. Measure the motor hole spacing and print exactly one of 15–17."""
    )
    layer_info = "0.20 mm layers"
    reserve = "Have a second spool available."
    if LIGHT:
        layer_info = "0.28 mm draft layers and 0.20 mm on fit parts"
        worst = sum(v[0] for v in totals[:-3]) + max(v[0] for v in totals[-3:])
        assert worst < 1000
        reserve = f"Allow about {1000 - worst:.0f} g for loading, purge and retries on a fresh 1 kg spool. Do not print all three motor plates."

        def subset(*numbers):
            """Sum one-based plate selections, including the slicer's setup allowance."""
            mass, time = map(sum, zip(*(totals[i - 1] for i in numbers)))
            return f"{mass:.0f} g / {time // 3600} h {time % 3600 // 60} min"

        instructions = f"""**Start with plates 1, 3 and 6 for still air ({subset(1, 3, 6)}).** Keep the saved positions. Print by layer. Use the two frames on the ends of the 400 mm cardboard lane, thin rail down. Tape card caps over both. Fit the shared beam, W1F wheel or Mini wheel and stem as shown in [Roof.pdf](Roof.pdf). Keep the four backing blocks from 1 for later. Check insert grip, tab flex, capture and secondary slings before suspending a sensor.

**Add only what you need**

- For open-inlet checks with an existing independently guarded air source, reuse the buffer design and print 6 again for its entrance. Add 7 for the 94 mm low-speed spacer. This route totals {subset(1, 3, 6, 6, 7)} without the custom fan. If the second 6 is already printed, the frame on 2 is a spare. Air speed and uniformity with another source require measurement.
- Add 5 to compare the integrated grid with the open inlet. The grid is 22 mm deep instead of 36 mm, still on 16 mm centres. Expect different straightening and pressure loss. Compare them at the same measured speed. The original [compact project](FlowStand-P1S-PLA-Compact.3mf) retains the deeper option.
- For the complete unpowered assembly add 2, 4, 5, 7 and 8 to the still-air plates, then exactly one of 9–11 for the measured motor pattern. Skip 5 to bring the full open-inlet build to {subset(1, 2, 3, 4, 6, 7, 8, 9)} with 9.

**What changed from the [original assembly guide](Workshop.pdf)**

The grilles now grow directly into the sleeves. Bed faces point out. No separate 05 grilles, grille screws or grille-end inserts. Use only the four insert pilots at the bridge end of each shell. The long front shell uses the diagonal bridge holes and the short rear shell the cardinal holes. The entire shell comes off for access. Dry-fit the driver through the opposite side before inserting hardware. Check the narrower front rim seals around the 174 mm opening. Keep the original four 13 blocks, both 16 brackets and independent restraint. Leave the prop off.

The 0.76 mm spreader face has three layers. Keep the two raised ribs, 40 mm ports and 94 mm spacer clear of tape. Side guides are interrupted to save material. Tape all seams. The brackets use four walls and 20% fill, and the bridge retains six walls and 40%. The wider 0.53 mm shell lines apply only to 06 and 07. Check for open seams, curled tabs, loose ribs and sag at the bracket holes.

To reproduce the light meshes run `python -m projects.test_equipment.flow_stand.analysis.stand_light` with the stand CAD dependencies before rebuilding the project."""
    guide = (
        f"""# FlowStand • P1S PLA plate guide

Open [{JOB}]({JOB}) as a project. Use a 0.4 mm standard nozzle, textured PEI plate and Generic PLA. The project uses {layer_info} with individual object overrides. Leave the saved orientations and settings in place. The single-part PETG files are separate alternatives.

{instructions}

Plates 1–{len(PLATES) - 2} with both inlets, both heads and the 16 × 16 bridge total **{grams:.0f} g and {seconds // 3600} h {seconds % 3600 // 60} min** before retries. {reserve}

**Fan parts are for unpowered fit checks in PLA.** Motor heat, retention under vibration, clamp creep and impact resistance have not been tested. Keep the propeller off for fitting. The printed grilles provide no demonstrated blade containment. See [fan precautions](README.md#assemble-the-cassette-on-a-rigid-fixture).

| Plate | Name | Contents | PLA g | Estimate |
|---|---|---|---:|---:|
"""
        + "\n".join(rows)
        + f"""

Bambu Studio proof-sliced every plate. Inspect Preview before printing, especially first-layer brims, grid walls and bracket roofs. The CLI logged nozzle-volume{" and ZFiller" if not LIGHT else ""} diagnostics. Proof headers reported a Standard nozzle. The bounds and sampled honeycomb checks cannot verify every extrusion or physical strength.

Project SHA-256 `{sha256((WORK / JOB).read_bytes()).hexdigest()}`. Regenerate from the repository root with `python -m projects.test_equipment.flow_stand.analysis.stand_pla{" --light" if LIGHT else " --compact" if COMPACT else ""}` using the existing P1S profiles and local Bambu Studio.
"""
    )
    (CAD / JOB).write_bytes((WORK / JOB).read_bytes())
    (
        CAD / ("PLA-Light.md" if LIGHT else "PLA-Compact.md" if COMPACT else "PLA.md")
    ).write_text(guide, encoding="utf8")
    print(grams, seconds)


if __name__ == "__main__":
    main()
