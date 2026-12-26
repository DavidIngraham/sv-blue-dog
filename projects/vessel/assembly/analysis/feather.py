"""S1 power-loss forks and matched, protected planetary recapture tuning."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean

from sysml_python import execution_session

from . import beat, beat_mission, integrated as sim, matched, transmission

TRAIN = transmission.FIRST
CHECK = list(range(26521, 26545))


def rank(row):
    """Prefer more finishes, then lower net Wh per valid returned observation."""
    if row["collisions"] or row["exclusions"] or not row["validOnFinishes"]:
        return (-1, 0)
    return row["finishes"], -row["whPerFinishedReading"]


def probe(binary, q, p, case, seeds):
    """Run off-line power cuts with the current candidate and shared wind histories."""
    j = beat.gearbox(sim.scene(q, case, seeds[0]), p, "dynamic")
    request = dict(
        batch=q[1] | dict(jobs=[j | dict(seed=s) for s in seeds], workers=1),
        cuts_ms=[int(p["cutEarlyMs"]), int(p["cutLateMs"])],
        horizon_ms=int(p["coastMs"]),
        tail_ms=int(p["coastTailMs"]),
        alignment_deg=p["alignmentDeg"],
    )
    rows = json.loads(
        sim.loop.invoke(
            binary, "feather", data=json.dumps(request, allow_nan=False).encode()
        )
    )
    return dict(template=j, seeds=seeds, config=q[1]["config"], rows=rows)


def summarize(rows):
    """Account for unavailable cuts and missing apparent wind explicitly."""
    result = dict(unavailable=sum(bool(r.get("unavailable")) for r in rows))
    for mode in ("Installed", "Free", "Held"):
        a = [x for x in rows if x.get("mode") == mode]
        result[mode] = dict(
            n=len(a),
            aligned=sum(x["aligned"] is True for x in a),
            unknown=sum(x["aligned"] is None for x in a),
            stops=sum(x["impactRadS"] > 0 for x in a),
            tailForceN=mean(x["tailForceN"] for x in a) if a else None,
            maxImpactRadS=max((x["impactRadS"] for x in a), default=None),
        )
    return result


@execution_session()
def run(out):
    """Freeze the training decision before independent checks and gated missions."""
    out.mkdir(exist_ok=False, parents=True)
    model = sim.science.science_model()
    p = beat.settings(model)
    binary = sim.loop.build()
    q = sim.candidate()
    write = sim.loop.write
    sources = sim.fingerprints(
        Path(__file__),
        *(Path(m.__file__) for m in (beat, matched, beat_mission, transmission)),
        sim.loop.CRATE / "src/river/feather.rs",
    )
    info = dict(
        sources=sources,
        parameters=p,
        binary=sim.hull_study.digest(sim.loop.CRATE / binary),
        runtime=sim.science.REVISION,
        compiler=sim.loop.invoke("rustc", "-Vv").decode(),
        training=TRAIN,
        check=CHECK,
        hardwareAccepted=False,
    )
    write(out / "provenance.json", info)
    write(out / "candidate.json", q[0])
    coast = {}
    for case in ("upwind", "clear"):
        d = probe(binary, q, p, case, TRAIN)
        write(out / f"cuts-{case}.json", d)
        coast[case] = summarize(d["rows"])
        print(case, coast[case], flush=True)
    write(out / "coast.json", coast)
    table = []

    def trials(case, label, seeds, names=None, fine=False):
        base = sim.scene(q, case, seeds[0])
        arms = dict(beat.corrections(base, p))
        if names is not None:
            arms = {
                k: arms[k] if k in arms else beat.gearbox(base, p, k) for k in names
            }
        else:
            arms = {"dynamic": arms["dynamic"]} | arms
        ref = None
        stats = {}
        for name, j in arms.items():
            if fine:
                j["step_ms"] //= 2
            jobs = [j | dict(seed=s) for s in seeds]
            rows = []
            for r in sim.loop.execute(binary, q[1] | dict(jobs=jobs, workers=12)):
                w = r["metrics"]["worm"]
                rows.append(
                    beat.score(r) | dict(shortS=w["shortS"], error=w["rmsErrorRad"])
                )
            if [r["seed"] for r in rows] != seeds:
                raise ValueError("Unpaired runs")
            write(out / f"{label}-{name}.json", dict(template=j, rows=rows))
            if name == "dynamic":
                ref = rows
            stats[name] = s = beat.summarize(label, name, rows, ref or rows)
            s.update(
                error=mean(x["error"] for x in rows),
                shortS=mean(x["shortS"] for x in rows),
            )
            table.append(s)
            print(
                label,
                name,
                s["finishes"],
                s["validOnFinishes"],
                s["whPerFinishedReading"],
                flush=True,
            )
        return stats

    training = trials("upwind", "train", TRAIN)
    arms = dict(beat.corrections(sim.scene(q, "upwind", TRAIN[0]), p))
    write(out / "bench.json", transmission.fixtures(binary, arms, p))
    selected = max(training, key=lambda k: rank(training[k]))
    if rank(training[selected])[0] < 0:
        raise ValueError("No eligible candidate")
    write(out / "selection.json", dict(selected=selected, training=training))
    names = list(dict.fromkeys(["dynamic", selected, "combined", "braked"]))
    trials("upwind", "fresh", CHECK, names)
    if selected != "dynamic":
        trials("upwind", "fine", CHECK, names[:2], True)
        for case in ("clear", "crossing", "two"):
            trials(case, case, CHECK, names[:2])
    with (out / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    write(out / "summary.json", table)
    settings = sim.passage.settings()
    for name in dict.fromkeys(["dynamic", selected]):
        rows = beat_mission.mission(binary, q, p, settings, out / name, CHECK, name)
        write(out / f"mission-{name}.json", rows)
        print(name, "returns", sum(x["home"] == "finish" for x in rows), flush=True)
    sim.validate(sources)
    write(out / "complete.json", dict(validated=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
