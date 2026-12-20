"""Couple PV2 with propulsion, sensor duty, sampling and the protected return."""

from pathlib import Path
import argparse
from sysml_python import execution_session
from . import beat, beat_mission, integrated as sim, pv2, matched

FAST = "hold-wide-fast"
OPTIONS = {
    "reference": ("dynamic", 0, 0),
    "fast": (FAST, 0, 0),
    "short": (FAST, 0, -1),
    "long": (FAST, 1, 0),
    "rest": (FAST, 0, 1),
}


def tune(p, key):
    """Perturb hold and recovery by whole sampling periods around the model."""
    variant, h, r = OPTIONS[key]
    return variant, p | dict(
        holdPeriods=p["holdPeriods"] + h, rebuildPeriods=p["rebuildPeriods"] + r
    )


def fit_cartridges(job, model, settings):
    """Fit physical reductions *after* making the matched I1 controller trial.

    Job is an isolated deep copy. Replace both ratios atomically in the
    integrated binding and plants. Keep power, protection and angular limits.
    Backlash and drag are provisional. Both planetary drives lose retention
    on disable. The helm has no brake and no shorting hold experiment.
    """

    def h(key):
        return model.eval(sim.SERVO + key)

    control = job["integrated"]
    if (
        control["motor"] != h("motorSku")
        or "planetary" not in job["worm"]
        or any(
            control[axis + "Ratio"] != h("control" + axis.title() + "Ratio")
            for axis in ("wing", "helm")
        )
    ):
        raise ValueError("Require calibrated FIT1034 comparison profiles")
    for axis, key in (("wing", "worm"), ("helm", "helm_drive")):
        d = job[key]
        ratio = h(axis + "Ratio")
        control[axis + "Ratio"] = d["ratio"] = ratio
        d["sealNm"] = h(axis + "SealTrialNm")
        d["pregearEfficiency"] = settings["stageEta"] ** 3
        if axis == "wing":
            d["pregearEfficiency"] *= settings["transferEta"]
        else:
            d["backlashRad"] = settings["planetLashRad"]
            d["planetary"] = dict(
                startFactor=settings["planetStartFactor"], brakeNm=0, releaseW=0
            )
        if d["loadedRateRadS"] * ratio > h("speedRPM") * 3.141592653589793 / 30:
            raise ValueError("Drive command exceeds FIT1034 speed")
    return job


def sources():
    """Include CAD exchange, weather and controller drivers in provenance."""
    return sim.fingerprints(
        *[
            Path(m.__file__).resolve()
            for m in (pv2, pv2.deck_cells, beat, beat_mission, matched)
        ],
        Path(__file__).resolve(),
        sim.solar.WEATHER,
        pv2.CAD / "PV2.step",
        pv2.CAD / "PV2.sc",
    )


@execution_session()
def run(out, winner=None):
    """Screen upwind legs, then use fresh paired seeds for selection checks and returns."""
    out.mkdir(exist_ok=False, parents=True)
    m = sim.science.science_model()
    p = beat.settings(m)
    q = sim.candidate(array=pv2.design(m))
    binary = sim.loop.build()
    seeds = list(range(4101, 4113) if not winner else range(4201, 4213))
    info = dict(
        runtime=sim.science.REVISION,
        sources=sources(),
        seeds=seeds,
        parameters=p,
        compiler=sim.loop.invoke("rustc", "-Vv").decode(),
        binary=sim.hull_study.digest(sim.loop.CRATE / binary),
        hardwareAccepted=False,
    )
    write = sim.loop.write
    write(out / "provenance.json", info)
    write(out / "candidate.json", q[0])
    ref = None
    for key in ["reference", winner, "dark"] if winner else OPTIONS:
        variant, t = tune(p, winner if key == "dark" else key)
        base = sim.scene(q, "upwind", seeds[0])
        job = fit_cartridges(dict(beat.corrections(base, t))[variant], m, t)
        if key == "dark":
            job["integrated"]["irradiance"] = 0
        write(out / (key + "-template.json"), job)
        result = sim.loop.execute(
            binary, q[1] | dict(workers=12, jobs=[job | dict(seed=s) for s in seeds])
        )
        for r in result:
            sim.verify_energy(r["metrics"])
        rows = [beat.score(r) for r in result]
        ref = ref or rows
        summary = beat.summarize("upwind", key, rows, ref)
        write(out / (key + ".json"), dict(summary=summary, rows=rows))
        print(
            key,
            *(
                summary[k]
                for k in (
                    "finishes",
                    "stalls",
                    "validOnFinishes",
                    "whPerFinishedReading",
                    "wh",
                    "solarWh",
                )
            ),
            flush=True,
        )
        if winner and key != "dark":
            legs = beat_mission.mission(
                binary, q, t, sim.passage.settings(), out / key, seeds, variant, physical=True
            )
            write(out / (key + "-mission.json"), legs)
            print(key, "home", sum(l["home"] == "finish" for l in legs), flush=True)
    sim.validate(info["sources"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--winner", choices=list(OPTIONS)[1:])
    args = parser.parse_args()
    run(args.out, args.winner)
