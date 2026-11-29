package BlueDogRegressionCommandState {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis dynamicDeliveryKeepsHeading {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant dynamicDeliveryKeepsHeading: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis turningBeyondMinimumTime {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant turningBeyondMinimumTime: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "inspect";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = true;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "active";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis achievedCompletion {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant achievedCompletion: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "active";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis firstCompletionPersists {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant firstCompletionPersists: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 20;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "completed";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = true;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = 18;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis interruptedCannotComplete {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant interruptedCannotComplete: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "interrupted";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis cancelledCannotComplete {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelledCannotComplete: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "cancelled";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis cancelPending {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelPending: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 1;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis cancelAtDelivery {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelAtDelivery: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis cancelTurning {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelTurning: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = true;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "active";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis cancelAfterAchievement {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelAfterAchievement: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "active";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis cancelLegacyClock {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelLegacyClock: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 1;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = false;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis cancelBeforeDeliveryPersists {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelBeforeDeliveryPersists: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel_then_advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 1;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        action followOn : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 3;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = actual.cancelEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = not actual.cancelClearsState;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = actual.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = actual.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = not actual.cancelClearsState and actual.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = actual.cancelDisposition;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        out attribute busy : Boolean = followOn.busy;
        out attribute drifting : Boolean = followOn.drifting;
        out attribute selectionAllowed : Boolean = followOn.selectionAllowed;
        out attribute selectionAppliedSeconds : Real = followOn.selectionAppliedSeconds;
        out attribute deliveryDue : Boolean = followOn.deliveryDue;
        out attribute deliveredTurn : Boolean = followOn.deliveredTurn;
        out attribute replaceHeading : Boolean = followOn.replaceHeading;
        out attribute maneuverEndSeconds : Real = followOn.maneuverEndSeconds;
        out attribute deliveryRequiresAchievedHeading : Boolean = followOn.deliveryRequiresAchievedHeading;
        out attribute deliveryStatus : String = followOn.deliveryStatus;
        out attribute advanceCompletes : Boolean = followOn.advanceCompletes;
        out attribute completionStatus : String = followOn.completionStatus;
        out attribute completionSeconds : Real = followOn.completionSeconds;
        out attribute cancelDisposition : String = followOn.cancelDisposition;
        out attribute cancelClearsState : Boolean = followOn.cancelClearsState;
        out attribute cancelEndSeconds : Real = followOn.cancelEndSeconds;
        out attribute boundaryKnown : Boolean = followOn.boundaryKnown;
        out attribute boundarySeconds : Real = followOn.boundarySeconds;
        out attribute observedSeconds : Real = followOn.seconds;
        out attribute observedTurning : Boolean = followOn.dynamicTurning;
        succession cancelBeforeObservation first actual then followOn;
    }
    analysis cancelAtDeliveryPersists {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant cancelAtDeliveryPersists: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel_then_advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        action followOn : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 3;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = actual.cancelEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = not actual.cancelClearsState;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = actual.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = actual.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = not actual.cancelClearsState and actual.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = actual.cancelDisposition;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        out attribute busy : Boolean = followOn.busy;
        out attribute drifting : Boolean = followOn.drifting;
        out attribute selectionAllowed : Boolean = followOn.selectionAllowed;
        out attribute selectionAppliedSeconds : Real = followOn.selectionAppliedSeconds;
        out attribute deliveryDue : Boolean = followOn.deliveryDue;
        out attribute deliveredTurn : Boolean = followOn.deliveredTurn;
        out attribute replaceHeading : Boolean = followOn.replaceHeading;
        out attribute maneuverEndSeconds : Real = followOn.maneuverEndSeconds;
        out attribute deliveryRequiresAchievedHeading : Boolean = followOn.deliveryRequiresAchievedHeading;
        out attribute deliveryStatus : String = followOn.deliveryStatus;
        out attribute advanceCompletes : Boolean = followOn.advanceCompletes;
        out attribute completionStatus : String = followOn.completionStatus;
        out attribute completionSeconds : Real = followOn.completionSeconds;
        out attribute cancelDisposition : String = followOn.cancelDisposition;
        out attribute cancelClearsState : Boolean = followOn.cancelClearsState;
        out attribute cancelEndSeconds : Real = followOn.cancelEndSeconds;
        out attribute boundaryKnown : Boolean = followOn.boundaryKnown;
        out attribute boundarySeconds : Real = followOn.boundarySeconds;
        out attribute observedSeconds : Real = followOn.seconds;
        out attribute observedTurning : Boolean = followOn.dynamicTurning;
        succession cancelBeforeObservation first actual then followOn;
    }
    analysis interruptionSurvivesRestoration {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant interruptionSurvivesRestoration: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "cancel_then_advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = true;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "active";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        action followOn : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 20;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = actual.cancelEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = not actual.cancelClearsState;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = actual.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = actual.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = not actual.cancelClearsState and actual.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = actual.cancelDisposition;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        out attribute busy : Boolean = followOn.busy;
        out attribute drifting : Boolean = followOn.drifting;
        out attribute selectionAllowed : Boolean = followOn.selectionAllowed;
        out attribute selectionAppliedSeconds : Real = followOn.selectionAppliedSeconds;
        out attribute deliveryDue : Boolean = followOn.deliveryDue;
        out attribute deliveredTurn : Boolean = followOn.deliveredTurn;
        out attribute replaceHeading : Boolean = followOn.replaceHeading;
        out attribute maneuverEndSeconds : Real = followOn.maneuverEndSeconds;
        out attribute deliveryRequiresAchievedHeading : Boolean = followOn.deliveryRequiresAchievedHeading;
        out attribute deliveryStatus : String = followOn.deliveryStatus;
        out attribute advanceCompletes : Boolean = followOn.advanceCompletes;
        out attribute completionStatus : String = followOn.completionStatus;
        out attribute completionSeconds : Real = followOn.completionSeconds;
        out attribute cancelDisposition : String = followOn.cancelDisposition;
        out attribute cancelClearsState : Boolean = followOn.cancelClearsState;
        out attribute cancelEndSeconds : Real = followOn.cancelEndSeconds;
        out attribute boundaryKnown : Boolean = followOn.boundaryKnown;
        out attribute boundarySeconds : Real = followOn.boundarySeconds;
        out attribute observedSeconds : Real = followOn.seconds;
        out attribute observedTurning : Boolean = followOn.dynamicTurning;
        succession cancelBeforeObservation first actual then followOn;
    }
}
