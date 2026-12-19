"""Check the optional upwind trial against the stock controller and motion interlocks."""

from copy import deepcopy

import pytest

from projects.hull.analysis import beat, integrated as sim
from projects.hull.analysis import feather, transmission


@pytest.mark.integration
def test_wing_options():
    """Compare an actual tack, a hard jam, watch loss and interleaved presets."""
    inputs = sim.candidate()
    p = beat.settings(sim.science.science_model())
    base = sim.scene(inputs, "upwind", 6521)
    original = deepcopy(base)
    trials = dict(beat.cases(base, p, "upwind", False))
    assert base == original
    for name, job in trials.items():
        assert job["worm"]["stallMs"] == base["worm"]["stallMs"] == 500
        assert job["worm"]["currentLimitA"] == base["worm"]["currentLimitA"]
        assert job["integrated"]["commandA"] == base["integrated"]["commandA"]
        assert job["helm_drive"] == base["helm_drive"]
        assert job["scenario"] == base["scenario"]
        assert job["settle_ms"] == base["settle_ms"]
    assert p["wheelTeeth"] * p["ratioStage"] == base["worm"]["ratio"]
    assert (
        trials["limited"]["survey"]["beat"]["motionA"] < base["integrated"]["commandA"]
    )
    exe = sim.loop.build()
    bench = beat.bench(exe, trials)
    assert bench["combined"]["locked"] and not bench["fast"]["locked"]
    assert (
        bench["combined"]["governedBreakawayNm"]
        > bench["original"]["governedBreakawayNm"]
    )
    assert bench["combined"]["governedBreakawayNm"] < base["worm"]["ratingNm"]

    def fault(case):
        return beat.configure(
            sim.scene(inputs, case, 6521), p, "margin", pilot="limited"
        )

    # The elevated W1F measurement changes tack timing. Keep the naturally
    # stalled seed alongside the injected jam and a productive crossing.
    crossing = trials["combined"] | dict(seed=6523)
    jobs = [crossing, fault("jam"), fault("lost-watch"), trials["combined"], crossing]
    rows = [
        beat.score(x)
        for x in sim.loop.execute(exe, inputs[1] | dict(jobs=jobs, workers=3))
    ]
    good, jam, watch, interrupted, again = rows
    assert interrupted["terminal"] == "await_team"
    assert interrupted["fault"] == "Servo" and interrupted["wing"]["reason"] == "stall"
    assert good == again and good["terminal"] == "finish"
    assert good["valid"] >= good["validCells"] > 0
    assert jam["fault"] == "Servo" and jam["wing"]["reason"] == "stall"
    assert jam["trip"]["noProgressMs"] == pytest.approx(500)
    assert watch["fault"] == "Safety"
    stats = beat.summarize("test", "test", [good, jam], [good, jam])
    assert stats["pairedFinishes"] == 1
    assert stats["whPerFinishedReading"] == pytest.approx(
        (good["wh"] + jam["wh"]) / good["valid"]
    )
    with pytest.raises(ValueError, match="Unmatched"):
        beat.summarize("test", "test", [good], [])

    arms = {name: trials[name] for name in transmission.ARMS}
    assert all(x["survey"] == arms["combined"]["survey"] for x in arms.values())
    assert all(x["integrated"] == base["integrated"] for x in arms.values())
    assert all(x["worm"]["ratio"] == base["worm"]["ratio"] for x in arms.values())
    with pytest.raises(ValueError):
        beat.gearbox(base, p, "unknown")
    with pytest.raises(ValueError):
        beat.gearbox(base, p | {"hybridTeeth": 31}, "hybrid")
    runs = transmission.fixtures(exe, arms, p)
    powered = runs["planet"]["runs"]
    dynamic = runs["dynamic"]["runs"]
    hold = dynamic["hold"]
    assert 0 < hold["shortS"] < hold["elapsedS"]
    assert hold["shortEntries"] > 1 and hold["shortHeatWh"] > 0
    assert hold["releaseWh"] == 0 and not hold["tripped"]
    assert hold["shortPeakA"] <= base["integrated"]["commandA"] * p["shortFraction"]
    assert hold["endAngleRad"] == pytest.approx(-dynamic["reverse"]["endAngleRad"])
    assert hold["meanW"] < powered["hold"]["meanW"]
    assert hold["peakErrorRad"] > powered["hold"]["peakErrorRad"]
    assert dynamic["off"]["shortS"] == 0
    assert dynamic["off"]["endAngleRad"] == powered["off"]["endAngleRad"]
    assert dynamic["jam"]["tripped"]
    braked = runs["braked"]["runs"]
    assert powered["hold"]["meanW"] > braked["hold"]["meanW"]
    assert powered["off"]["holdSlipRad"] > 1
    assert braked["off"]["holdSlipRad"] == 0
    assert braked["overload"]["holdSlipRad"] > 1
    assert braked["jam"]["releaseWh"] > 0
    assert runs["planet"]["dyno"]["efficiency"] == pytest.approx(
        p["stageEta"] ** 3 * p["transferEta"]
    )
    assert runs["hybrid"]["dyno"]["efficiency"] < runs["planet"]["dyno"]["efficiency"]
    pack = transmission.package(p, arms)
    assert pack["dynamic"] == pack["planet"]
    assert (
        pack["braked"]["axialMarginMm"]
        == pack["planet"]["axialMarginMm"] - p["brakeDepthMm"]
    )
    assert not any(x["fitVerified"] for x in pack.values())

    options = dict(beat.corrections(base, p))
    assert len(options) == 6
    assert options["dynamic"] == trials["dynamic"]
    for candidate in options.values():
        for field in ("holdBandRad", "stallMs", "currentLimitA"):
            assert candidate["worm"][field] == base["worm"][field]
    checks = transmission.fixtures(exe, options, p)
    assert all(x["runs"]["jam"]["tripped"] for x in checks.values())
    cuts = feather.probe(exe, inputs, p, "upwind", [6521])["rows"]
    available = [x for x in cuts if "mode" in x]
    assert available
    for start in {x["cutMs"] for x in available}:
        forks = [x for x in available if x["cutMs"] == start]
        assert len(forks) == 3
        assert all(x["points"][0] == forks[0]["points"][0] for x in forks)
        assert next(x for x in forks if x["mode"] == "Held")["travelRad"] == 0
    assert feather.summarize([{"unavailable": True}])["Installed"]["tailForceN"] is None
    assert feather.rank(stats | dict(collisions=1))[0] < 0
