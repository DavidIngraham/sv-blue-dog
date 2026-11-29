package BlueDogRegressionIntegratedRecovery {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis blockedApproachInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionRecoveryTool::Inputs::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::singleApproach";
        out attribute observationConfiguration :>> BlueDogRegressionRecoveryTool::Inputs::observationConfiguration = "BlueDogRegressionIntegratedFixtures::backupEnvelope";
        out attribute storedEnergyWh :>> BlueDogRegressionRecoveryTool::Inputs::storedEnergyWh = 20;
        out attribute stepSeconds :>> BlueDogRegressionRecoveryTool::Inputs::stepSeconds = 1;
        out attribute horizonSeconds :>> BlueDogRegressionRecoveryTool::Inputs::horizonSeconds = 100;
        out attribute trafficTrackSizes :>> BlueDogRegressionRecoveryTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionRecoveryTool::Inputs::trafficTrackXY [*] = (40,15,41,15);
        out attribute trafficNames :>> BlueDogRegressionRecoveryTool::Inputs::trafficNames [*] = ("blocked approach");
        out attribute trafficStartS :>> BlueDogRegressionRecoveryTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionRecoveryTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionRecoveryTool::Inputs::trafficLengthM [*] = (10);
        out attribute trafficBeamM :>> BlueDogRegressionRecoveryTool::Inputs::trafficBeamM [*] = (10);
        out attribute trafficClearanceM :>> BlueDogRegressionRecoveryTool::Inputs::trafficClearanceM [*] = (20);
        out attribute trafficStationaryS :>> BlueDogRegressionRecoveryTool::Inputs::trafficStationaryS [*] = (1000);
        out attribute trafficKinds :>> BlueDogRegressionRecoveryTool::Inputs::trafficKinds [*] = ("craft");
        out attribute trafficAisEquipped :>> BlueDogRegressionRecoveryTool::Inputs::trafficAisEquipped [*] = (false);
    }
    analysis blockedApproach {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery blockedApproach; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.outcome == "recovery_observed_obstruction" }
            require constraint { not actual.collision }
        }
        action actual : BlueDogRegressionRecoveryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Integrate::scenario = "BlueDogRegressionIntegratedRecovery::blockedApproachInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis alternativeApproachInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionRecoveryTool::Inputs::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::alternativeApproaches";
        out attribute observationConfiguration :>> BlueDogRegressionRecoveryTool::Inputs::observationConfiguration = "BlueDogRegressionIntegratedFixtures::backupEnvelope";
        out attribute storedEnergyWh :>> BlueDogRegressionRecoveryTool::Inputs::storedEnergyWh = 20;
        out attribute stepSeconds :>> BlueDogRegressionRecoveryTool::Inputs::stepSeconds = 1;
        out attribute horizonSeconds :>> BlueDogRegressionRecoveryTool::Inputs::horizonSeconds = 100;
        out attribute trafficTrackSizes :>> BlueDogRegressionRecoveryTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionRecoveryTool::Inputs::trafficTrackXY [*] = (40,0,41,0);
        out attribute trafficNames :>> BlueDogRegressionRecoveryTool::Inputs::trafficNames [*] = ("blocked approach");
        out attribute trafficStartS :>> BlueDogRegressionRecoveryTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionRecoveryTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionRecoveryTool::Inputs::trafficLengthM [*] = (10);
        out attribute trafficBeamM :>> BlueDogRegressionRecoveryTool::Inputs::trafficBeamM [*] = (10);
        out attribute trafficClearanceM :>> BlueDogRegressionRecoveryTool::Inputs::trafficClearanceM [*] = (20);
        out attribute trafficStationaryS :>> BlueDogRegressionRecoveryTool::Inputs::trafficStationaryS [*] = (1000);
        out attribute trafficKinds :>> BlueDogRegressionRecoveryTool::Inputs::trafficKinds [*] = ("craft");
        out attribute trafficAisEquipped :>> BlueDogRegressionRecoveryTool::Inputs::trafficAisEquipped [*] = (false);
    }
    analysis alternativeApproach {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery alternativeApproach; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.outcome == "recovery_approach_reached" }
            require constraint { actual.destination == ("alternative") }
            require constraint { not actual.collision }
            require constraint { not actual.clearanceViolated }
        }
        action actual : BlueDogRegressionRecoveryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Integrate::scenario = "BlueDogRegressionIntegratedRecovery::alternativeApproachInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
}
