"""Independent H1 probes for the return decision, never scored as missions."""

from tools.boat_analysis import sailing_loop as loop
from . import passage


def reciprocal(reach, end, elapsed_ms, forecast=False):
    """Rotate geographic queries into the original package, preserving UTC and expiry."""
    dt = elapsed_ms / 1000
    p = reach["policy"]
    return reach | dict(
        policy=p
        | dict(
            home_from=end,
            flow=[-x for x in p["flow"]],
            start=p["start"] + elapsed_ms // 1000,
            duration=p["duration"] - dt,
        ),
        truth=[]
        if forecast
        else [[end - u, -v, end - x, -y, z, k] for x, y, u, v, z, k in reach["truth"]],
        actual_stage=reach["actual_stage"] - dt * reach["actual_fall"] / 3600,
        levels=[
            [max(0, t - elapsed_ms), l]
            for t, l in reach["levels"]
            if not forecast or t <= elapsed_ms
        ],
    )


def predict(binary, batch, index, t, out, name, returning):
    """Run one ensemble per distinct reciprocal course at the block's resolution.

    The simulations are planning probes at the nominal pack state. Do not
    reveal the mission seed or inject future failures into the forecast.
    Repeat the calculation at the next decision with new weather draws.
    """
    cases = {}
    targets = []
    for label, j in index:
        if label != "approach":
            continue
        s = j["scenario"]
        course = s if returning else passage.home_course(s, t)
        key = (
            f"{s['name']}/{j['seed']}" if returning and "integrated" in j else s["name"]
        )
        if "reach" in j:
            key += f"/chart/{j['seed']}/{j['reach']['checksum']}"
            r = j["reach"]
            # No future messages or truth in the headway forecast.
            chart = r | dict(
                truth=[], levels=[pair for pair in r["levels"] if pair[0] == 0]
            )
            j = j | dict(
                reach=chart if returning else reciprocal(chart, s["end"], 0, True)
            )
        cases.setdefault(key, (course, j))
        targets.append(
            (
                key,
                s["name"],
                j["seed"],
                j["arrival"][1] if returning else 0,
                s["seconds"],
            )
        )
    jobs = []
    count = int(t["forecastCount"])
    for course, j in cases.values():
        planned = course | dict(fault="None", actor=None)
        if "integrated" in j:
            # Screen the installed boat with no forecast charging, hidden
            # contacts, future disturbances or hypothetical hull damage.
            profile = j["integrated"] | dict(events=[], irradiance=0, replay=None)
            if "carry" in profile:
                profile["carry"] = profile["carry"] | dict(steering_m3=0)
            j = {k: v for k, v in j.items() if k != "traffic"} | dict(
                trace=False,
                integrated=profile,
                ingress=j["ingress"]
                | dict(initial_m3=0, opening_mm2=0, transfer_mm2=0, detector="Normal"),
            )
        seconds = planned["seconds"]
        for k in range(count):
            jobs.append(
                {key: v for key, v in j.items() if key != "arrival"}
                | dict(
                    seed=(14501 if returning else 12501) + k,
                    scenario=planned,
                    survey=j["survey"] | dict(home=True),
                    leg=dict(
                        start_wh=batch["config"]["initial"],
                        return_wh=0.0,
                        segment_wh=t["planningPackW"] * seconds / 3600,
                        valid_ms=1000 * seconds,
                        permitted=True,
                    ),
                )
            )
    if not jobs:
        return {}
    probe = batch | dict(jobs=jobs, workers=8)
    results = loop.execute(binary, probe)
    forecasts = {}
    for i, (key, (course, _)) in enumerate(cases.items()):
        metrics = [r["metrics"] for r in results[i * count : (i + 1) * count]]
        # Use attained displacement. Crossing the finish radius does not
        # imply the whole nominal distance was covered in the measured time.
        speeds = [
            1000 * m["position"][0] / m["time_ms"]
            if m["terminal"] == "finish"
            and not m["collision"]
            and not m["entered_exclusion"]
            and m["time_ms"] > 0
            else None
            for m in metrics
        ]
        forecasts[key] = dict(
            course=course, speeds=speeds, terminal=[m["terminal"] for m in metrics]
        )
    loop.write(out / (name + "-forecast.json"), dict(ensembles=forecasts, probes=probe))
    return {
        (scenario, seed): forecasts[key]
        | dict(captured=now, expires=now + 1000 * seconds)
        for key, scenario, seed, now, seconds in targets
    }
