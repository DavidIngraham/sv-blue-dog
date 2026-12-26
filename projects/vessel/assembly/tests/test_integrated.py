"""Exercise installed SC-01 equipment and separation of truth from observations."""

from copy import deepcopy
import subprocess

import pytest

from projects.vessel.assembly.analysis import integrated as sim
from projects.vessel.assembly.analysis import matched


@pytest.mark.integration
def test_matched_breakaway():
    """Check a loaded tack against controls, a friction probe and a forced jam."""
    q = sim.candidate()
    m = sim.science.science_model()
    base = sim.scene(q, "upwind", 6521)
    original = deepcopy(base)
    names = (*matched.PILOTS, "equal-friction", "budget-low", "slow", "fine")
    jobs = [
        matched.arm(
            base,
            n,
            m.eval(sim.SERVO + "lowWingSpeed"),
            m.eval(sim.SERVO + "lowerEfficiency"),
        )
        for n in names
    ]
    assert base == original == jobs[3]
    assert all(j["scenario"] == original["scenario"] for j in jobs)
    assert all(j["worm"]["stallMs"] == base["worm"]["stallMs"] for j in jobs)
    assert all(j["integrated"] == base["integrated"] for j in jobs)
    assert jobs[-1]["step_ms"] * 2 == base["step_ms"]
    jam = sim.scene(q, "jam", 6521)
    result = sim.loop.execute(
        sim.loop.build(), q[1] | dict(jobs=jobs + [jam], workers=4)
    )
    rows = [matched.score(x) for x in result]
    first = rows[3]
    trip = first["trip"]
    assert first["wing"]["reason"] == "stall"
    assert trip["noProgressMs"] == pytest.approx(base["worm"]["stallMs"])
    assert trip["currentLimited"] and not trip["voltageLimited"]
    assert abs(trip["iqA"]) == pytest.approx(base["integrated"]["commandA"])
    assert trip["opposingNm"] > trip["breakawayNm"] > 0
    assert rows[-1]["trip"] and rows[-1]["wing"]["firstDemandMs"] is not None
    assert result[5]["metrics"]["worm"]["efficiency"] == pytest.approx(
        m.eval(sim.SERVO + "lowerEfficiency")
    )
    assert rows[5]["terminal"] == "finish"
    assert matched.aggregate([first, rows[5]])["outcomes"] == {"Servo": 1, "finish": 1}
    with pytest.raises(ValueError):
        matched.arm(base, "invalid", 0, 0)


@pytest.mark.integration
def test_installed_encounters():
    """Check replay isolation, freshness, restart interlocks and lab custody."""
    exe = sim.loop.build()
    q = sim.candidate()
    names = ("two", "silent", "brownout", "lockout", "unreported", "stuck-dry")
    jobs = [sim.scene(q, n, 6521) for n in names]

    def run(group, workers):
        rows = sim.loop.execute(exe, q[1] | dict(jobs=group, workers=workers))
        for row in rows:
            sim.verify_energy(row["metrics"])
        return [row["metrics"] for row in rows]

    metrics = run(jobs, 3)
    assert run(jobs[::-1], 1) == metrics[::-1]
    two, stale, reset, lock, hidden, wet = [m["integrated"] for m in metrics]
    assert two["reports"] > 0 and hidden["reports"] == 0
    assert stale["inhibit"] == "Silence" and stale["reason_ms"] == 13000
    assert reset["host"] and reset["boot"] == 2 and reset["motion_latched"]
    assert not reset["enabled"]
    assert lock["failed_starts"] == 3 and metrics[3]["terminal"] == "supply_lockout"
    assert wet["valid"] and metrics[-1]["ingress"]["water_kg"] > 0
    t = sim.passage.settings()
    released, decisions = sim.passage.release(
        [
            ("selective", sim.scene(q, n, 6521))
            for n in ("low-pack", "no-watch", "stuck-dry")
        ],
        q[1]["config"],
        t,
    )
    assert [d["permitted"] for d in decisions] == [False, False, True]
    home = sim.return_job(released[0][1], {"metrics": metrics[-1]}, t)
    assert home["ingress"]["initial_m3"] == metrics[-1]["ingress"]["main_m3"] > 0
    m = sim.science.science_model()
    record = next(r for r in wet["journal"] if r["valid"])
    flags = dict(commissioned=True, reference=True, accepted=True)
    assert not sim.lab_decision(m, record)
    assert sim.lab_decision(m, record, **flags)
    assert not sim.lab_decision(m, record, first=False, **flags)
    invalid = deepcopy(jobs[0])
    invalid["integrated"]["fingerprint"] = "0" * 64
    with pytest.raises(subprocess.CalledProcessError):
        run([invalid], 1)
    with pytest.raises(ValueError, match="Wrong pump fit"):
        sim.scene(q, "pump", 6521)


@pytest.mark.integration
def test_fitted_pump():
    """An energized, obstructed outlet draws power without discharging water."""
    q = sim.candidate(True)
    jobs = [sim.scene(q, n, 6521) for n in ("pump", "blocked")]
    rows = sim.loop.execute(sim.loop.build(), q[1] | dict(jobs=jobs))
    good, bad = [row["metrics"] for row in rows]
    for m in (good, bad):
        sim.verify_energy(m)
        assert m["integrated"]["pump_wh"] > 0
    assert good["integrated"]["pumped_l"] > bad["integrated"]["pumped_l"] == 0
    assert 0 < good["ingress"]["water_kg"] < bad["ingress"]["water_kg"]
