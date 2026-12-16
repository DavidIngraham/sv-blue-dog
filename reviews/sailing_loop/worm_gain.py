"""Develop a slower position loop without changing mission timing or speed limits.

The V2 pilot and its missed-cell cases are retained, separately, as
diagnostics. This extension reevaluates every motor and runs additional
coupled weather before sealing a profile. Independent weather is used
only by the second invocation, which cannot reselect a profile.
"""

import argparse
from pathlib import Path
from time import monotonic

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values, load_model
from tools.boat_analysis.optimization import worm_assembly as bank
from tools.boat_analysis.optimization.wing import signature

from . import worm_assembly_study as v2
from . import worm_study as old
from .avoidance_challenge import read, sha

DEVELOPMENT_MAX = 12
VALIDATION_MAX = 6


def schedules(p):
    """Reject overlap between both design cohorts, named regressions and holdout."""
    q = p | dict(
        developmentFirst=p["validationFirst"], developmentDraws=p["validationDraws"]
    )
    design = set(old.weather(p, False))
    validation = set(old.weather(q, False))
    historic = set(p["trainChallengeSeeds"])
    unseen = set(old.weather(p, True))
    if len(design | validation | historic | unseen) != sum(
        map(len, (design, validation, historic, unseen))
    ):
        raise ValueError("Assembly comparison mixes development and held-out weather")
    return q


def challenge_ids(replay):
    """Keep both lowest energy and best tracking in each transfer/gain family.

    The common-duty rows are already ordered by technical screens, then
    the greater of the ordinary and upwind means. Vary only wake band
    and dwell within each group. Do not promote a missed-motion result.
    """
    groups = {}
    for i, r in enumerate(replay):
        if (
            r["ordinary"]["trips"]
            or not r["trackingOK"]
            or not all(r["benchFlags"].values())
        ):
            continue
        p = r["profile"]
        key = (
            r["designs"][0]["motor"],
            p["ratio"],
            p["leadRad"],
            p["speedTauS"],
            p["positionTauS"],
        )
        groups.setdefault(key, []).append(i)
    if not groups:
        raise ValueError("No assembly qualified on the recorded duties")
    power = {items[0] for items in groups.values()}
    tracking = {
        min(items, key=lambda i: replay[i]["ordinary"]["rmsErrorRad"])
        for items in groups.values()
    }
    return sorted(power | tracking)


def downselect(order, replay, limit):
    """Preserve gain and reduction diversity among the leading paired results."""
    best = order[0]["rank"][:6]
    clean = [r["replayIndex"] for r in order if r["rank"][:6] == best]
    gains = {}
    gears = {}
    speeds = {}
    for i in clean:
        p = replay[i]["profile"]
        gains.setdefault(p["positionTauS"], i)
        gears.setdefault((p["ratio"], p["leadRad"]), i)
        speeds.setdefault(p["speedTauS"], i)
    ids = [r["replayIndex"] for r in order]
    diverse = sorted(
        set(gains.values()) | set(gears.values()) | set(speeds.values()), key=ids.index
    )
    return list(dict.fromkeys([ids[0], *diverse, *ids]))[:limit]


def rank(ids, replay, p, screen, *reports):
    """Require adequate motion and adverse recovery independently per development block.

    Order indicators are comparison preferences. They do not assign the
    OpenSysML verdict. Maintain independent counts of every paired cell
    loss including explicit historical regression checks.
    """
    order = []
    for i in ids:
        name = f"trial{i}"
        candidate = replay[i]
        rough = screen[name]
        failures = (
            rough["worm"]["trips"] + rough["newHazards"] + rough["torqueViolations"]
        )
        lost = rough["lost"]
        lost_finish = rough["lostFinishes"]
        jam_failures = 0
        below_completion = False
        groups = []
        for report in reports:
            a = report["ordinary"][name]
            b = report["upwind"][name]
            groups.extend((a, b))
            jam = report["jam"][name]
            f = report["faults"][name]
            jam_failures += (
                jam["attempts"]
                - jam["notifiedRetrievals"]
                + f["missedLossRequests"]
                + f["unexposed"]
            )
            failures += (
                a["worm"]["trips"]
                + a["torqueViolations"]
                + a["newHazards"]
                + f["newHazards"]
            )
            below_completion |= b["finished"] < b["n"] * p["completion"]
            lost += a["lost"]
            lost_finish += a["lostFinishes"]
        worst = max(g["watts"]["wing"] for g in groups)
        motion = all(
            g["travelFraction"] >= p["minTravelFraction"]
            and g["tracking"]["rmsErrorRad"] <= p["maxRmsRad"]
            for g in groups
        )
        key = [
            not all(candidate["benchFlags"].values()),
            failures,
            jam_failures,
            below_completion,
            lost_finish,
            lost,
            not candidate["trackingOK"] or not motion,
            max(g["watts"]["drives"] for g in groups) >= p["driveW"],
            worst >= p["targetW"],
            not candidate["hotStart"],
            worst,
            max(g["tracking"]["rmsErrorRad"] for g in groups),
            i,
        ]
        order.append(dict(label=name, replayIndex=i, rank=key))
    return sorted(order, key=lambda x: x["rank"])


def _archive(out, name, value):
    loop.write(out / (name + ".json"), value)


def compare_cells(rows, index, arms):
    """Count lost and gained sample opportunities by matched attempt under each comparator."""
    result = {}
    for name in arms:
        comparisons = {}
        for baseline in ("reference", "previous"):
            lost = []
            paired = 0
            gained = 0
            for i, pair in enumerate(index):
                if pair["block"] != "ordinary":
                    continue
                target, source = (
                    set(rows[pair["arms"][key]]["metrics"]["eligible_cells"])
                    for key in (name, baseline)
                )
                paired += 1
                gained += len(target - source)
                if missed := sorted(source - target):
                    lost.append(dict(attempt=i, cells=missed))
            comparisons[baseline] = dict(
                attempts=paired,
                lost=sum(len(x["cells"]) for x in lost),
                gained=gained,
                misses=lost,
            )
        result[name] = comparisons
    return result


def energy_chart(report):
    """Draw the nonoverlapping, bus-side power terms on matched upwind jobs.

    Both arms charge for positive mechanical work. Disaggregate the modeled
    gear portion once, keeping drag in the residual. Include the observation
    circuit in electronics, winding-current ripple in copper, and all power
    stage losses in the inverter term. No credit for braking or field decay.
    """
    items = (
        ("Local electronics", ("driverWh",)),
        ("Rotor work less gear loss", ("mechanicalWh",)),
        ("Gear loss", ("gearLossWh",)),
        ("Winding heat", ("copperWh",)),
        ("Inverter loss", ("inverterWh",)),
        ("Wake and magnetic field", ("wakeWh", "magneticWh")),
    )

    def power(name):
        w = report["upwind"][name]["worm"]
        terms = [3.6e6 * sum(w[k] for k in keys) / w["seconds"] for _, keys in items]
        if abs(sum(terms) - 1000 * w["meanW"]) > 1e-5:
            raise ValueError("Inconsistent power plot")
        return terms

    first, current = power("previous"), power("candidate")
    names = ["Prior 200:1", "New assembly", "Change"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 580" role="img" aria-labelledby="title">',
        '<title id="title">Mean upwind demand at the wing equipment bus</title>',
        '<rect width="1060" height="580" fill="#f3f7fa"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#133548">',
    ]

    def text(x, y, s, size=19, bold=False, end=False):
        anchor = "end" if end else "start"
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 400}" text-anchor="{anchor}">{s}</text>'
        )

    text(30, 46, "Where the wing uses power upwind", 32, True)
    text(
        30,
        83,
        f"Average milliwatts over {report['upwind']['candidate']['n']} matched attempts, including idle and any failed runs.",
    )
    for x, label in zip((692, 881, 1026), names, strict=True):
        text(x, 133, label, 18, True, True)
    bars = (("#8096a9", first), ("#067268", current))
    for x, (color, _) in zip((569, 721), bars, strict=True):
        svg.append(f'<rect x="{x}" y="118" width="16" height="16" fill="{color}"/>')
    scale = 272 / max(first + current)
    for i, (label, _) in enumerate(items):
        y = 173 + i * 51
        text(30, y, label)
        for j, (color, value) in enumerate(bars):
            svg.append(
                f'<rect x="270" y="{y - 18 + 15 * j}" width="{scale * value[i]:.3f}" height="12" fill="{color}"/>'
            )
            text((692, 881)[j], y, f"{value[i]:.2f}", end=True)
        text(1026, y, f"{current[i] - first[i]:+.2f}", end=True)
    svg.append('<path d="M30 458 H1026" stroke="#93a8b8"/>')
    text(30, 493, "Complete assembly", 22, True)
    for x, value in zip((692, 881), (first, current), strict=True):
        text(x, 493, f"{sum(value):.2f}", 22, True, True)
    text(1026, 493, f"{sum(current) - sum(first):+.2f}", 22, True, True)
    text(
        30,
        540,
        "The monitoring circuit is included in local electronics. Rotor work includes drag and changes in speed.",
        18,
    )
    return "\n".join(svg + ["</g></svg>"])


def _sources():
    return old._sources() | {
        Path(f).resolve().relative_to(loop.ROOT).as_posix(): digest(f)
        for f in (__file__, bank.__file__, v2.__file__)
    }


def _seal(out, inputs, build, start):
    """Check additions and removals as well as mutations since the initial snapshot."""
    after = _sources()
    if after != inputs["sources"] or load_model().hash != inputs["modelHash"]:
        _archive(out, "changed-sources", after)
        raise ValueError(
            "Model or sources changed during the study. Results are unsealed."
        )
    old._write_record(out, inputs, build, start)


def _rough_order(ids, replay, p, screen):
    return v2.order(replay, ids, dict(ordinary=screen), None, p)


def design(out, inputs, c, jobs, other, workers, start):
    """Evaluate all transmissions and seal a single gain choice without access to held-out jobs."""
    p = inputs["limits"]
    t = inputs["transport"]
    duties = [
        (i, j | dict(worm_duty=True))
        for i, j in jobs
        if i["block"] == "ordinary"
        and i["seed"] == p["developmentFirst"]
        and i["case"] in old.NORMAL
        and (i["wind"][1] < 0) == i["aero"]
    ]
    if len(duties) != 8 or len(set((i["case"], i["aero"]) for i, _ in duties)) != 8:
        raise ValueError("Incomplete command histories")
    rows, _, _, build = v2.coupled(
        out / "reference", c, duties, {"reference": None}, {}, workers, t
    )
    binary = loop.build()
    geometry = list(nav.worm_grid())
    hardware, transfers, replay = [], [], []
    for tau in p["speedTauS"]:
        # Repeat the loaded bench, including rise and torque limiting,
        # for each speed loop before investing in position-loop replays.
        grid = [(g, d | dict(speedTauS=tau)) for g, d in geometry]
        h, x, r = bank.search(
            binary,
            grid,
            p,
            workers,
            nav.worm_v2_stress,
            rows,
            [i["case"] in old.UPWIND for i, _ in duties],
        )
        hardware.extend(h)
        transfers.extend(x)
        replay.extend(r)
    replay.sort(key=bank.priority)
    for key, values in (
        ("hardware", hardware),
        ("transfer", transfers),
        ("replay", replay),
    ):
        _archive(out, key, values)

    def cohort(key, plan, ids):
        arms = v2._arms(replay, ids)
        rows, _, index, compiled = v2.coupled(out / key, c, plan, arms, {}, workers, t)
        if build != compiled:
            raise ValueError("Changed compiled runner")
        _archive(out / key, "paired", compare_cells(rows, index, arms))
        return rows, index, arms

    ids = challenge_ids(replay)
    raw, index, arms = cohort("rough", v2.challenge(p, jobs), ids)
    screen = {name: old._group(raw, index, name) for name in arms}
    _archive(out, "rough-screen", screen)
    rough = _rough_order(ids, replay, p, screen)
    print(
        "Rough with no losses or trips",
        sum(not any(r["rank"][:6]) for r in rough),
        flush=True,
    )
    dev_ids = downselect(rough, replay, DEVELOPMENT_MAX)
    dev = v2.summary(*cohort("coupled", jobs, dev_ids), {}, t)
    _archive(out, "development", dev)
    development = rank(dev_ids, replay, p, screen, dev)
    print("Development", development[0], flush=True)
    next_ids = downselect(development, replay, VALIDATION_MAX)
    check = v2.summary(*cohort("validation", other, next_ids), {}, t)
    _archive(out, "validation", check)
    final = rank(next_ids, replay, p, screen, dev, check)
    choice = replay[final[0]["replayIndex"]]
    _archive(out, "selected", choice["profile"])
    _archive(
        out,
        "leader",
        dict(
            order=final,
            challenge=rough,
            development=development,
            designs=choice["designs"],
            profileHash=signature(choice["profile"]),
        ),
    )
    _seal(out, inputs | dict(stage="gain"), build, start)
    print("Selected", choice["designs"], final[0], flush=True)


def frozen(folder, inputs):
    """Check the development seal, source identities and both ranking passes."""
    manifest = read(folder / "provenance.json")
    validate(inputs["sources"])
    if manifest["stage"] != "gain" or any(
        signature(v) != signature(manifest[k]) for k, v in inputs.items()
    ):
        raise ValueError("Stale model or source")
    needed = {
        "hardware",
        "transfer",
        "replay",
        "leader",
        "selected",
        "rough-screen",
        "development",
        "validation",
    }
    required = {k + ".json" for k in needed} | {
        f"{stage}/{k}.json"
        for stage in ("rough", "reference", "coupled", "validation")
        for k in ("batch", "index", "results")
    }
    if not required.issubset(manifest["artifacts"]) or any(
        sha(folder / k) != v for k, v in manifest["artifacts"].items()
    ):
        raise ValueError("Changed pre-selection evidence")
    replay = read(folder / "replay.json")
    p = inputs["limits"]
    screen = read(folder / "rough-screen.json")
    dev = read(folder / "development.json")
    check = read(folder / "validation.json")
    challenge = _rough_order(challenge_ids(replay), replay, p, screen)
    primary = rank(
        downselect(challenge, replay, DEVELOPMENT_MAX), replay, p, screen, dev
    )
    ranking = rank(
        downselect(primary, replay, VALIDATION_MAX), replay, p, screen, dev, check
    )
    winner = read(folder / "selected.json")
    selected = replay[ranking[0]["replayIndex"]]
    if winner != selected["profile"] or read(folder / "leader.json") != dict(
        order=ranking,
        challenge=challenge,
        development=primary,
        designs=selected["designs"],
        profileHash=signature(winner),
    ):
        raise ValueError("Changed gain choice")
    return winner, manifest["build"]


def confirm(out, inputs, c, jobs, folder, workers, start):
    """Apply the frozen drive once to independent weather and monitor-loss tests."""
    candidate, expected = frozen(folder, inputs)
    p = inputs["limits"]
    t = inputs["transport"]
    binary = loop.build()
    if sha((loop.CRATE / binary).resolve()) != expected["sha256"]:
        raise ValueError("Different compiled program")
    drives = dict(previous=inputs["previous"], candidate=candidate)
    stresses = nav.worm_v2_stress(candidate, p)
    all_drives = drives | stresses
    bench = {
        k: r["dyno"]
        for k, r in zip(
            all_drives,
            bank.evaluate(binary, list(all_drives.values()), workers),
            strict=True,
        )
    }
    checks = bank.inspect(binary, [candidate], p, workers, nav.worm_v2_stress)[0]
    arms = {"reference": None} | drives
    rows, batch, index, build = v2.coupled(
        out / "coupled", c, jobs, arms, stresses, workers, t
    )
    monitor, compiled = v2.transport_checks(
        out / "monitor", candidate, p, t, c, workers, jobs, rows, index
    )
    if build != expected or compiled != expected:
        raise ValueError("Different executable under challenge")
    report = v2.summary(rows, index, arms, stresses, t)
    report["paired"] = compare_cells(rows, index, arms)
    report["native"] = v2.verify(report, checks, monitor)
    report["monitor"] = monitor
    ordinary = [item for item in index if item["block"] == "ordinary"]
    lost = []
    for pair in ordinary:
        ref, cand = (
            rows[pair["arms"][k]]["metrics"] for k in ("reference", "candidate")
        )
        cells = sorted(set(ref["eligible_cells"]) - set(cand["eligible_cells"]))
        if cells:
            lost.append(
                dict(
                    pair=pair,
                    cells=cells,
                    refEnd=ref["time_ms"],
                    end=cand["time_ms"],
                    refSamples=ref["samples_ms"],
                    samples=cand["samples_ms"],
                )
            )
    if report["ordinary"]["candidate"]["lost"] != sum(len(r["cells"]) for r in lost):
        raise ValueError("Unaccounted sample loss")
    repeat = old._repeat(rows, batch, index, binary)
    for k, r in (
        ("summary", report),
        ("lost", lost),
        ("bench", bench),
        ("hold", checks),
        ("selected", candidate),
    ):
        _archive(out, k, r)
    (out / "assembly.svg").write_text(v2.chart(report, p), encoding="utf-8")
    (out / "upwind.svg").write_text(energy_chart(report), encoding="utf-8")
    _seal(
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
    print(report["native"], flush=True)


@execution_session()
def run(out, folder=None, workers=6):
    """Produce one development or confirmation record in a new output folder."""
    if out.exists() or not 1 <= workers <= 32:
        raise ValueError("Use an unused path and 1..32 workers")
    start = monotonic()
    p = v2.limits()
    q = schedules(p)
    binding, c, jobs = v2.cases(p, folder is not None)
    inputs = dict(
        sources=_sources(),
        runtime=REVISION,
        modelHash=load_model().hash,
        binding=binding,
        limits=p,
        transport=analysis_values(v2.HEALTH),
        previous=v2.prior(),
        hardware=nav.worm_assemblies(),
    )
    out.mkdir(exist_ok=False, parents=True)
    _archive(out, "inputs", inputs)
    if folder is None:
        subject, config, other = v2.cases(q, False)
        if signature(binding) != signature(subject) or signature(c) != signature(
            config
        ):
            raise ValueError("Development vessel mismatch")
        design(out, inputs, c, jobs, other, workers, start)
    else:
        confirm(out, inputs, c, jobs, folder, workers, start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--freeze", dest="folder", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    run(**vars(parser.parse_args()))
