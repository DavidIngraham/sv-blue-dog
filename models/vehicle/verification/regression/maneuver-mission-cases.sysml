package BlueDogRegressionManeuverMission {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis dynamicStepsInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (.5,8/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),BlueDogRegressionMissionObservations::Inputs.time#(5),BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute maneuverConfiguration :>> BlueDogRegressionMissionTool::Inputs::maneuverConfiguration = "BlueDogRegressionManeuverMissionFixtures::underway";
        out attribute commandLatencySeconds :>> BlueDogRegressionMissionTool::Inputs::commandLatencySeconds = 2;
    }
    analysis dynamicSteps : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionManeuverMission::dynamicStepsInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course dynamicSteps: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { maneuver_model == ("bounded-rate-hypothesis") }
            require constraint { maneuver_physical_validation == (false) }
            require constraint { not SequenceFunctions::isEmpty(maneuver_delta_deg) }
            require constraint { SequenceFunctions::size(maneuver_delta_deg) == SequenceFunctions::size(maneuver_interval_seconds) }
            require constraint { (1..SequenceFunctions::size(maneuver_delta_deg))->ControlFunctions::forAll { in i : Integer; RealFunctions::abs(maneuver_delta_deg#(i)) <= BlueDogRegressionManeuverMissionFixtures::underway.maxTurnRateDegS*maneuver_interval_seconds#(i)+1e-9 } }
        }
    }
    analysis legacyStepsInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (.5,8/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),BlueDogRegressionMissionObservations::Inputs.time#(5),BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute commandLatencySeconds :>> BlueDogRegressionMissionTool::Inputs::commandLatencySeconds = 2;
    }
    analysis legacySteps : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionManeuverMission::legacyStepsInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course legacySteps: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { SequenceFunctions::isEmpty(maneuver_model) }
            require constraint { SequenceFunctions::isEmpty(maneuver_delta_deg) }
        }
    }
    analysis calmCurrentInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (.5,8/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),BlueDogRegressionMissionObservations::Inputs.time#(5),BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute weather :>> BlueDogRegressionMissionTool::Inputs::weather [*] = (BlueDogRegressionMissionObservations::Inputs.weather#(1),0,.4,BlueDogRegressionMissionObservations::Inputs.weather#(4),BlueDogRegressionMissionObservations::Inputs.weather#(5),BlueDogRegressionMissionObservations::Inputs.weather#(6),BlueDogRegressionMissionObservations::Inputs.weather#(7),BlueDogRegressionMissionObservations::Inputs.weather#(8),BlueDogRegressionMissionObservations::Inputs.weather#(9),BlueDogRegressionMissionObservations::Inputs.weather#(10),BlueDogRegressionMissionObservations::Inputs.weather#(11),BlueDogRegressionMissionObservations::Inputs.weather#(12),BlueDogRegressionMissionObservations::Inputs.weather#(13),BlueDogRegressionMissionObservations::Inputs.weather#(14));
        out attribute maneuverConfiguration :>> BlueDogRegressionMissionTool::Inputs::maneuverConfiguration = "BlueDogRegressionManeuverMissionFixtures::stopped";
    }
    analysis calmCurrent : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionManeuverMission::calmCurrentInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course calmCurrent: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { not SequenceFunctions::isEmpty(maneuver_speed_mps) }
            require constraint { maneuver_speed_mps->ControlFunctions::forAll { in speed : Real; speed == 0 } }
            require constraint { maneuver_turn_rate_deg_s->ControlFunctions::forAll { in rate : Real; rate == 0 } }
            require constraint { Near(history_x_m#(SequenceFunctions::size(history_x_m)),76.8,1e-9,0) }
            require constraint { Near(history_y_m#(SequenceFunctions::size(history_y_m)),0,1e-9,0) }
            require constraint { Near(distance_m,3.2,1e-9,0) }
        }
    }
    analysis capsizeRestorationInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (.5,8/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),BlueDogRegressionMissionObservations::Inputs.time#(5),BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute maneuverConfiguration :>> BlueDogRegressionMissionTool::Inputs::maneuverConfiguration = "BlueDogRegressionManeuverMissionFixtures::underway";
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (1,3);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("capsize","unassisted_righting");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0,0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (true,true);
    }
    analysis capsizeRestoration : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionManeuverMission::capsizeRestorationInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course capsizeRestoration: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { command_record_indices#(1) == 1 }
            require constraint { command_status#(1) == "interrupted" }
            require constraint { command_interrupted_indices#(1) == 1 }
            require constraint { command_interrupted_seconds#(1) == 1 }
            require constraint { command_interrupted_reasons#(1) == "capsize" }
            require constraint { not SequenceFunctions::includes(command_completed_indices,1) }
            require constraint { SequenceFunctions::includes(history_mode,"capsized_drift") }
            require constraint { SequenceFunctions::includes(event_kinds,"unassisted_righting") }
        }
    }
}
