"""Freeze a sensored worm-drive assembly and test it on new W105 weather.

Design reads only development duties and prior, named regression cases.
Confirmation rechecks the complete selection and operator settings before
using separate weather. Counts and means include failed attempts. All
voyages use the same W105 controller, sail, hull and sample eligibility.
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
    analysis_values,
    load_model,
    scalar_outputs,
    numerical_value,
)
from tools.boat_analysis.optimization import worm_assembly as bank
from tools.boat_analysis.optimization.wing import signature

from . import worm_study as old
from .avoidance_challenge import read, sha

SCREEN = "BlueDogWormAssembly::Screen"
SEARCH = "BlueDogWormAssembly::Search"
HEALTH = "BlueDogWingHealth::Inputs"
JAMS = ("earlyJam", "Stuck", "lateJam")


def limits():
    """Load the new settings and all inherited V1 operating limits."""
    return analysis_values(old.SEARCH) | analysis_values(SEARCH)


def prior():
    """Reconstruct the frozen low-demand 200:1 comparator from native inputs."""
    from tools.boat_analysis.optimization import worm

    drive = next(
        p
        for g, p in worm.candidates(nav.worm_profiles(), analysis_values(old.SEARCH))
        if g == dict(motor="2250S012BX4", teeth=40, starts=1, quotient=12, preRatio=5)
    )
    return drive | dict(wakeBandRad=0.012, sleepMs=20)


def cases(p, confirmed):
    """Use the legacy six-route template with explicit independent schedules."""
    dev = set(old.weather(p, False)) | set(p["trainChallengeSeeds"])
    fresh = set(old.weather(p, True))
    if dev & fresh:
        raise ValueError("Prior regression leaked into confirmation")
    # The existing six-case generator calls its full schedule 'reserved'.
    # Supply design seeds in those slots when generating design cases.
    schedule = (
        p
        if confirmed
        else p
        | dict(
            developmentFirst=p["reservedFirst"],
            developmentDraws=p["reservedDraws"],
            reservedFirst=p["developmentFirst"],
            reservedDraws=p["developmentDraws"],
            stressDraws=1,
        )
    )
    binding, c, jobs = old.templates(schedule, True)
    out = []
    for i, j in jobs:
        if (i["seed"] in fresh) != confirmed:
            raise ValueError("Wrong weather cohort")
        out.append((i, j))
        if i["case"] == "Stuck":
            out.append(
                (
                    i | dict(case="lateJam"),
                    j | dict(scenario=j["scenario"] | dict(onset=p["lateJamS"])),
                )
            )
    return binding, c, out


def challenge(p, jobs):
    """Run the original rough-water misses and their mirrored controls."""
    sample = [
        (i, j)
        for i, j in jobs
        if i["case"] == "rough" and i["seed"] == p["developmentFirst"]
    ]
    return [
        (i | dict(seed=s, stress=False), j | dict(seed=s))
        for s in [p["developmentFirst"], *p["trainChallengeSeeds"]]
        for i, j in sample
        if i["aero"] == (s != p["developmentFirst"])
    ]


def health(rows, indices, arm, transport):
    """Count independent shaft trips, delivered reports and retrieval orders."""
    data = [rows[i["arms"][arm]] for i in indices]
    records = []
    for r in data:
        m = r["metrics"]
        h = m["worm_health"]
        a, b, c = h["tripMs"], h["reportMs"], h["retrievalMs"]
        onset = round(1000 * r["job"]["scenario"]["onset"])
        if (
            a is not None
            and (a < 0 or a > m["time_ms"])
            or b is not None
            and (a is None or b < a or b > m["time_ms"])
            or (a is not None) != m["worm"]["tripped"]
            or c != m["request_ms"]
            or h["firstDemandMs"] is not None
            and not onset
            <= h["firstDemandMs"]
            <= (a if a is not None else m["time_ms"])
        ):
            raise ValueError("Inconsistent health event ordering")
        records.append(
            dict(
                onset=onset,
                trip=a,
                report=b,
                request=m["request_ms"],
                cause=h["reason"],
                exercised=h["firstDemandMs"],
                terminal=m["terminal"],
                end=m["time_ms"],
            )
        )

    def timely(r):
        # A local trip before the injected seizure is an actual failed
        # exposure. Retain it in the denominator, with no jam credit.
        return (
            r["report"] is not None
            and r["exercised"] is not None
            and r["trip"] >= r["onset"]
            and r["cause"] == "stall"
            and r["report"] - r["trip"] <= transport["maxAgeMs"]
        )

    return dict(
        attempts=len(data),
        prematureTrips=sum(
            r["trip"] is not None and r["trip"] < r["onset"] for r in records
        ),
        trips=sum(r["trip"] is not None for r in records),
        reports=sum(timely(r) for r in records),
        retrievals=sum(
            r["request"] is not None and r["request"] >= r["onset"] for r in records
        ),
        notifiedRetrievals=sum(
            timely(r) and r["request"] is not None and r["request"] >= r["report"]
            for r in records
        ),
        finished=sum(r["terminal"] == "finish" for r in records),
        maxReportLatencyMs=max(
            (r["report"] - r["trip"] for r in records if r["report"] is not None),
            default=None,
        ),
        maxDetectionMs=max(
            (r["trip"] - r["onset"] for r in records if r["trip"] is not None),
            default=None,
        ),
        records=records,
    )


def summary(rows, index, arms, extra, transport):
    """Preserve the common cohort masks and add delivered health and electronics."""
    report = old.summarize(rows, index, arms, extra)
    # This registration never uses the first holdout case in integration.
    report.pop("untouched", None)
    report.pop("untouchedUpwind", None)
    jams = [p for p in index if p["case"] in JAMS]
    report["jam"] = {}
    for arm, p in arms.items():
        if not p or not p.get("v2"):
            continue
        if jams:
            report["jam"][arm] = health(rows, jams, arm, transport)
        for name in ("ordinary", "upwind"):
            spans = [
                rows[i["arms"][arm]]["metrics"]["worm"]
                for i in index
                if i["block"] == "ordinary"
                and (name == "ordinary" or i["case"] in old.UPWIND)
            ]
            report[name][arm]["electronicsWh"] = {
                k: math.fsum(s[k] for s in spans)
                for k in (
                    "conductionWh",
                    "gateWh",
                    "capacitiveWh",
                    "switchingWh",
                    "monitorWh",
                    "rippleCopperWh",
                )
            }
    return report


def check_batch(rows, index, batch):
    """Reject heterogeneous retries, energy inconsistencies and missing telemetry."""
    wing._check_rows(rows, batch)
    keys = []
    for case in index:
        ref = batch["jobs"][case["arms"]["reference"]]
        for name, i in case["arms"].items():
            keys.append(i)
            j, m = rows[i]["job"], rows[i]["metrics"]
            if {k: v for k, v in j.items() if k != "worm"} != ref:
                raise ValueError("Heterogeneous weather or vessel")
            if name == "reference":
                old.state_power.verify_meter(rows[i])
                continue
            w, d = m["worm"], m["dynamic_power"]
            standby = j["worm"]["standbyW"]
            if v2 := j["worm"].get("v2"):
                if "worm_health" not in m:
                    raise ValueError("Missing drive health observations")
                bank.check_losses(w)
                standby += 1000 * v2["monitorJ"] / v2["monitorMs"]
            else:
                bank.worm.check_run(w)
            if not (
                math.isclose(w["standbyW"], standby)
                and math.isclose(w["elapsedS"] * 1000, m["time_ms"])
                and math.isclose(w["busWh"], d["wh"]["wing"], abs_tol=1e-8)
                and math.isclose(w["busWh"], m["power"]["wh"]["wing"], abs_tol=1e-8)
                and math.isclose(d["wh"]["battery"], m["used_wh"], abs_tol=1e-8)
                and w["peakW"] + 1e-7 >= d["peak"]["wing"]
                and d["bridge_error_w"] <= 1e-8
            ):
                raise ValueError("Incomplete drive or inconsistent bus")
    if keys != list(range(len(rows))):
        raise ValueError("Duplicate or omitted coupled jobs")


def coupled(path, config, jobs, arms, extra, workers, transport):
    """Preserve raw schedule and run all selected arms on identical disturbances."""
    batch, index = old.schedule(jobs, arms, extra, workers, config)
    print(path.name, len(batch["jobs"]), "coupled jobs", flush=True)
    rows, build = wing._fresh(path, batch, index)
    check_batch(rows, index, batch)
    return rows, batch, index, build


def order(replay, idx, result, screen, p, pressure=None):
    """Rank the paired challenge, completion and faults ahead of wing demand."""
    ranked = []
    for n in idx:
        label = f"trial{n}"
        r = result["ordinary"][label]
        lost = r["lost"]
        failures = r["worm"]["trips"] + r["newHazards"] + r["torqueViolations"]
        q = replay[n]
        trip = 0
        if screen:
            failures += (
                sum(
                    screen[label][k]
                    for k in ("newHazards", "torqueViolations", "lostFinishes")
                )
                + screen[label]["worm"]["trips"]
            )
            lost += screen[label]["lost"]
        flags = not all(q["benchFlags"].values())
        if pressure:
            b = result["upwind"][label]
            wing_w = max(r["watts"]["wing"], b["watts"]["wing"])
            d = result["faults"][label]
            h = result["jam"][label]
            trip = (
                h["attempts"]
                - h["notifiedRetrievals"]
                + d["missedLossRequests"]
                + d["unexposed"]
            )
            failures += d["newHazards"]
            guard = (
                b["finished"] < p["completion"] * b["n"]
                or max(r["watts"]["drives"], b["watts"]["drives"]) >= p["driveW"]
            )
        else:
            wing_w = max(q["ordinary"]["meanW"], q["upwind"]["meanW"])
            guard = False
        rank = [
            flags,
            failures,
            trip,
            guard,
            r["lostFinishes"],
            lost,
            not q["trackingOK"],
            wing_w >= p["targetW"],
            not q["hotStart"],
            wing_w,
            r["tracking"]["rmsErrorRad"] or math.inf,
            n,
        ]
        if not bank.worm._finite(rank):
            raise ValueError("Unscorable tracking")
        ranked.append(dict(label=label, replayIndex=n, rank=rank))
    return sorted(ranked, key=lambda r: r["rank"])


def _next(ordering, replay):
    # Include one high-tracking and one high-speed alternative even when
    # the measured duties strongly favor a single reduction.
    candidates = [r["replayIndex"] for r in ordering]

    def key(k):
        return replay[k]

    return list(
        dict.fromkeys(
            candidates[:10]
            + [
                min(candidates, key=lambda k: key(k)["ordinary"]["rmsErrorRad"]),
                max(candidates, key=lambda k: key(k)["hot"]["speedRadS"]),
            ]
        )
    )


def _arms(replay, ids):
    return {"reference": None, "previous": prior()} | {
        f"trial{i}": replay[i]["profile"] for i in ids
    }


def design(out, inputs, c, jobs, workers, start):
    """Identify hardware and close the loop before sealing the selected profile."""
    p = inputs["limits"]
    transport = inputs["transport"]
    recorded = [
        (i, j | dict(worm_duty=True))
        for i, j in jobs
        if i["block"] == "ordinary"
        and i["seed"] == p["developmentFirst"]
        and i["case"] in old.NORMAL
        and (i["wind"][1] < 0) == i["aero"]
    ]
    # Two common histories for each case. The full coupled stage uses both brackets.
    if len(recorded) != 8 or len({i["case"] for i, j in recorded}) != 4:
        raise ValueError("Expected eight recorded W105 duties")
    rows, _, _, build = coupled(
        out / "reference", c, recorded, {"reference": None}, {}, workers, transport
    )
    binary = loop.build()
    hardware, transfer, replay = bank.search(
        binary,
        nav.worm_grid(),
        p,
        workers,
        nav.worm_v2_stress,
        rows,
        [i["case"] in old.UPWIND for i, j in recorded],
    )
    for name, value in (
        ("hardware", hardware),
        ("transfer", transfer),
        ("replay", replay),
    ):
        loop.write(out / (name + ".json"), value)
    ids = bank.shortlist(replay, 64)
    arms = _arms(replay, ids)
    narrow = challenge(p, jobs)
    rows, _, index, actual = coupled(
        out / "rough", c, narrow, arms, {}, workers, transport
    )
    if actual != build:
        raise ValueError("Separate solver builds")
    screen = {name: old._group(rows, index, name) for name in arms}
    choices = order(replay, ids, dict(ordinary=screen), None, p)
    print(
        "Rough with no lost cells, no trips",
        sum(
            not x["lost"] and not x["lostFinishes"] and not x["worm"]["trips"]
            for k, x in screen.items()
            if k.startswith("trial")
        ),
        flush=True,
    )
    loop.write(out / "rough-screen.json", screen)
    ids = _next(choices, replay)
    arms = _arms(replay, ids)
    rows, _, index, actual = coupled(
        out / "coupled", c, jobs, arms, {}, workers, transport
    )
    if actual != build:
        raise ValueError("Changed solver between trials")
    report = summary(rows, index, arms, {}, transport)
    ranking = order(replay, ids, report, screen, p, True)
    selected = replay[ranking[0]["replayIndex"]]
    winner = selected["profile"]
    book = dict(
        order=ranking,
        designs=selected["designs"],
        profileHash=signature(winner),
        shortlist=choices,
    )
    for name, value in (("summary", report), ("selected", winner), ("leader", book)):
        loop.write(out / (name + ".json"), value)
    old._write_record(out, inputs | dict(stage="design"), build, start)
    print("Sealed", book["designs"], ranking[0], flush=True)


def frozen(folder, inputs):
    """Reject any change to the recorded environment, solver or development ranking."""
    m = read(folder / "provenance.json")
    if m["stage"] != "design" or any(
        signature(v) != signature(m[k]) for k, v in inputs.items()
    ):
        raise ValueError("Wrong configuration, implementation or experiment")
    validate(m["sources"])
    required = {
        "replay.json",
        "leader.json",
        "summary.json",
        "selected.json",
        "rough-screen.json",
        "hardware.json",
        "transfer.json",
    } | {
        f"{stage}/{key}.json"
        for stage in ("reference", "rough", "coupled")
        for key in ("batch", "results", "index")
    }
    if not required.issubset(m["artifacts"]) or any(
        sha(folder / k) != v for k, v in m["artifacts"].items()
    ):
        raise ValueError("Missing or changed design records")
    rows = read(folder / "replay.json")
    leader = read(folder / "leader.json")
    p = inputs["limits"]
    screen = read(folder / "rough-screen.json")
    choices = order(rows, bank.shortlist(rows, 64), dict(ordinary=screen), None, p)
    ranking = order(
        rows, _next(choices, rows), read(folder / "summary.json"), screen, p, True
    )
    winner = read(folder / "selected.json")
    if (
        choices != leader["shortlist"]
        or ranking != leader["order"]
        or signature(winner) != leader["profileHash"]
        or winner != rows[ranking[0]["replayIndex"]]["profile"]
    ):
        raise ValueError("Inconsistent leader")
    return winner, m["build"]


def transport_checks(path, selected, p, t, c, workers, ordinary, rows, index):
    """Exercise packet suppression, corruption, joint faults and censored seizures.

    Last-interval jams challenge observability. Derive the onset from a
    healthy paired run, then execute independently. No future event or
    seizure status reaches the onboard controller. Include the censored
    count separately, outside exercised jams.
    """
    time = p["healthFaultMs"]
    end = p["healthRestoreMs"]
    marks = dict(
        missing=dict(dropFromMs=0, dropToMs=end),
        stale=dict(dropFromMs=time, dropToMs=end),
        corrupt=dict(corruptMs=time),
        oneMiss=dict(dropFromMs=time, dropToMs=time + t["periodMs"]),
    )
    tests = []
    for (i, j), pair in zip(ordinary, index, strict=True):
        if not i["stress"] or i["case"] != "straight":
            continue
        nominal = rows[pair["arms"]["candidate"]]
        onset = (nominal["metrics"]["time_ms"] - j["step_ms"]) / 1000
        for name, mask in marks.items():
            tests.append((name, j | dict(worm=selected, worm_health=mask)))
        tests.append(
            (
                "latent",
                j
                | dict(
                    worm=selected,
                    scenario=j["scenario"] | dict(fault="Stuck", onset=onset),
                ),
            )
        )
        tests.append(
            (
                "jamAndLoss",
                j
                | dict(
                    worm=selected,
                    worm_health=marks["stale"],
                    scenario=j["scenario"] | dict(fault="Stuck", onset=time / 1000),
                ),
            )
        )
    batch = dict(schema=1, workers=workers, config=c, jobs=[j for _, j in tests])
    raw, build = wing._fresh(path, batch, [name for name, _ in tests])
    wing._check_rows(raw, batch)
    summary = []
    for (case, j), r in zip(tests, raw, strict=True):
        m = r["metrics"]
        bank.check_losses(m["worm"])
        h = m["worm_health"]
        summary.append(
            dict(
                case=case,
                seed=j["seed"],
                requestMs=m["request_ms"],
                terminal=m["terminal"],
                elapsedMs=m["time_ms"],
                onsetMs=j["scenario"]["onset"] * 1000
                if case == "latent"
                else (0 if case == "missing" else time),
                **h,
            )
        )
    adverse = [r for r in summary if r["case"] not in ("latent", "oneMiss", "missing")]
    expected = dict(corrupt="corrupt", stale="stale", jamAndLoss="stale")
    passed = sum(
        r["requestMs"] is not None
        and r["onsetMs"]
        <= r["requestMs"]
        <= r["onsetMs"] + t["periodMs"] + t["maxAgeMs"]
        and r["terminal"] == "await_team"
        and r["reason"] == expected[r["case"]]
        for r in adverse
    )
    missed = [r for r in summary if r["case"] == "oneMiss"]
    latent = [r for r in summary if r["case"] == "latent"]
    if (
        not adverse
        or not missed
        or not latent
        or any(r["elapsedMs"] <= r["onsetMs"] for r in latent)
    ):
        raise ValueError("Missing monitor or censored jam exposure")
    return dict(
        monitorFailures=len(adverse),
        monitorRetrievals=passed,
        singleMissFalseAlarms=sum(r["requestMs"] is not None for r in missed),
        missingStartupRecovered=sum(
            r["case"] == "missing"
            and r["firstMs"] is not None
            and r["firstMs"] >= end
            and r["terminal"] == "finish"
            for r in summary
        ),
        latent=len(latent),
        latentDemand=sum(r["firstDemandMs"] is not None for r in latent),
        latentTrips=sum(r["tripMs"] is not None for r in latent),
        data=summary,
    ), build


def assess(inputs):
    """Apply the native assembly verification and retain independent outcomes."""
    model = load_model()
    run = model.run_analysis(SCREEN, named_arguments=inputs)
    main = [v for v in run.verifications if not v.subcase]
    if len(main) != 1 or main[0].kind == "error":
        raise ValueError("Missing or erroneous assembly verdict")
    values = scalar_outputs(model, SCREEN, run.outputs)
    outputs = numerical_value(
        {k: getattr(v, "literal_id", v) for k, v in values.items()}
    )
    return dict(inputs=inputs, outputs=outputs, verdict=main[0].kind)


def verify(report, bench, monitor):
    """Assess the actual cohort, retaining governing limitations next to power."""
    old_inputs = old.native_screen(report, bench["dyno"], "candidate")["inputs"]
    h = report["jam"]["candidate"]
    values = old_inputs | dict(
        lock=bench["hold"]["static"] and bench["hold"]["dynamic"],
        slipperyLock=bench["slippery"]["static"],
        slipperyDynamicLock=bench["slippery"]["dynamic"],
        governedMarginSpeedRadS=bench["dyno"]["marginSpeedRadS"],
        jamAttempts=h["attempts"],
        jamReports=h["reports"],
        jamRetrievals=h["notifiedRetrievals"],
        monitorFailures=monitor["monitorFailures"],
        monitorRetrievals=monitor["monitorRetrievals"],
    )
    return assess(values)


def chart(report, p):
    """Draw energy, sampling and recovery tradeoffs from matching held-out jobs."""
    from html import escape

    rows = [
        ("reference", "W105 meter"),
        ("previous", "Prior 200:1"),
        ("candidate", "New assembly"),
    ]
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1100 636" role="img" aria-labelledby="title">',
        '<title id="title">W105 wing assembly comparison on independent weather</title>',
        '<rect width="1100" height="636" fill="#f4f8fa"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#123c51">',
    ]

    def text(x, y, s, size=18, bold=False, end=False):
        anchor = "end" if end else "start"
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 400}" text-anchor="{anchor}">{escape(str(s))}</text>'
        )

    text(30, 44, "What does a useful sampling strip cost?", 30, True)
    text(
        30,
        79,
        f"Matched voyages on {p['reservedDraws']} fresh weather draws. Upwind runs are a subset of all attempts.",
    )
    for x, s in [
        (30, "Wing"),
        (232, "Wing bus mW"),
        (692, "Covered"),
        (795, "Lost cells"),
        (897, "Trips"),
        (1067, "Battery Wh/strip"),
    ]:
        text(x, 129, s, 17, True, x > 232)
    scale = 295 / max(
        report[k][name]["watts"]["wing"]
        for name, _ in rows
        for k in ("ordinary", "upwind")
    )
    for i, (name, label) in enumerate(rows):
        y = 172 + 87 * i
        text(30, y + 13, label, 19, True)
        for off, group, color in [
            (0, "ordinary", "#08675f"),
            (30, "upwind", "#2c5fa1"),
        ]:
            r = report[group][name]
            power = r["watts"]["wing"]
            parts.append(
                f'<rect x="232" y="{y + off - 16}" width="{scale * power:.2f}" height="19" fill="{color}"/>'
            )
            cost = r["perCoveredWh"]["battery"]
            for x, s in [
                (597, f"{power * 1000:.1f}"),
                (692, f"{r['coveredFinishes']}/{r['n']}"),
                (795, r["lost"]),
                (897, r["worm"]["trips"] if r["worm"] else "—"),
                (1067, f"{cost:.3f}" if cost is not None else "—"),
            ]:
                text(x, y + off, s, end=True)
    x = 232 + p["targetW"] * scale
    parts.append(
        f'<path d="M{x:.2f} 145 V396" stroke="#b64e15" stroke-width="3" stroke-dasharray="5 4"/>'
    )
    for x, label, color in [
        (30, "All attempts", "#08675f"),
        (225, "Upwind", "#2c5fa1"),
    ]:
        parts.append(f'<rect x="{x}" y="417" width="18" height="18" fill="{color}"/>')
        text(x + 25, 433, label)
    text(393, 433, f"Dashed line at {p['targetW'] * 1000:.0f} mW")
    text(
        30,
        478,
        "A covered strip finishes with every cell sampled. Battery cost includes failed attempts.",
    )
    text(
        30,
        512,
        "Lost cells compare each trial with its own W105 reference. Trips count local protection events.",
    )
    h = report["jam"]["candidate"]
    text(
        30,
        568,
        f"Separate jam challenges   •   {h['reports']} reports   •   {h['retrievals']} retrievals   •   {h['attempts']} exposed runs",
        20,
        True,
    )
    text(
        30,
        605,
        "The power-off, high-load and missing-report tests are separate from ordinary route performance.",
    )
    return "\n".join(parts + ["</g></svg>"])


def confirm(out, inputs, c, jobs, folder, workers, start):
    """Reproduce the sealed design on unobserved weather and component stresses."""
    winner, expected = frozen(folder, inputs)
    arms = dict(reference=None, previous=prior(), candidate=winner)
    p = inputs["limits"]
    extra = nav.worm_v2_stress(winner, p)
    binary = loop.build()
    if sha((loop.CRATE / binary).resolve()) != expected["sha256"]:
        raise ValueError("Changed solver")
    t = inputs["transport"]
    checks = bank.inspect(binary, [winner], p, workers, nav.worm_v2_stress)[0]
    bench = {
        name: r["dyno"]
        for name, r in zip(
            ["candidate", "previous", *extra],
            bank.evaluate(binary, [winner, prior(), *extra.values()], workers),
            strict=True,
        )
    }
    rows, batch, index, build = coupled(
        out / "coupled", c, jobs, arms, extra, workers, t
    )
    monitor, actual = transport_checks(
        out / "monitor", winner, p, t, c, workers, jobs, rows, index
    )
    if build != expected or actual != expected:
        raise ValueError("Different executable under challenge")
    report = summary(rows, index, arms, extra, t)
    report["native"] = verify(report, checks, monitor)
    report["monitor"] = monitor
    repeat = old._repeat(rows, batch, index, binary)
    for key, data in (
        ("summary", report),
        ("bench", bench),
        ("hold", checks),
        ("selected", winner),
    ):
        loop.write(out / (key + ".json"), data)
    (out / "assembly.svg").write_text(chart(report, p), encoding="utf-8")
    old._write_record(
        out,
        inputs
        | dict(
            stage="confirmation",
            designManifest=sha(folder / "provenance.json"),
            repeat=repeat,
        ),
        build,
        start,
    )
    print("Verification", report["native"], flush=True)


@execution_session()
def run(out, folder=None, workers=6):
    """Run one design or confirmation stage into an unused output folder."""
    if out.exists() or not 1 <= workers <= 32:
        raise ValueError("Use a fresh folder and 1..32 workers")
    start = monotonic()
    p = limits()
    binding, config, jobs = cases(p, folder is not None)
    sources = old._sources() | {
        Path(f).resolve().relative_to(loop.ROOT).as_posix(): digest(f)
        for f in (__file__, bank.__file__)
    }
    inputs = dict(
        sources=sources,
        runtime=REVISION,
        modelHash=load_model().hash,
        binding=binding,
        limits=p,
        transport=analysis_values(HEALTH),
        previous=prior(),
        hardware=nav.worm_assemblies(),
    )
    if folder is None:
        design(out, inputs, config, jobs, workers, start)
    else:
        confirm(out, inputs, config, jobs, folder, workers, start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--freeze", dest="folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    run(**vars(parser.parse_args()))
