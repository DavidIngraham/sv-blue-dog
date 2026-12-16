"""Rank measured worm-drive transfer functions for coupled W105 trials.

All motor and transmission calculations run in the existing Rust simulator.
These design screens operate on recorded inputs and simulated observations.
The separate OpenSysML verification owns the virtual acceptance criteria.
"""

import itertools
import json
import math

from .. import sailing_loop as loop
from . import worm


def check_losses(sample):
    """Check winding, bridge and monitor metering without double counting loss terms."""
    worm.check_run(sample)
    if "conductionWh" not in sample:
        raise ValueError("Expected a complete V2 assembly")
    bridge = [
        sample[k] for k in ("conductionWh", "switchingWh", "gateWh", "capacitiveWh")
    ]
    if not (
        min(bridge) >= 0
        and math.isclose(math.fsum(bridge), sample["inverterWh"], abs_tol=1e-9)
        and 0 <= sample["monitorWh"] <= sample["driverWh"] + 1e-8
    ):
        raise ValueError("Invalid electronics balance")


def evaluate(binary, profiles, workers, duties=()):
    """Measure a mixed V1/V2 bank on one ordered set of signed shaft duties.

    V2 standby is measured over the monitoring cycle. The quiescent input
    excluding sampled reads is no longer the whole assembly standby draw.
    """
    if not profiles or not 1 <= workers <= 32:
        raise ValueError("Empty assembly bank or invalid worker count")
    payload = dict(
        schema=1,
        workers=workers,
        profiles=profiles,
        duties=duties,
        compact=bool(duties),
    )
    result = json.loads(
        loop.invoke(
            binary,
            "worm",
            data=json.dumps(payload, allow_nan=False, separators=(",", ":")).encode(),
        )
    )
    if len(result) != len(profiles) or not worm._finite(result):
        raise ValueError("Invalid dyno output")
    for p, row in zip(profiles, result, strict=True):
        if row["dyno"]["standbyW"] + 1e-8 < p["standbyW"]:
            raise ValueError("Standby below the idle electronics load")
        for run, duty in zip(row["runs"], duties, strict=True):
            if not math.isclose(
                run["elapsedS"] * 1000, duty["stepMs"] * len(duty["samples"])
            ):
                raise ValueError("Censored shaft duty")
            (check_losses if "v2" in p else worm.check_run)(run)
    return result


def fixture(rating):
    """Generate paired 10 ms input histories at both signs of rated external load.

    Observe three prefixes of the same test. Start either at rest or
    commanded into motion against 0.1 N m. Cut power, impose assisting
    rated torque for two seconds, then apply the opposite load for two.
    A stopped shaft resting on a hard stop has not demonstrated a lock.
    """
    tests = []
    for sign in (-1, 1):
        start = [[sign * 1.35, -sign * 0.10, 1, 0]] * 25
        assist = [[0, sign * rating, 0, 0]] * 200
        oppose = [[0, -sign * rating, 0, 0]] * 200
        for samples in (assist, start, start + assist, start + assist + oppose):
            tests.append(dict(stepMs=10, initialRad=0, samples=samples))
    return tests


def hold(results, p):
    """Distinguish running backdrive from initial coast, settled play and stop contact."""
    d = results["dyno"]
    runs = results["runs"]
    if len(runs) != 8:
        raise ValueError("Incomplete hold challenge")
    by_sign = []
    # Only roundoff tolerance is used for settled motion. Total coast is
    # reported separately because a permitted storm excursion is unknown.
    lash = p["backlashRad"] + 1e-8
    for k in (0, 4):
        rest, run, off, rev = runs[k : k + 4]
        travel = off["travelRad"] - run["travelRad"]
        reversal = rev["travelRad"] - off["travelRad"]
        by_sign.append(
            dict(
                sign=-1 if k == 0 else 1,
                staticRad=rest["travelRad"],
                speedBeforeCut=run["endRateRadS"],
                coastRad=travel,
                endRad=off["endAngleRad"],
                reverseTravelRad=reversal,
                reversedEndRad=rev["endAngleRad"],
                static=rest["travelRad"] <= lash and abs(rest["endRateRadS"]) < 1e-8,
                settled=abs(run["endRateRadS"]) > 0.1
                and abs(off["endRateRadS"]) < 1e-8
                and abs(rev["endRateRadS"]) < 1e-8
                and reversal <= lash
                and abs(run["endAngleRad"]) + travel + reversal < 1.57
                and not rev["tripped"],
            )
        )
    return dict(
        directions=by_sign,
        static=d["locked"] and all(i["static"] for i in by_sign),
        dynamic=d["reverseEfficiency"] == 0 and all(i["settled"] for i in by_sign),
    )


def inspect(binary, profiles, limits, workers, stress):
    """Measure start, high-load speed, slippery holding and hot performance."""
    low = [stress(p, limits)["slippery"] for p in profiles]
    hot = [stress(p, limits)["hot"] for p in profiles]
    tests = fixture(limits["rating"])
    nominal = evaluate(binary, profiles, workers, tests)
    slippery = evaluate(binary, low, workers, tests)
    harsh = evaluate(binary, hot, workers)

    def flags(p, d, static, friction):
        return worm.bench_flags(d, limits) | dict(
            nominalHold=static["static"] and static["dynamic"],
            slipperyHold=friction["static"] and friction["dynamic"],
            margin=not d["marginTripped"]
            and d["marginSpeedRadS"] >= limits["rateFraction"] * p["loadedRateRadS"],
        )

    out = []
    for p, r, s, h in zip(profiles, nominal, slippery, harsh, strict=True):
        base = hold(r, p)
        low_hold = hold(s, p)
        d = r["dyno"]
        out.append(
            dict(
                dyno=d,
                hold=base,
                slippery=low_hold,
                hot=h["dyno"],
                benchFlags=flags(p, d, base, low_hold),
            )
        )
    return out


def duty_score(entry, runs, travel, upwind, limits):
    """Measure transfer on identical loads, including trips and incomplete motion."""
    row = worm._screen(entry, runs, travel, upwind, limits)
    row["hotStart"] = (
        row["hot"]["speedRadS"] >= limits["rate"] and not row["hot"]["tripped"]
    )
    return row


def priority(row):
    """Prefer locks and successful starts before comparing replay power."""
    flags = row["benchFlags"]
    return (
        not (flags["nominalHold"] and flags["slipperyHold"]),
        *worm.replay_rank(row),
    )


def _retain(rows, groups, maximum):
    # Preserve distinct families before filling remaining slots on energy.
    items = []
    for key in groups:
        seen = set()
        for r in rows:
            label = key(r)
            if label not in seen:
                seen.add(label)
                if r not in items:
                    items.append(r)
    for r in rows:
        if len(items) >= maximum:
            break
        if r not in items:
            items.append(r)
    return items[:maximum]


def _gear(row):
    p = row["profile"]
    return row["designs"][0]["motor"], p["ratio"], p["leadRad"]


def search(binary, grid, limits, workers, stress, records, upwind):
    """First compare hardware on fixed control gains, then sweep control settings.

    The hardware list preserves all physical tooth combinations. Only
    identical electrical, friction and gearing hypotheses share results.
    Replay every eligible hardware family and, where no solution exists
    for a winding, one diagnostic near miss. The lower-bound screen keeps
    both dynamic and static locks ahead of marginally cheaper alternatives.
    """
    unique = {}
    for design, p in grid:
        key = json.dumps(p, sort_keys=True, allow_nan=False)
        unique.setdefault(key, dict(profile=p, designs=[]))["designs"].append(design)
    hardware = list(unique.values())
    tested = inspect(binary, [a["profile"] for a in hardware], limits, workers, stress)
    for a, r in zip(hardware, tested, strict=True):
        a.update(r)
    keep = [a for a in hardware if all(a["benchFlags"].values())]
    for motor in dict.fromkeys(a["designs"][0]["motor"] for a in hardware):
        same = [a for a in hardware if _gear(a)[0] == motor]
        if not any(a in keep for a in same):
            keep.append(
                max(
                    same,
                    key=lambda a: (
                        a["benchFlags"]["slipperyHold"],
                        not a["dyno"]["tripped"],
                        a["dyno"]["marginSpeedRadS"],
                        a["dyno"]["speedRadS"],
                    ),
                )
            )
    print(
        "Distinct shafts",
        len(hardware),
        "eligible",
        sum(all(a["benchFlags"].values()) for a in keep),
        flush=True,
    )
    duties, travel = worm.extract(records)
    if not any(upwind) or len(records) != len(upwind):
        raise ValueError("Missing common duty cohort")

    def replay(items):
        result = []
        for offset in range(0, len(items), 128):
            batch = items[offset : offset + 128]
            tests = evaluate(binary, [a["profile"] for a in batch], workers, duties)
            result.extend(
                duty_score(a, t["runs"], travel, upwind, limits)
                for a, t in zip(batch, tests, strict=True)
            )
        return sorted(result, key=priority)

    stage = replay(keep)
    valid = [a for a in stage if all(a["benchFlags"].values())] or stage
    favored = _retain(
        valid,
        [lambda a: _gear(a)[0], lambda a: a["hotStart"], lambda a: _gear(a)[2]],
        12,
    )
    settings = []
    for a, tau, wake, sleep in itertools.product(
        favored, limits["positionTauS"], limits["wakeBandRad"], limits["sleepMs"]
    ):
        p = a["profile"] | dict(sleepMs=sleep, wakeBandRad=wake, positionTauS=tau)
        if wake > p["holdBandRad"]:
            settings.append(a | dict(profile=p))
    print(
        len(favored),
        "families,",
        len(settings),
        "control choices,",
        len(records),
        "duties",
        flush=True,
    )
    return hardware, stage, replay(settings)


def shortlist(rows, maximum):
    """Keep the best drive at each tracking gain and lead, plus energy leaders."""
    eligible = [a for a in rows if a["trackingOK"] and not a["ordinary"]["trips"]]
    items = _retain(
        eligible or rows,
        [
            lambda a: a["profile"]["positionTauS"],
            lambda a: a["profile"]["wakeBandRad"],
            _gear,
        ],
        maximum,
    )
    return [rows.index(a) for a in items]
