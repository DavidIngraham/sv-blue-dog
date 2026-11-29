package BlueDogRegressionNavigationIntegration {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis unknownStatus {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Observed-contact integration: unknownStatus";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.allowed == (false,false,false) }
            require constraint { actual.vesselStatusGaps#(1) > 0 }
        }
        action actual : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationIntegrationFixtures::unknownStatus";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis trackLoss {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Observed-contact integration: trackLoss";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.allowed#(1) or actual.allowed#(2) or actual.allowed#(3) }
            require constraint { not actual.allowed#(4) and not actual.allowed#(5) and not actual.allowed#(6) }
            require constraint { actual.memory == ("ownDuty","ownDuty","clear") }
        }
        action actual : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationIntegrationFixtures::trackLoss";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis unknownClearance {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Observed-contact integration: unknownClearance";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.memory == ("ownDuty","ownDuty") }
        }
        action actual : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationIntegrationFixtures::unknownClearance";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis channelDuty {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Observed-contact integration: channelDuty";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.allowed == (false,false,false,false,false,false) }
            require constraint { actual.traceCounts#(1) > 0 }
        }
        action actual : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationIntegrationFixtures::channelDuty";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis staleApproval {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Observed-contact integration: staleApproval";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.trackedApproval == (true,false) }
            require constraint { actual.approvalCounts#(2) == 0 }
        }
        action actual : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationIntegrationFixtures::staleApproval";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis driftArrival {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Observed-contact integration: driftArrival";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.allowed == (false) }
            require constraint { actual.trajectoryClear == (false) }
            require constraint { actual.directClear == (true) }
            require constraint { actual.traceCounts#(1) > 0 }
        }
        action actual : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationIntegrationFixtures::driftArrival";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis candidateConflict {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Observed-contact integration: candidateConflict";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.allowed == (false) }
            require constraint { actual.trajectoryClear == (false) }
            require constraint { actual.directClear == (true) }
        }
        action actual : BlueDogRegressionNavigationIntegrationTool::Observe {
            in attribute scenario :>> BlueDogRegressionNavigationIntegrationTool::Observe::scenario = "BlueDogRegressionNavigationIntegrationFixtures::candidateConflict";
            in attribute expectedModelHash :>> BlueDogRegressionNavigationIntegrationTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionNavigationIntegrationTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
}
