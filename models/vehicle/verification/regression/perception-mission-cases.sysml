package BlueDogRegressionPerceptionMission {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis allMissedEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 10000;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 10000;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 10000;
        out attribute missProbability :>> BlueDogRegressionPerceptionTool::Envelope::missProbability = 1;
    }
    analysis blindEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionPerceptionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 0;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 0;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 0;
    }
    analysis totalMissesInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionMissionTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionMissionTool::Inputs::trafficTrackXY [*] = (0,0,1,0);
        out attribute trafficNames :>> BlueDogRegressionMissionTool::Inputs::trafficNames [*] = ("unseen obstruction");
        out attribute trafficStartS :>> BlueDogRegressionMissionTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionMissionTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionMissionTool::Inputs::trafficLengthM [*] = (4000);
        out attribute trafficBeamM :>> BlueDogRegressionMissionTool::Inputs::trafficBeamM [*] = (4000);
        out attribute trafficClearanceM :>> BlueDogRegressionMissionTool::Inputs::trafficClearanceM [*] = (0);
        out attribute trafficStationaryS :>> BlueDogRegressionMissionTool::Inputs::trafficStationaryS [*] = (14400);
        out attribute trafficKinds :>> BlueDogRegressionMissionTool::Inputs::trafficKinds [*] = ("craft");
        out attribute trafficAisEquipped :>> BlueDogRegressionMissionTool::Inputs::trafficAisEquipped [*] = (false);
        out attribute observationConfiguration :>> BlueDogRegressionMissionTool::Inputs::observationConfiguration = "BlueDogRegressionPerceptionMission::allMissedEnvelope";
    }
    analysis totalMisses : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionPerceptionMission::totalMissesInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course totalMisses: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "safety_violation" }
            require constraint { cause == "traffic_collision" }
            require constraint { elapsed_seconds > 0 }
            require constraint { SequenceFunctions::size(observation_sample_seconds) == 0 }
        }
    }
    analysis oracleObstructionInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionMissionTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionMissionTool::Inputs::trafficTrackXY [*] = (0,0,1,0);
        out attribute trafficNames :>> BlueDogRegressionMissionTool::Inputs::trafficNames [*] = ("unseen obstruction");
        out attribute trafficStartS :>> BlueDogRegressionMissionTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionMissionTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionMissionTool::Inputs::trafficLengthM [*] = (4000);
        out attribute trafficBeamM :>> BlueDogRegressionMissionTool::Inputs::trafficBeamM [*] = (4000);
        out attribute trafficClearanceM :>> BlueDogRegressionMissionTool::Inputs::trafficClearanceM [*] = (0);
        out attribute trafficStationaryS :>> BlueDogRegressionMissionTool::Inputs::trafficStationaryS [*] = (14400);
        out attribute trafficKinds :>> BlueDogRegressionMissionTool::Inputs::trafficKinds [*] = ("craft");
        out attribute trafficAisEquipped :>> BlueDogRegressionMissionTool::Inputs::trafficAisEquipped [*] = (false);
    }
    analysis oracleObstruction : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionPerceptionMission::oracleObstructionInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course oracleObstruction: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { cause == "no_safe_control_in_controller_search" }
        }
    }
    analysis unseenWeedInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionMissionTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionMissionTool::Inputs::trafficTrackXY [*] = (0,0,1,0);
        out attribute trafficNames :>> BlueDogRegressionMissionTool::Inputs::trafficNames [*] = ("weed");
        out attribute trafficStartS :>> BlueDogRegressionMissionTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionMissionTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionMissionTool::Inputs::trafficLengthM [*] = (4000);
        out attribute trafficBeamM :>> BlueDogRegressionMissionTool::Inputs::trafficBeamM [*] = (4000);
        out attribute trafficClearanceM :>> BlueDogRegressionMissionTool::Inputs::trafficClearanceM [*] = (0);
        out attribute trafficStationaryS :>> BlueDogRegressionMissionTool::Inputs::trafficStationaryS [*] = (14400);
        out attribute trafficKinds :>> BlueDogRegressionMissionTool::Inputs::trafficKinds [*] = ("weed");
        out attribute trafficAisEquipped :>> BlueDogRegressionMissionTool::Inputs::trafficAisEquipped [*] = (false);
        out attribute observationConfiguration :>> BlueDogRegressionMissionTool::Inputs::observationConfiguration = "BlueDogRegressionPerceptionMission::blindEnvelope";
    }
    analysis unseenWeed : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionPerceptionMission::unseenWeedInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course unseenWeed: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "safety_violation" }
            require constraint { cause == "weed_contact" }
        }
    }
    analysis steeringCommonCauseInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("steering_loss");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
    }
    analysis steeringCommonCause : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionPerceptionMission::steeringCommonCauseInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course steeringCommonCause: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { recovery_outcome == ("recovery_unavailable_common_cause") }
            require constraint { not SequenceFunctions::includes(event_kinds,"motor_use") }
        }
    }
    analysis powerCommonCauseInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("power_loss");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
    }
    analysis powerCommonCause : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionPerceptionMission::powerCommonCauseInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course powerCommonCause: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { recovery_outcome == ("recovery_unavailable_common_cause") }
            require constraint { not SequenceFunctions::includes(event_kinds,"motor_use") }
        }
    }
}
