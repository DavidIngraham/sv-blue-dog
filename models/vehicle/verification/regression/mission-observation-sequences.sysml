package BlueDogRegressionMissionSequences {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* External implementation benchmarks executed through native objectives. Synthetic numerical and observation fixtures do not establish current-vessel feasibility or physical evidence.*/
    analysis windLossExpiryInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("wind_sensor_loss");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (25);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
    }
    analysis windLossExpiry : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionSequences::windLossExpiryInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course windLossExpiry: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "qualified_completion" }
            require constraint { (1..SequenceFunctions::size(history_time_s))->ControlFunctions::exists { in i : Integer; history_time_s#(i) <= 25 and history_mode#(i) == "degraded_drift" } }
            require constraint { not cycle_sailing_permitted#(1) }
            require constraint { (1..SequenceFunctions::size(cycle_seconds))->ControlFunctions::exists { in i : Integer; cycle_seconds#(i) == 25 and cycle_sailing_permitted#(i) } }
        }
    }
    analysis unassistedRightingInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0,25);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("capsize","unassisted_righting");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0,0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (true,true);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
    }
    analysis unassistedRighting : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionSequences::unassistedRightingInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course unassistedRighting: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "qualified_completion" }
            require constraint { history_time_s->ControlFunctions::exists { in t : Real; t < 25 } }
            require constraint { (1..SequenceFunctions::size(history_time_s))->ControlFunctions::forAll { in i : Integer; history_time_s#(i) >= 25 or history_mode#(i) == "capsized_drift" } }
            require constraint { (1..SequenceFunctions::size(history_time_s))->ControlFunctions::exists { in i : Integer; history_time_s#(i) == 25 and Near(history_x_m#(i),70,1e-12,1e-6) } }
            require constraint { crossing_seconds->ControlFunctions::forAll { in t : Real; t > 25 } }
            require constraint { not SequenceFunctions::includes(event_kinds,"motor_use") }
            require constraint { not SequenceFunctions::includes(event_kinds,"safety_abort") }
            require constraint { recovery_outcome#(1) == "unassisted_righting_observed" }
            require constraint { not physically_validated }
        }
    }
    analysis unobservedRightingInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("capsize");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (true);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (10,0.1,30,80,2,1);
    }
    analysis unobservedRighting : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionSequences::unobservedRightingInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course unobservedRighting: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "censored" }
            require constraint { SequenceFunctions::size(crossing_seconds) == 0 }
            require constraint { recovery_outcome#(1) == "awaiting_unassisted_righting" }
            require constraint { (1..(SequenceFunctions::size(history_mode)-1))->ControlFunctions::forAll { in i : Integer; history_mode#(i) == "capsized_drift" } }
        }
    }
    analysis safeCapsizeAndNavigationOutageInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0,0,5,25);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("communications_loss","capsize","navigation_loss","unassisted_righting");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (40,0,30,0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false,true,true,true);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
    }
    analysis safeCapsizeAndNavigationOutage : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionSequences::safeCapsizeAndNavigationOutageInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course safeCapsizeAndNavigationOutage: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "qualified_completion" }
            require constraint { SequenceFunctions::includes(cycle_capsized,true) }
            require constraint { (1..SequenceFunctions::size(cycle_seconds))->ControlFunctions::forAll { in i : Integer; not cycle_capsized#(i) or (not cycle_sailing_permitted#(i) and not cycle_gate_scoring_permitted#(i)) } }
            require constraint { SequenceFunctions::includes(cycle_mode,"navigation_degraded") }
            require constraint { not SequenceFunctions::includes(cycle_qualification_lost,true) }
            require constraint { crossing_seconds->ControlFunctions::forAll { in t : Real; t >= 35 } }
        }
    }
    analysis inversionReserveStopsInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0,0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("communications_loss","capsize");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (60,0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false,true);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (10,0.01,30,80,2,1);
        out attribute energy :>> BlueDogRegressionMissionTool::Inputs::energy [*] = (500,60.01,60,5,0.01,0,0.85,0.9);
        out attribute continueAfterAbort :>> BlueDogRegressionMissionTool::Inputs::continueAfterAbort = false;
    }
    analysis inversionReserveStops : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionSequences::inversionReserveStopsInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course inversionReserveStops: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { cause == "course_recovery_reserve_trigger" }
            require constraint { SequenceFunctions::includes(event_kinds,"abort_alert_queued") }
            require constraint { SequenceFunctions::size(crossing_seconds) == 0 }
            require constraint { SequenceFunctions::includes(cycle_reserve_threatened,true) }
        }
    }
    analysis inversionReserveContinuesInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute eventSeconds :>> BlueDogRegressionMissionTool::Inputs::eventSeconds [*] = (0,0);
        out attribute eventKinds :>> BlueDogRegressionMissionTool::Inputs::eventKinds [*] = ("communications_loss","capsize");
        out attribute eventDurationS :>> BlueDogRegressionMissionTool::Inputs::eventDurationS [*] = (60,0);
        out attribute eventSafetyConfirmed :>> BlueDogRegressionMissionTool::Inputs::eventSafetyConfirmed [*] = (false,true);
        out attribute saveEvery :>> BlueDogRegressionMissionTool::Inputs::saveEvery = 1;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (10,0.01,30,80,2,1);
        out attribute energy :>> BlueDogRegressionMissionTool::Inputs::energy [*] = (500,60.01,60,5,0.01,0,0.85,0.9);
        out attribute continueAfterAbort :>> BlueDogRegressionMissionTool::Inputs::continueAfterAbort = true;
    }
    analysis inversionReserveContinues : BlueDogRegressionMissionTool::Run {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        in attribute scenarioIdentity :>> scenarioIdentity = "BlueDogRegressionMissionSequences::inversionReserveContinuesInputs";
        metadata regression : BlueDogRegression::Case {
            suite = "tooling";
            purpose = "Synthetic short-course inversionReserveContinues: model-owned scenario and objectives; external continuous integration.";
            requiresExecutionContext = true;
        }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        objective expected {
            require constraint { outcome == "disqualified" }
            require constraint { cause == "course_recovery_reserve_trigger" }
            require constraint { SequenceFunctions::includes(event_kinds,"abort_alert_queued") }
            require constraint { SequenceFunctions::size(crossing_seconds) == 0 }
            require constraint { SequenceFunctions::includes(cycle_reserve_threatened,true) }
        }
    }
}
