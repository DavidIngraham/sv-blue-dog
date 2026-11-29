"""Transport native maneuver decisions into mutable simulation state.

SysML owns heading normalization, turn classification, coefficient admissibility,
retention, speed/yaw advancement and completion. Python retains state, trace records
and midpoint velocity geometry. Degrees, metres and seconds cross this boundary.
The coefficients are unvalidated hypotheses, not an installed maneuver envelope.
"""

from functools import lru_cache
import math

from tools.boat_analysis.model.runtime import (
    action_outputs,
    analysis_outputs,
    load_model,
    numerical_value,
    scalar_calculation,
)

POLICY = "BlueDogAnalysisManeuverExecution"


@lru_cache(maxsize=8)
def _defaults(model):
    """Read immutable coefficient defaults once per native model snapshot."""
    return numerical_value(
        analysis_outputs(model, "BlueDogAnalysisManeuverDynamics::Defaults")
    )


@lru_cache(maxsize=8)
def _trace_scope(model):
    """Read the model's hypothesis identity and physical-evidence status."""
    root = POLICY + "::traceScope."
    return {
        name: model.eval(root + name)
        for name in ("maneuverModel", "physicalValidation")
    }


@lru_cache(maxsize=32)
def _calculation_parameters(model, name):
    """Read the positional RPC's input order from native parameter declarations."""
    return tuple(
        member.name
        for member in model.get(name=POLICY + "::" + name).children()
        if member.metadata.get("direction") == "in"
    )


def _calculate(model, name, **inputs):
    """Bind named adapter fields in native declaration order and require one result."""
    names = _calculation_parameters(model, name)
    if set(names) != set(inputs):
        raise ValueError(f"Incomplete or unsupported calculation inputs: {name}")
    return numerical_value(
        scalar_calculation(
            model, POLICY + "::" + name, arguments=[inputs[field] for field in names]
        )
    )


def angle_error(target, heading):
    """Return the model's signed shortest heading difference, in degrees."""
    return _calculate(
        load_model(), "HeadingError", targetDeg=target, headingDeg=heading
    )


def maneuver_kind(heading, target, wind_from):
    """Return the model's wind-relative classification for the requested turn."""
    return _calculate(
        load_model(),
        "Classify",
        headingDeg=heading,
        targetPresent=target is not None,
        targetDeg=0 if target is None else target,
        windFromDeg=wind_from,
    )


class ManeuverDynamics:
    """Persist one simulator's native maneuver state and external velocity geometry.

    Unsupported keys and nonfinite Python values fail before native serialization.
    The native model decides admissibility of finite coefficient and step values.
    Only identical complete achieved-heading observations reuse a turning result;
    changing state, target or model invalidates that observation.
    """

    def __init__(self, initial_heading, coefficients=None, initial_speed=0.0):
        if not all(math.isfinite(v) for v in (initial_heading, initial_speed)):
            raise ValueError("Finite heading and initial speed required")
        self.model = load_model()
        self.coefficients = _defaults(self.model).copy()
        if coefficients:
            if set(coefficients) - set(self.coefficients):
                raise ValueError("Unknown maneuver coefficient")
            self.coefficients.update(coefficients)
        if not all(math.isfinite(v) for v in self.coefficients.values()):
            raise ValueError("Finite maneuver coefficients required")
        if not _calculate(self.model, "CoefficientsValid", **self.coefficients):
            raise ValueError("Model rejected maneuver coefficients")
        if not _calculate(self.model, "InitialSpeedValid", speedMps=initial_speed):
            raise ValueError("Model rejected initial speed")
        self.heading = _calculate(
            self.model, "NormalizeHeading", degrees=float(initial_heading)
        )
        self.speed = float(initial_speed)
        self.trace = []
        self.scope = _trace_scope(self.model).copy()
        self._last_turning = None

    def turning(self, target):
        """Report native completion against the current achieved heading and target."""
        key = (self.model, self.heading, target)
        if self._last_turning is None or self._last_turning[0] != key:
            self._last_turning = (
                key,
                _calculate(
                    self.model,
                    "Turning",
                    headingDeg=self.heading,
                    targetPresent=target is not None,
                    targetDeg=0 if target is None else target,
                ),
            )
        return self._last_turning[1]

    def step(
        self,
        target_heading,
        target_speed_mps,
        dt_seconds,
        kind="turn",
        rudder_fraction=1.0,
    ):
        """Execute one native step; return legacy numeric fields and midpoint velocity.

        Rejected input raises ValueError without changing state or trace. A successful
        call persists native heading/speed and serializes native decisions. Trace input
        aliases headingErrorDeg and speedRetention preserve existing report consumers.
        """
        values = [
            self.heading,
            self.speed,
            target_speed_mps,
            dt_seconds,
            rudder_fraction,
        ]
        if target_heading is not None:
            values.append(target_heading)
        if not all(math.isfinite(v) for v in values):
            raise ValueError("Finite maneuver step values required")
        args = dict(
            self.coefficients,
            headingDeg=self.heading,
            targetPresent=target_heading is not None,
            targetDeg=0 if target_heading is None else target_heading,
            speedMps=self.speed,
            targetSpeedMps=target_speed_mps,
            intervalS=dt_seconds,
            rudderFraction=rudder_fraction,
            kind=kind,
        )
        native = numerical_value(
            action_outputs(self.model, POLICY + "::Step", inputs=args)
        )
        if not native["admitted"]:
            raise ValueError("Model rejected maneuver step")
        result = {
            name: native[name]
            for name in (
                "speedNextMps",
                "speedMeanMps",
                "turnRateDegS",
                "deltaHeadingDeg",
            )
        }
        midpoint = math.radians(self.heading + result["deltaHeadingDeg"] / 2)
        self.heading = native["headingNextDeg"]
        self.speed = native["speedNextMps"]
        self._last_turning = (
            (self.model, self.heading, target_heading),
            native["turningAfter"],
        )
        result.update(
            headingDeg=self.heading,
            speedMps=self.speed,
            meanSpeedMps=native["speedMeanMps"],
            kind=kind,
            turning=native["turningAfter"],
            velocity=[
                native["speedMeanMps"] * math.cos(midpoint),
                native["speedMeanMps"] * math.sin(midpoint),
            ],
        )
        args.update(
            headingErrorDeg=native["commandErrorDeg"],
            speedRetention=native["retentionUsed"],
        )
        self.trace.append(dict(inputs=args, outputs=result.copy()))
        return result
