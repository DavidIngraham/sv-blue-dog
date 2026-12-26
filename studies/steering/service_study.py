"""Write the service-free duration sizing study and every paired midnight start.

Run as python -m studies.steering.service_study from the repository root.
No service journal, weather realization, hardware performance or lab validity is
inferred from the energy ledger. All outcomes are counterfactual model screens.
"""

from __future__ import annotations

import csv
import gzip
from io import StringIO
import json
import math
from pathlib import Path

import numpy as np
from sysml_python import execution_session

from tools.boat_analysis.model.runtime import REVISION
from tools.boat_analysis.science import science_model
from projects.vessel.assembly.analysis import endurance as e, solar

HERE = Path(__file__).parent


def summarize(cfg, series, d, name, profile, records):
    """Record pre-credit gate violations at the hour being tested, before any recovery."""
    margin, first = e.first_limit(**series, days=d)
    dates = cfg.dates[: len(margin)]
    covered = margin > 0
    for date, value, bad in zip(dates, margin, first, strict=True):
        records.writerow(
            (
                name,
                profile,
                d,
                str(date),
                round(float(value), 6),
                int(bad) if bad >= 0 else "",
            )
        )
    groups = {}
    for tag, mask in e.masks(dates).items():
        above = covered[mask]
        exposures = first[mask]
        breaches = exposures[exposures >= 0]
        groups[tag] = dict(
            n=len(above),
            clear=int(above.sum()),
            firstDeniedHour=int(min(breaches)) if len(breaches) else None,
            worstMarginWh=float(min(margin[mask])),
        )
    groups["disjoint"] = dict(n=len(covered[::d]), clear=int(covered[::d].sum()))
    return groups


def constraints(cfg, d):
    """Invert requirements for a complete evenly spaced four-window duty history."""
    count = d * cfg.duty.windowsPerDay
    need = math.ceil(count * cfg.target.coveragePercent / 100)
    run = min(cfg.target.consecutiveMissLimit, count - need)
    hours = cfg.screen.dutyGapHours
    return dict(
        windows=count,
        minimumAccepted=need,
        maximumSingleRun=run,
        largestSpacingOfAcceptedSlotsH=(run + 1) * hours,
        throughLastSlotInclusiveH=(count - 1) * hours
        + cfg.duty.secondsPerWindow / 3600,
        lifetimeForCompleteExposureH=24 * d,
        consumablesForOneUseEach=count,
    )


def report(cfg, weather, data):
    """Compare common departures. Each case except stacked changes a single input."""
    c, g = cfg.duty, cfg.screen
    fit = e.deck.layout(cfg.cells, True)
    control = solar.run(c, cfg.dates, weather, 1, np.minimum(data["control"], c.limitW))
    cost = np.where(
        weather.direct + weather.diffuse > 0, c.awakeW + c.channelW, c.sleepW
    )
    rated = data["rated"]
    low = g.retainedFraction * rated
    hot = data["hot"]
    cases = dict(
        rated=rated,
        fixed=rated,
        idling=rated,
        hot=hot,
        low=low,
        standby=rated,
        aged=rated,
        outage=rated,
        noPV=rated * 0,
        eight=data["eight"],
        stacked=hot * g.retainedFraction,
    )
    src = e.sources()
    src["studies/steering/service_study.py"] = e.source(Path(__file__))
    output = dict(
        runtime=REVISION,
        sources=src,
        basis=dict(
            target=vars(cfg.target),
            screen=vars(g),
            budget=vars(cfg.budget),
            wing=vars(cfg.wing),
            head=cfg.head,
            solar=vars(c),
            cells=vars(cfg.cells),
            grossArrayW=fit["arrayW"],
            duty={p: e.duty(cfg, p) for p in e.PROFILES},
            fixedDuty={p: e.duty(cfg, p, fixed=True) for p in e.PROFILES},
        ),
        physical=False,
        scienceEligible=False,
        approvedLaunch=False,
        control=control,
        coverage={str(d): constraints(cfg, d) for d in cfg.days},
        matched={},
        extraContinuousW={},
        targetSizing={},
    )
    lines = StringIO(newline="")
    records = csv.writer(lines, lineterminator="\n")
    records.writerow(
        ["case", "profile", "days", "localStart", "minimumWh", "firstDeniedHour"]
    )
    for name, watts in cases.items():
        group = {}
        for profile in e.PROFILES:
            series = e.spans(cfg, watts, cost, profile, name)
            group[profile] = {
                str(d): summarize(cfg, series, d, name, profile, records)
                for d in cfg.days
            }
            if (
                name in ("rated", "fixed", "aged", "stacked", "eight", "idling")
                and profile != "continuous"
            ):
                output["extraContinuousW"][f"{name}-{profile}"] = e.noise_limit(
                    cfg, series, cfg.target.targetDays
                )
            if (
                name in ("rated", "fixed", "idling", "eight", "stacked")
                and profile == "scheduled"
            ):
                output["targetSizing"][name] = e.inverse(
                    cfg, series, watts, cfg.target.targetDays
                )
        output["matched"][name] = group
    output["dailyPVWh"] = {}
    for name, watts in cases.items():
        if name in ("outage", "fixed", "aged", "standby", "idling"):
            continue
        days = (np.minimum(watts, c.limitW) - cost).reshape(-1, 24).sum(axis=1)
        output["dailyPVWh"][name] = {
            s: float(np.mean(days[m])) for s, m in e.masks(cfg.dates).items()
        }
    raw = e.WORK / "power-starts.csv.gz"
    raw.write_bytes(gzip.compress(lines.getvalue().encode("utf-8"), mtime=0))
    output["pairedRowsSha256"] = e.sha256(lines.getvalue().encode()).hexdigest()
    return output


@execution_session()
def run():
    """Resolve campaign parameters, re-evaluate quadrature and write a paired summary."""
    before = e.sources()
    cfg = e.inputs(science_model())
    cfg.dates, w, data = e.production(cfg)
    result = report(cfg, w, data)
    if e.sources() != before:
        raise RuntimeError("A source changed during this run")
    path = HERE / "service-energy.json"
    path.write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(result["basis"]["duty"]["scheduled"])
    print(result["basis"]["fixedDuty"]["scheduled"])
    for name, group in result["matched"].items():
        print(
            name,
            [
                [int(p["all"]["clear"]) for p in rows.values()]
                for rows in group.values()
            ],
        )
    print("14 d", result["extraContinuousW"]["rated-scheduled"])


if __name__ == "__main__":
    run()
