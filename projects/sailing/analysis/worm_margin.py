"""Check the governed high-load speed trade without changing the first freeze.

A separate development pass covers every clean replay at a governed 90%
load point reaching 95% of the specified rate. Sealed output is required
to run independent comparisons. The extra screen is a design sensitivity.
"""

import argparse
from pathlib import Path
from time import monotonic

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values, load_model
from tools.boat_analysis.optimization import worm
from tools.boat_analysis.optimization.wing import signature

from . import worm_study as trial
from .avoidance_challenge import read, sha


def eligible(replay, limits):
    """Keep low-error replays without trips that can start against the high load."""
    return [
        i
        for i, r in enumerate(replay)
        if all(r["benchFlags"].values())
        and r["trackingOK"]
        and not r["ordinary"]["trips"]
        and not r["dyno"]["marginTripped"]
        and r["dyno"]["marginSpeedRadS"] >= 0.95 * limits["rate"]
    ]


def _rank(replay, indices, summary, bench, limits):
    return trial._choose(summary, bench, replay, indices, limits)


def _arm(replay, i):
    return replay[i]["profile"]


def _selection(folder, replay, limits):
    original = read(folder / "leader.json")["order"]
    report = read(folder / "summary.json")
    allowed = eligible(replay, limits)
    choices = [
        item
        for item in original
        if item["replayIndex"] in allowed
        and not report["ordinary"][item["label"]]["worm"]["trips"]
    ]

    def worse(row):
        key = row["label"]
        return max(report[k][key]["watts"]["wing"] for k in ("ordinary", "upwind"))

    return min(choices, key=worse)["replayIndex"]


def _extra(out, folder, inputs, config, jobs, workers, start):
    limits = inputs["limits"]
    replay = read(folder / "replay.json")
    available = eligible(replay, limits)
    old = read(folder / "summary.json")
    old_bench = read(folder / "bench.json")
    fresh = [i for i in available if "trial" + str(i) not in old["ordinary"]]
    contenders = {"reference": None} | {
        "trial" + str(i): _arm(replay, i) for i in fresh
    }
    batch, index = trial.schedule(jobs, contenders, {}, workers, config)
    binary = loop.build()
    bench = trial._bench(binary, contenders, workers)
    print(
        f"{len(available)} high-load designs, {len(fresh)} new, {len(batch['jobs'])} coupled runs",
        flush=True,
    )
    rows, build = wing._fresh(out, batch, index)
    trial.validate_run(batch, index, rows)
    if build != inputs["originalBuild"]:
        raise ValueError("Runner changed across design stages")
    report = trial.summarize(rows, index, contenders, {})
    for cohort in ("ordinary", "upwind"):
        if report[cohort]["reference"] != old[cohort]["reference"]:
            raise ValueError("Changed reference in extra search")
        for i in available:
            name = "trial" + str(i)
            if i not in fresh:
                report[cohort][name] = old[cohort][name]
                bench[name] = old_bench[name]
    order = _rank(replay, available, report, bench, limits)
    secondary = _selection(folder, replay, limits)
    first = order[0]["replayIndex"]
    fast = _arm(replay, first)
    economical = _arm(replay, secondary)
    leader = dict(
        order=order,
        energyIndex=secondary,
        fastIndex=first,
        fresh=fresh,
        fastDesigns=replay[first]["designs"],
        energyDesigns=replay[secondary]["designs"],
    )
    for key, v in (
        ("summary", report),
        ("fast", fast),
        ("energy", economical),
        ("leader", leader),
        ("bench", bench),
    ):
        loop.write(out / (key + ".json"), v)
    trial._write_record(
        out,
        inputs | dict(stage="margin", seeds=trial.weather(limits, False)),
        build,
        start,
    )
    print(
        "Sealed fast arm",
        leader["fastDesigns"],
        first,
        order[0]["rank"],
        "other",
        secondary,
        flush=True,
    )


def _verify(folder, seal, inputs):
    provenance = read(seal / "provenance.json")
    if provenance["stage"] != "margin" or any(
        signature(provenance[k]) != signature(v) for k, v in inputs.items()
    ):
        raise ValueError("Mismatched extra design selection")
    for name in (
        "fast.json",
        "energy.json",
        "summary.json",
        "leader.json",
        "bench.json",
        "batch.json",
        "index.json",
        "results.json",
    ):
        if sha(seal / name) != provenance["artifacts"][name]:
            raise ValueError("Changed speed study evidence")
    replay = read(folder / "replay.json")
    limits = inputs["limits"]
    leader = read(seal / "leader.json")
    order = _rank(
        replay,
        eligible(replay, limits),
        read(seal / "summary.json"),
        read(seal / "bench.json"),
        limits,
    )
    fast = read(seal / "fast.json")
    economy = read(seal / "energy.json")
    if (
        order != leader["order"]
        or fast != _arm(replay, order[0]["replayIndex"])
        or economy != _arm(replay, _selection(folder, replay, limits))
    ):
        raise ValueError("Inconsistent speed or energy shortlist")
    return fast, economy


def _chart(report, bench, limits):
    """Compare both shortlists and the full-load installed limitation."""
    labels = dict(
        reference="Reference drive",
        initial="Initial worm",
        selected="First freeze",
        energy="Low demand",
        fast="High load",
    )
    names = [k for k in labels if k in report["ordinary"]]
    base = trial.chart(report, bench, limits)
    # Build a new chart including the extra coupled arms on a common scale.
    header = (
        base.partition("<g font-family=")[0]
        .replace("1152 635", "1152 724")
        .replace('height="635"', 'height="724"')
    )
    parts = [header, '<g font-family="Segoe UI, Arial, sans-serif" fill="#173444">']

    def text(x, y, s, size=16, bold=False, end=False):
        anchor = "end" if end else "start"
        parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{650 if bold else 400}" text-anchor="{anchor}">{s}</text>'
        )

    text(34, 47, "Cost of a sampling strip", 32, True)
    text(
        34,
        82,
        "NR-01-W105 at 16 weather draws. A covered strip finishes with eligible samples in every cell.",
        19,
    )
    text(34, 131, "Assembly", 16, True)
    text(237, 131, "Mean wing bus W", 16, True)
    for x, s in (
        (694, "Covered"),
        (806, "Cells lost"),
        (948, "Trips"),
        (1105, "Wh / strip"),
    ):
        text(x, 131, s, 16, True, True)
    scale = 267 / max(
        report[group][k]["watts"]["wing"]
        for k in names
        for group in ("ordinary", "upwind")
    )
    for i, name in enumerate(names):
        y = 175 + 82 * i
        text(34, y + 12, labels[name], 19, True)
        for group, color, dy in (("ordinary", "#11685e", 0), ("upwind", "#3868a1", 29)):
            r = report[group][name]
            w = r["watts"]["wing"]
            parts.append(
                f'<rect x="237" y="{y + dy - 16}" width="{w * scale:.2f}" height="19" fill="{color}"/>'
            )
            cost = r["perCoveredWh"]["battery"]
            for x, s in (
                (579, f"{w:.3f}"),
                (694, f"{r['coveredFinishes']}/{r['n']}"),
                (806, r["lost"]),
                (948, r["worm"]["trips"] if r["worm"] else "—"),
                (1105, f"{cost:.3f}" if cost is not None else "—"),
            ):
                text(x, y + dy, s, 18, False, True)
    x = 237 + scale * limits["targetW"]
    parts.append(
        f'<path d="M{x:.2f} 144 V548" stroke="#b6470b" stroke-width="3" stroke-dasharray="5 4"/>'
    )
    for x, color, s in (
        (34, "#11685e", "All ordinary attempts"),
        (284, "#3868a1", "Upwind subset"),
    ):
        parts.append(f'<rect x="{x}" y="573" width="18" height="18" fill="{color}"/>')
        text(x + 27, 589, s, 18)
    text(505, 589, f"Dashed line at {limits['targetW']:.2f} W", 18)
    text(
        34,
        629,
        "Battery Wh includes failed attempts. Lost cells compare each voyage with its matching reference.",
        18,
    )
    text(
        34,
        664,
        "Trips count voyages with local protective shutdown. The reference has no such local protection.",
        18,
    )
    text(
        34,
        699,
        "The installed torque limit prevents a start at full rated external load, even with a faster motor.",
        18,
        True,
    )
    return "\n".join(parts + ["</g></svg>"])


def _confirm(out, folder, seal, inputs, config, jobs, workers, start):
    fast, economy = _verify(folder, seal, inputs)
    limits = inputs["limits"]
    selected = read(folder / "selected.json")
    profiles = {
        "reference": None,
        "initial": inputs["motors"][trial.INITIAL],
        "selected": selected,
        "energy": economy,
    }
    if fast != economy:
        profiles["fast"] = fast
    extra = worm.stress(selected, limits) | {
        "fast_" + k: v for k, v in worm.stress(fast, limits).items()
    }
    batch, index = trial.schedule(jobs, profiles, extra, workers, config)
    binary = loop.build()
    if sha((loop.CRATE / binary).resolve()) != inputs["originalBuild"]["sha256"]:
        raise ValueError("Changed binary")
    bench = trial._bench(binary, profiles | extra, workers)
    print("Reserved coupled jobs", len(batch["jobs"]), flush=True)
    rows, build = wing._fresh(out, batch, index)
    if build != inputs["originalBuild"]:
        raise ValueError("Changed solver")
    trial.validate_run(batch, index, rows)
    report = trial.summarize(rows, index, profiles, extra)
    repeat = trial._repeat(rows, batch, index, binary)
    report["native"] = {
        k: trial.native_screen(report, bench[k], k)
        for k in profiles
        if k != "reference"
    }
    loop.write(out / "summary.json", report)
    loop.write(out / "bench.json", bench)
    (out / "worm-study.svg").write_text(_chart(report, bench, limits), encoding="utf-8")
    trial._write_record(
        out,
        inputs
        | dict(
            stage="confirmation",
            seeds=trial.weather(limits, True),
            repeat=repeat,
            marginManifest=sha(seal / "provenance.json"),
        ),
        build,
        start,
    )
    for name, row in report["ordinary"].items():
        b = report["upwind"][name]
        print(
            name,
            row["watts"]["wing"],
            b["watts"]["wing"],
            row["lost"],
            b["finished"],
            b["n"],
            row["perCoveredWh"]["battery"],
            report["native"].get(name, {}).get("verdict"),
        )


@execution_session()
def run(out, folder, seal=None, workers=6):
    """Use two independent frozen development records before confirmation."""
    start = monotonic()
    limits = analysis_values(trial.SEARCH)
    motors = nav.worm_profiles()
    binding, config, jobs = trial.templates(limits, seal is not None)
    identity = dict(
        sources=trial._sources(),
        runtime=REVISION,
        modelHash=load_model().hash,
        binding=binding,
        limits=limits,
        motors=motors,
    )
    _, build = trial._load_selection(folder, identity)
    source = Path(__file__).resolve().relative_to(loop.ROOT).as_posix()
    inputs = identity | dict(
        sources=identity["sources"] | {source: digest(__file__)},
        originalBuild=build,
        developmentManifest=sha(folder / "provenance.json"),
    )
    if out.exists() or not 1 <= workers <= 32:
        raise ValueError("Use a fresh folder and 1..32 workers")
    if seal is None:
        _extra(out, folder, inputs, config, jobs, workers, start)
    else:
        _confirm(out, folder, seal, inputs, config, jobs, workers, start)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--freeze", dest="folder", type=Path, required=True)
    parser.add_argument(
        "--margin",
        dest="seal",
        type=Path,
        help="Confirm both sealed selections on unseen draws",
    )
    parser.add_argument("--workers", type=int, default=6)
    run(**vars(parser.parse_args()))
