"""Dock-supported river sorties on the shared sailing and wave environment.

Coordinates are east/north metres, headings mathematical radians, time seconds,
energy Wh. Native SysML owns force combination, energy, reserve allowance and
capture admission; Python owns geometry, finite heading slew and cycle state.
This is a mean-force kinematic sensitivity screen, not six-DOF dock dynamics.
"""

from types import SimpleNamespace
import math

import numpy as np
from shapely.geometry import LineString, Point, box
from sysml_python import execution_session

from ..environment.surface import SeaHistory
from ..generated import (
    dock_capture,
    dock_power,
    dock_propulsion,
    dock_return,
    monitoring_opportunity,
    wave_screen,
)
from .monitoring import MonitoringWeather, validate_configuration
from .sailing_performance import conceptual_speeds


class DockEnvironment:
    """Pair weather and persistent directional seas, including imposed faults.

    Baseline uses a westward river current and locally generated wind waves.
    ``no_waves`` is an ablation; ``adverse_waves`` imposes upriver waves on days
    three through six. ``outages`` removes shore power for that interval;
    ``capture_fault`` separately interrupts latch availability. Events have no
    assigned probability.
    """

    def __init__(self, passage, c, hours, seed, profile):
        if profile not in (
            "baseline",
            "no_waves",
            "adverse_waves",
            "outages",
            "capture_fault",
        ):
            raise ValueError("Unknown dock environment profile")
        self.c, self.profile = c, profile
        offset = c["weatherStartHours"][-1]
        self.weather = MonitoringWeather(
            passage["weather"], c, hours, seed, "baseline", offset
        )
        self.sea = SeaHistory(self.weather.base, [c["fetchM"], c["seaGrowthHours"]])

    def at(self, seconds):
        """Return the shared wind/solar/current magnitudes."""
        return self.weather.at(seconds)

    def waves(self, seconds):
        """Return Hs m, absolute period s and compass propagation degrees."""
        c = self.c
        if self.profile == "no_waves":
            return []
        if (
            self.profile == "adverse_waves"
            and c["adverseStartS"] <= seconds < c["adverseEndS"]
        ):
            return [
                (
                    c["adverseWaveHeightM"],
                    c["adverseWavePeriodS"],
                    c["adverseWaveToDeg"],
                )
            ]
        return self.sea.at(seconds + self.weather.offset)

    def charger_available(self, seconds):
        """Power loss does not break the mechanical latch."""
        return not (
            self.profile == "outages"
            and self.c["outageStartS"] <= seconds < self.c["outageEndS"]
        )

    def latch_available(self, seconds):
        """Imposed unavailable latch blocks every attempt during its interval."""
        return not (
            self.profile == "capture_fault"
            and self.c["failedCaptureStartS"] <= seconds < self.c["failedCaptureEndS"]
        )

    def sensor_available(self, seconds):
        """Payload absence is independent of docking faults."""
        return self.weather.sensor_available(seconds)


def validate_dock_configuration(c, concept, task, hours, step):
    """Reject absent/invalid resources, geometry and cycle thresholds early."""
    validate_configuration(
        c, dict(sail=concept["sail"], motor=True, moored=False), task, hours, step
    )
    positive = (
        "resistanceNPerMps2",
        "motorMaxThrustN",
        "hullLengthM",
        "hullBeamM",
        "fetchM",
        "seaGrowthHours",
        "turnRateDegS",
        "captureRadiusM",
        "approachRadiusM",
        "captureDwellS",
        "captureTimeoutS",
        "retryDelayS",
        "dockMaxCurrentMps",
        "dockMaxWindMps",
        "dockMaxWaveM",
        "dockMaxSpeedMps",
        "dockShelterRadiusM",
        "chargerW",
        "releaseWh",
        "maximumSortieS",
        "returnSpeedMps",
        "observationMaxWaveM",
        "adverseWavePeriodS",
    )
    nonnegative = (
        "waveResistanceCoefficient",
        "dockIdleW",
        "returnMarginWh",
        "freeboardM",
        "wingRootM",
        "appendageImmersionM",
        "adverseWaveHeightM",
    )
    if any(not math.isfinite(c[k]) or c[k] <= 0 for k in positive):
        raise ValueError("Dock positive inputs must be finite and positive")
    if any(not math.isfinite(c[k]) or c[k] < 0 for k in nonnegative):
        raise ValueError("Dock nonnegative inputs must be finite")
    if any(
        not 0 < c[k] <= 1
        for k in ("chargerEfficiency", "dockCurrentFactor", "dockWaveFactor")
    ):
        raise ValueError("Invalid dock efficiency or shelter factor")
    if not c["reserveWh"] < c["releaseWh"] <= c["capacityWh"]:
        raise ValueError("Release threshold outside storage envelope")
    if not c["captureRadiusM"] < c["approachRadiusM"] <= c["dockShelterRadiusM"]:
        raise ValueError("Capture, approach and shelter radii are unordered")
    if (
        c["captureTimeoutS"] < c["captureDwellS"]
        or c["maximumAttempts"] < 1
        or int(c["maximumAttempts"]) != c["maximumAttempts"]
    ):
        raise ValueError("Invalid attempt timing or count")
    if not math.isfinite(concept["rigDragFactor"]) or concept["rigDragFactor"] < 1:
        raise ValueError("Invalid rig resistance multiplier")
    for start, end in (
        ("outageStartS", "outageEndS"),
        ("failedCaptureStartS", "failedCaptureEndS"),
        ("adverseStartS", "adverseEndS"),
    ):
        if not 0 <= c[start] < c[end] or not math.isfinite(c[end]):
            raise ValueError("Invalid event interval")
    if not all(math.isfinite(v) for v in c["dockXY"]):
        raise ValueError("Invalid dock position")


def wave_load(c, trains, heading, speed, shelter=1):
    """Reuse native mean resistance; return load N, local Hs m and coverage.

    Wind waves are generated locally, so no unobserved spatial current transition
    is applied to their height. WaveScreen still computes directional encounter
    and added resistance. Steepness/blocking failure is never treated as calm.
    """
    total = height2 = 0.0
    covered = True
    for height, period, bearing in trains:
        if (
            not all(math.isfinite(v) for v in (height, period, bearing))
            or height < 0
            or period <= 0
        ):
            raise ValueError("Invalid wave observation")
        cosine = math.cos(math.radians(90 - bearing) - heading)
        out = wave_screen(
            x=[
                height * shelter,
                period,
                0,
                c["hullLengthM"],
                c["hullBeamM"],
                speed,
                cosine,
                c["waveResistanceCoefficient"],
                c["freeboardM"],
                c["wingRootM"],
                c["appendageImmersionM"],
                9.80665,
                1000,
            ]
        ).as_array()
        total += float(out[3])
        height2 += float(out[0]) ** 2
        covered &= out[4] > 0 and out[5] >= 0
    return total, math.sqrt(height2), bool(covered)


def motion(
    c,
    concept,
    passage,
    position,
    target,
    heading,
    state,
    trains,
    dt,
    dock,
    returning,
    propulsion=None,
):
    """Resolve shared-heading sail and motor forces with finite heading slew.

    Sail is furled in the approach area; residual rig drag remains. Ideal sail
    depowering caps thrust at demand. Surge acceleration, leeway and rig actuator
    energy are not resolved. No sail-speed plus motor-speed addition is used.
    """
    range_dock = float(np.linalg.norm(position - dock))
    fraction = min(1.0, range_dock / c["dockShelterRadiusM"])
    current_factor = c["dockCurrentFactor"] + (1 - c["dockCurrentFactor"]) * fraction
    shelter = c["dockWaveFactor"] + (1 - c["dockWaveFactor"]) * fraction
    current = np.array([-state.current_mps * current_factor, 0.0])
    delta = target - position
    speed_limit = c["surveySpeedMps"]
    if returning and range_dock <= c["approachRadiusM"]:
        speed_limit = c["dockMaxSpeedMps"]
    desired = delta / max(dt, float(np.linalg.norm(delta)) / speed_limit)
    water = desired - current
    desired_heading = math.atan2(water[1], water[0])
    error = (desired_heading - heading + math.pi) % (2 * math.pi) - math.pi
    heading += float(
        np.clip(
            error,
            -math.radians(c["turnRateDegS"]) * dt,
            math.radians(c["turnRateDegS"]) * dt,
        )
    )
    unit = np.array([math.cos(heading), math.sin(heading)])
    requested = max(0.0, float(water @ unit))
    sail_enabled = concept["sail"] and not (
        returning and range_dock <= c["approachRadiusM"]
    )
    if propulsion is not None:
        return propulsion.movement(
            requested,
            heading,
            state,
            current,
            [(h * shelter, p, b) for h, p, b in trains],
            sail_enabled,
            concept["rigDragFactor"],
        )
    relative = (math.degrees(heading) - (90 - state.wind_from_deg) + 180) % 360 - 180
    polar = float(conceptual_speeds(passage, state.wind_mps, relative))
    added, height, covered = wave_load(c, trains, heading, requested, shelter)
    sail_enabled = concept["sail"] and not (
        returning and range_dock <= c["approachRadiusM"]
    )
    speed, power, sail, motor = map(
        float,
        dock_propulsion(
            x=[
                requested,
                polar,
                c["resistanceNPerMps2"],
                concept["rigDragFactor"],
                c["motorCoefficientW"],
                c["motorMaxThrustN"],
                added,
                float(sail_enabled),
            ]
        ).as_array(),
    )
    return SimpleNamespace(
        velocity=unit * speed + current,
        heading=heading,
        power=power,
        sail=sail,
        motor=motor,
        height=height,
        covered=covered,
        current=float(np.linalg.norm(current)),
    )


def return_allowance(c, position, dock):
    """Native pessimistic planning allowance; not a proven return guarantee."""
    max_power = (
        c["motorCoefficientW"] * (c["motorMaxThrustN"] / c["resistanceNPerMps2"]) ** 1.5
    )
    return float(
        dock_return(
            x=[
                float(np.linalg.norm(position - dock)),
                c["returnSpeedMps"],
                c["maximumAttempts"] * (c["captureTimeoutS"] + c["retryDelayS"]),
                max_power,
                c["baseLoadW"] + c["payloadW"],
                c["dischargeEfficiency"],
                c["returnMarginWh"],
            ]
        ).as_array()[0]
    )


@execution_session()
def simulate_docked(
    c, concept, passage, environment, *, task, hours, step=None, propulsion=None
):
    """Execute a fresh dock/sortie campaign and return raw facts and event history.

    One sortie may launch per six-hour window. Transects visit start/end/start;
    station sorties last at most the configured sortie duration. Incomplete work
    returns at the window boundary. Capture needs continuous valid dwell and may
    retry; exhausting attempts terminates with recovery required. A confirmed
    latch holds during charging outages. No battery/position reset occurs.
    An optional propulsion provider replaces only the movement force calculation;
    its motion-domain and observation flags remain active in the cycle policy.
    """
    step = c["stepSeconds"] if step is None else step
    validate_dock_configuration(c, concept, task, hours, step)
    dock = np.array(c["dockXY"], dtype=float)
    ends = np.array(c["transectXY"], dtype=float).reshape(2, 2)
    station = np.array(c["stationXY"], dtype=float)
    water = box(*c["waterBoundsM"])
    if not water.covers(LineString([dock, *ends, station])):
        raise ValueError("Dock/survey geometry outside study reach")
    area = LineString(ends).buffer(c["transectHalfWidthM"])
    position, heading = dock.copy(), 0.0
    horizon, stored = hours * 3600, c["initialWh"]
    time = dwell = opportunity = gap = longest = motor_wh = grid_wh = docked_s = (
        combined_s
    ) = distance = 0.0
    minimum = stored
    circuits = observed_circuits = captures = failed = attempts = 0
    phase, termination = "docked", "horizon"
    used_window = -1
    stage = 0
    launched = capture_elapsed = capture_dwell = retry_until = 0.0
    valid_circuit = True
    history, events = [], []
    last_wave_diagnostic = None
    last_save = -3600.0
    boundaries = [
        c[k]
        for k in (
            "outageStartS",
            "outageEndS",
            "failedCaptureStartS",
            "failedCaptureEndS",
            "adverseStartS",
            "adverseEndS",
        )
    ]

    def transition(next_phase, reason):
        nonlocal phase
        if phase != next_phase:
            events.append(
                dict(
                    timeS=time,
                    previous=phase,
                    phase=next_phase,
                    reason=reason,
                    storedWh=stored,
                    positionM=position.tolist(),
                )
            )
            phase = next_phase

    while time < horizon - 1e-7:
        window = int(time // c["revisitSeconds"])
        state, trains = environment.at(time), environment.waves(time)
        if (
            not all(math.isfinite(v) for v in vars(state).values())
            or min(state.wind_mps, state.current_mps, state.solar_fraction) < 0
        ):
            raise ValueError("Missing or invalid environmental observation")
        if phase == "docked":
            _, dock_height, covered = wave_load(
                c, trains, heading, 0, c["dockWaveFactor"]
            )
            launch_envelope = bool(
                dock_capture(
                    x=[
                        0,
                        c["captureRadiusM"],
                        0,
                        c["dockMaxSpeedMps"],
                        state.current_mps * c["dockCurrentFactor"],
                        c["dockMaxCurrentMps"],
                        state.wind_mps,
                        c["dockMaxWindMps"],
                        dock_height,
                        c["dockMaxWaveM"],
                        float(environment.latch_available(time)),
                    ]
                ).as_array()[0]
            )
            if (
                stored >= c["releaseWh"] - 1e-8
                and window != used_window
                and launch_envelope
                and covered
            ):
                used_window, stage, launched, attempts = window, 0, time, 0
                dwell, valid_circuit = 0.0, True
                transition("survey", "scheduled_release")
        if phase == "survey":
            reason = None
            if window != used_window or time - launched >= c["maximumSortieS"]:
                reason = "sortie_deadline"
            elif stored - c["reserveWh"] <= return_allowance(c, position, dock):
                reason = "return_allowance"
            if reason:
                transition("return", reason)
                dwell = 0
        dt = min(
            step if phase != "docked" else 3600,
            horizon - time,
            (math.floor(time / 3600) + 1) * 3600 - time,
            (window + 1) * c["revisitSeconds"] - time,
        )
        if phase == "capture":
            dt = min(dt, c["captureTimeoutS"] - capture_elapsed)
            if capture_dwell > 0:
                dt = min(dt, c["captureDwellS"] - capture_dwell)
        elif phase == "retry":
            dt = min(dt, retry_until - time)
        for boundary in boundaries + (
            [launched + c["maximumSortieS"]] if phase == "survey" else []
        ):
            if time < boundary < time + dt:
                dt = boundary - time
        previous = position.copy()
        phase_before = phase
        if phase == "docked":
            movement = SimpleNamespace(
                velocity=np.zeros(2),
                power=0.0,
                sail=0.0,
                motor=0.0,
                height=dock_height,
                covered=covered,
                current=0.0,
            )
            bus = c["dockIdleW"]
            # Draw only demand accepted by the charger/storage; no full-charge waste credit.
            dc = (
                max(
                    0.0,
                    min(
                        c["chargerW"],
                        c["chargeLimitW"] / c["chargeEfficiency"]
                        + bus
                        - c["solarPeakW"] * state.solar_fraction,
                    ),
                )
                if environment.charger_available(time)
                and stored < c["releaseWh"] - 1e-8
                else 0.0
            )
        else:
            target = station if task == "station" else ends[0 if stage in (0, 2) else 1]
            if phase in ("return", "capture", "retry"):
                target = dock
            movement = motion(
                c,
                concept,
                passage,
                position,
                target,
                heading,
                state,
                trains,
                dt,
                dock,
                phase != "survey",
                propulsion,
            )
            heading = movement.heading
            last_wave_diagnostic = getattr(movement, "wave_result", None)
            bus, dc = c["baseLoadW"] + c["payloadW"] + movement.power, 0.0
            if not movement.covered:
                termination = "wave_model_outside_domain"
                break
            if phase == "survey" and movement.height > c["observationMaxWaveM"]:
                transition("return", "observation_wave_limit")
        power = dock_power(
            x=[
                stored,
                c["capacityWh"],
                c["reserveWh"],
                bus,
                c["solarPeakW"] * state.solar_fraction,
                dc,
                c["chargeEfficiency"],
                c["dischargeEfficiency"],
                c["chargeLimitW"],
                c["selfLossW"],
                dt,
                float(phase == "docked"),
            ]
        ).as_array()
        if phase == "docked" and stored < c["releaseWh"] - 1e-8 and power[2] > 0:
            dt = min(dt, (c["releaseWh"] - stored) * 3600 / float(power[2]))
            power = dock_power(
                x=[
                    stored,
                    c["capacityWh"],
                    c["reserveWh"],
                    bus,
                    c["solarPeakW"] * state.solar_fraction,
                    dc,
                    c["chargeEfficiency"],
                    c["dischargeEfficiency"],
                    c["chargeLimitW"],
                    c["selfLossW"],
                    dt,
                    1,
                ]
            ).as_array()
        stored, usable = float(power[0]), float(power[1])
        position += movement.velocity * usable
        segment = LineString([previous, position])
        in_domain = water.covers(segment)
        sensor_ok = environment.sensor_available(time)
        if task == "station":
            geometry = (
                max(
                    np.linalg.norm(previous - station),
                    np.linalg.norm(position - station),
                )
                <= c["stationRadiusM"]
            )
        else:
            geometry = (
                stage in (1, 2)
                and area.covers(segment)
                and np.linalg.norm(movement.velocity) > 0
            )
        eligible = (
            phase == "survey"
            and geometry
            and in_domain
            and sensor_ok
            and movement.height <= c["observationMaxWaveM"]
            and getattr(movement, "observation_ok", True)
        )
        if (
            phase == "survey"
            and task == "transect"
            and stage in (1, 2)
            and not eligible
        ):
            valid_circuit = False
        dwell, observed = map(
            float,
            monitoring_opportunity(
                x=[
                    usable,
                    dwell,
                    c["stationDwellSeconds"] if task == "station" else 0,
                    float(eligible),
                    float(sensor_ok),
                ]
            ).as_array(),
        )
        if observed:
            longest, gap = max(longest, gap + usable - observed), 0.0
        else:
            gap += usable
        opportunity += observed
        motor_wh += movement.power * usable / 3600
        grid_wh += dc / c["chargerEfficiency"] * usable / 3600
        docked_s += usable if phase == "docked" else 0
        combined_s += usable if movement.sail > 1e-8 and movement.motor > 1e-8 else 0
        distance += float(np.linalg.norm(position - previous))
        minimum = min(minimum, stored)
        time += usable
        if (
            phase == "survey"
            and task == "transect"
            and np.linalg.norm(position - target) <= c["stationRadiusM"]
        ):
            stage += 1
            if stage == 3:
                circuits += 1
                observed_circuits += int(valid_circuit)
                transition("return", "circuit_complete")
        if (
            phase == "return"
            and np.linalg.norm(position - dock) <= c["approachRadiusM"]
        ):
            attempts += 1
            capture_elapsed = capture_dwell = 0.0
            transition("capture", "approach_entered")
        elif phase == "retry" and time >= retry_until - 1e-8:
            attempts += 1
            capture_elapsed = capture_dwell = 0.0
            transition("capture", "retry_due")
        elif phase == "capture" and phase_before == "capture":
            # Entire interval must meet pose/speed/weather/latch limits.
            admitted = bool(
                dock_capture(
                    x=[
                        max(
                            float(np.linalg.norm(previous - dock)),
                            float(np.linalg.norm(position - dock)),
                        ),
                        c["captureRadiusM"],
                        float(np.linalg.norm(movement.velocity)),
                        c["dockMaxSpeedMps"],
                        movement.current,
                        c["dockMaxCurrentMps"],
                        state.wind_mps,
                        c["dockMaxWindMps"],
                        movement.height,
                        c["dockMaxWaveM"],
                        float(environment.latch_available(time - usable)),
                    ]
                ).as_array()[0]
            )
            capture_elapsed += usable
            capture_dwell = capture_dwell + usable if admitted else 0.0
            if capture_dwell >= c["captureDwellS"] - 1e-8:
                captures += 1
                transition("docked", "capture_confirmed")
            elif capture_elapsed >= c["captureTimeoutS"] - 1e-8:
                failed += 1
                if attempts >= c["maximumAttempts"]:
                    termination = "capture_attempts_exhausted_recovery_required"
                    break
                retry_until = time + c["retryDelayS"]
                transition("retry", "capture_timeout")
        if time - last_save >= 3600 or phase != phase_before or usable < dt:
            history.append(
                [
                    time,
                    *position,
                    stored,
                    phase,
                    opportunity,
                    circuits,
                    motor_wh,
                    grid_wh,
                ]
            )
            last_save = time
        if not in_domain:
            termination = "left_analysis_reach"
            break
        if usable < dt - 1e-8 or stored <= c["reserveWh"] + 1e-8:
            termination = "reserve_reached_recovery_required"
            break
    return dict(
        horizonS=horizon,
        opportunityS=opportunity,
        longestGapS=max(longest, gap + horizon - time),
        circuits=circuits,
        scheduledCircuits=math.ceil(horizon / c["revisitSeconds"])
        if task == "transect"
        else 0,
        motorWh=motor_wh,
        minimumWh=minimum,
        termination=termination,
        elapsedS=time,
        gridWh=grid_wh,
        dockedS=docked_s,
        successfulCaptures=captures,
        failedCaptures=failed,
        combinedThrustS=combined_s,
        completedObservationCircuits=observed_circuits,
        distanceM=distance,
        history=history,
        events=events,
        lastWaveDiagnostic=last_wave_diagnostic,
    )
