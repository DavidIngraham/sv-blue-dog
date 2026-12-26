"""Cross-check S1 load histories and build the offline sailing page."""

import argparse
import json
from pathlib import Path
from statistics import mean

from sysml_python import execution_session

from projects.vessel.assembly.analysis import beat, beat_mission, integrated as sim, transmission


def compare(binary, arms, ref):
    """Replay each completed Q16 demand and load at 16 V and cut power during motion."""
    jobs = [
        ref["template"] | dict(seed=x["seed"], worm_duty=True)
        for x in ref["rows"]
        if x["terminal"] == "finish"
    ]
    history = []
    for i in range(0, len(jobs), 8):
        rows = sim.loop.execute(
            binary,
            dict(schema=1, workers=8, config=ref["config"], jobs=jobs[i : i + 8]),
        )
        for row in rows:
            seed = row["job"]["seed"]
            original = next(x for x in ref["rows"] if x["seed"] == seed)
            if not beat.score(row).items() <= original.items():
                raise ValueError("Changed trajectory")
        duties = [r["metrics"]["worm_duty"] for r in rows]
        results = beat.fixture(binary, arms, duties)
        for idx, row in enumerate(rows):
            history.append(
                dict(
                    seed=row["job"]["seed"],
                    results={k: v["runs"][idx] for k, v in results.items()},
                )
            )
    common = [
        h
        for h in history
        if not any(h["results"][k]["tripped"] for k in transmission.ARMS[:-1])
    ]
    stats = {}
    for key in arms:
        complete = [h for h in history if not h["results"][key]["tripped"]]
        paired = [h["results"][key] for h in common if not h["results"][key]["tripped"]]
        stats[key] = dict(
            completed=len(complete),
            common=len(paired),
            means={
                field: mean(r[field] for r in paired) if paired else None
                for field in (
                    "busWh",
                    "releaseWh",
                    "rmsErrorRad",
                    "travelRad",
                    "copperWh",
                    "inBandWh",
                    "shortS",
                    "shortHeatWh",
                    "shortEntries",
                )
            },
        )
    return dict(rows=history, summary=stats)


def retention(binary, arms, p):
    """Cut permission after a loaded hold and check time resolution of current decay."""
    load = p["holdTestNm"]
    hold = [[0, -load, 1, 0]] * int(p["holdDurationS"] * 100)
    off = [[0, -load, 0, 0]] * 1000
    duties = [
        dict(stepMs=10, initialRad=0, samples=steps) for steps in (hold, hold + off)
    ]
    profiles = dict(arms)
    dynamic = arms["dynamic"]
    for factor in (2, 4, 10):
        gear = dynamic["worm"]
        profiles[f"refined{factor}"] = dynamic | dict(
            worm=gear | dict(innerMs=gear["innerMs"] / factor)
        )
    rows = beat.fixture(binary, profiles, duties)
    for row in rows.values():
        powered, cut = row["runs"]
        if powered["shortS"] != cut["shortS"] or cut["tripped"]:
            raise ValueError("Unexpected brake or fault after loss of permission")
    return dict(duties=duties, profiles=rows)


@execution_session()
def run(root):
    """Verify provenance and generate the offline studio and same-duty evidence."""

    def read(name):
        return json.loads((root / (name + ".json")).read_text())

    info = read("provenance")
    sim.validate(info["sources"])
    if not read("complete")["validated"]:
        raise ValueError("Incomplete study")
    binary = sim.loop.build()
    if sim.hull_study.digest(sim.loop.CRATE / binary) != info["binary"]:
        raise ValueError("Changed solver")
    template = Path(__file__).with_suffix(".html")
    sources = sim.fingerprints(
        Path(__file__),
        template,
        *(
            x
            for x in (sim.loop.CRATE / "replay").iterdir()
            if x.suffix in (".jsx", ".mjs", ".css", ".json")
        ),
    )
    info["sources"].update(sources)
    profiles = {k: read("upwind-" + k) for k in transmission.ARMS}
    arms = {k: v["template"] for k, v in profiles.items()}
    for k, j in arms.items():
        if sim.fingerprint(j) != profiles[k]["templateHash"]:
            raise ValueError(k)
    p = info["parameters"]
    q = sim.candidate()
    seed = info["seeds"][0]
    job = sim.scene(q, "upwind", seed)
    wire = sim.coverage(
        sim.science.science_model(), binary, q[1], q[2]["straight"], False
    )
    options = beat_mission.trials(job, p)
    wire["driveTrials"] = {k: options[k] for k in arms}
    sim.studio(root, q, seed, info, False, wire)
    # 300 ms driven, then remove torque permission under assisting load.
    move = [[1, 0, 1, 0]] * 30
    challenge = arms["combined"]["worm"]["ratingNm"]
    duties = [
        dict(stepMs=10, initialRad=0, samples=steps)
        for steps in (
            move,
            move + [[1, p["holdTestNm"], 0, 0]] * 1000,
            move + [[1, challenge, 0, 0]] * 1000,
        )
    ]
    coast = beat.fixture(binary, arms, duties)
    result = compare(binary, arms, profiles["combined"])
    result["retention"] = retention(binary, arms, p)
    sim.validate(info["sources"])
    sim.loop.write(
        root / "replay.json", result | dict(coast=coast, duties=duties, provenance=info)
    )
    report = dict(
        summary=read("summary"),
        bench=read("bench"),
        fit=read("package"),
        duty=result["summary"],
        n=len(result["rows"]),
        cut=coast,
        home={k: read("mission-" + k) for k in transmission.ARMS[:-1]},
    )
    (root / "results.html").write_text(
        template.read_text(encoding="utf-8").replace(
            "/*DATA*/", json.dumps(report, allow_nan=False).replace("</", "<\\/")
        ),
        encoding="utf-8",
    )
    print(result["summary"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    run(parser.parse_args().study)
