"""Beam finite elements and local load-path demands for SC-028.

Units are SI at this boundary. A single linear beam represents the unspliced
catalog tube with no stiffness credit for X sheets, skins, jacket or laminate. Distributed
lateral loads are constant within elements, point loads act at explicit
nodes. Positive displacement and torque follow the applied loads. Reactions
are support forces ON the beam, not loads ON the hull. No material strength
or fatigue data are assumed.
"""

from math import pi, hypot, sqrt, cos, radians
from tools.boat_analysis.geometry.chassis import measure
from tools.boat_analysis.model.runtime import ROOT
import numpy as np
from scipy.linalg import solve

from tools.boat_analysis.geometry import keel

FIELDS = """gravity airDensity broadsideCn serviceWindMps stormWindMps serviceG survivalG
chordOffset contactBandM bearingPitchM lowerModulusPa upperModulusPa shearModulusPa
deflectionFraction serviceRatio yieldRatio ultimateRatio instabilityRatio brittleRatio
damageLimit sleeveOuterM sleeveInnerM sleeveLengthM sleeveStartM sleeveModulusPa sleeveKgM3""".split()


def configuration(model):
    """Load allowances, support coordinates and K1 ballast geometry in SI."""
    p = {
        k: float(model.eval("BlueDogScienceHull::structuralScreen." + k))
        for k in FIELDS
    }
    p.update(
        {
            k: float(model.eval("BlueDogScienceHull::productionFit." + k))
            for k in ["lowerBearingZ", "upperBearingZ", "mastJournalM"]
        }
    )
    if not np.isclose(p["upperBearingZ"] - p["lowerBearingZ"], p["bearingPitchM"]):
        raise ValueError("Structural reference misses a production bearing")
    prefix = "BlueDogScienceBudget::servoHardware."
    p.update(
        {
            k: float(model.eval(prefix + k))
            for k in ["moduleMm", "wheelTeeth", "faceMm", "pressureDeg"]
        }
    )
    p["driveSource"] = model.eval(prefix + "wingSource")
    driven = measure(ROOT / p["driveSource"])["bodies"]
    wheel = next(b for b in driven if b["name"] == "SW-02 Mast wheel")
    z0, z1 = (wheel["bbox"][k][2] for k in ("min", "max"))
    if not np.isclose(z1 - z0, p["faceMm"]):
        raise ValueError("S1 gear face differs from model")
    p["driveZ"] = (z0 + z1) * 0.0005
    vessel, _, result, fit, _ = keel.inputs()
    cg = keel.core(vessel, result, fit)["cgMm"]
    k = {n: fit[n] * 0.001 for n in keel.LENGTHS}
    k.update(kg=vessel["ballastKg"], x=cg[0] * 0.001, z=cg[2] * 0.001)
    p.update(rigKg=vessel["rigKg"], ballast=k)
    return p


def beam(nodes, *, ei, gj, supports, drive, distributed, points):
    """Solve a pinned-pair Euler–Bernoulli beam and Saint-Venant torsion.

    Per-node DOFs are sway [m], rotation [rad] and twist [rad]. The two
    transverse bearings transmit forces but no applied moments. The coupling
    at the spur wheel centerline reacts all torsion. Distributed is one row of
    force [N/m], couple [Nm/m] per element. Points are (node, N, Nm).
    """
    z = np.asarray(nodes, dtype=float)
    n = len(z)
    loads = np.asarray(distributed, dtype=float)
    stiffness = np.broadcast_to(np.asarray(ei, dtype=float), (n - 1,))
    if not (
        n >= 3
        and np.isfinite(stiffness).all()
        and np.all(stiffness > 0)
        and gj > 0
        and supports[0] < supports[1]
        and np.all(np.diff(z) > 0)
        and loads.shape == (n - 1, 2)
        and np.isfinite(loads).all()
    ):
        raise ValueError("Invalid span, supports, section or loads")
    if not (0 <= supports[0] < supports[1] < n and 0 <= drive < n):
        raise ValueError("Missing support or drive")
    K = np.zeros((3 * n, 3 * n))
    f = np.zeros(3 * n)
    for e, L in enumerate(np.diff(z)):
        ix = np.array([0, 1, 3, 4]) + 3 * e
        torsion = np.array([2, 5]) + 3 * e
        K[np.ix_(ix, ix)] += (
            stiffness[e]
            / L**3
            * np.array(
                [
                    [12, 6 * L, -12, 6 * L],
                    [6 * L, 4 * L**2, -6 * L, 2 * L**2],
                    [-12, -6 * L, 12, -6 * L],
                    [6 * L, 2 * L**2, -6 * L, 4 * L**2],
                ]
            )
        )
        K[np.ix_(torsion, torsion)] += gj / L * np.array([[1, -1], [-1, 1]])
        q, m = loads[e]
        f[ix] += q * L * np.array([0.5, L / 12, 0.5, -L / 12])
        f[torsion] += m * L / 2
    for i, force, torque in points:
        f[3 * i] += force
        f[3 * i + 2] += torque
    fixed = [3 * supports[0], 3 * supports[1], 3 * drive + 2]
    free = np.setdiff1d(np.arange(3 * n), fixed)
    u = np.zeros_like(f)
    # Diagonal scaling balances translation and rotation for short bearing gaps.
    block = K[np.ix_(free, free)]
    scale = 1 / np.sqrt(block.diagonal())
    u[free] = scale * solve(
        scale[:, None] * block * scale[None, :], scale * f[free], assume_a="pos"
    )
    reactions = (K @ u - f)[fixed]
    # Independent static reactions from the continuous load resultants.
    a, b = z[list(supports)]
    segment_force = loads[:, 0] * np.diff(z)
    total = float(segment_force.sum() + sum(row[1] for row in points))
    moment = float(
        segment_force @ ((z[1:] + z[:-1]) * 0.5 - a)
        + sum((z[i] - a) * p for i, p, _ in points)
    )
    torque = float(loads[:, 1] @ np.diff(z) + sum(row[2] for row in points))
    rb = -moment / (b - a)
    exact = np.array([-total - rb, rb, -torque])
    residual = np.linalg.norm(reactions - exact, np.inf) / max(
        1, np.linalg.norm(exact, np.inf)
    )
    if residual > 2e-6:
        raise ValueError(f"Beam equilibrium failed by {residual:.4g}")
    # Recover section moments from one-sided equilibrium, including the
    # short tube overhang below the first bearing. Check all load stations.
    actions = [(z[i], force) for i, force, _ in points] + [(a, exact[0]), (b, exact[1])]
    mids = (z[1:] + z[:-1]) * 0.5
    moments = [
        sum(max(pos - u0, 0) * load for pos, load in actions)
        + segment_force @ np.maximum(0, mids - u0)
        for u0 in z
    ]
    critical = np.argmax(np.abs(moments))
    return dict(
        tipM=u[-3],
        slopeRad=u[-2],
        twistRad=u[-1],
        forceN=total,
        momentNm=abs(moments[critical]),
        criticalZ=z[critical],
        torqueNm=torque,
        lowerN=reactions[0],
        upperN=reactions[1],
        driveNm=reactions[2],
        equilibriumRelative=residual,
        elements=n - 1,
    )


def head(data, solids):
    """Separate the 65.75 mm continuous top tube from the actual head mass."""
    d = data["dims"]
    r = data["material"]
    bodies = solids["bodies"]
    tube = next(b for b in bodies if b["name"] == "Wing spar end")
    z0 = tube["bbox"]["min"][2]
    length = tube["bbox"]["max"][2] - z0
    if not np.isclose(length, d["Overlap"] + 1000 * r["projectionM"]) or not np.isclose(
        tube["mass_g"], length * r["linearKgM"], rtol=1e-5
    ):
        raise ValueError("W1G needs the same materialized spar continuation")
    pieces = [b for b in bodies if b is not tube]
    mass = sum(b["mass_g"] for b in pieces)
    cg = sum(b["mass_g"] * np.asarray(b["center_of_mass"]) for b in pieces) / mass
    box = np.array([[b["bbox"]["min"], b["bbox"]["max"]] for b in pieces])
    extent = box[:, 1, :].max(axis=0) - box[:, 0, :].min(axis=0)
    insert = next(b for b in bodies if b["name"] == "Spar insert")
    return dict(
        insertStartM=0.001 * insert["bbox"]["min"][2],
        insertDiameterM=0.001 * (insert["bbox"]["max"][0] - insert["bbox"]["min"][0]),
        kg=mass * 0.001,
        datumFromTopM=(-z0 - d["Overlap"]) * 0.001,
        centerM=(cg * 0.001).tolist(),
        boxM=(extent * 0.001).tolist(),
        tubeKg=tube["mass_g"] * 0.001,
    )


def radio(data, solids):
    """Weigh the rotating tray and compare it with the allocated assembly bound."""
    bodies = solids["bodies"]
    mass = sum(b["mass_g"] for b in bodies)
    kg = mass * 0.001
    if not (0 < kg <= data["material"]["radioKg"]):
        raise ValueError("Radio mass absent or allowance exceeded")
    center = sum(b["mass_g"] * np.asarray(b["center_of_mass"]) for b in bodies) / mass
    return dict(
        kg=kg,
        centerM=(0.001 * center).tolist(),
        count=len(bodies),
        contingencyKg=data["material"]["radioKg"] - kg,
    )


def bending(data, g, h, p, *, modulus, wind, acceleration, subdivisions, sleeve=False):
    """Apply aerodynamic broadside and simultaneous transverse inertial loads.

    Use a full rectangular envelope for the head. Concentrate the residual
    fitting allowance at the spar tip. The aerodynamic moment arm sensitivity
    is measured from the mast. Each distributed mass appears exactly once.
    """
    d = data["dims"]
    r = data["material"]
    a = p["lowerBearingZ"]
    b = p["upperBearingZ"]
    drive = p["driveZ"]
    lo = g["parts"]["Wing wrap"]["boundsMm"][2] * 0.001
    hi = g["parts"]["Wing wrap"]["boundsMm"][5] * 0.001
    tip = g["tubeCutMm"] * 0.001
    head_z = hi + h["datumFromTopM"] + h["centerM"][2]
    chord = d["Chord"] * 0.001
    od = r["outerM"]
    bore = r["innerM"]
    area = pi * (od**2 - bore**2) / 4
    second = pi * (od**4 - bore**4) / 64
    q = 0.5 * p["airDensity"] * p["broadsideCn"] * wind**2
    arm = chord * p["chordOffset"]
    inertial = acceleration * p["gravity"]
    wing_kg = g["kg"] - g["parts"]["Spar"]["kg"]
    # Spread the shell and X infill over the airfoil. A self-equilibrating
    # end pair preserves the exact first mass moment of asymmetrical cuts,
    # harness and folded wire. Give no stiffness credit to the print.
    feed_z = (hi + lo) * 0.5
    radio = data["radioCad"]["centerM"]
    radio_z = feed_z + radio[2]
    mast_x = d["MastX"] * 0.001
    radio_arm = hypot(radio[0] - mast_x, radio[1])
    wings = [v for name, v in g["parts"].items() if name != "Spar"]
    couple = (
        sum(v["kg"] * (v["cgMm"][2] * 0.001 - feed_z) for v in wings)
        * inertial
        / (hi - lo)
    )
    # Sum radial first moments for a conservative transverse inertia envelope.
    eccentric = sum(
        v["kg"] * hypot(v["cgMm"][0] * 0.001 - mast_x, v["cgMm"][1] * 0.001)
        for v in wings
    )
    wing_line = q * chord + wing_kg * inertial / (hi - lo)
    torque_line = q * chord * arm + inertial * eccentric / (hi - lo)
    tube_line = r["linearKgM"] * inertial
    head_drag = q * h["boxM"][0] * h["boxM"][2]
    if not (0 < a < drive < b < lo < radio_z < hi < head_z < tip):
        raise ValueError("Head and bearing load stations no longer lie on the mast")
    extra_start = p["sleeveStartM"]
    extra_end = extra_start + p["sleeveLengthM"]
    extra_od = p["sleeveOuterM"]
    extra_id = p["sleeveInnerM"]
    extra_stiffness = extra_line = 0.0
    stations = []
    if sleeve:
        if not (
            0 <= extra_start <= a < drive < b < extra_end < hi
            and 0 < extra_id < extra_od < bore
        ):
            raise ValueError("Sleeve does not cover supports or fit the parent")
        if extra_end >= hi + h["datumFromTopM"] + h["insertStartM"]:
            raise ValueError("Sleeve conflicts with W1G insert")
        stations = [extra_start, extra_end]
        extra_stiffness = pi * p["sleeveModulusPa"] * (extra_od**4 - extra_id**4) / 64
        extra_line = (
            pi
            / 4
            * (
                (extra_od**2 - extra_id**2) * p["sleeveKgM3"]
                + (bore**2 - extra_od**2) * r["adhesiveKgM3"]
            )
        )
    nodes = np.unique(
        np.r_[
            0,
            a,
            b,
            drive,
            np.linspace(lo, radio_z, subdivisions // 2 + 1),
            np.linspace(radio_z, hi, subdivisions // 2 + 1),
            head_z,
            tip,
            stations,
        ]
    )

    def index(z):
        return int(np.searchsorted(nodes, z))

    points = [
        (
            index(head_z),
            head_drag + h["kg"] * inertial,
            head_drag * arm + h["kg"] * inertial * abs(h["centerM"][0]),
        ),
        (index(tip), r["extrasKg"] * inertial, 0.0),
        (index(lo), -couple, 0.0),
        (index(hi), couple, 0.0),
        (
            index(radio_z),
            r["radioKg"] * inertial,
            r["radioKg"] * inertial * radio_arm,
        ),
    ]
    # If the drive holds fully, its pinion contact also bends the output.
    # Align the total mesh force with the gust to screen peak upper demand.
    # Check the opposite sign independently for the other bearing below.
    mesh_force = (torque_line * (hi - lo) + sum(t for _, _, t in points)) / (
        0.0005 * p["moduleMm"] * p["wheelTeeth"] * cos(radians(p["pressureDeg"]))
    )
    points.append((index(drive), mesh_force, 0.0))
    lengths = np.diff(nodes)
    onfoil = (nodes[:-1] >= lo) & (nodes[1:] <= hi)
    onsleeve = (nodes[:-1] >= extra_start) & (nodes[1:] <= extra_end)
    stiffness = modulus * second + onsleeve * extra_stiffness
    loads = np.column_stack(
        (
            tube_line + onfoil * wing_line + onsleeve * extra_line * inertial,
            onfoil * torque_line,
        )
    )
    result = beam(
        nodes,
        ei=stiffness,
        gj=p["shearModulusPa"] * 2 * second,
        supports=(index(a), index(b)),
        drive=index(drive),
        distributed=loads,
        points=points,
    )

    # Euler–Bernoulli and torsion have closed-form nodal solutions here.
    # Independent virtual work: unit transverse force at the tip, integrated
    # against the applied moment diagram on each constant-load interval.
    def moments(x):
        value = (
            tube_line * (tip - x) ** 2
            + wing_line * (np.maximum(0, hi - x) ** 2 - np.maximum(0, lo - x) ** 2)
        ) / 2
        value += (
            extra_line
            * inertial
            * (np.maximum(0, extra_end - x) ** 2 - np.maximum(0, extra_start - x) ** 2)
            / 2
        )
        value += sum(np.maximum(0, nodes[i] - x) * load for i, load, _ in points)
        # Recover reactions from continuous loads only.
        rb = -(
            (
                extra_line
                * inertial
                * (extra_end - extra_start)
                * ((extra_end + extra_start) / 2 - a)
                + tube_line * tip * (tip / 2 - a)
                + wing_line * (hi - lo) * ((hi + lo) / 2 - a)
                + sum((nodes[i] - a) * load for i, load, _ in points)
            )
            / (b - a)
        )
        value += np.maximum(0, b - x) * rb
        return np.where(
            x < a,
            0.5 * tube_line * x * x
            + 0.5 * extra_line * inertial * np.maximum(x - extra_start, 0) ** 2,
            value,
        )

    x = nodes[:-1, None] + lengths[:, None] * np.array(
        [0.5 - 0.5 / sqrt(3), 0.5 + 0.5 / sqrt(3)]
    )
    virtual = np.where(
        x <= a, 0.0, np.where(x < b, (x - a) * (tip - b) / (b - a), tip - x)
    )
    analytical = (
        np.sum(lengths[:, None] * virtual * moments(x) / stiffness[:, None]) / 2
    )
    twist = (
        torque_line * (hi - lo) * ((hi + lo) / 2 - drive)
        + sum((nodes[i] - drive) * m for i, _, m in points)
    ) / (p["shearModulusPa"] * 2 * second)
    if not np.allclose(
        [result["tipM"], result["twistRad"]], [analytical, twist], rtol=2e-6, atol=1e-9
    ):
        raise ValueError("Independent virtual-work check failed")
    normal = result["momentNm"] * od / (2 * second)
    shear = result["torqueNm"] * od / (4 * second)
    lower_peak = abs(
        result["lowerN"] + mesh_force * (b - drive) / (b - a)
    ) + mesh_force * (b - drive) / (b - a)
    upper_peak = abs(
        result["upperN"] + mesh_force * (drive - a) / (b - a)
    ) + mesh_force * (drive - a) / (b - a)
    bearing = max(lower_peak, upper_peak) / (p["mastJournalM"] * p["contactBandM"])
    # Nominal uniform interface stress. No shear-lag or edge-peel credit.
    bond = hypot(wing_line, 2 * torque_line / od) / (pi * od)
    span = hi - d["DeckZ"] * 0.001
    assembled = g["kg"] + h["kg"] + h["tubeKg"] + r["extrasKg"]
    if not np.isclose(
        wing_kg + tip * r["linearKgM"] + h["kg"] + r["extrasKg"], assembled
    ):
        raise ValueError("Double-counted or missing tube")
    z_moment = (
        sum(b["kg"] * b["cgMm"][2] * 0.001 for b in g["parts"].values())
        + h["kg"] * head_z
        + h["tubeKg"] * (tip + g["parts"]["Spar"]["boundsMm"][5] * 0.001) * 0.5
        + r["extrasKg"] * tip
    )
    added = extra_line * (extra_end - extra_start)
    assembled += added + r["radioKg"]
    z_moment += r["radioKg"] * radio_z
    z_moment += added * (extra_end + extra_start) * 0.5
    # A geometric strength screen only. Glass laminate is direction dependent.
    axial = assembled * p["gravity"] / area
    principal = (normal + axial) / 2 + hypot((normal + axial) / 2, shear)
    limit = span * p["deflectionFraction"]
    # Equal radial compliance at the two bearings is added as a rigid-line
    # extrapolation. The bearings move in opposite directions under bending.
    budget = limit - result["tipM"]
    w0 = (tip - b) / (b - a)
    w1 = (tip - a) / (b - a)
    bearing_k = (lower_peak * w0 + upper_peak * w1) / budget if budget > 0 else None
    displacement = budget / (w0 + w1) if budget > 0 else None
    return result | dict(
        driveMeshN=mesh_force,
        upperEnvelopeN=upper_peak,
        lowerEnvelopeN=lower_peak,
        radioZ=radio_z,
        jointBudgetM=budget,
        minimumEqualBearingNM=bearing_k,
        equalTravelM=displacement,
        cgZM=z_moment / assembled,
        insertGapM=hi + h["datumFromTopM"] + h["insertStartM"] - extra_end
        if sleeve
        else None,
        extraKg=added,
        extraEiNm2=extra_stiffness,
        analyticTipM=analytical,
        analyticTwistRad=twist,
        modulusPa=modulus,
        windMps=wind,
        lateralG=acceleration,
        assembledKg=assembled,
        rigAllowanceKg=p["rigKg"],
        sagLimitM=limit,
        sagRatio=result["tipM"] / limit,
        modulusForLimitPa=None if sleeve else modulus * result["tipM"] / limit,
        headDragN=head_drag,
        bendingPa=normal,
        shearPa=shear,
        principalPa=principal,
        projectedBearingPa=bearing,
        averageBondPa=bond,
        requiredPrincipalPa=principal * p["brittleRatio"],
        requiredShearPa=shear * p["brittleRatio"],
        requiredBearingPa=bearing * p["brittleRatio"],
        requiredAverageBondPa=bond * p["brittleRatio"],
    )


def ballast(p, factor):
    """Bound opposed-face bearing, transverse lock shear and edge breakout for K1.

    Each key separately takes the entire ballast core. Apply lateral load and a
    separate axial retention envelope, each at the indicated acceleration. The
    hollow box section excludes any local reinforcement. No claim is made for
    fastener preload, sleeve load spreading or the socket-to-web attachment.
    """
    k = p["ballast"]
    a, b, t = k["keyLength"], k["keyWidth"], k["wall"]
    pin, bushing = k["pin"], k["sleeve"]
    band = p["contactBandM"]
    force = k["kg"] * p["gravity"] * factor
    if not (0 < pin < k["bore"] < bushing < min(a, b) - 2 * t):
        raise ValueError("Invalid ballast key stack")
    area = a * b - (a - 2 * t) * (b - 2 * t)
    zx = (a * b**3 - (a - 2 * t) * (b - 2 * t) ** 3) / (6 * b)
    zy = (b * a**3 - (b - 2 * t) * (a - 2 * t) ** 3) / (6 * a)
    rows = []
    for root, sign in [("root", -1), ("shoe", 1)]:
        depth = k[root + "Engagement"]
        z = k[root + "Z"]
        if depth <= max(2 * band, bushing):
            raise ValueError("Insufficient engagement for bearing bands")
        edge = (depth - bushing) * 0.5
        # Each opposing bearing patch is band metres deep, one at each end.
        support0 = z + sign * band * 0.5
        support1 = z + sign * (depth - band * 0.5)
        far = force * (k["z"] - support0) / (support1 - support0)
        near = force - far
        if not np.isclose(near * support0 + far * support1, force * k["z"]):
            raise ValueError("Ballast force couple does not balance")
        for side in ("Fore", "Aft"):
            dx = abs(k[root + side] - k["x"])
            moment = force * abs(z - k["z"])
            eccentric = force * dx
            axial = force / area
            bending = moment / zx + eccentric / zy
            torsion = eccentric / (2 * (a - t) * (b - t) * t)
            # Additional longitudinal couple from the off-axis retention
            # force. Add magnitudes to screen the worst loaded box corner.
            face = max(abs(far), abs(near)) / (a * band) + eccentric / (
                (depth - band) * b * band
            )
            pin_shear = force / (2 * pi * pin**2 / 4)
            web_bearing = force / (2 * t * pin)
            pull_through = force / (4 * t * edge)
            rows.append(
                dict(
                    key=root + side,
                    forceN=force,
                    nearN=near,
                    farN=far,
                    momentNm=moment,
                    eccentricNm=eccentric,
                    nominalBendingPa=bending,
                    nominalAxialPa=axial,
                    nominalTorsionPa=torsion,
                    facePressurePa=face,
                    pinDoubleShearPa=pin_shear,
                    wallBearingPa=web_bearing,
                    wallBreakoutPa=pull_through,
                    requiredFacePa=face * p["brittleRatio"],
                    requiredPinYieldShearPa=pin_shear * p["yieldRatio"],
                    requiredPinRuptureShearPa=pin_shear * p["ultimateRatio"],
                    requiredWallBearingPa=web_bearing * p["brittleRatio"],
                    requiredPullThroughPa=pull_through * p["brittleRatio"],
                    requiredRetentionN=force * p["brittleRatio"],
                    requiredNormalPa=(bending + axial) * p["brittleRatio"],
                    requiredTorsionPa=torsion * p["brittleRatio"],
                )
            )
    return rows


def evaluate(data, geometries, h, p):
    """Retain all configurations and stiffness cases with three mesh densities."""
    out = {}
    cases = [
        ("service", "serviceWindMps", "serviceG"),
        ("survival", "stormWindMps", "survivalG"),
    ]
    options = [(name, g, False) for name, g in geometries.items()]
    installed = max(geometries, key=lambda name: geometries[name]["tubeCutMm"])
    options.append((installed + " sleeve", geometries[installed], True))
    # Raw solids are an alternate loading on the same holes, never an
    # additional component on the allocated radio loading.
    raw = data["radioCad"]
    radio_data = data | {"material": data["material"] | dict(radioKg=raw["kg"])}
    options.extend((name + " radio CAD", g, False) for name, g in geometries.items())
    for name, g, sleeve in options:
        loads = radio_data if name.endswith(" radio CAD") else data
        rows = {}
        for case, wind, factor in cases:
            for stiffness in ["lower", "upper"]:
                args = dict(
                    wind=p[wind],
                    acceleration=p[factor],
                    modulus=p[stiffness + "ModulusPa"],
                    sleeve=sleeve,
                )
                runs = [
                    bending(loads, g, h, p, subdivisions=n, **args) for n in (8, 16, 32)
                ]
                result = runs[-1]
                errors = [abs(r["tipM"] - result["analyticTipM"]) for r in runs]
                if max(errors) > 2e-6:
                    raise ValueError("Mesh or recovery inconsistency")
                result["meshes"] = [
                    dict(
                        elements=r["elements"],
                        tipM=r["tipM"],
                        equilibriumRelative=r["equilibriumRelative"],
                    )
                    for r in runs
                ]
                rows[case + " " + stiffness] = result
        out[name] = rows
    return dict(
        rigs=out, ballast={case: ballast(p, p[factor]) for case, _, factor in cases}
    )
