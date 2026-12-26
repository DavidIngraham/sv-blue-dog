"""SC-01 fit, bearing load transfer and passive flotation checks.

All dimensions entering this module come from the loaded design or a measured
body. Manufacturing gauges use mm. Hydrostatics uses SI, with positive pitch
bow down. Passing a geometric check does not qualify the loaded structure.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from . import production as cad, service_hull as hull, righting


def measured(label):
    """Read SolidCraft's independent, re-opened body measurements."""
    return json.loads((cad.WORK / (label + "-measured.json")).read_bytes())


def check_trial(a):
    """Require complete native pair checks, also on the sacrificial gauge assembly."""
    d = a.save(interference=True)
    collision = json.loads((cad.WORK / (a.name + "-operations.json")).read_bytes())[-1]
    if any(
        collision[key]
        for key in [
            "count",
            "truncated",
            "skipped_pairs",
            "pairs_not_checked",
            "budget_exceeded",
        ]
    ):
        raise ValueError(
            a.name
            + " tool or installation conflict "
            + str([(row["a"], row["b"]) for row in collision["interferences"]])
        )
    return dict(
        bodies=d["body_count"],
        checked=collision["checked"],
        candidatePairs=collision["pairs_candidate"],
        interferences=collision["count"],
    )


def fixed(name, exclude, tag):
    """Represent an actual intermediate service state without altering source files."""
    a = cad.Part(tag, cad.staged(name))
    names = [q["name"] for q in measured(name)["bodies"] if exclude(q["name"])]
    if not names:
        raise ValueError("No removable parts identified on " + name)
    a.add("solid.remove", name="Service state", bodies=names)
    a.save()


def service_paths(p):
    """Run vertical withdrawal gauges with real walls, stops, wiring and foam.

    The mounting tool reaches the wing through four opened service plugs.
    The steering cover and PV cassettes are removed first. The drive cases
    themselves are present for the socket access test, absent for the larger
    withdrawal gauges. These are discrete translational fits, not joint or
    bend-radius qualification of actual plugs and flexible leads.
    """
    f = p["frame"]

    def removed(label):
        return (
            any(
                s in label
                for s in (
                    "cassette",
                    "captured screw",
                    "lift bridge",
                    "flexible tail",
                    "solar disconnect",
                    " plug",
                    " seal",
                )
            )
            or label.startswith("Steering ")
            and (label.endswith(" cover") or label.endswith(" M3"))
        )

    fixed("Access", removed, "SocketAccess")
    a = cad.Part("ToolFit")
    for k in ["SocketAccess", "Backbone", "Drive-Wing", "Drive-Rudder", "Skin"]:
        a.add_part(cad.staged(k), k, [0, 0, 0])
    for end in ("wing", "helm"):
        z = 1000 * f[end + "FootZ"] + 9
        for x in (1000 * f[end + "MinX"] + 6, 1000 * f[end + "MaxX"] - 6):
            for side in (-1, 1):
                a.cyl(
                    f"{end} tool {x} {side}",
                    x,
                    side * (1000 * f[end + "HalfY"] - 6),
                    z,
                    1000 * f["toolM"],
                    160 - z,
                )
    tools = check_trial(a)
    fixed(
        "Access",
        lambda s: (
            removed(s)
            or s.endswith((" cover", " M3"))
            or s.startswith(("Wing tool", "Static gland"))
        ),
        "ServiceAccess",
    )
    fixed(
        "Service",
        lambda s: any(
            t in s
            for t in (
                "retention",
                "buckle",
                "WP7113",
                "Alert",
                "CMI",
                "Signal seal",
                "Indicator",
                "Flush",
            )
        ),
        "ServiceSupports",
    )
    fixed("Backbone", lambda s: s.endswith("M4 retention"), "ServiceBackbone")
    a = cad.Part("Withdrawal")
    for k in ["Skin", "ServiceSupports", "ServiceAccess", "ServiceBackbone"]:
        a.add_part(cad.staged(k), k, [0, 0, 0])

    def gauge(title, x0, x1, y0, y1, z):
        a.box(title, (x0, y0, z), (x1 - x0, y1 - y0, 180 - z))

    for side in ("Port", "Starboard"):
        pack = [
            v["bbox"] for v in measured("Pack")["bodies"] if v["name"].startswith(side)
        ]
        x, y, z = np.min([b["min"] for b in pack], axis=0)
        u, v, w = np.max([b["max"] for b in pack], axis=0)
        gauge(side + " half pack", x, u, y, v, z)
    for end in ("wing", "helm"):
        y = 1000 * f[end + "HalfY"]
        gauge(
            end + " drive",
            1000 * f[end + "MinX"],
            1000 * f[end + "MaxX"],
            -y,
            y,
            1000 * f[end + "FootZ"],
        )
    gauge("Future pump", -315, -195, 75, 135, 1000 * f["pumpFloorM"])
    gauge("Power", -311, -189, -75, 39, 9)
    gauge("Expansion", -310, -190, -119, -82, 9)
    gauge("Lab", -132.5, 22.5, -32, 32, p["C1"]["dryLabFloor"] * 1000)
    gauge("Navigation", 302, 402, -50, 50, 73)
    paths = check_trial(a)
    covers = {
        v.label: dict(clearMm=v.bounds(), captiveM3=len(list(v.screws())))
        for v in hull.openings(p)
    }
    return dict(
        toolFit=tools,
        withdrawal=paths,
        lids=covers,
        cassettePerSide=len(list(hull.lane_anchors())),
        toolDiameterMm=1000 * f["toolM"],
        plugCount=4,
        throughGland=2,
    )


def box(mesh):
    """Triangulate the six faces of a solid given opposite corners in mm."""
    x, X, y, Y, z, Z = mesh
    return righting.loft(
        np.array([[(x, y, h), (X, y, h), (X, Y, h), (x, Y, h)] for h in (z, Z)]) * 0.001
    )


def body_mesh(path, expected):
    """Load a single closed exterior and compare its signed mass to the native volume."""
    scene = trimesh.load_scene(path, group_material=False)
    (m,) = [s for s in scene.geometry.values() if abs(s.volume / expected - 1) < 0.006]
    m.merge_vertices(merge_norm=True)
    if not m.is_volume:
        raise ValueError("Non-volume " + path.name)
    return m.triangles * 0.001


def cells(p, step=0.7):
    """Cut isolated displacement shapes from the actual K1 construction.

    Remove the full independent navigation well and the wet stock opening.
    Leave the centre lab uncredited even if it stays dry. Vented cup and
    pin clearances are deducted by a separate conservative sensitivity.
    """
    ops = cad.history(cad.K1)[:12]
    w = p["C1"]
    segments = {}
    values = {}
    for name, x, key, span in [
        ("Afterpeak", -700, "endX", None),
        ("Steering", w["endX"] * 1000, "sternX", None),
        ("Bow", w["bowX"] * 1000, None, 700),
    ]:
        a = cad.Part("Volume" + name)
        a.commands = ops.copy()
        m = "Closed hull"
        end = span if key is None else 1000 * w[key]
        a.box(
            "Pressure boundaries", (x, -250, -120), (end - x, 500, 260), m, "intersect"
        )
        if name in ("Steering", "Bow"):
            # Preserve the full external cut as the conservative loss of
            # buoyancy in an isolated failure. Intact neighbours earn no
            # extra aperture credit when flooded components are removed.
            import copy

            raw = copy.deepcopy(a)
            raw.name = "Loss" + name
            record = raw.save()
            target = cad.WORK / (raw.name + ".obj")
            cad.invoke(
                "run", "--in", cad.staged(raw.name), "--out", target, "--chord", step
            )
            values[raw.name] = record["total"]["volume_mm3"] * 1e-6
            segments[raw.name] = body_mesh(target, values[raw.name] * 1e6)
        if name == "Bow":
            a.box("Uncredited well", (297, -55, 71), (110, 110, 58), m)
        if name == "Steering":
            a.cyl("Wet shaft", -520, 0, -103, 32, 96, m)
        out = a.save()
        values[name] = out["total"]["volume_mm3"] * 1e-6
        path = cad.WORK / ("Volume" + name + ".obj")
        cad.invoke("run", "--in", cad.staged(a.name), "--out", path, "--chord", step)
        segments[name] = body_mesh(path, values[name] * 1e6)
    native = cad.measure(cad.K1)
    file = cad.WORK / "Whole-displacement.obj"
    cad.invoke("run", "--in", cad.K1, "--out", file, "--chord", step)
    for ent in native["bodies"]:
        if ent["name"] in ["Ballast shoe", "Sealed blade", "Closed hull"]:
            key = ent["name"]
            values[key] = ent["volume_mm3"] * 1e-6
            segments[key] = body_mesh(file, values[key] * 1e6)
    for side, part, b in hull.flotation_boxes(p):
        key = side + " " + part
        segments[key] = box(b)
        values[key] = righting.Body(segments[key]).volume * 1000
    return segments, values


def sockets():
    """Pessimistically flood even the occupied socket envelopes in the blade.

    This is a strict upper loss estimate, not a manufactured leakage area.
    Account for the cups and the outboard sleeves in separate boxes. The
    key, bridge and retained pin are contained there and are not deducted
    a second time.
    """
    out = []
    for ent in measured("Backbone")["bodies"]:
        if ent["name"].endswith((" socket", " sleeve 0", " sleeve 1")):
            lo, hi = np.array(ent["bbox"]["min"]), np.array(ent["bbox"]["max"])
            if "sleeve" in ent["name"]:
                if hi[1] < 0:
                    hi[1] = -17.4
                else:
                    lo[1] = 17.4
            out.append(box(np.stack((lo, hi)).T.ravel())[:, ::-1])
    if len(out) != 12:
        raise ValueError("K1 sockets changed")
    return np.concatenate(out)


def capsules(p):
    """Triangulate uncompressed end-rounded shoulders in SI, independently of K1."""
    r = p["rails"]
    x, y, z = (
        r["centerXM"],
        0.19 + r["shellGapM"] + r["radiusM"],
        r["verticalM"] + r["toeM"],
    )
    a, b, t = r["radiusM"], r["verticalM"], r["straightM"] * 0.5
    angle = np.deg2rad(np.arange(-90, 91, 9))
    arc = np.deg2rad(np.arange(0, 360, 10))
    for sign in (-1, 1):
        stations = np.r_[angle[:11], angle[10:]]
        rings = []
        for i, f in enumerate(stations):
            u = x + (-t if i < 11 else t) + a * np.sin(f)
            rings.append(
                [
                    (
                        u,
                        sign * y + a * np.cos(f) * np.cos(k),
                        z + b * np.cos(f) * np.sin(k),
                    )
                    for k in arc
                ]
            )
        yield righting.loft(rings)


def flooding(p, segments, volume, loading, *, reef=False):
    """Bound damage with no buoyancy from flooded gear or any active pump.

    Use triangular closed displacement partitions and solve free trim and
    heel. Every variant uses the declared installation with all its weight,
    including the cases with no foam credit. The intact case does not add
    enclosed foam volume again. Negative surplus is a sink case and has
    no artificial waterplane. The searches do not establish uniqueness or
    dynamic recovery from an inverted angle.
    """
    from . import sea_geometry

    w = p["waterDensity"]
    mass = loading["massKg"]
    cg = np.array(loading["cgMm"]) * 0.001
    span = p["rails"]["reefSpanM" if reef else "referenceSpanM"]
    wet = p["C1"]["retainedWingWaterKg"]
    named = ("Afterpeak", "Steering", "Bow", "Sealed blade", "Ballast shoe")
    intact = [segments[k] for k in ("Closed hull", "Sealed blade", "Ballast shoe")]
    blocks = {
        side: np.vstack([ts for name, ts in segments.items() if name.startswith(side)])
        for side in ("Starboard", "Port")
    }
    water = (
        sum(righting.Body(t).volume for t in blocks.values())
        * p["frame"]["wetVolumeFraction"]
        * w
    )
    void = sockets()
    bodyweight = cg * mass
    sponge = (
        sum(
            [
                righting.Body(t).plane(np.array([0, 0, 1.0]))[0](1.0, True)[1]
                for t in blocks.values()
            ]
        )
        * w
        * p["frame"]["wetVolumeFraction"]
    )
    states = {}

    def survey(label, pieces, *, moist=False, retained=False, wide=False):
        water_kg = water * moist
        extra = wet * retained
        load = mass + water_kg + extra
        arm = (
            bodyweight
            + extra * np.array([p["mast"], 0, p["deck"] + span * 0.5])
            + sponge * moist
        ) / load
        b = righting.Body(*pieces)
        q = states[label] = dict(
            massKg=load,
            cgM=arm.tolist(),
            buoyantL=1000 * b.volume,
            surplusL=1000 * (b.volume - load / w),
        )
        if b.volume <= load / w:
            q["outcome"] = "insufficient total volume"
            return
        seeds = (
            list(righting.starts())
            if wide
            else [np.array([0.0, 0.0, 1.0]), np.array([0.0, 0.0, -1.0])]
            + [
                np.array(x, dtype=float)
                for x in [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)]
            ]
        )
        roots = righting.equilibria(b, load / w, arm, seeds)
        q["searchStarts"] = len(seeds)
        q["equilibria"] = roots
        stable = [r for r in roots if r["stable"]]
        q["stableInverted"] = any(r["tiltDeg"] > 90 for r in stable)
        if not stable or stable[0]["tiltDeg"] > 90:
            q["outcome"] = "no upright stable solution found"
            return
        eq = stable[0]
        up = np.array(eq["up"])
        q["outcome"] = "upright equilibrium found"
        q["freeboardMm"] = {
            name: float(np.dot(point, up) - 1000 * eq["levelM"])
            for name, point in {
                "stern": [-660, 0, 125],
                "bow": [660, 0, 125],
                "steeringLow": [-563.5, -45 * np.sign(up[1]), 125],
                "aftPanelLow": [-510, -123 * np.sign(up[1]), 125],
            }.items()
        }
        if wide:
            curve = {}
            for side in (1, -1):
                rows = []
                seed = None
                for angle in range(0, 181, 15):
                    try:
                        seed = righting.attitude(b, load / w, arm, side * angle, seed)
                        rows.append(
                            dict(
                                rollDeg=side * angle,
                                pitchDeg=seed["pitchDeg"],
                                restoringMm=1000 * side * seed["gzM"],
                            )
                        )
                    except ValueError:
                        rows.append(dict(rollDeg=side * angle, noStablePitch=True))
                        seed = None
                curve[str(side)] = rows
            q["curve"] = curve
        print(
            label,
            round(q["surplusL"], 3),
            round(q["freeboardMm"]["stern"], 2),
            q["stableInverted"],
            flush=True,
        )

    def endpoints(*lost):
        return [segments[k] for k in named if k not in lost] + (
            [] if "Sealed blade" in lost else [void]
        )

    exclusion = endpoints()
    both = list(blocks.values())
    survey("intact", intact, wide=True)
    survey("mainBare", exclusion)
    survey("main", exclusion + both, wide=True)
    survey("mainUptake", exclusion + both, moist=True)
    survey("mainWingWater", exclusion + both, moist=True, retained=True)
    for side in blocks:
        survey("mainOnly" + side, exclusion + [blocks[side]], moist=True)
    for key in named:
        survey("mainAnd" + key, endpoints(key) + both, moist=True)
        # Reversed face winding subtracts that pressure cell alone from
        # the complete shell. Do not add the reserved blocks in a dry bay.
        remaining = [segments["Closed hull"]]
        if key in ("Afterpeak", "Steering", "Bow"):
            remaining.append(segments.get("Loss" + key, segments[key])[:, ::-1])
        if key != "Sealed blade":
            remaining.extend((segments["Sealed blade"], void))
        if key != "Ballast shoe":
            remaining.append(segments["Ballast shoe"])
        survey("singleLost" + key, remaining)
    # Floated fixtures retain a possible inverted attractor. Do not
    # silently assume a water-filled wing in the stability conclusion.
    wing = sea_geometry.surface("Wing").copy()
    foot = wing[:, :, 2].min()
    wing[:, :, 2] = foot + (wing[:, :, 2] - foot) * (p["deck"] + span - foot) / (
        wing[:, :, 2].max() - foot
    )
    shoulders = list(capsules(p)) if reef else []
    survey("drySealedWing", intact + shoulders + [wing], wide=True)
    survey("mainSealedWing", exclusion + both + shoulders + [wing], wide=True)
    if reef:
        survey("mainShoulders", exclusion + both + shoulders, wide=True)
    return dict(
        socketLossL=-1000 * righting.Body(void).volume,
        foamUptakeKg=water,
        retainedWingKg=wet,
        nominalL=volume,
        states=states,
    )


def beam(span, h, shell, f, reaction):
    """Midspan point reaction on one bearing channel, no support fixity credit.

    Compare a 23 mm return on a 3 mm plate, open versus capped, and a
    conservative shear-flexibility sensitivity. The returns are continuous
    except at unloaded cable reliefs. End effects, eccentricity and damping
    are not implicitly covered. All numbers are N and mm.
    """
    t = 1000 * f["plateM"]
    b = 23 + t
    perimeter = h * t + 2 * 23 * t
    neutral = (h * t * t / 2 + 2 * 23 * t * (t + 11.5)) / perimeter
    open_i = (
        h * t**3 / 12
        + h * t * (neutral - t / 2) ** 2
        + 2 * (t * 23**3 / 12 + t * 23 * (neutral - t - 11.5) ** 2)
    )
    z_open = open_i / max(neutral, b - neutral)
    # Only the clear 20 mm between the walls earns added stiffness. Ignore
    # the wider corner lands and the bond film as structural material.
    plain_i = (h * b**3 - (h - 2 * t) * (b - 2 * t) ** 3) / 12
    width = b - 2 * t
    i = plain_i + 2 * hull.FACE_MM * width**3 / 12
    z = i / (b / 2)
    bend = reaction * span / 4
    face_area = 2 * (t + hull.FACE_MM) * width
    stress = bend / z
    young = f["glassModulusPa"] * 1e-6
    shear_g = young / (2 * 1.3)
    deflection = reaction * span**3 / (48 * young * i)
    shear = reaction * span / (4 * shear_g * 0.8 * face_area)
    unreinforced = (
        1000 * f["plateClearanceM"]
        + deflection * i / plain_i
        + shear * (t + hull.FACE_MM) / t
    )
    # Longitudinal transfer over one half of a new face (V Q/I). Report
    # the mean shear there independently of the end-joint transfer.
    q = (reaction / 2) * (hull.FACE_MM * (width / 2) ** 2 / 2) / i
    return dict(
        spanMm=span,
        heightMm=h,
        loadN=reaction,
        unclosedStressMPa=bend / z_open,
        unfacedStressMPa=bend * (b / 2) / plain_i,
        unfacedPeakShearMPa=0.75 * reaction / (2 * t * width),
        unfacedNominalTravelMm=unreinforced,
        halfFaceFlowNPerMm=q,
        halfFaceMeanMPa=q / (width / 2),
        stressMPa=stress,
        sectionModulusMm3=z,
        peakShearMPa=0.75 * reaction / face_area,
        bendingRatio=f["glassBendingPa"] * 1e-6 / stress,
        shearRatio=f["glassShearPa"] * 1e-6 / (0.75 * reaction / face_area),
        bendingMm=deflection,
        shearMm=shear,
        nominalTravelMm=deflection + shear + 1000 * f["plateClearanceM"],
        shimmedTravelMm=deflection + shear + shell,
    )


def facings():
    """Bill measured ring and resin stock separately from the relieved webs."""
    selected = [
        q
        for q in measured("Backbone")["bodies"]
        if q["name"].startswith(("Mast facing ", "Mast film "))
    ]
    stack = []
    for z, sign in hull.FACE_LEVELS:
        ring, film = [
            next(q for q in selected if q["name"] == f"Mast {s} {z}")
            for s in ("facing", "film")
        ]
        area = ring["volume_mm3"] / hull.FACE_MM
        if abs(area - film["volume_mm3"] / hull.BED_MM) > 0.001:
            raise ValueError("Cap and adhesive surfaces differ")
        stack.append(
            dict(
                zMm=z,
                sign=sign,
                areaMm2=area,
                ringG=ring["mass_g"],
                adhesiveG=film["mass_g"],
            )
        )
    return dict(
        rings=stack,
        sheetMm=hull.FACE_MM,
        beddingMm=hull.BED_MM,
        slotMm=hull.FACE_MM + hull.BED_MM + 0.10,
        addedG=sum(q["mass_g"] for q in selected),
        filmToleranceG=sum(q["adhesiveG"] for q in stack) * 0.05 / hull.BED_MM,
        optionalShimsG=16 * 10 * 24 * 0.10 * 8 / 1000,
    )


def lead_slot(f, reaction, width):
    """Check bending across the upper forward wiring recess.

    Use only the surviving outer web and two caps. Each of the matched
    lands must bear at y = +/-27.5. The recess lies between them, away
    from transverse shear when both transfer equal force. The second
    case shows how much a single misplaced contact would change that.
    """
    t = 1000 * f["plateM"]
    b = t + 23
    a = t + hull.FACE_MM
    # Wall and cap intervals along X (mm), omitting film stiffness.
    strips = [(b - t, b, 29 - 2 * t), (t, b, a), (t + 13.1, b, a)]
    xc = sum(h * (r * r - l * l) / 2 for l, r, h in strips) / sum(
        h * (r - l) for l, r, h in strips
    )
    inertia = sum(h * ((r - xc) ** 3 - (l - xc) ** 3) / 3 for l, r, h in strips)
    z = inertia / max(xc - t, b - xc)
    m = reaction * (width / 2 - 27.5) / 2
    stress = m / z
    return dict(
        sectionModulusMm3=z,
        matchedSeatsStressMPa=stress,
        matchedSeatsRatio=f["glassBendingPa"] * 1e-6 / stress,
        oneSeatStressMPa=stress * 2 * (width / 2 + 22.1) / width,
        oneSeatShearN=reaction * (width / 2 - 27.5) / width,
    )


def support(p, reactions):
    """Screen orthogonal journal loads and their simultaneous interaction.

    The drive's gear reaction is included only in the local seat envelope.
    The shell sees external reactions. The most highly loaded section of
    each member is checked separately. Diagonal travel and the reactions
    at a shared corner are maximized over headings in a quadrant.
    """
    f = p["frame"]
    d = p["limits"]
    t = 1000 * f["plateM"]
    L = 1000 * (f["wingMaxX"] - f["wingMinX"] + 2 * f["plateClearanceM"])
    W = 2000 * (f["wingHalfY"] + f["plateClearanceM"])
    results = {}
    for rig in ("Rig960", "Rig720"):
        table = reactions["rigs"][rig]
        by_case = {}
        for stage in ("service", "survival"):
            mesh = table[stage + " lower"]
            alt = table[stage + " upper"]
            data = {}
            for k, height in (("upper", 29), ("lower", 32)):
                load = max(r[k + "EnvelopeN"] for r in [mesh, alt])
                sides = {
                    axis: beam(span, height, 0.05, f, load)
                    for axis, span in [("broadside", L), ("foreAft", W)]
                }
                # Apply full reactions to the box paths, add header torsion
                # only at the ship attachment, not again at the gear teeth.
                corner = np.radians(np.arange(91))
                vx, vy = np.sin(corner), np.cos(corner)
                ds = sides["broadside"]["shimmedTravelMm"]
                dx = sides["foreAft"]["shimmedTravelMm"]
                travel = np.hypot(0.05 + (ds - 0.05) * vy, 0.05 + (dx - 0.05) * vx)
                e = 0.5 * load * (vx + vy)
                peak = float(max(e))
                c = max(mesh["torqueNm"], alt["torqueNm"])
                # Credit one shim only, even where a pair shares a face.
                seat = load / (10 * 24)
                seam = peak / (2 * (26 + height - 2 * t) * t)
                tab = 1000 * f["tabWidthM"]
                required_run = (
                    peak * d["brittleRatio"] / (2 * tab * f["wetBondPa"] * 1e-6)
                )
                # Two continuous faces, each with a 42 mm development
                # length at both sides of the corner. Series interfaces
                # do not double their capacity. The cap side (21.75 mm)
                # governs over the 22.9 mm transverse land.
                width = 70 - 1000 * (f["wingHalfY"] + f["plateClearanceM"]) - t - 0.1
                bonded = 2 * width * 42
                mean = peak / bonded
                ratio = f["wetBondPa"] * 1e-6 / mean
                data[k] = sides | dict(
                    sharedCornerN=peak,
                    cornerAngleDeg=int(np.argmax(e)),
                    maxShimmedTravelMm=float(max(travel)),
                    contactMPa=seat,
                    bearingRatio=f["glassBearingPa"] * 1e-6 / seat,
                    plainButtMPa=seam,
                    minimumDoubleTabRunMm=required_run,
                    thrustFaceContactMm=10,
                    singleShimContactMm2=240,
                    cornerLandsMm2=bonded,
                    meanBondMPa=mean,
                    wetBondRatio=ratio,
                    wetBondFractionRequired=d["brittleRatio"] / ratio,
                    wetBondTenPercentLostRatio=ratio * 0.90,
                    wetBondTwentyPercentLostRatio=ratio * 0.80,
                    transmissionTorqueNm=c,
                )
                if k == "upper":
                    data[k]["forwardLeadRecess"] = lead_slot(f, load, W)
            service = stage == "service"
            budget = [
                q["equalTravelM"] * 1000 if q.get("equalTravelM") else None
                for q in [mesh, alt]
            ]
            tr = max(v["maxShimmedTravelMm"] for v in data.values())
            case = dict(
                seats=data,
                travelBudgetMm=budget,
                residualTravelMm=[None if b is None else b - tr for b in budget],
            )
            if service:
                case["unsupportedModulusCase"] = budget[0] is None
            external = abs(mesh["forceN"]) + 1000 * abs(mesh["torqueNm"]) / W
            case["externalShearN"] = external
            case["externalMomentNm"] = mesh["momentNm"]
            case["equivalentKeelTieCoupleN"] = 1000 * abs(mesh["momentNm"]) / 200
            by_case[stage] = case
        results[rig] = by_case
    return results


def seals(p):
    """Check the water, temperature and screw loads individually per boundary.

    Pressure assumes blocked venting of ideal dry air in a rigid volume.
    Do not assign these temperatures to a battery, a failed cell, a steam
    transient or wave slam. The pressure envelope needs a separate battery
    vent/containment analysis. A bolt count is not a gasket seating proof.
    """
    f = p["frame"]
    rho = p["waterDensity"]
    g = p["limits"]["gravity"]
    hot = f["sealPressurePa"] * (f["sealHotK"] / f["sealReferenceK"] - 1)
    cold = f["sealPressurePa"] * (1 - f["sealColdK"] / f["sealReferenceK"])
    head = rho * g * f["invertedHeadM"]
    proof = f["inspectionMultiplier"] * (cold + head)
    lids = {}
    for h in hull.openings(p):
        dx = h.right - h.left
        dy = h.top - h.bottom
        area = (dx + 6.2) * (dy + 6.2)
        gasket = area - (dx + 0.8) * (dy + 0.8)
        count = len(list(h.screws()))
        spread = hot * f["inspectionMultiplier"] * area * 1e-6
        force = gasket * f["gasketForceMaxPa"] * 1e-6
        F = (force + spread) / count
        # Uniform pressure over a simple supported strip spanning the
        # short dimension, neglecting plate action and cutout factors.
        stress = 0.75 * proof * 1e-6 * (min(dx, dy) / (1000 * f["coverM"])) ** 2
        lids[h.label] = dict(
            areaMm2=area,
            minimumGasketN=gasket * f["gasketForceMinPa"] * 1e-6,
            maximumGasketN=force,
            proofOutwardN=spread,
            meanPerFastenerN=F,
            driverIndicativeNm=0.25 * 0.003 * F,
            supplierMaximumNm=f["screwMaxNm"],
            shortStripMPa=stress,
        )
    return dict(
        inwardKPa=(head + cold) * 0.001,
        outwardKPa=hot * 0.001,
        serviceWaterKPa=rho * g * f["dryHeadM"] * 0.001,
        invertedWaterKPa=head * 0.001,
        proofInwardKPa=proof * 0.001,
        proofOutwardKPa=f["inspectionMultiplier"] * hot * 0.001,
        lids=lids,
    )


def run(p, gauges):
    """Write a source-bound numerical result only after complete native gauge checks."""
    frame = cad.OUT / "structural.json"
    summary = cad.OUT / "Checks.json"
    ledger = json.loads(summary.read_bytes())
    results = json.loads(frame.read_bytes())
    if not all(
        gauges[k]["interferences"] == 0 and gauges[k]["bodies"] == gauges[k]["checked"]
        for k in ["toolFit", "withdrawal"]
    ):
        raise ValueError("Geometry test incomplete")
    surf, capacity = cells(p, 0.27)
    report = dict(
        runtime=ledger["runtime"],
        tool=ledger["tool"],
        release=False,
        source={
            f.relative_to(cad.ROOT).as_posix(): hashlib.sha256(
                f.read_bytes().replace(b"\r\n", b"\n")
            ).hexdigest()
            for f in [
                frame,
                summary,
                Path(__file__),
                Path(righting.__file__),
                cad.K1,
                cad.OUT / "Assembly-index.json",
            ]
        },
        support=support(p, results),
        facings=facings(),
        fit=gauges,
        pressure=seals(p),
        flotation={},
    )
    report["meshErrorL"] = {
        k: round(1000 * righting.Body(t).volume - capacity[k], 6)
        for k, t in surf.items()
    }
    for name, candidate in ledger["cases"].items():
        report["flotation"][name] = flooding(
            p, surf, capacity, candidate["withProvision"], reef=name == "SC01-storm"
        )
    cad.sim.loop.write(cad.OUT / "Service-checks.json", report)
    return report
