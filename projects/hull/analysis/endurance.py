"""Matched service-free energy screens for the selected SC-01 sail configuration.

Read only the pinned model and the source-checked 960 mm kit. No geometry edits,
admission, measured behavior or science credit. Times are hours after midnight
UTC−8 unless marked otherwise. See reviews/sea_trials for the coverage journal.
"""

from __future__ import annotations

from hashlib import sha256
from math import ceil
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
from sysml_python import execution_session

from tools.boat_analysis.model.runtime import ROOT, REVISION
from tools.boat_analysis.science import science_model, science_files
from . import deck_cells as deck, solar, head_schedule, sea_trials

HERE = Path(__file__).parent
WORK = ROOT / "build/analysis/sea-trials"
REPORT = ROOT / "reviews/sea_trials"
SEASONS = {"JJA": (6, 7, 8), "DJF": (12, 1, 2), "shoulder": (3, 4, 5, 9, 10, 11)}
PROFILES = ("platform", "scheduled", "continuous")
PARENT = "BlueDogScienceEndurance::"


def source(path):
    """Normalize LF for text so the digest works under both checkout policies."""
    data = path.read_bytes()
    if path.suffix != ".gz":
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def sources():
    """Fingerprint the model, installed configuration, arithmetic and weather archive."""
    paths = [
        *science_files(),
        solar.MANIFEST,
        HERE / "solar.py",
        HERE / "deck_cells.py",
        HERE / "sea_trials.py",
        HERE / "head_schedule.py",
        Path(__file__),
        solar.WEATHER,
        head_schedule.EVIDENCE,
        sea_trials.EVIDENCE,
    ]
    return {str(p.relative_to(ROOT).as_posix()): source(p) for p in paths}


def production(cfg):
    """Recompute every hourly curve directly from the pinned weather and deck."""
    dates, w = solar.weather()
    WORK.mkdir(parents=True, exist_ok=True)
    control, _ = harvest(cfg, w, legacy=True)
    rated, hot = harvest(cfg, w)
    eight, _ = harvest(cfg, w, limit=8)
    data = dict(control=control, rated=rated, hot=hot, eight=eight)
    if any(
        v.shape != w.up.shape or not np.isfinite(v).all() or v.min() < 0
        for v in data.values()
    ):
        raise ValueError("Missing energy history")
    return dates, w, data


def inputs(model):
    """Check model consistency and return campaign bounds, deck and duty assumptions."""

    def read(prefix, fields):
        return NS(**{key: model.eval(prefix + "." + key) for key in fields.split()})

    t = read(
        PARENT + "serviceTargets",
        "initialHours minimumDays targetDays designDays stretchDays deploymentPercent coveragePercent consecutiveMissLimit unexpectedVisits exposureDays personSecondsPerRoutineVisit",
    )
    g = read(
        PARENT + "serviceScreen",
        "degradation retainedFraction standbyExtraW departureDistanceM onwardSpeedMps flowMps beatFactor maneuverWh assistedPickupHours dutyGapHours verificationDays cleanDays consumableWindows forcedOutageHours",
    )
    load = read(
        "BlueDogScienceBudget::sail", "packWh usableWh deployableWh continuousW dailyWh"
    )
    load.actuatorW = model.eval("BlueDogScienceBudget::inputs.actuatorW")
    load.enabledFloorW = max(
        float(model.eval(f"BlueDogScienceBudget::{state}Feed.pairW"))
        for state in ("low", "nominal", "full")
    )
    if not 0 < load.enabledFloorW < load.actuatorW:
        raise ValueError("No motor idle sensitivity within the current allowance")
    voyage = read("BlueDogScience::geographicTrial", "durationS sailingW")
    wing = read("BlueDogScienceHull::gorgeCandidate", "spanM sailM2 aspect")
    p, c, d, _ = deck.design()
    head = head_schedule.checked()
    for label in ("SC-01-PV2-960", "SC-01-PV2-960-BLANK"):
        sea_trials.draft_floor(label)
    if (
        t.initialHours % 24
        or c.windowsPerDay * g.dutyGapHours != 24
        or c.days != t.targetDays
        or load.dailyWh != c.dailyWh
        or c.deployableWh != load.deployableWh
        or g.retainedFraction != c.lossFactor
        or d.perSide * 2 != 12
        or not np.isclose(
            c.continuousW * 24
            + c.payloadW * c.windowsPerDay * c.secondsPerWindow / 3600,
            c.dailyWh,
        )
    ):
        raise ValueError("Misaligned PV2 or duty assumptions")
    progress = g.onwardSpeedMps * g.beatFactor - g.flowMps
    if progress <= 0:
        raise ValueError("No progress on conservative leg")
    leg = g.departureDistanceM / progress
    return NS(
        target=t,
        screen=g,
        budget=load,
        geo=voyage,
        wing=wing,
        head=head,
        boat=p,
        duty=c,
        cells=d,
        legS=leg,
        days=[
            t.initialHours // 24,
            t.minimumDays,
            t.targetDays,
            t.designDays,
            t.stretchDays,
        ],
    )


def harvest(cfg, w, *, legacy=False, resolution=1, limit=None):
    """Hourly gross pack Wh before curtailment and charger cost.

    Preserve the earlier 1.2 m numerical control, but only use the selected
    wing for the service study. There are no PV faces on this wing. Equal
    time on each assumed tack and a common tracker are conditional proxies.
    The eight-input diagnostic leaves matched end strings physically idle.
    """
    p, c, d = cfg.boat, cfg.duty, cfg.cells
    if not legacy:
        p = p | {"sail": cfg.wing.sailM2, "aspect": cfg.wing.aspect}
    c = NS(**(vars(c) | {"faceSpan": 0, "faceWidth": 0}))
    fit = deck.layout(d, True)
    g = solar.geometry(p, c)
    if not legacy and not np.isclose(g["spanM"], cfg.wing.spanM):
        raise ValueError("Wrong solar shadow geometry")
    rated, hot = np.zeros((2, len(w.up)))
    for tack in (-1, 1):
        light = deck.irradiance(p, c, d, w, fit, tack, resolution)
        if limit is not None:
            if (
                limit <= 0
                or limit % 4
                or (2 * d.perSide - limit) % 4
                or limit >= 2 * d.perSide
            ):
                raise ValueError("Need a smaller, fore/aft symmetric string count")
            ends = (2 * d.perSide - limit) // 4
            light[:, :, :ends] = 0
            light[:, :, -ends:] = 0
        for data, voltage in [(rated, 1), (hot, d.hotFraction)]:
            data += (
                deck.power(light, d, fit, 1, voltage) * c.derating * c.conversion / 2
            )
    return rated, hot


def route(cfg, profile, fixed=False):
    """Bound trip time, distance and overhead for the 900 s geographic exercise.

    Use the same conservative beat projection both ways. Fixed flow helps the
    home leg. In the stress bound, flow opposes each leg independently.
    No measured turn time exists. Convert each allocated maneuver Wh into
    equivalent time at the model's sailing power only as a sizing sensitivity.
    """
    g = cfg.screen
    through = g.onwardSpeedMps * g.beatFactor
    out = through - g.flowMps
    home = through + g.flowMps if fixed else out
    dwell = cfg.duty.secondsPerWindow  # Equal watch time without samples on the blank.
    seconds_per_metre = 1 / out + 1 / home
    travel = g.departureDistanceM * seconds_per_metre
    turns = 2 * 3600 * g.maneuverWh / cfg.geo.sailingW
    slack = cfg.geo.durationS - travel - dwell
    return dict(
        travelS=travel,
        homeS=g.departureDistanceM / home,
        dwellS=dwell,
        slackForAllManeuversS=slack,
        equivalentTurnsS=turns,
        totalS=travel + dwell + turns,
        idealRadiusM=(cfg.geo.durationS - dwell) / seconds_per_metre,
        equivalentRadiusM=max(0, cfg.geo.durationS - dwell - turns) / seconds_per_metre,
    )


def duty(cfg, profile, *, fixed=False):
    """One synthetic protected out-and-back per duty slot, Wh charged before sunlight.

    The no-lab profile follows the identical route for a paired comparison
    only. The simultaneous travel and sample extension beyond the geographic
    900 s trial limit is reported, never admitted. Travel costs above the
    continuous allocation are charged only for the travel time.
    """
    if profile not in PROFILES:
        raise ValueError("Unknown kit duty")
    c, g = cfg.duty, cfg.screen
    head = cfg.head["planW"]  # Extra charged even though wind service has a budget.
    always = c.payloadW if profile == "continuous" else 0
    tripW = cfg.geo.sailingW + always + head
    idle = c.continuousW + always + head
    day = 24 * idle
    visitWh = c.payloadW * c.secondsPerWindow / 3600 if profile == "scheduled" else 0
    r = route(cfg, profile, fixed)
    extra = (
        max(0, tripW - idle) * (r["travelS"] + r["dwellS"]) / 3600 + 2 * g.maneuverWh
    )
    recovery = tripW * g.assistedPickupHours
    return dict(
        baseW=idle,
        dailyWh=day + c.windowsPerDay * (visitWh + extra),
        visitWh=visitWh,
        travelIncrementWh=extra,
        protectedWaitWh=recovery,
        homeWh=tripW * r["homeS"] / 3600 + g.maneuverWh,
        pairWh=tripW * (r["travelS"] + r["dwellS"]) / 3600 + 2 * g.maneuverWh + visitWh,
        route=r,
    )


def _draw(credit, cost, start_loss):
    """Wh consumed since last full, at each hour's pre-credit gate for each row."""
    net = credit - cost
    net[:, :start_loss] = -cost[:, :start_loss]
    before = np.column_stack((np.zeros(len(net)), net[:, :-1].cumsum(axis=1)))
    return np.maximum.accumulate(before, axis=1) - before + cost


def first_limit(generation, demand, capacity, days, *, start_loss=0, parasitic=0):
    """Return conservative pre-credit headroom and first bad hour per midnight start.

    At each hour charge the whole hour of demand and any full return trip
    before taking any credit for this hour's panels. Only prior accumulated
    harvest can meet that commitment. Capacity excludes protected reserves.
    Margin after a failure is a sizing diagnostic, never a new departure.
    """
    if (
        not isinstance(days, int)
        or days < 1
        or len(generation) != len(demand)
        or len(generation) % 24
        or len(generation) < 24 * days
        or not np.isfinite([*generation, *demand, capacity, parasitic]).all()
        or capacity <= 0
        or min(generation) < 0
        or min(demand) < 0
        or start_loss < 0
    ):
        raise ValueError("Invalid energy interval or reserve")

    def view(a):
        return np.lib.stride_tricks.sliding_window_view(a, 24 * days)[::24]

    cost = view(demand) + parasitic
    remaining = capacity - _draw(view(generation), cost, start_loss)
    low = remaining.min(axis=1)
    first = np.where(low > 0, -1, (remaining <= 0).argmax(axis=1))
    return low, first


def masks(dates):
    """Classify by start month only, including cross-season voyages."""
    months = dates.astype("datetime64[M]").astype(int) % 12 + 1
    return {"all": np.ones(len(months), bool)} | {
        k: np.isin(months, m) for k, m in SEASONS.items()
    }


def spans(cfg, generation, cost, profile, case):
    """Generate chronological demand and the unchanged absolute protected reserve."""
    c, g = cfg.duty, cfg.screen
    load = duty(cfg, profile, fixed=case == "fixed")
    schedule = np.arange(len(cost)) % g.dutyGapHours == 0
    degradation = g.degradation if case in ("aged", "stacked") else 1
    extra = g.standbyExtraW if case in ("standby", "stacked") else 0
    budget = cfg.budget
    reserve = budget.usableWh - budget.deployableWh
    available = (
        budget.usableWh * degradation
        - reserve
        - load["protectedWaitWh"]
        - g.assistedPickupHours * extra
    )
    demand = (
        cost
        + load["baseW"]
        + extra
        + (load["travelIncrementWh"] + load["visitWh"]) * schedule
    )
    if case == "idling":
        # Leave the entire hour containing each trip and all sensing, links,
        # controls, pickup and laboratory loads unchanged. Both axes enabled.
        demand += (budget.enabledFloorW - budget.actuatorW) * (~schedule)
    return dict(
        generation=np.minimum(generation, c.limitW),
        demand=demand,
        capacity=available,
        start_loss=g.forcedOutageHours if case == "outage" else 0,
    )


def groups(dates):
    """Season and year are those of departure, not independent experiments."""
    years = dates.astype("datetime64[Y]").astype(int) + 1970
    return masks(dates) | {str(y): years == y for y in np.unique(years)}


def noise_limit(cfg, series, days):
    """Invert per-start allowable flat additional watts, charging the pickup wait too.

    Negative values represent required reductions. Return milliwatt-scale
    brackets, with a conservative lower bound. A reduction cannot subsidize
    more than the entire constant base load when the case is not viable.
    """
    wait = cfg.screen.assistedPickupHours
    n = len(series["demand"]) // 24 - days + 1
    lo = np.full((n, 1), -float(min(series["demand"])))
    hi = np.full_like(lo, float(cfg.duty.limitW + series["capacity"] / 24))

    def margin(x):
        def view(a):
            return np.lib.stride_tricks.sliding_window_view(a, 24 * days)[::24]

        cost = view(series["demand"]) + x
        draw = _draw(view(series["generation"]), cost, series["start_loss"]).max(axis=1)
        return series["capacity"] - draw - x[:, 0] * wait

    invalid = margin(lo) <= 0
    for _ in range(18):
        mid = (lo + hi) / 2
        ok = (margin(mid) > 0)[:, None]
        lo, hi = np.where(ok, mid, lo), np.where(ok, hi, mid)
    limits = lo[:, 0]
    limits[invalid] = -np.inf
    out = {}
    for group, mask in groups(cfg.dates[:n]).items():
        sorted_limits = np.sort(limits[mask])[::-1]
        rank = ceil(len(sorted_limits) * cfg.target.deploymentPercent / 100)

        def resolved(x):
            return float(x) if np.isfinite(x) else None

        out[group] = dict(
            forAllW=resolved(sorted_limits[-1]),
            forTargetShareW=resolved(sorted_limits[rank - 1]),
        )
    return out


def inverse(cfg, series, watts, days):
    """Minimum extra storage or generation needed for the target share of starts.

    Keep the rated 20 W charging cap, harvested time profile and charger draw.
    Bisection varies incident yield before limiting, not nighttime energy. An
    impossible result stays unavailable even at full charge power on every
    productive hour. Extra storage is Wh above a preserved proportional reserve.
    """

    def view(a):
        return np.lib.stride_tricks.sliding_window_view(a, 24 * days)[::24]

    c = cfg.duty
    illumination = view(watts)
    cost = view(series["demand"])
    cap = series["capacity"]
    n = len(illumination)

    def margin(k):
        credit = np.minimum(illumination * k, c.limitW)
        return cap - _draw(credit, cost, series["start_loss"]).max(axis=1)

    current = margin(1)
    if not np.allclose(current, first_limit(**series, days=days)[0]):
        raise ValueError("Sizing curve must reproduce the paired case")
    optimistic = cap - _draw(
        (illumination > 0) * c.limitW, cost, series["start_loss"]
    ).max(axis=1)
    lo = np.ones((n, 1))
    hi = lo.copy()
    # Doubling until the cap has made every feasible row pass. No demand
    # for an enormous artificial yield is counted as buildable geometry.
    for _ in range(48):
        failures = (margin(hi) <= 0) & (optimistic > 0)
        if not failures.any():
            break
        hi[failures] *= 2
    else:
        raise ArithmeticError("Yield inversion did not converge")
    for _ in range(18):
        mid = (lo + hi) / 2
        ok = (margin(mid) > 0)[:, None]
        hi, lo = np.where(ok, mid, hi), np.where(ok, lo, mid)
    scales = hi[:, 0]
    scales[optimistic <= 0] = np.inf
    result = {}
    for key, mask in groups(cfg.dates[:n]).items():
        count = int(mask.sum())
        target = ceil(count * cfg.target.deploymentPercent / 100)
        at_target = np.sort(current[mask])[-target]
        scale = np.sort(scales[mask])[target - 1]
        increment = None
        if np.isfinite(scale):
            if (margin(scale)[mask] > 0).sum() < target:
                raise AssertionError("Inverted harvest failed replay")
            increment = float(
                np.mean(
                    np.minimum(illumination[mask] * scale, c.limitW)
                    - np.minimum(illumination[mask], c.limitW)
                )
                * 24
            )
        result[key] = dict(
            n=count,
            clear=int(np.sum(current[mask] > 0)),
            target=target,
            marginAtTargetWh=float(at_target),
            maxClearAtCap=int(np.sum(optimistic[mask] > 0)),
            extraDeployableWhAbove=float(max(0, -at_target)),
            grossYieldFactor=float(scale) if np.isfinite(scale) else None,
            extraAvailableWhDay=increment,
        )
    return result
