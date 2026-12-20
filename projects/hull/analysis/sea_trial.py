"""Matched SC-01 Gorge sensitivity study. No physical or release credit."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
from tools.boat_analysis.optimization import gorge as trade
from math import degrees
from sysml_python import execution_session

from . import (
    integrated as sim,
    matched,
    geographic,
    beat,
    solar_mission,
    pv2,
    head_flow,
    sea_geometry,
)

FIELDS = """installedSpanM intermediateSpanM shortSpanM rigMassKg sealedFraction tipKg rigDatumM drainS deckCapacityKg retainedKg ventilationS impactCd
shearPerS turbulence rampS wakeM rain sprayPerS shedS weedAreaM2 filmHours dryS pathGainUncertainty encoderBiasRad
lashRad attemptJ gustMps gustTrimRad targetAngleDeg targetSpeedMps targetSpeedFraction targetResponseS recoveryDeg""".split()


def profile(model):
    """Bind the unreleased study to the active model and the checked mesh."""
    cad = sim.hull_study.digest(head_flow.CAD)
    info = json.loads(Path(head_flow.__file__).with_suffix(".json").read_text())
    if (
        info["inputs"][head_flow.CAD.name] != cad
        or cad not in sea_geometry.TABLE.read_text()
    ):
        raise ValueError("Regenerate W1G and hydro quadratures after changing CAD")
    return {
        k: model.eval("BlueDogScienceHull::gorgeTrial." + k) for k in FIELDS
    } | dict(
        cad=cad,
        spanM=model.eval("BlueDogScienceHull::gorgeTrial.installedSpanM"),
        start="Established",
        fine=False,
        forcing=True,
        sensor="Corrected",
        adaptive=True,
        depower=True,
        foul=True,
    )


def inputs():
    """Apply the selected PV2 S1 corrections before changing the pilot."""
    model = sim.science.science_model()
    q = sim.candidate(array=pv2.design(model))
    key, settings = solar_mission.tune(beat.settings(model), "long")
    for k, b in q[2].items():
        q[2][k] = solar_mission.fit_cartridges(dict(beat.corrections(b, settings))[key], model, settings)
    return q, profile(model), geographic.scenes(q[1]["config"])


STAGES = {
    "old": None,
    "cad": dict(
        forcing=False, sensor="Legacy", depower=False, adaptive=False, foul=False
    ),
    "weather": dict(sensor="Legacy", depower=False, adaptive=False, foul=False),
    "raw": dict(sensor="Raw", depower=False, adaptive=False, foul=False),
    "motion": dict(sensor="Motion", depower=False, adaptive=False, foul=False),
    "corrected": dict(depower=False, adaptive=False, foul=False),
    "cadence": dict(depower=False, foul=False),
    "ease": dict(foul=False),
    "full": {},
}


def course(q, maps, name):
    """Reuse station-based weather and charts. Weed patches are synthetic."""
    src = {"rain": "upwind", "pack": "low-pack", "restart": "brownout"}.get(name, name)
    j = sim.scene(q, src if src in sim.CASES else "clear", 1)
    s = j["scenario"]
    if name in ("Gorge breeze", "Hatchery sets") or name in geographic.gorge.STRESS:
        s.update(geographic.gorge.weather(name), end=50)
        if name in geographic.gorge.STRESS:
            j["bins"] = 16
        j["reach"] = deepcopy(
            maps["Hatchery ENC" if name.startswith("Hatchery") else "Gorge ENC"]
        )
    if name in ("weeds", "pack", "restart"):
        j["reach"] = deepcopy(maps["clear"])
        j["reach"]["truth"].append([-1, -5, 4, 5, 0, 3])
    if "reach" in j:
        j["reach"]["policy"]["flow"] = s["current"][:2]
    return j


def arm(base, profile, stage, pilot, seed, extra=None):
    """Keep weather streams, protective settings and gear matched."""
    j = matched.arm(base, pilot, None, None)
    j["seed"] = seed
    if stage != "old":
        j["sea"] = profile | STAGES[stage] | (extra or {})
    return j


def row(result):
    """One row per attempted run. Missing error denominators stay missing."""
    r = matched.score(result)
    m = result["metrics"]
    d = m["domain"]
    e = m.get("sea", {})
    truth = m.get("geography", {}).get("truth", {})
    return r | dict(
        hazard=any(truth.get(k, False) for k in ["vegetation", "ground", "restricted"]),
        peak=degrees(m["peak_tilt_rad"]),
        stop=d["stop"],
        knock=d["knockdown_ms"],
        invert=d["inversion_ms"],
        recovery=d["recovered_ms"],
        outside=d["unsupported_ms"],
        progress=m["position"][0],
        reserve=m["reserve_margin_wh"],
        wind=e.get("wind", {}),
        carry=e.get("carry"),
        spray=e.get("spray"),
        wet=m["deck_contact"],
        first=d["first_event"],
    )


def evaluate(out, binary, batch, name, blocks):
    """Execute one ordered batch and keep seeds, trip snapshots and costs."""
    jobs = [j for group in blocks.values() for j in group]
    rows = iter(sim.loop.execute(binary, batch | dict(jobs=jobs)))
    results = {}
    for key, group in blocks.items():
        data = []
        for job in group:
            r = next(rows)
            if r["job"]["seed"] != job["seed"]:
                raise ValueError("Seed mismatch")
            data.append(row(r))
        results[key] = dict(summary=trade.summary(data), rows=data)
        a = results[key]["summary"]
        print(
            name,
            key,
            a["finished"],
            a["valid"],
            a["knocks"],
            a["stalls"],
            round(a["netWh"], 3),
            flush=True,
        )
    sim.loop.write(out / (name + ".json"), results)
    return results


def choose(out, binary, batch, trial, base):
    """Optimize on training seeds. Do not tune against confirmation outcomes."""
    choices = list(trade.choices(trial))
    scores = {o[0]: [] for o in choices}
    for name in ["upwind", "Gorge breeze", "Hatchery sets"]:
        blocks = {}
        for opt in choices:
            jobs = []
            for seed in range(4101, 4105):
                j = arm(base[name], trial, "full", "selective", seed)
                if name.startswith("Hatchery"):
                    j["scenario"]["seconds"] = 25
                jobs.append(trade.apply(j, opt))
            blocks[opt[0]] = jobs
        results = evaluate(out, binary, batch, "fit-" + name, blocks)
        for k, v in results.items():
            scores[k].append(v["summary"])
    ranked = sorted(choices, key=lambda o: trade.score(scores[o[0]]), reverse=True)
    sim.loop.write(
        out / "ranking.json", [[o, trade.score(scores[o[0]])] for o in ranked]
    )
    return ranked[0]


def passage(out, binary, batch, trial, base, option, seeds):
    """Forecast, authorize, run and reassess the reciprocal leg independently."""
    settings = sim.passage.settings()
    folder = out / ("gated-" + option[0])
    folder.mkdir(exist_ok=True)
    index = []
    for seed in seeds:
        j = trade.apply(arm(base["upwind"], trial, "full", "selective", seed), option)
        j["survey"].update(
            approach=True,
            endpointEaseRad=settings["endpointEaseRad"],
            beatEaseRad=settings["beatEaseRad"],
        )
        index.append(("approach", j))
    allowed, rows = sim.run_legs(binary, batch, index, settings, folder, "out")
    back = [
        ("approach", h)
        for (_, j), r in zip(allowed, rows, strict=True)
        if (h := sim.return_job(j, r, settings))
    ]
    _, returns = sim.run_legs(binary, batch, back, settings, folder, "home", True)
    first = {x["job"]["seed"]: row(x) for x in rows}
    last = {x["job"]["seed"] - 2000: row(x) for x in returns}
    valid = sum(
        first[s]["valid"] for s in last if trade.safe(first[s]) and trade.safe(last[s])
    )
    used = sum(x["wh"] for x in [*first.values(), *last.values()])
    result = dict(
        attempts=len(seeds),
        authorized=len(rows),
        outbound=sum(map(trade.safe, first.values())),
        homeAuthorized=len(last),
        returned=sum(trade.safe(first[s]) and trade.safe(last[s]) for s in last),
        valid=valid,
        netWh=used,
        whPerValid=used / valid if valid else None,
    )
    sim.loop.write(folder / "passage.json", result)
    print("gated", option[0], result, flush=True)
    return result


def sources():
    """Fingerprint the active model, generated geometry, solver and native sources."""
    from . import prototype

    return solar_mission.sources() | sim.fingerprints(
        Path(prototype.__file__).resolve(),
        Path(__file__).resolve(),
        Path(trade.__file__).resolve(),
        prototype.RIGS,
        Path(geographic.__file__),
        Path(sea_geometry.__file__),
        Path(head_flow.__file__),
        head_flow.SOURCE,
        Path(head_flow.__file__).with_suffix(".json"),
        *geographic.gorge.sources(),
        *sorted((sim.loop.CRATE / "src").rglob("*.rs")),
    )


@execution_session()
def run(out, n, workers):
    """Generate a reproducible matched ensemble."""
    out.mkdir(parents=True, exist_ok=False)
    q, trial, maps = inputs()
    loop = sim.loop
    binary = loop.build()
    batch = q[1] | dict(workers=workers)
    cases = [
        "clear",
        "upwind",
        "Gorge breeze",
        "Hatchery sets",
        *geographic.gorge.STRESS,
        "weeds",
        "rain",
        "pack",
        "restart",
    ]
    base = {name: course(q, maps, name) for name in cases}
    seeds = list(range(4201, 4201 + n))
    provenance = dict(
        runtime=sim.science.REVISION,
        binary=sim.hull_study.digest(loop.CRATE / binary),
        compiler=loop.invoke("rustc", "-Vv").decode(),
        hardwareAccepted=False,
        sources=sources(),
        training=[4101, 4102, 4103, 4104],
        confirmation=seeds,
        stages=STAGES,
    )
    loop.write(out / "setup.json", dict(batch=batch, base=base, trial=trial))
    loop.write(out / "provenance.json", provenance)
    winner = choose(out, binary, batch, trial, base)
    default = next(trade.choices(trial))
    options = [default] + ([winner] if winner != default else [])
    for opt in options:
        passage(out, binary, batch, trial, base, opt, seeds)
    for name in cases:
        blocks = {}
        for stage in STAGES if name in ("upwind", "Hatchery sets") else ["old", "full"]:
            for pilot in (
                matched.PILOTS
                if stage in ("old", "full")
                and name
                in (
                    "upwind",
                    "Gorge breeze",
                    "Hatchery sets",
                    "Hatchery classic",
                    "Hatchery extreme",
                )
                else ["selective"]
            ):
                jobs = []
                for seed in seeds:
                    j = arm(
                        base[name],
                        trial,
                        stage,
                        pilot,
                        seed,
                        dict(rain=1.0, sprayPerS=2.0) if name == "rain" else None,
                    )
                    if name.startswith("Hatchery"):
                        j["scenario"]["seconds"] = 25
                    jobs.append(j)
                blocks[pilot + "-" + stage] = jobs
        if winner != default and name not in ("restart", "pack"):
            blocks["optimized"] = [
                trade.apply(deepcopy(j), winner) for j in blocks["selective-full"]
            ]
        if winner != default and name in (
            "upwind",
            "Gorge breeze",
            "Hatchery sets",
            "Hatchery classic",
            "Hatchery extreme",
        ):
            for pilot in matched.PILOTS[:-1]:
                blocks[pilot + "-optimized"] = [
                    matched.arm(j, pilot, None, None) for j in blocks["optimized"]
                ]
        evaluate(out, binary, batch, name, blocks)
    sim.validate(provenance["sources"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    run(args.out, args.seeds, args.workers)
