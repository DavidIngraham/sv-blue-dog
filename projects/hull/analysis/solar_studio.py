"""Build the SC-01 primary installed PV2 simulator for the shared blog."""

from pathlib import Path

from sysml_python import execution_session
from . import (
    geographic,
    solar_mission as study,
    integrated as sim,
    beat,
    beat_mission,
    pv2,
)


@execution_session()
def build(out):
    """Keep the original H1 experiment and export the solar configuration separately."""
    model = sim.science.science_model()
    array = pv2.design(model)
    q = sim.candidate(array=array)
    seed = 4201
    p = beat.settings(model)
    trials = beat_mission.trials(sim.scene(q, "upwind", seed), p)
    variant, settings = study.tune(p, "long")
    for course, base in q[2].items():
        q[2][course] = dict(beat.corrections(base, settings))[variant]
    j = q[2]["beat"]
    trials["pv2"] = dict(
        worm=j["worm"],
        motor=j["integrated"]["motor"],
        beat=j["survey"]["beat"],
        label="PV2 · planetary · fast recapture + longer sampling",
    )
    binary = sim.loop.build()
    wire = sim.coverage(model, binary, q[1], q[2]["straight"], False)
    cut = {
        key: model.eval("BlueDogScienceSolar::cutStudy." + key)
        for key in ("lengthM", "narrowWidthM", "gapM")
    }
    wire.update(array=array | dict(cut=cut), driveTrials=trials)
    browser = sim.survey.source_hashes(
        [
            Path(__file__).resolve(),
            *(
                f
                for f in (sim.loop.CRATE / "replay").iterdir()
                if f.suffix in (".jsx", ".mjs", ".css", ".json")
            ),
        ]
    )
    info = dict(
        runtime=sim.science.REVISION,
        sources=study.sources()
        | browser
        | sim.fingerprints(
            Path(geographic.__file__),
            Path(geographic.reach.__file__),
            *geographic.gorge.sources(),
        ),
        hardwareAccepted=False,
        array=array,
        variant=variant,
        parameters=settings,
    )
    sim.studio(out, q, seed, info, False, wire, blog_home="index.html")
    sim.validate(info["sources"])
