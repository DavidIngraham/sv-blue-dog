"""Chronology, accounting and installed-kit regressions. No physical evidence."""

from copy import deepcopy
from dataclasses import replace
import gzip
import json

import numpy as np
import pytest

from projects.vessel.assembly.analysis import (
    endurance as study,
    service_record as records,
    sea_trials as kit,
)
from studies.steering import service_draws, service_limits, voyages
from tools.boat_analysis.science import science_model


@pytest.fixture(scope="module")
def model():
    """One loaded mission across independent evidence histories."""
    return science_model()


@pytest.fixture(scope="module")
def cfg(model):
    """Installation and energy targets from the pinned model."""
    return study.inputs(model)


def test_return_clock_and_truth_are_independent():
    """Challenge the scorer itself with a sealed solver's phase transitions."""
    marker = voyages.DIR / "one-gap.json.gz"
    base = json.loads(gzip.decompress(marker.read_bytes()))["result"]
    plan = voyages.protocol()
    assert voyages.score(base, plan)["passed"]
    for d, ok in [(3.0, True), (3.00001, False), (4.0, False), (None, False)]:
        for index in ("estimate", "truth"):
            r = deepcopy(base)
            if index == "estimate":
                r["points"][-1]["estimate"] = None if d is None else [d, 0]
            elif d is not None:
                r["metrics"]["position"] = [d, 0]
            else:
                continue
            assert voyages.score(r, plan)["passed"] is ok
    r = deepcopy(base)
    target = plan["dwellS"] * 1000
    r["screen"]["truth_dwell_ms"] = target
    assert voyages.score(r, plan)["passed"]
    r["screen"]["truth_dwell_ms"] = target - 1
    assert voyages.score(r, plan)["result"] == "physical dwell"
    r = deepcopy(base)
    r["phases"][2][0] = r["phases"][1][0] + target - 1
    assert voyages.score(r, plan)["result"] == "dwell"
    r = deepcopy(base)
    r["phases"].insert(2, [r["phases"][1][0] + 100, "interrupted"])
    assert voyages.score(r, plan)["result"] == "dwell"
    r = deepcopy(base)
    r["phases"][-1][0] = r["phases"][-2][0]
    assert voyages.score(r, plan)["result"] == "dwell"
    r = deepcopy(base)
    r["metrics"]["request_ms"] = r["phases"][-1][0] - 1
    assert voyages.score(r, plan)["result"] == "retrieval"
    r = deepcopy(base)
    r["screen"]["min_margin_wh"] = 0
    assert voyages.score(r, plan)["result"] == "reserve"


def test_alarm_response_excludes_unsupported_flood_motion():
    """Do not count extrapolated ground hits or award a pickup after deck wetting."""
    data = json.loads((voyages.DIR / "pickup.json").read_bytes())
    assert {q["profile"] for q in data["cases"]} == {"science", "platform"}
    for q in data["cases"]:
        assert q["physicalTimeToContactMs"] is None and q["recoveryFeasible"] is None
        assert q["outcome"] == "censored at first sampled deck immersion"
        alarm = q["localAlarm"]
        assert (
            alarm["confirmed_ms"]
            == alarm["requested_ms"]
            == alarm["gap_ms"]
            == alarm["delivered_ms"]
        )
        assert alarm["confirmed_ms"] - alarm["since_ms"] == q["bays"]["confirmation_ms"]
        assert q["contactsMs"][0]["ms"] >= q["bays"]["onset_ms"]
        assert q["sinceRequestMs"] == q["censorMs"] - alarm["requested_ms"] > 0


def test_profile_kit_and_screened_floor(cfg):
    """Only the blank can remove the probe and lab demand, never reserve or watch."""
    jobs = json.loads(gzip.decompress(voyages.INPUTS.read_bytes()))["jobs"]
    assert len(jobs) == 6
    for source in jobs.values():
        fitted = kit.screen_job(source)
        draft = fitted["reach"]["policy"]["draft"]
        assert draft > source["reach"]["policy"]["draft"] + 0.015
        assert (
            fitted["reach"]["policy"]["watts"] >= cfg.geo.sailingW + cfg.duty.payloadW
        )
        blank = kit.blank_job(source)
        # An explicit larger caller budget must survive a profile change.
        assert (
            kit.blank_job(fitted)["reach"]["policy"]["watts"]
            == fitted["reach"]["policy"]["watts"]
        )
        assert blank["integrated"]["payloadW"] == blank["integrated"]["probeArea"] == 0
        assert blank["integrated"]["lab"] == "SEALED-BLANK"
        assert blank["integrated"]["pump"] == source["integrated"]["pump"]
        assert blank["ingress"] == fitted["ingress"] and blank["worm"] == fitted["worm"]
        assert blank["reach"]["policy"]["draft"] == kit.draft_floor(
            "SC-01-PV2-960-BLANK"
        )
        assert kit.service_profile(blank) == dict(
            v=1, profile="platform", qualified=False, due_utc=None
        )
        assert kit.service_profile(fitted)["profile"] == "science"
        with pytest.raises(ValueError):
            kit.blank_job(blank)
        with pytest.raises(ValueError):
            kit.service_profile(blank | {"integrated": fitted["integrated"]})


def test_no_credit_before_generation_or_at_reserve():
    """A bright hour cannot fund departure at its beginning. Count spill once."""
    demand = np.ones(48)
    pv = np.zeros(48)
    pv[0] = 100
    for peak, bad in [(1, 0), (3, 3)]:
        margin, first = study.first_limit(pv, demand, peak, 1)
        assert first.tolist() == [bad, peak - 1] and np.all(margin <= 0)
    pv[:] = 1
    _, first = study.first_limit(pv, demand, 2, 1)
    assert first.tolist() == [-1, -1]
    _, first = study.first_limit(pv, demand, 2, 1, start_loss=1)
    assert first.tolist() == [1, 1]
    for invalid in [np.zeros(25), np.full(48, np.nan), np.full(48, -1)]:
        with pytest.raises(ValueError):
            study.first_limit(invalid, demand, 2, 1)


def test_laboratory_profiles_and_fixed_current_control(cfg):
    """A paired watch pays for maneuver power even when the probe is absent."""
    p, s, c = [study.duty(cfg, k) for k in study.PROFILES]
    assert s["dailyWh"] - p["dailyWh"] == pytest.approx(cfg.duty.payloadW / 3)
    assert c["dailyWh"] - p["dailyWh"] == pytest.approx(24 * cfg.duty.payloadW)
    assert p["route"] == s["route"] == c["route"]
    assert s["route"]["slackForAllManeuversS"] < 0
    assert study.route(cfg, "scheduled", True)["totalS"] < cfg.geo.durationS
    assert cfg.screen.departureDistanceM > s["route"]["idealRadiusM"]
    assert cfg.budget.deployableWh > c["protectedWaitWh"] > s["protectedWaitWh"] > 0


def history(model, cfg):
    """Supply the declared 56-window fixture."""
    m = service_limits.manifest(cfg, 14)
    reports = [service_limits.disposition(i) for i in range(len(m.deadlines))]

    def read(records_in=reports, events=(), manifest=m, observed=m.horizon_s):
        return records.assess(
            model, manifest, observed, records_in, events, complete_log=True
        )

    return m, reports, read


def test_duplicates_corrections_and_partial_followup(model, cfg):
    """Keep missed slots and censor partial observation histories."""
    m, rows, read = history(model, cfg)
    updates = [replace(rows[i], revision=1, withdrawn=True) for i in [1, 8]]
    r = read(updates + rows + rows[::-1])
    assert r["censored"] and r["interval_pass"] and r["accepted"] == 54
    assert r["longest_miss"] == 1 and r["longest_spacing_s"] == 12 * 3600
    updates.append(replace(rows[2], revision=1, matched_reference=False))
    r = read(rows + updates)
    assert r["accepted"] == 53 and r["causes"] == ["coverage"]
    assert r["elapsed_s"] == m.deadlines[2]
    with pytest.raises(ValueError, match="Conflicting"):
        read(rows + [replace(rows[1], instrument_valid=False)])
    with pytest.raises(ValueError, match="move"):
        read(rows + [replace(rows[1], revision=2, slot=2)])
    short = read(rows[:10], observed=m.deadlines[9])
    assert short["unobserved"] == 46 and short["scheduled"] == 56
    assert (
        short["censored"] and not short["interval_pass"] and not short["longest_miss"]
    )
    assert not read(manifest=replace(m, profile="platform"))["accepted"]
    assert not read(manifest=replace(m, commissioned=False))["accepted"]


def test_intervention_exposure_and_tied_causes(model, cfg):
    """Retain coexisting causes and normalize visits by exposure."""
    m, rows, read = history(model, cfg)
    h = 86400
    Event = records.Event
    incidents = [
        Event("a", h, "need", "calibration"),
        Event("b", h, "recovery", "energy"),
        Event("c", h + 1800, "rescue", "pickup", onsite_s=300),
        Event("d", h, "downtime", "no windows", duration_s=2 * h),
        Event("e", 2 * h, "ashore", "in workshop", duration_s=h),
        Event("f", 3 * h, "relaunch", "sail", onsite_s=900),
        Event("g", 2 * h, "routine", "inspect", onsite_s=3301, remote_s=300),
    ]
    r = read(rows, incidents + incidents)
    assert r["causes"] == ["calibration", "energy"] and r["elapsed_s"] == h
    assert r["unscheduled"] == 1 and r["downtime_s"] == 2 * h and r["longest_miss"] == 8
    assert r["exposure_s"] == 13 * h and not r["interval_pass"]
    c = records.cohort(model, [m.deployment], [r])
    assert not c["meets_effort"] and not c["meets_rate"]
    c = records.cohort(model, [m.deployment, "missing"], [read()])
    assert c["missing"] == ["missing"] and c["meets_rate"] is None
    with pytest.raises(ValueError, match="overlapping"):
        records.cohort(model, [m.deployment, "reboot"], [r, r | dict(id="reboot")])


def test_paired_service_challenges_keep_all_slots(cfg):
    """Keep the full planned calendar in both members of a matched draw."""
    m = service_draws
    n = 5
    a = m.make_draws(n, m.SEED, 3, 90 * m.DAY)
    b = m.make_draws(n, m.SEED, 3, 90 * m.DAY)
    assert all(np.array_equal(a[k], b[k]) for k in a)
    q = {
        k: np.full(n, m.LIMIT)
        for k in ("energy", "cleaning", "exhausted", "calibration", "outage", "repair")
    }
    q["energy"][1] = q["cleaning"][1] = 7 * m.DAY
    q["outage"][2] = 60
    q["repair"][3] = m.DAY
    q["energy"][4] = 14 * m.DAY
    r, valid, elapsed = m.assess(cfg, q, 14, True)
    assert valid.tolist() == [True, False, False, False, True]
    assert r["firstCause"] == dict(
        censored=2, coverage=1, repair=1, **{"energy+cleaning": 1}
    )
    assert elapsed[2] == 6 * 3600 + 300 and r["scheduled"] == 280
    assert r["potentiallyAvailable"] == 56 + 28 + 52 + 4 + 56
    assert r["unexpectedDemands"] == 1
    for key in ("cleaning", "exhausted", "calibration", "outage"):
        q[key][:] = m.LIMIT
    hull, ok, _ = m.assess(cfg, q, 14, False)
    assert ok[2] and hull["scheduled"] is None and hull["firstScience"] is None
    assert m.hazard_budget(1, 0.9, 14) == pytest.approx(0.22577253)
    assert m.hazard_budget(0.9, 0.9, 14) == 0
    assert m.hazard_budget(0.8, 0.9, 14) is None
    with pytest.raises(ValueError):
        m.hazard_budget(1, 0.9, 0)


def test_matched_cost_requires_quality_and_valid_yield(model, cfg):
    """Compare complete like-for-like costs only with an eligible denominator."""
    m, rows, read = history(model, cfg)
    paid = dict.fromkeys(records.COST_KEYS, 100)
    a = (m, read(), "USD", paid)
    b = (m, read(rows[:-1]), "USD", paid | dict(failed=200))
    c = records.compare_cost(model, a, b)
    assert c["boat_minor"] == pytest.approx(700 / 56) and c[
        "conventional_minor"
    ] == pytest.approx(800 / 55)
    for other in [
        (m, read([]), "USD", paid),
        (m, read(), "USD", {}),
        (m, read(), "CAD", paid),
        (replace(m, quality="different"), read(), "USD", paid),
    ]:
        assert records.compare_cost(model, a, other) is None
