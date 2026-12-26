"""Reconcile one product's predeclared service and science chronology.

This is a shore analysis of immutable, already adjudicated window reports.
It has no write path to a station, qualification register or controller.
Times are integer seconds from commissioned deployment unless marked UTC.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache

from tools.boat_analysis.model.runtime import scalar_calculation

TARGET = "BlueDogScienceEndurance::"
BUDGET = "BlueDogScienceBudget::"
CREDIT = "BlueDogWetLabs::CreditLabWindow"
COST_KEYS = {
    "deployment",
    "operations",
    "consumables",
    "labor",
    "failed",
    "recovery",
    "analysis",
}


@dataclass(frozen=True)
class Manifest:
    """Identity and interval for a single product on one commissioned installation.

    Deadlines are ordered unique due times in seconds, one for every scheduled
    window including the tails and downtime. Slot number is zero based.
    Matched comparator series must share the complete reference and schedule.
    """

    deployment: str
    vessel: str
    config: str
    manifest: str
    product: str
    site: str
    quality: str
    installation: int
    commissioned_utc: int
    horizon_s: int
    deadlines: tuple[int, ...]
    commissioned: bool
    profile: str = "science"


@dataclass(frozen=True)
class Report:
    """One reviewed disposition, optionally superseded by an explicit revision.

    The immutable acquisition identity links all corrections to that sample.
    Correspondence to requested window, timestamp, product, channel, calibration
    and location is checked by the adjudicator, never inferred from a count.
    Window credit requires the model's independent matched-reference gate.
    """

    sample: str
    slot: int
    revision: int
    installation: int
    matched_request: bool
    in_order: bool
    method_valid: bool
    position_depth: bool
    dwell_time: bool
    instrument_valid: bool
    traceable: bool
    matched_reference: bool
    quality: bool
    withdrawn: bool = False


@dataclass(frozen=True)
class Event:
    """One uniquely logged intervention, downtime spell or due condition.

    Kind is one of 'need', 'science', 'recovery' (first required service,
    validity loss or reserve loss), 'routine', 'repair', 'rescue' (actual
    physical visits), 'remote', 'dock', 'failed', 'relaunch', 'travel',
    'downtime' or 'ashore'. Only the last two take a duration. These intervals
    are unioned to avoid double charging clock time. All labor is person time.
    """

    id: str
    when_s: int
    kind: str
    cause: str
    onsite_s: int = 0
    remote_s: int = 0
    duration_s: int = 0


def _natural(x):
    return type(x) is int and x >= 0


def _validate(m, end):
    ids = [m.deployment, m.vessel, m.config, m.manifest, m.product, m.site, m.quality]
    if (
        not all(type(v) is str and v.strip() for v in ids)
        or m.profile not in {"science", "platform"}
        or type(m.commissioned) is not bool
        or not _natural(m.installation)
        or any(not _natural(t) or t == 0 for t in (m.commissioned_utc, m.horizon_s))
        or not _natural(end)
        or end > m.horizon_s
        or not m.deadlines
        or any(not _natural(d) or d == 0 or d > m.horizon_s for d in m.deadlines)
        or tuple(sorted(set(m.deadlines))) != m.deadlines
        or m.profile == "science"
        and (m.config == "SC-01-PV2-960-BLANK" or not m.installation)
    ):
        raise ValueError(
            "Missing campaign identity, commissioned interval or ordered window deadlines"
        )


def _merge(spells):
    out = []
    for a, b in sorted(spells):
        if out and a <= out[-1][1]:
            out[-1][1] = max(b, out[-1][1])
        else:
            out.append([a, b])
    return out


def _unique(records, key):
    index = {}
    for item in records:
        k = key(item)
        if k in index and item != index[k]:
            raise ValueError("Conflicting evidence under an existing identity")
        index[k] = item
    return list(index.values())


def assess(model, manifest: Manifest, observed_s, reports, events, *, complete_log):
    """Return the reconciled endpoint, coverage and burden of one deployment.

    A required visit closes the clock before delayed pickup. Relaunch does
    not reset exposure or skipped slots. A lack of remaining evidence cannot
    establish success or be invented as an observed service event. Delivered
    records are checked after deduplication in the native model. No dispatch.
    """
    m = manifest
    _validate(m, observed_s)
    if type(complete_log) is not bool:
        raise ValueError("Audit completeness must be explicit")

    @lru_cache(maxsize=512)
    def check(label, *args):
        return scalar_calculation(model, label, arguments=list(args))

    q = sorted(_unique(events, lambda j: j.id), key=lambda j: (j.when_s, j.id))
    endpoints = {"required": [], "science": [], "recovery": []}
    visits = {"routine", "repair", "rescue"}
    causes = {"need": "required", "recovery": "recovery", "science": "science"}
    kinds = (
        visits
        | causes.keys()
        | {"remote", "dock", "failed", "relaunch", "travel", "downtime", "ashore"}
    )
    spells = []
    ashore = []
    routine = []
    for ev in q:
        if (
            ev.kind not in kinds
            or not ev.id
            or not ev.cause
            or not all(
                _natural(v)
                for v in (ev.when_s, ev.onsite_s, ev.remote_s, ev.duration_s)
            )
            or ev.when_s + ev.duration_s > observed_s
            or bool(ev.duration_s) != (ev.kind in {"downtime", "ashore"})
        ):
            raise ValueError("Missing or impossible intervention chronology")
        if ev.kind in causes or ev.kind in visits:
            endpoints[causes.get(ev.kind, "required")].append((ev.when_s, ev.cause))
        if ev.kind == "routine":
            labor = ev.onsite_s + ev.remote_s
            routine.append(
                dict(
                    id=ev.id,
                    person_s=labor,
                    within_limit=check(TARGET + "RoutineLabor", labor)
                    if labor
                    else None,
                )
            )
        if ev.duration_s:
            interval = (ev.when_s, ev.when_s + ev.duration_s)
            spells.append(interval)
            if ev.kind == "ashore":
                ashore.append(interval)
    downtime = _merge(spells)
    history = {}
    for r in _unique(reports, lambda z: (z.sample, z.revision)):
        if (
            not r.sample
            or not _natural(r.slot)
            or not _natural(r.revision)
            or not _natural(r.installation)
            or r.slot >= len(m.deadlines)
            or m.deadlines[r.slot] > observed_s
            or any(
                type(flag) is not bool
                for key, flag in vars(r).items()
                if key not in {"sample", "revision", "slot", "installation"}
            )
        ):
            raise ValueError("Invalid window adjudication or insufficient follow-up")
        prior = history.get(r.sample)
        if prior and r.slot != prior.slot:
            raise ValueError("A sample may never move between scheduled windows")
        if prior is None or prior.revision < r.revision:
            history[r.sample] = r

    science = m.profile == "science" and m.commissioned
    credits = set()
    for r in sorted(history.values(), key=lambda z: (z.slot, z.sample)):
        if r.withdrawn:
            continue
        served = not any(a <= m.deadlines[r.slot] < b for a, b in downtime)
        if check(
            CREDIT,
            science,
            m.installation,
            r.installation,
            r.matched_request,
            r.in_order,
            r.method_valid,
            True,
            r.slot not in credits,
            r.position_depth,
            served and r.dwell_time,
            r.instrument_valid,
            r.traceable,
            r.matched_reference,
            r.quality,
        ):
            credits.add(r.slot)

    # Each unserved or rejected deadline reached consumes a miss. Keep
    # the untouched tail in the denominator but out of observed gaps.
    count = len(m.deadlines)
    closed = sum(t <= observed_s for t in m.deadlines)
    gaps = []
    run = longest = 0
    limits = model.eval(TARGET + "serviceTargets.coveragePercent")
    permitted = count - (count * limits + 99) // 100
    maximum = model.eval(TARGET + "serviceTargets.consecutiveMissLimit")
    missing = 0
    for i in range(closed):
        run = check(BUDGET + "MissingRun", run, i in credits)
        longest = max(longest, run)
        if run:
            missing += 1
            if run == 1:
                gaps.append([m.deadlines[i], m.deadlines[i]])
            else:
                gaps[-1][1] = m.deadlines[i]
            if science and (missing > permitted or run > maximum):
                endpoints["science"].append((m.deadlines[i], "coverage"))
    times = [0, *[m.deadlines[i] for i in sorted(credits)], observed_s]
    elapsed = min([observed_s] + [t for items in endpoints.values() for t, _ in items])
    first = {
        kind: min((t for t, _ in items), default=None)
        for kind, items in endpoints.items()
    }
    reasons = sorted(
        {cause for items in endpoints.values() for t, cause in items if t == elapsed}
    )
    complete = observed_s == m.horizon_s and complete_log
    valid = check(
        TARGET + "ScienceInterval",
        science,
        complete,
        m.horizon_s,
        elapsed,
        count,
        len(credits),
        longest,
    )
    counts = Counter(x.kind for x in q)
    return dict(
        id=m.deployment,
        vessel=m.vessel,
        profile=m.profile,
        manifest=m.manifest,
        product=m.product,
        config=m.config,
        reference=m.quality,
        site=m.site,
        horizon_s=m.horizon_s,
        commissioned_utc=m.commissioned_utc,
        followup_s=observed_s,
        elapsed_s=elapsed,
        censored=not reasons,
        causes=reasons,
        first_s=first,
        complete=complete,
        complete_log=complete_log,
        eligible=science,
        interval_pass=valid,
        scheduled=count,
        accepted=len(credits),
        unobserved=count - closed,
        eligible_fraction=len(credits) / count if science else None,
        accepted_slots=sorted(credits),
        longest_miss=longest if science else None,
        missing_deadlines_s=gaps if science else None,
        longest_spacing_s=max(b - a for a, b in zip(times, times[1:]))
        if science
        else None,
        unscheduled=counts["repair"] + counts["rescue"],
        routine=routine,
        activities=dict(counts),
        onsite_s=sum(x.onsite_s for x in q),
        remote_s=sum(x.remote_s for x in q),
        exposure_s=observed_s - sum(b - a for a, b in _merge(ashore)),
        downtime_s=sum(b - a for a, b in downtime),
    )


def cohort(model, planned, evidence):
    """Compute the complete-cohort numerator and burden using the declared IDs.

    Missing subjects do not contribute success or assumed service-free
    exposure. The exposure rate is unassessable if a log is missing.
    """
    ids = set(planned)
    rows = {r["id"]: r for r in evidence}
    if (
        not ids
        or len(ids) != len(planned)
        or len(rows) != len(evidence)
        or rows.keys() - ids
        or any(r["profile"] != "science" for r in evidence)
    ):
        raise ValueError("Declare one science cohort before collecting evidence")
    if (
        len(
            {
                (
                    r["product"],
                    r["reference"],
                    r["config"],
                    r["site"],
                    r["horizon_s"],
                    r["scheduled"],
                )
                for r in evidence
            }
        )
        > 1
    ):
        raise ValueError("Compare only the declared service, site, quality and product")
    by_vessel = {}
    for r in evidence:
        start = r["commissioned_utc"]
        by_vessel.setdefault(r["vessel"], []).append((start, start + r["followup_s"]))
    for spans in by_vessel.values():
        spans.sort()
        if any(early[1] > late[0] for early, late in zip(spans, spans[1:])):
            raise ValueError("One vessel cannot contribute overlapping deployments")
    passes = sum(r["interval_pass"] for r in evidence)
    seconds = sum(r["exposure_s"] for r in evidence)
    visits = sum(r["unscheduled"] for r in evidence)
    logged = ids == rows.keys() and all(r["complete_log"] for r in evidence)
    effort = [item["within_limit"] for r in evidence for item in r["routine"]]
    exposure_days = model.eval(TARGET + "serviceTargets.exposureDays")
    return dict(
        deployments=len(ids),
        successes=passes,
        missing=sorted(ids - rows.keys()),
        early_censored=sum(r["censored"] and not r["complete"] for r in evidence),
        reasons=dict(Counter(c for r in evidence for c in r["causes"])),
        meets_share=scalar_calculation(
            model, TARGET + "CampaignFraction", arguments=[len(ids), passes]
        ),
        vessels=len({r["vessel"] for r in evidence}),
        vessel_days=seconds / 86400,
        unscheduled=visits,
        visits_per_30d=visits * exposure_days * 86400 / seconds
        if logged and seconds
        else None,
        meets_rate=scalar_calculation(
            model, TARGET + "InterventionRate", arguments=[seconds, visits]
        )
        if logged and seconds
        else None,
        meets_effort=all(effort) if effort and logged and None not in effort else None,
        routine_visits=len(effort),
        onsite_s=sum(r["onsite_s"] for r in evidence),
        remote_s=sum(r["remote_s"] for r in evidence),
    )


def compare_cost(model, boat, conventional):
    """Compare complete same-scope records in integer minor currency units.

    Supply (manifest, assessed report, currency, cost map) on each side.
    All cost categories, including failures, must be affirmative values.
    Zero credit or incomplete, differently matched cohorts have no ratio.
    """

    def scope(m):
        return (
            m.product,
            m.site,
            m.quality,
            m.commissioned_utc,
            m.deadlines,
            m.horizon_s,
        )

    if (
        not boat
        or not conventional
        or scope(boat[0]) != scope(conventional[0])
        or boat[2] != conventional[2]
    ):
        return None
    rates = []
    for manifest, result, currency, costs in (boat, conventional):
        if (
            not currency
            or len(currency) != 3
            or not currency.isascii()
            or not currency.isalpha()
            or not currency.isupper()
            or not costs
            or set(costs) != COST_KEYS
            or not all(_natural(x) for x in costs.values())
            or not result["complete"]
            or not result["eligible"]
            or result["manifest"] != manifest.manifest
            or result["id"] != manifest.deployment
            or result["accepted"] == 0
        ):
            return None
        rates.append(
            scalar_calculation(
                model,
                BUDGET + "PerAccepted",
                arguments=[
                    float(sum(costs.values())),
                    result["accepted"],
                    len(manifest.deadlines),
                ],
            )
        )
    return dict(
        currency=boat[2],
        boat_minor=rates[0],
        conventional_minor=rates[1],
        ratio=rates[0] / rates[1] if rates[1] > 0 else None,
    )
