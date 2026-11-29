package BlueDogRegressionMissionGeometry {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis interventionBetweenStepsInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (7);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("operator_intervention");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
    }
    analysis interventionBetweenSteps : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionGeometry::interventionBetweenStepsInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course interventionBetweenSteps: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { elapsed_seconds == 7 }
        }
    }
    analysis instantManeuverChargeInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute energy :>> BlueDogRegressionMissionTool::Inputs::energy [*] = (500,60.001,60,0,0.01,0,0.85,0.9);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
    }
    analysis instantManeuverCharge : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionGeometry::instantManeuverChargeInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course instantManeuverCharge: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { cause == "course_recovery_reserve_trigger" }
            require constraint { history_time_s#(SequenceFunctions::size(history_time_s)) == elapsed_seconds }
            require constraint { history_energy_wh#(SequenceFunctions::size(history_energy_wh)) == minimum_energy_wh }
            require constraint { minimum_energy_wh < 60 }
        }
    }
    analysis blockedTrafficInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute trafficTrackSizes :>> BlueDogRegressionMissionTool::Inputs::trafficTrackSizes [*] = (2);
        out attribute trafficTrackXY :>> BlueDogRegressionMissionTool::Inputs::trafficTrackXY [*] = (0,0,1,0);
        out attribute trafficNames :>> BlueDogRegressionMissionTool::Inputs::trafficNames [*] = ("blocked channel");
        out attribute trafficStartS :>> BlueDogRegressionMissionTool::Inputs::trafficStartS [*] = (0);
        out attribute trafficSpeedMps :>> BlueDogRegressionMissionTool::Inputs::trafficSpeedMps [*] = (0);
        out attribute trafficLengthM :>> BlueDogRegressionMissionTool::Inputs::trafficLengthM [*] = (4000);
        out attribute trafficBeamM :>> BlueDogRegressionMissionTool::Inputs::trafficBeamM [*] = (4000);
        out attribute trafficClearanceM :>> BlueDogRegressionMissionTool::Inputs::trafficClearanceM [*] = (0);
        out attribute trafficStationaryS :>> BlueDogRegressionMissionTool::Inputs::trafficStationaryS [*] = (14400);
        out attribute trafficKinds :>> BlueDogRegressionMissionTool::Inputs::trafficKinds [*] = ("craft");
        out attribute trafficAisEquipped :>> BlueDogRegressionMissionTool::Inputs::trafficAisEquipped [*] = (false);
    }
    analysis blockedTraffic : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionGeometry::blockedTrafficInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course blockedTraffic: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "incomplete" }
            require constraint { cause == "no_safe_control_in_controller_search" }
            require constraint { elapsed_seconds == 0 }
        }
    }
    analysis portRoundingInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute waterExclusionCircles :>> BlueDogRegressionMissionTool::Inputs::waterExclusionCircles [*] = (-1000,0,80);
        out attribute routeXY :>> BlueDogRegressionMissionTool::Inputs::routeXY [*] = (0,150,-1000,150);
        out attribute geometryGateNames :>> BlueDogRegressionMissionTool::Inputs::geometryGateNames [*] = ("eastGate","westGate","turnGate","returnGate");
        out attribute gateSegmentsXY :>> BlueDogRegressionMissionTool::Inputs::gateSegmentsXY [*] = (0,250,0,50,-1000,80,-1000,220,-1080,0,-1220,0,-1000,-80,-1000,-220);
        out attribute gateNames :>> BlueDogRegressionMissionTool::Inputs::gateNames [*] = ("eastGate","westGate","turnGate","returnGate","eastGate");
        out attribute gateDirections :>> BlueDogRegressionMissionTool::Inputs::gateDirections [*] = (-1,1,1,1,1);
    }
    analysis portRounding : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionGeometry::portRoundingInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course portRounding: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "qualified_completion" }
            require constraint { crossing_names == portRoundingInputs.gateNames }
            require constraint { exclusion_track_distances_m#(1) > 75 }
        }
    }
    analysis coarseInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (10,4,30,80,2,1);
    }
    analysis mediumInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (5,4,30,80,2,1);
    }
    analysis fineInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (2.5,4,30,80,2,1);
    }
    analysis integrationRefinement {
        subject vessel = BlueDogRegressionMissionTool::specimen;
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Fixed-controller numerical sensitivity across three integration steps; virtual model validation.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        action coarse : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> scenario = "BlueDogRegressionMissionGeometry::coarseInputs";
            in attribute expectedModelHash :>> expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> sourceSnapshot = executionSnapshot;
        }
        action medium : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> scenario = "BlueDogRegressionMissionGeometry::mediumInputs";
            in attribute expectedModelHash :>> expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> sourceSnapshot = executionSnapshot;
        }
        action fine : BlueDogRegressionMissionTool::Simulate {
            in attribute scenario :>> scenario = "BlueDogRegressionMissionGeometry::fineInputs";
            in attribute expectedModelHash :>> expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> sourceSnapshot = executionSnapshot;
        }
        objective expected {
            require constraint { coarse.outcome == "qualified_completion" }
            require constraint { coarse.executedModelHash == executionModelHash }
            require constraint { coarse.elapsed_seconds - medium.elapsed_seconds <= 10 }
            require constraint { coarse.distance_m / medium.distance_m < 1.01 }
            require constraint { coarse.elapsed_seconds - fine.elapsed_seconds <= 10 }
            require constraint { coarse.distance_m / fine.distance_m < 1.01 }
            require constraint { medium.outcome == "qualified_completion" }
            require constraint { medium.executedModelHash == executionModelHash }
            require constraint { medium.elapsed_seconds - coarse.elapsed_seconds <= 10 }
            require constraint { medium.distance_m / coarse.distance_m < 1.01 }
            require constraint { medium.elapsed_seconds - fine.elapsed_seconds <= 10 }
            require constraint { medium.distance_m / fine.distance_m < 1.01 }
            require constraint { fine.outcome == "qualified_completion" }
            require constraint { fine.executedModelHash == executionModelHash }
            require constraint { fine.elapsed_seconds - coarse.elapsed_seconds <= 10 }
            require constraint { fine.distance_m / coarse.distance_m < 1.01 }
            require constraint { fine.elapsed_seconds - medium.elapsed_seconds <= 10 }
            require constraint { fine.distance_m / medium.distance_m < 1.01 }
        }
    }
}
