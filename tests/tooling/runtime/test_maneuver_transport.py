"""Check Python state and protocol transport against model-owned maneuver cases.

The native cases own scenarios and engineering objectives. These tests exercise
the mutable adapter, rejected-input atomicity, required bindings and model changes.
They do not supply reference maneuver coefficients or acceptance bounds.
"""

from copy import deepcopy
import math

import pytest
from opensysml.errors import ExecutionError

from tests.native_regressions import discover_fixtures
from tools.boat_analysis.mission import maneuver
from tools.boat_analysis.model.runtime import (
    action_outputs,
    analysis_outputs,
    load_model,
    numerical_value,
    scalar_calculation,
    scalar_outputs,
)

pytestmark = pytest.mark.integration
STEP = maneuver.POLICY + "::Step"
TRACE = "BlueDogAnalysisManeuverSequence::Trace"


def native_inputs(model, identity, definition):
    """Read explicit native bindings; normalize implicit scalar parameters only."""
    return scalar_outputs(
        model,
        definition,
        {
            member.name: numerical_value(model.eval(member.id))
            for member in model.get(name=identity).children()
            if member.metadata.get("direction") == "in"
        },
    )


def coefficients(model, inputs):
    """Select the coefficient names exported by the production defaults contract."""
    return {
        key: inputs[key]
        for key in analysis_outputs(model, "BlueDogAnalysisManeuverDynamics::Defaults")
    }


def pytest_generate_tests(metafunc):
    """Discover native scenario identities without maintaining Python scenarios."""
    if "identity" not in metafunc.fixturenames:
        return
    if "not integration" in metafunc.config.option.markexpr:
        metafunc.parametrize("identity", [None], ids=["native-execution-excluded"])
        return
    prefix = (
        "BlueDogRegressionManeuverDomains::"
        if metafunc.function.__name__ == "test_rejected_inputs_do_not_mutate_state"
        else "BlueDogRegressionManeuverSequences::"
    )
    identities = [
        case.element.id
        for case in discover_fixtures(load_model())
        if case.element.id.startswith(prefix)
    ]
    assert identities
    metafunc.parametrize("identity", identities)


def test_sequence_state_matches_native_execution(native_model, identity):
    """The mutable API transports each native history row and completion observation."""
    inputs = native_inputs(native_model, identity + "::actual", TRACE)
    expected = numerical_value(action_outputs(native_model, TRACE, inputs=inputs))
    assert expected["admitted"]
    motion = maneuver.ManeuverDynamics(
        inputs["initialHeadingDeg"],
        coefficients(native_model, inputs),
        initial_speed=inputs["initialSpeedMps"],
    )
    target = inputs["targetDeg"] if inputs["targetPresent"] else None
    assert motion.heading == expected["initialNormalizedHeading"]
    for index in range(inputs["steps"]):
        result = motion.step(
            target,
            inputs["targetSpeedMps"],
            inputs["intervalS"],
            inputs["kind"],
            inputs["rudderFraction"],
        )
        for field, column in (
            ("headingDeg", "headingHistory"),
            ("speedMps", "speedHistory"),
            ("meanSpeedMps", "meanSpeedHistory"),
            ("deltaHeadingDeg", "deltaHistory"),
            ("turnRateDegS", "turnRateHistory"),
            ("turning", "turningHistory"),
        ):
            assert result[field] == pytest.approx(expected[column][index])
        assert motion.heading == result["headingDeg"]
        assert motion.speed == result["speedMps"]
        assert motion.turning(target) == result["turning"]
        assert motion.trace[-1]["outputs"] == result
        assert motion.trace[-1]["inputs"]["targetSpeedMps"] == inputs["targetSpeedMps"]
    assert len(motion.trace) == inputs["steps"]


def test_rejected_inputs_do_not_mutate_state(native_model, identity):
    """Native rejection reaches the API without recording or applying a partial step."""
    inputs = native_inputs(native_model, identity + "::actual", STEP)
    expected = action_outputs(native_model, STEP, inputs=inputs)
    assert not expected["admitted"] and "headingNextDeg" not in expected
    motion = None
    before = None
    with pytest.raises(ValueError, match="Model rejected"):
        motion = maneuver.ManeuverDynamics(
            inputs["headingDeg"],
            coefficients(native_model, inputs),
            initial_speed=inputs["speedMps"],
        )
        before = motion.heading, motion.speed, deepcopy(motion.trace)
        motion.step(
            inputs["targetDeg"] if inputs["targetPresent"] else None,
            inputs["targetSpeedMps"],
            inputs["intervalS"],
            inputs["kind"],
            inputs["rudderFraction"],
        )
    if motion is not None:
        assert (motion.heading, motion.speed, motion.trace) == before


def test_missing_native_input_cannot_produce_motion(native_model):
    """Missing observations must fail execution or be rejected before numerical motion."""
    inputs = native_inputs(
        native_model, "BlueDogRegressionManeuverDomains::zeroInterval::actual", STEP
    )
    inputs["intervalS"] = numerical_value(
        native_model.eval("BlueDogRegressionManeuverFixtures::baseline.intervalS")
    )
    for name in inputs:
        incomplete = {key: value for key, value in inputs.items() if key != name}
        try:
            result = action_outputs(native_model, STEP, inputs=incomplete)
        except ExecutionError:
            continue
        assert not result["admitted"] and "headingNextDeg" not in result, name


def test_observation_cache_rebinds_heading_and_target(native_model):
    """Interleaved achieved state and absent targets bypass a stale completion result."""
    inputs = native_inputs(
        native_model,
        "BlueDogRegressionManeuverSequences::unfinishedTurn::actual",
        TRACE,
    )
    motion = maneuver.ManeuverDynamics(
        inputs["initialHeadingDeg"], initial_speed=inputs["initialSpeedMps"]
    )
    for heading, target in (
        (inputs["initialHeadingDeg"], inputs["targetDeg"]),
        (inputs["targetDeg"], inputs["targetDeg"]),
        (inputs["initialHeadingDeg"], None),
        (inputs["initialHeadingDeg"], inputs["targetDeg"]),
    ):
        motion.heading = heading
        expected = scalar_calculation(
            native_model,
            maneuver.POLICY + "::Turning",
            arguments=[heading, target is not None, 0 if target is None else target],
        )
        assert motion.turning(target) == expected


def test_sequence_execution_has_explicit_order(native_model):
    """Native step/record and delivery/motion dependencies are scheduler-independent."""
    identity = "BlueDogRegressionManeuverScheduling::slowTurnStillOccupied"
    for schedule in ("declared", "reverse"):
        result = native_model.run_analysis(identity, schedule=schedule)
        assert not any(d.code == "choice-point" for d in result.diagnostics), (
            result.diagnostics
        )


def test_unknown_keys_and_nonfinite_values_fail_transport(native_model):
    """Unsupported mapping keys and non-JSON numbers fail before native execution."""
    inputs = native_inputs(
        native_model,
        "BlueDogRegressionManeuverSequences::unfinishedTurn::actual",
        TRACE,
    )
    with pytest.raises(ValueError, match="Unknown maneuver coefficient"):
        maneuver.ManeuverDynamics(inputs["initialHeadingDeg"], {"unknown": 1})
    for number in (math.nan, math.inf, -math.inf):
        with pytest.raises(ValueError, match="Finite"):
            maneuver.ManeuverDynamics(number)
        motion = maneuver.ManeuverDynamics(inputs["initialHeadingDeg"])
        with pytest.raises(ValueError, match="Finite"):
            motion.step(inputs["targetDeg"], inputs["targetSpeedMps"], number)
        assert not motion.trace
