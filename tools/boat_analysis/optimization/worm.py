"""Screen worm-driven wing assemblies with the sailing simulator's shaft solver.

The bench and duty replays rank designs for coupled virtual trials only.
Input torques are signed about the wing spindle. Energy is measured where
the complete wing assembly connects to the vessel equipment bus.
"""

import itertools
import json
import math

from .. import sailing_loop as loop


def extract(records):
    """Return complete uniform-step reference duties and their wing travel in rad.

    A duty contains one [command, applied moment, enabled, seized] row per
    plant interval. Decimated displays are not a substitute for the raw shaft
    history. A censored command stream could make any design look efficient.
    """
    duties, travel = [], []
    for r in records:
        m, j = r["metrics"], r["job"]
        d = m["worm_duty"]
        if (
            d["stepMs"] != j["step_ms"]
            or d["stepMs"] * len(d["samples"]) != m["time_ms"]
            or not math.isfinite(d["initialRad"])
            or not all(
                len(s) == 4
                and all(math.isfinite(v) for v in s)
                and s[2] in (0, 1)
                and s[3] in (0, 1)
                for s in d["samples"]
            )
        ):
            raise ValueError("Incomplete or invalid worm reference duty")
        duties.append(d)
        travel.append(m["power"]["wing_rad"])
    if not travel or min(travel) <= 0:
        raise ValueError("Expected moving wing duties")
    return duties, travel


def _finite(v):
    if isinstance(v, dict):
        return all(map(_finite, v.values()))
    if isinstance(v, list):
        return all(map(_finite, v))
    return not isinstance(v, float) or math.isfinite(v)


def evaluate(binary, profiles, workers, duties=()):
    """Run the native loaded bench and optional open-loop replays in input order."""
    if not profiles or not 1 <= workers <= 32:
        raise ValueError("Empty drive search or invalid worker count")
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
    if len(result) != len(profiles) or not _finite(result):
        raise ValueError("Missing or invalid worm solver result")
    for p, r in zip(profiles, result, strict=True):
        if len(r["runs"]) != len(duties) or not math.isclose(
            r["dyno"]["standbyW"], p["standbyW"]
        ):
            raise ValueError("Unexpected drive or replay count")
        for sample, duty in zip(r["runs"], duties, strict=True):
            if not math.isclose(
                sample["elapsedS"] * 1000, len(duty["samples"]) * duty["stepMs"]
            ):
                raise ValueError("Incomplete worm drive replay")
            check_run(sample)
    return result


def check_run(run):
    """Reject inconsistent bus integrals and impossible interval statistics."""
    if not (
        _finite(run)
        and run["elapsedS"] > 0
        and run["peakW"] + 1e-8 >= run["meanW"] >= 0
        and math.isclose(
            run["meanW"] * run["elapsedS"], run["busWh"] * 3600, abs_tol=1e-7
        )
        and math.isclose(
            run["busWh"],
            math.fsum(
                run[key]
                for key in (
                    "mechanicalWh",
                    "gearLossWh",
                    "copperWh",
                    "inverterWh",
                    "driverWh",
                    "wakeWh",
                    "magneticWh",
                )
            ),
            abs_tol=1e-8,
        )
        and math.isclose(
            run["elapsedS"],
            math.fsum(
                run[key] for key in ("sleepS", "wakingS", "activeS", "disabledS")
            ),
            abs_tol=1e-8,
        )
        and run["peakErrorRad"] + 1e-8 >= run["rmsErrorRad"] >= 0
        and run["travelRad"] >= 0
        and 0 <= run["sleepS"] <= run["elapsedS"] + 1e-7
        and type(run["tripped"]) is bool
    ):
        raise ValueError("Inconsistent worm energy or tracking measurements")


def pool(runs):
    """Aggregate one cohort by elapsed time, counting trips per voyage."""
    if not runs:
        raise ValueError("Expected a nonempty worm cohort")
    for r in runs:
        check_run(r)

    def total(name):
        return math.fsum(r[name] for r in runs)

    seconds = total("elapsedS")
    return dict(
        seconds=seconds,
        meanW=3600 * total("busWh") / seconds,
        rmsErrorRad=math.sqrt(
            math.fsum(r["rmsErrorRad"] ** 2 * r["elapsedS"] for r in runs) / seconds
        ),
        trips=sum(r["tripped"] for r in runs),
        sleepFraction=total("sleepS") / seconds,
        activeFraction=total("activeS") / seconds,
        **{
            k: total(k)
            for k in (
                "travelRad",
                "wakes",
                "stallS",
                "busWh",
                "copperWh",
                "mechanicalWh",
                "gearLossWh",
                "driverWh",
                "inverterWh",
                "wakeWh",
                "magneticWh",
                "brakeWh",
                "motorDragWh",
                "shaftFrictionWh",
                "opposingLoadWh",
                "assistingLoadWh",
                "voltageLimitedS",
                "currentLimitedS",
                "torqueLimitedS",
                "disabledS",
            )
        },
        **{
            k: max(r[k] for r in runs)
            for k in (
                "peakW",
                "peakA",
                "peakC",
                "peakRateRadS",
                "peakTorqueNm",
                "peakDemandNm",
                "peakLoadNm",
                "peakErrorRad",
                "holdSlipRad",
            )
        },
    )


def candidates(profiles, search):
    """Enumerate the native integer transmission grid without aliasing tooth layouts.

    The lead uses the worm diameter quotient at the pitch circle. Distinct
    tooth pairs may imply the same total reduction. Retain their identities
    but solve each indistinguishable transfer function only once.
    """
    axes = ("teeth", "starts", "quotients", "preRatios")
    sets = [
        search[k] if isinstance(search[k], (list, tuple)) else [search[k]] for k in axes
    ]
    for (motor, p), teeth, starts, q, pre in itertools.product(profiles.items(), *sets):
        if (
            not all(
                type(n) in (int, float) and int(n) == n and n > 0
                for n in (teeth, starts, pre)
            )
            or q <= 0
        ):
            raise ValueError("Invalid tooth count, starts, pre-reduction or quotient")
        yield (
            dict(motor=motor, teeth=teeth, starts=starts, quotient=q, preRatio=pre),
            p | dict(ratio=teeth * pre / starts, leadRad=math.atan(starts / q)),
        )


def bench_flags(dyno, limits):
    """Keep the motor-only loaded bench separate from the installed torque limiter."""
    return dict(
        speed=dyno["speedRadS"] >= limits["rate"],
        standby=dyno["standbyW"] < limits["standbyW"],
        lock=dyno["locked"],
        noTrip=not dyno["tripped"],
        rise=dyno["riseOK"],
    )


def _energy_rank(entry):
    a, b = entry["ordinary"], entry["upwind"]
    return (max(a["meanW"], b["meanW"]), a["meanW"], a["rmsErrorRad"], a["peakA"])


def replay_rank(entry):
    """Order replay evidence without offsetting missed motion by low watts."""
    return (
        not all(entry["benchFlags"].values()),
        entry["ordinary"]["trips"],
        not entry["trackingOK"],
        *(_energy_rank(entry)),
    )


def _screen(entry, runs, travel, upwind, limits):
    ordinary = pool(runs)
    beat = pool([r for r, k in zip(runs, upwind, strict=True) if k])
    ratio = ordinary["travelRad"] / math.fsum(travel)
    error = ordinary["rmsErrorRad"]
    return entry | dict(
        ordinary=ordinary,
        upwind=beat,
        travelFraction=ratio,
        minDutyTravelFraction=min(
            r["travelRad"] / t for r, t in zip(runs, travel, strict=True)
        ),
        trackingOK=error <= limits["maxRmsRad"]
        and ratio >= limits["minTravelFraction"],
    )


def search(binary, profiles, limits, records, upwind, workers):
    """Screen reductions once, then replay sleep/wake variants on full histories.

    Keep all bench passes. For a motor with no bench pass retain its fastest
    untripped self-locking option as a diagnostic. An unsupported configuration
    cannot acquire a passing status through this fallback. No held-out data
    are accepted at this interface.
    """
    duties, travel = extract(records)
    if len(upwind) != len(duties) or not any(upwind):
        raise ValueError("Missing upwind replay cohort")
    catalog = {}
    for geometry, p in candidates(profiles, limits):
        key = json.dumps(p, sort_keys=True, allow_nan=False)
        catalog.setdefault(key, dict(profile=p, designs=[]))["designs"].append(geometry)
    hardware = list(catalog.values())
    bench = evaluate(binary, [a["profile"] for a in hardware], workers)
    for a, b in zip(hardware, bench, strict=True):
        d = b["dyno"]
        a.update(dyno=d, benchFlags=bench_flags(d, limits))
    keep = [a for a in hardware if all(a["benchFlags"].values())]
    for motor in profiles:
        same = [a for a in hardware if a["designs"][0]["motor"] == motor]
        if same and not any(a in keep for a in same):
            keep.append(
                max(
                    same,
                    key=lambda a: (
                        a["dyno"]["locked"],
                        not a["dyno"]["tripped"],
                        a["dyno"]["speedRadS"],
                    ),
                )
            )
    variants = []
    for a, sleep, wake in itertools.product(
        keep, limits["sleepMs"], limits["wakeBandRad"]
    ):
        p = a["profile"] | dict(sleepMs=sleep, wakeBandRad=wake)
        if wake > p["holdBandRad"]:
            variants.append(
                dict(profile=p, designs=a["designs"], benchFlags=a["benchFlags"])
            )
    if not variants:
        raise ValueError("No replayable sleep/wake settings")
    replay = []
    for offset in range(0, len(variants), 96):
        chunk = variants[offset : offset + 96]
        result = evaluate(binary, [a["profile"] for a in chunk], workers, duties)
        for a, b in zip(chunk, result, strict=True):
            d = b["dyno"]
            a.update(dyno=d, benchFlags=bench_flags(d, limits))
            replay.append(_screen(a, b["runs"], travel, upwind, limits))
        print(f"Duty replays {len(replay)}/{len(variants)}", flush=True)
    replay.sort(key=replay_rank)
    return hardware, replay


def finalists(replay):
    """Keep leaders per motor plus distinct transfer functions for coupled testing."""
    engines = {}
    families = {}
    for i, row in enumerate(replay):
        motor = row["designs"][0]["motor"]
        p = row["profile"]
        engines.setdefault(motor, i)
        families.setdefault((motor, p["ratio"], p["leadRad"]), i)
    accurate = min(
        range(len(replay)),
        key=lambda i: (
            not all(replay[i]["benchFlags"].values()),
            replay[i]["ordinary"]["trips"],
            replay[i]["ordinary"]["rmsErrorRad"],
        ),
    )
    low_lead = min(
        range(len(replay)),
        key=lambda i: (
            not all(replay[i]["benchFlags"].values()),
            replay[i]["profile"]["leadRad"],
            replay_rank(replay[i]),
        ),
    )
    return sorted(
        {accurate, low_lead}
        | set(engines.values())
        | set(list(families.values())[:4])
        | set(range(min(3, len(replay))))
    )


def stress(profile, limits):
    """Keep named uncertainty brackets separate from independent weather draws."""
    return {
        "slippery": profile
        | dict(
            frictionCoefficient=limits["lowMu"],
            staticFrictionCoefficient=limits["lowStaticMu"],
        ),
        "hot": profile
        | dict(
            frictionCoefficient=limits["highMu"],
            staticFrictionCoefficient=limits["highStaticMu"],
            ambientC=limits["highAmbientC"],
            railV=limits["lowRailV"],
        ),
        "inertia": profile
        | dict(wingInertiaKgM2=profile["wingInertiaKgM2"] * limits["inertiaFactor"]),
        "powered": profile | dict(standbyW=limits["highStandbyW"]),
        "halfStep": profile | dict(innerMs=profile["innerMs"] / 2),
    }
