"""Compare measured-in-simulation loads on the shared W105 ship-control path.

A time-resolved V2 meter observes the same controller and physical trajectory
as the retained V1 budget. A separate scalar profile changes electrical demand
without changing the modeled actuator mechanics. Crossing trials are only a
guard on command changes, never part of the traffic-free power comparison.
"""

import argparse
from collections import Counter
import math
from pathlib import Path
from time import monotonic

from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values

from . import avoidance_challenge as traffic
from . import mems_navigation as previous

# Reference metering on the same current controller, then control changes on
# common hardware. Sensitivities isolate components on a preselected policy.
ARMS = {
    "fixed": (None, None),
    "reference": ("nominal", None),
    "damped": ("nominal", "damped"),
    "adaptive": ("nominal", "adaptive"),
    "lowCycles": ("lowCycles", "adaptive"),
    "highCycles": ("highCycles", "adaptive"),
    "fast": ("fast", "adaptive"),
    "rails": ("rails", "adaptive"),
    "motors": ("motors", "adaptive"),
    "efficient": ("efficient", "adaptive"),
    "efficientFast": ("efficientFast", "adaptive"),
    "adverse": ("adverse", "adaptive"),
    "gearmotor": ("gearmotor", "adaptive"),
    "referenceEfficient": ("efficient", None),
    "referenceGearmotor": ("gearmotor", None),
}
CONTROL = ("reference", "damped", "adaptive")
STATE = ("mcu", "imu", "mag", "gnss", "wind", "idle")
OTHER = (
    "support_residual",
    "attitude_residual",
    "allocation_margin",
    "retained",
    "payload",
    "solar_support",
    "safety_floor",
)
AXES = ("wing", "rudder")


def schedule(workers, small=False):
    """Resolve the native W105 experiment, including mirrors, coefficients and held-out seeds."""
    p = analysis_values(nav.POWER_SENSITIVITY)
    profiles = nav.power_profiles()
    first = p["firstSeed"]
    draws = dict(ordinary=p["ordinaryDraws"], traffic=1, fault=p["faultDraws"])
    if small:
        first += 1000
        draws = dict.fromkeys(draws, 1)
    binding, batch, sources = previous.schedule(workers, draws, first)
    if binding["candidate"]["candidateId"] != "NR-01-W105":
        raise ValueError("Wrong installation")
    swell = loop.sea_state(loop.spectrum(), True)
    indexes, jobs = [], []
    for src in sources:
        block, case = src["block"], src["case"]
        if block == "ordinary" and case == "crossing":
            continue
        job = batch["jobs"][src["candidate"]]
        if (
            job["navigation"] != "mems"
            or job["policy"] != "economy"
            or job["power"]["solar"]
        ):
            raise ValueError("Expected the undocked, unassisted W105 power case")
        cases = [(case, job["scenario"])]
        if block == "ordinary" and case == "beat":
            cases.append(("beatSwell", job["scenario"] | dict(jonswap=swell)))
        for label, scene in cases:
            if block != "traffic":
                if scene["actor"] is not None:
                    raise ValueError("Unexpected traffic in control study")
                scene = scene | dict(false_alarm=0.0)
            template = job | dict(
                scenario=scene, estimators=dict.fromkeys(nav.ESTIMATORS, "baseline")
            )
            arms = {}
            for arm in CONTROL if block == "traffic" else ARMS:
                budget, policy = ARMS[arm]
                j = template.copy()
                if budget:
                    j["dynamic_power"] = profiles[budget]
                if policy:
                    j["low_power_control"] = policy
                arms[arm] = len(jobs)
                jobs.append(j)
            indexes.append(
                dict(
                    case=label,
                    block=block,
                    seed=job["seed"],
                    heading=scene["heading"],
                    stress=job["section"]["stress"],
                    arms=arms,
                )
            )
    return binding, batch | dict(jobs=jobs), indexes


def _equal(a, b, field):
    if not math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-8):
        raise ValueError(f"Unreconciled {field}: {a} vs {b}")


def verify_meter(row):
    """Cross-check interval energy, activity, simultaneous peak and allocations for one voyage."""
    m = row["metrics"]
    d = m["dynamic_power"]
    t = m["time_ms"] / 1000
    w = d["wh"]
    _equal(t, d["elapsed_s"], "duration")
    for k, v in w.items():
        # The watts field is the last interval. Derive means only from energy.
        average = v * 3600 / t
        if (
            d["peak"][k] + 1e-8 < max(average, d["watts"][k])
            or (v < 0 and k != "battery")
            or not all(math.isfinite(x) for x in (d["peak"][k], d["watts"][k], average))
        ):
            raise ValueError("Invalid component integral or peak")
    for k, parts in [
        ("drives", AXES),
        ("state", STATE),
        ("scoped", ("drives", "state")),
        ("bus", ("scoped", *OTHER)),
    ]:
        _equal(w[k], sum(w[p] for p in parts), k)
    for axis in AXES:
        a = d[axis]
        _equal(
            a["mechanical_wh"],
            a["free_wh"] + a["friction_wh"] + a["opposed_wh"],
            axis + " motoring work",
        )
        _equal(
            w[axis],
            sum(
                a[k + "_wh"]
                for k in ("mechanical", "gear_loss", "copper", "conversion", "driver")
            ),
            axis,
        )
        _equal(t, a["enabled_s"] + a["disabled_s"], axis + " time")
    for k in (*AXES, "bus", "battery", "payload"):
        _equal(w[k], m["power"]["wh"][k], "retained " + k)
    e = row["job"]["dynamic_power"]["electronics"]
    a = d["activity"]
    cycles = (
        a["grants"] * e["cyclesBase"]
        + a["imu"] * e["cyclesImu"]
        + a["replay_imu"] * e["cyclesReplay"]
        + a["gnss"] * e["cyclesGnss"]
        + a["mag"] * e["cyclesMag"]
        + a["planning"] * e["cyclesPlan"]
        + a["control"] * e["cyclesControl"]
        + (a["grants"] - a["control"]) * e["cyclesQuiet"]
        + (a["status"] + a["wind"] + a["scans"]) * e["cyclesPacket"]
    )
    _equal(cycles, a["cycles"], "estimated cycles")
    _equal(t, a["busy_s"] + a["sleep_s"], "MCU occupancy")
    _equal(a["busy_s"] + a["pending_s"], cycles / (e["clockMHz"] * 1e6), "pending work")
    _equal(min(t, e["gnssAcqS"]), d["gnss_acq_s"], "acquisition power interval")
    if d["bridge_error_w"] > 1e-8:
        raise ValueError("Bus residual")


def _physical(m):
    return {
        k: v
        for k, v in m.items()
        if k not in ("power", "dynamic_power", "duties", "reserve_margin_wh", "used_wh")
    }


def verify(batch, rows, index):
    """Any electrical-only change must leave the actual voyage and sample timing intact."""
    wing._check_rows(rows, batch)
    counts = Counter()
    for p in index:
        for arm, i in p["arms"].items():
            if arm != "fixed":
                verify_meter(rows[i])
            if arm not in CONTROL:
                parent = "reference" if ARMS[arm][1] is None else "adaptive"
                r = rows[p["arms"][parent]]
                if _physical(rows[i]["metrics"]) != _physical(r["metrics"]):
                    raise ValueError(
                        f"Unexpected physical divergence for {arm}, job {i}"
                    )
                counts[arm] += 1
    return dict(counts)


def _ratio(a, b):
    return a / b if b else None


def mission(metrics, ref):
    """Score sampling and completion separately, preserving matched losses and full outages."""
    full = [r["cells"] == r["total_cells"] for r in metrics]
    successful = [r["terminal"] == "finish" for r in metrics]
    pairs = list(zip(metrics, ref, strict=True))
    return dict(
        n=len(metrics),
        seconds=math.fsum(r["time_ms"] for r in metrics) / 1000,
        terminals=dict(Counter(r["terminal"] for r in metrics)),
        withTack=sum(r["tacks"] > 0 for r in metrics),
        finished=sum(successful),
        allCells=sum(full),
        coveredFinishes=sum(
            good and done for good, done in zip(full, successful, strict=True)
        ),
        eligible=sum(r["eligible"] for r in metrics),
        attempts=sum(r["attempts"] for r in metrics),
        lost=sum(
            len(set(b["eligible_cells"]) - set(r["eligible_cells"])) for r, b in pairs
        ),
        gained=sum(
            len(set(r["eligible_cells"]) - set(b["eligible_cells"])) for r, b in pairs
        ),
        lostFinishes=sum(
            b["terminal"] == "finish" and r["terminal"] != "finish" for r, b in pairs
        ),
        longerGaps=sum(r["longest_gap_ms"] > b["longest_gap_ms"] for r, b in pairs),
        maxGapS=max(r["longest_gap_ms"] for r in metrics) / 1000,
        meanLongestGapS=math.fsum(r["longest_gap_ms"] for r in metrics)
        / (1000 * len(metrics)),
        meanRmsCrossM=math.fsum(r["rms_cross_m"] for r in metrics) / len(metrics),
        minReserveWh=min(r["reserve_margin_wh"] for r in metrics),
        retrievals=sum(r["retrieval_requests"] for r in metrics),
        collisions=sum(r["collision"] for r in metrics),
        near=sum(r["near"] for r in metrics),
        newHazards=sum(
            any(r[k] and not b[k] for k in ("near", "collision", "entered_exclusion"))
            for r, b in pairs
        ),
        torqueViolations=sum(r["helm"]["over_torque"] for r in metrics),
        tacks=sum(r["tacks"] for r in metrics),
    )


def _totals(items):
    return {k: math.fsum(x[k] for x in items) for k in items[0]}


def _maxima(items):
    return {k: max(x[k] for x in items) for k in items[0]}


def _cost(wh, m):
    """Use all energy in the group, including aborted or unsuccessful attempts."""
    return {
        k: dict(
            perCoveredFinish=_ratio(v, m["coveredFinishes"]),
            perEligible=_ratio(v, m["eligible"]),
        )
        for k, v in wh.items()
        if k in ("scoped", "drives", "state", "bus", "battery")
    }


def _support(metrics, wh):
    """Count whole attempts with no predicted deadline, current, voltage or effort exceedance.

    This extra denominator withholds credit from nominal motion that the
    electrical screen cannot support. Each attempt still incurs its modeled
    energy. No physical qualification follows from passing this screen.
    """
    retained = []
    for m in metrics:
        d = m["dynamic_power"]
        if (
            m["helm"]["over_torque"]
            or d["activity"]["overruns"]
            or any(d[k]["limited_s"] or d[k]["above_rating_s"] for k in AXES)
        ):
            continue
        retained.append(m)
    full = sum(
        m["terminal"] == "finish" and m["cells"] == m["total_cells"] for m in retained
    )
    readings = sum(m["eligible"] for m in retained)
    return dict(
        attempts=len(retained),
        coveredFinishes=full,
        eligible=readings,
        scopedWhPerCoveredFinish=_ratio(wh["scoped"], full),
        scopedWhPerEligible=_ratio(wh["scoped"], readings),
    )


def _budget(records, m):
    dt = m["seconds"]
    metrics = [r["metrics"] for r in records]
    if "dynamic_power" not in metrics[0]:
        w = _totals([v["power"]["wh"] for v in metrics])
        w["drives"] = w["wing"] + w["rudder"]
        return dict(
            wh=w,
            watts={k: x * 3600 / dt for k, x in w.items()},
            peak=dict(bus=max(v["power"]["peak_bus_w"] for v in metrics)),
            cost=_cost(w, m),
        )
    e = records[0]["job"]["dynamic_power"]["electronics"]
    dyn = [v["dynamic_power"] for v in metrics]
    w = _totals([p["wh"] for p in dyn])
    peak = _maxima([p["peak"] for p in dyn])
    watts = {k: x * 3600 / dt for k, x in w.items()}
    a = _totals([p["activity"] for p in dyn])
    a["peak_grant_s"] = max(p["activity"]["peak_grant_s"] for p in dyn)
    a["busy_fraction"] = a["busy_s"] / dt
    a["overrun_jobs"] = sum(p["activity"]["overruns"] > 0 for p in dyn)
    # If all work finished, the incremental cost over sleep scales with cycles.
    # Keep queued work visible. The meter charges only observed busy intervals.
    delta = (
        (e["runMA"] - e["sleepMA"])
        * e["vddV"]
        / (1e3 * e["railEfficiency"] * e["clockMHz"] * 1e6 * dt)
    )
    extra = dict(
        planner=a["planning"] * e["cyclesPlan"] * delta,
        feedback=a["control"] * e["cyclesControl"] * delta,
        navigation=(
            a["imu"] * e["cyclesImu"]
            + a["replay_imu"] * e["cyclesReplay"]
            + a["mag"] * e["cyclesMag"]
            + a["gnss"] * e["cyclesGnss"]
        )
        * delta,
    )
    extra["other"] = a["cycles"] * delta - sum(extra.values())
    a["incrementOverSleepW"] = extra
    a["pending_wh"] = (
        a["pending_s"]
        * (e["runMA"] - e["sleepMA"])
        * e["vddV"]
        / (3.6e6 * e["railEfficiency"])
    )
    available = sum(p["gnss_acq_s"] for p in dyn)
    detailed = dict(
        gnssModule=(
            e["gnssTrackMA"] + (e["gnssAcqMA"] - e["gnssTrackMA"]) * available / dt
        )
        * e["gnssV"]
        / 1000,
        antennaBoard=e["gnssBoardW"],
        windSensor=e["windW"],
        windInterface=e["busW"],
        mcu=watts["mcu"] * e["railEfficiency"],
        imu=watts["imu"] * e["railEfficiency"],
        mag=watts["mag"] * e["railEfficiency"],
    )
    conversion = sum(detailed.values()) * (1 / e["railEfficiency"] - 1)
    _equal(
        watts["state"],
        sum(detailed.values()) + conversion + watts["idle"],
        "state rails",
    )
    _equal(
        e["sleepMA"] * e["vddV"] / (1e3 * e["railEfficiency"]) + sum(extra.values()),
        watts["mcu"] + 3600 * a["pending_wh"] / dt,
        "MCU work and pending cycles",
    )
    motors = {}
    for axis in AXES:
        parts = [p[axis] for p in dyn]
        motors[axis] = {
            k: (max if k.startswith("peak_") else math.fsum)(part[k] for part in parts)
            for k in parts[0]
            if k != "point" and isinstance(parts[0][k], (float, int))
        }
        motors[axis]["limitedJobs"] = sum(part["limited_s"] > 0 for part in parts)
        motors[axis]["aboveRatingJobs"] = sum(
            part["above_rating_s"] > 0 for part in parts
        )
    return dict(
        wh=w,
        watts=watts,
        peak=peak,
        cost=_cost(w, m),
        railW=detailed,
        localLossW=conversion,
        support=_support(metrics, w),
        activity=a,
        motors=motors,
        limitedJobs=sum(any(p[k]["limited_s"] > 0 for k in AXES) for p in dyn),
    )


def summarize(rows, index):
    """Retain mission denominators, per-weather brackets and torque/current support."""

    def group(pairs):
        out = {}
        ref = [rows[p["arms"]["reference"]]["metrics"] for p in pairs]
        for arm in pairs[0]["arms"]:
            records = [rows[p["arms"][arm]] for p in pairs]
            m = mission([r["metrics"] for r in records], ref)
            if pairs[0]["block"] != "traffic":
                m.update(_budget(records, m))
            out[arm] = m
        return out

    def split(pairs, key):
        return {
            str(k): group([p for p in pairs if p[key] == k])
            for k in sorted({p[key] for p in pairs})
        }

    report = {}
    for name in wing.BLOCKS:
        pairs = [p for p in index if p["block"] == name]
        by = dict(arms=group(pairs), cases=split(pairs, "case"))
        if name == "ordinary":
            by.update(
                upwind=group([p for p in pairs if p["case"] in ("beat", "beatSwell")]),
                coefficients=split(pairs, "stress"),
                weather=split(pairs, "seed"),
            )
        report[name] = by
    return report


def chart(report):
    """Return an accessible SVG of simultaneous-control-path averages on nontraffic attempts."""
    from html import escape

    ordinary = report["ordinary"]["arms"]
    rows = [
        ("Reference", "reference"),
        ("Damped feedback", "damped"),
        ("Adaptive feedback", "adaptive"),
        ("Adaptive + lower interfaces", "rails"),
        ("Adaptive + lower drive losses", "motors"),
        ("Adaptive + both changes", "efficient"),
        ("Reference + both changes", "referenceEfficient"),
        ("Reference + 37D wing", "referenceGearmotor"),
        ("Adaptive + 37D wing", "gearmotor"),
        ("Adaptive + adverse loads", "adverse"),
    ]
    scale = 550 / max(ordinary[key]["watts"]["scoped"] for _, key in rows)
    colors = dict(state="#06776c", wing="#235c99", rudder="#d8922b")
    art = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1320 808" role="img" aria-labelledby="title desc">',
        '<title id="title">W105 state and drive power</title>',
        '<desc id="desc">Mean bus power, modeled finished strips with all locations sampled and watt-hours per covered finish on matched traffic-free attempts. All energy includes failures.</desc>',
        '<rect width="1320" height="808" fill="#f7fafc"/>',
        '<g font-family="Segoe UI,Arial,sans-serif" fill="#172a46">',
    ]

    def label(x, y, s, size=17, bold=False, end=False):
        anchor = "end" if end else "start"
        weight = 650 if bold else 400
        art.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>'
        )

    label(38, 48, "Ship control energy per sampled strip", 31, True)
    label(
        38,
        82,
        f"NR-01-W105   /   {ordinary['reference']['n']} simulated traffic-free attempts per case   /   Energy includes failures",
        19,
    )
    for i, (k, name) in enumerate(
        zip(colors, ("State and control", "Wing drive", "Rudder drive"), strict=True)
    ):
        x = 340 + 190 * i
        art.append(
            f'<rect x="{x}" y="111" width="17" height="17" rx="3" fill="{colors[k]}"/>'
        )
        label(x + 25, 126, name)
    for x, s in [(965, "Mean W"), (1105, "Covered"), (1270, "Wh / strip")]:
        label(x, 126, s, 17, True, True)
    for i, (name, key) in enumerate(rows):
        y = 184 + 49 * i
        m = ordinary[key]
        label(38, y, name, 17, key in ("reference", "adaptive", "efficient"))
        x = 340.0
        for k, color in colors.items():
            width = m["watts"][k] * scale
            art.append(
                f'<rect x="{x:.2f}" y="{y - 20}" width="{width:.2f}" height="25" fill="{color}"><title>{k} {m["watts"][k]:.4f} W</title></rect>'
            )
            x += width
        label(965, y, f"{m['watts']['scoped']:.3f}", 18, True, True)
        label(1105, y, f"{m['coveredFinishes']}/{m['n']}", 17, False, True)
        cost = m["cost"]["scoped"]["perCoveredFinish"]
        label(1270, y, "—" if cost is None else f"{cost:.4f}", 18, True, True)
    art.append('<path d="M38 665 H1280" stroke="#a0aec0"/>')
    label(
        38,
        702,
        "A covered strip reaches the finish and records at least one eligible observation in each of six cells.",
        18,
        True,
    )
    label(
        38,
        736,
        "The bars exclude shared installation allowances, collision sensing, payload and other vessel services.",
        17,
    )
    label(
        38,
        769,
        "Electrical sensitivity holds motion fixed. Check the separate current, torque and timing screens before interpreting any saving.",
        17,
    )
    return "\n".join(art + ["</g></svg>"])


def _repeat(rows, batch, index):
    seen = set()
    ids = []
    for p in index:
        key = (p["block"], p["case"])
        if key in seen:
            continue
        seen.add(key)
        ids.extend(p["arms"].values())
    check = batch | dict(
        jobs=[batch["jobs"][i] for i in ids], workers=1 if batch["workers"] != 1 else 2
    )
    for i, r in zip(ids, loop.execute(loop.build(), check), strict=True):
        if any(r[k] != rows[i][k] for k in ("job", "metrics", "trace")):
            raise ValueError(f"Non-repeatable job {i}")
    return dict(matched=ids, workers=check["workers"])


@execution_session()
def run(out, workers=6, small=False):
    """Run a fresh native schedule and save an identified auditable local comparison."""
    sources = wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__, previous.__file__)
    }
    inputs = [
        wing.CANDIDATE,
        nav.MEMS,
        nav.FILTER,
        nav.HEAVE,
        nav.EFFECTS,
        loop.POWER,
        nav.STATE_POWER,
        nav.DRIVE_ENERGY,
        nav.LOW_POWER_CONTROL,
        nav.POWER_SENSITIVITY,
        nav.GEARMOTOR,
    ]
    binding, batch, index = schedule(workers, small)
    profiles = nav.power_profiles()
    sensitivity = analysis_values(nav.POWER_SENSITIVITY)
    start = monotonic()
    rows, build = wing._fresh(out, batch, index)
    runtime = monotonic() - start
    matched = verify(batch, rows, index)
    repeat = _repeat(rows, batch, index)
    report = summarize(rows, index)
    loop.write(out / "summary.json", report)
    (out / "state-power.svg").write_text(chart(report), encoding="utf-8")
    validate(sources)
    loop.write(
        out / "provenance.json",
        dict(
            configuration=inputs,
            binding=binding,
            profiles=profiles,
            motorCalibration=analysis_values(nav.GEARMOTOR),
            sensitivity=sensitivity,
            lowPowerControl=analysis_values(nav.LOW_POWER_CONTROL),
            runtime=REVISION,
            sources=sources,
            arms=ARMS,
            build=build,
            seconds=runtime,
            small=small,
            matchedPhysical=matched,
            repeat=repeat,
            artifacts={p.name: traffic.sha(p) for p in out.iterdir() if p.is_file()},
        ),
    )
    print(
        out.resolve(),
        len(rows),
        "jobs",
        round(runtime, 2),
        "seconds",
        len(repeat["matched"]),
        "exact repeats",
    )
    for name, m in report["ordinary"]["arms"].items():
        print(
            name,
            "covered",
            m["coveredFinishes"],
            "lost",
            m["lost"],
            "drives",
            round(m["watts"]["drives"], 4),
            "scope",
            round(m["watts"].get("scoped", 0), 4),
            "limits",
            m.get("limitedJobs"),
            "overruns",
            m.get("activity", {}).get("overruns"),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", dest="out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument(
        "--small",
        action="store_true",
        help="one different weather draw per group for integration checks",
    )
    run(**vars(parser.parse_args()))
