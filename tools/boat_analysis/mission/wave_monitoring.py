"""Phase-averaged motor-sailing with apparent wind and bounded wave motion.

Native SysML owns dispersion, force coefficients, lateral authority and force/
power balance. Python owns complex linear response, rigid-body geometry, phase
quadrature and a bounded speed search. Coordinates are east/north/up globally,
forward/port/up on the boat; wind bearings are compass FROM and waves TO.
The response family is a declared sensitivity hypothesis, not a measured RAO.
"""

from functools import lru_cache
from copy import deepcopy
import math
from types import SimpleNamespace

import numpy as np
from scipy.optimize import brentq
from sysml_python import execution_session

from ..environment.motion import point_motion
from ..generated import (
    impedance_term,
    monitoring_aero,
    monitoring_balance,
    monitoring_dispersion,
    monitoring_lateral,
    monitoring_propeller_retention,
    wave_screen,
)


def wrap(angle):
    """Wrap a geometric angle to [-pi, pi)."""
    return (angle + np.pi) % (2 * np.pi) - np.pi


def wet_disk(depth, radius):
    """Fraction of a vertical circular propeller disk below the local surface."""
    h = np.clip(np.asarray(depth) / radius, -1, 1)
    return (np.arccos(-h) + h * np.sqrt(np.maximum(0, 1 - h * h))) / np.pi


class WavePropulsion:
    """Immutable-input response evaluator; exact memoization has no bin rounding.

    ``c`` merges monitoring, dock and wave configuration outputs. Optional factors
    are named sensitivity cases, not inferred uncertainty probabilities. Every
    operating result reports its coverage even when a diagnostic solve succeeds.
    """

    def __init__(
        self,
        c,
        *,
        phases=None,
        response_scale=1,
        damping_scale=1,
        aero_scale=1,
        motion_enabled=True,
    ):
        self.c = deepcopy(c)
        self.phases = int(phases or c["phaseCount"])
        self.response_scale = response_scale
        self.damping_scale = damping_scale
        self.aero_scale = aero_scale
        self.motion_enabled = motion_enabled
        positive = (
            "airDensity",
            "waterDensity",
            "gravity",
            "sailAreaM2",
            "sailAspectRatio",
            "sailEfficiency",
            "sailLiftSlope",
            "sailClMax",
            "sailCd0",
            "broadsideCd",
            "incidenceLimitRad",
            "keelAreaM2",
            "keelSpanM",
            "keelEfficiency",
            "keelClMax",
            "rollStiffnessNmRad",
            "meanHeelLimitRad",
            "propellerRadiusM",
            "immersionExponent",
            "maximumMotionRad",
            "maximumSteepness",
            "observationTiltRad",
            "observationAccelerationMps2",
            "speedToleranceMps",
            "forceToleranceN",
        )
        if any(not math.isfinite(c[k]) or c[k] <= 0 for k in positive):
            raise ValueError("Wave propulsion inputs must be finite and positive")
        for key in ("naturalPeriodsS", "dampingRatios"):
            if len(c[key]) != 3 or any(not math.isfinite(v) or v <= 0 for v in c[key]):
                raise ValueError("Expected positive heave/pitch/roll response inputs")
        for key in ("sailCenterM", "propellerCenterM"):
            if len(c[key]) != 3 or not np.isfinite(c[key]).all():
                raise ValueError("Invalid body point")
        if (
            self.phases < 8
            or c["speedGridCount"] < 3
            or min(response_scale, damping_scale, aero_scale) <= 0
        ):
            raise ValueError("Invalid quadrature, speed grid or sensitivity factor")

    def phases_at(self, speed, heading, current, trains):
        """Return H/P/R poses, accelerations and wave geometry at paired phases.

        Transfer functions have unit low-frequency heave/slope gain. Their natural
        periods and damping are uncalibrated. Wave phase evolves with signed
        encounter frequency; uniform current changes dispersion, not local Hs.
        """
        c, count = self.c, self.phases
        poses = np.zeros((count, 6))
        accelerations = np.zeros((count, 3))
        components, resistance = [], 0.0
        covered, steepness = True, 0.0
        unit = np.array([math.cos(heading), math.sin(heading)])
        ground = unit * speed + current
        for j, (height, period, bearing) in enumerate(trains):
            if (
                not np.isfinite([height, period, bearing]).all()
                or height < 0
                or period <= 0
            ):
                raise ValueError("Missing or invalid wave observation")
            if height == 0:
                continue
            angle = math.radians(90 - bearing)
            wave_unit = np.array([math.cos(angle), math.sin(angle)])
            k, sigma, encounter, discriminant = monitoring_dispersion(
                x=[
                    period,
                    float(current @ wave_unit),
                    float(ground @ wave_unit),
                    c["gravity"],
                ]
            ).as_array()
            covered &= discriminant > 0
            direction, amplitude = angle - heading, height / 2
            steepness = max(steepness, float(k * amplitude))
            phase = (
                -2 * np.pi * np.arange(count) * (2 * j + 1) / count
                + j * 2.399963229728653
            )
            components.append((amplitude, k, direction, phase))
            # Existing mean-resistance screen, with the intrinsic period so the
            # inferred local wavenumber is used without a height transformation.
            resistance += float(
                wave_screen(
                    x=[
                        height,
                        2 * np.pi / sigma,
                        0,
                        c["hullLengthM"],
                        c["hullBeamM"],
                        speed,
                        math.cos(direction),
                        c["waveResistanceCoefficient"],
                        c["freeboardM"],
                        c["wingRootM"],
                        c["appendageImmersionM"],
                        c["gravity"],
                        c["waterDensity"],
                    ]
                ).as_array()[3]
            )
            if not self.motion_enabled:
                continue
            natural = (
                2 * np.pi / (np.asarray(c["naturalPeriodsS"]) * self.response_scale)
            )
            damping = np.asarray(c["dampingRatios"]) * self.damping_scale
            z = impedance_term.batch(
                shared={},
                cases={
                    "x": [
                        [encounter, 1, 0, w * w, 2 * d * w, 0]
                        for w, d in zip(natural, damping, strict=True)
                    ]
                },
            ).values
            transfer = natural**2 / (z[:, 0] + 1j * z[:, 1])
            # Pitch is -surface x-slope; roll is +surface y-slope.
            excitation = amplitude * np.array(
                [1, -1j * k * np.cos(direction), 1j * k * np.sin(direction)]
            )
            value = np.exp(1j * phase[:, None]) * excitation * transfer
            poses[:, :3] += value.real
            poses[:, 3:] += (-1j * encounter * value).real
            accelerations += (-(encounter**2) * value).real
        covered &= steepness <= c["maximumSteepness"]
        return poses, accelerations, components, resistance, bool(covered), steepness

    @staticmethod
    def elevation(point, components, index):
        """Local regular-wave elevation at a moving body point."""
        return sum(
            a * np.cos(p[index] + k * (point[0] * np.cos(d) + point[1] * np.sin(d)))
            for a, k, d, p in components
        )

    @execution_session()
    def at_speed(
        self,
        speed,
        heading,
        wind,
        wind_from,
        current,
        trains,
        sail,
        rig,
        *,
        trace=False,
    ):
        """Return forces/domain flags and, optionally, explicit phase quadrature.

        Phase samples contain H/P/R position, H/P/R rates, apparent-from body
        velocity and propeller-center immersion, in SI units. They are quadrature
        samples, not a chronological irregular-sea motion history.
        """
        c = self.c
        poses, accel, components, added, covered, steepness = self.phases_at(
            speed, heading, current, trains
        )
        # Rotate earth wind and current into the level vessel frame. Relative
        # wind uses ground speed, including current: the wind input is earth-fixed.
        co, si = math.cos(heading), math.sin(heading)
        body = np.array([[co, si], [-si, co]])
        angle = math.radians(90 - wind_from)
        from_body = body @ (wind * np.array([math.cos(angle), math.sin(angle)]))
        ground_body = np.array([speed, 0.0]) + body @ current
        points = [
            [x, y, c["freeboardM"]]
            for x in (-c["hullLengthM"] / 2, c["hullLengthM"] / 2)
            for y in (-c["hullBeamM"] / 2, c["hullBeamM"] / 2)
        ]
        apparent, matrices, centers, immersions = [], [], [], []
        hull_min = wing_min = float("inf")
        for i, pose in enumerate(poses):
            center, velocity, matrix = point_motion(c["sailCenterM"], pose)
            apparent.append(matrix.T @ (np.r_[from_body + ground_body, 0] + velocity))
            matrices.append(matrix)
            centers.append(center)
            for p in points:
                pos = point_motion(p, pose)[0]
                hull_min = min(hull_min, pos[2] - self.elevation(pos, components, i))
            pos = point_motion([0, 0, c["wingRootM"]], pose)[0]
            wing_min = min(wing_min, pos[2] - self.elevation(pos, components, i))
            pos = point_motion(c["propellerCenterM"], pose)[0]
            immersions.append(self.elevation(pos, components, i) - pos[2])
        apparent, matrices, centers = map(np.asarray, (apparent, matrices, centers))
        tilt = float(np.max(np.abs(poses[:, 1:3])))
        pitch_bound = float(np.max(np.abs(poses[:, 1])))
        roll_bound = float(np.max(np.abs(poses[:, 2])))
        # Vertical acceleration at the response origin, not a resolved intake
        # or sensor mounting point. Actual mounting geometry needs measurement.
        acceleration = float(np.max(np.abs(accel[:, 0])))
        retention = float(
            monitoring_propeller_retention.batch(
                shared={},
                cases={
                    "x": [
                        [wet, matrix[0, 0], c["immersionExponent"]]
                        for wet, matrix in zip(
                            wet_disk(immersions, c["propellerRadiusM"]),
                            matrices,
                            strict=True,
                        )
                    ]
                },
            ).values.mean()
        )
        covered &= tilt <= c["maximumMotionRad"] and hull_min >= 0
        # Always allow a furled sail. Attached-flow candidates violating incidence
        # are rejected; broadside drag has a separate explicitly hypothetical law.
        best, best_mode, side_force = 0.0, "furled", 0.0
        if sail and wind > 0 and wing_min >= 0:
            mean_angle = math.atan2(
                float(apparent[:, 1].mean()), float(apparent[:, 0].mean())
            )
            candidates = [(float(a), 0.0) for a in c["trimIncidenceRad"]] + [
                (np.pi / 2, c["broadsideCd"])
            ]
            inputs, admissible = [], []
            for alpha, plate in candidates:
                incidence = wrap(
                    np.arctan2(apparent[:, 1], apparent[:, 0]) - (mean_angle - alpha)
                )
                admissible.append(
                    bool(plate or np.max(np.abs(incidence)) <= c["incidenceLimitRad"])
                )
                inputs.extend(
                    [
                        [
                            c["airDensity"],
                            c["sailAreaM2"] * self.aero_scale,
                            *v[:2],
                            a,
                            c["sailLiftSlope"],
                            c["sailClMax"],
                            c["sailCd0"],
                            c["sailAspectRatio"],
                            c["sailEfficiency"],
                            plate,
                        ]
                        for v, a in zip(apparent, incidence, strict=True)
                    ]
                )
            loads = monitoring_aero.batch(
                shared={}, cases={"x": inputs}
            ).values.reshape(len(candidates), self.phases, 5)
            for i, load in enumerate(loads):
                if not admissible[i]:
                    continue
                world = np.einsum(
                    "nij,nj->ni", matrices, np.c_[load[:, :2], np.zeros(self.phases)]
                )
                moment = np.cross(centers, world)[:, 0]
                scale, induced = monitoring_lateral(
                    x=[
                        speed,
                        c["waterDensity"],
                        c["keelAreaM2"],
                        c["keelClMax"],
                        c["keelSpanM"],
                        c["keelEfficiency"],
                        float(np.sqrt(np.mean(world[:, 1] ** 2))),
                        float(np.abs(world[:, 1]).max()),
                        float(np.abs(moment).max()),
                        c["rollStiffnessNmRad"],
                        c["meanHeelLimitRad"],
                    ]
                ).as_array()
                net = float(scale * world[:, 0].mean() - induced)
                candidate_side = float(scale * world[:, 1].mean())
                candidate_tilt = max(
                    pitch_bound,
                    roll_bound
                    + (c["meanHeelLimitRad"] if abs(candidate_side) > 1e-8 else 0),
                )
                # Conservative heel allowance is a roll bound, not extra pitch.
                # Furl rather than sacrifice an otherwise eligible observation.
                if candidate_tilt > c["maximumMotionRad"]:
                    continue
                if (
                    tilt <= c["observationTiltRad"]
                    and acceleration <= c["observationAccelerationMps2"]
                    and candidate_tilt > c["observationTiltRad"]
                ):
                    continue
                if net > best:
                    best, side_force = net, candidate_side
                    best_mode = "broadside" if candidates[i][1] else "attached"
        residual, power, used, motor, command, capacity = monitoring_balance(
            x=[
                speed,
                c["resistanceNPerMps2"],
                rig,
                added,
                best,
                retention,
                c["motorMaxThrustN"],
                c["motorCoefficientW"],
            ]
        ).as_array()
        # Allocation caps mean heel separately; add that allowance to the tilt
        # guard when a sail is actually used. The full coupled roll response is open.
        total_tilt = max(
            pitch_bound,
            roll_bound
            + (c["meanHeelLimitRad"] if used > 0 and abs(side_force) > 1e-8 else 0),
        )
        covered &= total_tilt <= c["maximumMotionRad"]
        result = dict(
            waterSpeedMps=float(speed),
            motorW=float(power),
            sailN=float(used),
            motorN=float(motor),
            commandedMotorN=float(command),
            forceResidualN=float(residual),
            capacityResidualN=float(capacity),
            maximumTiltRad=total_tilt,
            maximumAccelerationMps2=acceleration,
            minimumHullClearanceM=float(hull_min),
            minimumWingClearanceM=float(wing_min),
            propellerRetention=retention,
            modelCovered=bool(covered),
            observationEligible=bool(
                covered
                and total_tilt <= c["observationTiltRad"]
                and acceleration <= c["observationAccelerationMps2"]
            ),
            minimumApparentMps=float(np.linalg.norm(apparent[:, :2], axis=1).min()),
            maximumApparentMps=float(np.linalg.norm(apparent[:, :2], axis=1).max()),
            addedWaveResistanceN=float(added),
            steepness=steepness,
            sailMode=best_mode,
        )
        if trace:
            result["phaseSamples"] = dict(
                columns=[
                    "heaveM",
                    "pitchRad",
                    "rollRad",
                    "heaveRateMps",
                    "pitchRateRadS",
                    "rollRateRadS",
                    "apparentFromXMps",
                    "apparentFromYMps",
                    "apparentFromZMps",
                    "propellerCenterImmersionM",
                ],
                rows=np.c_[poses, apparent, immersions].tolist(),
            )
        return result

    @lru_cache(maxsize=8192)
    def _solve(
        self, requested, heading, wind, wind_from, current_tuple, trains, sail, rig
    ):
        current = np.array(current_tuple)

        def evaluate(speed):
            return self.at_speed(
                speed, heading, wind, wind_from, current, trains, sail, rig
            )

        result = evaluate(requested)
        if result["capacityResidualN"] < 0:
            # Find the first loss of thrust authority from zero speed: do not
            # jump across an infeasible interval to a disconnected fast branch.
            grid = np.linspace(0, requested, int(self.c["speedGridCount"]))
            low = evaluate(0)
            if low["capacityResidualN"] < 0:
                result = low
            else:
                for upper in grid[1:]:
                    high = evaluate(float(upper))
                    if high["capacityResidualN"] < 0:
                        root = brentq(
                            lambda v: evaluate(v)["capacityResidualN"],
                            low["waterSpeedMps"],
                            upper,
                            xtol=self.c["speedToleranceMps"],
                        )
                        result = evaluate(root)
                        break
                    low = high
        result = dict(result)
        result["requestedSpeedMps"] = requested
        result["groundProgressMps"] = result["waterSpeedMps"] + float(
            current @ [math.cos(heading), math.sin(heading)]
        )
        result["modelCovered"] &= (
            abs(result["forceResidualN"]) <= self.c["forceToleranceN"]
        )
        result["observationEligible"] &= result["modelCovered"]
        return result

    @execution_session()
    def solve(self, requested, heading, state, current, trains, sail, rig):
        """Close mean force balance at demand or the first lower saturated speed.

        Returned values are fresh copies. A failed physical-domain guard remains
        false even if the numerical force solve succeeds; no extrapolation is
        credited as observation coverage.
        """
        values = [
            requested,
            heading,
            state.wind_mps,
            state.wind_from_deg,
            *current,
            rig,
        ]
        if (
            not np.isfinite(values).all()
            or requested < 0
            or state.wind_mps < 0
            or rig < 1
        ):
            raise ValueError("Invalid operating state")
        return dict(
            self._solve(
                float(requested),
                float(heading),
                float(state.wind_mps),
                float(state.wind_from_deg),
                tuple(map(float, current)),
                tuple(tuple(map(float, w)) for w in trains),
                bool(sail),
                float(rig),
            )
        )

    def movement(self, requested, heading, state, current, trains, sail, rig):
        """Adapt the coupled solve to the existing persistent dock-cycle engine."""
        result = self.solve(requested, heading, state, current, trains, sail, rig)
        return SimpleNamespace(
            velocity=np.array([math.cos(heading), math.sin(heading)])
            * result["waterSpeedMps"]
            + current,
            heading=heading,
            power=result["motorW"],
            sail=result["sailN"],
            motor=result["motorN"],
            height=math.sqrt(sum(w[0] ** 2 for w in trains)),
            covered=result["modelCovered"],
            observation_ok=result["observationEligible"],
            current=float(np.linalg.norm(current)),
            wave_result=result,
        )
