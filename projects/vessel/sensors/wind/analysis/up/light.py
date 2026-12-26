"""Glass-post and reduced ASA mass experiments on the W1G stock-tube build."""

import json
import math
import re
from pathlib import Path
import subprocess
import zipfile
import numpy as np
import trimesh
from .dfm import DEST, TMP, variant
from .masthead import cli, digest, FIT, PCB
from .p1s import APP, profile, run

OUT = DEST / "Light"
CAP = "Bonded cap"
ROD = "Glass post"


def design():
    """Keep the original shank diameter, both bearings and the 29 mm acoustic gap."""
    ops = variant()
    for op in ops:
        p = op["params"]
        if p.get("name") == "Headed reflector post":
            assert p["base"][2] == -53.5 and p["diameter"] == 4
            p.update(name=ROD, body_name=ROD, height=94)
        elif p.get("name") == "Captive head":
            p.clear()
            p.update(
                name=CAP,
                body_name=CAP,
                base=[0, 0, 35.8],
                axis="Z",
                height=5.8,
                diameter=7.6,
                operation="new",
            )
    ops.insert(
        -1,
        dict(
            command="solid.cylinder",
            params=dict(
                name="Cap socket",
                base=[0, 0, 35],
                axis="Z",
                height=5.7,
                diameter=4.2,
                operation="cut",
                targets=[CAP],
            ),
        ),
    )
    src = TMP / "Light.json"
    src.write_text(json.dumps(dict(commands=ops)))
    sc = OUT / "Glass.sc"
    result = cli("run", src, "--save", sc, "--out", OUT / "Glass.step", "--results")[-1]
    assert not any(
        result[k]
        for k in ("count", "budget_exceeded", "unchecked", "pairs_not_checked")
    )
    bodies = cli("run", sc)["bodies"]
    assert len(bodies) == 18 and all(b["closed"] for b in bodies)
    cap = next(b for b in bodies if b["name"] == CAP)
    src.write_text(
        json.dumps(
            dict(
                commands=[
                    dict(
                        command="solid.remove",
                        params=dict(
                            bodies=[b["name"] for b in bodies if b["name"] != CAP]
                        ),
                    )
                ]
            )
        )
    )
    cli("run", src, "--in", sc, "--out", OUT / "Cap.step")
    snapshot = TMP / "Cap.json"
    subprocess.run(
        [
            "solidcraft-cli",
            "export-snapshot",
            sc,
            "--body",
            CAP,
            "--out",
            snapshot,
            "--tolerance",
            "0.01",
        ],
        check=True,
    )
    (b,) = json.loads(snapshot.read_text())["bodies"]
    m = trimesh.Trimesh(b["positions"], np.vstack([f["triangles"] for f in b["faces"]]))
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    m.apply_translation(-m.bounds[0])
    assert m.is_volume and abs(m.volume - cap["volume_mm3"]) < 1
    m.export(TMP / "Cap.stl")
    cli(
        "snapshot",
        sc,
        "--out",
        OUT / "Joint.png",
        "--camera",
        json.dumps(
            dict(target=[0, 0, 29], yaw=math.pi, pitch=0.03, distance=80, fov=0.6)
        ),
        "--width",
        "1040",
        "--height",
        "620",
        "--no-grid",
        "--no-axes",
        "--body",
        ROD + ":color=#d29e4e",
        "--body",
        CAP + ":color=#cb5139",
        "--body",
        "Rain reflector:color=#267483",
        "--section",
        "y=0.01",
    )
    return dict(
        pairs=result["pairs_candidate"],
        interferences=result["count"],
        capVolumeMm3=cap["volume_mm3"],
    )


def grams(name, proof, expected):
    """Sum relative extrusion on moving model paths, omitting prime, brim and retracts."""
    with zipfile.ZipFile(proof) as z:
        lines = z.read("Metadata/plate_1.gcode").decode(errors="replace").splitlines()
    for key, value in (
        dict(
            printer_model="Bambu Lab P1S",
            nozzle_diameter="0.4",
            nozzle_volume_type="Standard",
            filament_type="ASA",
            enable_support=0,
            filament_density=1.05,
            filament_diameter=1.75,
        )
        | expected
    ).items():
        assert f"; {key} = {value}" in lines, (name, key)
    model = relative = False
    length = 0
    for line in lines:
        if line.startswith("M83"):
            relative = True
        if line.startswith("M82"):
            relative = False
        if line.startswith("; FEATURE:"):
            model = line not in ("; FEATURE: Brim", "; FEATURE: Custom")
        if model and line.startswith(("G1 X", "G1 Y", "G2 ", "G3 ")):
            v = re.search(r" E([.0-9]+)", line)
            if v:
                assert relative
                length += float(v[1])
    total = float(
        next(s for s in lines if s.startswith("; total filament weight")).split()[-1]
    )
    assert length > 0
    mass = length * math.pi * (1.75 / 2) ** 2 * 1.05 / 1000
    assert 0 < mass < total
    return dict(totalG=total, modelG=round(mass, 3))


def trial(label, name, walls, skins, density):
    """Slice one saved project, keeping alternate experiments in the build directory."""
    big = name in ("Core", "Tip")
    settings = dict(
        wall_loops=str(walls),
        top_shell_layers=str(skins),
        bottom_shell_layers=str(skins),
        sparse_infill_density=f"{density}%",
        layer_height="0.2" if big else "0.1",
    )
    process = profile("process", "0.20mm Standard @BBL X1C")
    process.update(
        curr_bed_type="Textured PEI Plate",
        brim_type="outer_only",
        brim_width="8" if big else "4",
        enable_support="0",
        sparse_infill_pattern="gyroid",
        wall_generator="arachne",
        **settings,
    )
    if big:
        process.update(
            top_shell_thickness=str(round(skins * 0.2, 1)), bottom_shell_thickness="0"
        )
    (TMP / "light-process.json").write_text(json.dumps(process))
    job = OUT / (name + ".3mf") if label == "trial" else TMP / (label + name + ".3mf")
    proof = TMP / (label + name + "-proof.3mf")
    with (TMP / (label + name + ".log")).open("wb") as log:
        run(
            log,
            "--load-settings",
            "machine.json;light-process.json",
            "--load-filaments",
            "filament.json",
            "--orient",
            "0",
            "--arrange",
            "1",
            "--export-3mf",
            job,
            TMP / (name + ".stl"),
        )
        run(log, "--slice", "0", "--export-3mf", proof, job)
    return dict(**grams(name, proof, settings), settings=settings, project=digest(job))


def bending(modulus, guide):
    """Unit lateral load at mirror height. Guide stiffness in N/mm, E in MPa.

    Solve cantilever displacement compatibility at a lateral spring. Use None
    for fixed lateral translation and zero for a failed guide. Rotation is free.
    """
    a = 20.5
    length = a + 29
    ei = modulus * math.pi * 4**4 / 64
    reaction = (
        0
        if guide == 0
        else a
        * a
        * (3 * length - a)
        / (6 * ei)
        / (a**3 / (3 * ei) + (0 if guide is None else 1 / guide))
    )
    slope = (length**2 - reaction * a**2) / (2 * ei)
    motion = (length**3 / 3 - reaction * a * a * (3 * length - a) / 6) / ei
    z = 20.5 - 14.9
    pcb = z * z * ((3 * length - z) - reaction * (3 * a - z)) / (6 * ei)
    return dict(
        modulusMPa=modulus,
        guideNperMm=guide,
        reactionN=reaction,
        shaftMm=motion,
        rotationRad=slope,
        rimMm=28 * slope,
        pcbMm=pcb,
    )


def evaluate(record):
    """Compare only the printed head, blend and rod. Leave adhesives and wires out."""
    record["perNewton"] = [
        bending(e, g) for e in (193000, 30000, 20000) for g in (None, 100, 0)
    ]
    assert all(
        bending(e, None)["rimMm"] < bending(e, 100)["rimMm"] < bending(e, 0)["rimMm"]
        for e in (193000, 30000, 20000)
    )
    steel = math.pi * (2**2 * 89.3 + 3.8**2 * 1.2) * 0.008
    glass = 24 * 0.094
    reference = sum(r["modelG"] for r in record["stock"].values())
    base = reference + steel
    totals = dict(stock=base)
    for key in ("thin", "trial"):
        totals[key] = (
            reference
            + glass
            + record["trial"]["Cap"]["modelG"]
            + sum(
                record[key][n]["modelG"] - record["stock"][n]["modelG"]
                for n in ("Tip", "Core")
            )
        )
    record["massG"] = dict(
        steel=steel, glass=glass, stockPlastic=reference, subtotals=totals
    )
    record["runtime"] = json.loads(FIT.read_text())["runtime"]
    record["sha256"] = {
        p.name: digest(p)
        for p in [
            FIT,
            PCB,
            DEST / "Slices.json",
            APP,
            Path(__file__),
            *OUT.glob("*.step"),
            OUT / "Glass.sc",
        ]
    }
    (OUT / "Study.json").write_text(json.dumps(record, indent=2) + "\n")
    print(record["massG"])


def main():
    """Build the glass alternative and compare equal geometry with three P1S recipes."""
    OUT.mkdir(exist_ok=True)
    record = dict(cad=design(), stock={}, trial={}, thin={})
    base = json.loads((DEST / "Slices.json").read_text())
    for name in ("Core", "Tip", "Plug", "Reflector", "Deck", "Seat"):
        assert digest(TMP / (name + ".stl")) == base[name]["mesh"]
        stock = grams(name, TMP / (name + "-proof.3mf"), {})
        assert stock["totalG"] == float(base[name]["stats"][-1].split()[-1])
        record["stock"][name] = stock
    print(record, flush=True)
    for group, names, args in [
        ("trial", ["Cap"], (4, 6, 85)),
        ("trial", ["Core", "Tip"], (3, 4, 7)),
        ("thin", ["Core", "Tip"], (2, 3, 5)),
        ("screen", ["Plug", "Deck", "Reflector"], (4, 6, 35)),
    ]:
        for name in names:
            vals = trial(group, name, *args)
            print(group, name, vals, flush=True)
            record.setdefault(group, {})[name] = vals
            (TMP / "study.json").write_text(json.dumps(record, indent=2))
    evaluate(record)


if __name__ == "__main__":
    main()
