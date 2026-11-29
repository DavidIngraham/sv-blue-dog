package BlueDogRegressionRecoveryExecution {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis withoutInvertedCapability {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute waterBoundsM : Real [*] ordered nonunique = BlueDogRegressionRecoveryIntegration::Inputs.waterBoundsM;
        out attribute sitePositionM : Real [*] ordered nonunique = BlueDogRegressionRecoveryIntegration::Inputs.sitePositionM;
        out attribute capability : Real [*] ordered nonunique = (2,50,8,1.2,2);
        out attribute siteName : String = BlueDogRegressionRecoveryIntegration::Inputs.siteName;
        out attribute accessReference : String = BlueDogRegressionRecoveryIntegration::Inputs.accessReference;
        out attribute approachReference : String = BlueDogRegressionRecoveryIntegration::Inputs.approachReference;
    }
    analysis nearInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionM :>> BlueDogRegressionRecoveryTool::Inputs::positionM [*] = (0,300);
    }
    analysis farInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
    analysis adverseInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute currentVelocityXY :>> BlueDogRegressionRecoveryTool::Inputs::currentVelocityXY [*] = (0,-1);
    }
    analysis unavailableInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute currentVelocityXY :>> BlueDogRegressionRecoveryTool::Inputs::currentVelocityXY [*] = (0,-3);
    }
    analysis invertedInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute capsized :>> BlueDogRegressionRecoveryTool::Inputs::capsized = true;
    }
    analysis missingInvertedInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute capsized :>> BlueDogRegressionRecoveryTool::Inputs::capsized = true;
        out attribute recoveryConfiguration :>> BlueDogRegressionRecoveryTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryExecution::withoutInvertedCapability";
    }
    analysis dynamicReserveInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute positionM :>> BlueDogRegressionRecoveryTool::Inputs::positionM [*] = (80,0);
        out attribute currentVelocityXY :>> BlueDogRegressionRecoveryTool::Inputs::currentVelocityXY [*] = (-0.4,0);
    }
    analysis changingCurrentInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute currentChangeSeconds :>> BlueDogRegressionRecoveryTool::Inputs::currentChangeSeconds [*] = (0,20);
        out attribute currentVelocityXY :>> BlueDogRegressionRecoveryTool::Inputs::currentVelocityXY [*] = (0,0,0,-3);
    }
    analysis collisionInputs : BlueDogRegressionRecoveryTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionRecoveryTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionRecoveryTool::Inputs::trafficTrackXY [*] = (0,100,1,100);
        out attribute trafficNames :>> BlueDogRegressionRecoveryTool::Inputs::trafficNames [*] = ("unseen anchored craft");
        out attribute trafficStartS :>> BlueDogRegressionRecoveryTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionRecoveryTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionRecoveryTool::Inputs::trafficLengthM [*] = (10);
        out attribute trafficBeamM :>> BlueDogRegressionRecoveryTool::Inputs::trafficBeamM [*] = (5);
        out attribute trafficClearanceM :>> BlueDogRegressionRecoveryTool::Inputs::trafficClearanceM [*] = (0);
        out attribute trafficStationaryS :>> BlueDogRegressionRecoveryTool::Inputs::trafficStationaryS [*] = (3600);
        out attribute trafficKinds :>> BlueDogRegressionRecoveryTool::Inputs::trafficKinds [*] = ("craft");
        out attribute trafficAisEquipped :>> BlueDogRegressionRecoveryTool::Inputs::trafficAisEquipped [*] = (false);
    }
    analysis positionAndCurrentReserve {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery positionAndCurrentReserve; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { near.executedModelHash == executionModelHash }
            require constraint { far.executedModelHash == executionModelHash }
            require constraint { adverse.executedModelHash == executionModelHash }
            require constraint { unavailable.executedModelHash == executionModelHash }
            require constraint { near.reserveWh#(1) < far.reserveWh#(1) }
            require constraint { far.reserveWh#(1) < adverse.reserveWh#(1) }
            require constraint { near.planExists and far.planExists and adverse.planExists }
            require constraint { not unavailable.planExists }
            require constraint { SequenceFunctions::size(unavailable.reserveWh) == 0 }
        }
        action near : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::nearInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
        action far : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::farInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
        action adverse : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::adverseInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
        action unavailable : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::unavailableInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
    }
    analysis invertedCapability {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery invertedCapability; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { upright.executedModelHash == executionModelHash }
            require constraint { inverted.executedModelHash == executionModelHash }
            require constraint { missing.executedModelHash == executionModelHash }
            require constraint { Near(inverted.seconds#(1),2*upright.seconds#(1),1e-12,1e-6) }
            require constraint { inverted.reserveWh#(1) > upright.reserveWh#(1) }
            require constraint { not missing.planExists }
            require constraint { SequenceFunctions::size(missing.reserveWh) == 0 }
        }
        action upright : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::farInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
        action inverted : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::invertedInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
        action missing : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::missingInvertedInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
    }
    analysis currentExceedsAuthority {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery currentExceedsAuthority; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.outcome == "recovery_current_exceeds_authority" }
            require constraint { actual.seconds == 20 }
        }
        action actual : BlueDogRegressionRecoveryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Integrate::scenario = "BlueDogRegressionRecoveryExecution::changingCurrentInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis undetectedCollision {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery undetectedCollision; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.outcome == "recovery_collision" }
            require constraint { actual.collision }
        }
        action actual : BlueDogRegressionRecoveryTool::Integrate {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Integrate::scenario = "BlueDogRegressionRecoveryExecution::collisionInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Integrate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Integrate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis capsizeWithoutCommunicationsInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0,0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("communications_loss","capsize");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (3600,0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false,false);
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryIntegration::Inputs";
    }
    analysis capsizeWithoutCommunications : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionRecoveryExecution::capsizeWithoutCommunicationsInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course capsizeWithoutCommunications: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { recovery_outcome#(1) == "recovery_approach_reached" }
            require constraint { Near(recovery_position_m#(1),0,1e-12,1e-6) }
            require constraint { Near(recovery_position_m#(2),400,1e-12,1e-6) }
            require constraint { SequenceFunctions::includes(event_kinds,"abort_alert_queued") }
            require constraint { SequenceFunctions::includes(event_kinds,"motor_use") }
            require constraint { not SequenceFunctions::includes(history_communications_available,true) }
        }
    }
    analysis refugeHoldInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("refuge_entry");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryIntegration::Inputs";
    }
    analysis refugeHold : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionRecoveryExecution::refugeHoldInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course refugeHold: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { recovery_outcome#(1) == "awaiting_operator_retrieval_or_relocation" }
            require constraint { not SequenceFunctions::includes(event_kinds,"motor_use") }
        }
    }
    analysis missingRecoveryModelInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("capsize");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
    }
    analysis missingRecoveryModel : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionRecoveryExecution::missingRecoveryModelInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course missingRecoveryModel: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { recovery_outcome#(1) == "recovery_model_unavailable" }
        }
    }
    analysis invalidForecastWithoutLinkInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0,0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("communications_loss","forecast_invalidated");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (3600,0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false,false);
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryIntegration::Inputs";
    }
    analysis invalidForecastWithoutLink : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionRecoveryExecution::invalidForecastWithoutLinkInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course invalidForecastWithoutLink: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { cause == "forecast_no_longer_applicable" }
            require constraint { recovery_outcome#(1) == "recovery_approach_reached" }
            require constraint { SequenceFunctions::includes(event_kinds,"abort_alert_queued") }
        }
    }
    analysis manualWeatherUpdateInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("manual_weather_update");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryIntegration::Inputs";
    }
    analysis manualWeatherUpdate : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionRecoveryExecution::manualWeatherUpdateInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course manualWeatherUpdate: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { cause == "manual_weather_update" }
        }
    }
    analysis weatherBaselineInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryIntegration::Inputs";
    }
    analysis weatherOutageInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("weather_service_loss");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (3600);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryIntegration::Inputs";
    }
    analysis weatherServiceOutage {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery weatherServiceOutage; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { baseline.executedModelHash == executionModelHash }
            require constraint { outage.executedModelHash == executionModelHash }
            require constraint { baseline.outcome == outage.outcome }
            require constraint { baseline.cause == outage.cause }
            require constraint { baseline.elapsed_seconds == outage.elapsed_seconds }
        }
        action baseline : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionRecoveryExecution::weatherBaselineInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
        action outage : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionRecoveryExecution::weatherOutageInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
        }
    }
    analysis dynamicMissionInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute recoveryConfiguration :>> BlueDogRegressionMissionTool::Inputs::recoveryConfiguration = "BlueDogRegressionRecoveryIntegration::Inputs";
        out attribute energy :>> BlueDogRegressionMissionTool::Inputs::energy [*] = (500,500,60,5,0.01,0,0.85,0.9);
    }
    analysis dynamicReserve {
        subject vessel = BlueDogRegressionRecoveryTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic recovery dynamicReserve; external geometry and integration, native objectives.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        objective expected {
            require constraint { reserve.executedModelHash == executionModelHash }
            require constraint { actual.executedModelHash == executionModelHash }
            require constraint { actual.outcome == "disqualified" }
            require constraint { actual.cause == "course_recovery_reserve_trigger" }
            require constraint { actual.recovery_outcome#(1) == "recovery_approach_reached" }
            require constraint { actual.minimum_energy_wh >= BlueDogRegressionRecoveryIntegration::Inputs.capability#(5) }
        }
        action reserve : BlueDogRegressionRecoveryTool::Plan {
            in attribute scenario :>> BlueDogRegressionRecoveryTool::Plan::scenario = "BlueDogRegressionRecoveryExecution::dynamicReserveInputs";
            in attribute expectedModelHash :>> BlueDogRegressionRecoveryTool::Plan::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionRecoveryTool::Plan::sourceSnapshot = executionSnapshot;
        }
        action actual : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> BlueDogRegressionMissionTool::Simulate::scenario = "BlueDogRegressionRecoveryExecution::dynamicMissionInputs";
            in attribute expectedModelHash :>> BlueDogRegressionMissionTool::Simulate::expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> BlueDogRegressionMissionTool::Simulate::sourceSnapshot = executionSnapshot;
            in attribute overrideStoredEnergy :>> BlueDogRegressionMissionTool::Simulate::overrideStoredEnergy = true;
            in attribute storedEnergyWh :>> BlueDogRegressionMissionTool::Simulate::storedEnergyWh = reserve.reserveWh#(1) + 0.01;
        }
    }
}
