package BlueDogRegressionMeasurements {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis recordedStatistics {
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic measurement ingestion with native accounting and objectives; no equipment qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action actual : BlueDogRegressionMeasurementTool::Ingest {
            in attribute scenario :>> BlueDogRegressionMeasurementTool::Ingest::scenario = "BlueDogRegressionMeasurementFixtures::nominal";
            in attribute expectedModelHash :>> BlueDogRegressionMeasurementTool::Ingest::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMeasurementTool::Ingest::sourceSnapshot = executionSnapshot;
        }
        objective expected {
            require constraint { actual.averageBusW == 10 }
            require constraint { actual.observedPeakBusW == 15 }
            require constraint { actual.maximumPowerSampleGapS == 10 }
            require constraint { actual.incrementalBusW == 5.5 }
            require constraint { actual.maximumObservedLatencyS == (3) }
            require constraint { Near(actual.latencyP95S#(1),2.95,0.000000001,0) }
            require constraint { Near(actual.missFraction,1.0/3,0.000000001,0) }
            require constraint { actual.targetPresentFrames == 3 }
            require constraint { actual.missedFrames == 1 }
            require constraint { not actual.physicalQualification }
            require constraint { not actual.hardwareSelected }
            require constraint { actual.evidenceType == "synthetic-test" }
            require constraint { actual.executedModelHash == executionModelHash }
        }
    }
    analysis absentLatency {
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic measurement ingestion with native accounting and objectives; no equipment qualification.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { actual.maximumObservedLatencyS == () }
            require constraint { actual.latencyP95S == () }
            require constraint { actual.missFraction == 1 }
            require constraint { actual.executedModelHash == executionModelHash }
        }
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action actual : BlueDogRegressionMeasurementTool::Ingest {
            in attribute scenario :>> BlueDogRegressionMeasurementTool::Ingest::scenario = "BlueDogRegressionMeasurementFixtures::noDetection";
            in attribute expectedModelHash :>> BlueDogRegressionMeasurementTool::Ingest::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMeasurementTool::Ingest::sourceSnapshot = executionSnapshot;
        }
    }
    analysis excessReplacementRejected {
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic measurement ingestion with native accounting and objectives; no equipment qualification.";
            requiresExecutionContext = true;
            expectedEvaluated = false;
            expectedHolds = false;
            expectedError = "Replacement exceeds";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { actual.averageBusW >= 0 }
            require constraint { actual.executedModelHash == executionModelHash }
        }
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action actual : BlueDogRegressionMeasurementTool::Ingest {
            in attribute scenario :>> BlueDogRegressionMeasurementTool::Ingest::scenario = "BlueDogRegressionMeasurementFixtures::excessReplacement";
            in attribute expectedModelHash :>> BlueDogRegressionMeasurementTool::Ingest::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMeasurementTool::Ingest::sourceSnapshot = executionSnapshot;
        }
    }
    analysis undeclaredReplacementRejected {
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic measurement ingestion with native accounting and objectives; no equipment qualification.";
            requiresExecutionContext = true;
            expectedEvaluated = false;
            expectedHolds = false;
            expectedError = "Identify exactly";
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { actual.averageBusW >= 0 }
            require constraint { actual.executedModelHash == executionModelHash }
        }
        subject installation = BlueDogRegressionMeasurementTool::specimen;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action actual : BlueDogRegressionMeasurementTool::Ingest {
            in attribute scenario :>> BlueDogRegressionMeasurementTool::Ingest::scenario = "BlueDogRegressionMeasurementFixtures::missingReplacementScope";
            in attribute expectedModelHash :>> BlueDogRegressionMeasurementTool::Ingest::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMeasurementTool::Ingest::sourceSnapshot = executionSnapshot;
        }
    }
}
