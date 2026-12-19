"""Paired AIS transit simulation for SC-01. Run --prepare then run without flags.

A stationary watch observes passages through a circular 10 km footprint.
One batch scores complete passages entering in 24 hours, with extra arrivals
on both ends so that interference is in equilibrium. All times use AIS slots.
"""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

import numpy as np

from .lean_summary import WORK, summarize
from .prepare import (
    ROOT,
    REVISION,
    binary_path,
    digest,
    model_files,
    native,
    source_files,
)

HERE = Path(__file__)
INPUT = WORK / "traffic-input.json"
EXPRESSION = "(BlueDogScience::vessel.rotatingMast.ais.channelMHz,BlueDogAisConfiguration::dualReceiver.radioCount,BlueDogAnalysisMissionSimulation::trafficHypothesis.arrivalsPerHour,BlueDogAnalysisMissionSimulation::trafficHypothesis.speedsMps)"
MINUTE = 2250
SECOND = MINUTE / 60
DAY = 1440 * MINUTE
RADIUS = 10000
GAPS = [0, 40, 50, 55, 60, 65]


def prepare():
    """Export receiver selection and scenario proxies from the pinned native model."""
    version = subprocess.check_output(
        [binary_path(), "--version"], stderr=subprocess.STDOUT, text=True
    )
    if REVISION not in version:
        raise ValueError(version)
    files = tuple(model_files())
    raw = native("-e", EXPRESSION, models=files)
    values = json.loads(raw.rsplit("  = ", 1)[1])
    if len(values) != 13 or values[:3] != [161.975, 162.025, 2]:
        raise ValueError(values)
    manifest = {str(p.relative_to(ROOT)): digest(p) for p in source_files(files)}
    print(values)
    WORK.mkdir(parents=True, exist_ok=True)
    INPUT.write_text(
        json.dumps(
            dict(
                expression=EXPRESSION,
                revision=REVISION,
                values=values,
                sources=manifest,
            ),
            indent=2,
        )
        + "\n"
    )


def calibration():
    """Reject stale inputs and build channel-specific conditional reception curves."""
    cfg = json.loads(INPUT.read_text())
    if (
        cfg["revision"] != REVISION
        or cfg["expression"] != EXPRESSION
        or any(digest(ROOT / k) != v for k, v in cfg["sources"].items())
    ):
        raise ValueError("refresh traffic inputs with --prepare")
    summary = summarize()
    if json.loads(json.dumps(summary)) != json.loads(
        (WORK / "validation.json").read_text()
    ):
        raise ValueError("refresh paired RF replay")
    rows = summary["results"]

    def rate(label, c):
        return rows[label]["lean"]["channels"][c] / summary["trials"]

    curves = []
    for c in (0, 1):
        quiet = rate("control", c)
        curves.append([1] + [min(1, rate(f"weak{c}-{g}", c) / quiet) for g in GAPS[1:]])
    noise = [
        np.mean([rate(label, c) for c in (0, 1)])
        for label in ("noise12", "noise16", "control")
    ]
    return cfg["values"], curves, noise


def schedule(rng, rates, speeds, minimum):
    """Generate target-major one-slot transmissions, including boundary traffic.

    Classes are tow, fishing, power, sail, passenger. A reports every
    10 s, B-CS every 30 s. A reuses a jittered minute template for four
    minutes. B redraws slot jitter. Both alternate channels. Independent
    initial phases permit repeated coincidences. This is a slot proxy.
    """
    margin = 2 * RADIUS / min(speeds) / 3600
    kind = np.repeat(np.arange(5), rng.poisson(np.array(rates) * (24 + 2 * margin)))
    n = len(kind)
    start = rng.uniform(-margin, 24 + margin, n) * 3600 * SECOND
    passing = rng.uniform(minimum, 800, n)
    speed = np.array(speeds)[kind]
    half = np.sqrt(RADIUS**2 - passing**2) / speed * SECOND
    a = (kind == 0) | (kind == 4)
    cadence = np.where(a, 375, 1125)
    count = np.ceil(2 * half / cadence).astype(int)
    track = np.repeat(np.arange(n), count)
    k = np.arange(len(track)) - np.repeat(count.cumsum() - count, count)
    phase = rng.integers(0, cadence)
    block = track * (int(count.max(initial=0)) + 1) + k
    template = np.where(a[track], block - (k % 24) + (k % 6), block)
    jitter = rng.integers(-25, 26, n * (int(count.max(initial=0)) + 1))[template]
    elapsed = phase[track] + k * cadence[track] + jitter
    keep = (elapsed >= 0) & (elapsed < 2 * half[track])
    track = track[keep]
    elapsed = elapsed[keep]
    times = np.floor(start[track]).astype(int) + elapsed
    channel = (rng.integers(2, size=n)[track] + k[keep]) % 2
    distance = np.hypot(passing[track], (elapsed - half[track]) * speed[track] / SECOND)
    # Persistent shadow component plus a fresh fade on each report.
    shadow = rng.normal(size=n)[track] * 4 + rng.normal(size=len(track)) * 3
    return start, half, a, track, elapsed, times, channel, distance, shadow


def interference(times, channel, level):
    """Find same-channel contention and opposite-channel power in the same slot.

    Return additional previous-slot maximum for the slow recovery stress.
    Same-channel ties erase all affected reports on both receivers.
    """
    keys = 2 * times + channel
    unique, index, counts = np.unique(keys, return_inverse=True, return_counts=True)
    peak = np.full(len(unique) + 1, -np.inf)
    np.maximum.at(peak, index, level)

    def lookup(want):
        pos = np.searchsorted(unique, want)
        return np.where(np.r_[unique, 0][pos] == want, peak[pos], -np.inf)

    cross = lookup(keys ^ 1)
    previous = np.maximum(lookup(2 * times - 2), lookup(2 * times - 1))
    return counts[index] == 1, cross - level, previous - level


def metrics(track, elapsed, heard, half, targets):
    """Per transit first/second report times, and seconds without a fix aged <=60 s."""
    ids = track[heard]
    t = elapsed[heard] / SECOND
    first = np.full(len(half), np.inf)
    second = first.copy()
    np.minimum.at(first, ids, t)
    later = t > first[ids]
    np.minimum.at(second, ids[later], t[later])
    end = 2 * half / SECOND
    next_time = np.where(ids == np.roll(ids, -1), np.roll(t, -1), end[ids])
    if len(ids):
        next_time[-1] = end[ids[-1]]
    stale = np.maximum(0, np.minimum(first, end) - 60) + np.bincount(
        ids, weights=np.maximum(0, next_time - t - 60), minlength=len(end)
    )
    return first[targets], second[targets], stale[targets]


def batch(
    seed, rates, speeds, minimum, exponent, curves, noise, edge=18, anchored=False
):
    """Pair receiver outcomes on identical positions, slots, fading and random draws.

    Edge sets the no-fade Eb/N0 of a 2 W craft at 10 km. Relative received
    dB includes the 12.5 W Class A advantage. Reuse the measured 18 dB
    retention ratios at every link margin as a separability assumption.
    """
    rng = np.random.default_rng(seed)
    start, half, a, track, elapsed, times, ch, d, shadow = schedule(
        rng, rates, speeds, minimum
    )
    targets = (start >= 0) & (start < DAY)
    if not targets.any():
        return Counter()
    own = targets[track]
    eb = (
        edge
        + 10 * exponent * np.log10(RADIUS / d)
        + a[track] * 10 * np.log10(12.5 / 2)
        + shadow
    )
    # A persistent opposite-bank Class A transmitter, excluded from the
    # moving-target denominator. Its independent RNG keeps the transits paired.
    if anchored:
        fixed = np.random.default_rng(seed + 1000000)
        period = 3 * MINUTE
        tx = np.arange(times.min() + fixed.integers(period), times.max() + 1, period)
        channels = (np.arange(len(tx)) + fixed.integers(2)) % 2
        anchor_eb = (
            edge
            + 10 * exponent * np.log10(RADIUS / 50)
            + 10 * np.log10(12.5 / 2)
            + fixed.normal() * 4
            + fixed.normal(size=len(tx)) * 3
        )
        free, gap, previous = (
            x[: len(track)]
            for x in interference(
                np.r_[times, tx], np.r_[ch, channels], np.r_[eb, anchor_eb]
            )
        )
    else:
        free, gap, previous = interference(times, ch, eb)
    u, v = rng.random((2, len(track)))

    def detect(margin):
        return free & (u < np.interp(margin, [6, 12, 16, 18], [0, *noise]))

    def retain(delta):
        return v < np.where(
            ch == 0,
            np.interp(delta, GAPS, curves[0]),
            np.interp(delta, GAPS, curves[1]),
        )

    dual = detect(eb)
    keep = retain(gap)
    lean = dual & keep
    # Snapshot proxy: compare the strongest observed transmission in
    # each 10 s bin. This counts potential imbalance even without overlap.
    bins = times // 375
    _, pos = np.unique(bins, return_inverse=True)
    highest = np.full(len(times), -np.inf)
    np.maximum.at(highest, pos, eb)
    potential = own & (highest[pos] - eb >= 60)
    severe = own & (gap >= 60)
    affected = np.unique(track[severe])
    result = Counter(
        transits=int(targets.sum()),
        class_a=int(a[targets].sum()),
        potential=int(potential.sum()),
        reports=int(own.sum()),
        same=int((own & ~free).sum()),
        opposite=int((own & np.isfinite(gap)).sum()),
        severe=int(severe.sum()),
        exposed=len(affected),
        severe_lost=int((severe & dual & ~lean).sum()),
        near_severe=int((severe & (d <= 2000)).sum()),
        near_reports=int((own & (d <= 2000)).sum()),
        watch_seconds=float(2 * half[targets].sum() / SECOND),
    )
    for low, high in zip([0, 40, 50, 55, 60], [40, 50, 55, 60, np.inf]):
        result[f"lost_{low}"] = int(
            (own & dual & ~lean & (gap >= low) & (gap < high)).sum()
        )
    for name, heard in [
        ("dual", dual),
        ("lean", lean),
        ("slow", lean & retain(previous)),
        ("deaf", detect(eb - 3) & keep),
        ("blackout", dual & ~np.isfinite(gap)),
    ]:
        first, second, stale = metrics(track, elapsed, heard, half, targets)
        close = own & heard & (d <= 2000)
        seen_near = np.unique(track[close])
        if name == "dual":
            baseline = first, second, stale
        f0, s0, t0 = baseline
        lost = own & dual & ~heard
        result.update(
            {
                name + "_" + key: float(value)
                for key, value in dict(
                    missed_near=targets.sum() - len(seen_near),
                    received=(heard & own).sum(),
                    lost=lost.sum(),
                    near_lost=(lost & (d <= 2000)).sum(),
                    affected=len(np.unique(track[lost])),
                    delayed=(first > f0).sum(),
                    missed=np.isinf(first).sum(),
                    late=(first > 60).sum(),
                    unconfirmed=(second > 60).sum(),
                    extra_late=((first > 60) & (f0 <= 60)).sum(),
                    extra_unconfirmed=((second > 60) & (s0 <= 60)).sum(),
                    stale=stale.sum(),
                    extra_stale=(stale - t0).sum(),
                    longer_gaps=(stale > t0 + 1e-6).sum(),
                ).items()
            }
        )
    return result


def main():
    """Save per-scenario raw counts and independent 24-hour cohort dispersion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--river-only", action="store_true")
    parser.add_argument("--days", type=int, default=1000)
    args = parser.parse_args()
    if args.prepare:
        prepare()
        return
    if args.days < 1:
        parser.error("days must be positive")
    inputs, curves, noise = calibration()
    rates = np.array(inputs[3:8])
    speeds = inputs[8:]
    # Compare approximate regional commercial scale with higher loads.
    river = rates * [2.5, 0.25, 0.25, 0.25, 1]
    busy = rates * [10, 1, 1, 1, 4]
    runs = {}
    for name, flow, minimum, exponent in [
        ("river", river, 100, 3),
        ("anchored", river, 100, 3),
        ("open", river, 100, 2),
        ("close", river, 25, 3.5),
        ("busy", busy, 50, 3),
        ("congested", busy * 4, 25, 3.5),
    ]:
        if args.river_only and name != "river":
            continue
        rows = [
            batch(
                824000 + i,
                flow,
                speeds,
                minimum,
                exponent,
                curves,
                noise,
                anchored=name == "anchored",
            )
            for i in range(args.days)
        ]
        totals = Counter()
        for row in rows:
            totals.update(row)
        runs[name] = dict(
            per_hour=flow.tolist(),
            min_cpa_m=minimum,
            path_exponent=exponent,
            counts=totals,
            severe_per_cohort=[r["severe"] for r in rows],
            lost_per_cohort=[r["lean_lost"] for r in rows],
        )
        print(
            name,
            totals["transits"],
            totals["reports"],
            totals["severe"],
            totals["lean_lost"],
            totals["lean_delayed"],
            totals["lean_extra_stale"],
            flush=True,
        )
        result = dict(
            revision=REVISION,
            driver=digest(HERE),
            inputs=digest(INPUT),
            replay=digest(WORK / "validation.json"),
            numpy=np.__version__,
            days=args.days,
            seed_start=824000,
            noise=noise,
            retention=curves,
            scenarios=runs,
        )
        suffix = "-river" if args.river_only else ""
        (WORK / f"traffic-{args.days}{suffix}.json").write_text(
            json.dumps(result, indent=2) + "\n"
        )


if __name__ == "__main__":
    main()
