"""Reproduce an SC-01 comparative passage from one immutable BD02 payload.

'capture' extracts only the real solver inputs from the archived deployment.
'develop' uses the declared eight development seeds, 'replay' the three
original diagnostics, 'holdout' requires a reviewed freeze and writes once.
The scored sortie always includes its own Rust admission, launch, dwell,
return and retrieval logic. No Python-side action drives the simulated boat.
"""

from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import csv
import gzip
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tools.boat_analysis.sailing_loop import solver_sources
from projects.vessel.assembly.analysis import head_schedule

from projects.vessel.assembly.analysis import sea_trials as kit


DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
WORK = ROOT / "build/analysis/sea-trials"
SOURCES = ROOT / "projects/simulation"
INPUTS = DIR / "departure-inputs.json.gz"
PLAN = DIR / "holdout.json"
MANIFEST = DIR / "first-freeze.json"
NORTH = 6371008.8 * math.pi / 180
LAT, LON = 45.70625, -121.4
EAST = NORTH * math.cos(math.radians(LAT))
PLAN_SHA = "bb37f8e63aca580ef4f255c937cda0bb04418459cf63d5d4f72f98111f7a9581"


def digest(path: Path):
    """Use byte hashes except for text, stable under checkout EOL conversion."""
    data = path.read_bytes()
    if path.suffix in {".rs", ".toml", ".lock", ".json", ".py", ".sysml"}:
        data = data.replace(b"\r\n", b"\n")
    return sha256(data).hexdigest()


def _store(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".gz":
        raw = json.dumps(obj, separators=(",", ":"), allow_nan=False).encode("utf-8")
        path.write_bytes(gzip.compress(raw, mtime=0))
    else:
        path.write_text(
            json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )


def protocol():
    """Verify the approved cohort and that it contains no tuning seeds."""
    if digest(PLAN) != PLAN_SHA:
        raise ValueError("Nominal registration has changed")
    p = json.loads(PLAN.read_bytes())
    seeds = [s for c in p["cases"] for s in c["seeds"]]
    if (
        len(seeds) != 60
        or len(set(seeds)) != 60
        or set(seeds).intersection(p["development"]["seeds"])
    ):
        raise ValueError("Invalid cohort")
    return p


def capture(cartridge):
    """Archive just the input configuration. No JS, solver, mesh or secret."""
    expected = protocol()["sourceSha256"]
    if sha256(cartridge.read_bytes()).hexdigest() != expected["cartridge"]:
        raise ValueError("Supply the original pre-change cartridge, not a recent build")
    src = json.loads(cartridge.read_bytes())
    if src["wasm_sha256"] != expected["solver"]:
        raise ValueError("Original solver differs")
    data = {
        "source": expected,
        "jobs": src["jobs"],
        "batch": src["batch"] | dict(jobs=[]),
    }
    _store(INPUTS, data)


def copy_host_manifest(destination):
    """Resolve the same W1G crate from a detached host build, including in WSL."""
    manifest = (SOURCES / "Cargo.toml").read_text(encoding="utf-8")
    local = '"../vessel/sensors/wind/firmware"'
    # Detached experiments edit their own controller copy beside the river sources.
    # A second-stage observer may already have a specialized controller in place.
    if not (destination / "src/lib.rs").exists():
        shutil.copytree(ROOT / "libraries/autonomy/src", destination / "src", dirs_exist_ok=True)
    manifest = manifest.replace("../../libraries/autonomy/src/lib.rs", "src/lib.rs")
    manifest = manifest.replace(
        "../vessel/avionics/controller/bench/u575.rs",
        Path(os.path.relpath(ROOT / "projects/vessel/avionics/controller/bench/u575.rs", destination)).as_posix(),
    )
    if manifest.count(local) != 1:
        raise ValueError("Expected one shared wind firmware dependency")
    wind = Path(os.path.relpath(ROOT / "projects/vessel/sensors/wind/firmware", destination))
    (destination / "Cargo.toml").write_text(
        manifest.replace(local, json.dumps(wind.as_posix())) + "\n[workspace]\n",
        encoding="utf-8",
        newline="\n",
    )
    shutil.copyfile(SOURCES / "Cargo.lock", destination / "Cargo.lock")


def _sources():
    files = [
        INPUTS,
        PLAN,
        Path(__file__),
        Path(kit.__file__),
        kit.EVIDENCE,
        kit.PART,
        head_schedule.EVIDENCE,
        Path(head_schedule.__file__),
        *(ROOT / key for key in head_schedule.MODEL_FILES),
        SOURCES / "Cargo.toml",
        SOURCES / "Cargo.lock",
        *solver_sources(),
        *sorted((ROOT / "models/science").glob("*.sysml")),
    ]
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in files}


def frozen(binary):
    """Record exact model and host implementation before any nominal scoring."""
    head_schedule.checked()
    prefix = _command(binary)[:-1] if sys.platform == "win32" else []
    tool = (
        ["bash", "-c", 'source "$HOME/.cargo/env" && rustc -Vv']
        if prefix
        else ["rustc", "-Vv"]
    )
    compiler = subprocess.check_output([*prefix, *tool], cwd=ROOT).decode("utf-8")
    return dict(
        registration=protocol()["id"],
        platform=protocol()["subject"],
        compiler=compiler,
        build="cargo build --locked --release --bin river",
        scoring="BD02-dwell-and-3m-estimator-and-truth-v2",
        runtime=kit.cad.sim.science.REVISION,
        softwareOnly=True,
        rustSha256=digest(binary),
        sources=_sources(),
    )


def _command(binary):
    """Run the native adapter in the repo, with a Linux target on Windows."""
    full = binary.resolve()
    if sys.platform == "win32" and full.suffix != ".exe":
        return [
            "wsl.exe",
            "-d",
            "Ubuntu-24.04",
            "--exec",
            "./" + full.relative_to(ROOT).as_posix(),
        ]
    return [str(full)]


def solve(binary, batch, jobs, preflight=False):
    """One immutable mount with isolated engines per draw. Preserve order."""
    wire = json.dumps(
        batch | dict(jobs=jobs), separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    args = _command(binary) + (["reach-release"] if preflight else [])
    out = subprocess.run(args, input=wire, cwd=ROOT, capture_output=True)
    if out.returncode:
        raise RuntimeError(out.stderr.decode("utf-8", errors="replace")[-1750:])
    results = json.loads(out.stdout)
    if len(results) != len(jobs):
        raise ValueError("Missing batch result")
    return results


def _wire_target(origin, delta):
    # Mirror one map point selected to 7 decimal degrees in sim/vessel.js.
    x, y = origin
    return [
        (round(LON + (x + delta[0]) / EAST, 7) - LON) * EAST - x,
        (round(LAT + (y + delta[1]) / NORTH, 7) - LAT) * NORTH - y,
    ]


def _case(
    data,
    plan,
    site,
    seed,
    platform,
    weather,
    delta,
    trim,
    *,
    compact=False,
    drift=False,
):
    source = data["jobs"][site]
    j = kit.blank_job(source) if platform else kit.screen_job(source)
    j.update(seed=seed, trace=False)
    s = j["scenario"]
    s["seconds"] = plan["deadlineS"]
    perturb = weather in (
        "calm",
        "no-spray",
        "unfouled",
        "slow",
        "late",
        "no-rain",
        "no-swell",
        "no-chop",
    )
    if (
        weather in ("flat", "light-flat", "nominal", "up-current", "cross-current")
        or perturb
    ):
        s["hs"] = 0.0
        s["jonswap"]["swell"]["hs"] = 0.0
    if weather in ("light-flat", "nominal", "up-current", "cross-current") or perturb:
        s["wind"][0] = plan["weather"]["wind"]
    if weather in ("nominal", "up-current", "cross-current") or perturb:
        s["hs"] = plan["weather"]["wave"]
        s["jonswap"]["swell"]["hs"] = plan["weather"]["swell"]
    if weather == "cross-current":
        s["current"][0], s["current"][1] = 0.0, s["current"][0]
    if weather == "up-current":
        s["current"][0] *= -1
    if weather in ("no-rain", "calm"):
        j["sea"]["rain"] = 0
    if weather == "no-spray":
        j["sea"]["sprayPerS"] = 0
    if weather == "unfouled":
        j["sea"]["foul"] = False
    if weather == "no-swell":
        s["jonswap"]["swell"]["hs"] = 0.0
    if weather == "no-chop":
        s["hs"] = 0.0
    if weather == "calm":
        s["hs"] = 0.03
        s["jonswap"]["swell"]["hs"] = 0.02
    j["reach"]["policy"]["flow"] = s["current"][:2]
    center = _wire_target(j["reach"]["region"]["origin"], delta)
    j["sortie"] = dict(
        at_ms=plan["dispatchMs"],
        center=center,
        radius_m=plan["radiusM"],
        dwell_s=plan["dwellS"],
        preventive=trim,
        compact=compact,
        drift=drift,
        delivery={"slow": 1, "late": 2}.get(weather, 0),
    )
    desc = dict(
        site=site,
        seed=seed,
        profile="platform" if platform else "science",
        weather=weather,
        east_m=delta[0],
        north_m=delta[1],
        trim=trim,
    )
    return desc, j


def challenges(data, plan):
    """Exercise invalidated, absent and contradictory information away from holdout.

    Neither the communication test nor six seconds of diagnostic propagation
    grants any unreviewed sail or drift. Inhibit, request and keep recording.
    """
    dev = plan["development"]
    effects = {
        "one gap": [("Wind", 12000, 12200)],
        "extended wind loss": [("Wind", 12000, 15000)],
        "position and wind": [("Nav", 12000, 21000), ("Wind", 17000, 22000)],
        "reboot after wind": [("Wind", 12000, 15000), ("Host", 14000, 15000)],
        "blocked sweep": [("Wind", 12000, 15000)],
        "traffic and wind": [("Wind", 12000, 15000)],
        "authority": [("Recovery", 12000, 15000)],
        "leak + transfer": [],
        "expired level": [("Wind", 12000, 15000)],
        "startup": [("Wind", 0, 3000)],
    }
    for platform in [False, True]:
        for effect, events in effects.items():
            desc, j = _case(
                data,
                plan,
                dev["site"],
                dev["seeds"][0],
                platform,
                "calm",
                [40, 0],
                0,
                drift=True,
            )
            j["integrated"]["events"] = [
                dict(fault=f, start=s, end=t) for f, s, t in events
            ]
            if effect == "expired level":
                j["reach"]["levels"][0][1]["expires"] = (
                    j["reach"]["policy"]["start"] + 12
                )
                j["reach"]["policy"]["offline"] = None
            if effect == "blocked sweep":
                level = j["reach"]["levels"][0][1]
                # Extreme correction exercises refusal. It is not a river
                # level estimate and does not alter the physical bathymetry.
                j["reach"]["levels"].append(
                    [12600, level | dict(observed=level["observed"] + 12, stage=-100.0)]
                )
            if effect == "traffic and wind":
                j["scenario"]["actor"] = dict(
                    start=[21, -19, 0],
                    velocity=[0, 1, 0],
                    radius=1.4,
                    **{"class": "Boat"},
                )
            if effect == "leak + transfer":
                j["ingress"].update(onset_ms=12000, opening_mm2=350, transfer_mm2=200)
            yield desc | dict(challenge=effect), j


def cases(mode, data, plan):
    """Build the predeclared matrix without dropping unavailable starts."""
    dev = plan["development"]
    if mode == "challenges":
        yield from challenges(data, plan)
        return
    if mode == "holdout":
        for c in plan["cases"]:
            for seed in c["seeds"]:
                yield _case(
                    data, plan, c["site"], seed, True, "nominal", c["targetEN"], 0
                )
        return
    weather = ["installed", "flat", "light-flat", "nominal"]
    if mode == "replay":
        weather = weather[:3]
    if mode == "directions":
        weather = ["nominal", "cross-current", "up-current"]
    if mode == "sensors":
        weather = [
            "nominal",
            "no-rain",
            "no-spray",
            "calm",
            "unfouled",
            "no-swell",
            "no-chop",
            "slow",
            "late",
        ]
    for w in weather:
        for platform in [False, True]:
            for trim in range(5) if mode == "trim" else [0]:
                for seed in dev["seeds"][
                    : 1 if mode == "replay" or w == "late" else None
                ]:
                    for sign in [1, -1] if mode == "directions" else [1]:
                        yield _case(
                            data,
                            plan,
                            dev["site"],
                            seed,
                            platform,
                            w,
                            [sign * 40, 0],
                            trim,
                            compact=mode == "trim",
                            drift=mode == "replay",
                        )


def admit(binary, batch, jobs):
    """Test the same 120, 80 and 50 m launch candidates as the browser.

    These are static preflight choices. If none is approved, keep the
    rejection in the denominator. Never retry a failed released voyage.
    """
    probes = []
    for job in jobs:
        for distance in (120, 80, 50):
            j = deepcopy(job)
            j["scenario"]["end"] = distance
            j["reach"]["region"]["target"] = [distance, 0]
            probes.append(j)
    results = solve(binary, batch, probes, preflight=True)
    chosen = []
    for i in range(0, len(probes), 3):
        options = results[i : i + 3]
        first = next((n for n, q in enumerate(options) if q["permitted"]), 2)
        chosen.append((probes[i + first], options[: first + 1]))
    return chosen


def _distance(x):
    return math.hypot(x[0], x[1])


def _criterion(value, limit):
    return value is not None and math.isfinite(value) and value <= limit


def score(raw, plan):
    """Score the last decision and physical endpoint independently.

    A 4 m simulator finish is insufficient. Demand an uninterrupted transit,
    estimated dwell, protected return, both positions within 3 m, usable
    reserve, no active-limit failure, contact, lost authority or intervention.
    A measured current-limiter interval is not a stall-trip event.
    """
    m = raw.get("metrics", {})
    stage = raw["stage"]
    phases = raw.get("phases", [])
    points = raw.get("points", [])
    finish = points[-1] if points else {}
    estimated = finish.get("estimate")
    estimate_m = _distance(estimated) if estimated is not None else None
    truth_m = _distance(m["position"]) if m else None
    if not m:
        return dict(
            result=stage,
            passed=False,
            t_ms=raw.get("at_ms", 0),
            end_est_m=None,
            end_true_m=truth_m,
            refusal=raw.get("refusal"),
        )
    end = m["terminal"]
    home = next((ms for ms, phase in phases if phase == "return"), None)
    dwell = max((ms for ms, phase in phases if phase == "loiter"), default=None)
    complete = (
        home is not None
        and dwell is not None
        and home - dwell >= plan["dwellS"] * 1000
        and phases[-1][1] == "complete"
        and phases[0][1] == "transit"
        and phases[-1][0] > home
        and not any(dwell < ms < home for ms, _ in phases)
    )
    screen = raw["screen"]
    geo = m["geography"]
    geo_truth = geo["truth"]
    energy = m["integrated"]
    used = m["used_wh"]
    charge = {
        k: energy[k + "_wh"]
        for k in (
            "service",
            "drive",
            "radio",
            "pump",
            "lab",
            "dissipation",
            "rejected",
            "solar",
        )
    }
    gross = sum(charge[k] for k in ("service", "drive", "radio", "pump", "lab"))
    residual = (
        gross + charge["dissipation"] + charge["rejected"] - charge["solar"] - used
    )
    ledger_error = abs(residual) / max(1e-9, gross)
    failures = [
        (stage, stage != "voyage"),
        ("collision", m["collision"]),
        ("ground", end == "shore" or geo_truth["ground"]),
        ("hazard", geo_truth["vegetation"] or geo_truth["restricted"]),
        (
            "clearance",
            geo_truth["min_ukc_m"] is None
            or geo_truth["min_ukc_m"] < geo["required_m"],
        ),
        ("stall-trip", m["worm"]["tripped"] or m["helm_drive"]["tripped"]),
        ("power", energy["brownout"] or energy["trip"]),
        ("reserve", screen["min_margin_wh"] is None or screen["min_margin_wh"] <= 0),
        (
            "retrieval",
            m["request_ms"] is not None
            or m["fault"] != "None"
            or screen["powered_during_retrieval"],
        ),
        ("terminal", end != "finish"),
        ("time", m["time_ms"] > plan["deadlineS"] * 1000),
        ("dwell", not complete),
        (
            "physical dwell",
            home is not None and screen["truth_dwell_ms"] < plan["dwellS"] * 1000,
        ),
        ("estimate", not _criterion(estimate_m, plan["homeRadiusM"])),
        ("truth", not _criterion(truth_m, plan["homeRadiusM"])),
        ("ledger", ledger_error > 0.01),
    ]
    reasons = [name for name, failed in failures if failed]
    decision_time = home if home is not None else m["time_ms"]
    closest_approach = [
        p for p in points if home is not None and p["ms"] >= decision_time
    ]
    closest_actual = min(
        (_distance(p["position"]) for p in closest_approach), default=None
    )
    closest_nav = min(
        (
            _distance(p["estimate"])
            for p in closest_approach
            if p["estimate"] is not None
        ),
        default=None,
    )
    exposure = raw.get("exposure") or {}
    online = screen.get("first_loss") or {}
    active_j = online.get("acquisition_j", energy["acquisition_j"])
    active_ms = online.get("ms", m["time_ms"])
    useful = screen["online_solutions"]
    loss_reason = None
    if online and not online["wind_fresh"]:
        if online["pending"]:
            loss_reason = "pending"
        elif online["last_attempt"] != online["last_acquired"]:
            loss_reason = "no return"
        else:
            loss_reason = "no new solve"
    return dict(
        result=reasons[0] if reasons else "returned",
        passed=not reasons,
        all_failures=" ".join(reasons),
        t_ms=m["time_ms"],
        dwell_ms=dwell,
        return_ms=home,
        request_ms=m["request_ms"],
        terminal=end,
        fault=m["fault"],
        gate=geo["reason"],
        wind_solutions=m["sea"]["wind"]["scores"]["accepted"],
        outside_incidence=m["sea"]["wind"]["outside_incidence"],
        max_roll_pitch_rad=m["peak_tilt_rad"],
        end_est_m=estimate_m,
        end_true_m=truth_m,
        wing_no_motion_s=m["axes"]["wing"]["stall_s"],
        helm_no_motion_s=m["axes"]["rudder"]["stall_s"],
        wing_hold_wh=m["axes"]["wing"]["hold_wh"],
        helm_hold_wh=m["axes"]["rudder"]["hold_wh"],
        attained_at_ms=raw.get("at_ms"),
        tacks=m["tacks"],
        jibes=m["jibes"],
        avoid_ms=m["avoid_ms"],
        closest_home_est_m=closest_nav,
        closest_home_true_m=closest_actual,
        unsupported_ms=m["domain"]["unsupported_ms"],
        wind_attempts=energy["attempted"],
        acquisition_j=energy["acquisition_j"],
        online_attempts=online.get("attempts", energy["attempted"]),
        online_j=active_j,
        online_ms=active_ms,
        j_per_solution=active_j / useful if useful else None,
        first_loss_path=loss_reason,
        terminal_after_retrieval=exposure.get("outcome"),
        passive_ms=exposure.get("after_request_ms"),
        powered_in_extension=exposure.get("powered"),
        minimum_clearance_m=geo_truth["min_ukc_m"],
        gross_wh=gross,
        net_wh=used,
        gross_wh_km=gross * 1000 / screen["sailed_m"]
        if screen["sailed_m"] > 0
        else None,
        residual_wh=residual,
        ledger_error_fraction=ledger_error,
        **{key + "_wh": value for key, value in charge.items()},
        **{
            key + "_wh_km": value * 1000 / screen["sailed_m"]
            if screen["sailed_m"]
            else None
            for key, value in charge.items()
        },
        **screen,
    )


def publish(rows, name):
    """Retain every attempted result. Summaries never replace individual rows."""
    fields = list(dict.fromkeys(k for r in rows for k in r))
    path = WORK / f"{name}.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        csvfile = csv.DictWriter(f, fieldnames=fields)
        csvfile.writeheader()
        csvfile.writerows(rows)
    return path


def execute(binary, mode, workers, *, destination=WORK):
    """Run a deterministic batch. A failed registered attempt locks the cohort."""
    plan = protocol()
    blob = json.loads(gzip.decompress(INPUTS.read_bytes()))
    if blob["source"] != plan["sourceSha256"]:
        raise ValueError("Original departure inputs changed")
    batch = blob["batch"] | dict(workers=workers)
    entries = list(cases(mode, blob, plan))
    final = mode == "holdout"
    manifest = frozen(binary)
    if final:
        if not MANIFEST.exists() or manifest != json.loads(MANIFEST.read_bytes()):
            raise ValueError("A reviewed matching protocol freeze is required")
        if (DIR / "nominal.csv").exists() or (DIR / "nominal.json").exists():
            raise ValueError("The first evaluation must be retained")
        with (destination / "first-score-started.json").open(
            "x", encoding="utf-8"
        ) as lock:
            json.dump(manifest, lock)
    outcomes = []
    name = "nominal" if final else mode
    for start in range(0, len(entries), 24):
        chunk = entries[start : start + 24]
        selected = admit(binary, batch, [j for _, j in chunk])
        runs = solve(binary, batch, [j for j, _ in selected])
        for (description, _), (job, attempts), result in zip(
            chunk, selected, runs, strict=True
        ):
            if description["profile"] == "platform" and result.get("metrics", {}).get(
                "attempts", 0
            ):
                raise AssertionError("A platform-only run attempted science")
            outcomes.append(
                dict(
                    case=description,
                    departure=job["scenario"]["end"],
                    previews=attempts,
                    result=result,
                )
            )
        print(f"{len(outcomes)}/{len(entries)}", flush=True)
    raw = destination / f"{name}.json.gz"
    _store(raw, dict(manifest=manifest, results=outcomes))
    rows = [
        row["case"] | dict(departure=row["departure"]) | score(row["result"], plan)
        for row in outcomes
    ]
    csvfile = publish(rows, name)
    report = dict(
        manifest=manifest,
        runs=len(rows),
        passed=sum(row["passed"] for row in rows),
        counts=dict(Counter(r["result"] for r in rows)),
        rawSha256=digest(raw),
        csvSha256=digest(csvfile),
    )
    if _sources() != manifest["sources"]:
        raise ValueError("Source changed during execution, raw result retained")
    if final:
        (DIR / "nominal.csv").write_bytes(csvfile.read_bytes())
        _store(DIR / "nominal.json", report)
    print(report["runs"], report["passed"], report["counts"])
    return report


def main():
    """Run explicitly requested software comparisons. No deployment actions."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=[
            "capture",
            "develop",
            "directions",
            "trim",
            "replay",
            "sensors",
            "challenges",
            "freeze",
            "holdout",
        ],
    )
    parser.add_argument(
        "--cartridge",
        type=Path,
        default=ROOT / "build/analysis/shore/preview/fleet/sim/cartridge.json",
    )
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--workers", type=int, default=4, choices=range(1, 33))
    args = parser.parse_args()
    WORK.mkdir(exist_ok=True, parents=True)
    if args.mode == "capture":
        capture(args.cartridge)
    elif not args.binary:
        parser.error("Supply the archived or candidate native binary")
    elif args.mode == "freeze":
        if MANIFEST.exists():
            raise ValueError("Already frozen")
        _store(MANIFEST, frozen(args.binary))
    else:
        execute(args.binary, args.mode, args.workers)


if __name__ == "__main__":
    main()
