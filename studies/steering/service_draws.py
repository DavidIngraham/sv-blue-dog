"""Paired seasonal service-interval challenges using contiguous weather blocks.

These are sensitivity tests, not event rates. Hold the complete trajectory
and sub-block clock fixed within each pair. Sample complete 90-day starts
with replacement and stop each prefix at the earliest binding endpoint.
Every slot stays in the original denominator. Elapsed time is seconds.
"""

from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np
from sysml_python import execution_session
from tools.boat_analysis.science import science_model
from projects.vessel.assembly.analysis import endurance as e

HERE = Path(__file__).parent
POWER = ("rated", "aged", "eight", "low", "hot", "standby", "outage", "stacked")
N = 8192
SEED = 20261219033
DAY = 86400
LIMIT = 2**31 - 1


def hazard_budget(fraction, target, days):
    """Necessary independent Poisson rate per 30 vessel-days after other losses.

    Unknown, correlated and systematic service demands cannot be budgeted this
    way. Equality admits zero further risk. None means no feasible rate.
    """
    if not (0 <= fraction <= 1 and 0 < target <= 1 and days > 0):
        raise ValueError("Invalid duration or probability")
    return 30 * math.log(fraction / target) / days if fraction >= target else None


def histories(cfg):
    """Recover first reserve violations from the verified deterministic study.

    Require exact agreement across all overlapping prefixes, including the
    paired shorter horizons that have additional late starts.
    """
    raw = HERE / "service-energy.json"
    manifest = json.loads(raw.read_bytes())
    src = e.sources()
    if any(manifest["sources"].get(k) != v for k, v in src.items()):
        raise ValueError("Refresh service_study using current inputs")
    rows = gzip.decompress((e.WORK / "power-starts.csv.gz").read_bytes())
    if sha256(rows).hexdigest() != manifest["pairedRowsSha256"]:
        raise ValueError("Service history failed integrity check")
    series = {}
    for case, profile, d, date, _, limit in list(
        csv.reader(rows.decode().splitlines())
    )[1:]:
        if case not in POWER or profile not in ("scheduled", "platform"):
            continue
        key = (case, profile, int(d))
        view = series.setdefault(key, {})
        if date in view:
            raise ValueError("Duplicate paired departure")
        view[date] = int(limit) * 3600 if limit else LIMIT
    length = max(cfg.days)
    dates = sorted(series[POWER[0], "scheduled", length])
    table = {}
    for profile in ("platform", "scheduled"):
        rows = []
        for case in POWER:
            full = series[case, profile, length]
            if sorted(full) != dates:
                raise ValueError("Unmatched chronological starts")
            denial = np.array([full[k] for k in dates])
            for d in cfg.days:
                early = np.where(denial < d * DAY, denial, LIMIT)
                if not np.array_equal(
                    early, [series[case, profile, d][k] for k in dates]
                ):
                    raise ValueError("A prefix changed on extension")
            rows.append(denial)
        table[profile] = np.stack(rows)
    dates = np.asarray(dates, dtype="datetime64[D]")
    if not (np.diff(dates) == np.timedelta64(1, "D")).all():
        raise ValueError("Incomplete chronology")
    return dates, table, manifest


def make_draws(n, seed, starts, end):
    """Independent diagnostic switches, ordered exactly as serialized in this file.

    End is the longest follow-up in seconds. Equal weighting samples the
    design space, not how often a fault will occur on a real boat.
    """
    rng = np.random.Generator(np.random.PCG64(seed))
    return dict(
        start=rng.integers(starts, size=n),
        condition=rng.integers(len(POWER), size=n),
        clean=rng.integers(2, size=n),
        consumable=rng.integers(2, size=n),
        drift=rng.integers(2, size=n),
        unserved=np.where(rng.integers(2, size=n), rng.integers(end, size=n), LIMIT),
        failure=np.where(rng.integers(2, size=n), rng.integers(end, size=n), LIMIT),
    )


def crossings(cfg, draws, series, arm, science):
    """Potential exposure cutoffs. Disabled challenges and non-science use infinity."""
    g = cfg.screen
    condition = 0 if arm == "rated" else draws["condition"]
    n = len(draws["start"])
    off = np.full(n, LIMIT)
    joint = arm == "coupled"
    active = joint and science
    repair = draws["failure"] if joint else off
    clean = np.where(draws["clean"], g.cleanDays * DAY, LIMIT) if active else off
    depletion = (
        np.where(
            draws["consumable"], int(g.consumableWindows * g.dutyGapHours * 3600), LIMIT
        )
        if active
        else off
    )
    drift = np.where(draws["drift"], g.verificationDays * DAY, LIMIT) if active else off
    return dict(
        energy=series[condition, draws["start"]],
        cleaning=clean,
        exhausted=depletion,
        calibration=drift,
        outage=draws["unserved"] if active else off,
        repair=repair,
    )


def assess(cfg, limits, days, science):
    """Compute potential first demands and delivered coverage through each fixed horizon.

    Calibration, cleaning and replenishment require service and end validity.
    The 24-hour collection outage alone demands no visit. The forced repair
    takes one vessel off station; it is never counted as automatic recovery.
    Keep failed/unsampled slots even after withdrawal. Do not extrapolate a
    *second* physical event beyond an earlier binding limit.
    """
    n = len(limits["energy"])
    end = days * DAY
    block = int(cfg.screen.forcedOutageHours * 3600)
    e0 = limits["energy"]
    lab = np.minimum.reduce(
        [limits[k] for k in ("cleaning", "exhausted", "calibration")]
    )
    physical = np.minimum(lab, limits["repair"])
    stop = np.minimum(e0, physical)
    quality = np.full(n, LIMIT)
    missing = np.zeros(n, dtype=int)
    longest = np.zeros(n, dtype=int)
    denominator = days * cfg.duty.windowsPerDay
    if science:
        maximum = denominator - math.ceil(
            denominator * cfg.target.coveragePercent / 100
        )
        run = np.zeros_like(missing)
        for i in range(denominator):
            deadline = int(
                i * cfg.screen.dutyGapHours * 3600 + cfg.duty.secondsPerWindow
            )
            loss = (limits["outage"] <= deadline) & (
                deadline - limits["outage"] < block
            )
            missing += loss
            run = np.where(loss, run + 1, 0)
            breach = (missing > maximum) | (run > cfg.target.consecutiveMissLimit)
            quality = np.where(breach & (quality == LIMIT), deadline, quality)
        # A missing report after deployment termination charges coverage but
        # cannot generate an additional visit or change the first event.
        missed = np.zeros_like(missing)
        run = np.zeros_like(missed)
        for i in range(denominator):
            deadline = int(
                i * cfg.screen.dutyGapHours * 3600 + cfg.duty.secondsPerWindow
            )
            loss = (
                (limits["outage"] <= deadline) & (deadline - limits["outage"] < block)
            ) | (stop <= deadline)
            missed += loss
            run = np.where(loss, run + 1, 0)
            longest = np.maximum(longest, run)
    science_limit = np.minimum(lab, quality)
    first = np.minimum.reduce([stop, quality, np.full(n, end)])
    horizon = first == end
    outcome = {**limits, "coverage": quality}
    labels = list(k for k in outcome if k != "outage")
    tied = np.column_stack([(outcome[k] == first) & ~horizon for k in labels])
    keys = (tied.astype(int) @ (1 << np.arange(len(labels)))).tolist()
    primary = {
        "+".join(name for i, name in enumerate(labels) if k & (1 << i))
        or "censored": count
        for k, count in sorted(Counter(keys).items())
    }
    if sum(primary.values()) != n:
        raise ValueError("Lost competing risk row")

    def incidence(limit):
        triggered = (limit == first) & ~horizon
        return dict(
            events=int(triggered.sum()),
            censored=int(n - triggered.sum()),
            medianEventH=float(np.median(limit[triggered]) / 3600)
            if triggered.any()
            else None,
        )

    return (
        dict(
            n=n,
            clearThroughHorizon=int(horizon.sum()),
            firstCause=primary,
            firstPhysical=incidence(physical),
            firstScience=incidence(science_limit) if science else None,
            firstEnergy=incidence(e0),
            observedVesselDays=float(first.sum() / DAY),
            unexpectedDemands=int(((limits["repair"] == first) & ~horizon).sum()),
            scheduled=int(n * denominator) if science else None,
            potentiallyAvailable=int(n * denominator - missed.sum())
            if science
            else None,
            atMostOneConsecutiveMiss=int(
                (longest <= cfg.target.consecutiveMissLimit).sum()
            )
            if science
            else None,
            maxConsecutiveMiss=int(longest.max()) if science else None,
            earliestH=float(first.min() / 3600),
            followupHoursP10MedianP90=(
                np.percentile(first, [10, 50, 90]) / 3600
            ).tolist(),
        ),
        horizon,
        first,
    )


@execution_session()
def run():
    """Write compact summary and deterministic replay hashes. No telemetry generated."""
    cfg = e.inputs(science_model())
    dates, table, control = histories(cfg)
    target = cfg.target.targetDays
    draws = make_draws(N, SEED, len(dates), max(cfg.days) * DAY)
    contract = dict(
        runtime=e.REVISION,
        inputs={
            p.name: e.source(p)
            for p in (
                Path(__file__),
                HERE / "service-energy.json",
                HERE / "service_study.py",
            )
        },
        rowDigest=control["pairedRowsSha256"],
        drawDigest=sha256(
            np.column_stack(list(draws.values())).astype("<i8").tobytes()
        ).hexdigest(),
        first=str(dates[0]),
        last=str(dates[-1]),
        availableStarts=len(dates),
        reference14d=control["matched"]["rated"]["scheduled"][str(target)]["all"]["n"],
        draws=N,
        seed=SEED,
        rng="PCG64",
        powerCells=POWER,
        strata={},
        matched={},
        status="Virtual diagnostic only. No field credits, reliability or safety acceptance.",
    )
    masks = e.masks(dates)
    exact = table["scheduled"][0] >= target * DAY
    for region, idx in masks.items():
        frac = float(exact[idx].mean())
        contract["strata"][region] = dict(
            distinctStarts=int(idx.sum()),
            draws=int(idx[draws["start"]].sum()),
            exactWeatherClear=int(exact[idx].sum()),
            rateLimitPer30d=hazard_budget(
                frac, cfg.target.deploymentPercent / 100, target
            ),
        )
    contract["idealRateLimitPer30d"] = hazard_budget(
        1, cfg.target.deploymentPercent / 100, target
    )
    for arm in ("rated", "variable", "coupled"):
        cells = contract["matched"][arm] = {}
        initial = {}
        for profile, series in table.items():
            scope = cells[profile] = {}
            first = crossings(cfg, draws, series, arm, profile == "scheduled")
            for d in cfg.days:
                record, ok, edge = assess(cfg, first, d, profile == "scheduled")
                if profile == "platform":
                    initial[d] = (ok, edge)
                else:
                    p, prior = initial[d]
                    if (ok & ~p).any() or (edge > prior).any():
                        raise ValueError(
                            "Platform envelope must contain the paired science interval"
                        )
                    record["bothClear"] = int((p & ok).sum())
                    record["platformOnly"] = int((p & ~ok).sum())
                record["clearBySeason"] = {
                    k: int(ok[mask[draws["start"]]].sum())
                    for k, mask in masks.items()
                    if k != "all"
                }
                scope[str(d)] = record
            print(arm, profile, [v["clearThroughHorizon"] for v in scope.values()])
    dest = HERE / "service-draws.json"
    dest.write_text(
        json.dumps(contract, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(contract["strata"])


if __name__ == "__main__":
    run()
