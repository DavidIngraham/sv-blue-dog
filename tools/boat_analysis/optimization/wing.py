"""Bounded co-design on the NR-01 observation reach. No hardware selection.

Use new VSPAERO sweeps on the actual planform. The same ordinates feed
the laminate, mass and displaced-volume calculations and the Rust plant.
Hold the hull, mast station and underwater geometry fixed. Reject a changed
input binding before running the frozen design on the host or in WebAssembly.
"""

from collections import Counter
from copy import copy
from functools import lru_cache
import hashlib
import itertools
import json
import math
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon
from sysml_python import execution_session

from .. import sailing_loop as loop
from ..evidence.records import validate
from ..model.runtime import analysis_values
from ..model.hydrostatic_mesh import free_pitch_equilibrium
from ..geometry.hydro import DisplacementBody
from . import rig, section, wing_grid
from .installation import require_installation

SENSITIVITY = "BlueDogAnalysisSizing::Uncertainty::Inputs"
WING_MARGINS = (
    "wingStressMargin",
    "wingDeflectionMargin",
    "wingPackingMargin",
    "wingHandlingMargin",
)


def sources():
    """Identify additional drivers used by the coupled study."""
    root = Path(__file__).resolve().parents[1]
    return [
        Path(__file__),
        Path(wing_grid.__file__),
        *[
            root / p
            for p in (
                "geometry/hull.py",
                "geometry/laminate.py",
                "geometry/hydro.py",
                "model/vessel.py",
            )
        ],
        *sorted(wing_grid.VSP.glob("*.py")),
        wing_grid.VSP / "uv.lock",
    ]


def signature(data):
    """Hash the normalized JSON payload so copied selections can be checked."""
    return hashlib.sha256(
        json.dumps(data, allow_nan=False, sort_keys=True).encode()
    ).hexdigest()


def curves(panel, rows, policy, stress):
    """Convert the two physical edge solutions into v2 FLU tables, with wake drag.

    The solver reverses the section's x coordinate only. As in WingPolar,
    reversal changes the signs of lift and pitch. The incoming-edge
    convention already expresses incidence in the archive frame.
    """
    i = int(stress)
    tables = {}
    for r in rows:
        sign = -1 if r["reverseChord"] else 1
        v = r["values"]
        tables["forward" if sign == 1 else "reverse"] = [
            [
                a,
                -sign * cl * policy["lift"][i],
                (cd + policy["cd"][i]) * policy["drag"][i],
                sign * cm * policy["moment"],
            ]
            for a, cl, cd, cm in zip(
                v["Alpha"], v["CLtot"], v["CDiw"], v["CMytot"], strict=True
            )
        ]
    if len(rows) != 2 or len(tables) != 2:
        raise ValueError("Need both physical edges")
    if not np.allclose(
        np.asarray(tables["forward"]) * [1, -1, 1, -1],
        tables["reverse"],
        rtol=0,
        atol=1e-6,
    ):
        raise ValueError("Opposite-edge loads fail crescent reflection")
    return dict(
        version=2,
        scale=panel["scale"],
        thickness=panel["thickness"],
        stress=stress,
        shape=[[u, -b or 0.0, -a or 0.0] for u, a, b in panel["points"]],
        **tables,
        low=policy["alphaMin"],
        high=policy["alphaMax"],
        heel=policy["heelLimit"],
        limit=policy["limit"][i],
        nu=policy["nu"],
        minRe=policy["reMin"],
    )


def install(c, wing, pivot):
    """Return axis ordinate in chord units and signed nearest skin distance in m."""
    u, left, right = np.asarray(wing["shape"]).T
    if (
        pivot != 0.5
        or not np.allclose(u + u[::-1], 1.0, rtol=0, atol=1e-12)
        or not np.array_equal(left, left[::-1])
        or not np.array_equal(right, right[::-1])
    ):
        raise ValueError("Require a mirrored crescent with a midchord shaft")
    offset = float(np.interp(pivot, u, (left + right) / 2))
    pt = Point(pivot, offset)
    skin = Polygon([*zip(u, left), *reversed(list(zip(u, right)))])
    gap = skin.boundary.distance(pt) * math.sqrt(c["sail"] / c["aspect"])
    return offset, gap if skin.contains(pt) else -gap


def mesh_delta(rows, policy):
    """Compare discretizations at every nominal angle without clipping bad points."""
    result = {}
    for name in ("CLtot", "CDiw", "CMytot"):
        delta = []
        for reverse in (False, True):
            a, b = sorted(
                [r for r in rows if r["reverseChord"] == reverse],
                key=lambda r: r["level"],
            )
            delta.extend(
                abs(x - y)
                for angle, x, y in zip(
                    a["values"]["Alpha"],
                    a["values"][name],
                    b["values"][name],
                    strict=True,
                )
                if policy["alphaMin"] <= angle <= policy["alphaMax"]
            )
        result[name] = max(delta)
    return result


def material(model, x, params, load):
    """Recompute actual skin, mass and section properties for each construction.

    Extract wing outputs only. Waterline and underwater force placeholders have
    no dependency path to these four native margins. This is not hull acceptance.
    """
    model.parameters[:] = params
    _, mass, g, _ = model.configuration(x, 0, resolution=8)
    from ..generated import structure

    margins = structure(
        design=x,
        parameters=params,
        mass=mass,
        geometry=g,
        loads=[load, 0, 0],
        waterline=0,
    ).to_mapping()
    selected = {k: margins[k] for k in WING_MARGINS}
    if not all(map(math.isfinite, selected.values())):
        raise ValueError("Nonfinite wing margin")
    return mass, selected


def vessel(w, radius, offset):
    """Create a separate geometry cache for a fixed section family and shaft location."""
    if radius not in w["edgeRadii"]:
        raise ValueError("Unknown crescent edge radius")
    from ..model.vessel import CoupledModel

    model = CoupledModel(edge_radius=radius, shaft_y=offset)
    model.parameters[:] = w["parameters"]
    return model


def design(model, w, layout, panel, glass):
    """Vary only named wing parameters and the supplied forward layout."""
    x = dict(zip(model.c["designNames"], w["design"], strict=True))
    x.update(
        camber_scale=panel["scale"],
        wing_thickness_scale=panel["thickness"],
        mast_x_fraction=layout["mast"] / x["length_m"],
        rudder_arm_fraction=layout["arm"] / x["length_m"],
        mast_fraction=layout["pivot"],
        wing_glass_kg_m2=glass,
        wing_torque_Nm=layout["torqueNm"],
    )
    return list(x.values())


def static(c, policy, layout, profiles, scale):
    """Optimize the physical incoming edge and incidence separately in each case."""
    return section.sweep(c, policy | dict(scales=[scale]), layout, profiles, 0.125)[0]


def scan(c, w, policy, layout, grid):
    """Enumerate all design combinations. Reuse response tables, never changing inputs."""
    adverse = analysis_values(SENSITIVITY)["construction"]
    rows = []
    options = {}
    controls = []
    mesh = []
    for index, panel in enumerate(grid["plan"]["panels"]):
        solutions = [r for r in grid["rows"] if r["index"] == index]
        mesh.append(mesh_delta(solutions, policy))
        pair = [
            curves(panel, [r for r in solutions if r["level"] == 1], policy, stress)
            for stress in (False, True)
        ]
        # Upper bound on the resultant over both edges and both brackets.
        # Norm of a linear segment is convex. Test all table nodes in range.
        load = (
            max(
                math.hypot(l, d)
                for p in pair
                for edge in ("forward", "reverse")
                for a, l, d, _ in p[edge]
                if p["low"] <= a <= p["high"]
            )
            * 0.5
            * c["air"]
            * c["sail"]
            * max(policy["speeds"]) ** 2
        )
        pivot = w["pivot"]
        offset, gap = install(c, pair[0], pivot)
        model = vessel(w, panel["edgeRadius"], offset)
        hardware = itertools.product(w["ratingsNm"], w["glassKgM2"])
        previous = None
        for rating, glass in hardware:
            rigging = layout | dict(pivot=pivot, torqueNm=rating)
            if previous != rating:
                bound = static(
                    c,
                    policy,
                    rigging,
                    [
                        p
                        | dict(
                            installation=dict(shaftY=offset, neutralRad=w["neutralRad"])
                        )
                        for p in pair
                    ],
                    panel["scale"],
                )
                longitudinal = static(
                    c,
                    policy,
                    rigging,
                    [p | dict(installation=dict(shaftY=offset)) for p in pair],
                    panel["scale"],
                )
                previous = rating
            x = design(model, w, rigging, panel, glass)
            mass, margins = material(model, x, w["parameters"], load)
            perturbed, weak = material(model, x, adverse, load)
            fit = (
                gap
                - w["shaftRadiusM"]
                - max(
                    mass["wingLaminateThickness"],
                    perturbed["wingLaminateThickness"],
                )
            )
            reasons = [key for key, m in margins.items() if m < 0] + [
                "adverse-" + key for key, m in weak.items() if m < 0
            ]
            if fit < 0:
                reasons.append("shaft")
            if bound["geometry"]["endMarginM"] < 0:
                reasons.append("overhang")
            if bound["limited"]["available"] < bound["limited"]["cases"]:
                reasons.append("torque/trim")
            ident = len(rows)
            cg = [mass[k] for k in ("cgX", "cgY", "cgZ")]
            info = dict(
                shaftY=offset,
                shift=0.0,
                edgeRadius=panel["edgeRadius"],
                neutralRad=w["neutralRad"],
                glass=glass,
                rating=rating,
                pivot=pivot,
                friction=policy["friction"],
                mass=mass["totalMass"],
                cg=cg,
                rate=c["sailRate"],
            )
            row = dict(
                id=ident,
                panel=index,
                centred=True,
                hardware=info,
                wingKg=mass["wingMass"],
                driveKg=mass["wingDriveMass"],
                laminateM=mass["wingLaminateThickness"],
                shaftGapM=fit,
                loadN=load,
                margins=margins,
                adverse=weak,
                limited=bound["limited"],
                longitudinal=longitudinal["limited"],
                free=bound["free"],
                rejected=reasons,
            )
            rows.append(row)
            if not reasons:
                options[ident] = dict(
                    rig=rigging | dict(cgX=cg[0]),
                    profiles=[p | dict(installation=info) for p in pair],
                    design=x,
                    points=bound["points"],
                )
        print("Wing panel", index, len(options), "admitted or controls", flush=True)
    return rows, options, controls, mesh


def recover(w, opt, state="sealed", resolution=8):
    """Hold wing at four angles. Solve heave and pitch in fresh water at six prescribed rolls."""
    h = opt["profiles"][0]["installation"]
    model = vessel(w, h["edgeRadius"], h["shaftY"])
    density = model.assumptions.waterDensity
    points = []
    for angle in w["trimsDeg"]:
        bodies, m, g, _ = model.configuration(
            opt["design"], math.radians(angle), resolution=resolution
        )
        mass = m["totalMass"]
        cg = np.array([m[k] for k in ("cgX", "cgY", "cgZ")])
        if not 0 < m["wingMaterialVolume"] < g[16]:
            raise ValueError("Nonphysical wing void")
        if state == "flooded":
            bodies = [
                DisplacementBody(
                    b.name,
                    b.tetrahedra,
                    m["wingMaterialVolume"] / g[16] if b.name == "wing" else 1.0,
                )
                for b in bodies
            ]
        elif state == "retained":
            water = density * (g[16] - m["wingMaterialVolume"])
            cg = (cg * mass + water * g[17:20]) / (mass + water)
            mass += water
        elif state != "sealed":
            raise ValueError("Unknown water state")
        for heel in model.operating_contract["conceptSensitivity"][
            "recoveryProbeHeels"
        ]:
            try:
                result = free_pitch_equilibrium(
                    model.hydro, bodies, cg, mass, heel, density
                )
                points.append(
                    dict(
                        trim=angle,
                        heel=heel,
                        pitch=result["pitch_deg"],
                        stable=result["pitch_stable"],
                        restoringNm=math.copysign(1, heel) * result["righting_Nm"],
                    )
                )
            except ValueError as e:
                points.append(dict(trim=angle, heel=heel, error=str(e)))
    return dict(
        state=state,
        resolution=resolution,
        passed=bool(points)
        and all(p.get("stable") and p["restoringNm"] > 0 for p in points),
        points=points,
    )


def replay_group(args, c, water, binary, options, ids, out, stage, *, factor):
    """Run mirrored, paired trajectories. Parameter brackets never change weather seeds."""
    development = stage == "development"
    a = copy(args)
    if development:
        a.count = 2
    if stage == "fine":
        a.step_ms = 5
    jobs = []
    for idx in ids:
        opt = options[idx]
        profiles = opt["profiles"]
        if stage == "longitudinal":
            profiles = [
                p | dict(installation=p["installation"] | dict(neutralRad=0.0))
                for p in profiles
            ]
        if stage == "slow":
            profiles = [
                p | dict(installation=p["installation"] | dict(rate=opt["slowRate"]))
                for p in profiles
            ]
        jobs.extend(
            section.trials(
                a,
                c,
                water,
                opt["rig"],
                {idx: profiles},
                held=not development,
                seed_base=2**35 if development else 2**36,
            )
        )
    batch = dict(schema=1, config=c, workers=args.workers, jobs=jobs)
    folder = out / stage
    folder.mkdir()
    loop.write(folder / "batch.json", batch)
    results = loop.execute(binary, batch)
    if len(results) != len(jobs) or any(
        r["job"] != job for r, job in zip(results, jobs, strict=True)
    ):
        raise ValueError("Transient result does not identify its inputs")
    loop.write(folder / "results.json", results)
    n = len(results) // len(ids)
    reports = {}
    for i, idx in enumerate(ids):
        block = results[i * n : (i + 1) * n]
        for r, ref in zip(block, results[:n], strict=True):
            if (r["job"] | dict(rig=None, section=None)) != (
                ref["job"] | dict(rig=None, section=None)
            ) or r["job"]["section"]["stress"] != ref["job"]["section"]["stress"]:
                raise ValueError("Unpaired transient study")
        reports[idx] = section.diagnostics(block)
        for group, fault in (("navigation", False), ("faults", True)):
            edges = [
                r["metrics"]["edges"]
                for r in block
                if (r["job"]["scenario"]["fault"] != "None") == fault
            ]
            reports[idx][group]["edges"] = {
                k: sum(e[k] for e in edges) for k in edges[0]
            }
        reports[idx]["directions"] = [
            rig.report(
                [
                    r
                    for j, r in enumerate(block)
                    if j % 4 // 2 == side and r["job"]["scenario"]["fault"] == "None"
                ]
            )
            for side in (0, 1)
        ]
        # Keep sampled raw torque and factored design demand separate.
        h = options[idx]["profiles"][0]["installation"]
        demand = [
            (r["metrics"]["helm"]["peak_mast_nm"] + h["friction"]) * factor
            for r in block
        ]
        reports[idx]["factoredShaft"] = dict(
            peakNm=max(demand), over=sum(v > h["rating"] for v in demand)
        )
    return reports, results


def static_key(row):
    """Compare drive, then installed mass for admissible centered shafts.

    Resolve coefficients to one part per million and mass to a milligram.
    Translating a polygon can otherwise select a shaft through roundoff in
    integrated volume. Do not round the underlying loads or feasibility gates.
    """
    r = row["limited"]
    h = row["hardware"]
    return (
        -r["positive"],
        -round(r["worst"], 6),
        -round(r["mean"], 6),
        round(h["mass"], 6),
        row["id"],
    )


def rank(row, metrics):
    """Prefer fewer hazards and overloads, then more finishes and eligible sampling. Keep failures visible."""
    m = metrics["navigation"]
    return (
        m["unsafe"] + metrics["faults"]["unsafe"],
        metrics["factoredShaft"]["over"],
        -m["finishes"],
        -m["allCells"],
        -m["cells"],
        -m["eligible"],
        m["requests"],
        *static_key(row),
    )


def candidate_sources():
    """Return the W105 reconstruction inputs in addition to the live model."""
    from projects.sailing.analysis import assembly_current as trial

    return [
        loop.UPWIND_WING,
        Path(trial.__file__),
        trial.HERE / "rig-selection.json",
        trial.HERE / "crescent-polars.json",
        Path(rig.__file__),
        *section.sources(),
        *sources(),
    ]


@lru_cache(maxsize=1)
def _reconstructed(model_hash, fingerprints, config):
    """Cache immutable JSON for one model, trial input snapshot and NR-01 configuration."""
    from projects.sailing.analysis import assembly_current as trial
    from ..wing_feedback import CANDIDATE

    old = json.loads(loop.UPWIND_WING.read_text())
    if old.pop("signature") != trial.SIGNED or signature(old) != trial.SIGNED:
        raise ValueError("Modified W105 selection")
    current, _ = trial.current_option(
        json.loads(config), old, analysis_values(rig.TRIAL), analysis_values(CANDIDATE)
    )
    return json.dumps(current["option"], allow_nan=False)


def voyage_layout(path, c, stress):
    """Rebuild the built-in W105 under current loads, preserving strict external replay.

    Return fresh rig and section records so rate overrides cannot alter a later
    voyage. The historical selection constrains the reconstruction only.
    """
    from ..evidence.records import digest
    from ..model.runtime import load_model

    if path.resolve() != loop.UPWIND_WING.resolve():
        return selected(path, c, stress)
    if c != loop.configuration():
        raise ValueError("W105 requires the live NR-01 configuration")
    payload = _reconstructed(
        load_model().hash,
        tuple(digest(p) for p in candidate_sources()),
        json.dumps(c, sort_keys=True, allow_nan=False),
    )
    option = json.loads(payload)
    return dict(rig=option["rig"], section=option["profiles"][int(stress)])


def selected(path, c, stress):
    """Recheck archived selection against the live model before running a new voyage."""
    data = json.loads(path.read_text())
    check = data.pop("signature")
    if (
        check != signature(data)
        or data["schema"] != 1
        or c != data["config"]
        or data["inputs"] != analysis_values(wing_grid.SEARCH)
    ):
        raise ValueError("Stale or modified wing selection")
    validate(data["sources"])
    if data["option"]["rig"]["pivot"] != data["inputs"]["pivot"]:
        raise ValueError("Off-centre crescent")
    for p in data["option"]["profiles"]:
        inst = p["installation"]
        y, _ = install(c, p, data["inputs"]["pivot"])
        if (
            inst["neutralRad"] != data["inputs"]["neutralRad"]
            or inst["shaftY"] != y
            or inst["pivot"] != 0.5
            or p["version"] != 2
        ):
            raise ValueError("Inconsistent crescent installation")
    return dict(
        rig=data["option"]["rig"], section=data["option"]["profiles"][int(stress)]
    )


def choose(rows, options, controls):
    """Keep the lightest feasible design and best drive at each rating per profile."""
    result = []
    for index in sorted({rows[i]["panel"] for i in options}):
        subset = [
            rows[i] for i in options if i not in controls and rows[i]["panel"] == index
        ]
        if subset:
            for rating in sorted({r["hardware"]["rating"] for r in subset}):
                rated = [r for r in subset if r["hardware"]["rating"] == rating]
                result.append(min(rated, key=static_key)["id"])
            light = min(
                subset, key=lambda r: (round(r["hardware"]["mass"], 6), static_key(r))
            )
            result.append(light["id"])
    return list(dict.fromkeys(result))


@execution_session()
def evaluate(args, c, water, out, identity, w, policy, layout, grid, gate):
    """Screen structures and recovery, freeze on development data, then replay unseen cases."""
    rows, options, controls, mesh = scan(c, w, policy, layout, grid)
    shortlist = choose(rows, options, controls)
    report = dict(
        schema=1,
        inputs=w,
        policy=policy,
        layout=layout,
        gate=gate,
        mesh=mesh,
        solver=grid["solver"],
        panelHash=signature(grid),
        rows=rows,
        controls=controls,
        shortlist=shortlist,
        provenance=identity,
        exclusions=dict(Counter(r for row in rows for r in row["rejected"])),
    )
    loop.write(out / "screen.json", report)
    print("Static shortlist", shortlist, "controls", controls, flush=True)
    recovery = {}
    for idx in shortlist + controls:
        options[idx]["slowRate"] = w["driveRate"]
        recovery[idx] = recover(w, options[idx])
        print("Recovery", idx, recovery[idx]["passed"], flush=True)
    report["recovery"] = recovery
    passed = [i for i in shortlist if recovery[i]["passed"]]
    if not shortlist:
        loop.write(out / "study.json", report)
        raise ValueError("No mechanical candidate")
    binary = loop.build()
    identity["executable"] = hashlib.sha256(
        (loop.CRATE / binary).read_bytes()
    ).hexdigest()
    dev, _ = replay_group(
        args,
        c,
        water,
        binary,
        options,
        shortlist + controls,
        out,
        "development",
        factor=policy["factor"],
    )
    report["development"] = dev
    # A failed screen can only enter as a diagnostic control, never a pass.
    order = sorted(shortlist, key=lambda i: (i not in passed, rank(rows[i], dev[i])))
    fine_recovery = {}
    finalists = []
    for idx in [i for i in order if i in passed]:
        fine_recovery[idx] = recover(w, options[idx], resolution=16)
        if fine_recovery[idx]["passed"]:
            finalists.append(idx)
        if len(finalists) == 3:
            break
    report["refinedRecovery"] = fine_recovery
    report["sealedSurvivors"] = finalists.copy()
    if not finalists:
        finalists = order[:3]
        for idx in finalists:
            if idx not in fine_recovery:
                fine_recovery[idx] = recover(w, options[idx], resolution=16)
    leader = finalists[0]
    materialized = dict(
        schema=1,
        config=c,
        inputs=w,
        id=leader,
        option=options[leader],
        sealedScreen=leader in report["sealedSurvivors"],
        allPositive=rows[leader]["limited"]["positive"]
        == rows[leader]["limited"]["cases"],
        sources=identity["sources"],
        panelHash=signature(grid),
    )
    loop.write(
        out / "wing.json", materialized | dict(signature=signature(materialized))
    )
    report.update(leader=leader, finalists=finalists, order=order)
    loop.write(out / "frozen.json", report)
    print("Frozen", leader, "controls", controls, flush=True)
    report["ingress"] = [
        recover(w, options[leader], s, 16) for s in ("flooded", "retained")
    ]
    ids = finalists + controls
    report["validation"], normal = replay_group(
        args, c, water, binary, options, ids, out, "validation", factor=policy["factor"]
    )
    report["longitudinal"], legacy = replay_group(
        args,
        c,
        water,
        binary,
        options,
        ids,
        out,
        "longitudinal",
        factor=policy["factor"],
    )
    for row, old in zip(normal, legacy, strict=True):
        job = row["job"]
        profile = job["section"]
        expected = job | dict(
            section=profile
            | dict(installation=profile["installation"] | dict(neutralRad=0.0))
        )
        if expected != old["job"]:
            raise ValueError("Unpaired trim controls")
    report["slow"], _ = replay_group(
        args, c, water, binary, options, ids, out, "slow", factor=policy["factor"]
    )
    report["fine"], fine = replay_group(
        args, c, water, binary, options, ids, out, "fine", factor=policy["factor"]
    )
    if any(
        (a["job"] | dict(step_ms=5)) != b["job"]
        for a, b in zip(normal, fine, strict=True)
    ):
        raise ValueError("Unmatched time steps")
    report["stepChanges"] = {
        key: sum(
            a["metrics"][key] != b["metrics"][key]
            for a, b in zip(normal, fine, strict=True)
        )
        for key in ("terminal", "collision", "near", "cells", "eligible")
    }
    report["options"] = {i: options[i] for i in ids}
    report["screenFailures"] = [
        reason
        for reason, failed in {
            "sealedRecovery": not materialized["sealedScreen"],
            "staticDrive": not materialized["allPositive"],
            "factoredShaft": any(
                report[stage][leader]["factoredShaft"]["over"]
                for stage in ("validation", "fine", "slow")
            ),
            "hazard": any(
                report[stage][leader][group]["unsafe"]
                for stage in ("validation", "fine", "slow")
                for group in ("navigation", "faults")
            ),
        }.items()
        if failed
    ]
    report["artifacts"] = {
        str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in out.glob("*/*.json")
        if p.parent.name
        in ("development", "validation", "slow", "fine", "longitudinal")
    }
    validate(identity["sources"])
    loop.write(out / "study.json", report)
    print(out.resolve(), leader, report["validation"][leader]["navigation"])


def optimize(args, c, water, out, identity):
    """Run the coupled experiment, optionally reusing a complete current VSPAERO grid."""
    if (
        not args.rig
        or not 1 <= args.count <= 20
        or not 0 <= args.seed < 2**32
        or args.step_ms != 10
        or any(
            (
                args.repeat,
                args.browser,
                args.replay,
                args.scenario_file,
                args.legacy_waves,
                args.held_out,
                args.bracket,
                args.job_index is not None,
                args.camber is not None,
                args.section_stress,
                args.gamma is not None,
                args.bins,
                args.swell,
            )
        )
    ):
        raise ValueError(
            "codesign requires a forward --rig, --step-ms 10, built-in sea and 1..20 validation seeds"
        )
    gate = require_installation(
        "NR01",
        allocation_study=args.allocation_study,
        parameters=analysis_values(rig.TRIAL),
    )
    layout = rig.resolve(c, args.rig)
    identity["layoutFileSha256"] = hashlib.sha256(args.rig.read_bytes()).hexdigest()
    if layout["keelX"] != 0 or layout["mast"] <= 0:
        raise ValueError("Need forward mast and midships keel")
    w = analysis_values(wing_grid.SEARCH)
    layout = layout | dict(pivot=w["pivot"])
    policy = analysis_values(section.TRIAL)
    identity["configuration"].extend([wing_grid.SEARCH, SENSITIVITY])
    identity["run"] = dict(
        seed=args.seed,
        count=args.count,
        stepMs=args.step_ms,
        policy=args.policy,
        workers=args.workers,
    )
    out.mkdir(parents=True, exist_ok=False)
    grid = (
        wing_grid.read(args.panels)
        if args.panels
        else wing_grid.solve(out / "panels", args.workers)
    )
    evaluate(args, c, water, out, identity, w, policy, layout, grid, gate)
