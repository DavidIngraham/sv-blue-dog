"""SC-006 leg release and reciprocal H1 trials. No hardware command path."""

from math import isfinite, pi
from tools.boat_analysis.model.runtime import scalar_calculation
from tools.boat_analysis.science import science_model


def settings():
    """Read screening assumptions once from the current SC-01 configuration."""
    model = science_model()
    return {
        k: model.eval("BlueDogScienceHull::passageTrial." + k)
        for k in (
            "beatEaseRad",
            "endpointEaseRad",
            "forecastCount",
            "progressFactor",
            "challengeCurrentMps",
            "planningPackW",
            "homeLimitS",
            "lowMarginWh",
            "assumedReady",
        )
    }


def authorize(
    model,
    *,
    ready,
    now,
    captured,
    expires,
    duration,
    start,
    segment,
    home,
    reserve,
    finite=True,
):
    """Evaluate one fresh snapshot for one segment. Times are simulation ms, energy Wh.

    Ready contains reach, watch, recovery, health and operator indications in
    AdmitSortie order. A release may cover only its declared lifetime.
    """
    if (
        not isinstance(ready, (tuple, list))
        or len(ready) != 5
        or not all(type(x) is bool for x in ready)
    ):
        return False
    if not all(type(t) is int for t in (now, captured, expires, duration)) or not (
        0 <= captured <= now and duration > 0 and now + duration <= expires
    ):
        return False
    energy = [start, segment, home, reserve]
    if not all(type(x) in (float, int) and isfinite(x) for x in energy):
        return False
    return bool(
        scalar_calculation(
            model,
            "BlueDogScience::AdmitSortie",
            arguments=[*ready, finite is True, *energy],
        )
    )


def pilots(index, t, approach=False):
    """Retain the seven paired arms and add the upwind interval to selective."""
    for label, j in index:
        yield label, j
        if label == "selective":
            yield (
                "passage",
                j | dict(survey=j["survey"] | dict(beatEaseRad=t["beatEaseRad"])),
            )
            if approach:
                yield (
                    "approach",
                    j
                    | dict(
                        survey=j["survey"]
                        | dict(
                            beatEaseRad=t["beatEaseRad"],
                            approach=True,
                            endpointEaseRad=t["endpointEaseRad"],
                        )
                    ),
                )


def home_course(s, t):
    """Rotate both wave systems and the air and water vectors into the home frame."""
    sea = s["jonswap"]
    swell = sea["swell"]
    reverse = dict(
        s,
        wind=[-x for x in s["wind"]],
        current=[-x for x in s["current"]],
        direction=s["direction"] + pi,
        seconds=int(t["homeLimitS"]),
        jonswap=sea
        | dict(
            swell=(swell | dict(direction=swell["direction"] + pi)) if swell else None
        ),
    )
    if s["name"] == "jibe":
        reverse.update(heading=1.04, launch_trim=-0.7)
    elif s["name"] in ("beat", "upwind"):
        reverse.update(heading=-0.92, launch_trim=1.15)
    else:
        reverse.update(launch_trim=-s["launch_trim"])
    return reverse


def bound(model, course, forecast, t):
    """Screen a matching forecast of ground speed, including turns and drift."""
    if not forecast or forecast.get("course") != course:
        return False
    speeds = forecast.get("speeds", [])
    if len(speeds) != t["forecastCount"] or not all(
        type(v) in (int, float) and isfinite(v) and v > 0 for v in speeds
    ):
        return False
    progress = min(speeds) * t["progressFactor"]
    hours = scalar_calculation(
        model, "BlueDogSciencePassage::LegHours", arguments=[course["end"], progress]
    )
    return 0 < hours * 3600 <= t["homeLimitS"]


def release(index, c, t, *, returning=False, forecasts=None, geographic=None):
    """Bind fresh per-job authority before dispatch. Store rejected inputs too."""
    model = science_model()
    accepted = []
    log = []
    for label, j in index:
        s = j["scenario"]
        chart = (geographic or {}).get(id(j))
        duration = 1000 * s["seconds"]
        watts = t["planningPackW"]
        start = c["initial"]
        now = 0
        if returning:
            start, now = j["arrival"]
            j = {k: v for k, v in j.items() if k != "arrival"}
        elif s["fault"] == "Reserve":
            start = c["reserve"] + t["lowMarginWh"]
        inputs = dict(
            ready=[t["assumedReady"]] * 5,
            now=now,
            captured=now,
            expires=now + duration,
            duration=duration,
            start=start,
            segment=watts * s["seconds"] / 3600,
            home=0.0 if returning else watts * t["homeLimitS"] / 3600,
            reserve=c["reserve"],
        )
        if "integrated" in j:
            # Only present observations enter this decision. Future faults
            # remain in the scenario, invisible to the planning probes.
            active = {e["fault"] for e in j["integrated"]["events"] if e["start"] == 0}
            for i, faults in enumerate(
                (
                    {"Weather"},
                    {"Watch"},
                    {"Recovery"},
                    {
                        "Host",
                        "Nav",
                        "Mast",
                        "Axis",
                        "Short",
                        "Receiver",
                        "Brake",
                        "Jam",
                    },
                    {"Link"},
                )
            ):
                if faults & active:
                    inputs["ready"][i] = False
        if j.get("survey", {}).get("approach"):
            course = s if returning else home_course(s, t)
            forecast = (forecasts or {}).get((s["name"], j["seed"]))
            inputs["finite"] = bool(
                forecast
                and forecast.get("captured") == now
                and forecast.get("expires", 0) >= now + duration
                and bound(model, course, forecast, t)
            )
        if "reach" in j:
            if not chart or not chart["permitted"]:
                inputs["ready"][0] = False
            else:
                inputs["home"] = max(inputs["home"], chart["decision"]["return_wh"])
                inputs["segment"] = max(
                    inputs["segment"], chart["decision"]["outward_wh"]
                )
        ok = authorize(model, **inputs)
        log.append(
            dict(
                pilot=label,
                seed=j["seed"],
                course=s["name"],
                inputs=inputs,
                permitted=ok,
            )
        )
        if ok:
            accepted.append(
                (
                    label,
                    j
                    | dict(
                        leg=dict(
                            start_wh=start,
                            return_wh=inputs["home"],
                            segment_wh=inputs["segment"],
                            permitted=ok,
                            valid_ms=duration,
                        )
                    ),
                )
            )
    return accepted, log


def reciprocal(index, results, t):
    """Restart in a frame pointing home. Carry pack Wh and elapsed time only.

    Rotate the environmental vectors and both wave systems through pi. Use a
    separate realization and matched initial tack for the reciprocal course.
    No home leg for a failed outward pass. No science credit on the way back.
    """
    for (label, j), row in zip(index, results, strict=True):
        m = row["metrics"]
        if m["terminal"] != "finish":
            continue
        s = j["scenario"]
        reverse = home_course(s, t)
        if j.get("survey", {}).get("approach"):
            j = j | dict(survey=j["survey"] | dict(home=True))
        yield (
            label,
            j
            | dict(
                scenario=reverse,
                seed=j["seed"] + 2000,
                arrival=(j["leg"]["start_wh"] - m["used_wh"], m["time_ms"]),
            ),
        )
