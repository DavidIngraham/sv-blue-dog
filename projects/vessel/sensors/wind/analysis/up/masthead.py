"""Build the upward W1G fit study from SC-01's released W1F interface. All lengths in mm."""

import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from scipy.spatial import ConvexHull
from shapely import Polygon, union_all
from scipy.interpolate import make_interp_spline

ROOT = Path(__file__).resolve().parents[6]
CAD = ROOT / "projects/vessel/sensors/wind/cad"
OUT = CAD / "up"
WORK = ROOT / "build/analysis/W1G/stem"
SPAR = ROOT / "projects/vessel/rig/mast/cad/geometry.json"
POST = 4.0
THROAT = 5.2
FIT = CAD / "down/W1F-Tip.json"
ENV = OUT / "Envelope.json"
PADS = OUT / "Pads.csv"
PCB = OUT / "W1G_Wind.kicad_pcb"
PIN = ROOT / "tools/boat_analysis/model/opensysml.json"


def digest(path):
    """Normalize source line endings and fingerprint CAD exports byte for byte."""
    data = path.read_bytes()
    if path.suffix in (".json", ".py"):
        data = data.replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def reflector(d, angle=15):
    """Find the smallest even diameter covering the outermost face at the trial incidence.

    Project the convex roof rings onto a plane normal to the flow. Areas are not drag.
    Union the base, crown, hub and integral retaining head projections.
    """
    edge = (d["windCircleM"] + d["windCanM"]) / 2
    gap = d["acousticPathM"]
    rows = []
    for diameter in range(42, 73, 2):
        radius = diameter / 2
        height = 1 + (radius - 6) / 10

        def area(deg):
            a = math.radians(deg)
            theta = np.arange(720) * math.pi / 360
            rings = [
                np.column_stack(
                    (
                        r * np.cos(theta),
                        r * np.sin(theta) * math.sin(a) + z * math.cos(a),
                    )
                )
                for r, z in [
                    (radius, 0),
                    (radius, 1),
                    (6, height),
                    (4, 6.8),
                    (3.8, 6.8),
                    (3.8, 8),
                ]
            ]
            pieces = []
            for i in (0, 1, 2, 4):
                pair = np.vstack(rings[i : i + 2])
                pieces.append(Polygon(pair[ConvexHull(pair).vertices]))
            return union_all(pieces).area

        rows.append(
            dict(
                diameter=diameter,
                coverageDeg=math.degrees(math.atan((radius - edge) / gap)),
                horizontalProjectedMm2=area(0),
                heel15ProjectedMm2=area(15),
            )
        )
    return next(r["diameter"] for r in rows if r["coverageDeg"] >= angle), rows


def taper(fit):
    """Minimize mean projected width over yaw while bounding peak contraction rate.

    Sample both sides of the H1 section at 101 heights and five operating yaws.
    Keep the steepest station change within 20 percent of the original blend.
    """
    root, end = [
        np.array(row["points"]) for row in (fit["stations"][0], fit["stations"][-1])
    ]
    end *= 46 / fit["dimensions"]["windMirrorM"]
    t = np.linspace(0, 1, 101)
    yaw = np.deg2rad([-45, -20, 0, 20, 45])
    trials = []
    for k in np.arange(3, 5.01, 0.25):
        slope = (k + 1) * (1 - 1 / k) ** (k - 1)
        if slope > 1.2 * 16 / 9:
            continue
        w = (1 - (1 - t) ** k * (1 + k * t))[:, None, None]
        points = root * (1 - w) + end * w
        view = np.concatenate([points[:, :, [0, i]] for i in (1, 2)], axis=1)
        width = np.ptp(view @ np.stack((-np.sin(yaw), np.cos(yaw))), axis=1)
        trials.append(
            dict(
                exponent=float(k),
                peakRate=slope,
                meanWidthMm=float(np.trapezoid(width, t, axis=0).mean()),
            )
        )
    return min(trials, key=lambda r: r["meanWidthMm"])["exponent"], trials


def blend(ops, fit, root_z):
    """Morph the recorded H1 outline into the 46 mm electronics bay about the shaft."""
    old = fit["stations"]
    half = fit["dimensions"]["windMirrorM"] / 2
    arc = np.arccos(np.clip(-np.array(old[-1]["points"])[:, 0] / half, -1, 1)) / np.pi
    root = np.array(old[0]["points"])
    end = np.array(old[-1]["points"]) * 23 / half
    sections = []
    k, _ = taper(fit)
    for i, t in enumerate(np.linspace(0, 1, 11)):
        w = 1 - (1 - t) ** k * (1 + k * t)
        xy = root * (1 - w) + end * w
        name = f"H1 to bay {i}"
        ops("sketch.create", name=name, plane="XY", offset=root_z * (1 - t) - 6.7 * t)
        for side in (1, 2):
            s = make_interp_spline(arc, xy[:, [0, side]])
            ops(
                "sketch.spline.control_knots",
                degree=3,
                knots=s.t.tolist(),
                points=s.c.tolist(),
            )
        ops("sketch.solve")
        ops("sketch.finish")
        sections.append(dict(sketch=name))
    ops(
        "solid.loft",
        sections=sections,
        name="H1 transition",
        body_name="H1 transition",
        operation="new",
    )


def terminals():
    """Translate the KiCad front-view map to the shaft datum, Y toward A."""
    with PADS.open() as stream:
        pads = {
            r["Contact"]: (float(r["X mm"]) - 20, 20 - float(r["Y mm"]))
            for r in csv.DictReader(stream)
            if r["Contact"].startswith("J")
        }
    if len(pads) != 12:
        raise ValueError("Missing lead holes")
    for i, centre in enumerate([(0, 0), (0, 15), (15, 0), (0, -15), (-15, 0)], 1):
        pair = [xy for key, xy in pads.items() if key.startswith(f"J{i}.")]
        np.testing.assert_allclose(np.mean(pair, axis=0), centre, atol=1e-6)
    return pads


def support_screen(gap, original_post):
    """Compare elastic lateral deflection at the acoustic plane under the same force.

    All lengths in mm. Equal modulus, solid circular Euler-Bernoulli rods.
    Reference is a perfectly fixed 3 mm cantilever at face level. The insert
    fixes the new post 20.5 mm lower. A simple lateral support at the deck
    enforces zero transverse displacement but leaves rotation unconstrained.
    Compliance coefficients are multiplied by E so no material is assumed.
    """
    a = 20.5
    length = a + gap
    inertia = math.pi * POST**4 / 64
    reference = gap**3 / (3 * math.pi * original_post**4 / 64)
    free = length**3 / (3 * inertia)
    at_guide = a * a * (3 * length - a) / (6 * inertia)
    reaction = at_guide / (a**3 / (3 * inertia))
    guided = free - at_guide * reaction
    return dict(
        loadHeightMm=gap,
        insertTopMm=-a,
        sectionInertiaMm4=inertia,
        unbracedRelativeDeflection=free / reference,
        guidedRelativeDeflection=guided / reference,
        guideReactionPerUnitForce=reaction,
        nominalPcbRadialClearanceMm=(THROAT - POST) / 2,
    )


def assembly(fit, env, diameter):
    """Return ordered SolidCraft features with the can faces at zero and A towards +Y."""
    commands = []

    def add(command, **params):
        commands.append(dict(command=command, params=params))

    def turn(name, z, top, od, target=None, xy=(0, 0), end=None, mode="cut"):
        spec = (
            dict(operation=mode, targets=[target])
            if target
            else dict(operation="new", body_name=name)
        )
        if end is not None:
            spec["top_diameter"] = end
        add(
            "solid.cylinder" if end is None else "solid.cone",
            name=name,
            base=[*xy, z],
            axis="Z",
            diameter=od,
            height=top - z,
            **spec,
        )

    d = fit["dimensions"]
    gap = d["acousticPathM"]
    root_z = -d["windBlendM"] - d["windPlateM"]
    blend(add, fit, root_z)
    turn("Wire space", -20, -5, 41.6, "H1 transition")
    # Use the wing shaft, not the larger hull-side mast sleeve. The cropped
    # tube represents the last section of a continuous wing spar.
    turn("Spar bond pocket", root_z - 1, -19, 22.4, "H1 transition")
    tube = "Wing spar end"
    turn(tube, root_z - 24, -20.25, 22)
    turn("Tube bore", root_z - 25, -19, 19.5, tube)
    plug = "Spar insert"
    turn(plug, -56.5, -20.5, 19.2)
    turn("Post socket", -53.75, -19, POST + 0.2, plug)
    turn("Socket vent", -57, -53, 1.2, plug)
    turn("Insulating seat", -20, -16.5, 41)
    turn("Solder clearance", -21, -16, 37.6, "Insulating seat")
    turn("W1G PCB", -16.5, -14.9, 40)
    turn(
        "Parts envelope",
        -14.9,
        -16.5 + env["heightFromBoardBottomMm"],
        2 * env["componentRadiusMm"],
    )
    for name in ("W1G PCB", "Parts envelope"):
        turn(name + " clearance", -18, -12, THROAT, name)
    for key, xy in terminals().items():
        if key.startswith("J1."):
            np.testing.assert_allclose(np.abs(xy), [3.2, 3.2], atol=2e-6)
            turn(key + " core passage", -57, -20, 2.2, plug, xy)
        turn(key + " drill", -17, -14, 0.8, "W1G PCB", xy)
        turn(key + " lead", -15, -12, 0.8, "Parts envelope", xy)
    deck = "Drain deck"
    turn(deck, -6.5, -3, 46)
    turn("Undercut drip edge", -4, -3, 46, deck, end=48, mode="join")
    turn("Radial fall", -3, 0.2, 48, deck, end=5, mode="join")
    turn("Sealed upper guide", -7, 1, POST + 0.2, deck)
    stem = "Headed reflector post"
    turn(stem, -53.5, gap + 6.8, POST)
    turn("Captive head", gap + 6.8, gap + 8, 7.6, stem, mode="join")
    r = d["windCircleM"] / 2
    can = d["windCanM"]
    for label, xy in zip("ACBD", [(0, r), (r, 0), (0, -r), (-r, 0)], strict=True):
        turn(label + " well", -8, 1, can + 1.2, deck, xy)
        seal = label + " flexible seal"
        turn(seal, -6.5, -3, can + 1.2, xy=xy)
        turn(label + " seal blank", -3, 0.2, 48, end=5)
        turn(
            label + " trim",
            -4,
            1,
            can + 1.2,
            label + " seal blank",
            xy,
            mode="intersect",
        )
        add(
            "solid.combine",
            name=label + " bonded collar",
            target=seal,
            tools=[label + " seal blank"],
            operation="join",
        )
        turn(label + " can seat", -8, 1, can, seal, xy)
        turn(label + " Manorshi", -7, 0, can, xy=xy)
    roof = "Rain reflector"
    turn(roof, gap, gap + 1, diameter)
    shoulder = gap + 1 + (diameter / 2 - 6) / 10
    turn(
        "Rain crown",
        gap + 1,
        shoulder,
        diameter,
        roof,
        end=12,
        mode="join",
    )
    turn("Flared hub", shoulder, gap + 6.8, 12, roof, end=8, mode="join")
    turn("Post bond", gap - 1, gap + 7, POST + 0.2, roof)
    add("inspect.interference", budget_s=30)
    return commands


def cli(*args):
    """Run the installed SolidCraft engine and surface failed feature diagnostics."""
    p = subprocess.run(["solidcraft-cli", *args], capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(p.stderr[:900] + p.stdout[-550:])
    return json.loads(p.stdout)


def previews(sc):
    """Render the assembled head, internal section and entire wing blend with the native viewer."""
    styles = [
        "Rain reflector:color=#228094",
        "Drain deck:color=#316476",
        "H1 transition:color=#adbcc1",
        "W1G PCB:color=#338063",
        "Parts envelope:color=#435666",
        "Insulating seat:color=#cf9a49",
        "Headed reflector post:color=#d07930",
        "Spar insert:color=#537899",
        "Wing spar end:color=#345560",
    ]
    for name, z, yaw, pitch, distance in [
        ("Head", 3, 0.64, 0.28, 126),
        ("Section", 5, math.pi, 0.03, 126),
        ("Load-path", -24, math.pi, 0.001, 194),
        ("Blend", -22, 0.40, 0.38, 395),
    ]:
        camera = dict(
            target=[0, 0, z], yaw=yaw, pitch=pitch, distance=distance, fov=0.72
        )
        cli(
            "snapshot",
            sc,
            "--out",
            OUT / (name + ".png"),
            "--camera",
            json.dumps(camera),
            "--width",
            "650" if name == "Load-path" else "1230",
            "--height",
            "960",
            "--no-grid",
            "--no-axes",
            *[v for style in styles for v in ("--body", style)],
            *(["--section", "y=0.01"] if name in ("Section", "Load-path") else []),
        )


def build():
    """Stage both formats, check solid closure and pair intersections, then retain the fit."""
    fit = json.loads(FIT.read_text())
    if fit["runtime"] != json.loads(PIN.read_text())["commit"] or json.loads(
        ENV.read_text()
    )["pcbSha256"] != digest(PCB):
        raise ValueError("Refresh the SC-01 interface or W1G board envelope")
    diameter, rows = reflector(fit["dimensions"])
    # M1 supplies just the provisional tube section. Do not transplant the
    # archived wing geometry or its closed end into the H1 installation.
    (spar,) = [
        p for p in json.loads(SPAR.read_text())["parts"] if p["name"] == "E_glass_spar"
    ]
    span = np.ptp(spar["bounds"], axis=0)
    np.testing.assert_allclose(span[:2], [22, 22], atol=0.02)
    np.testing.assert_allclose(
        spar["volume_mm3"] / span[2], math.pi * (11**2 - 9.75**2), rtol=0.002
    )
    WORK.mkdir(parents=True, exist_ok=True)
    script = WORK / "head.json"
    script.write_text(
        json.dumps(dict(commands=assembly(fit, json.loads(ENV.read_text()), diameter)))
    )
    sc = WORK / "W1G-Tip.sc"
    step = sc.with_suffix(".step")
    result = cli("run", script, "--save", sc, "--out", step, "--results")[-1]
    if (
        result["unchecked"]
        or result["count"]
        or result["pairs_not_checked"]
        or result["budget_exceeded"]
    ):
        raise ValueError(result)
    loaded = [cli("run", f)["bodies"] for f in (sc, step)]
    for bodies in loaded:
        if len(bodies) != 17 or not all(b["closed"] for b in bodies):
            raise ValueError([b["name"] for b in bodies])
    np.testing.assert_allclose(
        *[sorted(b["volume_mm3"] for b in bodies) for bodies in loaded], rtol=1e-5
    )
    native = {b["name"]: b for b in loaded[0]}
    for label, (x, y) in zip(
        "ACBD", [(0, 15), (15, 0), (0, -15), (-15, 0)], strict=True
    ):
        bounds = native[label + " Manorshi"]["bbox"]
        np.testing.assert_allclose(
            [bounds["min"], bounds["max"]],
            [[x - 5, y - 5, -7], [x + 5, y + 5, 0]],
            atol=1e-5,
        )
    roof = "Rain reflector"
    for part, z in [
        ("Headed reflector post", [-53.5, 37]),
        ("Spar insert", [-56.5, -20.5]),
        ("Wing spar end", [-86, -20.25]),
    ]:
        np.testing.assert_allclose(
            [native[part]["bbox"][limit][2] for limit in ("min", "max")], z, atol=1e-5
        )
    exports = []
    extract = WORK / "extract.json"
    for part, label in [
        (roof, "Reflector"),
        ("Spar insert", "Insert"),
        ("Headed reflector post", "Post"),
    ]:
        remove = dict(
            command="solid.remove", params=dict(bodies=[n for n in native if n != part])
        )
        extract.write_text(json.dumps(dict(commands=[remove])))
        export = WORK / f"W1G-{label}.step"
        cli("run", extract, "--in", sc, "--out", export)
        (single,) = cli("run", export)["bodies"]
        if not single["closed"]:
            raise ValueError("Open " + label)
        np.testing.assert_allclose(
            single["volume_mm3"], native[part]["volume_mm3"], rtol=1e-5
        )
        exports.append(export)
    np.testing.assert_allclose(
        native[roof]["bbox"]["min"], [-diameter / 2, -diameter / 2, 29], atol=1e-5
    )
    record = dict(
        configuration="W1G candidate on SC-01 H1",
        sourceRuntime=fit["runtime"],
        support=support_screen(
            fit["dimensions"]["acousticPathM"], fit["dimensions"]["windPostM"]
        ),
        diameterMm=diameter,
        taperSweep=taper(fit)[1],
        trialIncidenceDeg=15,
        comparison=rows,
        interference={
            k: result[k]
            for k in ("count", "pairs_candidate", "pairs_not_checked", "unchecked")
        },
        solids={
            b["name"]: dict(volumeMm3=b["volume_mm3"], boundsMm=b["bbox"])
            for b in loaded[0]
        },
        sha256={
            f.name: digest(f)
            for f in (FIT, ENV, PCB, PADS, SPAR, Path(__file__), sc, step, *exports)
        },
    )
    OUT.mkdir(exist_ok=True)
    for f in (sc, step, *exports):
        (OUT / f.name).write_bytes(f.read_bytes())
    (OUT / "W1G-Tip.json").write_text(json.dumps(record, indent=2) + "\n")
    print(diameter, record["interference"])
    previews(sc)


if __name__ == "__main__":
    build()
