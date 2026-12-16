"""Offline water-speed sensor sensitivity on replayed W105 science trajectories.

The three input streams are disjoint. Truth drives the synthetic sensor and
scoring only. The log estimator sees navigation and delivered measurements.
Mission choices see only that estimate and the named assumptions.
"""

import argparse
from collections import Counter, defaultdict
import json
import gzip
from dataclasses import dataclass
import math
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from sysml_python import execution_session

from tools.boat_analysis import sailing_loop as loop
from tools.boat_analysis import sailing_navigation as nav
from tools.boat_analysis import wing_feedback as wing
from tools.boat_analysis.evidence.records import digest, validate
from tools.boat_analysis.model.install import REVISION
from tools.boat_analysis.model.runtime import analysis_values


INPUTS = "BlueDogWaterSpeedTrade::Inputs"
MONITOR = "BlueDogMonitoringConfiguration::Inputs"
KNOT = 1852 / 3600
VARIANTS = ("clean", "scaleAndYaw", "noLever", "fouled", "dropout", "varying")
METHODS = ("unaided", "paddle", "vector")


@dataclass(frozen=True)
class Packet:
    """A delivered forward or forward/port log sample in metres per second."""

    capture: int
    delivered: int
    forward: float
    port: float | None


@dataclass(frozen=True)
class Navigation:
    """Capture-registered estimates interpolated only from already received packets."""

    available: int
    velocity: np.ndarray
    rotation: np.ndarray
    body_rate: np.ndarray


def history(frames):
    """Interpolate at 100 ms boundaries bracketed by fresh inertial captures.

    Use no observation until both supporting samples have reached the application.
    A missing or invalid capture breaks interpolation.
    """
    result = {}
    for f, g in zip(frames, frames[1:]):
        a, b = f["estimate"], g["estimate"]
        t = f["ns"] // 1_000_000
        left, right = a["nav_at_ms"], b["nav_at_ms"]
        if not (
            a["nav_valid"]
            and b["nav_valid"]
            and left <= t <= right
            and 0 < right - left <= 100
        ):
            continue
        u = (t - left) / (right - left)

        def interpolate(k):
            return (1 - u) * np.asarray(a[k]) + u * np.asarray(b[k])

        q = np.asarray(a["q_body_to_enu"])
        q1 = np.asarray(b["q_body_to_enu"])
        q = (1 - u) * q + u * q1 * (1 if q @ q1 >= 0 else -1)
        result[t] = Navigation(
            g["ns"] // 1_000_000,
            np.array([interpolate(k) for k in ("vx", "vy", "vz")]),
            Rotation.from_quat(np.roll(q, -1)).as_matrix(),
            interpolate("body_rate"),
        )
    return result


def field(row, profile):
    """Replay local orbital velocity from the saved realization at the log.

    Check the same component phases against Rust surface elevations at CG.
    Return time, rotation, CG velocity through mean water, local sensor
    velocity through moving water, immersion and actual mean flow for scoring.
    """
    trace = row["trace"]
    frames = [f for f in trace["frames"] if f["ns"] % 1_000_000 == 0]
    t = np.array([f["ns"] // 1_000_000 for f in frames])
    rot = np.array([f["frd"] for f in frames]).transpose(0, 2, 1) * [1, -1, -1]
    body = np.array([f["water_relative_flu"] for f in frames])
    pos = np.array([f["p"] for f in frames])
    offset = profile["offsetM"]
    point = pos + rot @ offset
    rates = np.array([f["body_rate_flu"] for f in frames])
    local = body + np.cross(rates, offset)
    eta = np.zeros(len(frames))
    check = np.zeros_like(eta)
    orbital = np.zeros_like(pos)
    for w in trace["world"]["waves"]:
        k = np.asarray(w["k"])
        mag = np.linalg.norm(k)
        phase = w["phase"] - w["omega"] * (t / 1000)
        check += w["a"] * np.cos(pos @ k + phase)
        phase += point @ k
        eta += w["a"] * np.cos(phase)
        speed = w["a"] * w["sigma"] * np.exp(mag * np.minimum(point[:, 2], 0))
        orbital += np.outer(speed * np.cos(phase), k / mag)
        orbital[:, 2] += speed * np.sin(phase)
    if not np.allclose(check, [f["eta"] for f in frames], atol=1e-9, rtol=0):
        raise ValueError("Recorded wave realization differs")
    local -= np.einsum("nji,nj->ni", rot, orbital)
    return (
        t,
        rot,
        body,
        local,
        point[:, 2] < eta,
        np.asarray(row["job"]["scenario"]["current"]),
    )


def perturbation(t, profile, variant):
    """Synthetic change to water flow relative to a fixed recorded trajectory."""
    if variant not in VARIANTS:
        raise ValueError("Unknown water condition")
    changes = np.zeros((len(t), 3))
    if variant == "varying":
        changes[:, :2] = np.outer(
            np.sin(t * 2 * math.pi / (1000 * profile["changePeriodS"])),
            profile["changesMps"],
        )
    return changes


def sensor(profile, variant, seed, t, rot, local, wet, changes):
    """Generate time-stamped packets. Truth and fouling labels stop here."""
    noise = (
        np.random.default_rng(seed).standard_normal((len(t), 2))
        * profile["horizontalSigmaMps"]
    )
    yaw = math.radians(
        profile["misalignmentDeg"]
        if variant == "scaleAndYaw"
        else profile["alignmentDeg"]
    )
    gain = {"scaleAndYaw": profile["biasedGain"], "fouled": profile["fouledGain"]}.get(
        variant, 1
    )
    v = local - np.einsum("nji,nj->ni", rot, changes)
    measured = gain * (
        v[:, :2]
        @ np.array([[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]])
    )
    records = {"paddle": [], "vector": []}
    counts = dict(captures=0, dry=0, dropout=0, belowStart=0, belowLinear=0)
    for i, stamp in enumerate(t):
        ms = int(stamp)
        if ms % profile["captureMs"]:
            continue
        counts["captures"] += 1
        if not wet[i]:
            counts["dry"] += 1
            continue
        if (
            variant == "dropout"
            and ms % profile["lostPeriodMs"]
            >= profile["lostPeriodMs"] - profile["lostDurationMs"]
        ):
            counts["dropout"] += 1
            continue
        forward = measured[i, 0]
        arrived = ms + profile["delayMs"]
        if forward < profile["paddleStartKn"] * KNOT:
            counts["belowStart"] += 1
        if forward < profile["paddleLinearKn"] * KNOT:
            counts["belowLinear"] += 1
        else:
            records["paddle"].append(
                Packet(ms, arrived, float(forward + noise[i, 0]), None)
            )
        step = profile["vectorResolutionKn"] * KNOT
        x, y = np.rint((measured[i] + noise[i]) / step) * step
        records["vector"].append(Packet(ms, arrived, float(x), float(y)))
    return records, counts


def residual(packet, nav, offset):
    """Subtract measured water-relative velocity from estimated ground velocity.

    A one-axis log cannot identify lateral slip. Give it a zero-port hypothesis,
    not a measured leeway. Infer vertical speed assuming zero mean vertical flow.
    """
    r = nav.rotation
    if abs(r[2, 2]) < 0.5:
        return None
    lever = np.cross(nav.body_rate, offset)
    x = packet.forward - lever[0]
    y = packet.port - lever[1] if packet.port is not None else 0.0
    z = (nav.velocity[2] - r[2, 0] * x - r[2, 1] * y) / r[2, 2]
    return (nav.velocity - r @ np.array([x, y, z]))[:2]


def estimates(packets, nav, epochs, profile):
    """Causal rolling mean. A long gap restarts the window and old values expire."""
    samples = []
    i = 0
    for now in epochs:
        while i < len(packets) and packets[i].delivered <= now:
            p = packets[i]
            i += 1
            own = nav.get(p.capture)
            if (
                not own
                or own.available > p.delivered
                or p.delivered < p.capture
                or (samples and p.capture <= samples[-1][0])
            ):
                continue
            value = residual(p, own, profile["offsetM"])
            if value is None or not np.isfinite(value).all():
                continue
            if samples and p.capture - samples[-1][0] > profile["staleMs"]:
                samples = []
            samples.append((p.capture, value))
        samples = [
            s for s in samples if now - s[0] < 1000 * profile["decisionIntervalS"]
        ]
        if samples and now - samples[-1][0] <= profile["staleMs"]:
            yield np.mean([s[1] for s in samples], axis=0)
        else:
            yield None


@dataclass(frozen=True)
class Command:
    """Open-loop through-water velocity command and predicted passage time in seconds."""

    assisted: bool
    east: float
    north: float
    predicted_s: float | None


def decide(flow, sign, sailing, profile, assist_if_missing=True):
    """Select sail OR electric mode using estimates only for one hypothetical leg."""
    u, v = flow if flow is not None else (0.0, 0.0)
    water = profile["surveyMps"]
    assisted = (
        assist_if_missing
        if flow is None
        else abs(v) >= sailing
        or math.sqrt(max(0.0, sailing**2 - v * v)) + sign * u
        < profile["minimumProgressMps"]
    )
    speed = min(water, profile["motorMaximumMps"]) if assisted else sailing
    north = max(-speed, min(speed, -v))
    east = sign * math.sqrt(max(0.0, speed**2 - north**2))
    forecast = sign * (east + u)
    distance = math.dist(profile["transectXY"][:2], profile["transectXY"][2:])
    return Command(
        assisted,
        east,
        north,
        distance / forecast if forecast > 0 and flow is not None else None,
    )


def outcome(command, truth, sign, profile):
    """Post-decision physical screen under persistent current, with time and lateral limits."""
    distance = math.dist(profile["transectXY"][:2], profile["transectXY"][2:])
    progress = sign * (truth[0] + command.east)
    seconds = distance / progress if progress > 0 else float("inf")
    limit = profile["revisitS"]
    inside = (
        seconds <= limit
        and abs(truth[1] + command.north) * seconds <= profile["corridorM"]
    )
    watts = (
        profile["motorCoefficient"] * math.hypot(command.east, command.north) ** 3
        if command.assisted
        else 0.0
    )
    return dict(
        legs=1,
        motor=int(command.assisted),
        window=int(inside),
        slow=int(progress < profile["minimumProgressMps"]),
        motor_wh=watts * min(seconds, limit) / 3600,
        forecast_count=int(command.predicted_s is not None and seconds <= limit),
        forecast_abs_s=abs(command.predicted_s - seconds)
        if command.predicted_s is not None and seconds <= limit
        else 0.0,
    )


def evaluate(row, profile, seed):
    """Pair each aid and damage scenario on identical decision grants and motion."""
    t, rot, body, local, wet, base = field(row, profile)
    frames = [f for f in row["trace"]["frames"] if f["ns"] % 1_000_000 == 0]
    nav_history = history(frames)
    ix = np.flatnonzero((t > 0) & (t % (profile["decisionIntervalS"] * 1000) == 0))
    epochs = t[ix]
    usable = [frames[i]["estimate"]["nav_valid"] for i in ix]
    for variant in VARIANTS:
        result = []
        changes = perturbation(t, profile, variant)
        records, counts = sensor(profile, variant, seed, t, rot, local, wet, changes)
        # Sensitivity to an unmodelled offset between the GNSS velocity
        # reference and water log. Use the same actual sensor location.
        installation = (
            profile | dict(offsetM=[0.0, 0.0, 0.0]) if variant == "noLever" else profile
        )
        aids = {
            method: list(estimates(packets, nav_history, epochs, installation))
            for method, packets in records.items()
        }
        for j, i in enumerate(ix):
            b = frames[i]["estimate"]
            drift = b.get("current")
            values = dict(
                unaided=np.array([drift["east_mps"], drift["north_mps"]])
                if drift and usable[j]
                else None
            )
            values.update(
                {method: v[j] if usable[j] else None for method, v in aids.items()}
            )
            truth = base[:2] + changes[i, :2]
            through = rot[i] @ body[i] - changes[i]
            yaw = frames[i]["yaw"]
            e, n = math.cos(yaw), math.sin(yaw)
            forward = through[0] * e + through[1] * n
            true_beta = (
                math.atan2(through[1] * e - through[0] * n, forward)
                if forward >= profile["leewayMinimumMps"]
                else None
            )
            all_valid = all(v is not None for v in values.values())
            for method, value in values.items():
                match = value is not None
                error = value - truth if match else None
                beta = None
                if match and method == "unaided":
                    beta = drift["leeway_rad"]
                if match and method == "vector":
                    x, y = b["vx"] - value[0], b["vy"] - value[1]
                    e1, n1 = math.cos(b["yaw"]), math.sin(b["yaw"])
                    if x * e1 + y * n1 >= profile["leewayMinimumMps"]:
                        beta = math.atan2(y * e1 - x * n1, x * e1 + y * n1)
                angle = (
                    math.remainder(beta - true_beta, math.tau)
                    if beta is not None and true_beta is not None
                    else None
                )
                item = dict(
                    ms=int(t[i]),
                    variant=variant,
                    method=method,
                    observed=match,
                    common=all_valid,
                    truth=truth.tolist(),
                    estimated=value.tolist() if match else None,
                    error_sq=float(error @ error) if match else None,
                    leeway_error_sq=angle**2 if angle is not None else None,
                    decisions={},
                )
                for s in profile["sailingMps"] if usable[j] else []:
                    for direction in (-1, 1):
                        for fallback in ("assist", "sail"):
                            cmd = decide(
                                value, direction, s, profile, fallback == "assist"
                            )
                            item["decisions"][f"{s}/{direction}/{fallback}"] = outcome(
                                cmd, truth, direction, profile
                            )
                result.append(item)
        yield variant, counts, result, records


def summarize(rows):
    """Pool by distinct paired decision epochs without conditioning on a successful leg."""
    table = {}
    for method in METHODS:
        group = [s for s in rows if s["method"] == method]

        def rms(field, same=False):
            samples = [
                s[field]
                for s in group
                if s[field] is not None and (not same or s["common"])
            ]
            return math.sqrt(math.fsum(samples) / len(samples)) if samples else None

        decisions = defaultdict(lambda: defaultdict(float))
        for sample in group:
            for key, out in sample["decisions"].items():
                for name, value in out.items():
                    decisions[key][name] += value
        table[method] = dict(
            epochs=len(group),
            valid=sum(s["observed"] for s in group),
            common=sum(s["common"] for s in group),
            rms_mps=rms("error_sq"),
            common_rms_mps=rms("error_sq", True),
            beta_count=sum(s["leeway_error_sq"] is not None for s in group),
            beta_rms_rad=rms("leeway_error_sq"),
            decisions=decisions,
        )
    return table


def visit_screen(rows, profile):
    """Compare two directions per epoch and paired misses against the unaided policy.

    No valid navigation means no deployment in that window. The opportunity
    remains in the denominator. Positive Wh indicates energy that the meter
    could consume per leg before exhausting the estimated motor savings.
    """
    ref = [s for s in rows if s["method"] == "unaided"]
    by_mode = {}
    for method in METHODS:
        group = [s for s in rows if s["method"] == method]
        cells = {}
        for s in profile["sailingMps"]:
            for fallback in ("assist", "sail"):
                used = Counter()
                for a, b in zip(ref, group, strict=True):
                    if (a["index"], a["ms"]) != (b["index"], b["ms"]):
                        raise ValueError("Decision epochs must match")
                    for sign in (-1, 1):
                        key = f"{s}/{sign}/{fallback}"
                        baseline = a["decisions"].get(key)
                        candidate = b["decisions"].get(key)
                        if baseline is None and candidate is None:
                            continue
                        if baseline is None or candidate is None:
                            raise ValueError("Inconsistent navigation eligibility")
                        used.update(candidate)
                        used["gained"] += int(candidate["window"] > baseline["window"])
                        used["lost"] += int(candidate["window"] < baseline["window"])
                        used["savings"] += baseline["motor_wh"] - candidate["motor_wh"]
                planned = 2 * len(ref)
                cells[f"{s}/{fallback}"] = dict(
                    planned=planned,
                    launched=used["legs"],
                    assisted=used["motor"],
                    delivered=used["window"],
                    gained=used["gained"],
                    lost=used["lost"],
                    delayed=used["slow"],
                    forecasts=used["forecast_count"],
                    mae_s=used["forecast_abs_s"] / used["forecast_count"]
                    if used["forecast_count"]
                    else None,
                    bus_wh_per_opportunity=used["motor_wh"] / planned
                    if planned
                    else None,
                    saved_wh_per_opportunity=used["savings"] / planned
                    if planned
                    else None,
                )
        by_mode[method] = cells
    return by_mode


def burden(p):
    """Energy in bus and stored Wh plus extra trips beyond combined routine service."""
    trips = []
    for service in p["serviceDays"]:
        for clean in p["cleanDays"]:
            # Service resets the cleaning clock. When an interval would exceed
            # the assumed limit, insert the minimum number of extra trips.
            dates = list(range(0, p["calendarDays"], service)) + [p["calendarDays"]]
            extra = sum((b - a - 1) // clean for a, b in zip(dates, dates[1:]))
            trips.append(
                dict(
                    service_days=service,
                    clean_days=clean,
                    routine=len(dates) - 1,
                    extra=extra,
                )
            )
    power = []
    for name, watts in (("paddle", p["paddlePowerW"]), ("vector", p["vectorPowerW"])):
        for hours in p["hoursOn"]:
            wh = watts * hours
            power.append(
                dict(
                    sensor=name,
                    hours=hours,
                    bus_wh_day=wh,
                    stored_wh_day=wh / p["dischargeEfficiency"],
                    avoided_motor_min_day=60 * wh / p["nominalMotorW"],
                    break_even_w_per_minute=p["nominalMotorW"] / (60 * hours),
                )
            )
    return dict(trips=trips, power=power)


def schedule():
    """Resolve two mission weather seeds and the model-bound W105 rig on both tacks."""
    binding, config, args, power, layout, profiles = wing._inputs()
    seeds = analysis_values(MONITOR)["seeds"]
    raw = nav.navigation_inputs()
    selectors = dict(wave="baseline", tracking="baseline", current="trial")
    cases = []
    for block, label, template in wing._cases(config, args, layout, profiles):
        if (block, label) not in {
            ("ordinary", "straight"),
            ("ordinary", "beat"),
            ("ordinary", "rough"),
            ("ordinary", "rest"),
            ("fault", "Dropout"),
        }:
            continue
        for seed in seeds:
            job = (
                template
                | raw
                | dict(
                    policy=binding["candidate"]["policy"],
                    power=power,
                    seed=seed,
                    trace=True,
                    estimators=selectors,
                )
            )
            cases.append((label, job))
    return (
        binding,
        dict(schema=1, config=config, workers=2, jobs=[job for _, job in cases]),
        [label for label, _ in cases],
    )


@execution_session()
def run(out):
    """Generate new sensor replays and preserve all trial records in a fresh directory."""
    profile = analysis_values(INPUTS)
    sources = wing._sources() | {
        Path(p).resolve().relative_to(loop.ROOT).as_posix(): digest(p)
        for p in (__file__, nav.__file__)
    }
    binding, batch, labels = schedule()
    runner = loop.build()
    executable = loop.CRATE / runner
    before = digest(executable)
    out.mkdir(parents=True, exist_ok=False)
    loop.write(out / "batch.json", batch)
    records = []
    capture_counts = defaultdict(Counter)
    run_scores = []
    for start in range(0, len(labels), 4):
        group = batch | dict(jobs=batch["jobs"][start : start + 4])
        rows = loop.execute(runner, group)
        for i, (row, job) in enumerate(zip(rows, group["jobs"], strict=True), start):
            if row["job"] != job or "current_profile" not in row["trace"]:
                raise ValueError("Unidentified water-speed input")
            run_scores.append(row["metrics"])
            case = labels[i]
            raw = json.dumps(row, separators=(",", ":"), allow_nan=False).encode()
            (out / f"trace-{i:02}.json.gz").write_bytes(
                gzip.compress(raw, compresslevel=1, mtime=0)
            )
            logs = {}
            for variant, counts, samples, packets in evaluate(
                row, profile, profile["seed"] + i
            ):
                for scope in [case, "all"]:
                    capture_counts[(variant, scope)].update(counts)
                records.extend(s | dict(index=i, case=case) for s in samples)
                logs[variant] = {
                    method: [vars(p) for p in stream]
                    for method, stream in packets.items()
                }
            (out / f"packets-{i:02}.json.gz").write_bytes(
                gzip.compress(
                    json.dumps(logs, separators=(",", ":"), allow_nan=False).encode(),
                    compresslevel=1,
                    mtime=0,
                )
            )
    if before != digest(executable):
        raise ValueError("Sailing executable changed during water-speed replay")
    summary = {
        variant: {
            name: dict(
                captures=capture_counts[(variant, name)],
                methods=summarize(
                    [
                        s
                        for s in records
                        if s["variant"] == variant
                        and (s["case"] == name or name == "all")
                    ]
                ),
            )
            for name in ("all", *sorted(set(labels)))
        }
        for variant in VARIANTS
    }
    validate(sources)
    visits = {
        variant: visit_screen([s for s in records if s["variant"] == variant], profile)
        for variant in VARIANTS
    }
    loop.write(out / "observations.json", records)
    loop.write(out / "metrics.json", run_scores)
    loop.write(
        out / "summary.json",
        dict(burden=burden(profile), variants=summary, visits=visits),
    )
    loop.write(
        out / "provenance.json",
        dict(
            configuration=[
                INPUTS,
                MONITOR,
                wing.CANDIDATE,
                nav.MEMS,
                nav.FILTER,
                nav.HEAVE,
                nav.EFFECTS,
                nav.TRIAL["current_profile"],
            ],
            settings=profile,
            binding=binding,
            seeds=analysis_values(MONITOR)["seeds"],
            runtime=REVISION,
            executable=before,
            compiler=loop.invoke("rustc", "-Vv").decode(),
            flags="cargo build --release --locked --bin river",
            sources=sources,
            artifacts={p.name: digest(p) for p in out.iterdir() if p.is_file()},
        ),
    )
    for variant, data in summary.items():
        print(variant, data["all"]["captures"])
        for mode, item in data["all"]["methods"].items():
            print(
                mode,
                item["valid"],
                item["epochs"],
                item["rms_mps"],
                item["common_rms_mps"],
            )
    print(out.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
