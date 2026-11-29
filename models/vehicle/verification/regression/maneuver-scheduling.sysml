package BlueDogRegressionManeuverScheduling {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Input variants for native-versus-adapter comparisons. Expected results come from fresh native execution; no engineering acceptance is asserted.*/
    analysis slowTurnStillOccupied {
        metadata fixture : BlueDogRegression::Fixture {
            purpose = "Adapter input variant slowTurnStillOccupied: expected outputs come from fresh native execution; no engineering acceptance is asserted.";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        action actual : BlueDogAnalysisManeuverSequence::Trace {
            in attribute initialHeadingDeg :>> BlueDogAnalysisManeuverSequence::Trace::initialHeadingDeg = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
            in attribute initialSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::initialSpeedMps = BlueDogRegressionManeuverFixtures::baseline.speedMps;
            in attribute steps :>> BlueDogAnalysisManeuverSequence::Trace::steps = 16;
            in attribute targetPresent :>> BlueDogAnalysisManeuverSequence::Trace::targetPresent = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
            in attribute targetDeg :>> BlueDogAnalysisManeuverSequence::Trace::targetDeg = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
            in attribute targetSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::targetSpeedMps = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
            in attribute intervalS :>> BlueDogAnalysisManeuverSequence::Trace::intervalS = BlueDogRegressionManeuverFixtures::baseline.intervalS;
            in attribute rudderFraction :>> BlueDogAnalysisManeuverSequence::Trace::rudderFraction = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
            in attribute kind :>> BlueDogAnalysisManeuverSequence::Trace::kind = BlueDogRegressionManeuverFixtures::baseline.kind;
            in attribute maxTurnRateDegS :>> BlueDogAnalysisManeuverSequence::Trace::maxTurnRateDegS = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
            in attribute authoritySpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::authoritySpeedMps = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
            in attribute minimumSteerSpeedMps :>> BlueDogAnalysisManeuverSequence::Trace::minimumSteerSpeedMps = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
            in attribute accelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::accelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
            in attribute decelerationMps2 :>> BlueDogAnalysisManeuverSequence::Trace::decelerationMps2 = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
            in attribute turnSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::turnSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
            in attribute tackSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::tackSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
            in attribute gybeSpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::gybeSpeedRetention = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
            in attribute recoverySpeedRetention :>> BlueDogAnalysisManeuverSequence::Trace::recoverySpeedRetention = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        }
        action delivery : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 2;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = BlueDogRegressionCommandFixtures::baseline.earliestEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = true;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = 2;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = true;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = true;
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = BlueDogRegressionCommandFixtures::baseline.tracePresent;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = BlueDogRegressionCommandFixtures::baseline.traceStatus;
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        action late : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 18;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = delivery.maneuverEndSeconds;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = actual.turningHistory#(16);
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "active";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = BlueDogRegressionCommandFixtures::baseline.latencySeconds;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        succession deliveryBeforeMotion first delivery then actual;
        succession motionBeforeObservation first actual then late;
    }
}
