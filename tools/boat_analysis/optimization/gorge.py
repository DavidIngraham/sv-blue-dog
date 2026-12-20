"""SC-01 installed trade with end-to-end native jobs and held-out seeds.

First screen constant-chord interchangeable spars, then tune sampling and
gust response around each. Rank safe finishes before useful observation
count, then net energy. Keep independent passage authorization as a veto.
"""

from statistics import mean


def choices(profile):
    """The nominal arm always retains the current PV2 controller settings."""
    for key in ("installed", "intermediate", "short"):
        span = profile[key + "SpanM"]
        for tuning in ("current", "steady", "early", "longer"):
            yield key + "-" + tuning, dict(spanM=span), tuning


def apply(job, option):
    """Adjust one complete copy. Keep stall protection and sample limits."""
    _, params, mode = option
    p = job["sea"]
    p.update(params)
    if mode == "steady":
        p.update(adaptive=False, depower=False)
    if mode == "early":
        p.update(gustMps=p["gustMps"] * 0.8, gustTrimRad=p["gustTrimRad"] / 2)
    if mode == "longer":
        s = job["survey"]
        beat = s["beat"]
        beat["holdMs"] += s["periodMs"]
        beat["cycleMs"] += s["periodMs"]
    return job


def safe(r):
    """Single-leg diagnostic only. Both ends still need mission authorization."""
    return r["terminal"] == "finish" and not (
        r["collision"]
        or r["exclusion"]
        or r["hazard"]
        or r["knock"] is not None
        or r["fault"] != "None"
        or r["reserve"] <= 0
    )


def summary(rows):
    """Charge failures to the experiment and count samples on safe finishes."""
    good = [r for r in rows if safe(r)]
    count = sum(r["valid"] for r in good)
    used = sum(r["wh"] for r in rows)
    scores = [w["scores"] for r in rows if (w := r["wind"])]
    accepted = sum(s["accepted"] for s in scores)
    return dict(
        n=len(rows),
        finished=len(good),
        valid=count,
        netWh=used,
        whPerValid=used / count if count else None,
        meanVmg=mean(r["progress"] / max(0.001, r["seconds"]) for r in rows),
        maxTilt=max(r["peak"] for r in rows),
        knocks=sum(r["knock"] is not None for r in rows),
        recovered=sum(r["recovery"] is not None for r in rows),
        stalls=sum(r["wing"]["reason"] == "stall" for r in rows),
        tacks=sum(r["tacks"] for r in rows),
        attempts=sum(r["wind"].get("attempts", 0) for r in rows),
        accepted=accepted,
        missTarget=sum(s["beyond_target"] for s in scores),
        angleDeg=sum(s["sum_angle_deg"] for s in scores) / accepted
        if accepted
        else None,
        speedMps=sum(s["sum_abs_speed"] for s in scores) / accepted
        if accepted
        else None,
        outsideS=sum(r["outside"] for r in rows) / 1000,
        driveWh=sum(r["driveWh"] for r in rows),
        solarWh=sum(r["solarWh"] for r in rows),
        labWh=sum(r["labWh"] for r in rows),
        minReserve=min(r["reserve"] for r in rows),
    )


def score(groups):
    """Return a sortable tuple without compensating for failed safety checks."""
    return (
        sum(g["finished"] for g in groups),
        -sum(g["knocks"] + g["stalls"] for g in groups),
        sum(g["valid"] for g in groups),
        -sum(g["netWh"] for g in groups),
    )
