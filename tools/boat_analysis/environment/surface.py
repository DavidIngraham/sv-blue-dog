"""Persistent directional wind seas and explicit nearby-traffic wake screens."""

from sysml_python import execution_session
import math
import numpy as np

from tools.boat_analysis.generated import wave_screen, speed_retention
from tools.boat_analysis.model.runtime import (
    action_outputs,
    analysis_values,
    load_model,
    numerical_value,
)

EXECUTION = "BlueDogSurfaceExecution::"


def sea_rows(outputs):
    """Partition native hourly component columns, rejecting truncated responses.

    Heights are metres, periods seconds and propagation angles degrees. Counts
    include empty hours; zero reported components do not mean absent time coverage.
    The model owns both the recurrence and the reporting threshold.
    """
    counts = outputs["rowCounts"]
    columns = [outputs[name] for name in ("heightsM", "periodsS", "directionsDeg")]
    if any(type(count) is not int or count < 0 for count in counts) or any(
        len(column) != sum(counts) for column in columns
    ):
        raise ValueError("Native sea counts and component columns must align")
    components = list(zip(*columns, strict=True))
    rows, offset = [], 0
    for count in counts:
        rows.append(components[offset : offset + count])
        offset += count
    return rows


class SeaHistory:
    """Build a persistent hourly sea history from seeded weather and native policy."""

    def __init__(self, weather, policy, gravity=None):
        """Bind weather observations to native memory; retain only reported rows."""
        configuration = analysis_values("BlueDogAnalysisSurfaceEnvironment::Inputs")
        result = action_outputs(
            load_model(),
            EXECUTION + "SeaHistory",
            inputs=dict(
                windSpeedMps=[state.wind_mps for state in weather.rows],
                windFromDeg=[state.wind_from_deg for state in weather.rows],
                fetchM=policy[0],
                growthHours=policy[1],
                gravityMps2=configuration["gravityMps2"]
                if gravity is None
                else gravity,
                reportMinHeightM=configuration["reportMinSeaHeightM"],
            ),
        )
        if not result["admitted"]:
            raise ValueError("Positive fetch and wave growth time required")
        self.rows = sea_rows(
            numerical_value(
                {
                    name: result[name]
                    for name in ("rowCounts", "heightsM", "periodsS", "directionsDeg")
                }
            )
        )

    def at(self, seconds):
        """Return the covered hourly sea state at elapsed seconds; reject extrapolation."""
        index = int(seconds // 3600)
        if index < 0 or index >= len(self.rows):
            raise ValueError("Sea history outside coverage")
        return self.rows[index]


class WaveEffects:
    """Mean speed sensitivity, plus coverage and contact diagnostics.

    Optional prescribed phase motion screens relative clearance. No surfing credit.
    Current and vessel velocity are projected along each wave's propagation.
    """

    def __init__(self, inputs, weather, traffic=()):
        self.config = inputs["surfaceEnvironment"]
        self.policy = self.config["seaPolicy"]
        self.sea = SeaHistory(weather, self.policy)
        self.native_model = load_model()
        self.wake_actor_names = analysis_values(
            "BlueDogAnalysisSurfaceEnvironment::Inputs"
        )["wakeActorNames"]
        self.traffic = traffic
        self.kernel = wave_screen
        self.retention = speed_retention
        from .motion import MotionResponse

        self.motion = (
            MotionResponse(self.config["motionPolicy"])
            if "motionPolicy" in self.config
            else None
        )
        self.wakes = {}
        self.seen = set()
        self.components = []
        self.diagnostics = []

    def update(self, seconds, position, current):
        """Update sea and wake components for elapsed time, vessel position, and current."""
        self.current = current
        self.components = list(self.sea.at(seconds))
        _, _, _, height, period, duration, radius = self.policy
        # Geometry may be evaluated outside an actor's interval; the native
        # activity condition prevents such a position from creating a wake.
        deltas = [
            np.asarray(position) - actor.position(seconds) for actor in self.traffic
        ]
        count = len(self.traffic)
        values = action_outputs(
            self.native_model,
            EXECUTION + "WakeStep",
            inputs=dict(
                actorNames=[actor.name for actor in self.traffic],
                eligibleNames=self.wake_actor_names,
                startSeconds=[actor.start_seconds for actor in self.traffic],
                endSeconds=[actor.end_seconds for actor in self.traffic],
                rangeM=[float(np.linalg.norm(delta)) for delta in deltas],
                seenBefore=[i in self.seen for i in range(count)],
                activeBefore=[i in self.wakes for i in range(count)],
                expiryBefore=[
                    self.wakes[i][0] if i in self.wakes else 0.0 for i in range(count)
                ],
                seconds=seconds,
                durationS=duration,
                radiusM=radius,
            ),
        )
        if not values["admitted"]:
            raise ValueError("Native wake actor columns were not admitted")
        columns = numerical_value(
            [
                values[name]
                for name in ("seenNext", "activeNext", "spawned", "expiryNext")
            ]
        )
        if any(len(column) != count for column in columns):
            raise ValueError("Native wake results must cover every actor")
        self.seen = {i for i, seen in enumerate(values["seenNext"]) if seen}
        for i, (active, created, expiry) in enumerate(zip(*columns[1:], strict=True)):
            if created:
                delta = deltas[i]
                direction = (90 - math.degrees(math.atan2(delta[1], delta[0]))) % 360
                self.wakes[i] = (expiry, height, period, direction)
            if active:
                _, h, t, d = self.wakes[i]
                self.components.append((h, t, d))
            else:
                self.wakes.pop(i, None)

    @execution_session()
    def evaluate(self, wind, headings, speeds, *, motion_diagnostics=False):
        """Evaluate speed-retention and contact screens for one or more headings and speeds.

        Optional motion diagnostics expose phase-sampled clearances. Coverage flags
        remain explicit so missing support cannot be interpreted as benign conditions."""
        scalar = np.ndim(speeds) == 0
        heading = np.atleast_1d(headings)
        speeds = np.atleast_1d(speeds)
        cfg = self.config
        d = cfg["geometry"]
        drag = np.interp(wind, cfg["winds"], cfg["calmResistanceN"])
        if drag <= 0:
            raise ValueError("Positive calm-water resistance required")
        result = []
        self.diagnostics = []
        for angle, speed in zip(heading, speeds):
            trains = []
            added = 0.0
            valid = True
            hs2 = 0.0
            minimum_contact = np.full(3, np.inf)
            encounter = 0.0
            for h, t, propagation in self.components:
                radians = math.radians(90 - propagation)
                along = float(
                    np.dot(self.current, [math.cos(radians), math.sin(radians)])
                )
                cosine = math.cos(radians - math.radians(angle))
                values = self.kernel(
                    x=[
                        h,
                        t,
                        along,
                        *d[:2],
                        speed,
                        cosine,
                        self.policy[2],
                        *d[2:],
                        9.80665,
                        1000,
                    ]
                ).as_array()
                k = 2 * math.pi / values[1]
                signed = math.sqrt(9.80665 * k) - k * speed * cosine
                trains.append((values[0], k, signed, radians - math.radians(angle)))
                hs2 += values[0] ** 2
                added += values[3]
                encounter = max(encounter, values[2])
                valid &= values[4] > 0 and values[5] >= 0
                minimum_contact = np.minimum(minimum_contact, values[6:9])
            retained = float(self.retention(x=[added, drag]).ratio) if valid else 0.0
            result.append(speed * retained)
            self.diagnostics.append(
                dict(
                    significantHeightM=math.sqrt(hs2),
                    addedResistanceN=added,
                    speedRetention=retained,
                    covered=bool(valid),
                    encounterRadS=encounter,
                    contactScreen=bool(math.sqrt(hs2) > min(d[2:])),
                    wakeCount=len(self.wakes),
                )
            )
            if self.motion is not None and motion_diagnostics:
                self.diagnostics[-1].update(
                    self.motion.clearance(trains, d, cfg.get("motionPoints"))
                )
        return np.asarray(result)[0] if scalar else np.asarray(result)
