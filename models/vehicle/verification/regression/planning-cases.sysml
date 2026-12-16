package BlueDogRegressionPlanning {
    private import ScalarValues::*;
    doc /* Synthetic clock/permission scenarios for partial planner arbitration.
     * Times are stimuli, not allocated planning rates or maneuver capability. */
    analysis def Cycle {
        metadata intendedUse : BlueDogRegression::IntendedUse;
        subject guidance : BlueDogArchitectureLogical::Guidance;
        in attribute now : Real default = 30;
        in attribute latest : Real default = 40;
        in attribute context : Boolean default = true;
        in attribute observations : Boolean default = true;
        in attribute permission : Boolean default = true;
        in attribute feasible : Boolean default = true;
        in attribute restart : Boolean default = false;
        in attribute committed : Boolean default = false;
        in attribute replacement : Boolean default = false;
        in attribute achieved : Boolean default = false;
        in attribute completionContext : Boolean default = true;
        in attribute wave : Boolean default = true;
        in attribute favorable : Boolean default = true;
        in attribute conventional : Boolean default = false;
        first start;
        then action actual : BlueDogPlanningBehavior::ArbitrateManeuver {
            in :>> nowS = now;
            in :>> issuedAtS = 0;
            in :>> validUntilS = 100;
            in :>> earliestStartS = 20;
            in :>> latestStartS = latest;
            in :>> completionDeadlineS = 80;
            in :>> contextAccepted = context;
            in :>> observationsUsable = observations;
            in :>> actuationPermitted = permission;
            in :>> feasibleWithinConstraints = feasible;
            in :>> restartPending = restart;
            in :>> committed = Cycle::committed;
            in :>> replacementRequested = replacement;
            in :>> achievedCompletion = achieved;
            in :>> completionContextAccepted = completionContext;
            in :>> waveTimingRequested = true;
            in :>> wavePredictionUsable = wave;
            in :>> favorableWaveWindow = favorable;
            in :>> conventionalManeuverSupported = conventional;
        }
        then done;
    }
    analysis favorableStart : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A feasible current proposal can initiate in a supported favorable wave window."; }
        objective expected { require constraint { actual.beginManeuver and actual.waveTimingCredited and actual.committedNext and not actual.requestReplan } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis waitBeforeWindow : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A favorable wave cannot initiate before the authorized maneuver window."; }
        in attribute :>> now = 19;
        objective expected { require constraint { not actual.beginManeuver and not actual.committedNext } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis inclusiveLatest : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "The configured latest-initiation instant is inclusive."; }
        in attribute :>> now = 40;
        objective expected { require constraint { actual.beginManeuver } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis missedWindow : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A missed initiation window requires replanning rather than a late tack."; }
        in attribute :>> now = 40.01;
        objective expected { require constraint { not actual.beginManeuver and actual.requestReplan } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis continueAfterInitiationWindow : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A committed maneuver may finish after the initiation window while its completion contract remains valid."; }
        in attribute :>> now = 41;
        in attribute :>> committed = true;
        objective expected { require constraint { actual.continueManeuver and not actual.interrupt and not actual.beginManeuver } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis inclusiveCompletion : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Observed success at the completion deadline is accepted under current authority."; }
        in attribute :>> now = 80;
        in attribute :>> committed = true;
        in attribute :>> achieved = true;
        objective expected { require constraint { actual.complete and not actual.committedNext } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis lateCompletion : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Success received after the completion deadline cannot erase interruption."; }
        in attribute :>> now = 80.01;
        in attribute :>> committed = true;
        in attribute :>> achieved = true;
        objective expected { require constraint { actual.interrupt and actual.requestReplan and not actual.complete } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis noWaveEvidence : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Missing wave prediction without supported fallback cannot authorize a wave-timed tack."; }
        in attribute :>> wave = false;
        objective expected { require constraint { not actual.beginManeuver and not actual.waveTimingCredited and actual.requestReplan } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis supportedConventionalFallback : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Supported conventional execution remains distinct from wave-timing evidence."; }
        in attribute :>> wave = false;
        in attribute :>> conventional = true;
        objective expected { require constraint { actual.beginManeuver and not actual.waveTimingCredited } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis adverseWaveNotMissing : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A known unfavorable wave window is not treated as a missing prediction to activate fallback."; }
        in attribute :>> favorable = false;
        in attribute :>> conventional = true;
        objective expected { require constraint { not actual.beginManeuver and not actual.waveTimingCredited } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis abortOverridesSuccess : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Current permission loss dominates simultaneous completion and favorable wave evidence."; }
        in attribute :>> permission = false;
        in attribute :>> committed = true;
        in attribute :>> achieved = true;
        objective expected { require constraint { actual.interrupt and not actual.complete and not actual.committedNext } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis missingNavigation : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "An unusable navigation/motion observation interrupts a committed maneuver rather than inventing state."; }
        in attribute :>> observations = false;
        in attribute :>> committed = true;
        objective expected { require constraint { actual.interrupt and actual.requestReplan } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis changedCorridor : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Loss of corridor or energy feasibility overrides an otherwise valid plan."; }
        in attribute :>> feasible = false;
        objective expected { require constraint { not actual.beginManeuver and actual.requestReplan } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis reorderedFeedback : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Old-plan/epoch feedback cannot complete a current maneuver."; }
        in attribute :>> completionContext = false;
        in attribute :>> committed = true;
        in attribute :>> achieved = true;
        objective expected { require constraint { actual.continueManeuver and not actual.interrupt and not actual.complete } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis staleActivePlan : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Invalid active-plan context interrupts the maneuver independently of completion feedback."; }
        in attribute :>> context = false;
        in attribute :>> committed = true;
        objective expected { require constraint { actual.interrupt and actual.requestReplan and not actual.continueManeuver } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis replacementWhileCommitted : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A replacement proposal cannot restart a committed maneuver."; }
        in attribute :>> committed = true;
        in attribute :>> replacement = true;
        objective expected { require constraint { actual.continueManeuver and not actual.acceptReplacement and actual.requestReplan } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis replacementAfterCompletion : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A noncommitted replacement is acknowledged without issuing a same-cycle maneuver."; }
        in attribute :>> replacement = true;
        objective expected { require constraint { actual.acceptReplacement and not actual.beginManeuver } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis restartDropsManeuver : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "Watchdog restart cannot resume the queued/committed maneuver from an older authority epoch."; }
        in attribute :>> restart = true;
        in attribute :>> committed = true;
        in attribute :>> achieved = true;
        objective expected { require constraint { actual.interrupt and not actual.complete and not actual.committedNext } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
    analysis invalidWindow : Cycle {
        subject = BlueDogArchitectureLogical::vessel.guidance;
        metadata regression : BlueDogRegression::Case { purpose = "A contradictory initiation/completion window cannot produce a valid command."; }
        in attribute :>> latest = 90;
        objective expected { require constraint { not actual.beginManeuver and actual.requestReplan } }
        metadata caseUse : BlueDogRegression::IntendedUse;
    }
}
