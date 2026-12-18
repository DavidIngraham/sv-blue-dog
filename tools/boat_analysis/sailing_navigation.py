"""Bind the selected navigation stack to the existing sailing-loop command.

The original layout and airfoil studies pin sailing_loop.py by digest. Reuse its
job generator and execution backends intact. This adapter is the public launcher
for current voyages and records the selected sensor model for both platforms.
"""

from collections import Counter
from copy import copy
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import time

from . import sailing_loop as loop

MEMS = "BlueDogMemsNavigation::Inputs"
FILTER = "BlueDogMemsNavigation::Filter"
HEAVE = "BlueDogHeaveEstimation::Inputs"
TRIAL = {
    "current_profile": "BlueDogCurrentEstimation::Inputs",
    "wave_profile": "BlueDogWaveEstimation::Inputs",
    "contact_profile": "BlueDogContactEstimation::Inputs",
}
EFFECTS = "BlueDogEstimatorEffects::Inputs"
CONFIDENCE = "BlueDogTrackingConfidence::Inputs"
STATE_POWER = "BlueDogStatePower::Inputs"
DRIVE_ENERGY = "BlueDogDriveEnergy::Inputs"
POWER_SENSITIVITY = "BlueDogStatePower::Sensitivity"
GEARMOTOR = "BlueDogStatePower::Gearmotor"
LOW_POWER_CONTROL = "BlueDogLowPowerControl::Inputs"
WORM_INPUTS = "BlueDogWormDrive::Inputs"
WORM_MOTORS = "BlueDogWormDrive::Motors"
WORM_SEARCH = "BlueDogWormDrive::Search"
WORM_ASSEMBLY = "BlueDogWormAssembly::Inputs"
WORM_HARDWARE = "BlueDogWormAssembly::Hardware"
WORM_LARGER = "BlueDogWormAssembly::LargerMotor"
WORM_ASSEMBLY_SEARCH = "BlueDogWormAssembly::Search"
WING_HEALTH = "BlueDogWingHealth::Inputs"
CONTROL_MODES = ("damped", "adaptive")
ESTIMATORS = {
    "wave": ("baseline", "trial", "monitor"),
    "tracking": ("baseline", "trial", "guarded"),
    "current": ("baseline", "trial"),
}
SEARCHES = ("codesign", "optimize", "airfoil")


def arguments(parser):
    """Extend the original sail interface while preserving unversioned job input."""
    loop.arguments(parser)
    parser.add_argument(
        "--dynamic-power",
        action="store_true",
        help="measure state, control and drive loads separately on V2 economy voyages",
    )
    parser.add_argument(
        "--low-power-control",
        choices=CONTROL_MODES,
        help="select an experimental V2 economy control policy",
    )
    parser.add_argument(
        "--worm-drive",
        metavar="MOTOR_OR_FILE",
        help="W105 worm drive, e.g. 2250S012BX4, v2:2250S012BX4 with reporting, or a profile JSON file. Requires --policy economy and enables --dynamic-power",
    )
    parser.add_argument(
        "--wing-health-gap-ms",
        type=int,
        nargs=2,
        metavar=("START", "DURATION"),
        help="suppress V2 drive-health reports on this half-open time interval",
    )
    for family, choices in ESTIMATORS.items():
        parser.add_argument(
            f"--{family}-estimator",
            choices=choices,
            help=f"select the V2 {family} estimator independently. Omitted families use baseline",
        )
    parser.add_argument(
        "--estimation-trial",
        action="store_true",
        help="enable experimental wave, contact and current estimation on V2 navigation",
    )
    parser.add_argument(
        "--traffic-file",
        type=Path,
        help="JSON object specifying an optional second actor or sensor outages on V2",
    )
    parser.add_argument(
        "--navigation",
        choices=("mems", "legacy"),
        help="raw MEMS fusion by default. Archived --legacy-waves uses V1 unless overridden",
    )
    parser.add_argument(
        "--imu-gap-ms",
        type=int,
        nargs=2,
        metavar=("START", "DURATION"),
        help="withhold MEMS observations for this simulated interval in milliseconds",
    )


def _selectors(args):
    selected = {f: getattr(args, f"{f}_estimator") for f in ESTIMATORS}
    return (
        {f: mode or "baseline" for f, mode in selected.items()}
        if any(selected.values())
        else None
    )


def _check_options(args):
    selectors = _selectors(args)
    if args.wing_health_gap_ms and not args.worm_drive:
        raise ValueError("Wing health injection requires a V2 worm drive")
    if args.worm_drive and (args.rig or args.camber is not None):
        raise ValueError("The worm trial fixes rig and wing selection to W105")
    energy = args.dynamic_power or args.low_power_control or args.worm_drive
    if energy and (
        _mode(args) != "mems"
        or args.policy != "economy"
        or args.legacy_waves
        or (args.wing and args.wing.resolve() != loop.UPWIND_WING.resolve())
    ):
        raise ValueError(
            "Power trials require V2, --policy economy and the default wing"
        )
    if selectors and args.estimation_trial:
        raise ValueError(
            "Use independent estimator selectors or --estimation-trial, never both"
        )
    if (
        selectors
        and selectors["tracking"] != "baseline"
        and args.policy not in ("predictive", "economy")
    ):
        raise ValueError("Tracking selection requires --policy predictive or economy")
    if (
        args.navigation
        or args.imu_gap_ms
        or args.estimation_trial
        or args.traffic_file
        or energy
        or selectors
    ):
        if args.repeat:
            raise ValueError("Repeats preserve the saved navigation and sensor inputs")
        if args.scenario in SEARCHES:
            raise ValueError("The original search protocols use fixed navigation")
        if args.imu_gap_ms and _mode(args) == "legacy":
            raise ValueError("An IMU gap requires MEMS navigation")
        if (args.estimation_trial or args.traffic_file or selectors) and _mode(
            args
        ) == "legacy":
            raise ValueError("Estimation and traffic trials require MEMS navigation")


def _mode(args):
    return args.navigation or ("legacy" if args.legacy_waves else "mems")


def dynamic_power_inputs():
    """Return a fresh V2 state and drive budget to pair with the existing vessel loads."""
    from .model.runtime import analysis_values

    return dict(
        version=2,
        drive=analysis_values(DRIVE_ENERGY),
        electronics=analysis_values(STATE_POWER),
    )


def worm_profiles():
    """Bind each winding's native parameter column to a separate complete drive.

    Motor codes key the returned mapping. Profiles are SI except degrees C and
    millisecond fields. The common initial gear and wake settings can be varied
    on the native grid. Never replace an individual winding parameter in place.
    """
    from .model.runtime import analysis_values

    common = analysis_values(WORM_INPUTS)
    motors = dict(analysis_values(WORM_MOTORS))
    names = motors.pop("motor")
    if (
        not names
        or len(set(names)) != len(names)
        or any(len(values) != len(names) for values in motors.values())
        or common.keys() & motors.keys()
    ):
        raise ValueError("Inconsistent motor family columns")
    return {
        name: common | {key: values[i] for key, values in motors.items()}
        for i, name in enumerate(names)
    }


def worm_assemblies():
    """Bind one independently mutable V2 assembly per named motor winding.

    All original motor ratings survive. V2 changes the transmission,
    local reporting and bridge losses. Its additional motor has the same
    parameter convention as a column of the original motor catalogue.
    """
    from .model.runtime import analysis_values

    profiles = worm_profiles()
    larger = dict(analysis_values(WORM_LARGER))
    code = larger.pop("motor")
    if (
        code in profiles
        or larger.keys()
        != next(iter(profiles.values())).keys() - analysis_values(WORM_INPUTS).keys()
    ):
        raise ValueError("Unmatched or duplicate worm assembly motor")
    profiles[code] = analysis_values(WORM_INPUTS) | larger
    hardware = analysis_values(WORM_HARDWARE)
    v2 = analysis_values(WORM_ASSEMBLY)
    return {
        name: motor | hardware | dict(v2=dict(v2)) for name, motor in profiles.items()
    }


def worm_limits():
    """Return the V2 search bounds with unchanged W105 criteria inherited."""
    from .model.runtime import analysis_values

    return analysis_values(WORM_SEARCH) | analysis_values(WORM_ASSEMBLY_SEARCH)


def worm_grid():
    """Yield one identified geometry and fresh V2 drive per raw motor/gear combination.

    Geometries can give equivalent transfer functions. Preserve the individual
    tooth counts and pregear ratios for the subsequent fit review.
    """
    grid = worm_limits()
    starts = grid["starts"]
    assemblies = worm_assemblies()
    for motor, base in assemblies.items():
        for teeth, pre, q in product(
            grid["teeth"], grid["preRatios"], grid["quotients"]
        ):
            design = dict(
                motor=motor, teeth=teeth, preRatio=pre, starts=starts, quotient=q
            )
            yield (
                design,
                base
                | dict(
                    ratio=teeth * pre / starts,
                    leadRad=math.atan(starts / q),
                    v2=dict(base["v2"]),
                ),
            )
    # Keep the catalogued one-stage reduction and its input inertia paired
    # with the selected 32 mm motor. Other gears are custom hypotheses.
    motor = grid["matchedMotor"]
    for q in grid["quotients"]:
        yield (
            dict(
                motor=motor,
                teeth=grid["matchedTeeth"],
                preRatio=grid["matchedPreRatio"],
                starts=starts,
                quotient=q,
            ),
            _with_pinion(assemblies[motor], grid) | dict(leadRad=math.atan(starts / q)),
        )


def _with_pinion(motor, grid):
    """Bind both the rounded ratio and reflected input inertia for the 32GPT."""
    return motor | dict(
        ratio=grid["matchedRatio"],
        motorInertiaKgM2=grid["matchedInertiaKgM2"],
        v2=dict(motor["v2"]),
    )


def worm_v2_stress(profile, limits):
    """Construct named hardware challenges. Keep weather and mission inputs fixed.

    Powered applies the complete idle target including the sparse wing watch.
    The bare case removes all series chokes and retains the nominal ripple
    fraction. Ripple tests the full envelope with the nominal chokes.
    """
    from .optimization.worm import stress

    v = profile["v2"]
    pairs = stress(profile, limits)
    pairs["powered"]["standbyW"] -= v["monitorJ"] * 1000 / v["monitorMs"]
    adverse = v | dict(
        mosfetOhm=limits["highFetOhm"],
        chokeOhm=limits["highChokeOhm"],
        chokeH=limits["lowChokeH"],
        edgeS=limits["adverseEdgeS"],
        deadS=limits["adverseDeadS"],
        gateChargeC=limits["adverseChargeC"],
        parasiticF=limits["adverseF"],
        gateEfficiency=limits["lowGateEfficiency"],
    )
    pairs.update(
        standard=profile
        | dict(
            frictionCoefficient=limits["standardMu"],
            staticFrictionCoefficient=limits["standardStaticMu"],
        ),
        sag=profile | dict(railV=limits["lowRailV"]),
        lossyElectronics=profile | dict(activeW=limits["highActiveW"], v2=adverse),
        ripple=profile | dict(v2=v | dict(rippleFraction=limits["maxRippleFraction"])),
        bare=profile | dict(v2=v | dict(chokeH=0, chokeOhm=0)),
    )
    return {name: p | dict(v2=dict(p["v2"])) for name, p in pairs.items()}


def _check_health(gap):
    """Reject ambiguous or non-aligned faults on the independent health channel."""
    from .model.runtime import analysis_values

    period = analysis_values(WING_HEALTH)["periodMs"]
    if (
        not isinstance(gap, dict)
        or not gap
        or gap.keys() - {"dropFromMs", "dropToMs", "corruptMs"}
        or any(
            type(x) is not int or x < 0 or x > 2**53 - 1 or x % period
            for x in gap.values()
        )
    ):
        raise ValueError("Use modeled integer wing health reporting instants")
    if ("dropFromMs" in gap or "dropToMs" in gap) and (
        "dropFromMs" not in gap
        or "dropToMs" not in gap
        or gap["dropToMs"] <= gap["dropFromMs"]
        or gap["dropFromMs"] <= gap.get("corruptMs", -1) < gap["dropToMs"]
    ):
        raise ValueError("Wing health gap must have positive duration")


def _check_worm(w, motors, search):
    """Accept an entire matched winding and grid point, never arbitrary overrides."""
    from .optimization.worm import stress

    if not isinstance(w, dict) or any(
        type(x) not in (int, float) or not math.isfinite(x)
        for name, x in w.items()
        if name != "v2"
    ):
        raise ValueError("Expected a flat, finite worm profile")
    v2 = "v2" in w
    if v2 and (
        not isinstance(w["v2"], dict)
        or "positionTauS" not in search
        or w.get("positionTauS") not in search["positionTauS"]
        or w.get("speedTauS") not in search["speedTauS"]
        or any(
            type(x) not in (int, float) or not math.isfinite(x)
            for x in w["v2"].values()
        )
        or any(type(w["v2"].get(k)) is not int for k in ("breakawayMs", "monitorMs"))
    ):
        raise ValueError("Unknown worm assembly controls")
    starts = search["starts"]
    matched = v2 and w.get("ratio") == search["matchedRatio"]
    if (
        (
            not matched
            and not any(
                w.get("ratio") == teeth * pre / starts
                for teeth in search["teeth"]
                for pre in search["preRatios"]
            )
        )
        or not any(
            math.isclose(w.get("leadRad", 0), math.atan(starts / q), rel_tol=1e-14)
            for q in search["quotients"]
        )
        or w.get("sleepMs") not in search["sleepMs"]
        or w.get("wakeBandRad") not in search["wakeBandRad"]
    ):
        raise ValueError("Worm transmission or wake setting outside the search")
    varying = {k: w[k] for k in ("ratio", "leadRad", "sleepMs", "wakeBandRad")}
    if v2:
        varying["positionTauS"] = w["positionTauS"]
        varying["speedTauS"] = w["speedTauS"]
        stress = worm_v2_stress
    eligible = (
        [_with_pinion(motors[search["matchedMotor"]], search)]
        if matched
        else motors.values()
    )
    candidates = (motor | varying for motor in eligible)
    if not any(
        w == candidate or w in stress(candidate, search).values()
        for candidate in candidates
    ) or any(
        type(w[k]) is not int
        for k in ("polePairs", "sleepMs", "wakeMs", "stallMs", "dynoMs", "dynoRiseMs")
    ):
        raise ValueError("Worm drive differs from the identified motor family")


def _worm_selection(value):
    from .model.runtime import analysis_values

    if value.startswith("v2:"):
        key = value[3:]
        choices = worm_assemblies()
        if key not in choices:
            raise ValueError(f"Choose a V2 motor from {', '.join(choices)}")
        return choices[key]
    motors = worm_profiles()
    if value in motors:
        return motors[value]
    file = Path(value)
    if not file.is_file():
        raise ValueError(
            f"Choose an existing worm profile or one of {', '.join(motors)}"
        )
    w = json.loads(file.read_text(encoding="utf-8"))
    if isinstance(w, dict) and "v2" in w:
        _check_worm(w, worm_assemblies(), worm_limits())
    else:
        _check_worm(w, motors, analysis_values(WORM_SEARCH))
    return w


def power_profiles():
    """Build identified equipment sensitivities from a single immutable installation.

    Clock and cycle perturbations isolate processor assumptions. In the two
    drive variants each effective output torque constant scales with gearbox
    efficiency, preserving the back-EMF constant for the original reduction.
    All variants retain installed allocation floors in the full vessel meter.
    """
    from .model.runtime import analysis_values

    nominal = dynamic_power_inputs()
    e, d = nominal["electronics"], nominal["drive"]
    s = analysis_values(POWER_SENSITIVITY)

    def cycles(ratio):
        return {k: round(v * ratio) for k, v in e.items() if k.startswith("cycles")}

    def motors(kind):
        drive = d | dict(driveEfficiency=s[kind + "DriveConversion"])
        for axis in ("wing", "rudder"):
            gear = s[kind + axis.title() + "Gear"]
            drive[axis + "NmPerA"] *= gear / d[axis + "Gear"]
            drive[axis + "Gear"] = gear
            drive[axis + "FreeA"] *= s[kind + "FreeRatio"]
            drive[axis + "Ohm"] *= s[kind + "CopperRatio"]
        return drive

    efficient = e | dict(
        railEfficiency=s["highLoadEfficiency"],
        regulatorIdleW=s["lowIdleW"],
        gnssBoardW=s["lowBoardW"],
        busW=s["lowUartW"],
        residualSupportW=s["lowSupportW"],
        residualAttitudeW=s["lowAttitudeW"],
    )
    hot = (
        e
        | cycles(s["highCycleRatio"])
        | dict(
            runMA=s["warmRunMA"],
            sleepMA=s["warmSleepMA"],
            railEfficiency=s["lowLoadEfficiency"],
            regulatorIdleW=s["highIdleW"],
            gnssAcqS=s["highAcqS"],
            gnssBoardW=s["highBoardW"],
            busW=s["highUartW"],
            windW=s["highWindW"],
            residualSupportW=s["highSupportW"],
            residualAttitudeW=s["highAttitudeW"],
        )
    )
    fast = dict(clockMHz=s["fastMHz"], runMA=s["fastRunMA"], sleepMA=s["fastSleepMA"])
    sample = analysis_values(GEARMOTOR)
    if d["railV"] != sample["ratedV"]:
        raise ValueError("Motor calibration requires the reference 12 V supply")
    gearmotor = d | dict(
        wingLocked=sample["wingLocked"],
        wingFreeA=sample["freeA"],
        wingNmPerA=sample["shaftNmPerA"],
        wingGear=sample["effectiveGear"],
        wingOhm=sample["windingOhm"],
    )
    return {
        "nominal": nominal,
        "gearmotor": nominal | dict(drive=gearmotor),
        "lowCycles": nominal | dict(electronics=e | cycles(s["lowCycleRatio"])),
        "highCycles": nominal | dict(electronics=e | cycles(s["highCycleRatio"])),
        "fast": nominal | dict(electronics=e | fast),
        "rails": nominal | dict(electronics=efficient),
        "motors": nominal | dict(drive=motors("efficient")),
        "efficient": nominal | dict(electronics=efficient, drive=motors("efficient")),
        "efficientFast": nominal
        | dict(electronics=efficient | fast, drive=motors("efficient")),
        "adverse": nominal | dict(electronics=hot, drive=motors("lossy")),
    }


def navigation_inputs(mode="mems", gap_ms=None):
    """Bind a new V2 observation profile or select the V1 compatibility path.

    The model owns the nominal transport and error distribution. An optional
    (start, duration) in integer milliseconds withholds just the IMU packets.
    Controller tuning and estimated state are never simulation inputs.
    """
    from .model.runtime import analysis_values

    if mode == "legacy" and gap_ms is None:
        return dict(navigation=mode)
    if mode != "mems":
        raise ValueError("Expected mems or legacy without MEMS overrides")
    return dict(navigation=mode, sensor=_with_gap(analysis_values(MEMS), gap_ms))


def _with_gap(profile, gap_ms):
    if gap_ms is not None:
        start, duration = gap_ms
        if (
            type(start) is not int
            or type(duration) is not int
            or start < 0
            or duration <= 0
            or start + duration > 2**32 - 1
        ):
            raise ValueError(
                "Specify a nonnegative IMU gap start and positive duration in ms"
            )
        profile = profile | dict(imuGapStartMs=start, imuGapDurationMs=duration)
    return profile


def validate_navigation(rows):
    """Preserve historical V1 jobs and reject changed V2 sensor assumptions."""
    nominal = profiles = None
    worm_layout = assemblies = None
    for row in rows:
        mode = row.get("navigation", "legacy")
        if "dynamic_power" in row or "low_power_control" in row:
            if mode != "mems" or row.get("policy") != "economy" or not row.get("power"):
                raise ValueError("Power trials require V2 economy and a vessel budget")
            if (
                "low_power_control" in row
                and row["low_power_control"] not in CONTROL_MODES
            ):
                raise ValueError("Unknown power control selection")
            if "dynamic_power" in row:
                if profiles is None:
                    profiles = power_profiles()
                if row["dynamic_power"] not in profiles.values():
                    raise ValueError(
                        "Saved state or drive budget differs from the current model"
                    )
        v2 = isinstance(row.get("worm"), dict) and "v2" in row["worm"]
        if "worm_health" in row:
            if not v2:
                raise ValueError("Wing health injection requires a V2 worm drive")
            _check_health(row["worm_health"])
        if "worm" in row:
            from . import wing_feedback
            from .model.runtime import analysis_values

            if worm_layout is None:
                *_, worm_layout, sections = wing_feedback._inputs()
                motors = worm_profiles()
                search = analysis_values(WORM_SEARCH)
                budget = dynamic_power_inputs()
            if (
                row.get("dynamic_power") != budget
                or row.get("rig") != worm_layout
                or row.get("section") not in sections
            ):
                raise ValueError(
                    "Saved worm trial requires the W105 installation and dynamic power"
                )
            if v2:
                if assemblies is None:
                    assemblies = worm_assemblies()
                    limits = worm_limits()
                _check_worm(row["worm"], assemblies, limits)
            else:
                _check_worm(row["worm"], motors, search)
        if type(row.get("estimation_trial", False)) is not bool:
            raise ValueError("Expected a boolean estimation_trial flag")
        if "traffic" in row and not isinstance(row["traffic"], dict):
            raise ValueError("Expected a traffic JSON object")
        if "estimators" in row:
            s = row["estimators"]
            if (
                mode != "mems"
                or row.get("estimation_trial")
                or not isinstance(s, dict)
                or s.keys() != ESTIMATORS.keys()
                or any(s[f] not in choices for f, choices in ESTIMATORS.items())
                or s["tracking"] != "baseline"
                and row.get("policy") not in ("predictive", "economy")
            ):
                raise ValueError("Invalid V2 estimator selection")
        if mode != "mems" and (row.get("estimation_trial") or "traffic" in row):
            raise ValueError("Estimation and traffic trials require MEMS navigation")
        if mode == "legacy" and "sensor" not in row:
            continue
        sensor = row.get("sensor")
        if mode != "mems" or not isinstance(sensor, dict):
            raise ValueError("Saved navigation and sensor schemas disagree")
        gap = (sensor.get("imuGapStartMs"), sensor.get("imuGapDurationMs"))
        if nominal is None:
            nominal = navigation_inputs()["sensor"]
        if sensor != _with_gap(nominal, gap if gap != (0, 0) else None):
            raise ValueError("Saved MEMS profile differs from the current model")


def jobs(args, c, water=None):
    """Extend new voyages only. Preserve original job contents on replay."""
    _check_options(args)
    if args.worm_drive:
        worm = _worm_selection(args.worm_drive)
        if args.drive_rate not in (None, worm["loadedRateRadS"]):
            raise ValueError("Worm drive requires the W105 loaded rate")
        args = copy(args)
        args.drive_rate = worm["loadedRateRadS"]
    rows = loop.jobs(args, c, water)
    if args.repeat:
        validate_navigation(rows)
        return rows
    settings = navigation_inputs(_mode(args), args.imu_gap_ms)
    if args.dynamic_power or args.worm_drive:
        settings["dynamic_power"] = dynamic_power_inputs()
    if args.worm_drive:
        settings["worm"] = worm
        if args.wing_health_gap_ms:
            if "v2" not in worm:
                raise ValueError("Wing health injection requires a V2 worm drive")
            start, duration = args.wing_health_gap_ms
            gap = dict(dropFromMs=start, dropToMs=start + duration)
            _check_health(gap)
            settings["worm_health"] = gap
    if args.low_power_control:
        settings["low_power_control"] = args.low_power_control
    if args.estimation_trial:
        settings["estimation_trial"] = True
    if selectors := _selectors(args):
        settings["estimators"] = selectors
    if args.traffic_file:
        traffic = json.loads(args.traffic_file.read_text(encoding="utf-8"))
        if not isinstance(traffic, dict):
            raise ValueError("Expected a traffic JSON object")
        settings["traffic"] = traffic
    return [job | settings for job in rows]


def _inputs(args):
    """Pin the application, sensor transport, frontend and selected model sources."""
    from .evidence.records import source_hashes
    from .optimization import installation, rig, section, wing

    crate = loop.CRATE
    sources = [
        *sorted((crate / "src").rglob("*.rs")),
        *(
            crate / p
            for p in ("Cargo.toml", "Cargo.lock", ".cargo/config.toml", "memory.x")
        ),
        *sorted(p for p in (crate / "replay").glob("*") if p.is_file()),
        Path(__file__),
        Path(__file__).with_name("cli.py"),
        Path(loop.__file__),
        Path(installation.__file__),
        Path(rig.__file__),
        *section.sources(),
    ]
    if args.wing:
        sources.extend([*wing.sources(), args.wing.resolve()])
        if args.wing.resolve() == loop.UPWIND_WING.resolve():
            sources.extend(wing.candidate_sources())
    if args.worm_drive or args.repeat:
        sources.append(Path(wing.__file__).with_name("worm.py"))
    return source_hashes(sources)


def _native(out, batch, args):
    """Run a native batch and check exact deterministic outputs on replay."""
    from .optimization import rig

    binary = loop.build()
    executable = loop.CRATE / binary
    digest = hashlib.sha256(executable.read_bytes()).hexdigest()
    start = time.monotonic()
    rows = loop.execute(binary, batch)
    elapsed = time.monotonic() - start
    if digest != hashlib.sha256(executable.read_bytes()).hexdigest():
        raise ValueError("Sailing executable changed during the run")
    if args.repeat:
        prior = args.repeat.with_name("results.json")
        if prior.exists():
            old = json.loads(prior.read_text())
            if any(
                [r[key] for r in rows] != [r[key] for r in old]
                for key in ("job", "metrics", "trace")
            ):
                raise ValueError("Repeat differs from recorded jobs, metrics or trace")
    if args.replay:
        job = rows[0]["job"]
        loop.bundle_html(
            out / "replay.html",
            "view",
            dict(
                row=rows[0],
                config=rig.display(batch["config"], job.get("rig")),
                pivot=job.get("rig", {}).get("pivot", loop.wing_pivot()),
            ),
            "sailing replay",
        )
    loop.write(out / "results.json", rows)
    print(out.resolve(), dict(Counter(row["metrics"]["terminal"] for row in rows)))
    if len(rows) == 1:
        print(rows[0]["metrics"])
    return dict(executable=digest, elapsed_seconds=elapsed)


def run(args):
    """Execute the CLI voyage, reserving original search protocols for their studies."""
    from .evidence.records import validate
    from .model.install import REVISION
    from .optimization import rig, section

    _check_options(args)
    if args.scenario in SEARCHES:
        return loop.run(args)
    loop.check_options(args)
    if not 1 <= args.workers <= 32:
        raise ValueError("Expected 1..32 workers")
    if args.wing and (
        args.camber is not None or args.rig or args.repeat or args.legacy_waves
    ):
        raise ValueError("Use --wing alone for a new JONSWAP trial")
    if args.panels:
        raise ValueError("Use --panels only with codesign")
    hashes = _inputs(args)
    c, water = loop.configuration(), loop.spectrum()
    rows = jobs(args, c, water)
    if args.replay and (len(rows) != 1 or not rows[0]["trace"]):
        raise ValueError("Replay needs one traced job")
    config = [loop.CONFIG, loop.MASS, loop.SPECTRUM, rig.TRIAL, section.TRIAL, HEAVE]
    if any("power" in row for row in rows):
        config.append(loop.POWER)
    if any("dynamic_power" in row for row in rows):
        config.extend((STATE_POWER, DRIVE_ENERGY, POWER_SENSITIVITY, GEARMOTOR))
    if any("worm" in row for row in rows):
        config.extend(
            (WORM_INPUTS, WORM_MOTORS, WORM_SEARCH, "BlueDogWingFeedback::Candidate")
        )
    if any("v2" in row.get("worm", {}) for row in rows):
        config.extend(
            (
                WORM_ASSEMBLY,
                WORM_HARDWARE,
                WORM_LARGER,
                WORM_ASSEMBLY_SEARCH,
                WING_HEALTH,
            )
        )
    if any("low_power_control" in row for row in rows):
        config.append(LOW_POWER_CONTROL)
    if any(row.get("navigation") == "mems" for row in rows):
        config.extend((MEMS, FILTER))
    if any(row.get("estimation_trial") for row in rows):
        config.extend(TRIAL.values())
    if selections := [row["estimators"] for row in rows if "estimators" in row]:
        config.append(EFFECTS)
        for family, profile in (
            ("wave", "wave_profile"),
            ("tracking", "contact_profile"),
            ("current", "current_profile"),
        ):
            if (
                any(s[family] != "baseline" for s in selections)
                and TRIAL[profile] not in config
            ):
                config.append(TRIAL[profile])
        if any(s["tracking"] == "guarded" for s in selections):
            config.append(CONFIDENCE)
    batch = dict(
        schema=1, config=c, jobs=rows, workers=1 if args.browser else args.workers
    )
    identity = dict(
        configuration=config,
        runtime=REVISION,
        sources=hashes,
        compiler=loop.invoke("rustc", "-Vv").decode(),
        flags="cargo build --release --locked --bin river",
    )
    if any("worm" in row for row in rows):
        # Identify the exact parsed file contents even if the input lives
        # outside the checkout. Replay binds the same settings in batch.json.
        identity["worm_profiles"] = sorted(
            {
                hashlib.sha256(
                    json.dumps(row["worm"], sort_keys=True, allow_nan=False).encode()
                ).hexdigest()
                for row in rows
                if "worm" in row
            }
        )
    out = args.output or loop.WORK / time.strftime("%Y%m%d-%H%M%S")
    out.mkdir(exist_ok=False, parents=True)
    loop.write(out / "batch.json", batch)
    if args.browser:
        identity["flags"] += " --target wasm32-unknown-unknown"
        identity["executable"] = loop.browser(out, batch, water, args, identity)
        print((out / "sail.html").resolve())
    else:
        identity.update(_native(out, batch, args))
    validate(hashes)
    identity["artifacts"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in out.iterdir()
        if p.is_file()
    }
    loop.write(out / "provenance.json", identity)
