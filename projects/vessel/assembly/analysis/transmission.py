"""Compare S1 wing transmissions on identical draws and loaded shaft fixtures."""

import argparse
import csv
from math import tan
from pathlib import Path
from statistics import mean

from sysml_python import execution_session

from . import beat, beat_mission, integrated as sim, matched

ARMS = ("combined", "planet", "dynamic", "braked", "hybrid", "legacy")
FIRST = list(range(6521, 6545))
SEEDS = FIRST + list(range(16521, 16545))


def package(p, arms):
    """Signed mm remaining before allowances for tooth tips, seals and supports."""
    end = p["bodyLengthMm"] / 2 - p["wallMm"] - p["outputXMm"]
    motor = p["outputXMm"] - p["axisSpacingMm"]
    radius = min(p["bodyWidthMm"] / 2, p["bodyLengthMm"] / 2 + motor) - p["wallMm"]
    result = {}
    for name, j in arms.items():
        planet = name in ("planet", "dynamic", "braked")
        hybrid = name == "hybrid"
        module = p["hybridModuleMm"] if hybrid else p["moduleMm"]
        wheel = p["hybridTeeth"] if hybrid else p["wheelTeeth"]
        pitch = p["transferPitchMm"] if planet else wheel * module
        # Normal module approximation. Worm OD alone bounds its axial projection.
        depth = (
            (
                3 * p["stageDepthMm"]
                + p["transferDepthMm"]
                + (p["brakeDepthMm"] if name == "braked" else 0)
            )
            if planet
            else module * (2 + 1 / tan(j["worm"]["leadRad"]))
        )
        result[name] = dict(
            outputPitchMarginMm=end - pitch / 2,
            motorStageMarginMm=radius - p["stageDiameterMm"] / 2
            if planet or hybrid
            else None,
            axialMarginMm=p["wingBayMm"] - depth,
            depthBasis="stack" if planet else "worm OD only",
            fitVerified=False,
        )
    return result


def fixtures(binary, arms, p):
    """Isolate holding from navigation. Include power cut, overload and jam."""
    duties = {}
    for name, load, enabled, jam in [
        ("hold", p["holdTestNm"], 1, 0),
        ("light", p["holdTestNm"] / 4, 1, 0),
        ("reverse", -p["holdTestNm"], 1, 0),
        ("off", p["holdTestNm"], 0, 0),
        ("overload", 2 * p["brakeNm"], 0, 0),
        ("jam", 0, 1, 1),
    ]:
        duties[name] = dict(
            stepMs=10,
            initialRad=0,
            samples=[[1 if jam else 0, -load, enabled, jam]]
            * int(p["holdDurationS"] * 100),
        )
    bench = beat.fixture(binary, arms, list(duties.values()))
    for v in bench.values():
        v["runs"] = dict(zip(duties, v["runs"], strict=True))
        trip = v["runs"]["jam"]["tripSample"]
        if abs(trip["noProgressMs"] - 500) > 1e-6:
            raise ValueError("Changed S1 stall interlock")
    return bench


@execution_session()
def run(out):
    """Persist job templates, ordered native metrics, model inputs and gated sorties."""
    out.mkdir(parents=True, exist_ok=False)
    model = sim.science.science_model()
    p = beat.settings(model)
    q = sim.candidate()
    binary = sim.loop.build()
    sources = sim.fingerprints(
        Path(__file__),
        Path(beat.__file__),
        Path(matched.__file__),
        Path(beat_mission.__file__),
        sim.ROOT / "projects/vessel/actuation/servo/cad/S1-Wing.step",
    )
    write = sim.loop.write
    write(out / "candidate.json", q[0])
    write(
        out / "provenance.json",
        dict(
            runtime=sim.science.REVISION,
            sources=sources,
            parameters=p,
            seeds=SEEDS,
            compiler=sim.loop.invoke("rustc", "-Vv").decode(),
            binary=sim.hull_study.digest(sim.loop.CRATE / binary),
            hardwareAccepted=False,
        ),
    )
    table = []

    def batch(case, name, j, seeds, ref):
        rows = []
        for i in range(0, len(seeds), 24):
            jobs = [j | dict(seed=s) for s in seeds[i : i + 24]]
            for item in sim.loop.execute(binary, q[1] | dict(jobs=jobs, workers=12)):
                w = item["metrics"]["worm"]
                rows.append(
                    beat.score(item)
                    | {
                        k: w[k]
                        for k in (
                            "releaseWh",
                            "inBandWh",
                            "inBandS",
                            "backdriveRad",
                            "rmsErrorRad",
                            "shortS",
                            "shortHeatWh",
                            "shortEntries",
                            "shortPeakA",
                        )
                    }
                )
        if [x["seed"] for x in rows] != seeds:
            raise ValueError("Unmatched jobs")
        write(
            out / f"{case}-{name}.json",
            dict(
                config=q[1]["config"],
                template=j,
                templateHash=sim.fingerprint(j),
                rows=rows,
            ),
        )
        stats = beat.summarize(case, name, rows, ref or rows)
        stats.update(
            {
                k: mean(x[k] for x in rows)
                for k in (
                    "releaseWh",
                    "inBandWh",
                    "inBandS",
                    "backdriveRad",
                    "rmsErrorRad",
                    "shortS",
                    "shortHeatWh",
                    "shortEntries",
                    "shortPeakA",
                )
            }
        )
        table.append(stats)
        print(
            case,
            name,
            stats["finishes"],
            stats["stalls"],
            stats["validOnFinishes"],
            stats["whPerFinishedReading"],
            flush=True,
        )
        return rows

    for case in beat.CASES:
        base = sim.scene(q, case, FIRST[0])
        arms = {name: beat.gearbox(base, p, name) for name in ARMS}
        if case == "upwind":
            write(out / "package.json", package(p, arms))
            write(out / "bench.json", fixtures(binary, arms, p))
        ref = None
        for name, j in arms.items():
            rows = batch(case, name, j, SEEDS if case == "upwind" else FIRST, ref)
            if ref is None:
                ref = rows
    base = sim.scene(q, "upwind", FIRST[0])
    for case in ("fine", "loss"):
        ref = None
        for name in ARMS[:-1]:
            j = beat.gearbox(base, p, name)
            w = j["worm"]
            if case == "fine":
                j["step_ms"] //= 2
            elif "planetary" in w:
                w["pregearEfficiency"] = model.eval(sim.SERVO + "lowerEfficiency")
            else:
                for k in ("frictionCoefficient", "staticFrictionCoefficient"):
                    w[k] *= p["roughFactor"]
            rows = batch(case, name, j, FIRST, ref)
            if ref is None:
                ref = rows
    write(out / "summary.json", table)
    with (out / "comparison.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    settings = sim.passage.settings()
    for name in ARMS[:-1]:
        rows = beat_mission.mission(binary, q, p, settings, out / name, FIRST, name)
        write(out / f"mission-{name}.json", rows)
        print("returns", name, sum(x["home"] == "finish" for x in rows), flush=True)
    sim.validate(sources)
    write(out / "complete.json", dict(validated=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    run(parser.parse_args().output)
