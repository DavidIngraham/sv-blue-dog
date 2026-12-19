"""Challenge the health, drive and evidence boundaries on development cases only."""

from copy import deepcopy

import pytest

from projects.sailing.analysis import worm_assembly_study as study
from projects.sailing.analysis import worm_gain as gain
from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis.optimization import worm_assembly as bank

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def probe():
    """Build recorded duties, commanded turn and seizure with the real host bridge."""
    p = study.limits()
    binding, c, jobs = study.cases(p, False)
    v = nav.worm_assemblies()[study.old.INITIAL]
    cases = []
    for label in ("straight", "rough", "beat", "earlyJam"):
        i, j = next((i, j) for i, j in jobs if i["case"] == label)
        cases.append((i, j | dict(worm_duty=True)))
    batch, index = study.old.schedule(
        cases, dict(reference=None, prior=study.prior(), candidate=v), {}, 3, c
    )
    binary = loop.build()
    rows = loop.execute(binary, batch)
    study.check_batch(rows, index, batch)
    return p, v, binary, batch, index, rows


def test_exact_v2_replay_and_health(probe):
    """Untrimmed raw shaft commands must reproduce all energy and electronics terms."""
    p, v, binary, batch, index, rows = probe
    operating = rows[2::3]
    duties = [j["metrics"]["worm_duty"] for j in operating]
    replay = bank.evaluate(binary, [v], 3, duties)[0]
    assert replay["runs"] == [j["metrics"]["worm"] for j in operating]
    assert replay["dyno"]["standbyW"] == pytest.approx(p["standbyBudgetW"])
    assert replay["dyno"]["standbyW"] > v["standbyW"]
    assert replay["runs"][0]["gateWh"] > 0
    assert replay["runs"][0]["monitorWh"] > 0
    monitoring = study.analysis_values(study.HEALTH)
    jam = study.health(rows, index[-1:], "candidate", monitoring)
    assert jam["attempts"] == jam["reports"] == jam["notifiedRetrievals"] == 1
    r = jam["records"][0]
    assert r["onset"] <= r["exercised"] <= r["trip"] < r["report"] <= r["request"]
    assert rows[-1]["metrics"]["terminal"] == "await_team"
    with pytest.raises(ValueError, match="balance"):
        bank.check_losses(replay["runs"][0] | dict(gateWh=1.0))


def test_hold_requires_both_directions(probe):
    """Even a statically locking gear must resist backdrive when already moving."""
    p, v, binary, *_ = probe
    models = [
        next(
            d
            for g, d in nav.worm_grid()
            if g["quotient"] == q and g["motor"] == study.old.INITIAL
        )
        for q in (30, 36)
    ]
    low = [nav.worm_v2_stress(x, p)["slippery"] for x in models]
    runs = bank.evaluate(binary, low, 2, bank.fixture(p["rating"]))
    test = [bank.hold(r, u) for r, u in zip(runs, low, strict=True)]
    assert all(x["static"] for x in test)
    assert not test[0]["dynamic"]
    assert test[1]["dynamic"]
    assert len(test[1]["directions"]) == 2
    bad = deepcopy(runs[1])
    bad["runs"][-1]["endRateRadS"] = 1
    assert not bank.hold(bad, v)["dynamic"]


def test_raw_mismatch(probe):
    """Reject a missing arm, changed profile or stale health before reducing energy."""
    p, v, binary, batch, index, rows = probe
    with pytest.raises(ValueError):
        study.check_batch(rows[:-1], index, batch)
    with pytest.raises(ValueError):
        study.check_batch(
            rows,
            index,
            batch | dict(jobs=[batch["jobs"][0] | dict(seed=5), *batch["jobs"][1:]]),
        )
    copy = rows.copy()
    m = rows[-1]["metrics"].copy()
    h = m.pop("worm_health")
    copy[-1] = rows[-1] | dict(metrics=m)
    with pytest.raises(ValueError, match="Missing drive"):
        study.check_batch(copy, index, batch)
    m["worm_health"] = h | dict(reportMs=0)
    with pytest.raises(ValueError, match="ordering"):
        study.health(copy, index[-1:], "candidate", study.analysis_values(study.HEALTH))
    # A genuine shutdown at 9.182 s can pre-empt an assigned 12 s
    # seizure. The pilot received a real alarm but saw no injected jam.
    ref = copy[-1]["job"]
    copy[-1]["job"] = ref | dict(scenario=ref["scenario"] | dict(onset=12))
    m["worm_health"] = h | dict(
        firstDemandMs=None, tripMs=9182, reportMs=9300, retrievalMs=9300
    )
    m["request_ms"] = 9300
    early = study.health(
        copy, index[-1:], "candidate", study.analysis_values(study.HEALTH)
    )
    assert early["prematureTrips"] == early["attempts"] == 1
    assert early["reports"] == early["notifiedRetrievals"] == early["retrievals"] == 0


def test_disjoint_challenges():
    """Named rough cases are development regressions even when outside the main draw range."""
    p = study.limits()
    _, _, jobs = study.cases(p, False)
    narrow = study.challenge(p, jobs)
    assert len(narrow) == 6
    assert not set(study.old.weather(p, True)) & {i["seed"] for i, j in jobs + narrow}
    with pytest.raises(ValueError):
        study.cases(p | dict(trainChallengeSeeds=[p["reservedFirst"]]), False)


def test_criteria():
    """Prove each new limit is separate from the aligned completion and energy objectives."""
    p = study.limits()
    inputs = dict(
        speedRadS=p["rate"],
        standbyW=p["standbyW"] / 2,
        lock=True,
        meanW=0.08,
        upwindW=0.09,
        driveW=0.7,
        upwindDriveW=0.6,
        nUpwind=10,
        finishedUpwind=10,
        lostCells=0,
        lostFinishes=0,
        newHazards=0,
        lostRetrievals=0,
        trips=0,
        slipperyLock=True,
        slipperyDynamicLock=True,
        governedMarginSpeedRadS=p["rateFraction"] * p["rate"],
        jamAttempts=2,
        jamReports=2,
        jamRetrievals=2,
        monitorFailures=4,
        monitorRetrievals=4,
    )
    assert study.assess(inputs)["verdict"] == "pass"
    for key, value in dict(
        slipperyLock=False,
        slipperyDynamicLock=False,
        governedMarginSpeedRadS=0.0,
        jamReports=1,
        jamRetrievals=1,
        monitorRetrievals=3,
        lostCells=1,
        trips=1,
        upwindW=p["targetW"],
        standbyW=p["standbyW"],
    ).items():
        assert study.assess(inputs | {key: value})["verdict"] == "fail"
    assert (
        study.assess(inputs | dict(nUpwind=0, finishedUpwind=0))["verdict"]
        == "inconclusive"
    )


def test_recorder_boundary(tmp_path, monkeypatch):
    """Stale source IDs and incomplete design evidence cannot start confirmation."""
    loop.write(
        tmp_path / "provenance.json", dict(stage="design", sources={}, artifacts={})
    )
    with pytest.raises(ValueError, match="Wrong configuration"):
        study.frozen(tmp_path, dict(sources={"fake": "value"}))
    with pytest.raises(ValueError, match="Missing or changed"):
        study.frozen(tmp_path, dict(sources={}))
    loop.write(
        tmp_path / "provenance.json", dict(stage="gain", sources={}, artifacts={})
    )
    with pytest.raises(ValueError, match="Changed pre-selection"):
        gain.frozen(tmp_path, dict(sources={}))
    monkeypatch.setattr(gain, "_sources", lambda: {"added.sysml": "revised"})
    with pytest.raises(ValueError, match="unsealed"):
        gain._seal(tmp_path, dict(sources={}), {}, 0)
    assert study.read(tmp_path / "changed-sources.json") == {"added.sysml": "revised"}


def test_selecting_a_slow_gain_preserves_coverage_and_travel():
    """A drive cannot win by skipping a visit or ignoring commands in either cohort."""
    p = study.limits()
    q = gain.schedules(p)
    assert set(study.old.weather(q, False)).isdisjoint(study.old.weather(p, False))
    with pytest.raises(ValueError):
        gain.schedules(p | dict(validationFirst=p["reservedFirst"]))

    replay = [dict(benchFlags=dict(speed=True), trackingOK=True, hotStart=False)] * 3
    screen = dict(
        worm=dict(trips=0), lost=0, lostFinishes=0, newHazards=0, torqueViolations=0
    )
    group = screen | dict(
        finished=10,
        n=10,
        travelFraction=1.0,
        tracking=dict(rmsErrorRad=0.1),
        watts=dict(wing=0.14, drives=0.45),
    )
    labels = ["trial0", "trial1", "trial2"]

    def same(record):
        return dict.fromkeys(labels, record)

    full = dict(
        ordinary=same(group),
        upwind=same(group),
        jam=same(dict(attempts=2, notifiedRetrievals=2)),
        faults=same(dict(missedLossRequests=0, unexposed=0, newHazards=0)),
    )
    more = deepcopy(full)
    cheaper = group | dict(watts=dict(wing=0.10, drives=0.4))
    more["ordinary"]["trial0"] = cheaper | dict(lost=1)
    more["upwind"]["trial1"] = cheaper | dict(travelFraction=0.82)
    ranks = gain.rank([0, 1, 2], replay, p, same(screen), full, more)
    assert ranks[0]["label"] == "trial2"


def test_energy_and_motion_shortlist_preserves_speed_controls():
    """Advance both criteria and exclude a low-energy candidate with an actual trip."""

    def entry(tau, error, trips=0):
        return dict(
            ordinary=dict(rmsErrorRad=error, trips=trips),
            trackingOK=True,
            designs=[dict(motor="example")],
            benchFlags=dict(speed=True),
            profile=dict(ratio=1, leadRad=0.03, speedTauS=tau, positionTauS=0.2),
        )

    scores = [
        entry(0.025, 0.07, 1),
        entry(0.025, 0.11),
        entry(0.025, 0.09),
        entry(0.025, 0.10),
        entry(0.035, 0.08),
    ]
    assert gain.challenge_ids(scores) == [1, 2, 4]
    with pytest.raises(ValueError, match="No assembly"):
        gain.challenge_ids(scores[:1])


def test_paired_loss_cannot_be_offset_by_new_cell():
    """The same new cell can be irrelevant to one baseline and recover another."""
    arms = dict(reference=0, previous=1, candidate=2)
    data = [
        dict(metrics=dict(eligible_cells=cells)) for cells in ([0, 1], [1, 2], [0, 2])
    ]
    outcomes = gain.compare_cells(data, [dict(block="ordinary", arms=arms)], arms)[
        "candidate"
    ]
    assert outcomes["reference"]["lost"] == outcomes["previous"]["lost"] == 1
    assert outcomes["reference"]["gained"] == 1
    assert outcomes["previous"]["misses"] == [dict(attempt=0, cells=[1])]


def test_development_monitor_and_reduction(tmp_path):
    """Validate the complete reduction and fault exposure before freezing any design."""
    p = study.limits()
    _, c, all_jobs = study.cases(p, False)
    jobs = []
    for k in ("straight", "beat"):
        for armed in (False, True):
            jobs.append(
                next(
                    (i, j)
                    for i, j in all_jobs
                    if i["case"] == k and i["stress"] == armed
                )
            )
    jobs.append(next((i, j) for i, j in all_jobs if i["case"] == "earlyJam"))
    v = nav.worm_assemblies()[study.old.INITIAL]
    profiles = dict(reference=None, previous=study.prior(), candidate=v)
    t = study.analysis_values(study.HEALTH)
    rows, batch, index, build = study.coupled(
        tmp_path / "pilot", c, jobs, profiles, {}, 3, t
    )
    report = study.summary(rows, index, profiles, {}, t)
    checks = bank.inspect(loop.build(), [v], p, 3, nav.worm_v2_stress)[0]
    monitor, again = study.transport_checks(
        tmp_path / "monitor", v, p, t, c, 3, jobs, rows, index
    )
    assert build == again
    assert monitor["monitorFailures"] == monitor["monitorRetrievals"] == 3
    assert monitor["latent"] == 1 and not monitor["latentTrips"]
    assert monitor["singleMissFalseAlarms"] == 0
    assert study.verify(report, checks, monitor)["outputs"]["monitorOK"]
    assert "W105" in study.chart(report, p)
    assert "Complete assembly" in gain.energy_chart(report)
    assert len(batch["jobs"]) == 15 and report["upwind"]["candidate"]["n"] == 2
