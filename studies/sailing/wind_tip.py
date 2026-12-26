"""Replay matched upwind legs with and without provisional tip flow effects."""

from pathlib import Path
from sysml_python import execution_session
from projects.vessel.assembly.analysis import integrated as sim, beat, pv2, solar_mission


@execution_session()
def run(out):
    """Write per-seed finish, stall and energy outcomes with native input fingerprints."""
    out.mkdir(parents=True, exist_ok=False)
    m = sim.science.science_model()
    p = beat.settings(m)
    exe = sim.loop.build()
    sources = solar_mission.sources() | sim.survey.source_hashes(
        [Path(__file__).resolve()]
    )
    for solar in [False, True]:
        q = sim.candidate(array=pv2.design(m) if solar else None)
        seeds = list(range(4201, 4213)) if solar else list(range(6521, 6527))
        base = sim.scene(q, "upwind", seeds[0])
        if solar:
            variant, settings = solar_mission.tune(p, "long")
            job = dict(beat.corrections(base, settings))[variant]
        else:
            job = dict(beat.cases(base, p, "upwind", False))["combined"]
        for effects in (True, False):
            name = ("pv2" if solar else "worm") + ("-tip" if effects else "-uniform")
            profile = job["integrated"].copy()
            if not effects:
                profile.update(windShear=0, windLayerM=0, windTipGain=0, windWakeGain=0)
            jobs = [job | dict(seed=s, integrated=profile) for s in seeds]
            results = sim.loop.execute(exe, q[1] | dict(jobs=jobs, workers=12))
            rows = []
            for r in results:
                sim.verify_energy(r["metrics"])
                row = beat.score(r)
                e = r["metrics"]["integrated"]
                row["head"] = {k: v for k, v in e.items() if k.startswith("wind_")}
                rows.append(row)
            summary = beat.summarize("upwind", name, rows, rows)
            print(
                name,
                [(r["seed"], r["fault"], r["valid"]) for r in rows],
                summary["finishes"],
                summary["stalls"],
                summary["validOnFinishes"],
                flush=True,
            )
            sim.loop.write(
                out / (name + ".json"),
                dict(
                    rows=rows,
                    summary=summary,
                    template=jobs[0],
                    candidate=q[0]["fingerprint"],
                ),
            )
    sim.validate(sources)
    sim.loop.write(
        out / "sources.json",
        dict(
            sources=sources,
            runtime=sim.science.REVISION,
            binary=sim.hull_study.digest(sim.loop.CRATE / exe),
        ),
    )


if __name__ == "__main__":
    run(sim.ROOT / "build/analysis/SC-01/wind-upwind")
