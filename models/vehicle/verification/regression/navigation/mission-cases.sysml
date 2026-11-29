package BlueDogRegressionNavigationMission {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis baselineInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionMissionTool::Inputs::observationConfiguration = "BlueDogRegressionPerceptionTool::baselineEnvelope";
        out attribute retainCurrentHeadingCandidate :>> BlueDogRegressionMissionTool::Inputs::retainCurrentHeadingCandidate = true;
    }
    analysis navigationInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute observationConfiguration :>> BlueDogRegressionMissionTool::Inputs::observationConfiguration = "BlueDogRegressionPerceptionTool::baselineEnvelope";
        out attribute retainCurrentHeadingCandidate :>> BlueDogRegressionMissionTool::Inputs::retainCurrentHeadingCandidate = true;
        out attribute navigationConfiguration :>> BlueDogRegressionMissionTool::Inputs::navigationConfiguration = "BlueDogRegressionNavigationObservationFixtures::assessedContext";
    }
    analysis unseenInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionMissionTool::Inputs::trafficTrackSizes [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficTrackSizes;
        out attribute trafficTrackXY :>> BlueDogRegressionMissionTool::Inputs::trafficTrackXY [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficTrackXY;
        out attribute trafficNames :>> BlueDogRegressionMissionTool::Inputs::trafficNames [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficNames;
        out attribute trafficStartS :>> BlueDogRegressionMissionTool::Inputs::trafficStartS [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficStartS;
        out attribute trafficSpeedMps :>> BlueDogRegressionMissionTool::Inputs::trafficSpeedMps [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficSpeedMps;
        out attribute trafficLengthM :>> BlueDogRegressionMissionTool::Inputs::trafficLengthM [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficLengthM;
        out attribute trafficBeamM :>> BlueDogRegressionMissionTool::Inputs::trafficBeamM [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficBeamM;
        out attribute trafficClearanceM :>> BlueDogRegressionMissionTool::Inputs::trafficClearanceM [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficClearanceM;
        out attribute trafficStationaryS :>> BlueDogRegressionMissionTool::Inputs::trafficStationaryS [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficStationaryS;
        out attribute trafficKinds :>> BlueDogRegressionMissionTool::Inputs::trafficKinds [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficKinds;
        out attribute trafficAisEquipped :>> BlueDogRegressionMissionTool::Inputs::trafficAisEquipped [*] = BlueDogRegressionPerceptionMission::totalMissesInputs.trafficAisEquipped;
        out attribute observationConfiguration :>> BlueDogRegressionMissionTool::Inputs::observationConfiguration = "BlueDogRegressionPerceptionMission::blindEnvelope";
        out attribute navigationConfiguration :>> BlueDogRegressionMissionTool::Inputs::navigationConfiguration = "BlueDogRegressionNavigationObservationFixtures::assessedContext";
    }
    analysis unseenTargetRemainsHazard {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic navigation observation boundary: unseenTargetRemainsHazard";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.cause == "traffic_collision" }
            require constraint { actual.navigation_filtered_candidates == (0) }
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionNavigationMission::unseenInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis emptySceneParity {
        subject vessel = BlueDogRegressionNavigationIntegrationTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic navigation observation boundary: emptySceneParity";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { baseline.executedModelHash == executionModelHash }
            require constraint { navigation.executedModelHash == executionModelHash }
            require constraint { SequenceFunctions::size(baseline.history_time_s) > 0 }
            require constraint { baseline.history_time_s == navigation.history_time_s }
            require constraint { baseline.history_x_m == navigation.history_x_m }
            require constraint { baseline.history_y_m == navigation.history_y_m }
            require constraint { baseline.history_energy_wh == navigation.history_energy_wh }
            require constraint { baseline.history_mode == navigation.history_mode }
            require constraint { baseline.history_communications_available == navigation.history_communications_available }
            require constraint { baseline.energy_mainStoredWh == navigation.energy_mainStoredWh }
            require constraint { baseline.energy_recoveryStoredWh == navigation.energy_recoveryStoredWh }
            require constraint { baseline.energy_recoveryInitialWh == navigation.energy_recoveryInitialWh }
            require constraint { baseline.energy_recoveryStandbyW == navigation.energy_recoveryStandbyW }
        }
        action baseline : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionNavigationMission::baselineInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
        action navigation : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionNavigationMission::navigationInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
}
