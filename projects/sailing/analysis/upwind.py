"""Select the first viable loaded rate on trial 105, then challenge it on fresh draws.

Use the repo CLI's native runner, physical model, JONSWAP jobs, camera model,
fault definitions and scoring. Keep acquisition order, configuration hashes,
raw jobs and deterministic metrics. No host timing enters the energy ledger.
"""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from statistics import mean

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis.evidence.records import source_hashes, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis.optimization import installation, rig, section, wing, wing_grid

HERE = Path(__file__).resolve().parent
RATES = "BlueDogUpwind::Rates"


def read(name):
    """Read a retained numerical input relative to this study."""
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def rebind(c):
    """Recreate the physical option from the live model and identified VSPAERO results."""
    old = read("crescent-selection.json")
    check = old.pop("signature")
    w = analysis_values(wing_grid.SEARCH)
    grid = read("crescent-polars.json")
    wing_grid.validate(grid, wing_grid.plan())
    if not (
        check == wing.signature(old)
        and old["config"] == c
        and old["inputs"] == w
        and old["panelHash"] == wing.signature(grid)
    ):
        raise ValueError("Wing archive no longer matches this experiment")
    layout = rig.resolve(c, HERE / "rig-selection.json") | dict(pivot=w["pivot"])
    policy = analysis_values(section.TRIAL)
    _, opts, _, _ = wing.scan(c, w, policy, layout, grid)
    candidate = opts[old["id"]]
    candidate["slowRate"] = w["driveRate"]
    if candidate != old["option"] or old["sealedScreen"]:
        raise ValueError("Installed design changed or recovery claim differs")
    # Rebind geometry and loads only. Controller and electrical experiment
    # are fingerprinted separately against this physical installation.
    files = [
        HERE / n
        for n in (
            "crescent-selection.json",
            "rig-selection.json",
            "crescent-polars.json",
        )
    ]
    identity = source_hashes(
        [
            *files,
            Path(rig.__file__),
            Path(installation.__file__),
            Path(loop.__file__),
            *wing.sources(),
            *section.sources(),
        ]
    )
    current = old | dict(option=candidate, sources=identity)
    return current | dict(signature=wing.signature(current))


def summarize(rows):
    """Keep all outcomes including unsuccessful legs, sampling losses, energy and faults."""
    metrics = [r["metrics"] for r in rows]
    result = rig.report(rows)
    meters = [m["power"] for m in metrics]
    average = {k: mean(m["wh"][k] for m in meters) for k in meters[0]["wh"]}
    seconds = sum(m["time_ms"] for m in metrics) / 1000
    result.update(
        both=sum(
            m["terminal"] == "finish" and m["cells"] == m["total_cells"]
            for m in metrics
        ),
        byFault=dict(Counter(m["fault"] for m in metrics)),
        byBracket=[
            sum(
                r["metrics"]["terminal"] == "finish"
                and r["job"]["section"]["stress"] == s
                for r in rows
            )
            for s in (False, True)
        ],
        timeS=seconds / len(rows),
        watts={k: v * 3600 * len(rows) / seconds for k, v in average.items()},
        wh=average,
        peakW=max(m["peak_bus_w"] for m in meters),
        atLimit=sum(m["at_limit_s"] for m in meters) / seconds,
        meanTravel=mean(m["wing_rad"] for m in meters),
        tacks=sum(m["tacks"] for m in metrics),
        near=sum(m["near"] for m in metrics),
        collisions=sum(m["collision"] for m in metrics),
        falseScans=sum(m["false_tracks"] for m in metrics),
        maxLedgerError=max(
            abs(m["used_wh"] - m["power"]["wh"]["battery"]) for m in metrics
        ),
    )
    return result


def option(j, rate, policy):
    """Only the loaded slew bound and controller differ within a paired comparison."""
    p = j["section"]
    return j | dict(
        policy=policy,
        section=p | dict(installation=p["installation"] | dict(rate=rate)),
    )


def qualified(report, base, target):
    """Apply the engineering screen to the whole matched validation cohort."""
    reasons = []
    if report["beat"]["finishes"] < target * report["beat"]["n"]:
        reasons.append("upwind")
    for key in ("allCells", "both"):
        if report["navigation"][key] < base["navigation"][key]:
            reasons.append(key)
    if (
        report["newHazards"]
        or report["navigation"]["unsafe"]
        or report["faults"]["unsafe"]
    ):
        reasons.append("hazard")
    if report["faults"]["requests"] != report["faults"]["n"]:
        reasons.append("recovery")
    if report["crossing"]["finishes"] < base["crossing"]["finishes"]:
        reasons.append("crossing")
    return reasons


@execution_session()
def study(out, workers):
    """Run a fixed grid, freeze its result and evaluate independent identical jobs."""
    out.mkdir(parents=True, exist_ok=False)
    c = loop.configuration()
    water = loop.spectrum()
    gate = installation.require_installation(
        "NR01", allocation_study=True, parameters=analysis_values(rig.TRIAL)
    )
    inputs = analysis_values(RATES)
    setup = rebind(c)
    loop.write(out / "wing.json", setup)
    opt = setup["option"]
    binary = loop.build()
    files = [
        Path(__file__).resolve(),
        *sorted((loop.CRATE / "src").rglob("*.rs")),
        loop.CRATE / "Cargo.toml",
        loop.CRATE / "Cargo.lock",
        loop.CRATE / ".cargo/config.toml",
        loop.CRATE / "memory.x",
    ]
    hashes = source_hashes(files) | setup["sources"]
    parser = argparse.ArgumentParser()
    loop.arguments(parser)
    args = parser.parse_args(["beat", "--step-ms", "10"])
    power = loop.power_budget(args)
    report = dict(
        runtime=REVISION,
        configuration=[
            loop.CONFIG,
            loop.MASS,
            loop.SPECTRUM,
            loop.POWER,
            RATES,
            wing_grid.SEARCH,
        ],
        power=power,
        inputs=inputs,
        gate=gate,
        sources=hashes,
        wing=setup["signature"],
        compiler=loop.invoke("rustc", "-Vv").decode(),
        executable=hashlib.sha256((loop.CRATE / binary).read_bytes()).hexdigest(),
        workers=workers,
        artifacts={},
        seeds={},
        screen={},
        validation={},
    )

    def cohort(label, seed, count):
        args.seed = seed
        args.count = count
        report["seeds"][label] = dict(first=2**37 + seed, count=count)
        return [
            j | dict(power=power)
            for j in section.trials(
                args,
                c,
                water,
                opt["rig"],
                {setup["id"]: opt["profiles"]},
                held=True,
                seed_base=2**37,
            )
        ]

    def batch(label, jobs):
        folder = out / label
        folder.mkdir()
        data = dict(schema=1, config=c, jobs=jobs, workers=workers)
        loop.write(folder / "batch.json", data)
        rows = loop.execute(binary, data)
        if [r["job"] for r in rows] != jobs:
            raise ValueError("Batch order or input changed")
        loop.write(folder / "results.json", rows)
        for file in folder.glob("*.json"):
            report["artifacts"][file.relative_to(out).as_posix()] = hashlib.sha256(
                file.read_bytes()
            ).hexdigest()
        return rows

    rates = sorted(set(inputs["grid"] + [0.45, 0.5, 0.6, 0.65]))
    trials = [j for j in cohort("screen", 38183, 12) if j["scenario"]["name"] == "beat"]
    for rate in rates:
        rows = batch(f"screen-{rate}", [option(j, rate, "upwind") for j in trials])
        result = summarize(rows)
        report["screen"][str(rate)] = result
        print(
            "Screen",
            rate,
            result["finishes"],
            result["allCells"],
            result["byFault"],
            flush=True,
        )
    first = next(
        (
            v
            for v in rates
            if report["screen"][str(v)]["finishes"] >= len(trials) * inputs["target"]
        ),
        None,
    )
    report["first"] = first
    # Check the next lower, adjacent higher and larger installation options.
    # A failed confirmation is retained. Never replace the frozen nomination.
    k = rates.index(first) if first else len(rates) - 1
    confirm = sorted(
        set([rates[0], rates[-1], 0.85, 1.15, 1.45, *rates[max(0, k - 1) : k + 2]])
    )
    report["confirm"] = confirm
    loop.write(out / "frozen.json", report)
    jobs = cohort("validation", 77103, 20)
    base = []
    for policy, rate in [
        ("line", rates[-1]),
        ("line", rates[0]),
        ("line", first or 0.55),
    ] + [("upwind", r) for r in confirm]:
        label = f"{policy}-{rate}"
        rows = batch(label, [option(j, rate, policy) for j in jobs])
        if not base:
            base = rows
        nav = [r for r in rows if r["job"]["scenario"]["fault"] == "None"]
        faults = [r for r in rows if r["job"]["scenario"]["fault"] != "None"]
        metrics = {
            name: summarize([r for r in rows if r["job"]["scenario"]["name"] == name])
            for name in sorted({r["job"]["scenario"]["name"] for r in rows})
        }
        metrics.update(
            navigation=summarize(nav),
            faults=summarize(faults),
            newHazards=sum(
                bool(rig.safety(r["metrics"]) - rig.safety(b["metrics"]))
                for r, b in zip(rows, base, strict=True)
            ),
        )
        report["validation"][label] = metrics
        metrics["failed"] = qualified(
            metrics, report["validation"][f"line-{rates[-1]}"], inputs["target"]
        )
        print(
            label,
            metrics["beat"]["finishes"],
            metrics["navigation"]["allCells"],
            metrics["navigation"]["both"],
            metrics["failed"],
            flush=True,
        )
        loop.write(out / "partial.json", report)
    passing = [r for r in confirm if not report["validation"][f"upwind-{r}"]["failed"]]
    report["lowestPassing"] = min(passing, default=None)
    selected = report["lowestPassing"] or rates[-1]
    ref = [option(j, selected, "upwind") for j in jobs[: 4 * 32]]
    cases = [
        j
        for j in ref
        if j["scenario"]["name"] in ("beat", "crossing", "stuck", "dropout", "rough")
    ]
    coarse = batch("sensitivity", cases)
    fine = batch("fine", [j | dict(step_ms=5) for j in cases])
    repeated = loop.execute(binary, dict(schema=1, config=c, jobs=cases, workers=3))
    report["identical"] = sum(
        a["metrics"] == b["metrics"] for a, b in zip(coarse, repeated, strict=True)
    )
    report["paired"] = len(cases)
    report["refinement"] = {
        key: sum(
            a["metrics"][key] != b["metrics"][key]
            for a, b in zip(coarse, fine, strict=True)
        )
        for key in ("terminal", "cells", "eligible", "near", "collision")
    }
    report["energyDeltaWh"] = max(
        abs(a["metrics"]["used_wh"] - b["metrics"]["used_wh"])
        for a, b in zip(coarse, fine, strict=True)
    )
    report["light"] = {}
    for name, elevation in (
        ("south", power["sunElevation"]),
        ("low", 12),
        ("night", -15),
    ):
        lit = batch(
            name,
            [
                j | dict(power=power | dict(solar=True, sunElevation=elevation))
                for j in cases
            ],
        )
        report["light"][name] = summarize(lit)
    report["light"]["reference"] = summarize(coarse)
    report["challenge"] = {}
    challenge = cohort("challenge", 89231, 12)
    # Degraded visibility, intersecting traffic on the first upwind leg,
    # a second wave train, and the same tide, gusts and two coefficient sets.
    for policy, rate in (("line", rates[-1]), ("upwind", selected)):
        more = []
        for j in challenge:
            s = j["scenario"]
            if s["name"] not in ("crossing", "beat"):
                continue
            sign = 1 if s["heading"] >= 0 else -1
            actor = s["actor"] or dict(
                start=[8.0, sign * 24.0, 0.0],
                velocity=[0.0, -sign, 0.0],
                radius=1.4,
                **{"class": "Boat"},
            )
            case = s | dict(
                actor=actor,
                visibility=0.65,
                latency=500,
                jonswap=loop.sea_state(water, True),
            )
            more.append(option(j | dict(scenario=case), rate, policy))
        responses = batch("challenge-" + policy, more)
        report["challenge"][policy] = {
            n: summarize([r for r in responses if r["job"]["scenario"]["name"] == n])
            for n in ("crossing", "beat")
        }
    validate(hashes)
    loop.write(out / "study.json", report)
    print(out, report["lowestPassing"], report["refinement"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    if not 1 <= a.workers <= 32:
        p.error("Expected 1..32 workers")
    study(a.out, a.workers)
