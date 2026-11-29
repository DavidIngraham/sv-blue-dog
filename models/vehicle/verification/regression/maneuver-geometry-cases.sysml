package BlueDogRegressionManeuverGeometry {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis lowWaterAdvection {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic maneuver geometry lowWaterAdvection; native motion and objectives, external quadrature/contact; no physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.headingHistory#(10) == 0 }
            require constraint { actual.positionY#(11) == 0 }
            require constraint { actual.positionX#(11) > 10 }
            require constraint { actual.turnRateHistory->ControlFunctions::forAll { in rate : Real; rate == 0 } }
        }
        action actual : BlueDogRegressionManeuverGeometryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionManeuverGeometryTool::Integrate::scenario = "BlueDogRegressionManeuverGeometryFixtures::lowWater";
            in attribute expectedModelHash :>> BlueDogRegressionManeuverGeometryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionManeuverGeometryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis stoppedAdvection {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic maneuver geometry stoppedAdvection; native motion and objectives, external quadrature/contact; no physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.headingHistory == (45) }
            require constraint { actual.waterVelocityX == (0) }
            require constraint { actual.waterVelocityY == (0) }
            require constraint { actual.positionX == (0,1) }
            require constraint { actual.positionY == (0,0) }
        }
        action actual : BlueDogRegressionManeuverGeometryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionManeuverGeometryTool::Integrate::scenario = "BlueDogRegressionManeuverGeometryFixtures::stopped";
            in attribute expectedModelHash :>> BlueDogRegressionManeuverGeometryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionManeuverGeometryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis timeRefinement {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic maneuver geometry timeRefinement; native motion and objectives, external quadrature/contact; no physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { coarse.executedModelHash == executionModelHash }
            require constraint { fine.executedModelHash == executionModelHash }
            require constraint { Near(coarse.headingHistory#(60),90,1e-12,1e-6) }
            require constraint { Near(fine.headingHistory#(120),90,1e-12,1e-6) }
            require constraint { SequenceFunctions::size(coarse.completionSeconds) == 1 and SequenceFunctions::size(fine.completionSeconds) == 1 }
            require constraint { RealFunctions::abs(coarse.completionSeconds#(1)-fine.completionSeconds#(1)) <= 0.5 }
            require constraint { RealFunctions::sqrt((coarse.positionX#(61)-fine.positionX#(121))**2 + (coarse.positionY#(61)-fine.positionY#(121))**2) < 0.3 }
        }
        action coarse : BlueDogRegressionManeuverGeometryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionManeuverGeometryTool::Integrate::scenario = "BlueDogRegressionManeuverGeometryFixtures::coarse";
            in attribute expectedModelHash :>> BlueDogRegressionManeuverGeometryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionManeuverGeometryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
        action fine : BlueDogRegressionManeuverGeometryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionManeuverGeometryTool::Integrate::scenario = "BlueDogRegressionManeuverGeometryFixtures::fine";
            in attribute expectedModelHash :>> BlueDogRegressionManeuverGeometryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionManeuverGeometryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis lateHazard {
        subject vessel = BlueDogRegressionManeuverGeometryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic maneuver geometry lateHazard; native motion and objectives, external quadrature/contact; no physical qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.contactCollision == (true) }
            require constraint { selection.busy and not selection.selectionAllowed }
            require constraint { actual.turningHistory#(4) and actual.turningHistory#(5) }
            require constraint { SequenceFunctions::isEmpty(actual.completionSeconds) }
        }
        action actual : BlueDogRegressionManeuverGeometryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionManeuverGeometryTool::Integrate::scenario = "BlueDogRegressionManeuverGeometryFixtures::lateHazard";
            in attribute expectedModelHash :>> BlueDogRegressionManeuverGeometryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionManeuverGeometryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
        action selection : BlueDogCommandScheduling::Evaluate {
            in attribute seconds :>> BlueDogCommandScheduling::Evaluate::seconds = 4;
            in attribute earliestEndSeconds :>> BlueDogCommandScheduling::Evaluate::earliestEndSeconds = 15;
            in attribute pendingPresent :>> BlueDogCommandScheduling::Evaluate::pendingPresent = BlueDogRegressionCommandFixtures::baseline.pendingPresent;
            in attribute pendingAppliedSeconds :>> BlueDogCommandScheduling::Evaluate::pendingAppliedSeconds = BlueDogRegressionCommandFixtures::baseline.pendingAppliedSeconds;
            in attribute pendingTurnRequested :>> BlueDogCommandScheduling::Evaluate::pendingTurnRequested = BlueDogRegressionCommandFixtures::baseline.pendingTurnRequested;
            in attribute dynamicEnabled :>> BlueDogCommandScheduling::Evaluate::dynamicEnabled = true;
            in attribute dynamicTurning :>> BlueDogCommandScheduling::Evaluate::dynamicTurning = actual.turningHistory#(4);
            in attribute tracePresent :>> BlueDogCommandScheduling::Evaluate::tracePresent = true;
            in attribute traceStatus :>> BlueDogCommandScheduling::Evaluate::traceStatus = "active";
            in attribute traceCompletionKnown :>> BlueDogCommandScheduling::Evaluate::traceCompletionKnown = BlueDogRegressionCommandFixtures::baseline.traceCompletionKnown;
            in attribute traceCompletionSeconds :>> BlueDogCommandScheduling::Evaluate::traceCompletionSeconds = BlueDogRegressionCommandFixtures::baseline.traceCompletionSeconds;
            in attribute latencySeconds :>> BlueDogCommandScheduling::Evaluate::latencySeconds = 0;
            in attribute maneuverSeconds :>> BlueDogCommandScheduling::Evaluate::maneuverSeconds = BlueDogRegressionCommandFixtures::baseline.maneuverSeconds;
        }
        succession motionBeforeSelection first actual then selection;
    }
}
