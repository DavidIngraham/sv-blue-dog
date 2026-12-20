"""R1 control, geometry, structural demand and debris-contact screen.

Compare the same H1 through-water speed, inflow, helm and retained obstruction
against three alternatives. The only installed design is the R1 assembly. The
two numerical controls do not install a fairing, bearing or redundant seals.
No software calculation establishes wet material resistance or weed release.
"""

import json
import math
from pathlib import Path

import numpy as np
from sysml_python import execution_session

from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis import sailing_loop
from tools.boat_analysis.science import science_model

from .rudder import FOLDER, LABELS, ROOT, WORK, digest, inputs, measure
from .rudder_flow import mesh, profile

K1 = ROOT / "projects/hull/cad/K1/K1.step"
RIVER = ROOT / "projects/sailing/src/river"
ARMS = ("reference", "swept", "guarded")
MOVING = (2, 3, 4, 6, 10, 11, 13)


@execution_session()
def setup():
    """Resolve the active pressure, motor protection and structural screening inputs."""
    p, provenance = inputs()
    model = science_model()

    def read(part, keys):
        return {key: float(model.eval(part + "." + key)) for key in keys.split()}

    s = read("BlueDogScienceBudget::helmPoint", "torqueNm reducedNm")
    s.update(
        read(
            "BlueDogScienceBudget::servoHardware",
            "phaseLimitA stopC derateC minC helmRatio frictionNm helmSealTrialNm lowerEfficiency commandA ratedA",
        )
    )
    s.update(
        read(
            "BlueDogScienceHull::structuralScreen",
            "yieldRatio ultimateRatio brittleRatio",
        )
    )
    s.update(read("BlueDogScienceBudget::fitControl", "rippleA"))
    s.update(read("BlueDogScienceHull::beatTrade", "stageEta planetStartFactor"))
    s["motorDragNm"] = analysis_values("BlueDogWormAssembly::LargerMotor")[
        "motorDragNm"
    ]
    s.update(read("BlueDogScienceHull::gorgeTrial", "weedAreaM2"))
    s.update(read("BlueDogChassis::allowance", "steeringKg"))
    # Use the same solver configuration as the installed hull replay. The
    # foil and stuck-weed controller in plant.rs remain independent of this
    # shape comparison. Sample their force model at explicit fixed states.
    config = analysis_values(sailing_loop.CONFIG)
    for key in ("foilLimit", "efficiency", "broadside"):
        s[key] = float(config[key])
    s["hinge"] = float(analysis_values(sailing_loop.POWER)["hinge"])
    return p, s, provenance


def leading(p, arm, depth):
    """Leading-edge x ahead of the stock, in mm at positive depth below blade top."""
    if (
        arm not in ARMS
        or np.any(np.asarray(depth) < 0)
        or np.any(np.asarray(depth) > p["span"])
    ):
        raise ValueError("Bad arm or depth")
    if arm == "reference":
        return np.zeros_like(depth, dtype=float) + p["chord"] / 2
    return p["rootLeadMm"] - np.interp(
        depth,
        [0, p["kneeDepthMm"], p["span"]],
        [0, p["kneeSetbackMm"], p["tipSetbackMm"]],
    )


def lever(p, arm, wet, cp):
    """Integrate a uniform pressure center exactly over the submerged blade strips."""
    if not (0 < wet <= 1 and 0 <= cp <= 1):
        raise ValueError("Invalid wetted fraction or chord station")
    start = (1 - wet) * p["span"]
    z = np.unique([start, max(start, p["kneeDepthMm"]), p["span"]])
    return float(
        np.trapezoid(leading(p, arm, z), z) / (p["span"] - start) - cp * p["chord"]
    )


def friction_limit(slope, helm, upflow):
    """Maximum static friction coefficient for sliding down one straight ramp.

    Unit flow has upward inclination upflow. Project it along the swept edge.
    This idealizes an isolated straight stem under a uniform tow with no wrap.
    A nonpositive ratio means the flow has no component toward the toe.
    """
    along = (slope * math.cos(helm) * math.cos(upflow) - math.sin(upflow)) / math.hypot(
        1, slope
    )
    return along / math.sqrt(max(1e-12, 1 - along * along))


def hull_z(triangles, x, y):
    """First K1 crossing from below in mm, by barycentric vertical ray intersection."""
    a = triangles[:, 0]
    d = triangles[:, 1] - a
    e = triangles[:, 2] - a
    det = d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]
    ok = np.abs(det) > 1e-10
    a, d, e, det = a[ok], d[ok], e[ok], det[ok]
    x0 = x - a[:, 0]
    y0 = y - a[:, 1]
    u = (x0 * e[:, 1] - y0 * e[:, 0]) / det
    v = (d[:, 0] * y0 - d[:, 1] * x0) / det
    hit = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
    if not hit.any():
        raise ValueError("Rudder axis outside hull")
    return float((a[:, 2] + u * d[:, 2] + v * e[:, 2])[hit].min())


def geometry(p, tol):
    """Check K1 skin, actual R1 guide edges and conservative whole-sweep envelopes."""
    hull = np.concatenate(list(mesh(K1, tol).values()))
    axis = p["stockX"]
    top = p["bladeTop"]
    shaft = hull_z(hull, axis, 0)
    parts = mesh(FOLDER / "R1.sc", tol)
    if set(parts) != set(LABELS):
        raise ValueError("Missing assembly solid")
    guide = parts[LABELS[5]].reshape(-1, 3)
    # The bonded guide top follows four body stations. Compare centerline and
    # both outer edges to K1, including the aft fillet over the hull opening.
    # Read the four sketch stations only. The tessellator also supplies
    # interior face vertices whose upper envelope is not the contact line.
    xg = axis + np.array([p["housingDiameterMm"] / 2 + 0.5, 40.0, 65.0, 90.0])
    zg = [guide[np.isclose(guide[:, 0], x), 2].max() for x in xg]
    local = hull[
        (hull[:, :, 0].max(1) >= min(xg))
        & (hull[:, :, 0].min(1) <= max(xg))
        & (hull[:, :, 1].min(1) <= 3)
        & (hull[:, :, 1].max(1) >= -3)
    ]
    gaps = [
        hull_z(local, x, y) - np.interp(x, xg, zg)
        for x in np.linspace(min(xg), max(xg), 151)
        for y in (-3, 0, 3)
    ]
    if min(gaps) <= 0:
        raise ValueError("Guide penetrates K1")
    for d in (
        10.123,
        p["kneeDepthMm"] - 0.12,
        p["kneeDepthMm"] + 0.12,
        p["span"] - 0.123,
    ):
        face = profile([parts[LABELS[i]] for i in (3, 4, 6, 10, 11)], top - d)
        front = axis + leading(p, "guarded", d)
        np.testing.assert_allclose(
            face.bounds,
            np.array(
                [
                    front - p["chord"],
                    -p["bladeThicknessMm"] / 2,
                    front,
                    p["bladeThicknessMm"] / 2,
                ]
            ),
            atol=0.01,
        )
    motion = {}
    for arm in ARMS:
        xhi = float(leading(p, arm, 0))
        xlo = float(leading(p, arm, p["span"]) - p["chord"])
        width = p["bladeThicknessMm"] / 2
        # Every swept point lies inside this box, even between sampled angles.
        aft = axis - math.hypot(xlo, width)
        fore = axis + math.hypot(xhi, width)
        side = max(abs(xlo), xhi) * math.sin(p["helmRad"]) + width
        near = hull[
            (hull[:, :, 0].min(1) <= fore)
            & (hull[:, :, 0].max(1) >= aft)
            & (hull[:, :, 1].min(1) <= side)
            & (hull[:, :, 1].max(1) >= -side)
        ]
        gap = float(near[:, :, 2].min() - top)
        if gap <= 0:
            raise ValueError("Unresolved rudder clearance")
        motion[arm] = dict(aftMm=aft, foreMm=fore, maxAbsYMm=side, hullAboveBladeMm=gap)

    # Rotationally invariant guard/blade clearance, including both hard-over limits.
    def bounds(i):
        section = parts[LABELS[i]].reshape(-1, 3)[:, 2]
        return section.min(), section.max()

    gap = float(bounds(1)[0] - bounds(2)[1])
    floor = float(bounds(0)[0] - bounds(11)[1])
    np.testing.assert_allclose([gap, floor], [p["guardGapMm"]] * 2, atol=0.001)
    return dict(
        chordMm=tol,
        stockExitZMm=shaft,
        exposedStockMm=shaft - top,
        guideBeddingMm=[min(gaps), max(gaps)],
        housingBondMm=(p["hullHoleMm"] - p["housingDiameterMm"]) / 2,
        gapMm=gap,
        pilotFloorMm=floor,
        rootCoverageMm=p["guardDiameterMm"] / 2
        - math.hypot(p["rootLeadMm"], p["bladeThicknessMm"] / 2),
        sweep=motion,
    )


def load(p, s, arm, speed, angle, wet=1.0, cp=0.25, weed=0.0, extra_seal_nm=0.0):
    """Quasi-steady force screen for local water speed, fixed helm and equal weed.

    Angles in radians. CL and CD follow plant.rs under axial flow. The retained
    weed patch adds drag and a separate 0.18 Nm motion penalty. Pressure arm
    sign distinguishes balancing from restoring torque. No pilot retuning.
    """
    if not (
        0 <= weed <= 1
        and math.isfinite(speed)
        and speed >= 0
        and abs(angle) <= p["helmRad"]
        and math.isfinite(extra_seal_nm)
        and extra_seal_nm >= 0
    ):
        raise ValueError("Invalid load case")
    length = lever(p, arm, wet, cp) * 0.001
    area = p["span"] * p["chord"] * 1e-6
    aspect = p["span"] / p["chord"]
    q = 0.5 * p["waterDensity"] * speed**2
    cl = min(s["foilLimit"], 2.2 * math.sin(2 * abs(angle)))
    cd = (
        0.012
        + cl * cl / (math.pi * s["efficiency"] * aspect)
        + s["broadside"] * math.sin(angle) ** 4
    )
    lift = q * area * wet * cl * (1 - 0.6 * weed)
    drag = q * area * wet * cd * (1 - 0.6 * weed)
    retained = q * s["weedAreaM2"] * weed
    # For parity with the plant the hinge estimate uses the aggregate
    # normal, including weeds. Yaw instead uses the simulated 30 mm offset.
    foil_normal = lift * math.cos(angle) + drag * abs(math.sin(angle))
    normal = foil_normal + retained * abs(math.sin(angle))
    hydraulic = normal * length
    direction = math.copysign(1, angle)
    demand = abs(hydraulic) + 0.18 * weed + (extra_seal_nm if arm == "guarded" else 0)
    # The simulator uses a gross-output ceiling. The motor-point calculations
    # already subtract the model's mechanical friction before the external load.
    nominal = min(s["torqueNm"], p["ratingNm"])
    reduced = min(s["reducedNm"], p["ratingNm"])
    return dict(
        arm=arm,
        speedMps=speed,
        helmDeg=math.degrees(angle),
        wet=wet,
        cp=cp,
        weed=weed,
        sealNm=extra_seal_nm,
        liftN=direction * lift,
        foilDragN=drag,
        weedDragN=retained,
        armMm=length * 1000,
        hingeNm=direction * hydraulic,
        demandNm=demand,
        nominalMarginNm=nominal - demand,
        reducedMarginNm=reduced - demand,
        yawNm=direction * (lift * (-p["stockX"] * 0.001) - foil_normal * length)
        + 0.03 * retained,
        resultantN=math.hypot(lift, drag + retained),
    )


def support(p, s, force, torque, bore_mm=0):
    """Minimum required shaft and journal strengths for an overhung free body.

    This is an intentionally conservative point-load transfer with two radial
    supports. Stress concentrations, impact pulses, axial retention, fatigue,
    adhesive peel and socket wall splitting require independent qualification.
    """
    diameter = p["stockDiameterMm"]
    if not 0 <= bore_mm < diameter or min(force, torque) < 0:
        raise ValueError("Bad stock case")
    pitch = p["upperJournalMm"] - p["lowerJournalMm"]
    overhang = p["lowerJournalMm"] - (p["bladeTop"] - 0.5 * p["span"])
    if not pitch > 0 or not overhang > 0:
        raise ValueError("Bad journal order or overhang")
    top = force * overhang / pitch
    bottom = force + top
    modulus = math.pi * (diameter**4 - bore_mm**4) / (32 * diameter)
    bend = force * overhang / modulus
    shear = torque * 1000 / (2 * modulus)
    equiv = math.hypot(bend, math.sqrt(3) * shear)
    return dict(
        forceN=force,
        torqueNm=torque,
        boreMm=bore_mm,
        bendMPa=bend,
        torsionMPa=shear,
        vonMisesMPa=equiv,
        minYieldMPa=equiv * s["yieldRatio"],
        minUltimateMPa=equiv * s["ultimateRatio"],
        upperReactionN=top,
        lowerReactionN=bottom,
        minBearingMPa=bottom / (diameter * 10) * s["brittleRatio"],
        minBondShearMPa=s["brittleRatio"]
        * 2000
        * torque
        / (math.pi * diameter**2 * p["embedMm"]),
        stockG=math.pi
        * (diameter**2 - bore_mm**2)
        / 4
        * (p["stockTopMm"] - p["bladeTop"] + p["embedMm"])
        * p["stockKgM3"]
        * 1e-6,
    )


def helm_margin(
    p, s, speed, angle, temp_c, wet, weed, *, progress=True, current_ok=True
):
    """Conservative R1 screen using measured-progress and thermal vetoes.

    Screen both pressure stations and both torque signs. Never feed forward
    the old balancing direction. The return value is external torque margin
    in Nm, or None when motion cannot be requested. It gives no authority.
    """
    if (
        not current_ok
        or not progress
        or temp_c is None
        or not s["minC"] <= temp_c < s["stopC"]
        or speed is None
        or wet is None
        or weed is None
    ):
        return None
    factor = min(1.0, (s["stopC"] - temp_c) / (s["stopC"] - s["derateC"]))
    # Static RMS can bind before the peak command. Cap gross transmitted
    # torque first, then charge the largest reflected start drag. This
    # screens both efficiency endpoints without claiming a running rate.
    rms = math.sqrt(max(0, s["ratedA"] ** 2 - s["rippleA"] ** 2))
    factor = min(factor, rms / s["commandA"])
    start = s["planetStartFactor"]
    available = (s["reducedNm"] + s["frictionNm"]) * factor * start
    reflected = (
        s["helmRatio"]
        * s["motorDragNm"]
        * start
        * max(s["stageEta"] ** 3, s["lowerEfficiency"])
    )
    worst = max(
        load(p, s, "guarded", speed, angle, wet, cp, weed, s["helmSealTrialNm"])[
            "demandNm"
        ]
        for cp in (0.25, 0.35)
    )
    return min(available, p["ratingNm"]) - reflected - s["frictionNm"] - worst


def compare(p, s, azimuth, g):
    """Keep a fully wet control and isolate the two effects of the proposed assembly."""
    slopes = (
        p["kneeSetbackMm"] / p["kneeDepthMm"],
        (p["tipSetbackMm"] - p["kneeSetbackMm"]) / (p["span"] - p["kneeDepthMm"]),
    )
    sliding = [
        dict(
            ramp=ramp,
            helmDeg=math.degrees(h),
            upDeg=up,
            mu=friction_limit(k, h, math.radians(up)),
        )
        for ramp, k in zip(["vertical", "upper", "lower"], [0, *slopes], strict=True)
        for h in [0.0, p["helmRad"]]
        for up in [-10, 0, 10]
    ]
    loads = [
        load(p, s, arm, v, angle, wet, cp, weed, seal)
        for arm in ARMS
        for v in [1, 1.5, 2, 2.5, 3]
        for angle in azimuth
        for wet in [1, 0.5]
        for cp in [0.25, 0.35]
        for weed in [0.0, 1.0]
        for seal in [0.0, s["helmSealTrialNm"]]
    ]
    # Match pressure, not a guessed probability of successful weed shedding.
    # Rectangular widths bound additional guard area. The actual nose guide
    # sits inside the frontal silhouette except at oblique inflows.
    exposed = g["exposedStockMm"]
    bare = p["stockDiameterMm"] * exposed
    rotor_height = 4.5 - p["bondMm"]
    height = rotor_height + 3
    guarded = height * p["guardDiameterMm"] + p["housingDiameterMm"] * (
        exposed - height
    )
    extra = (guarded - bare) * 1e-6
    envelope = [
        dict(
            speedMps=v,
            cd=cd,
            additionalAreaM2=extra,
            addedDragN=0.5 * p["waterDensity"] * v * v * extra * cd,
            addedTowW=0.5 * p["waterDensity"] * v**3 * extra * cd,
        )
        for v in (1.0, 1.5, 2.0, 2.5, 3.0)
        for cd in (0.4, 1.2)
    ]
    supports = [
        support(p, s, case["resultantN"], abs(case["hingeNm"]), bore)
        for case in (load(p, s, "guarded", v, p["helmRad"]) for v in (1.5, 2.0, 3.0))
        for bore in (0.0, 6.0, 8.0)
    ]
    governor = [
        dict(
            speedMps=v,
            helmDeg=math.degrees(a),
            tempC=t,
            weed=w,
            wet=h,
            marginNm=helm_margin(p, s, v, a, t, h, w),
        )
        for v in (1.0, 1.5, 2.0)
        for a in azimuth
        for t in (40.0, 55.0, s["stopC"])
        for w in (0.0, 1.0)
        for h in (0.5, 1.0)
    ]
    return dict(
        sliding=sliding, loads=loads, drag=envelope, support=supports, governor=governor
    )


def evaluate():
    """Run on the selected design, record runtime and source, preserve failed cases."""
    p, s, provenance = setup()
    WORK.mkdir(parents=True, exist_ok=True)
    if not math.isclose(s["hinge"], 0.25):
        raise ValueError("Pressure policy changed")
    readings = measure(FOLDER / "R1.sc")["bodies"]
    byname = {b["name"]: b for b in readings}
    if set(byname) != set(LABELS):
        raise ValueError("Unmatched R1 bill of materials")

    def mass(indices):
        return sum(byname[LABELS[i]]["mass_g"] for i in indices)

    weight = mass(range(len(LABELS)))
    mass_state = dict(
        totalG=weight,
        movingG=mass(MOVING),
        stationaryG=weight - mass(MOVING),
        plateAndBondG=mass([3, 4, 10, 11]),
        excessVsSteeringG=weight - 1000 * s["steeringKg"],
    )
    g = [geometry(p, tol) for tol in (0.20, 0.08)]
    azimuth = [math.radians(6), math.radians(12), p["helmRad"]]
    results = compare(p, s, azimuth, g[-1])
    files = [
        Path(__file__),
        Path(__file__).with_name("rudder.py"),
        Path(__file__).with_name("rudder_flow.py"),
        RIVER / "plant.rs",
        RIVER / "dynamic.rs",
        RIVER / "worm.rs",
        ROOT / "projects/servo/firmware/src/lib.rs",
        K1,
        FOLDER / "BOM.csv",
        FOLDER / "R1.sc",
        FOLDER / "R1.step",
        ROOT / "models/configurations/sailing-loop.sysml",
        ROOT / "models/configurations/operating-environment.sysml",
        ROOT / "models/configurations/wave-monitoring.sysml",
        ROOT / "models/analyses/sizing.sysml",
        ROOT / "models/verification-system/worm-assembly.sysml",
    ]
    result = dict(
        inputs=p,
        config=s,
        provenance=provenance,
        geometry=g,
        mass=mass_state,
        files={f.relative_to(ROOT).as_posix(): digest(f) for f in files},
        **results,
    )
    (WORK / "study.json").write_text(
        json.dumps(result, indent=2, allow_nan=False), encoding="utf8"
    )
    print(json.dumps(dict(config=s, mass=mass_state, geometry=g[-1]), indent=2))


if __name__ == "__main__":
    evaluate()
