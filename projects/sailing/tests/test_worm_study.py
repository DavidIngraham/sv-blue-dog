"""Check coupled and replay worm-drive evidence on the pinned vessel configuration."""

import math

import pytest

from projects.sailing.analysis import worm_study as study
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.model.runtime import analysis_values
from tools.boat_analysis.optimization import worm

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def sample():
    """Expose normal and jammed cases to both coupled and open-loop integration."""
    limits = analysis_values(study.SEARCH)
    p = nav.worm_profiles()[study.INITIAL]
    _, c, templates = study.templates(limits, True)
    cases = []
    for label in ("beat", "rough", "earlyJam"):
        index, j = next(pair for pair in templates if pair[0]["case"] == label)
        cases.append((index, j | dict(worm_duty=True)))
    batch, index = study.schedule(cases, {"reference": None, "initial": p}, {}, 2, c)
    binary = loop.build()
    rows = loop.execute(binary, batch)
    study.validate_run(batch, index, rows)
    return limits, p, binary, batch, rows


def test_duty_round_trip(sample):
    """The recorded command and external moment must reproduce the exact coupled shaft."""
    _, p, binary, _, rows = sample
    coupled = rows[1::2]
    duties = [r["metrics"]["worm_duty"] for r in coupled]
    result = worm.evaluate(binary, [p], 2, duties)[0]
    assert result["runs"] == [r["metrics"]["worm"] for r in coupled]
    assert any(s[3] for s in duties[-1]["samples"])
    assert result["runs"][-1]["tripped"]
    # The initial 200:1 assembly latches on a genuine small correction
    # under rising torque before its PI loop develops breakaway effort.
    # Keep this first beat as an integration case, separate from the 15
    # completely untouched confirmation seeds.
    assert not any(s[3] for s in duties[0]["samples"])
    assert result["runs"][0]["tripped"]
    assert result["runs"][0]["peakC"] < p["maxC"]
    assert coupled[0]["metrics"]["terminal"] == "await_team"
    assert not result["runs"][1]["tripped"]
    assert all(m["peakTorqueNm"] <= p["ratingNm"] + 1e-8 for m in result["runs"])
    assert all(r["metrics"]["worm_tracking"]["enabledS"] > 0 for r in rows)


def test_governor_and_static_friction(sample):
    """The installed limit still applies when the ungoverned motor has more torque."""
    limits, p, binary, _, _ = sample
    q = worm.stress(p, limits)["slippery"]
    full, low = worm.evaluate(binary, [p, q], 2)
    assert full["dyno"]["governedSpeedRadS"] < limits["rate"]
    assert full["dyno"]["locked"] and not low["dyno"]["locked"]
    assert full["dyno"]["standbyW"] == pytest.approx(p["standbyW"])
    assert low["dyno"]["holdSlipRad"] > full["dyno"]["holdSlipRad"]
    assert [e["loadNm"] for e in full["dyno"]["envelope"]] == pytest.approx(
        [0, 0.5 * p["ratingNm"], p["dynoMargin"] * p["ratingNm"], p["ratingNm"]]
    )


def test_incomplete_measurements_fail(sample):
    """Reject lost samples, unbalanced energy and a mismatched design during reassessment."""
    _, _, _, _, rows = sample
    valid = rows[0]
    m = valid["metrics"]
    bad = m["worm_duty"] | dict(samples=m["worm_duty"]["samples"][:-1])
    with pytest.raises(ValueError):
        worm.extract([valid | dict(metrics=m | dict(worm_duty=bad))])
    run = rows[1]["metrics"]["worm"]
    with pytest.raises(ValueError):
        worm.pool([run | dict(copperWh=run["copperWh"] + 0.001)])
    with pytest.raises(ValueError):
        worm.pool([run | dict(meanW=math.nan)])


def test_native_grid_and_draws():
    """All design choices come from the profile bank, with disjoint weather blocks."""
    p = analysis_values(study.SEARCH)
    profiles = nav.worm_profiles()
    designs = list(worm.candidates(profiles, p))
    n = len(profiles) * len(p["teeth"]) * len(p["quotients"]) * len(p["preRatios"])
    assert len(designs) == n
    assert any(
        g["motor"] == study.INITIAL and w["ratio"] == profiles[study.INITIAL]["ratio"]
        for g, w in designs
    )
    assert not set(study.weather(p, False)) & set(study.weather(p, True))
    with pytest.raises(ValueError):
        study.weather(p | dict(reservedFirst=p["developmentFirst"]), True)
    with pytest.raises(ValueError):
        list(worm.candidates(profiles, p | dict(teeth=[1.1])))


def test_native_criteria_are_independent():
    """Probe strict bus and standby limits, speed equality and noncompensating failures."""
    limits = analysis_values(study.SEARCH)
    valid = dict(
        speedRadS=limits["rate"],
        standbyW=limits["standbyW"] / 2,
        lock=True,
        meanW=limits["targetW"] / 2,
        upwindW=limits["targetW"] / 2,
        driveW=0.5,
        upwindDriveW=0.5,
        nUpwind=10,
        finishedUpwind=9,
        lostCells=0,
        lostFinishes=0,
        newHazards=0,
        lostRetrievals=0,
        trips=0,
    )
    assert study.assess(valid)["outputs"]["screenOK"]
    for key, x in dict(
        standbyW=limits["standbyW"],
        meanW=limits["targetW"],
        upwindW=limits["targetW"],
        driveW=limits["driveW"],
        lock=False,
        lostCells=1,
        lostFinishes=1,
        lostRetrievals=1,
        trips=1,
        newHazards=1,
        finishedUpwind=8,
    ).items():
        assert not study.assess(valid | {key: x})["outputs"]["screenOK"]
    assert (
        study.assess(valid | dict(nUpwind=0, finishedUpwind=0))["verdict"]
        == "inconclusive"
    )


def test_file_seal_rejects_replaced_selection(tmp_path):
    """A revised drive or changed driver cannot inherit the frozen duty evidence."""
    loop.write(tmp_path / "selected.json", {})
    loop.write(
        tmp_path / "provenance.json",
        dict(stage="search", sources={}, artifacts={"selected.json": "wrong"}),
    )
    with pytest.raises(ValueError, match="Changed model"):
        study._load_selection(tmp_path, dict(sources={"driver": "changed"}))
    with pytest.raises(ValueError, match="freeze input"):
        study._load_selection(tmp_path, dict(sources={}))
