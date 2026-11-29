package BlueDogRegressionCommandTiming {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis emptyClock {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant emptyClock: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "inspect";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = BlueDogRegressionCommandFixtures::baseline.seconds;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis selectFromRest {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant selectFromRest: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "select";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = BlueDogRegressionCommandFixtures::baseline.seconds;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis awaitDelivery {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant awaitDelivery: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 1;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis deliveryAtDeadline {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant deliveryAtDeadline: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis maneuverCannotRestart {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant maneuverCannotRestart: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "select";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 3;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis releasedAtEnd {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant releasedAtEnd: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "inspect";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 17;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis nonturnDelivery {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant nonturnDelivery: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = false;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis beforeDeliveryTolerance {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant beforeDeliveryTolerance: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "inspect";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2-2e-9;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis insideDeliveryTolerance {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant insideDeliveryTolerance: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "advance";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2-0.5e-9;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis beforeReleaseTolerance {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant beforeReleaseTolerance: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "inspect";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 17-2e-9;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
    analysis insideReleaseTolerance {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant insideReleaseTolerance: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute adapterOperation : String = "inspect";
        action actual : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 17-0.5e-9;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 17;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = BlueDogRegressionCommandFixtures::baseline.dynamicEnabled;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = BlueDogRegressionCommandFixtures::baseline.dynamicTurning;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
    }
}
