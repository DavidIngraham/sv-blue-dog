"""Choose worm-drive parameters on design data, then challenge a frozen design.

Run `search` first. The separate `confirm` command cannot optimize or change
the selected assembly. All navigation results use fresh coupled simulations.
"""

import argparse
import math
from pathlib import Path
from time import monotonic

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import (
    scalar_outputs,
    analysis_values,
    load_model,
    numerical_value,
)
from tools.boat_analysis.optimization import worm
from tools.boat_analysis.optimization.wing import signature

from . import state_power
from .avoidance_challenge import read, sha

SEARCH = "BlueDogWormDrive::Search"
SCREEN = "BlueDogWormDrive::Screen"
INITIAL = "2250S012BX4"
UPWIND = ("beat", "beatSwell")
NORMAL = ("straight", "rough", "beat", "beatSwell")
SELECT_FILES = (
    "hardware.json",
    "replay.json",
    "leader.json",
    "selected.json",
    "bench.json",
    "summary.json",
)


def weather(limits, confirmed):
    """Bind independent seed blocks. Replicates share wind and wave draws."""

    def block(prefix):
        first, count = limits[prefix + "First"], limits[prefix + "Draws"]
        if not 0 <= first <= 2**53 - count or not 0 < count <= 100:
            raise ValueError("Invalid worm study seeds")
        return range(first, first + count)

    design, hold = block("development"), block("reserved")
    if set(design) & set(hold) or not 0 < limits["stressDraws"] <= len(hold):
        raise ValueError("Overlapping weather or invalid stress block")
    return list(hold if confirmed else design)


def templates(limits, confirmed):
    """Prepare the unassisted W105 reach, maneuver, rough-water and loss cases."""
    binding, c, args, p, layout, sections = wing._inputs()
    a = binding["candidate"]
    if (
        a["candidateId"] != "NR-01-W105"
        or p["solar"]
        or a["stepMs"] != 10
        or a["rating"] != limits["rating"]
        or a["rate"] != limits["rate"]
    ):
        raise ValueError("Mismatched worm study subject")
    cases = list(wing._cases(c, args, layout, sections))
    sensors = nav.navigation_inputs()
    energy = nav.dynamic_power_inputs()
    swell = loop.sea_state(loop.spectrum(), True)
    jobs = []
    seeds = weather(limits, confirmed)
    for seed in seeds:
        stress = confirmed and seed in seeds[-limits["stressDraws"] :]
        for block, label, job in cases:
            if (
                block == "traffic"
                or label == "crossing"
                or block == "fault"
                and not stress
            ):
                continue
            s = job["scenario"]
            if s["actor"] is not None:
                raise ValueError("Unexpected actor in traffic-free drive study")
            variants = [(label, s)]
            if label == "beat":
                variants.append(("beatSwell", s | dict(jonswap=swell)))
            elif label == "Stuck":
                variants.append(("earlyJam", s | dict(onset=0.1)))
            for name, scene in variants:
                if not confirmed and name not in NORMAL:
                    continue
                ref = (
                    job
                    | sensors
                    | dict(
                        power=p,
                        dynamic_power=energy,
                        worm_tracking=True,
                        seed=seed,
                        policy="economy",
                        scenario=scene | dict(false_alarm=0.0),
                    )
                )
                index = dict(
                    block=block,
                    case=name,
                    seed=seed,
                    stress=stress and name in NORMAL,
                    heading=scene["heading"],
                    wind=scene["wind"],
                    aero=ref["section"]["stress"],
                )
                jobs.append((index, ref))
    return binding, c, jobs


def schedule(jobs, profiles, extra, workers, config):
    """Pair by template before selecting arms. Restrict stress to the same draws."""
    batch = dict(schema=1, workers=workers, config=config, jobs=[])
    indexes = []
    for index, job in jobs:
        group = profiles | extra if index["stress"] else profiles
        arms = {}
        for label, p in group.items():
            arms[label] = len(batch["jobs"])
            batch["jobs"].append(job if p is None else job | dict(worm=p))
        indexes.append(index | dict(arms=arms))
    return batch, indexes


def validate_run(batch, index, rows):
    """Check ordered inputs, coupled power reconciliation and paired identity."""
    wing._check_rows(rows, batch)
    ids = []
    for item in index:
        reference = batch["jobs"][item["arms"]["reference"]]
        for label, i in item["arms"].items():
            ids.append(i)
            row = rows[i]
            j, m = row["job"], row["metrics"]
            if {k: v for k, v in j.items() if k != "worm"} != reference:
                raise ValueError("Unmatched worm comparator")
            if label == "reference":
                state_power.verify_meter(row)
                continue
            r, d = m["worm"], m["dynamic_power"]
            worm.check_run(r)
            if (
                not math.isclose(r["elapsedS"] * 1000, m["time_ms"])
                or not math.isclose(r["busWh"], d["wh"]["wing"], abs_tol=1e-8)
                or not math.isclose(
                    d["wh"]["wing"], m["power"]["wh"]["wing"], abs_tol=1e-8
                )
                or not math.isclose(d["wh"]["battery"], m["used_wh"], abs_tol=1e-8)
                or r["peakW"] + 1e-7 < d["peak"]["wing"]
                or d["bridge_error_w"] > 1e-8
                or not math.isclose(r["standbyW"], j["worm"]["standbyW"])
            ):
                raise ValueError("Inconsistent coupled worm bus")
    if ids != list(range(len(rows))):
        raise ValueError("Omitted or reused worm study rows")


def _group(rows, pairs, label):
    scenario = [rows[p["arms"][label]] for p in pairs]
    data = [r["metrics"] for r in scenario]
    ref = [rows[p["arms"]["reference"]]["metrics"] for p in pairs]
    result = state_power.mission(data, ref)
    secs = result["seconds"]
    totals = {
        k: math.fsum(r["dynamic_power"]["wh"][k] for r in data)
        for k in ("wing", "rudder", "drives", "state", "scoped", "bus", "battery")
    }
    denom = result["coveredFinishes"]
    m = "worm" in data[0]
    travel = sum(x["power"]["wing_rad"] for x in ref)
    result.update(
        tracking=tracking(data),
        wh=totals,
        watts={k: v * 3600 / secs for k, v in totals.items()},
        perCoveredWh={k: v / denom if denom else None for k, v in totals.items()},
        perEligibleWh={
            k: v / result["eligible"] if result["eligible"] else None
            for k, v in totals.items()
        },
        peakWingW=max(r["dynamic_power"]["peak"]["wing"] for r in data),
        peakBusW=max(r["dynamic_power"]["peak"]["bus"] for r in data),
        wingRad=sum(r["power"]["wing_rad"] for r in data),
        maxStallS=max(
            r["worm"]["stallS"] if m else r["dynamic_power"]["wing"]["stall_s"]
            for r in data
        ),
        totalStallS=sum(
            r["worm"]["stallS"] if m else r["dynamic_power"]["wing"]["stall_s"]
            for r in data
        ),
        lostRetrievals=sum(
            a["retrieval_requests"] > b["retrieval_requests"]
            for a, b in zip(ref, data, strict=True)
        ),
        missedLossRequests=sum(
            r["job"]["scenario"]["fault"] in ("Dropout", "Combined", "ScanLoss")
            and not r["metrics"]["retrieval_requests"]
            for r in scenario
        ),
        unexposed=sum(
            r["job"]["scenario"]["fault"] != "None"
            and (
                r["metrics"]["time_ms"] <= 1000 * r["job"]["scenario"]["onset"]
                or r["metrics"]["request_ms"] is not None
                and r["metrics"]["request_ms"] < 1000 * r["job"]["scenario"]["onset"]
            )
            for r in scenario
        ),
        tripsWithoutRetrieval=sum(
            m and r["worm"]["tripped"] and not r["retrieval_requests"] for r in data
        ),
        trippedFinishes=sum(
            m and r["worm"]["tripped"] and r["terminal"] == "finish" for r in data
        ),
        unreportedFinishes=sum(
            r["terminal"] == "finish" and not r["retrieval_requests"] for r in data
        ),
        tripBatteryWh=math.fsum(
            r["used_wh"] for r in data if m and r["worm"]["tripped"]
        ),
        worm=worm.pool([r["worm"] for r in data]) if m else None,
    )
    result["travelFraction"] = result["wingRad"] / travel if travel else None
    return result


def summarize(rows, index, profiles, extra):
    """Compare ordinary, upwind, adverse and fault groups without pooling them."""
    ordinary = [p for p in index if p["block"] == "ordinary"]
    faults = [p for p in index if p["block"] == "fault"]

    def group(ps, arms=profiles):
        return {name: _group(rows, ps, name) for name in arms}

    def split(ps, field):
        return {
            str(k): group([p for p in ps if p[field] == k])
            for k in sorted({p[field] for p in ps})
        }

    out = dict(
        ordinary=group(ordinary),
        upwind=group([p for p in ordinary if p["case"] in UPWIND]),
        byCase=split(ordinary, "case"),
        bySeed=split(ordinary, "seed"),
        byAero=split(ordinary, "aero"),
    )
    if faults:
        stress = [p for p in ordinary if p["stress"]]
        # The initial-motor integration test probed the first weather draw.
        # Preserve the full registered block and show the other 15 separately.
        untouched = [
            p for p in ordinary if p["seed"] != min(s["seed"] for s in ordinary)
        ]
        out.update(
            untouched=group(untouched),
            untouchedUpwind=group([p for p in untouched if p["case"] in UPWIND]),
            faults=group(faults),
            byFault=split(faults, "case"),
            stress=group(stress, profiles | extra),
            stressUpwind=group(
                [p for p in stress if p["case"] in UPWIND], profiles | extra
            ),
        )
    return out


def tracking(data):
    """Compare actual position and active request at every plant interval start."""
    t = [m["worm_tracking"] for m in data]
    seconds = math.fsum(x["enabledS"] for x in t)
    if any(
        x["enabledS"] < 0
        or x["maxOverS"] > x["overS"] + 1e-8
        or x["withinBandS"] + x["overS"] > x["enabledS"] + 1e-8
        or not math.isclose(
            x["rmsErrorRad"] ** 2 * x["enabledS"], x["squaredErrorRad2S"], abs_tol=1e-7
        )
        for x in t
    ):
        raise ValueError("Inconsistent tracking duration or error")
    return dict(
        enabledS=seconds,
        rmsErrorRad=math.sqrt(math.fsum(x["squaredErrorRad2S"] for x in t) / seconds)
        if seconds
        else None,
        overFraction=math.fsum(x["overS"] for x in t) / seconds if seconds else None,
        withinFraction=math.fsum(x["withinBandS"] for x in t) / seconds
        if seconds
        else None,
        maxOverS=max(x["maxOverS"] for x in t),
    )


def assess(inputs):
    """Evaluate the native, per-configuration study objectives exactly once."""
    model = load_model()
    run = model.run_analysis(SCREEN, named_arguments=inputs)
    main = [v for v in run.verifications if not v.subcase]
    if len(main) != 1 or main[0].kind == "error":
        raise ValueError(f"Missing or erroneous OpenSysML worm verdict: {run}")
    outputs = scalar_outputs(model, SCREEN, run.outputs)
    return dict(
        inputs=inputs,
        outputs=numerical_value(
            {k: getattr(v, "literal_id", v) for k, v in outputs.items()}
        ),
        verdict=main[0].kind,
    )


def native_screen(report, bench, name):
    """Keep nominal voyage, powered stall, and bench authority distinct."""
    a, b, f = report["ordinary"][name], report["upwind"][name], report["faults"][name]
    if f["unexposed"] or report["faults"]["reference"]["unexposed"]:
        raise ValueError("Fault study did not expose every assigned fault")
    return assess(
        dict(
            speedRadS=bench["speedRadS"],
            standbyW=bench["standbyW"],
            lock=bench["locked"],
            meanW=a["watts"]["wing"],
            upwindW=b["watts"]["wing"],
            driveW=a["watts"]["drives"],
            upwindDriveW=b["watts"]["drives"],
            nUpwind=b["n"],
            finishedUpwind=b["finished"],
            lostCells=a["lost"],
            lostFinishes=a["lostFinishes"],
            newHazards=a["newHazards"] + f["newHazards"],
            lostRetrievals=f["lostRetrievals"],
            trips=a["worm"]["trips"],
        )
    )


def _choose(report, bench, replay, shortlist, limits):
    """Rank on development trials only, keeping each penalty visible."""
    ranks = []
    for i in shortlist:
        name = "trial" + str(i)
        a, b = report["ordinary"][name], report["upwind"][name]
        checks = [
            (s[name], s["reference"]) for s in (report["ordinary"], report["upwind"])
        ]
        tracking_ok = all(
            t["tracking"]["rmsErrorRad"]
            <= min(limits["maxRmsRad"], r["tracking"]["rmsErrorRad"])
            and t["travelFraction"] >= limits["minTravelFraction"]
            and t["tracking"]["overFraction"] <= r["tracking"]["overFraction"]
            for t, r in checks
        )
        # No evidence status or safety permission follows from this ordering.
        rank = [
            not all(worm.bench_flags(bench[name], limits).values()),
            a["newHazards"] + a["worm"]["trips"] + a["torqueViolations"],
            b["finished"] / b["n"] < limits["completion"],
            a["lostFinishes"],
            a["lost"],
            not replay[i]["trackingOK"],
            not tracking_ok,
            max(a["watts"]["drives"], b["watts"]["drives"]) >= limits["driveW"],
            max(a["watts"]["wing"], b["watts"]["wing"]),
            a["watts"]["wing"],
            a["tracking"]["rmsErrorRad"],
        ]
        ranks.append(dict(label=name, replayIndex=i, trackingOK=tracking_ok, rank=rank))
    return sorted(ranks, key=lambda r: r["rank"])


def _sources():
    return wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__, state_power.__file__, worm.__file__)
    }


def _write_record(out, inputs, build, start):
    validate(inputs["sources"])
    if sha(loop.WORK / "target/release/river") != build["sha256"]:
        raise ValueError("Worm solver executable changed")
    files = {
        p.relative_to(out).as_posix(): sha(p) for p in out.rglob("*") if p.is_file()
    }
    loop.write(
        out / "provenance.json",
        inputs | dict(artifacts=files, build=build, seconds=monotonic() - start),
    )


def _load_selection(folder, identity):
    receipt = read(folder / "provenance.json")
    if receipt["stage"] != "search" or any(
        signature(receipt[k]) != signature(v) for k, v in identity.items()
    ):
        raise ValueError("Changed model, source or search configuration")
    files = receipt["artifacts"]
    for name in SELECT_FILES:
        if name not in files or sha(folder / name) != files[name]:
            raise ValueError(f"Missing or modified freeze input {name}")
    for prefix in ("reference", "coupled"):
        for filename in ("batch.json", "index.json", "results.json"):
            key = prefix + "/" + filename
            if key not in files or sha(folder / key) != files[key]:
                raise ValueError("Development evidence changed")
    leader = read(folder / "leader.json")
    selected = read(folder / "selected.json")
    replay = read(folder / "replay.json")
    shortlist = [entry["replayIndex"] for entry in leader["order"]]
    if sorted(shortlist) != worm.finalists(replay) or leader["order"] != _choose(
        read(folder / "summary.json"),
        read(folder / "bench.json"),
        replay,
        sorted(shortlist),
        identity["limits"],
    ):
        raise ValueError("Frozen development ranking changed")
    if replay[leader["order"][0]["replayIndex"]]["profile"] != selected or leader[
        "profileHash"
    ] != signature(selected):
        raise ValueError("Frozen selection and replay leader differ")
    return selected, receipt["build"]


def _bench(binary, profiles, workers):
    names = [k for k, v in profiles.items() if v is not None]
    runs = worm.evaluate(binary, [profiles[k] for k in names], workers)
    return {k: r["dyno"] for k, r in zip(names, runs, strict=True)}


def _repeat(rows, batch, index, binary):
    seen = set()
    ids = []
    for p in index:
        k = p["case"], p["stress"]
        if k not in seen:
            seen.add(k)
            ids.extend(p["arms"].values())
    check = batch | dict(
        workers=1 if batch["workers"] > 1 else 2, jobs=[batch["jobs"][i] for i in ids]
    )
    for i, r in zip(ids, loop.execute(binary, check), strict=True):
        if any(rows[i][k] != r[k] for k in ("job", "metrics", "trace")):
            raise ValueError(f"Non-repeatable worm-drive job {i}")
    return ids


def design(out, inputs, config, jobs, workers, start):
    """Record shaft duties, rank design alternatives and seal a development-only selection."""
    limits, profiles = inputs["limits"], inputs["motors"]
    reference = dict(
        schema=1,
        workers=workers,
        config=config,
        jobs=[j | dict(worm_duty=True) for _, j in jobs],
    )
    index = [p for p, _ in jobs]
    rows, build = wing._fresh(out / "reference", reference, index)
    binary = "../../../build/analysis/sailing-loop/target/release/river"
    wing._check_rows(rows, reference)
    print(f"{len(rows)} reference duties", flush=True)
    hardware, replay = worm.search(
        binary, profiles, limits, rows, [p["case"] in UPWIND for p in index], workers
    )
    loop.write(out / "hardware.json", hardware)
    loop.write(out / "replay.json", replay)
    shortlist = worm.finalists(replay)
    contenders = {"reference": None, "initial": profiles[INITIAL]} | {
        "trial" + str(i): replay[i]["profile"] for i in shortlist
    }
    batch, index = schedule(jobs, contenders, {}, workers, config)
    bench = _bench(binary, contenders, workers)
    coupled, build2 = wing._fresh(out / "coupled", batch, index)
    if build != build2:
        raise ValueError("Drive binary changed between stages")
    validate_run(batch, index, coupled)
    for a, p in zip(rows, index, strict=True):
        b = coupled[p["arms"]["reference"]]
        if {k: v for k, v in a["metrics"].items() if k != "worm_duty"} != b["metrics"]:
            raise ValueError("Duty instrumentation changed the reference")
    summary = summarize(coupled, index, contenders, {})
    order = _choose(summary, bench, replay, shortlist, limits)
    name = order[0]["label"]
    winner = contenders[name]
    leader = dict(
        order=order,
        profileHash=signature(winner),
        designs=replay[order[0]["replayIndex"]]["designs"],
    )
    for key, v in (
        ("summary", summary),
        ("selected", winner),
        ("leader", leader),
        ("bench", bench),
    ):
        loop.write(out / (key + ".json"), v)
    _write_record(
        out, inputs | dict(stage="search", seeds=weather(limits, False)), build, start
    )
    print(
        "Sealed",
        leader["designs"],
        name,
        winner["sleepMs"],
        winner["wakeBandRad"],
        order[0]["rank"],
        flush=True,
    )


def confirm(out, folder, inputs, config, jobs, workers, start):
    """Compare the unchanged reference and both coupled assemblies on new draws."""
    winner, build = _load_selection(folder, inputs)
    limits = inputs["limits"]
    arms = {"reference": None, "initial": inputs["motors"][INITIAL], "selected": winner}
    extra = worm.stress(winner, limits)
    batch, index = schedule(jobs, arms, extra, workers, config)
    binary = loop.build()
    if sha((loop.CRATE / binary).resolve()) != build["sha256"]:
        raise ValueError("Executable differs from sealed design")
    bench = _bench(binary, arms | extra, workers)
    print(f"Running {len(batch['jobs'])} coupled jobs", flush=True)
    rows, actual = wing._fresh(out, batch, index)
    if build != actual:
        raise ValueError("Compiler or executable changed")
    validate_run(batch, index, rows)
    repeat = _repeat(rows, batch, index, binary)
    report = summarize(rows, index, arms, extra)
    report["native"] = {
        k: native_screen(report, bench[k], k) for k in ("initial", "selected")
    }
    loop.write(out / "summary.json", report)
    loop.write(out / "bench.json", bench)
    (out / "worm-study.svg").write_text(chart(report, bench, limits), encoding="utf-8")
    _write_record(
        out,
        inputs
        | dict(
            stage="confirm",
            seeds=weather(limits, True),
            repeat=repeat,
            selected=winner,
            developmentManifest=sha(folder / "provenance.json"),
        ),
        build,
        start,
    )
    for k, r in report["ordinary"].items():
        b = report["upwind"][k]
        print(
            k,
            "wing W",
            r["watts"]["wing"],
            "upwind W",
            b["watts"]["wing"],
            "upwind",
            b["finished"],
            b["n"],
            "lost cells",
            r["lost"],
            "strip Wh",
            r["perCoveredWh"]["battery"],
            "screen",
            report["native"].get(k, {}).get("verdict"),
        )


@execution_session()
def run(out, workers=6, freeze=None):
    """Write one stage in a fresh folder, preserving all schedules and provenance."""
    if out.exists() or not 1 <= workers <= 32:
        raise ValueError("Use a fresh output directory and 1..32 workers")
    start = monotonic()
    sources = _sources()
    limits = analysis_values(SEARCH)
    motors = nav.worm_profiles()
    binding, c, jobs = templates(limits, freeze is not None)
    inputs = dict(
        sources=sources,
        modelHash=load_model().hash,
        runtime=REVISION,
        binding=binding,
        limits=limits,
        motors=motors,
        native=[
            wing.CANDIDATE,
            loop.CONFIG,
            loop.MASS,
            loop.SPECTRUM,
            loop.POWER,
            nav.MEMS,
            nav.FILTER,
            nav.HEAVE,
            nav.DRIVE_ENERGY,
            nav.STATE_POWER,
            "BlueDogWormDrive::Inputs",
            "BlueDogWormDrive::Motors",
            SEARCH,
            SCREEN,
        ],
    )
    if freeze is None:
        design(out, inputs, c, jobs, workers, start)
    else:
        confirm(out, freeze, inputs, c, jobs, workers, start)


def chart(report, bench, limits):
    """Return a self-contained comparison of held-out duty and bench margins."""
    from html import escape

    sets = (
        ("reference", "Original W105 meter"),
        ("initial", "Initial worm drive"),
        ("selected", "Search candidate"),
    )
    peak = max(
        max(report[cohort][k]["watts"]["wing"] for k, _ in sets)
        for cohort in ("ordinary", "upwind")
    )
    scale = 378 / max(peak, limits["targetW"])
    art = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1152 635" role="img" aria-labelledby="title desc">',
        '<title id="title">Energy and coverage on unseen weather</title>',
        '<desc id="desc">Wing bus demand across all attempts and the upwind subset, with strip coverage, lost reference locations and shaft capability.</desc>',
        '<rect width="1152" height="635" fill="#f4f8fa"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#132f42">',
    ]

    def text(x, y, value, size=17, bold=0, end=0):
        anchor = "end" if end else "start"
        art.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 400}" text-anchor="{anchor}">{escape(str(value))}</text>'
        )

    text(38, 49, "Wing demand and scientific coverage", 32, 1)
    n = report["ordinary"]["reference"]["n"]
    u = report["upwind"]["reference"]["n"]
    text(
        38,
        84,
        f"W105 economy   /   {n} voyages per drive   /   {u} upwind   /   All attempts count",
        19,
    )
    for x, c, s in ((234, "#076e65", "Ordinary"), (381, "#3763a8", "Upwind")):
        art.append(f'<rect x="{x}" y="115" width="17" height="17" fill="{c}"/>')
        text(x + 22, 130, s)
    for x, s in (
        (715, "Wing W"),
        (839, "Covered"),
        (967, "Cells lost"),
        (1110, "Wh / strip"),
    ):
        text(x, 130, s, 16, 1, 1)
    for i, (key, name) in enumerate(sets):
        y = 182 + 95 * i
        text(38, y + 14, name, 18, 1)
        for d, block, color in ((0, "ordinary", "#076e65"), (31, "upwind", "#3763a8")):
            r = report[block][key]
            w = r["watts"]["wing"]
            art.append(
                f'<rect x="234" y="{y + d - 18}" width="{w * scale:.2f}" height="21" fill="{color}"/>'
            )
            for x, v in (
                (715, f"{w:.3f}"),
                (839, f"{r['coveredFinishes']}/{r['n']}"),
                (967, r["lost"]),
                (
                    1110,
                    f"{r['perCoveredWh']['battery']:.3f}"
                    if r["coveredFinishes"]
                    else "—",
                ),
            ):
                text(x, y + d, v, 17, 0, 1)
    x = 234 + limits["targetW"] * scale
    art.append(
        f'<path d="M{x:.2f} 149 v261" stroke="#a14511" stroke-dasharray="6 4" stroke-width="3"/>'
    )
    text(
        38,
        447,
        f"Dashed line at {limits['targetW']:.2f} W. Each covered strip finishes with all six locations sampled.",
        18,
    )
    text(
        38,
        478,
        "Cells lost counts missing paired locations. Wh / strip includes all battery use in the group.",
        18,
    )
    art.append('<path d="M38 506 H1110" stroke="#7d97a8"/>')
    t = bench["selected"]
    text(38, 547, f"Candidate at {limits['rating']:.2f} N m external load", 21, 1)
    text(
        38,
        582,
        f"Unrestricted bench {t['speedRadS']:.2f} rad/s   ·   Installed torque limit {t['governedSpeedRadS']:.2f} rad/s   ·   Target {limits['rate']:.2f} rad/s",
        19,
    )
    return "\n".join(art + ["</g></svg>"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument(
        "--freeze",
        type=Path,
        help="Confirm a sealed design directory using the independent reserved schedule",
    )
    run(**vars(parser.parse_args()))
