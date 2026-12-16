package BlueDogPlanningBehavior {
    private import ScalarValues::*;
    doc /* Partial executable arbitration for the new planner contract. It does
     * not solve a route, estimate waves, choose gains or drive hardware. Input
     * usability/identity decisions must be established by production consumers;
     * explicit Boolean assertions in regression are synthetic evidence only. */
    action def ArbitrateManeuver {
        in nowS : Real [1];
        in issuedAtS : Real [1];
        in validUntilS : Real [1];
        in earliestStartS : Real [1];
        in latestStartS : Real [1];
        in completionDeadlineS : Real [1];
        in contextAccepted : Boolean [1];
        in observationsUsable : Boolean [1];
        in actuationPermitted : Boolean [1];
        in feasibleWithinConstraints : Boolean [1];
        in restartPending : Boolean [1];
        in committed : Boolean [1];
        in replacementRequested : Boolean [1];
        in achievedCompletion : Boolean [1];
        in completionContextAccepted : Boolean [1];
        in waveTimingRequested : Boolean [1];
        in wavePredictionUsable : Boolean [1];
        in favorableWaveWindow : Boolean [1];
        in conventionalManeuverSupported : Boolean [1];
        out beginManeuver : Boolean;
        out continueManeuver : Boolean;
        out interrupt : Boolean;
        out complete : Boolean;
        out acceptReplacement : Boolean;
        out requestReplan : Boolean;
        out waveTimingCredited : Boolean;
        out committedNext : Boolean;
        attribute orderedTimes : Boolean;
        attribute authority : Boolean;
        attribute initiationSupported : Boolean;
        doc /* Seconds share one established monotonic epoch. contextAccepted
         * includes configured identity, active plan/leg/maneuver identity and
         * ordering, not merely a matching string. completionContextAccepted
         * separately validates received completion identity/epoch/sequence;
         * stale feedback is ignored while a valid active maneuver continues.
         * actuationPermitted is the
         * current existing supervisor/consumer-gate result; this action cannot
         * restore it. No missing input defaults to permission.
         * Inclusive initiation window; completionDeadline bounds continuation.
         * Latest initiation does not interrupt a committed valid maneuver.
         * Replacement is a proposal: acknowledge only after the prior maneuver
         * leaves committed state, then evaluate the new plan on a fresh cycle.
         * Authority loss, restart and infeasibility beat simultaneous success.
         * Restart discards queued/committed planner commands; qualification and
         * abort latches remain owned by existing durable restoration policy.
         * Wave timing is an initiation choice, not a new safety permission.
         * Conventional fallback needs separately supported capability; adverse
         * but usable wave evidence is not silently bypassed as missing data. */
        first start;
        then action assess {
            assign orderedTimes := issuedAtS <= validUntilS and earliestStartS <= latestStartS
                and latestStartS <= completionDeadlineS and completionDeadlineS <= validUntilS;
            assign authority := orderedTimes and contextAccepted and not restartPending
                and issuedAtS <= nowS and nowS <= validUntilS and nowS <= completionDeadlineS
                and observationsUsable and actuationPermitted and feasibleWithinConstraints;
            assign initiationSupported := if waveTimingRequested ?
                (if wavePredictionUsable ? favorableWaveWindow else conventionalManeuverSupported)
                else conventionalManeuverSupported;
            assign interrupt := committed and not authority;
            assign complete := committed and authority and achievedCompletion and completionContextAccepted;
            assign continueManeuver := committed and authority and not (achievedCompletion and completionContextAccepted);
            assign beginManeuver := not committed and authority and not replacementRequested
                and earliestStartS <= nowS and nowS <= latestStartS and initiationSupported;
            assign acceptReplacement := not committed and authority and replacementRequested;
            assign requestReplan := not authority or replacementRequested
                or (not committed and (nowS > latestStartS
                    or (waveTimingRequested and not wavePredictionUsable and not conventionalManeuverSupported)));
            assign waveTimingCredited := beginManeuver and waveTimingRequested and wavePredictionUsable and favorableWaveWindow;
            assign committedNext := beginManeuver or continueManeuver;
        }
        then done;
    }
    action arbitration : ArbitrateManeuver;
    allocate arbitration to BlueDogArchitectureLogical::vessel.guidance.tacticalPlanner;
    dependency authorityBasis from ArbitrateManeuver to BlueDogBehavior::Contracts::SailingActuationGate;
    dependency restartBasis from ArbitrateManeuver to BlueDogBehavior::Contracts::RestoreQualification;

    action def PlanReaches {
        in belief : BlueDogPlanningArchitecture::PlanningBelief;
        in intent : BlueDogPlanningArchitecture::SailingIntent;
        in feedback : BlueDogPlanningArchitecture::ManeuverFeedback [0..1];
        out proposal : BlueDogPlanningArchitecture::ReachPlan [0..1];
        doc /* Descriptive planning responsibility; no optimizer body supplied. */
    }
    action def PlanTacticalManeuver {
        in proposal : BlueDogPlanningArchitecture::ReachPlan;
        in belief : BlueDogPlanningArchitecture::PlanningBelief;
        in permission : BlueDogArchitectureLogical::OperationPermission;
        out directive : BlueDogPlanningArchitecture::ManeuverDirective [0..1];
        out feedback : BlueDogPlanningArchitecture::ManeuverFeedback;
        doc /* Descriptive repeated assessment; arbitration is only one partial
         * executable decision. Waiting/rejection returns feedback, not an
         * unconditional directive. No achieved result is manufactured. */
    }
    action def TrackManeuver {
        in directive : BlueDogPlanningArchitecture::ManeuverDirective;
        in belief : BlueDogPlanningArchitecture::PlanningBelief;
        out command : BlueDogMethod::SailingCommand [0..1];
        out achieved : BlueDogPlanningArchitecture::ManeuverFeedback;
        doc /* Descriptive feedback control responsibility, not an executed PID. */
    }
    action reachPlanning : PlanReaches;
    action tacticalPlanning : PlanTacticalManeuver;
    action tracking : TrackManeuver;
    allocate reachPlanning to BlueDogArchitectureLogical::vessel.guidance.reachPlanner;
    allocate tacticalPlanning to BlueDogArchitectureLogical::vessel.guidance.tacticalPlanner;
    allocate tracking to BlueDogArchitectureLogical::vessel.guidance.control;
    dependency scenarioBasis from PlanReaches to BlueDogMethod::Scenarios::SelectNavigationGuidance;
}
