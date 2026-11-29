package BlueDogRegressionIntegratedMission {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis powerLossInputs : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::singleApproach";
        out attribute recoveryObservationConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryObservationConfiguration = "BlueDogRegressionIntegratedFixtures::backupEnvelope";
        out attribute eventSeconds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventKinds [*] = ("power_loss");
        out attribute eventDurationS :>> BlueDogRegressionIntegratedFixtures::Candidate::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSafetyConfirmed [*] = (false);
    }
    analysis powerLoss {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery powerLoss; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.recovery_outcome == ("recovery_approach_reached") }
            require constraint { actual.energy_mainStoredWh == (BlueDogRegressionMissionObservations::Inputs.energy#(2)) }
            require constraint { actual.energy_recoveryStoredWh#(1) > 0 }
            require constraint { actual.energy_recoveryStoredWh#(1) < 20 }
            require constraint { actual.outcome != "qualified_completion" }
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionIntegratedMission::powerLossInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis steeringLossInputs : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::singleApproach";
        out attribute recoveryObservationConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryObservationConfiguration = "BlueDogRegressionIntegratedFixtures::backupEnvelope";
        out attribute eventSeconds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventKinds [*] = ("steering_loss");
        out attribute eventDurationS :>> BlueDogRegressionIntegratedFixtures::Candidate::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSafetyConfirmed [*] = (false);
    }
    analysis steeringLoss {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery steeringLoss; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.recovery_outcome == ("recovery_approach_reached") }
            require constraint { actual.energy_mainStoredWh == (BlueDogRegressionMissionObservations::Inputs.energy#(2)) }
            require constraint { actual.energy_recoveryStoredWh#(1) > 0 }
            require constraint { actual.energy_recoveryStoredWh#(1) < 20 }
            require constraint { actual.outcome != "qualified_completion" }
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionIntegratedMission::steeringLossInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis capsizeInputs : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::singleApproach";
        out attribute recoveryObservationConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryObservationConfiguration = "BlueDogRegressionIntegratedFixtures::backupEnvelope";
        out attribute eventSeconds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventKinds [*] = ("capsize");
        out attribute eventDurationS :>> BlueDogRegressionIntegratedFixtures::Candidate::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSafetyConfirmed [*] = (false);
    }
    analysis capsize {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery capsize; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.recovery_outcome == ("recovery_approach_reached") }
            require constraint { actual.energy_mainStoredWh == (BlueDogRegressionMissionObservations::Inputs.energy#(2)) }
            require constraint { actual.energy_recoveryStoredWh#(1) > 0 }
            require constraint { actual.energy_recoveryStoredWh#(1) < 20 }
            require constraint { actual.outcome != "qualified_completion" }
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionIntegratedMission::capsizeInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis sharedFaultInputs : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::singleApproach";
        out attribute independentRecovery :>> BlueDogRegressionIntegratedFixtures::Candidate::independentRecovery = false;
        out attribute time :>> BlueDogRegressionIntegratedFixtures::Candidate::time [*] = (1,10/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),15,BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute eventSeconds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventKinds [*] = ("power_loss");
        out attribute eventDurationS :>> BlueDogRegressionIntegratedFixtures::Candidate::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSafetyConfirmed [*] = (false);
    }
    analysis sharedFault {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery sharedFault; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.recovery_outcome == ("recovery_unavailable_common_cause") }
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionIntegratedMission::sharedFaultInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis emptyBankInputs : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::singleApproach";
        out attribute recoveryBatteryWh :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryBatteryWh = 0;
        out attribute time :>> BlueDogRegressionIntegratedFixtures::Candidate::time [*] = (1,10/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),15,BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute eventSeconds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionIntegratedFixtures::Candidate::eventKinds [*] = ("power_loss");
        out attribute eventDurationS :>> BlueDogRegressionIntegratedFixtures::Candidate::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionIntegratedFixtures::Candidate::eventSafetyConfirmed [*] = (false);
    }
    analysis emptyBank {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery emptyBank; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.recovery_outcome != ("recovery_approach_reached") }
            require constraint { actual.energy_recoveryStoredWh == (0) }
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionIntegratedMission::emptyBankInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis standbyInputs : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryConfiguration = "BlueDogRegressionIntegratedFixtures::singleApproach";
        out attribute time :>> BlueDogRegressionIntegratedFixtures::Candidate::time [*] = (1,10/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),15,BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute energy :>> BlueDogRegressionIntegratedFixtures::Candidate::energy [*] = (BlueDogRegressionMissionObservations::Inputs.energy#(1),BlueDogRegressionMissionObservations::Inputs.energy#(2),BlueDogRegressionMissionObservations::Inputs.energy#(3),BlueDogRegressionMissionObservations::Inputs.energy#(4),BlueDogRegressionMissionObservations::Inputs.energy#(5),0,BlueDogRegressionMissionObservations::Inputs.energy#(7),BlueDogRegressionMissionObservations::Inputs.energy#(8));
    }
    analysis standby {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery standby; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { Near(actual.energy_recoveryStoredWh#(1),19.999722222222222,1e-9,0) }
            require constraint { actual.energy_mainStoredWh#(1) < BlueDogRegressionMissionObservations::Inputs.energy#(2) }
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionIntegratedMission::standbyInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis fastGuidanceInputs : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionIntegratedFixtures::Candidate::recoveryConfiguration = "";
        out attribute time :>> BlueDogRegressionIntegratedFixtures::Candidate::time [*] = (1,4,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),15,BlueDogRegressionMissionObservations::Inputs.time#(6));
    }
    analysis fastGuidance {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery fastGuidance; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionIntegratedMission::fastGuidanceInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
        out attribute scheduledTurns : Boolean [*] ordered nonunique = actual.command_scheduled_turn;
        out attribute scheduledAppliedSeconds : Real [*] ordered nonunique = actual.command_scheduled_applied_seconds;
        out attribute scheduledCompleteSeconds : Real [*] ordered nonunique = actual.command_scheduled_complete_seconds;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.outcome == "qualified_completion" }
            require constraint { actual.crossing_directions == (-1,-1,1,1) }
            require constraint { SequenceFunctions::includes(scheduledTurns,true) }
            require constraint { not SequenceFunctions::includes(actual.command_incomplete_schedule_turn,true) }
            require constraint { (1..SequenceFunctions::size(scheduledTurns))->ControlFunctions::forAll { in i : Integer; not scheduledTurns#(i) or RealFunctions::abs(scheduledCompleteSeconds#(i)-scheduledAppliedSeconds#(i)-15) < 1e-8 } }
        }
    }
}
