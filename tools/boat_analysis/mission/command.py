"""State and trace transport for native command-scheduling decisions.

SysML owns delivery, lockout, completion, cancellation and boundary selection.
This adapter retains one simulation's pending command and serializable records;
the optional dynamics object supplies achieved-heading observations. Times are
seconds and headings degrees. This is not an installed scheduler or durable store.
"""

from functools import lru_cache
import math

from tools.boat_analysis.model.runtime import (
    action_outputs,
    load_model,
    numerical_value,
)


@lru_cache(maxsize=8)
def _initial_state(model):
    """Read immutable native initial clock values once per model snapshot."""
    return (
        numerical_value(
            model.eval("BlueDogCommandScheduling::initialState.earliestEndSeconds")
        ),
        model.eval("BlueDogCommandScheduling::initialState.maneuverKind"),
    )


class CommandClock:
    """Persist native clock decisions and adapt their records to the mission API.

    An absent pending command or completion time is carried by an explicit native
    presence flag; its unused time slot is zero. Only the last complete evaluation
    is cached, so interleaved states and changed dynamics bind fresh observations.
    """

    def __init__(self, latency, maneuver, dynamics=None):
        if not all(math.isfinite(v) and v >= 0 for v in (latency, maneuver)):
            raise ValueError("Finite nonnegative command and maneuver times required")
        self.latency, self.maneuver = latency, maneuver
        self.model = load_model()
        self.dynamics = dynamics
        self.heading = None if dynamics is None else dynamics.heading
        self.target_heading = None
        self.pending = None
        self.ends, self.kind = _initial_state(self.model)
        self.trace = []
        self._last_policy = None

    def _policy(self, seconds):
        """Evaluate typed current observations; cache only an identical complete call."""
        pending = self.pending or {}
        trace = self.trace[-1] if self.trace else {}
        inputs = dict(
            seconds=seconds,
            earliestEndSeconds=self.ends,
            pendingPresent=self.pending is not None,
            pendingAppliedSeconds=pending.get("appliedSeconds", 0),
            pendingTurnRequested=pending.get("turn", False),
            dynamicEnabled=self.dynamics is not None,
            dynamicTurning=False
            if self.dynamics is None
            else bool(self.dynamics.turning(self.target_heading)),
            tracePresent=bool(self.trace),
            traceStatus=trace.get("status", ""),
            traceCompletionKnown="actualManeuverCompleteSeconds" in trace,
            traceCompletionSeconds=trace.get("actualManeuverCompleteSeconds", 0),
            latencySeconds=self.latency,
            maneuverSeconds=self.maneuver,
        )
        key = tuple(inputs.items())
        if self._last_policy is None or key != self._last_policy[0]:
            result = numerical_value(
                action_outputs(
                    self.model, "BlueDogCommandScheduling::Evaluate", inputs=inputs
                )
            )
            self._last_policy = key, result
        return self._last_policy[1]

    def drifting(self, seconds):
        """Return whether a clock-only maneuver is still in its prescribed drift interval."""
        return self._policy(seconds)["drifting"]

    def busy(self, seconds):
        """Report pending delivery, an unexpired maneuver, or unresolved dynamic heading change."""
        return self._policy(seconds)["busy"]

    def select(self, seconds, heading, turn, kind="turn"):
        """Queue a heading command for delivery after latency, recording maneuver intent."""
        decision = self._policy(seconds)
        if not decision["selectionAllowed"]:
            raise ValueError("Cannot overwrite an in-flight command or maneuver")
        self.pending = dict(
            selectedSeconds=seconds,
            appliedSeconds=decision["selectionAppliedSeconds"],
            heading=heading,
            turn=bool(turn),
        )
        if self.dynamics is not None:
            self.pending["kind"] = kind

    def advance(self, seconds):
        """Apply a due command and update maneuver timing; return whether it requests a turn."""
        decision = self._policy(seconds)
        if decision["advanceCompletes"]:
            self.trace[-1]["actualManeuverCompleteSeconds"] = decision[
                "completionSeconds"
            ]
            self.trace[-1]["status"] = decision["completionStatus"]
        if not decision["deliveryDue"]:
            return False
        row = self.pending
        self.pending = None
        self.target_heading = row["heading"]
        self.kind = row.get("kind", "turn")
        if decision["replaceHeading"]:
            self.heading = row["heading"]
        self.ends = decision["maneuverEndSeconds"]
        if not decision["deliveryRequiresAchievedHeading"]:
            self.trace.append(dict(**row, maneuverCompleteSeconds=self.ends))
        else:
            self.trace.append(
                dict(
                    **row,
                    earliestManeuverCompleteSeconds=self.ends,
                    completionRequiresAchievedHeading=decision[
                        "deliveryRequiresAchievedHeading"
                    ],
                    status=decision["deliveryStatus"],
                )
            )
        return decision["deliveredTurn"]

    def cancel(self, seconds, reason):
        """Invalidate motion without claiming an interrupted turn was achieved."""
        decision = self._policy(seconds)
        disposition = decision["cancelDisposition"]
        if disposition == "cancelled":
            row = self.pending.copy()
            row["scheduledAppliedSeconds"] = row.pop("appliedSeconds")
            self.trace.append(
                dict(**row, status=disposition, cancelledSeconds=seconds, reason=reason)
            )
        elif disposition == "interrupted":
            self.trace[-1].update(
                status=disposition, interruptedSeconds=seconds, reason=reason
            )
        elif disposition == "completed":
            self.trace[-1].update(
                status=disposition,
                actualManeuverCompleteSeconds=decision["cancelEndSeconds"],
            )
        elif disposition != "none":
            raise ValueError(
                "Unsupported native cancellation disposition: " + str(disposition)
            )
        if decision["cancelClearsState"]:
            self.pending = None
            self.heading = None
            self.target_heading = None
            self.ends = decision["cancelEndSeconds"]

    def next_boundary(self, seconds):
        """Return the next future command or maneuver boundary, or infinity."""
        decision = self._policy(seconds)
        return decision["boundarySeconds"] if decision["boundaryKnown"] else math.inf
