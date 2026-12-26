"""Exercise H1 controller selection and pack accounting against the release runner."""

import json
import subprocess
from pathlib import Path
import pytest

from projects.vessel.assembly.analysis import (
    coupled,
    steering,
    survey,
    passage,
    prebuild,
    bench_cases,
)
from tools.boat_analysis.evidence.records import digest
from tools.boat_analysis import hull_study, sailing_loop as loop


@pytest.mark.integration
def test_h1_steering():
    """Check matched jobs, meter closure, invalid combinations and replay isolation."""
    _, data = hull_study.candidate([0, 0, 0])
    batch = steering.schedule(data)
    c = batch["config"]
    for i in range(0, len(batch["jobs"]), 3):
        reference, damped, adaptive = batch["jobs"][i : i + 3]
        assert damped == reference | dict(low_power_control="damped")
        assert adaptive == reference | dict(low_power_control="adaptive")
    jobs = [j for j in batch["jobs"] if j["scenario"]["name"] == "rough"][:3]
    binary = loop.build()

    def execute(*cases):
        return loop.execute(binary, batch | dict(jobs=cases))

    rows = execute(*jobs, jobs[0])
    assert rows[0]["metrics"] == rows[-1]["metrics"]
    for row in rows:
        m = row["metrics"]
        steering.check(m, c, row["job"]["h1_steering"])
        d = m["dynamic_power"]
        assert d["wing"]["peak_load_nm"] > 0
        assert d["rudder"]["moving_wh"] > 0
        assert (d["activity"]["damped"] > 0) == ("low_power_control" in row["job"])
    job = jobs[0]
    profile = job["h1_steering"]
    for bad in [
        dict(policy="line"),
        dict(sensor=None),
        dict(h1_steering=None),
        dict(h1_steering=profile | dict(allocationW=c["load"])),
        dict(h1_steering=profile | dict(pressureScale=0)),
    ]:
        with pytest.raises(subprocess.CalledProcessError):
            execute(job | bad)


@pytest.mark.integration
def test_coupled_axes_and_swell():
    """Exercise the actual H1 solver fixture, both drives and wave sensitivity."""
    path = Path(coupled.__file__).with_name("h1-polars.json")
    assert (
        digest(path)
        == "c369191f76b16fee4334f0cf4bbad10966bb1f6d57e230c6fc02a38ab7e8c040"
    )
    grid = json.loads(path.read_text())
    _, data = hull_study.candidate([0, 0, 0])
    batch = steering.schedule(data)
    groups, _ = coupled.configurations(batch, grid)
    c = batch["config"]
    with pytest.raises(ValueError):
        coupled.installation(c | dict(aspect=c["aspect"] * 0.9), grid)
    exe = loop.build()

    def simulate(*jobs):
        return loop.execute(exe, batch | dict(jobs=jobs))

    def short(tag):
        j = groups[tag][0]
        return j | dict(scenario=j["scenario"] | dict(seconds=6))

    base = short("coupled")
    wet = short("swell")
    assert wet["scenario"]["jonswap"]["swell"]
    assert base["scenario"]["jonswap"]["swell"] is None
    rows = simulate(base, wet, short("servo_swell"), base)
    assert rows[0]["metrics"] == rows[-1]["metrics"]
    assert len({r["metrics"]["used_wh"] for r in rows[:3]}) == 3
    for row in rows:
        m = row["metrics"]
        steering.check(m, c, row["job"]["h1_steering"])
        assert m["section"]["ticks"] > 0
        for axis in ("helm_drive", "worm"):
            assert m[axis]["travelRad"] > 0
            assert not m[axis]["tripped"]
    # Identical initial rigid motion in calm water. Splitting fully immersed
    # surfaces must preserve both integrated forces and their moments.
    calm = base | dict(trace=True, scenario=base["scenario"] | dict(seconds=1))
    single = dict(calm)
    del single["span_strips"]
    a, b = simulate(calm, single)
    for surface in ("keel", "rudder"):
        for key in ("force", "moment"):
            left, right = (
                r["trace"]["frames"][0]["forces_flu"][surface][key] for r in (a, b)
            )
            assert left == pytest.approx(right, abs=1e-10)
    for overrides in (
        dict(span_strips=1),
        dict(helm_drive=None),
        dict(worm=None),
        dict(rig=base["rig"] | dict(mast=c["mast"] + 0.01)),
        dict(
            section=base["section"]
            | dict(
                installation=base["section"]["installation"] | dict(mass=c["mass"] + 1)
            )
        ),
    ):
        with pytest.raises(subprocess.CalledProcessError):
            simulate(base | overrides)


@pytest.mark.integration
def test_survey():
    """Compare identical disturbances, scoring isolation and model input rejection."""
    assert (
        digest(survey.FLOW)
        == "97844d3674285a2f91e97163130913423994f91c9361354886af4b56385c8d2f"
    )
    _, data = hull_study.candidate([0, 0, 0])
    batch, blocks = survey.jobs(data, True)
    jobs = blocks["coupled-pass"]
    assert len(jobs) == 56
    arms = dict(jobs[:7])
    a = arms["adaptive"]
    assert arms["heel"] == a | dict(
        survey=arms["survey"]["survey"] | dict(mission=False)
    )
    assert a == arms["original"] | dict(section=a["section"])
    exe = loop.build()

    def run(*cases):
        return [r["metrics"] for r in loop.execute(exe, batch | dict(jobs=cases))]

    plain = dict(a)
    del plain["settle_ms"]
    unscored, scored, pilot, repeat = run(plain, a, arms["survey"], a)
    assert scored == repeat
    assert unscored == {k: v for k, v in scored.items() if k != "survey"}
    for m in (scored, pilot):
        assert m["survey"]["settled"] <= m["eligible"]
        assert set(m["survey"]["cells"]) <= set(m["eligible_cells"])
        assert 0 <= m["survey"]["mean_weight"] <= 1
    # The upwind controller cannot bypass the supervisor. Matched straight
    # passages must retain the previously measured steering and energy.
    settings = passage.settings()
    admitted, log = passage.release(
        passage.pilots(jobs[:7], settings), batch["config"], settings
    )
    assert len(admitted) == 8 and all(d["permitted"] for d in log)
    new = dict(admitted)["passage"]
    assert run(new)[0] == run(arms["selective"])[0]
    no_plan = new.copy()
    plan = no_plan.pop("leg")
    beat = [
        j
        for label, j in jobs
        if label == "selective" and j["scenario"]["name"] == "beat"
    ]
    trials, _ = passage.release(
        passage.pilots([("selective", beat[0])], settings), batch["config"], settings
    )
    old, changed = run(*(job for _, job in trials))
    assert changed["terminal"] == "finish"
    assert changed["survey"]["settled"] > old["survey"]["settled"]
    assert changed["reserve_margin_wh"] > plan["return_wh"]
    (measured,) = run(trials[-1][1] | dict(bench_trace=True))
    samples = measured.pop("bench")
    assert measured == changed
    assert [s["ms"] for s in samples] == list(
        range(0, changed["time_ms"] + 1, batch["config"]["controlMs"])
    )
    assert max(abs(s["shaft_nm"]) for s in samples) == pytest.approx(
        changed["helm"]["peak_mast_nm"]
    )
    assert sum(s["in_range"] for s in samples) == changed["section"]["supported"]
    stress = prebuild.perturb(new, 0.8, 0.15, True)
    assert stress["leg"] == new["leg"]
    assert stress["scenario"]["current"][0] == new["scenario"]["current"][0] - 0.15
    assert stress["survey"]["suppressAssist"] and not new["survey"].get(
        "suppressAssist"
    )
    assert stress["lift"] == 0.8 * new["lift"]
    denied, log = passage.release(
        [("passage", no_plan | dict(scenario=a["scenario"] | dict(fault="Reserve")))],
        batch["config"],
        settings,
    )
    assert not denied and not log[0]["permitted"]
    for bad in (
        no_plan,
        new | dict(leg=plan | dict(permitted=False)),
        new | dict(leg=plan | dict(valid_ms=plan["valid_ms"] - 1)),
        new
        | dict(
            leg=plan | dict(start_wh=batch["config"]["reserve"] + plan["return_wh"])
        ),
        a | dict(section=a["section"] | dict(forward=[])),
        arms["survey"] | dict(settle_ms=200),
        a
        | dict(
            section=a["section"] | dict(flow=a["section"]["flow"] | dict(beta_deg=0))
        ),
    ):
        with pytest.raises(subprocess.CalledProcessError):
            run(bad)


def test_prebuild_denominators_and_provenance(tmp_path):
    """Do not reward failed passages or merge changed traces with a verified run."""
    job = dict(seed=1, leg=dict(segment_wh=1.0, return_wh=0.0))
    m = dict(
        used_wh=0.2,
        reserve_margin_wh=1.0,
        terminal="finish",
        fault="None",
        position=[52, 0, 0],
        time_ms=120000,
        survey=dict(cells=[]),
        eligible=0,
        tacks=2,
        tack_assists=1,
        total_cells=6,
        helm=dict(peak_mast_nm=0.6),
        section=dict(supported=10, ticks=100),
    )

    def score(**changes):
        return prebuild.evaluate(m | changes, job, "home", "nominal", 0.5)

    slow = score()
    assert slow["finished"] and slow["missed_floor"]
    failed = score(terminal="timeout")
    assert prebuild.summarize([failed])["wh_per_finish"] is None
    assert prebuild.summarize([failed, slow])["wh_per_finish"] == pytest.approx(0.4)
    with pytest.raises(ValueError):
        score(eligible=1)
    with pytest.raises(ValueError):
        score(used_wh=1.1)
    (tmp_path / "provenance.json").write_text(json.dumps(dict(artifacts={})))
    (tmp_path / "home-nominal-1-bench.json").write_text("[]")
    with pytest.raises(ValueError, match="Unexpected trace"):
        bench_cases.read_run(tmp_path)


@pytest.mark.integration
def test_protected_return():
    """Re-evaluate SC-006 with every new snapshot including degraded return costs."""
    model = passage.science_model()
    snapshot = dict(
        ready=[True] * 5,
        now=500,
        captured=500,
        expires=1500,
        duration=1000,
        start=11.0,
        segment=3.0,
        home=5.0,
        reserve=2.0,
    )
    assert passage.authorize(model, **snapshot)
    for changes in (
        dict(start=10.0),
        dict(home=6.0),
        dict(home=None),
        dict(home=-1.0),
        dict(segment=float("nan")),
        dict(start=float("inf")),
        dict(now=501),
        dict(captured=501),
        dict(expires=None),
        dict(ready=[True] * 4),
        dict(ready=[True, False, True, True, True]),
    ):
        assert not passage.authorize(model, **(snapshot | changes))
    assert passage.authorize(model, **snapshot)
    # Even an admitted outbound leg cannot authorize a later leg with
    # a higher energy estimate using the original pack state.
    t = passage.settings()
    cfg = dict(initial=100.0, reserve=10.0)
    job = dict(seed=50, scenario=dict(name="sim", fault="None", seconds=360))
    leg, log = passage.release(
        [("test", job | dict(arrival=(17.0, 3000)))], cfg, t, returning=True
    )
    assert not leg and log[0]["inputs"]["start"] == 17.0
    leg, log = passage.release(
        [("test", job | dict(arrival=(19.0, 3000)))], cfg, t, returning=True
    )
    assert leg[0][1]["leg"]["start_wh"] == 19.0 and log[0]["inputs"]["home"] == 0.0
    # Resetting motion on the reciprocal leg must never reset the battery.
    outward = job | dict(
        scenario=job["scenario"]
        | dict(
            name="beat",
            wind=[-5.5, 0.0, 0.0],
            current=[-0.1, 0.0, 0.0],
            direction=0.8,
            jonswap=dict(swell=dict(direction=-0.5)),
        )
    )
    index, _ = passage.release([("test", outward)], cfg, t)
    result = dict(metrics=dict(terminal="finish", used_wh=0.4, time_ms=240000))
    back = list(passage.reciprocal(index, [result], t))
    released, log = passage.release(back, cfg, t, returning=True)
    assert log[0]["inputs"]["now"] == 240000
    home = released[0][1]
    assert home["leg"]["start_wh"] == pytest.approx(99.6)
    assert home["scenario"]["wind"][0] == 5.5 and home["scenario"]["current"][0] == 0.1
    assert home["scenario"]["jonswap"]["swell"]["direction"] == pytest.approx(
        2.64159265359
    )
    result["metrics"]["terminal"] = "await_team"
    assert not list(passage.reciprocal(index, [result], t))
    # The same fully charged boat must stay put without a fresh, matching
    # prediction for each of the outbound and home release decisions.
    outward["scenario"]["end"] = 55.0
    outward["survey"] = dict(approach=True)
    course = passage.home_course(outward["scenario"], t)
    good = dict(
        course=course,
        captured=0,
        expires=360000,
        speeds=[0.25] * int(t["forecastCount"]),
    )

    def dispatch(forecast):
        return passage.release(
            [("approach", outward)], cfg, t, forecasts={("beat", 50): forecast}
        )[0]

    assert dispatch(good)
    for change in (
        dict(captured=1),
        dict(expires=359999),
        dict(course=course | dict(current=[-1.0, 0.0, 0.0])),
        dict(speeds=[]),
        *(
            dict(speeds=[x, *good["speeds"][1:]])
            for x in (None, 0.0, -0.1, 0.16, float("nan"))
        ),
    ):
        assert not dispatch(good | change)
    assert not dispatch(None)
    result["metrics"]["terminal"] = "finish"
    pair = list(passage.reciprocal(dispatch(good), [result], t))
    assert pair[0][1]["survey"]["home"]
    assert not passage.release(
        pair, cfg, t, returning=True, forecasts={("beat", 2050): good}
    )[0]
    fresh = good | dict(captured=240000, expires=600000)
    assert passage.release(
        pair, cfg, t, returning=True, forecasts={("beat", 2050): fresh}
    )[0]
