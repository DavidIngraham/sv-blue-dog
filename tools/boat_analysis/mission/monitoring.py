"""Multiweek observation execution using Blue Dog's sailing environment components.

The conceptual controller selects sailing, electric movement or fixed retention.
Coordinates are local east/north metres, time seconds, velocity m/s and storage Wh.
WeatherHistory, route-current direction, conceptual/candidate sailing performance
and native mission energy are shared with the passage simulator. This is a
kinematic coverage experiment, not a navigation/safety or scientific instrument
simulation. Python integrates motion and tracks schedule geometry; native SysML
owns power, reserve truncation, dwell eligibility and result assessment.
"""

from dataclasses import replace
import math

import numpy as np
from shapely import covers, linestrings, prepare
from shapely.geometry import LineString, Point, box
from sysml_python import execution_session

from ..environment.trajectories import WeatherHistory
from ..generated import monitoring_opportunity, monitoring_power
from .candidate import Performance
from .engine import direction
from .sailing_performance import conceptual_speeds


class MonitoringWeather:
    """Wrap the shared hourly generator with explicit, reproducible stress periods.

    ``baseline`` retains its paired history. ``calm_cloud`` imposes the configured
    calm/current/cloud interval. ``faults`` adds a sensor outage and latched mooring
    loss. No frequency or probability is assigned to these imposed events.
    """

    def __init__(self, parameters, config, hours, seed, profile, offset_hours):
        if profile not in ("baseline", "calm_cloud", "faults"):
            raise ValueError("Unknown monitoring environment profile")
        self.base = WeatherHistory(parameters, hours + offset_hours, seed, True)
        self.config, self.profile, self.offset = config, profile, offset_hours * 3600

    def at(self, seconds):
        """Return the shared state, applying only the declared stress override."""
        state = self.base.at(seconds + self.offset)
        c = self.config
        if (
            self.profile == "calm_cloud"
            and c["stressStartS"] <= seconds < c["stressEndS"]
        ):
            state = replace(
                state,
                wind_mps=0.0,
                current_mps=c["stressCurrentMps"],
                solar_fraction=state.solar_fraction * c["stressSolarFraction"],
            )
        return state

    def sensor_available(self, seconds):
        """The specified outage is half-open; recovery starts a fresh dwell."""
        c = self.config
        return not (
            self.profile == "faults"
            and c["sensorOutageStartS"] <= seconds < c["sensorOutageEndS"]
        )

    def mooring_failed(self, seconds):
        """An imposed mooring failure is permanent for this deployment."""
        return self.profile == "faults" and seconds >= self.config["mooringFailureS"]


def validate_configuration(c, modality, task, hours, step):
    """Reject missing, non-finite or inconsistent inputs before integration."""
    required = (
        "capacityWh",
        "initialWh",
        "reserveWh",
        "baseLoadW",
        "payloadW",
        "solarPeakW",
        "chargeEfficiency",
        "dischargeEfficiency",
        "chargeLimitW",
        "selfLossW",
        "motorMaxSpeedMps",
        "motorCoefficientW",
        "mooringMaxCurrentMps",
        "stationRadiusM",
        "transectHalfWidthM",
        "revisitSeconds",
        "stationDwellSeconds",
        "surveySpeedMps",
        "hybridMinimumProgressMps",
        "headingStepDeg",
    )
    if not all(math.isfinite(c[k]) and c[k] >= 0 for k in required):
        raise ValueError("Monitoring inputs must be finite and nonnegative")
    if not 0 < c["reserveWh"] < c["initialWh"] <= c["capacityWh"]:
        raise ValueError("Require reserve < initial energy <= capacity")
    if not all(0 < c[k] <= 1 for k in ("chargeEfficiency", "dischargeEfficiency")):
        raise ValueError("Invalid storage efficiencies")
    if not all(
        c[k] > 0 for k in ("stationRadiusM", "revisitSeconds", "headingStepDeg")
    ):
        raise ValueError("Positive geometry, schedule and heading increments required")
    if not all(math.isfinite(v) and v > 0 for v in (hours, step)):
        raise ValueError("Positive finite horizon and time step required")
    if task not in ("station", "transect"):
        raise ValueError("Unknown observation task")
    if any(type(modality[k]) is not bool for k in ("sail", "motor", "moored")):
        raise ValueError("Modality capability flags must be Boolean")
    if modality["moored"] and (modality["sail"] or modality["motor"]):
        raise ValueError("Mobile mooring transitions need a separate configuration")


def select_motion(position, target, current, state, dt, c, modality, water, sailing):
    """Choose a conceptual ground velocity, motor speed and mode.

    Sailing candidates include continuous depowering along each sampled heading.
    Hybrid uses sailing when it can stay in the station area or make the declared
    progress; otherwise it uses its bounded electric mode. Motor speed is through
    water, so holding against current consumes power. No teleport or free hold is
    introduced. Turning/acceleration are instantaneous assumptions in this screen.
    """
    delta = target - position
    distance = float(np.linalg.norm(delta))
    desired = delta / max(dt, distance / max(c["surveySpeedMps"], 1e-9))
    velocity, mode = current.copy(), "drift"
    if modality["sail"]:
        headings = np.arange(-180, 180, c["headingStepDeg"])
        relative = (headings - (90 - state.wind_from_deg) + 180) % 360 - 180
        speeds = sailing(state.wind_mps, relative)
        vectors = speeds[:, None] * np.column_stack(
            (np.cos(np.deg2rad(headings)), np.sin(np.deg2rad(headings)))
        )
        norm2 = np.einsum("ij,ij->i", vectors, vectors)
        fraction = np.divide(
            vectors @ (desired - current),
            norm2,
            out=np.zeros_like(norm2),
            where=norm2 > 0,
        ).clip(0, 1)
        candidates = np.vstack((vectors * fraction[:, None] + current, current))
        ends = position + candidates * dt
        segments = linestrings(
            np.stack((np.broadcast_to(position, ends.shape), ends), axis=1)
        )
        valid = covers(water, segments)
        distances = np.linalg.norm(ends - target, axis=1)
        if np.any(valid):
            chosen = int(np.argmin(np.where(valid, distances, np.inf)))
            velocity, mode = candidates[chosen], "sail"
    end_distance = float(np.linalg.norm(position + velocity * dt - target))
    progress = (distance - end_distance) / dt
    sail_sufficient = (
        end_distance <= c["stationRadiusM"] or progress >= c["hybridMinimumProgressMps"]
    )
    motor_speed = 0.0
    if modality["motor"] and (not modality["sail"] or not sail_sufficient):
        through = desired - current
        speed = float(np.linalg.norm(through))
        if speed > c["motorMaxSpeedMps"]:
            through *= c["motorMaxSpeedMps"] / speed
        velocity = through + current
        motor_speed, mode = float(np.linalg.norm(through)), "motor"
    return velocity, motor_speed, mode


@execution_session()
def simulate_monitoring(
    c,
    modality,
    passage_inputs,
    weather,
    *,
    task,
    hours,
    step=None,
    save_every_s=3600,
    power_kernel=monitoring_power,
    opportunity_kernel=monitoring_opportunity,
):
    """Return raw observations and a compact trajectory for one fresh deployment.

    Station eligibility requires both interval endpoints within the declared area.
    Transects require an ordered out-and-back circuit in each independent window;
    missed windows restart the target sequence without changing actual position.
    A moored station never earns traversal credit. Reserve/site loss terminates
    the deployment permanently and the unobserved remainder remains in its gap
    and availability denominator. Instrument outages do not stop propulsion.
    """
    step = c["stepSeconds"] if step is None else step
    validate_configuration(c, modality, task, hours, step)
    route = LineString(np.array(c["routeXY"]).reshape(-1, 2))
    water = box(*c["waterBoundsM"])
    prepare(water)
    ends = np.array(c["transectXY"], dtype=float).reshape(2, 2)
    transect = LineString(ends)
    transect_area = transect.buffer(c["transectHalfWidthM"])
    station = np.array(c["stationXY"], dtype=float)
    position = station.copy() if task == "station" else ends[0].copy()
    if (
        not water.covers(route)
        or not water.covers(transect)
        or not water.covers(Point(station))
    ):
        raise ValueError("Monitoring geometry is outside the permitted domain")
    performance = (
        Performance(passage_inputs["performance"])
        if "performance" in passage_inputs
        else None
    )
    sailing = (
        performance.speeds
        if performance
        else lambda w, a: conceptual_speeds(passage_inputs, w, a)
    )
    horizon = hours * 3600
    stored, minimum = c["initialWh"], c["initialWh"]
    time = dwell = opportunities = gap = longest_gap = motor_wh = distance_m = (
        outside
    ) = 0.0
    circuits, current_window, target_index = 0, 0, 1
    mooring_intact = True
    termination = "horizon"
    history = []
    next_save = 0.0
    # Align integration to environmental, schedule and explicit event boundaries.
    event_times = [
        c[k]
        for k in (
            "stressStartS",
            "stressEndS",
            "sensorOutageStartS",
            "sensorOutageEndS",
            "mooringFailureS",
        )
    ]
    while time < horizon - 1e-7:
        window = int(time // c["revisitSeconds"])
        if window != current_window:
            current_window, target_index = window, 0
        target = (
            station
            if task == "station"
            else ends[0 if target_index in (0, 2, 3) else 1]
        )
        dt = min(
            step,
            horizon - time,
            (math.floor(time / 3600) + 1) * 3600 - time,
            (window + 1) * c["revisitSeconds"] - time,
        )
        for boundary in event_times:
            if time < boundary < time + dt:
                dt = boundary - time
        state = weather.at(time)
        current = direction(route, route.project(Point(position))) * state.current_mps
        if modality["moored"]:
            mooring_intact = (
                mooring_intact
                and not weather.mooring_failed(time)
                and state.current_mps <= c["mooringMaxCurrentMps"]
            )
            velocity, motor_speed, mode = (
                (np.zeros(2), 0.0, "moored")
                if mooring_intact
                else (current, 0.0, "mooring_lost")
            )
        else:
            velocity, motor_speed, mode = select_motion(
                position, target, current, state, dt, c, modality, water, sailing
            )
        if modality["sail"] and performance and not performance.covered(state.wind_mps):
            outside += dt
        values = power_kernel(
            x=[
                stored,
                c["capacityWh"],
                c["reserveWh"],
                c["baseLoadW"],
                c["payloadW"],
                c["solarPeakW"],
                state.solar_fraction,
                c["chargeEfficiency"],
                c["dischargeEfficiency"],
                c["chargeLimitW"],
                c["selfLossW"],
                motor_speed,
                c["motorCoefficientW"],
                dt,
            ]
        ).as_array()
        stored, bus_w, motor_w, usable = map(float, values)
        previous = position.copy()
        position += velocity * usable
        segment = LineString([previous, position])
        in_domain = water.covers(segment)
        if task == "station":
            geometry_ok = (
                max(
                    np.linalg.norm(previous - station),
                    np.linalg.norm(position - station),
                )
                <= c["stationRadiusM"]
            )
            required_dwell = c["stationDwellSeconds"]
        else:
            geometry_ok = (
                not modality["moored"]
                and target_index < 3
                and np.linalg.norm(velocity) > 0
                and transect_area.covers(segment)
            )
            required_dwell = 0
        eligible = in_domain and geometry_ok and weather.sensor_available(time)
        next_dwell, observed = opportunity_kernel(
            x=[
                usable,
                dwell,
                required_dwell,
                float(eligible),
                float(weather.sensor_available(time)),
            ]
        ).as_array()
        observed = float(observed)
        dwell = float(next_dwell)
        # Dwell qualification occupies the end of an interval; retain preceding gap.
        if observed > 0:
            longest_gap = max(longest_gap, gap + usable - observed)
            gap = 0.0
        else:
            gap += usable
        opportunities += observed
        motor_wh += motor_w * usable / 3600
        distance_m += float(np.linalg.norm(position - previous))
        minimum = min(minimum, stored)
        time += usable
        if (
            task == "transect"
            and not modality["moored"]
            and target_index < 3
            and np.linalg.norm(position - target) <= c["stationRadiusM"]
        ):
            target_index += 1
            if target_index == 3:
                circuits += 1
        if time >= next_save or usable < dt or not in_domain:
            history.append([time, *position, stored, mode, opportunities, circuits])
            next_save = time + save_every_s
        if not in_domain:
            termination = "left_analysis_reach"
            break
        if usable < dt or stored <= c["reserveWh"] + 1e-8:
            termination = "reserve_reached"
            break
    longest_gap = max(longest_gap, gap + horizon - time)
    return dict(
        horizonS=horizon,
        opportunityS=opportunities,
        longestGapS=longest_gap,
        circuits=circuits,
        scheduledCircuits=math.ceil(horizon / c["revisitSeconds"])
        if task == "transect"
        else 0,
        motorWh=motor_wh,
        minimumWh=minimum,
        termination=termination,
        elapsedS=time,
        distanceM=distance_m,
        outsidePerformanceS=outside,
        mooringIntact=mooring_intact,
        history=history,
    )
