package BlueDogCommandScheduling {
    private import ScalarValues::*;
    doc /* Conceptual command scheduling with explicit pending delivery, maneuver lockout, achieved-heading observations and cancellation records. Inputs are one simulation's current state; all times are seconds. Configured latency and maneuver duration are hypotheses, not proof of the allocated deadline. Timing grants no actuation authority: supervisor permissions and consumer gates remain separate. State storage/trace serialization and numerical dynamics are external; no hardware concurrency, synchronized clocks, transport or durable restart is implemented by this action.*/
    part numerics {
        attribute clockToleranceSeconds : Real = 1e-9 {
            doc /* Numerical boundary tolerance retained from the conceptual simulator; not a physical timing allowance.*/
        }
    }
    part initialState {
        attribute earliestEndSeconds : Real = 0;
        attribute maneuverKind : String = "turn";
    }
    calc def BeforeEnd {
        in seconds : Real;
        in earliestEndSeconds : Real;
        return : Boolean = seconds < earliestEndSeconds-numerics.clockToleranceSeconds;
    }
    calc def Busy {
        in seconds : Real;
        in earliestEndSeconds : Real;
        in pendingPresent : Boolean;
        in dynamicEnabled : Boolean;
        in dynamicTurning : Boolean;
        return : Boolean = pendingPresent or BeforeEnd(seconds,earliestEndSeconds) or (dynamicEnabled and dynamicTurning);
    }
    action def Evaluate {
        doc /* Assess the current clock state for inspect/select/advance/cancel operations. Presence flags guard placeholder times. boundarySeconds is meaningful only when boundaryKnown; no finite substitute for infinity is claimed. Completion time retains the first recorded achieved completion. Cancellation of pending delivery takes precedence over an older trace. Cancelled/interrupted traces cannot become completed after restoration.*/
        in seconds : Real;
        in earliestEndSeconds : Real;
        in pendingPresent : Boolean;
        in pendingAppliedSeconds : Real;
        in pendingTurnRequested : Boolean;
        in dynamicEnabled : Boolean;
        in dynamicTurning : Boolean;
        in tracePresent : Boolean;
        in traceStatus : String;
        in traceCompletionKnown : Boolean;
        in traceCompletionSeconds : Real;
        in latencySeconds : Real;
        in maneuverSeconds : Real;
        out busy : Boolean;
        out drifting : Boolean;
        out selectionAllowed : Boolean;
        out selectionAppliedSeconds : Real;
        out deliveryDue : Boolean;
        out deliveredTurn : Boolean;
        out replaceHeading : Boolean;
        out maneuverEndSeconds : Real;
        out deliveryRequiresAchievedHeading : Boolean;
        out deliveryStatus : String;
        out advanceCompletes : Boolean;
        out completionStatus : String;
        out completionSeconds : Real;
        out cancelDisposition : String;
        out cancelClearsState : Boolean;
        out cancelEndSeconds : Real;
        out boundaryKnown : Boolean;
        out boundarySeconds : Real;
        first start;
        then action assess {
            assign busy := Busy(seconds,earliestEndSeconds,pendingPresent,dynamicEnabled,dynamicTurning);
            assign drifting := not dynamicEnabled and BeforeEnd(seconds,earliestEndSeconds);
            assign selectionAllowed := not busy;
            assign selectionAppliedSeconds := seconds+latencySeconds;
            assign deliveryDue := pendingPresent and seconds+numerics.clockToleranceSeconds >= pendingAppliedSeconds;
            assign deliveredTurn := deliveryDue and pendingTurnRequested;
            assign replaceHeading := deliveryDue and not dynamicEnabled;
            assign maneuverEndSeconds := if deliveryDue ? pendingAppliedSeconds+(if pendingTurnRequested ? maneuverSeconds else 0) else earliestEndSeconds;
            assign deliveryRequiresAchievedHeading := dynamicEnabled;
            assign deliveryStatus := if dynamicEnabled ? "active" else "";
            assign advanceCompletes := dynamicEnabled and tracePresent and not busy and traceStatus != "interrupted" and traceStatus != "cancelled";
            assign completionStatus := "completed";
            assign completionSeconds := if traceCompletionKnown ? traceCompletionSeconds else seconds;
            assign cancelDisposition := if not dynamicEnabled ? "none" else if pendingPresent ? "cancelled" else if tracePresent and traceStatus != "completed" and traceStatus != "interrupted" and traceStatus != "cancelled" ? (if busy ? "interrupted" else "completed") else "none";
            assign cancelClearsState := true;
            assign cancelEndSeconds := seconds;
            assign boundaryKnown := earliestEndSeconds > seconds+numerics.clockToleranceSeconds or (pendingPresent and pendingAppliedSeconds > seconds+numerics.clockToleranceSeconds);
            assign boundarySeconds := if earliestEndSeconds > seconds+numerics.clockToleranceSeconds ? (if pendingPresent and pendingAppliedSeconds > seconds+numerics.clockToleranceSeconds ? (if pendingAppliedSeconds < earliestEndSeconds ? pendingAppliedSeconds else earliestEndSeconds) else earliestEndSeconds) else if pendingPresent and pendingAppliedSeconds > seconds+numerics.clockToleranceSeconds ? pendingAppliedSeconds else 0;
        }
        then done;
    }
    action scheduling : BlueDogCommandScheduling::Evaluate;
    allocation guidanceScheduling allocate BlueDogCommandScheduling::scheduling to BlueDogArchitectureLogical::vessel.guidance;
    comment deadlineBasis about BlueDogCommandScheduling::Evaluate, BlueDogRequirementsSafety::avoidanceCommandDeadline /* The command deadline motivates explicit scheduling. This conceptual latency model does not demonstrate the trigger-to-command deadline or physical transport performance.*/
    comment separateActuationPermission about BlueDogCommandScheduling::Evaluate, BlueDogBehavior::Contracts::SailingActuationGate /* Scheduling does not grant actuation permission. The independent consumer gate remains authoritative for application of sailing commands.*/
}
