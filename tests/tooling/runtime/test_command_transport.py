"""Transport native scheduling decisions into pending commands and trace records.

Scenarios and engineering expectations are discovered in SysML. These checks
exercise the Python API's state/record boundary and fresh observation binding;
the heading observer is a stub, not a simulated or qualified physical maneuver.
"""

from copy import deepcopy
import math
from types import SimpleNamespace

import pytest
from opensysml.errors import ExecutionError

from tests.native_regressions import discover_fixtures
from tools.boat_analysis.mission.command import CommandClock
from tools.boat_analysis.model.runtime import (
    action_outputs,
    load_model,
    numerical_value,
    scalar_outputs,
)

pytestmark = pytest.mark.integration
ACTION = "BlueDogCommandScheduling::Evaluate"
BASELINE = "BlueDogRegressionCommandFixtures::baseline"


def inputs_for(model, identity):
    """Read the native case's explicit typed observations without Python defaults."""
    values = {
        member.name: numerical_value(model.eval(member.id))
        for member in model.get(name=identity).children()
        if member.metadata.get("direction") == "in"
    }
    return scalar_outputs(model, ACTION, values)


def configured_clock(model, inputs):
    """Adapt native observations to fresh in-memory clock and trace containers."""
    baseline = {
        member.name: numerical_value(model.eval(BASELINE + "." + member.name))
        for member in model.get(name=BASELINE).children()
    }
    dynamics = None
    if inputs["dynamicEnabled"]:
        dynamics = SimpleNamespace(
            heading=baseline["initialHeadingDeg"],
            observed_turning=inputs["dynamicTurning"],
        )
        dynamics.turning = lambda target: dynamics.observed_turning
    clock = CommandClock(inputs["latencySeconds"], inputs["maneuverSeconds"], dynamics)
    clock.model = model
    clock.heading = baseline["initialHeadingDeg"]
    clock.ends = inputs["earliestEndSeconds"]
    if inputs["pendingPresent"]:
        clock.pending = dict(
            selectedSeconds=baseline["selectedSeconds"],
            appliedSeconds=inputs["pendingAppliedSeconds"],
            heading=baseline["requestedHeadingDeg"],
            turn=inputs["pendingTurnRequested"],
        )
        if dynamics is not None:
            clock.pending["kind"] = baseline["maneuverKind"]
    if inputs["tracePresent"]:
        clock.trace = [dict(status=inputs["traceStatus"])]
        if inputs["traceCompletionKnown"]:
            clock.trace[-1]["actualManeuverCompleteSeconds"] = inputs[
                "traceCompletionSeconds"
            ]
    return clock, baseline


def check_advance_transport(clock, seconds, expected):
    """Check result, absence flags and record serialization against native outputs."""
    pending, trace, heading = (
        deepcopy(clock.pending),
        deepcopy(clock.trace),
        clock.heading,
    )
    assert clock.advance(seconds) == expected["deliveredTurn"]
    if expected["advanceCompletes"]:
        trace[-1].update(
            status=expected["completionStatus"],
            actualManeuverCompleteSeconds=expected["completionSeconds"],
        )
    if expected["deliveryDue"]:
        assert clock.pending is None
        assert clock.target_heading == pending["heading"]
        assert clock.ends == expected["maneuverEndSeconds"]
        if expected["deliveryRequiresAchievedHeading"]:
            trace.append(
                dict(
                    **pending,
                    earliestManeuverCompleteSeconds=expected["maneuverEndSeconds"],
                    completionRequiresAchievedHeading=expected[
                        "deliveryRequiresAchievedHeading"
                    ],
                    status=expected["deliveryStatus"],
                )
            )
        else:
            trace.append(
                dict(**pending, maneuverCompleteSeconds=expected["maneuverEndSeconds"])
            )
    else:
        assert clock.pending == pending
    assert clock.heading == (
        pending["heading"] if expected["replaceHeading"] else heading
    )
    assert clock.trace == trace


@pytest.mark.parametrize(
    "identity",
    [
        case.element.id
        for case in discover_fixtures(load_model())
        if case.element.id.startswith(
            ("BlueDogRegressionCommandTiming::", "BlueDogRegressionCommandState::")
        )
    ],
)
def test_clock_transports_native_decisions(native_model, identity):
    """Preserve model-owned decisions through the existing stateful Python API."""
    inputs = inputs_for(native_model, identity + "::actual")
    expected = numerical_value(action_outputs(native_model, ACTION, inputs=inputs))
    clock, baseline = configured_clock(native_model, inputs)
    seconds = inputs["seconds"]
    assert clock.busy(seconds) == expected["busy"]
    assert clock.drifting(seconds) == expected["drifting"]
    assert clock.next_boundary(seconds) == (
        expected["boundarySeconds"] if expected["boundaryKnown"] else math.inf
    )
    operation = native_model.eval(identity + "::adapterOperation")
    if operation == "advance":
        check_advance_transport(clock, seconds, expected)
    elif operation == "select" or (
        operation == "inspect" and not expected["selectionAllowed"]
    ):
        arguments = (
            seconds,
            baseline["requestedHeadingDeg"],
            inputs["pendingTurnRequested"],
        )
        if not expected["selectionAllowed"]:
            # Give the mutable target an identified native value, so a rejected
            # request clearing it would be observable as well as overwriting it.
            clock.target_heading = baseline["initialHeadingDeg"]
            before = (
                deepcopy(clock.pending),
                deepcopy(clock.trace),
                clock.heading,
                clock.target_heading,
                clock.ends,
            )
            with pytest.raises(ValueError, match="Cannot overwrite"):
                clock.select(*arguments)
            assert (
                clock.pending,
                clock.trace,
                clock.heading,
                clock.target_heading,
                clock.ends,
            ) == before
        else:
            clock.select(*arguments)
            assert (
                clock.pending["appliedSeconds"] == expected["selectionAppliedSeconds"]
            )
            assert clock.pending["heading"] == baseline["requestedHeadingDeg"]
            assert clock.pending["selectedSeconds"] == seconds
            assert clock.pending["turn"] == inputs["pendingTurnRequested"]
    elif operation in ("cancel", "cancel_then_advance"):
        pending, trace = deepcopy(clock.pending), deepcopy(clock.trace)
        reason = baseline["cancellationReason"]
        clock.cancel(seconds, reason)
        disposition = expected["cancelDisposition"]
        if disposition == "cancelled":
            pending["scheduledAppliedSeconds"] = pending.pop("appliedSeconds")
            trace.append(
                dict(
                    **pending,
                    status=disposition,
                    cancelledSeconds=seconds,
                    reason=reason,
                )
            )
        elif disposition == "interrupted":
            trace[-1].update(
                status=disposition, interruptedSeconds=seconds, reason=reason
            )
        elif disposition == "completed":
            trace[-1].update(
                status=disposition,
                actualManeuverCompleteSeconds=expected["cancelEndSeconds"],
            )
        else:
            assert disposition == "none"
        assert clock.trace == trace
        if expected["cancelClearsState"]:
            assert (
                clock.pending is None
                and clock.heading is None
                and clock.target_heading is None
            )
            assert clock.ends == expected["cancelEndSeconds"]
        if operation == "cancel_then_advance":
            execution = native_model.run_analysis(identity)
            follow_on = numerical_value(
                scalar_outputs(native_model, identity, execution.outputs)
            )
            clock.dynamics.observed_turning = follow_on["observedTurning"]
            check_advance_transport(clock, follow_on["observedSeconds"], follow_on)
            assert clock.busy(follow_on["observedSeconds"]) == follow_on["busy"]
    else:
        assert operation == "inspect"
    if clock.dynamics is not None:
        assert clock.dynamics.heading == baseline["initialHeadingDeg"]


def test_clock_requires_achieved_heading_observation(native_model):
    """A missing dynamic observation must fail instead of supplying completion."""
    inputs = inputs_for(
        native_model, "BlueDogRegressionCommandState::achievedCompletion::actual"
    )
    del inputs["dynamicTurning"]
    with pytest.raises(ExecutionError):
        action_outputs(native_model, ACTION, inputs=inputs)


def test_composed_command_cases_have_explicit_execution_order(native_model):
    """Dependent action outputs must not rely on the native scheduler's tie-break."""
    cases = [
        case.element.id
        for case in discover_fixtures(native_model)
        if case.element.id.startswith("BlueDogRegressionCommandState::")
        and native_model.eval(case.element.id + "::adapterOperation")
        == "cancel_then_advance"
    ]
    assert cases
    for identity in cases:
        runs = [
            native_model.run_analysis(identity, schedule=schedule)
            for schedule in ("declared", "reverse")
        ]
        for run in runs:
            assert not any(d.code == "choice-point" for d in run.diagnostics), (
                run.diagnostics
            )
        assert runs[0].outputs == runs[1].outputs


def test_clock_rebinds_interleaved_observations(native_model):
    """A changed observation at the same timestamp must bypass any stale decision."""
    identities = (
        "turningBeyondMinimumTime",
        "achievedCompletion",
        "turningBeyondMinimumTime",
    )
    first = inputs_for(
        native_model, "BlueDogRegressionCommandState::" + identities[0] + "::actual"
    )
    clock, _ = configured_clock(native_model, first)
    for identity in identities:
        inputs = inputs_for(
            native_model, "BlueDogRegressionCommandState::" + identity + "::actual"
        )
        clock.dynamics.observed_turning = inputs["dynamicTurning"]
        expected = numerical_value(action_outputs(native_model, ACTION, inputs=inputs))
        assert clock.busy(inputs["seconds"]) == expected["busy"]
