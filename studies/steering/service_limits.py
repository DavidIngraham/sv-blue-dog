"""Challenge the mission journal with sensitivity limits. No actual observation is created."""

from __future__ import annotations

from dataclasses import replace
from collections import Counter
import gzip
import csv
import json
from pathlib import Path
from hashlib import sha256

from sysml_python import execution_session

from projects.vessel.assembly.analysis import endurance as e
from projects.vessel.assembly.analysis.service_record import Manifest, Report, Event, assess
from tools.boat_analysis.science import science_model

HERE = Path(__file__).parent


def manifest(cfg, days):
    """Use one synthetic positive installation ID and a synthetic reference basis."""
    windows = days * cfg.duty.windowsPerDay
    deadlines = tuple(
        int(i * cfg.screen.dutyGapHours * 3600 + cfg.duty.secondsPerWindow)
        for i in range(windows)
    )
    return Manifest(
        "fixture",
        "simulator",
        "SC-01-PV2-960",
        "control",
        "reference test",
        "synthetic",
        "idealized",
        1,
        1800000000,
        days * 86400,
        deadlines,
        True,
    )


def disposition(index):
    """Positive predicate fixture. True values require independent evidence in service."""
    return Report(
        str(index), index, 0, 1, True, True, True, True, True, True, True, True, True
    )


def scenarios(cfg, m):
    """Separate conditional limits from hypothetical restoration and planned service."""
    g = cfg.screen
    end = m.horizon_s
    times = dict(
        fouling=g.cleanDays * 86400,
        calibration=g.verificationDays * 86400,
        consumables=int(g.consumableWindows * g.dutyGapHours * 3600),
    )
    control = [disposition(i) for i in range(len(m.deadlines))]
    yield "ideal", end, control, []
    for name, t in times.items():
        active = t < end
        actions = (
            [Event("need", t, "need", name), Event("limit", t, "science", name)]
            if active
            else []
        )
        blocked = [
            replace(r, instrument_valid=not active or m.deadlines[r.slot] <= t)
            for r in control
        ]
        yield name, end, blocked, actions
    gap_start = end // 3
    duration = int(g.forcedOutageHours * 3600)
    events = [
        Event("trip", gap_start, "failed", "unserved trip"),
        Event("surveil", gap_start, "remote", "support", remote_s=120),
        Event("lost", gap_start, "downtime", "unable to collect", duration_s=duration),
        Event(
            "relaunch", gap_start + duration, "relaunch", "recommissioned", onsite_s=300
        ),
    ]
    yield "dayUnserved", end, control, events
    # A radio outage can be recovered from the queue if capture, order and
    # independent evidence survive. It is not the same as no measurement.
    yield (
        "laterReconciled",
        end,
        control,
        [Event("link", gap_start, "remote", "delivery interrupted", remote_s=120)],
    )
    yield (
        "shortFollowup",
        gap_start,
        [r for r in control if m.deadlines[r.slot] <= gap_start],
        [],
    )
    # Required service can precede a rescue. Explicit exposure and relaunch
    # downtime charge the missed days without creating a new campaign.
    delay = int(g.assistedPickupHours * 3600)
    yield (
        "recovery",
        end,
        control,
        [
            Event("risk", gap_start, "recovery", "recovery"),
            Event("call", gap_start, "need", "equipment"),
            Event("dispatch", gap_start, "remote", "pickup", remote_s=900),
            Event("pickup", gap_start + delay, "rescue", "retrieval", onsite_s=3600),
            Event(
                "stop",
                gap_start,
                "downtime",
                "inhibit to relaunch",
                duration_s=duration,
            ),
            Event(
                "shore",
                gap_start + delay,
                "ashore",
                "repair",
                duration_s=duration - delay,
            ),
            Event("relaunch", gap_start + duration, "relaunch", "ready", onsite_s=900),
        ],
    )


def competing(cfg, energy):
    """Bound simultaneous failure times against each overlapping historical energy start.

    Each case is an unserviced synthetic trajectory. Treat a denied departure
    hour as stopping immediately, and cap exposure at the first independently
    varied visit deadline. This projection cannot assess laboratory fitness.
    """
    raw = gzip.decompress((e.WORK / "power-starts.csv.gz").read_bytes())
    if sha256(raw).hexdigest() != energy["pairedRowsSha256"]:
        raise ValueError("Wrong energy runs")
    g = cfg.screen
    deadlines = {
        "fouling": g.cleanDays * 24,
        "calibration": g.verificationDays * 24,
        "consumables": g.consumableWindows * g.dutyGapHours,
    }
    groups = {}
    for row in csv.DictReader(raw.decode().splitlines()):
        if (
            row["case"] not in {"rated", "fixed", "stacked"}
            or row["profile"] != "scheduled"
        ):
            continue
        horizon = 24 * int(row["days"])
        limits = {key: t for key, t in deadlines.items() if t < horizon}
        if row["firstDeniedHour"]:
            limits["energy"] = int(row["firstDeniedHour"])
        t = min(limits.values(), default=horizon)
        cause = (
            "+".join(sorted(key for key, value in limits.items() if value == t))
            or "censored"
        )
        agg = groups.setdefault(
            row["case"] + "-" + row["days"], dict(earliestH=t, n=0, causes=Counter())
        )
        agg["earliestH"] = min(t, agg["earliestH"])
        agg["n"] += 1
        agg["causes"][cause] += 1
    return groups


@execution_session()
def run():
    """Write an explicitly unqualified matched synthetic service challenge."""
    model = science_model()
    cfg = e.inputs(model)
    power = HERE / "service-energy.json"
    energy = json.loads(power.read_bytes())
    if any(energy["sources"].get(name) != value for name, value in e.sources().items()):
        raise ValueError("Refresh service study first")
    result = {
        "runtime": energy["runtime"],
        "energy": e.source(power),
        "driver": e.source(Path(__file__)),
        "ledger": e.source(e.HERE / "service_record.py"),
        "qualification": False,
        "actualAccepted": 0,
        "actualCostPerAccepted": None,
        "actualInterventionRate": None,
        "actualLabor": None,
        "synthetic": {},
        "simultaneous": competing(cfg, energy),
    }
    for d in cfg.days:
        m = manifest(cfg, d)
        out = {}
        for name, end, reports, events in scenarios(cfg, m):
            ledger = assess(model, m, end, reports, events, complete_log=True)
            keys = [
                "elapsed_s",
                "censored",
                "causes",
                "first_s",
                "interval_pass",
                "scheduled",
                "accepted",
                "unobserved",
                "longest_miss",
                "longest_spacing_s",
                "unscheduled",
                "onsite_s",
                "remote_s",
                "downtime_s",
                "exposure_s",
            ]
            out[name] = {key: ledger[key] for key in keys}
        result["synthetic"][str(d)] = out
    (HERE / "service-limits.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    for name, case in result["simultaneous"].items():
        print(name, case)


if __name__ == "__main__":
    run()
