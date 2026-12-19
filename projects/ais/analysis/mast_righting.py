"""Static NR-01 wing sensitivity at the trial 105 geometry. SI except where named."""

import json
import math
import time
from pathlib import Path
from hashlib import sha256
import numpy as np
from sysml_python import execution_session
from tools.boat_analysis.model.runtime import analysis_values, REVISION, model_files
from tools.boat_analysis.optimization import wing, wing_grid, section
from tools.boat_analysis.model.hydrostatic_mesh import free_pitch_equilibrium

D = Path("projects/ais/cad/mast/weight")
source = Path("projects/sailing/analysis/upwind-selection.json")


def read(p):
    """Load a configuration or geometric sweep record."""
    return json.loads(p.read_text(encoding="utf8"))


def replace(m, g, theta, petg, root, skin_density, liner, spar):
    """Replace only the native printed skin and diaphragm mass and rotated first moment."""
    old_mass = m["totalMass"]
    old_center = np.array([m[k] for k in ("cgX", "cgY", "cgZ")])
    old_print = (
        m["wingMaterialVolume"] - g[12] * m["wingLaminateThickness"]
    ) * skin_density
    old_skin = g[12] * liner * skin_density
    assert 0 < old_skin < old_print < m["wingMass"]
    if petg is None:
        return old_mass, old_center, old_print
    offset = np.array(petg["center_mm"]) / 1000
    offset[:2] -= np.array(root["sparCenter"]) / 1000
    c, s = np.cos(theta), np.sin(theta)
    mast = np.array(root["mast"])
    at = mast + np.array(
        [c * offset[0] - s * offset[1], s * offset[0] + c * offset[1], offset[2]]
    )
    added = petg["kg"]
    total = old_mass - old_print + added + spar
    moment = (
        old_mass * old_center
        - old_skin * g[13:16]
        - (old_print - old_skin) * g[17:20]
        + added * at
        + spar * (mast + [0, 0, root["sparHeight"] / 2])
    )
    return total, moment / total, old_print


@execution_session()
def main():
    """Check live inputs, run the native shell margins and re-equilibrate sealed poses."""
    start = time.monotonic()
    sel = read(source)
    signature = sel.pop("signature")
    assert wing.signature(sel) == signature and sel["id"] == 105
    opts = sel["option"]
    w = analysis_values(wing_grid.SEARCH)
    assert w == sel["inputs"]
    x = opts["design"]
    h = opts["profiles"][0]["installation"]
    model = wing.vessel(w, h["edgeRadius"], h["shaftY"])
    d = model.design_record(x)
    config = read(D.parent / "geometry.json")
    assert (
        config["snapshot"] == signature
        and config["construction"]["revision"] == REVISION
    )
    mv = dict(zip(model.c["materialNames"], model.c["materialValues"], strict=True))
    assert all(
        np.isclose(v, config["construction"]["values"][k]) for k, v in mv.items()
    )
    root = config["mm"].copy()
    root.update(mast=[d.length_m * d.mast_x_fraction, 0, d.deck_height_m])
    spar = next(p for p in config["parts"] if p["group"] == "Frame")
    root["sparHeight"] = spar["bounds"][1][2] / 1000
    cap = spar["volume_mm3"] * 1e-9 * mv["glassDensity"]
    controls = model.operating_contract["structureValues"]
    speed = max(analysis_values(section.TRIAL)["speeds"])
    force = (
        max(
            math.hypot(cl, cd)
            for p in opts["profiles"]
            for edge in ("forward", "reverse")
            for a, cl, cd, _ in p[edge]
            if p["low"] <= a <= p["high"]
        )
        * 0.5
        * model.assumptions.airDensity
        * d.sail_m2
        * speed**2
    )
    results = dict(
        runtime=REVISION,
        signature=signature,
        model_digest=sha256(
            b"".join(f.read_bytes() for f in model_files())
        ).hexdigest(),
        spar_upper_kg=cap,
        loadN=force,
        speed=speed,
        controls=controls,
        shell={},
        cases={},
        sources={
            str(f): sha256(f.read_bytes()).hexdigest()
            for f in [
                source,
                D / "sweep.json",
                D.parent / "light/slices.json",
                D.parent / "crossing/slices.json",
                Path("projects/ais/analysis/mast_cross_check.py"),
                Path("tools/boat_analysis/model/vessel.py"),
                Path("tools/boat_analysis/model/hydrostatic_mesh.py"),
                D.parent / "geometry.json",
                Path("projects/ais/analysis/mast_righting.py"),
                Path("projects/ais/analysis/mast_weight.py"),
                Path(wing.__file__).relative_to(Path.cwd()),
                Path("tools/boat_analysis/geometry/hydro.py"),
            ]
        },
    )
    adverse = analysis_values(wing.SENSITIVITY)["construction"]
    for label, params in [("adverse", adverse), ("nominal", w["parameters"])]:
        m, margins = wing.material(model, x, params, force)
        results["shell"][label] = dict(
            margins=margins,
            wing=m["wingMass"],
            mass=m["totalMass"],
            laminate=m["wingLaminateThickness"],
            stress_MPa=(1 - margins["wingStressMargin"])
            * controls[1]
            * params[13]
            / 1e6,
            tip_mm=(1 - margins["wingDeflectionMargin"]) * controls[7] * root["span"],
            knockdown=params[13],
        )
    assert np.isclose(m["totalMass"], h["mass"])
    print("shell", results["shell"], flush=True)
    sweep = read(D / "sweep.json")
    for folder, key in [("light", "n8w44"), ("crossing", "crossing")]:
        plates = read(D.parent / folder / "slices.json")
        weights = [
            plates[f"{s}{i}"]["grams"] / 1000
            for s, n in (("A", 6), ("B", 7))
            for i in range(1, n + 1)
        ]
        sweep[key + "-slice"] = dict(
            kg=sum(weights),
            center_mm=np.average(
                sweep[key]["centers"], axis=0, weights=weights
            ).tolist(),
        )
    heels = model.operating_contract["conceptSensitivity"]["recoveryProbeHeels"]
    for name, resolution, extra in [
        ("reference", 8, 0),
        ("crossing", 8, 0),
        ("n8w44", 8, 0),
        ("capture", 8, 0),
        ("n6w44", 8, 0),
        ("n8w44", 8, cap),
        ("crossing", 16, 0),
        ("n8w44", 16, 0),
        ("crossing-slice", 8, 0),
        ("n8w44-slice", 8, 0),
        ("crossing", 32, 0),
        ("n8w44", 32, 0),
    ]:
        case = name + ("-spar" if extra else "") + f"-r{resolution}"
        report = results["cases"][case] = dict(points=[])
        for angle in w["trimsDeg"]:
            # Refine the governing beam-on pose identified on both coarser meshes.
            if resolution == 32 and angle != 180:
                continue
            theta = math.radians(angle)
            bodies, m, g, _ = model.configuration(x, theta, resolution=resolution)
            total, cg, old = replace(
                m,
                g,
                theta,
                None if name == "reference" else sweep[name],
                root,
                mv["petgDensity"],
                mv["foilPrintWall"],
                extra,
            )
            if angle == 0 or resolution == 32:
                print(
                    case,
                    "model kg",
                    m["totalMass"],
                    "PETG",
                    old,
                    "wing",
                    m["wingMass"],
                    "cg",
                    cg,
                    "g",
                    g[12:20],
                    flush=True,
                )
                report.update(
                    cg_trim_deg=angle,
                    total_kg=total,
                    cg=cg.tolist(),
                    native_print_kg=old,
                    wing_kg=m["wingMass"] + total - m["totalMass"],
                )
            for heel in [*heels, -175, 175]:
                if resolution == 32 and heel != -90:
                    continue
                r = free_pitch_equilibrium(
                    model.hydro, bodies, cg, total, heel, model.assumptions.waterDensity
                )
                report["points"].append(
                    dict(
                        trim=angle,
                        heel=heel,
                        pitch=r["pitch_deg"],
                        stable=r["pitch_stable"],
                        restoring_Nm=math.copysign(1, heel) * r["righting_Nm"],
                        other_stable_deg=r["pitch_stable_branches_deg"],
                    )
                )
            print(case, angle, round(time.monotonic() - start, 1), flush=True)
        (D / "recovery.json").write_text(json.dumps(results, indent=2, default=float))


if __name__ == "__main__":
    main()
