"""Build the SC-01 primary installed PV2 simulator for the shared blog."""

from pathlib import Path

from sysml_python import execution_session
from projects.vessel.actuation.servo.analysis import rotating
from tools.boat_analysis.environment import region
from . import (
    geographic,
    hood_lyle,
    solar_mission as study,
    integrated as sim,
    beat,
    beat_mission,
    pv2,
    sea_trial,
    storm,
    rig_view,
    prototype,
    production_load,
)


def installed_fits(q, trial, storm_fit, span):
    """Bind the measured drawings to both simulation kits without changing reference jobs.

    Probe arms use each installed CG. Keep the historical plant available
    for the 1.20 m control and never transfer its inertia to either SC-01 fit.
    """
    record = rotating.checked()

    def interface(job):
        return dict(
            probe=job["integrated"]["probe"],
            worm={k: job["worm"][k] for k in ["ratio", "wingInertiaKgM2"]},
            helm_drive={k: job["helm_drive"][k] for k in ["ratio", "wingInertiaKgM2"]},
        )

    def hardware(pack, reef):
        jobs = []
        for job in pack[2].values():
            sample = (
                rotating.bind(job, reef, record=record) if reef is not None else job
            )
            jobs.append(interface(sample))
        if not all(v == jobs[0] for v in jobs):
            raise ValueError(
                "The browser needs separate bindings for different probe or drive installations"
            )
        return jobs[0]

    out = {"reference": hardware(q, None)}
    for name, reef in [("short", False), ("storm", True)]:
        loaded = production_load.load(q, reef)
        sea = (
            trial | dict(spanM=storm_fit["spanM"], storm=storm_fit["trial"])
            if reef
            else trial | dict(spanM=span)
        )
        out[name] = hardware(loaded, reef) | dict(sea=production_load.bind(sea, reef))
    return out


@execution_session()
def build(out):
    """Keep the original H1 experiment and export the solar configuration separately."""
    model = sim.science.science_model()
    array = pv2.design(model)
    q = sim.candidate(array=array)
    seed = 4201
    p = beat.settings(model)
    control = sim.scene(q, "upwind", seed)
    trials = beat_mission.trials(control, p)
    for arm in trials.values():
        arm["helm"] = control["helm_drive"]
    variant, settings = study.tune(p, "long")
    for course, base in q[2].items():
        q[2][course] = study.fit_cartridges(
            dict(beat.corrections(base, settings))[variant], model, settings
        )
    j = q[2]["beat"]
    trials["pv2"] = dict(
        worm=j["worm"],
        helm=j["helm_drive"],
        motor=j["integrated"]["motor"],
        beat=j["survey"]["beat"],
        label="PV2 · mast spur + direct helm · longer sampling",
    )
    binary = sim.loop.build()
    wire = sim.coverage(model, binary, q[1], q[2]["straight"], False)
    cut = {
        key: model.eval("BlueDogScienceSolar::cutStudy." + key)
        for key in ("lengthM", "narrowWidthM", "gapM")
    }
    trial = sea_trial.profile(model)
    binding = "BlueDogScienceHull::gorgeCandidate."
    index, cad = prototype.load_case("upwind")
    span = model.eval(binding + "spanM")
    if (
        abs(index["boundsMm"]["Wing"][5] - index["boundsMm"]["K1"][5] - span * 1000)
        > 0.01
    ):
        raise ValueError("Shortened spar and trial span disagree")
    rig = dict(
        face=cad["face"], roots={k: cad["roots"][k] for k in ["Wing", "Spar", "W1G"]}
    )
    alternative = sea_trial.trade.apply(
        sim.scene(q, "upwind", seed) | dict(sea=trial.copy()),
        ("intermediate-longer", dict(spanM=span), "longer"),
    )
    if (
        alternative["survey"]["beat"]["holdMs"] != model.eval(binding + "holdS") * 1000
        or alternative["survey"]["beat"]["cycleMs"]
        != model.eval(binding + "cycleS") * 1000
        or abs(index["geometry"]["sail"] - model.eval(binding + "sailM2")) > 1e-8
        or abs(index["geometry"]["aspect"] - model.eval(binding + "aspect")) > 1e-8
        or abs((cad["face"] + 14.5) / 1000 - model.eval(binding + "acousticHeightM"))
        > 1e-8
    ):
        raise ValueError("Selected CAD/sampling configuration and SysML disagree")
    storm_fit = storm.browser(model)
    wire.update(
        fits=installed_fits(q, trial, storm_fit, span),
        array=array | dict(cut=cut),
        driveTrials=trials,
        seaTrial=trial,
        stabilityTrial={
            key: model.eval("BlueDogGorgeWaves::stabilityTrial." + key)
            for key in [
                "horizonMs",
                "stepMs",
                "windNoiseMps",
                "windBiasMps",
                "windLoss",
                "loadNoiseNm",
                "loadBiasNm",
                "auxiliaryW",
                "loadW",
                "rollStiffnessNm",
                "rollDampingNms",
                "uncertaintyMps2",
                "releaseLimitMs",
            ]
        },
        rollObserver={
            key: model.eval("BlueDogGorgeWaves::rollObserver." + key)
            for key in (
                "windowMs",
                "maxAgeMs",
                "inertiaScale",
                "rightingNm",
                "cubicNm",
                "dampingNms",
                "lateralKgM",
                "verticalKgM",
                "yawNms",
                "yawKgM2",
                "deadbandNm",
                "verticalFraction",
            )
        },
        windIntegrity={
            key: model.eval("BlueDogGorgeWaves::windIntegrity." + key)
            for key in ("heelPersistenceMs", "windExpiryMs")
        },
        span960=rig,
        storm=storm_fit,
        production=rig_view.browser(),
        shortSurvey=alternative["survey"],
    )
    source = model.eval("BlueDogScience::bridgeToLyle.sourceManifest")
    initial = model.eval("BlueDogScience::bridgeToLyle.initialScene")
    spec = hood_lyle.read_spec(source)
    package = region.load_package()
    if any(
        package[1].get(key) != value for key, value in region.settings(model).items()
    ):
        raise ValueError("BD02 binding differs from bridgeToLyle")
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
            Path(sea_trial.__file__),
            Path(sea_trial.trade.__file__),
            Path(prototype.__file__),
            Path(sea_trial.head_flow.__file__).with_suffix(".json"),
            Path(geographic.reach.__file__),
            *geographic.gorge.sources(),
            *hood_lyle.sources(spec),
            *storm.browser_sources(),
            *rig_view.sources(),
            Path(rotating.__file__),
            rotating.OUT,
            Path(production_load.__file__),
            sim.ROOT / production_load.configuration(model)["ledger"],
            Path(region.__file__),
            region.RUST,
            region.FOLDER / "columbia.bd02",
            region.FOLDER / "columbia.json",
        ),
        hardwareAccepted=False,
        array=array,
        variant=variant,
        parameters=settings,
    )
    sim.studio(
        out,
        q,
        seed,
        info,
        False,
        wire,
        blog_home="index.html",
        region=(spec, initial, package),
    )
    sim.validate(info["sources"])
