package BlueDogRegressionIntegratedPerception {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis backupActivationInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackSizes [*] = ();
        out attribute trafficTrackXY :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackXY [*] = ();
        out attribute trafficNames :>> BlueDogRegressionPerceptionTool::Inputs::trafficNames [*] = ();
        out attribute trafficStartS :>> BlueDogRegressionPerceptionTool::Inputs::trafficStartS [*] = ();
        out attribute trafficSpeedMps :>> BlueDogRegressionPerceptionTool::Inputs::trafficSpeedMps [*] = ();
        out attribute trafficLengthM :>> BlueDogRegressionPerceptionTool::Inputs::trafficLengthM [*] = ();
        out attribute trafficBeamM :>> BlueDogRegressionPerceptionTool::Inputs::trafficBeamM [*] = ();
        out attribute trafficClearanceM :>> BlueDogRegressionPerceptionTool::Inputs::trafficClearanceM [*] = ();
        out attribute trafficStationaryS :>> BlueDogRegressionPerceptionTool::Inputs::trafficStationaryS [*] = ();
        out attribute trafficKinds :>> BlueDogRegressionPerceptionTool::Inputs::trafficKinds [*] = ();
        out attribute trafficAisEquipped :>> BlueDogRegressionPerceptionTool::Inputs::trafficAisEquipped [*] = ();
        out attribute activationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::activationSeconds [*] = (30);
        out attribute observationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::observationSeconds [*] = (30);
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionIntegratedFixtures::backupEnvelope";
    }
    analysis backupActivation {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery backupActivation; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.contactCounts == (0) }
            require constraint { actual.nextBoundarySeconds == (31) }
            require constraint { actual.sampleCounts == (1) }
        }
        action actual : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionIntegratedPerception::backupActivationInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis usedProviderRejectedInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackSizes [*] = ();
        out attribute trafficTrackXY :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackXY [*] = ();
        out attribute trafficNames :>> BlueDogRegressionPerceptionTool::Inputs::trafficNames [*] = ();
        out attribute trafficStartS :>> BlueDogRegressionPerceptionTool::Inputs::trafficStartS [*] = ();
        out attribute trafficSpeedMps :>> BlueDogRegressionPerceptionTool::Inputs::trafficSpeedMps [*] = ();
        out attribute trafficLengthM :>> BlueDogRegressionPerceptionTool::Inputs::trafficLengthM [*] = ();
        out attribute trafficBeamM :>> BlueDogRegressionPerceptionTool::Inputs::trafficBeamM [*] = ();
        out attribute trafficClearanceM :>> BlueDogRegressionPerceptionTool::Inputs::trafficClearanceM [*] = ();
        out attribute trafficStationaryS :>> BlueDogRegressionPerceptionTool::Inputs::trafficStationaryS [*] = ();
        out attribute trafficKinds :>> BlueDogRegressionPerceptionTool::Inputs::trafficKinds [*] = ();
        out attribute trafficAisEquipped :>> BlueDogRegressionPerceptionTool::Inputs::trafficAisEquipped [*] = ();
        out attribute activationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::activationSeconds [*] = (30);
        out attribute reactivationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::reactivationSeconds [*] = (31);
        out attribute observationSeconds :>> BlueDogRegressionPerceptionTool::Inputs::observationSeconds [*] = (30);
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionIntegratedFixtures::backupEnvelope";
    }
    analysis usedProviderRejected {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.contactCounts == (0) }
        }
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic integration rejection: usedProviderRejected";
            requiresExecutionContext = true;
            expectedEvaluated = false;
            expectedHolds = false;
            expectedError = "Only an unused observation provider";
        }
        action actual : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionIntegratedPerception::usedProviderRejectedInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis handoffAllowanceInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionIntegratedFixtures::handoffEnvelope";
        out attribute trafficTrackXY :>> BlueDogRegressionPerceptionTool::Inputs::trafficTrackXY [*] = (20,0,21,0);
        out attribute trafficNames :>> BlueDogRegressionPerceptionTool::Inputs::trafficNames [*] = ("stationary");
        out attribute trafficSpeedMps :>> BlueDogRegressionPerceptionTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficClearanceM :>> BlueDogRegressionPerceptionTool::Inputs::trafficClearanceM [*] = (3);
        out attribute trafficStationaryS :>> BlueDogRegressionPerceptionTool::Inputs::trafficStationaryS [*] = (100);
    }
    analysis handoffAllowance {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery handoffAllowance; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.contactClearanceM == (13) }
            require constraint { actual.truthClearanceM == (3) }
            require constraint { actual.providerClearanceAllowanceM == (10) }
        }
        action actual : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionIntegratedPerception::handoffAllowanceInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
    analysis negativeAllowanceRejectedInputs : BlueDogRegressionPerceptionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionPerceptionTool::Inputs::observationConfiguration = "BlueDogRegressionIntegratedFixtures::invalidAllowanceEnvelope";
    }
    analysis negativeAllowanceRejected {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.contactCounts == (0) }
        }
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic integration rejection: negativeAllowanceRejected";
            requiresExecutionContext = true;
            expectedEvaluated = false;
            expectedHolds = false;
            expectedError = "Nonnegative observation clearance allowance";
        }
        action actual : BlueDogRegressionPerceptionTool::Observe {
            in attribute scenario :>> BlueDogRegressionPerceptionTool::Observe::scenario = "BlueDogRegressionIntegratedPerception::negativeAllowanceRejectedInputs";
            in attribute expectedModelHash :>> BlueDogRegressionPerceptionTool::Observe::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionPerceptionTool::Observe::sourceSnapshot = executionSnapshot;
        }
    }
}
