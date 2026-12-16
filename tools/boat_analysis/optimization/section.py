"""Compare the archived Blue Dog wing sections at a fixed planform.

No new CAD or VSPAERO run is implied. Reuse the finite-wing grid at the
configured aspect ratio. Thickness affects geometry only. The ranking is
an upright force comparison, separate from the closed-loop challenge.
"""

import hashlib
import itertools
import math
from pathlib import Path
from statistics import mean

import numpy as np

from .. import sailing_loop as loop
from ..aerodynamics import polar
from ..evidence.records import input_path, validate
from ..geometry import vessel
from ..model.runtime import analysis_values
from . import rig
from .installation import require_installation

TRIAL = "BlueDogSailingLoop::SectionTrial"


def sources():
    """Identify the two archived inputs and the adapters used for geometry and forces."""
    return [
        Path(__file__),
        Path(polar.__file__),
        Path(vessel.__file__),
        input_path("wing-geometry.json", purpose="reference"),
        input_path("wing-polar-grid.json", purpose="reference"),
    ]


def profile(c, study, scale, stress, grid):
    """Return versioned shape and coefficient arrays in the simulation body convention.

    At zero trim CAD X is forward, VSP Z points starboard and span is up.
    Each row uses the signed archive incidence in degrees. The reverse
    adapter reflects incidence once and returns signed lift and moment.
    The FLU force law multiplies z cross flow, hence the minus on lift.
    """
    if scale not in study["scales"]:
        raise ValueError("Choose a camber scale from SectionTrial")
    upper, lower = vessel.wing_section(scale, study["thickness"])
    shape = np.column_stack([upper[:, 0], -lower[:, 1], -upper[:, 1]]).tolist()
    index = int(stress)

    def table(reverse):
        rows = []
        for a in grid.axes[2]:
            cl, cd, cm = grid.evaluate(
                c["aspect"], scale, -a if reverse else a, reverse
            )
            rows.append(
                [
                    float(a),
                    float(-cl * study["lift"][index]),
                    float((cd + study["cd"][index]) * study["drag"][index]),
                    float(cm * study["moment"]),
                ]
            )
        return rows

    return dict(
        version=1,
        scale=scale,
        thickness=study["thickness"],
        stress=stress,
        shape=shape,
        forward=table(False),
        reverse=table(True),
        low=study["alphaMin"],
        high=study["alphaMax"],
        heel=study["heelLimit"],
        limit=study["limit"][index],
        nu=study["nu"],
        minRe=study["reMin"],
    )


def profiles(c, stress=False):
    """Return all model-selected camber scales for native or browser jobs."""
    study = analysis_values(TRIAL)
    grid = polar.WingPolar()
    return [profile(c, study, x, stress, grid) for x in study["scales"]]


def geometry(c, layout, section):
    """Describe chord dimensions, swept envelope and local axis clearance in metres."""
    chord = math.sqrt(c["sail"] / c["aspect"])
    x, upper, lower = np.asarray(section["shape"]).T
    axis = layout["pivot"]
    offset = section.get("installation", {}).get("shaftY", 0.0)
    upper = upper - offset
    lower = lower - offset
    radius = chord * max(np.hypot(x - axis, np.maximum(abs(upper), abs(lower))))
    clearance = chord * min(np.interp(axis, x, upper), -np.interp(axis, x, lower))
    return dict(
        chordM=chord,
        camberM=float(chord * max(abs(upper + lower + 2 * offset)) * 0.5),
        thicknessM=float(chord * max(upper - lower)),
        axisMarginM=float(clearance),
        endMarginM=float(c["length"] / 2 - abs(layout["mast"]) - radius),
    )


def trims(c, study, layout, section, bearing, speed, spacing):
    """Enumerate feasible steady trims at a signed apparent bearing in degrees.

    Return the best drive with and without the servo stops. Torque includes
    the native friction and design load factor. A missing point remains
    missing. Never count the unconstrained bound as controller performance.
    """
    a = math.radians(bearing)
    dx, dy = -math.cos(a), -math.sin(a)
    q = 0.5 * c["air"] * speed**2 * c["sail"]
    chord = math.sqrt(c["sail"] / c["aspect"])
    result = {"limited": None, "free": None}
    if speed * chord / section["nu"] < section["minRe"]:
        return result
    for edge in ("forward", "reverse"):
        table = np.array(section[edge])
        for incidence in np.linspace(
            section["low"],
            section["high"],
            1 + round((section["high"] - section["low"]) / spacing),
        ):
            cl, cd, cm = (
                float(np.interp(incidence, table[:, 0], col)) for col in table.T[1:]
            )
            if abs(cl) > section["limit"]:
                continue
            alpha = math.radians(incidence)
            angle = math.remainder(
                a + math.pi + alpha if edge == "forward" else a - alpha, math.tau
            )
            drive = q * (dx * cd - dy * cl)
            side = q * (dy * cd + dx * cl)
            normal = math.cos(angle) * side - math.sin(angle) * drive
            offset = section.get("installation", {}).get("shaftY", 0.0)
            axial = math.cos(angle) * drive + math.sin(angle) * side
            moment = chord * (
                q * cm + (0.5 - layout["pivot"]) * normal + offset * axial
            )
            design = (abs(moment) + study["friction"]) * study["factor"]
            if design > layout["torqueNm"]:
                continue
            neutral = section.get("installation", {}).get("neutralRad", 0.0)
            encoder = math.remainder(angle - neutral, math.tau)
            for mode, bound in (("limited", study["stopRad"]), ("free", math.pi)):
                best = result[mode]
                if abs(encoder) <= bound and (best is None or drive > best["driveN"]):
                    result[mode] = dict(
                        driveN=drive,
                        sideN=side,
                        trimRad=angle,
                        encoderRad=encoder,
                        incidenceDeg=float(incidence),
                        edge=edge,
                        shaftNm=moment,
                        designNm=design,
                    )
    return result


def sweep(c, study, layout, sections, spacing):
    """Keep all signed operating points. Rank by coverage and worst drive coefficient."""
    rows = []
    for scale in study["scales"]:
        profile_pair = [s for s in sections if s["scale"] == scale]
        shape = geometry(c, layout, profile_pair[0])
        points = []
        for wing, speed, bearing, sign in itertools.product(
            profile_pair, study["speeds"], study["bearings"], (-1, 1)
        ):
            points.append(
                dict(
                    stress=wing["stress"],
                    speed=speed,
                    bearing=sign * bearing,
                    **trims(c, study, layout, wing, sign * bearing, speed, spacing),
                )
            )

        def summary(mode):
            vals = [
                p[mode]["driveN"] / (0.5 * c["air"] * p["speed"] ** 2 * c["sail"])
                for p in points
                if p[mode]
            ]
            return dict(
                cases=len(points),
                available=len(vals),
                positive=sum(v > 0 for v in vals),
                worst=min(vals, default=None),
                mean=mean(vals) if vals else None,
            )

        rows.append(
            dict(
                scale=scale,
                geometry=shape,
                limited=summary("limited"),
                free=summary("free"),
                points=points,
            )
        )
    return rows


def best(rows, mode):
    """Return a diagnostic leader even when no section meets every condition."""

    def key(row):
        m = row[mode]
        return (m["positive"], m["available"], m["worst"], m["mean"])

    return max(
        (r for r in rows if r["geometry"]["endMarginM"] >= 0 and r[mode]["available"]),
        key=key,
    )


def trials(args, c, water, layout, options, *, held=True, seed_base=2**34):
    """Pair the frozen section choices with the same controller, gusts and delayed inputs."""
    for group in options.values():
        for index in range(args.count):
            for name in (
                "straight",
                "beat",
                "rest",
                "jibe",
                "rough",
                "crossing",
                "stuck",
                "dropout",
            ):
                scene = loop.scenario(name, c, held)
                scene["jonswap"] = loop.sea_state(water, args.swell, args.gamma)
                for mirrored in (False, True):
                    s = scene.copy()
                    if mirrored:
                        for key in ("launch_trim", "heading", "direction"):
                            s[key] = -scene[key]
                        for key in ("wind", "current"):
                            x, y, z = scene[key]
                            s[key] = [x, -y, z]
                        if scene["actor"]:
                            s["actor"] = scene["actor"].copy()
                            for key in ("start", "velocity"):
                                x, y, z = s["actor"][key]
                                s["actor"][key] = [x, -y, z]
                    for wing in group:
                        yield dict(
                            scenario=s,
                            seed=seed_base + args.seed + index,
                            step_ms=args.step_ms,
                            policy=args.policy,
                            bins=args.bins or water["frequencies"],
                            trace=False,
                            rig=layout,
                            lift=1.0,
                            drag=1.0,
                            section=wing,
                        )


def diagnostics(rows):
    """Retain both signs and failures. Report how often the attached-flow model applied."""
    nav = [r for r in rows if r["job"]["scenario"]["fault"] == "None"]
    views = [r["metrics"]["section"] for r in rows]
    return dict(
        navigation=rig.report(nav),
        faults=rig.report([r for r in rows if r["job"]["scenario"]["fault"] != "None"]),
        counts={k: sum(v[k] for v in views) for k in views[0]},
        byCase={
            name: rig.report([r for r in rows if r["job"]["scenario"]["name"] == name])
            for name in sorted({r["job"]["scenario"]["name"] for r in rows})
        },
    )


def optimize(args, c, water, out, identity):
    """Run a bounded section search, refine angle spacing, then challenge fixed candidates."""
    if (
        args.browser
        or args.repeat
        or args.replay
        or args.scenario_file
        or args.legacy_waves
        or args.held_out
        or args.bracket
        or args.job_index is not None
        or args.camber is not None
        or args.section_stress
        or not 0 <= args.seed < 2**32
        or not 1 <= args.count <= 20
        or args.gamma is not None
        and not 1 <= args.gamma <= 7
    ):
        raise ValueError("Use airfoil with built-in cases and 1..20 validation seeds")
    study = analysis_values(TRIAL)
    gate = require_installation(
        "NR01",
        allocation_study=args.allocation_study,
        parameters=analysis_values(rig.TRIAL),
    )
    layout = rig.resolve(c, args.rig)
    sections = profiles(c) + profiles(c, True)
    coarse = sweep(c, study, layout, sections, 0.5)
    rows = sweep(c, study, layout, sections, 0.125)
    leader = best(rows, "limited")
    ideal = best(rows, "free")
    choices = list(
        dict.fromkeys([study["referenceCamber"], leader["scale"], ideal["scale"], 1.0])
    )
    options = {x: [p for p in sections if p["scale"] == x] for x in choices}
    frozen = dict(
        scale=leader["scale"],
        allPositive=leader["limited"]["positive"] == leader["limited"]["cases"],
        unrestrictedScale=ideal["scale"],
        coarseScale=best(coarse, "limited")["scale"],
        choices=choices,
    )
    out.mkdir(exist_ok=False, parents=True)
    loop.write(out / "selection.json", frozen)
    binary = loop.build()
    batch = dict(
        schema=1,
        config=c,
        workers=args.workers,
        jobs=list(trials(args, c, water, layout, options)),
    )
    loop.write(out / "batch.json", batch)
    results = loop.execute(binary, batch)
    if len(results) != len(batch["jobs"]):
        raise ValueError("Incomplete section challenge")
    loop.write(out / "results.json", results)
    comparison = {}
    n = len(results) // len(choices)
    for i, scale in enumerate(choices):
        group = results[i * n : (i + 1) * n]
        if any(
            (r["job"] | dict(section=None)) != (s["job"] | dict(section=None))
            or r["job"]["section"]["stress"] != s["job"]["section"]["stress"]
            or r["job"]["section"]["scale"] != scale
            for r, s in zip(group, results[:n], strict=True)
        ):
            raise ValueError("Unpaired section challenge")
        comparison[str(scale)] = diagnostics(group)
    validate(identity["sources"])
    report = dict(
        schema=1,
        study=study,
        config=c,
        rig=layout,
        gate=gate,
        selection=frozen,
        search=rows,
        comparison=comparison,
        provenance=identity
        | dict(
            executable=hashlib.sha256((loop.CRATE / binary).read_bytes()).hexdigest(),
            artifacts={
                p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                for p in out.iterdir()
            },
        ),
    )
    loop.write(out / "sections.json", report)
    print(out.resolve(), frozen, len(results))
