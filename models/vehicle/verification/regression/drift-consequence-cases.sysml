package BlueDogRegressionDriftConsequences {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis depletedDriftCoarseInputs : BlueDogRegressionDriftTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute stepSeconds :>> BlueDogRegressionDriftTool::Inputs::stepSeconds = 1;
    }
    analysis depletedDriftCoarse {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery depletedDriftCoarse; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.termination == "shore_contact" }
            require constraint { Near(actual.seconds,10,1e-12,1e-6) }
            require constraint { Near(actual.positionM#(1),10,1e-12,1e-6) }
            require constraint { Near(actual.positionM#(2),0,1e-12,1e-6) }
            require constraint { actual.energyWh == 0 and actual.energyExhausted }
        }
        action actual : BlueDogRegressionDriftTool::Integrate {
            in attribute scenario :>> BlueDogRegressionDriftTool::Integrate::scenario = "BlueDogRegressionDriftConsequences::depletedDriftCoarseInputs";
            in attribute expectedModelHash :>> BlueDogRegressionDriftTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionDriftTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis depletedDriftFineInputs : BlueDogRegressionDriftTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute stepSeconds :>> BlueDogRegressionDriftTool::Inputs::stepSeconds = 0.5;
    }
    analysis depletedDriftFine {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery depletedDriftFine; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.termination == "shore_contact" }
            require constraint { Near(actual.seconds,10,1e-12,1e-6) }
            require constraint { Near(actual.positionM#(1),10,1e-12,1e-6) }
            require constraint { Near(actual.positionM#(2),0,1e-12,1e-6) }
            require constraint { actual.energyWh == 0 and actual.energyExhausted }
        }
        action actual : BlueDogRegressionDriftTool::Integrate {
            in attribute scenario :>> BlueDogRegressionDriftTool::Integrate::scenario = "BlueDogRegressionDriftConsequences::depletedDriftFineInputs";
            in attribute expectedModelHash :>> BlueDogRegressionDriftTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionDriftTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis clearanceThenCollisionInputs : BlueDogRegressionDriftTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute waterBoundsM :>> BlueDogRegressionDriftTool::Inputs::waterBoundsM [*] = (-20,-20,20,20);
        out attribute storedEnergyWh :>> BlueDogRegressionDriftTool::Inputs::storedEnergyWh = 5;
        out attribute essentialW :>> BlueDogRegressionDriftTool::Inputs::essentialW = 0;
        out attribute stepSeconds :>> BlueDogRegressionDriftTool::Inputs::stepSeconds = 0.5;
        out attribute trafficTrackSizes :>> BlueDogRegressionDriftTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionDriftTool::Inputs::trafficTrackXY [*] = (8,0,9,0);
        out attribute trafficNames :>> BlueDogRegressionDriftTool::Inputs::trafficNames [*] = ("blocker");
        out attribute trafficStartS :>> BlueDogRegressionDriftTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionDriftTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionDriftTool::Inputs::trafficLengthM [*] = (2);
        out attribute trafficBeamM :>> BlueDogRegressionDriftTool::Inputs::trafficBeamM [*] = (2);
        out attribute trafficClearanceM :>> BlueDogRegressionDriftTool::Inputs::trafficClearanceM [*] = (3);
        out attribute trafficStationaryS :>> BlueDogRegressionDriftTool::Inputs::trafficStationaryS [*] = (100);
        out attribute trafficKinds :>> BlueDogRegressionDriftTool::Inputs::trafficKinds [*] = ("craft");
        out attribute trafficAisEquipped :>> BlueDogRegressionDriftTool::Inputs::trafficAisEquipped [*] = (false);
    }
    analysis clearanceThenCollision {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery clearanceThenCollision; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.termination == "drift_collision" }
            require constraint { actual.clearanceViolated }
            require constraint { actual.seconds > 0 }
            require constraint { actual.energyWh == 5 }
        }
        action actual : BlueDogRegressionDriftTool::Integrate {
            in attribute scenario :>> BlueDogRegressionDriftTool::Integrate::scenario = "BlueDogRegressionDriftConsequences::clearanceThenCollisionInputs";
            in attribute expectedModelHash :>> BlueDogRegressionDriftTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionDriftTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis commonCauseHorizonInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute continueAfterAbort :>> BlueDogRegressionMissionTool::Inputs::continueAfterAbort = true;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (BlueDogRegressionMissionObservations::Inputs.time#(1),20/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),BlueDogRegressionMissionObservations::Inputs.time#(5),BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("steering_loss");
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
    }
    analysis commonCauseHorizon : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionDriftConsequences::commonCauseHorizonInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course commonCauseHorizon: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { elapsed_seconds == 20 }
            require constraint { consequence_termination == ("drift_censored") }
            require constraint { recovery_outcome == ("recovery_unavailable_common_cause") }
            require constraint { outcome != "qualified_completion" }
        }
    }
    analysis completedRecoveryConfiguration {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute waterBoundsM : Real [*] ordered nonunique = BlueDogRegressionMissionExecution::completionInputs.waterBoundsM;
        out attribute sitePositionM : Real [*] ordered nonunique = (80,30);
        out attribute capability : Real [*] ordered nonunique = (2,50,8,1.2,2);
        out attribute siteName : String = "test";
        out attribute accessReference : String = "synthetic";
        out attribute approachReference : String = "synthetic";
    }
    analysis completedRecoveryInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute continueAfterAbort :>> BlueDogRegressionMissionTool::Inputs::continueAfterAbort = true;
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionDriftConsequences::completedRecoveryConfiguration";
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("sensing_loss");
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
    }
    analysis completedRecovery : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionDriftConsequences::completedRecoveryInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course completedRecovery: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { recovery_outcome == ("recovery_approach_reached") }
            require constraint { consequence_termination == ("recovery_approach_reached") }
        }
    }
}
