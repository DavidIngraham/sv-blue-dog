"""Paired NR-01 rig placement search with the operational controller in the loop.

Layout coordinates are [mast/L, keel/L, pivot/chord, aft rudder arm/L].
Every row is a conditional mass translation on the same hull and drives.
Selection never consumes a held-out observation.
"""

from collections import Counter
import hashlib
import itertools
import json
import math
from statistics import mean
import time

from .. import sailing_loop as loop
from ..evidence.records import validate
from ..model.runtime import analysis_values
from .installation import require_installation

TRIAL = "BlueDogSailingLoop::RigTrial"
DEVELOPMENT = ("straight", "beat", "opposed", "step", "rest", "jibe", "crossing")
FAILURES = ("collision", "shore", "outside_model", "false_finish", "empty")


def reference(c, study):
    """Return the inherited geometry with the same moment model as every alternative."""
    return dict(
        mast=c["mast"],
        keelX=c["keelX"],
        arm=c["arm"],
        cgX=c["cg"][0],
        pivot=study["chordPivot"],
        pressureScale=1.0,
        torqueNm=study["torqueNm"],
        highRudderRad=study["highRudderRad"],
    )


def layouts(c, study, mass):
    """Generate admitted layouts, translating first moments along the zero-trim chord.

    MassProperties entries 3..5 and 8..9 (one-based) carry the three
    structures and two drives. Ballast follows the keel. Hull inertia radii
    remain the same. Screen planform extent only, not bearings or structure.
    """
    length = c["length"]
    chord = math.sqrt(c["sail"] / c["aspect"])
    inherited = reference(c, study)
    if not (
        math.isclose(mass[0], c["mass"])
        and math.isclose(study["mastFraction"] * length, c["mast"])
        and math.isclose(study["armFraction"] * length, c["arm"])
    ):
        raise ValueError("Rig and mass inputs disagree with NR-01")
    result = {"reference": inherited}
    rejected = []
    axes = [study[key + "Grid"] for key in ("mast", "keel", "pivot", "arm")]
    for i, (x, k, pivot, r) in enumerate(itertools.product(*axes)):
        mast, keel, arm = x * length, k * length, r * length
        shift = (
            (mast - c["mast"]) * (mass[2] + mass[7])
            - (pivot - inherited["pivot"]) * chord * mass[2]
            + (keel - c["keelX"]) * (mass[3] + study["ballastKg"])
            - (arm - c["arm"]) * (mass[4] + mass[8])
        )
        candidate = inherited | dict(
            mast=mast,
            keelX=keel,
            arm=arm,
            pivot=pivot,
            cgX=c["cg"][0] + shift / c["mass"],
        )
        if (
            max(
                abs(mast) + max(pivot, 1 - pivot) * chord,
                abs(keel) + c["keel"] / c["span"] / 2,
                arm + c["rudder"] / c["rudderSpan"] / 2,
                abs(candidate["cgX"]),
            )
            > length / 2
        ):
            rejected.append(candidate)
            continue
        result[f"trial-{i:03}"] = candidate
    return result, rejected


def fingerprint(c, study, mass):
    """Bind a selection to the actual loaded hull, allocation and trial grid."""
    return hashlib.sha256(
        json.dumps([c, study, mass], sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def resolve(c, path=None):
    """Reconstruct a selected layout from live model inputs, rejecting stale coordinates."""
    study = analysis_values(TRIAL)
    if path is None:
        return reference(c, study)
    mass = analysis_values(loop.MASS)["properties"]
    selected = json.loads(path.read_text(encoding="utf-8"))
    grid, _ = layouts(c, study, mass)
    if (
        selected.get("schema") != 1
        or selected.get("binding") != fingerprint(c, study, mass)
        or selected.get("id") not in grid
        or selected.get("rig") != grid[selected["id"]]
    ):
        raise ValueError("Selection disagrees with live NR-01 rig study")
    return grid[selected["id"]]


def display(c, rig):
    """Project a job onto the viewer geometry without modifying the batch reference."""
    if not rig:
        return c
    return c | dict(
        mast=rig["mast"],
        keelX=rig["keelX"],
        arm=rig["arm"],
        cg=[rig["cgX"], *c["cg"][1:]],
    )


def station_controls(c):
    """Offer a mast-only comparison along the study grid with unchanged appendages."""
    study = analysis_values(TRIAL)
    grid, _ = layouts(c, study, analysis_values(loop.MASS)["properties"])
    return {
        k: r for k, r in grid.items() if k != "reference" and fixed_appendages(grid, r)
    }


def fixed_appendages(grid, r):
    """Match the reference pivot, keel and rudder to isolate longitudinal mast position."""
    return all(
        math.isclose(r[n], grid["reference"][n]) for n in ("keelX", "arm", "pivot")
    )


def cases(args, c, water, study, stage):
    """Cross identical realizations with independent pressure and force brackets.

    Mirrored launch changes deterministic conditions. No assumption that
    the controller or the random disturbances are themselves symmetric.
    """
    held = stage in ("held", "fine")
    names = loop.SCENARIOS if held else DEVELOPMENT
    if stage == "fine":
        names = ("straight", "beat", "rough", "crossing", "rest", "opposed")
    # Keep the validation stream separate from the original controller study.
    seed = (
        args.seed
        + {"screen": 0, "challenge": 10000, "held": 2**33, "fine": 2**33}[stage]
    )
    count = {"held": args.count, "challenge": 4}.get(stage, 1)
    for name, index in itertools.product(names, range(count)):
        s = loop.scenario(name, c, held)
        if stage == "challenge":
            # Two wind/current regimes with distinct phase seeds for each side.
            s.update(gust=s["gust"] + 0.06, hs=0.035, period=2.6)
            if index >= 2:
                s["current"][1] = -0.1
                s["wind"][0] -= 0.2
                s["wind"][1] += 0.6
                s.update(hs=0.07, period=2.1, direction=-1.1)
        s["jonswap"] = loop.sea_state(water, args.swell and held, args.gamma)
        for reverse in [False, True] if stage == "screen" else [bool(index % 2)]:
            trial = s.copy()
            if reverse:
                for k in ("heading", "launch_trim", "direction"):
                    trial[k] = -s[k]
                for k in ("current", "wind"):
                    trial[k] = [s[k][0], -s[k][1], 0.0]
                if s["actor"]:
                    trial["actor"] = s["actor"].copy()
                    for k in ("start", "velocity"):
                        x, y, z = s["actor"][k]
                        trial["actor"][k] = [x, -y, z]
            if stage == "screen":
                trial["hs"] = 0.0
            scales = (
                study["pressureScales"] if stage in ("challenge", "held") else [1.0]
            )
            forces = (
                [(1.0, 1.0), (0.75, 1.25)]
                if stage in ("challenge", "held")
                else [(1.0, 1.0)]
            )
            for scale, (lift, drag) in itertools.product(scales, forces):
                yield (
                    scale,
                    dict(
                        scenario=trial,
                        seed=seed + index,
                        policy=args.policy,
                        step_ms=5 if stage == "fine" else args.step_ms,
                        bins=args.bins or water["frequencies"],
                        lift=lift,
                        drag=drag,
                        trace=False,
                    ),
                )


def safety(m):
    """Named hazards are compared separately on each paired validation run."""
    return (
        {k for k in FAILURES if m["terminal"] == k}
        | {k for k in ("entered_exclusion", "near") if m[k]}
        | ({"torque"} if m["helm"]["over_torque"] else set())
    )


def report(rows):
    """Summarize the entire cohort, retaining failed missions and worst margins."""
    metrics = [r["metrics"] for r in rows]
    helms = [m["helm"] for m in metrics]
    gaps = [m["min_clearance_m"] for m in metrics if m["min_clearance_m"] is not None]
    grants = sum(h["grants"] for h in helms)
    elapsed = sum(
        m["time_ms"]
        if m["terminal"] == "finish"
        else r["job"]["scenario"]["seconds"] * 1000
        for r, m in zip(rows, metrics, strict=True)
    )
    return dict(
        n=len(rows),
        terminal=dict(Counter(m["terminal"] for m in metrics)),
        hazards=dict(Counter(k for m in metrics for k in sorted(safety(m)))),
        unsafe=sum(bool(safety(m)) for m in metrics),
        finishes=sum(m["terminal"] == "finish" for m in metrics),
        cells=sum(m["cells"] for m in metrics),
        eligible=sum(m["eligible"] for m in metrics),
        attempts=sum(m["attempts"] for m in metrics),
        allCells=sum(m["cells"] == m["total_cells"] for m in metrics),
        deckContacts=sum(m["deck_contact"] for m in metrics),
        gap_s=mean(m["longest_gap_ms"] for m in metrics) / 1000,
        requests=sum(m["retrieval_requests"] for m in metrics),
        minReserveWh=min(m["reserve_margin_wh"] for m in metrics),
        meanWh=mean(m["used_wh"] for m in metrics),
        minClearanceM=min(gaps, default=None),
        meanRmsCrossM=mean(m["rms_cross_m"] for m in metrics),
        penalizedSeconds=elapsed / 1000 / len(rows),
        rudderRmsRad=math.sqrt(
            sum((h["rms_rad"] or 0) ** 2 * h["grants"] for h in helms) / max(1, grants)
        ),
        highFraction=sum(h["high"] for h in helms) / max(1, grants),
        peakNm=max(h["peak_mast_nm"] for h in helms),
    )


def score(report):
    """Minimize unsafe cases first. Prefer complete transects, useful cells and helm margin."""
    return (
        report["unsafe"],
        -report["finishes"],
        -report["cells"],
        report["highFraction"],
        report["rudderRmsRad"],
        report["penalizedSeconds"],
    )


def compare(left, right):
    """Fail closed on case drift, and identify new hazards even if totals improve."""
    differences = []
    for i, (a, b) in enumerate(zip(left, right, strict=True)):

        def inputs(row):
            j = row["job"]
            return j | {"rig": j["rig"]["pressureScale"]}

        if inputs(a) != inputs(b):
            raise ValueError("Unpaired validation conditions")
        new = safety(b["metrics"]) - safety(a["metrics"])
        # Collision and positive near clearance are mutually exclusive.
        if a["metrics"]["collision"]:
            new.discard("near")
        if new:
            differences.append(
                dict(row=i, case=b["job"]["scenario"]["name"], new=sorted(new))
            )
    return differences


def passive(args, c, water):
    """Hold achieved angles before scan arrival. Compare two seconds of unsteered yaw."""
    for sign, delta in itertools.product((-1, 1), (-0.1, 0.0, 0.1)):
        s = loop.scenario("straight", c)
        s.update(
            seconds=2,
            latency=5000,
            wind=[0.0, -4.6 * sign, 0.0],
            gust=0.0,
            noise=0.0,
            heading=delta,
            launch_trim=sign * s["launch_trim"],
            jonswap=loop.sea_state(water),
        )
        yield (
            1.0,
            dict(
                scenario=s,
                seed=args.seed,
                policy=args.policy,
                step_ms=args.step_ms,
                bins=water["frequencies"],
                lift=1.0,
                drag=1.0,
                trace=False,
            ),
        )


def optimize(args, c, water, out, identity):
    """Run exhaustive coarse search, robust shortlist, then locked independent validation."""
    if (
        args.browser
        or args.repeat
        or args.replay
        or args.scenario_file
        or args.legacy_waves
        or args.held_out
        or args.bracket
        or args.job_index is not None
        or args.rig
        or not 1 <= args.count <= 100
        or not 0 <= args.seed < 2**32 - 10100
        or args.gamma is not None
        and not 1 <= args.gamma <= 7
        or args.step_ms <= 5
    ):
        raise ValueError(
            "Use optimize with 1..100 validation seeds, 10 or 20 ms and built-in cases"
        )
    study = analysis_values(TRIAL)
    gate = require_installation(
        "NR01", allocation_study=args.allocation_study, parameters=study
    )
    mass = analysis_values(loop.MASS)["properties"]
    grid, rejected = layouts(c, study, mass)
    binary = loop.build()
    out.mkdir(exist_ok=False, parents=True)
    digest = hashlib.sha256((loop.CRATE / binary).read_bytes()).hexdigest()
    start = time.monotonic()
    summaries = {}

    def evaluate(stage, ids):
        designs = list(ids)
        inputs = list(
            passive(args, c, water)
            if stage == "passive"
            else cases(args, c, water, study, stage)
        )
        batch = dict(
            schema=1,
            workers=args.workers,
            config=c,
            jobs=[
                job | dict(rig=grid[key] | dict(pressureScale=scale))
                for key in designs
                for scale, job in inputs
            ],
        )
        directory = out / stage
        directory.mkdir()
        loop.write(directory / "batch.json", batch)
        rows = loop.execute(binary, batch)
        if len(rows) != len(batch["jobs"]):
            raise ValueError("Incomplete batch")
        loop.write(directory / "results.json", rows)
        n = len(inputs)
        by = {k: rows[i * n : (i + 1) * n] for i, k in enumerate(designs)}
        summaries[stage] = {
            k: report([r for r in v if r["job"]["scenario"]["name"] != "blind"])
            for k, v in by.items()
        }
        loop.write(directory / "scores.json", summaries[stage])
        print(stage, len(rows), flush=True)
        return by

    evaluate("screen", grid)
    ranked = sorted(grid, key=lambda k: score(summaries["screen"][k]))
    shortlist = list(
        dict.fromkeys(
            [
                "reference",
                *ranked[:6],
                *[k for k in ranked if fixed_appendages(grid, grid[k])],
                *[
                    next(k for k in ranked if grid[k]["mast"] == station)
                    for station in sorted({r["mast"] for r in grid.values()})
                ],
            ]
        )
    )
    evaluate("challenge", shortlist)

    def combined(k):
        a, b = summaries["screen"][k], summaries["challenge"][k]
        return tuple(
            (x / a["n"] + y / b["n"]) if i < 3 else (x + y)
            for i, (x, y) in enumerate(zip(score(a), score(b), strict=True))
        )

    winner = min((k for k in shortlist if k != "reference"), key=combined)
    pair = ["reference", winner]
    selection = dict(
        schema=1,
        id=winner,
        rig=grid[winner],
        binding=fingerprint(c, study, mass),
        status="conditional trial",
        beatsReferenceInSearch=combined(winner) < combined("reference"),
    )
    loop.write(out / "selection.json", selection)

    # The held-out contrasts and unsteered trials never enter the ranking.
    def fixed_station(x):
        return next(
            k for k, r in grid.items() if r["mast"] == x and fixed_appendages(grid, r)
        )

    controls = list(
        dict.fromkeys(
            [
                *pair,
                fixed_station(grid[winner]["mast"]),
                fixed_station(0.0),
                fixed_station(max(r["mast"] for r in grid.values())),
                min(
                    (k for k in shortlist if grid[k]["mast"] < 0 and k != "reference"),
                    key=combined,
                ),
            ]
        )
    )
    free = evaluate("passive", controls)
    if any(r["metrics"]["helm"]["grants"] for rows in free.values() for r in rows):
        raise ValueError("Unsteered test received authority")
    held = evaluate("held", controls)
    fine = evaluate("fine", pair)
    regressions = compare(held["reference"], held[winner])
    navigation = {
        k: report(
            [r for r in rows if r["job"]["scenario"]["name"] in (*DEVELOPMENT, "rough")]
        )
        for k, rows in held.items()
    }
    blind = [r for r in regressions if r["case"] == "blind"]
    regressions = [r for r in regressions if r["case"] != "blind"]
    refinement = {}
    groups = {}
    for key in controls:
        cases_by_name = {r["job"]["scenario"]["name"] for r in held[key]}
        groups[key] = {
            name: report([r for r in held[key] if r["job"]["scenario"]["name"] == name])
            for name in sorted(cases_by_name)
        }
        if key not in pair:
            continue
        coarse = [
            r
            for r in held[key]
            if r["job"]["seed"] == args.seed + 2**33
            and r["job"]["scenario"]["name"]
            in {q["job"]["scenario"]["name"] for q in fine[key]}
            and r["job"]["rig"]["pressureScale"] == r["job"]["lift"] == 1
        ]
        refinement[key] = []
        for a, b in zip(coarse, fine[key], strict=True):
            if a["job"] | dict(step_ms=5) != b["job"]:
                raise ValueError("Unpaired refinement")
            u, v = a["metrics"], b["metrics"]
            refinement[key].append(
                dict(
                    name=a["job"]["scenario"]["name"],
                    outcomes=[u["terminal"], v["terminal"]],
                    deltaSeconds=(v["time_ms"] - u["time_ms"]) / 1000,
                    endpointM=math.dist(u["position"], v["position"]),
                )
            )
    validate(identity["sources"])
    if hashlib.sha256((loop.CRATE / binary).read_bytes()).hexdigest() != digest:
        raise ValueError("Executable changed during search")
    summary = dict(
        selection=selection,
        admission=gate,
        provenance=identity | dict(executable=digest),
        seconds=time.monotonic() - start,
        config=c,
        study=study,
        mass=mass,
        rejected=rejected,
        grid=grid,
        scores=summaries,
        pairedNewHazards=regressions,
        navigation=navigation,
        blindChanges=blind,
        passiveYawRad={
            k: [r["metrics"]["yaw"] for r in rows] for k, rows in free.items()
        },
        settings=dict(
            seed=args.seed,
            count=args.count,
            policy=args.policy,
            stepMs=args.step_ms,
            bins=args.bins or water["frequencies"],
            swell=args.swell,
            gamma=args.gamma or water["gamma"],
        ),
        heldByCase=groups,
        refinement=refinement,
        outcome="reject"
        if regressions
        or not selection["beatsReferenceInSearch"]
        or score(navigation[winner]) >= score(navigation["reference"])
        else "conditional",
        artifacts={
            p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(out.rglob("*.json"))
        },
    )
    loop.write(out / "study.json", summary)
    print(out.resolve(), selection, summary["outcome"])
