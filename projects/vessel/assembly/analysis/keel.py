"""Compare the integral and independently closed SC-01 keel candidates.

Run after geometry.keel in the same output directory. Recheck the native
CAD inputs and displacement mesh volumes before computing mass or stability.
The fluid screen credits no volume to pins, keys or laboratory hardware.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh
from tools.boat_analysis.geometry import keel, science_hull as hull, chassis
from . import righting


def digest(file):
    """SHA-256 of the exact input or output bytes."""
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def load_case(p, c, r, d, case, results, *, installation=None):
    """Return loading in H1 coordinates, explicit debits and component masses.

    The common probe is moved out of the existing lab allowance. Keep the
    remaining lab at its original datum. Replace the lumped C1 lid once.
    Caps are charged gross without rebates for socket mouths. Supply an empty
    list to collect signed K1 changes in kg and metres for the H1 solver.
    In that case the installed F1 lab stays in its own mass allowance.
    """
    mass = r["massKg"]
    moment = mass * (np.array(r["cgM"]) + [0, 0, r["waterlineM"]])
    changes = {}

    def book(name, kg, x, z):
        if installation is not None:
            installation.append((kg, x / 1000, z / 1000))
        changes[name] = kg
        moment[:] += kg * np.array([x, 0, z]) / 1000

    def move(kg, before, after):
        moment[:] += kg * (np.asarray(after) - np.asarray(before)) / 1000

    if installation is None:
        move(
            d["probeKg"],
            [1000 * p["labX"], 0, 1000 * p["labZ"]],
            [d["probeX"], 0, d["probeZ"] + d["probeLength"] / 2],
        )
    slug = keel.core(p, r, d)
    if case == "K1":
        if installation is not None:
            for sign, pt in [
                (-1, r["ballastCenterM"]),
                (1, np.array(slug["cgMm"]) / 1000),
            ]:
                installation.append((sign * p["ballastKg"], pt[0], pt[2]))
        move(p["ballastKg"], 1000 * np.array(r["ballastCenterM"]), slug["cgMm"])
        book("removedC1Lid", -d["replacedLidKg"], 0, 1000 * p["fixedZ"])
        lines = keel.section_lines(r)
        for k in ("root", "shoe"):
            z = d[k + "Z"]
            a, b, w = lines(z)
            area = hull.CP * (b - a) * w
            book(
                k + "Caps",
                2 * area * d["capGauge"] * d["laminateDensity"] / 1e9,
                a + hull.XC * (b - a),
                z,
            )
        frame = results["K1-frame"]
        for j in keel.joints(d, r):
            name = j["name"]
            for group, rho in [
                ("metal", d["hardwareDensity"]),
                ("key", d["laminateDensity"]),
                ("socket", d["laminateDensity"]),
                ("web", d["laminateDensity"]),
            ]:
                volume = sum(
                    frame["mm3"][s]
                    for s in frame["groups"][group]
                    if s.startswith(name)
                )
                if volume:
                    z = (
                        j["h"]
                        if group != "web"
                        else (d["rootZ"] + 1000 * (c["railBase"] - c["frameHeight"]))
                        / 2
                    )
                    book(name + group, volume * rho / 1e9, j["x"], z)
        book(
            "remainingFittings",
            d["fittingsKg"],
            (d["rootAft"] + d["rootFore"]) / 2,
            d["rootZ"],
        )
    net = sum(changes.values())
    mass += net
    return dict(
        installedKg=mass, kgByItem=changes, deltaKg=net, cgM=(moment / mass).tolist()
    )


def mesh_parts(path, results, case):
    """Use closed, consistently wound CAD bodies identified by volume."""
    scene = trimesh.load_scene(path, group_material=False)
    out = {}
    for name in ["Closed hull", "Sealed blade"] + (
        ["Ballast shoe"] if case == "K1" else []
    ):
        v = results[case]["mm3"][name]
        (mesh,) = [g for g in scene.geometry.values() if abs(g.volume / v - 1) < 0.002]
        mesh.merge_vertices(merge_norm=True)
        if not mesh.is_volume:
            raise ValueError("Open displacement mesh")
        out[name] = mesh.triangles / 1000
    return out


def hydrostatics(p, c, r, parts, case, load):
    """Rebalance free trim at fixed roll using CAD outside and C1 end spaces.

    For K0 subtract the trimmed tail strip from the original lid-bounded
    lower volume. Retain only the H1 region above the cap as a subtraction
    from the CAD blade. This deducts the whole tail cut conservatively.
    """
    data = dict(inputs=p, chassis=c, geometry=r)
    base = righting.surfaces(data, 7)
    # The +275 mm plane just intersects the +280 mm shoulder. For K1
    # start bow buoyancy forward of the shoulder to avoid overlap.
    limit = max(c["bowX"], p["aft"] + p["rootChord"] + 0.0001)
    split = righting.surfaces(
        data | dict(chassis=c | dict(capTop=-p["depth"], bowX=limit)), 7
    )
    ends = [base["stern"], (base if case == "K0" else split)["bow"]]
    if case == "K0":
        full = split["keel"]
        protected = [base["keel"], parts["Sealed blade"], full[:, ::-1, :]]
    else:
        protected = [parts["Sealed blade"], parts["Ballast shoe"]]
    cases = dict(
        intact=list(parts.values()), mainFlood=ends + protected, allLowerLost=ends
    )
    if case == "K1":
        cases.update(
            bladeLost=ends + [parts["Ballast shoe"]],
            shoeLost=ends + [parts["Sealed blade"]],
        )
    rows = {}
    target = load["installedKg"] / p["waterDensity"]
    for fault, pieces in cases.items():
        body = righting.Body(*pieces)
        entry = rows[fault] = dict(excessL=(body.volume - target) * 1000)
        if body.volume <= target:
            continue
        curve = []
        seed = None
        for angle in range(0, 181, 15):
            row = righting.attitude(body, target, np.array(load["cgM"]), angle, seed)
            curve.append(
                {k: float(row[k]) for k in ("rollDeg", "pitchDeg", "levelM", "gzM")}
            )
            seed = row
        pitch = np.deg2rad(curve[0]["pitchDeg"])
        dz = p["length"] / 2 * np.sin(pitch)
        deck = p["deck"] * np.cos(pitch) - curve[0]["levelM"]
        entry.update(
            curve=curve,
            bowMm=1000 * (deck - dz),
            sternMm=1000 * (deck + dz),
            moment90Nm=load["installedKg"] * p["gStudy"] * curve[6]["gzM"],
            minGzMm=1000 * min(q["gzM"] for q in curve[1:-1]),
        )
    return rows


def demands(p, r, d, slug):
    """Static ballast-only lateral load and simple bearing couple at each interface."""
    force = d["gravity"] * p["ballastKg"] * d["transverseFactor"]
    rows = {}
    for name in ("root", "shoe"):
        arm = d[name + "Z"] - slug["cgMm"][2]
        moment = force * arm
        e = d[name + "Engagement"]
        # The pads occupy opposite end bands. Equal key sharing is a trial.
        lever = e - d["bondBand"]
        if lever <= d["bondBand"]:
            raise ValueError("Overlapping bearing bands")
        reaction = (moment / lever + force / 2) / 2
        rows[name] = dict(
            shearN=force,
            momentNm=moment / 1000,
            bandSpacingMm=lever,
            highPadN=reaction,
            meanMPa=reaction / (d["bondBand"] * d["keyLength"]),
        )
    return rows


def main():
    """Write the source-stamped trade record, with all mass and trim samples."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    p, c, r, d, source = keel.inputs()
    results = json.loads((out / "cases.json").read_text())
    for case in results:
        if json.loads((out / (case + ".json")).read_text())["commands"] != json.loads(
            json.dumps(keel.design(p, c, r, d, case).ops)
        ):
            raise ValueError("CAD inputs changed")
    slug = keel.core(p, r, d)
    core_kg = results["K1-frame"]["mm3"]["Dense insert"] * p["ballastDensity"] / 1e9
    if abs(core_kg - p["ballastKg"]) > 0.005:
        raise ValueError("Core mass outside 5 g calculation tolerance")
    # Same transfer tooling and shoe, not just a second mass value.
    for name, vol in results["K1"]["mm3"].items():
        other = results["K2"]["mm3"][name]
        if name == "Sealed blade":
            if other <= vol:
                raise ValueError("Second blade did not widen")
        elif not np.isclose(other, vol, rtol=1e-6):
            raise ValueError("Interface changed " + name)
    for label in ("K1", "K2"):
        nominal = results[label]["mm3"]["rootAft lock"]
        changed = chassis.measure(
            out / (label + ".sc"), "--param", f"Kpin={d['pin'] * 0.95}mm"
        )
        smaller = next(
            b["volume_mm3"] for b in changed["bodies"] if b["name"] == "rootAft lock"
        )
        if not np.isclose(smaller / nominal, 0.95**2, rtol=1e-5):
            raise ValueError("Pin did not track diameter")
    study = dict(
        configuration="SC-01 sail H1 C1 K0/K1",
        provenance=source,
        dimensionsMmAndSI=d,
        joints=keel.joints(d, r),
        core=slug,
        coreKg=core_kg,
        loads=demands(p, r, d, slug),
        cad=results,
        sha256={
            (
                f.resolve().relative_to(Path(__file__).resolve().parents[4]).as_posix()
                if f.suffix == ".py"
                else f.name
            ): digest(f)
            for f in [
                Path(__file__),
                Path(keel.__file__),
                Path(chassis.__file__),
                Path(righting.__file__),
            ]
            + [
                out / (case + ext)
                for case in results
                for ext in (".sc", ".step", ".obj", ".json")
            ]
        },
    )
    for case in ("K0", "K1"):
        load = load_case(p, c, r, d, case, results)
        pieces = mesh_parts(out / (case + ".obj"), results, case)
        load["float"] = hydrostatics(
            p | dict(gStudy=d["gravity"]), c, r, pieces, case, load
        )
        study[case] = load
        print(case, load["installedKg"], load["cgM"], flush=True)
        for name, row in load["float"].items():
            print(name, {k: v for k, v in row.items() if k != "curve"}, flush=True)
    mass = study["K1"]
    caps = sum(mass["kgByItem"][key] for key in ("rootCaps", "shoeCaps"))
    study["netOverTargetKg"] = mass["deltaKg"] - d["netTargetKg"]
    study["breakEvenCapMm"] = d["capGauge"] * (1 - study["netOverTargetKg"] / caps)
    (out / "comparison.json").write_text(
        json.dumps(study, indent=2, allow_nan=False) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
