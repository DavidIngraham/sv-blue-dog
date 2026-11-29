package BlueDogRegressionMissionTool {
    private import ScalarValues::*;
    part specimen {
        doc /* Synthetic mission specimen; no physical validation is asserted.*/
    }
    action def Simulate {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogMissionSimulator"; uri = "bluedog://mission/short-course"; }
        in attribute scenario : String {
            metadata AnalysisTooling::ToolVariable { name = "scenario"; }
        }
        in attribute expectedModelHash : String {
            metadata AnalysisTooling::ToolVariable { name = "expectedModelHash"; }
        }
        in attribute sourceSnapshot : String {
            metadata AnalysisTooling::ToolVariable { name = "snapshot"; }
        }
        in attribute overrideStoredEnergy : Boolean default = false {
            metadata AnalysisTooling::ToolVariable { name = "overrideStoredEnergy"; }
        }
        in attribute storedEnergyWh : Real default = 0 {
            metadata AnalysisTooling::ToolVariable { name = "storedEnergyWh"; }
        }
        out attribute executedModelHash : String {
            metadata AnalysisTooling::ToolVariable { name = "executedModelHash"; }
        }
        out attribute outcome : String {
            metadata AnalysisTooling::ToolVariable { name = "outcome"; }
        }
        out attribute cause : String {
            metadata AnalysisTooling::ToolVariable { name = "cause"; }
        }
        out attribute elapsed_seconds : Real {
            metadata AnalysisTooling::ToolVariable { name = "elapsed_seconds"; }
        }
        out attribute minimum_energy_wh : Real {
            metadata AnalysisTooling::ToolVariable { name = "minimum_energy_wh"; }
        }
        out attribute distance_m : Real {
            metadata AnalysisTooling::ToolVariable { name = "distance_m"; }
        }
        out attribute physically_validated : Boolean {
            metadata AnalysisTooling::ToolVariable { name = "physically_validated"; }
        }
        out attribute outside_performance_coverage_seconds : Real {
            metadata AnalysisTooling::ToolVariable { name = "outside_performance_coverage_seconds"; }
        }
        out attribute history_time_s : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "history_time_s"; }
        }
        out attribute history_x_m : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "history_x_m"; }
        }
        out attribute history_y_m : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "history_y_m"; }
        }
        out attribute history_energy_wh : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "history_energy_wh"; }
        }
        out attribute crossing_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "crossing_seconds"; }
        }
        out attribute cycle_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_seconds"; }
        }
        out attribute history_mode : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "history_mode"; }
        }
        out attribute crossing_names : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "crossing_names"; }
        }
        out attribute event_kinds : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "event_kinds"; }
        }
        out attribute history_communications_available : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "history_communications_available"; }
        }
        out attribute cycle_abort_latched : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_abort_latched"; }
        }
        out attribute cycle_sailing_permitted : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_sailing_permitted"; }
        }
        out attribute cycle_qualification_lost : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_qualification_lost"; }
        }
        out attribute crossing_directions : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "crossing_directions"; }
        }
        out attribute recovery_outcome : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "recovery_outcome"; }
        }
        out attribute cycle_capsized : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_capsized"; }
        }
        out attribute cycle_reserve_threatened : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_reserve_threatened"; }
        }
        out attribute cycle_gate_scoring_permitted : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_gate_scoring_permitted"; }
        }
        out attribute cycle_mode : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "cycle_mode"; }
        }
        out attribute exclusion_track_distances_m : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "exclusion_track_distances_m"; }
        }
        out attribute recovery_position_m : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "recovery_position_m"; }
        }
        out attribute observation_sample_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "observation_sample_seconds"; }
        }
        out attribute consequence_termination : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "consequence_termination"; }
        }
        out attribute maneuver_model : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maneuver_model"; }
        }
        out attribute maneuver_physical_validation : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maneuver_physical_validation"; }
        }
        out attribute maneuver_delta_deg : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maneuver_delta_deg"; }
        }
        out attribute maneuver_interval_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maneuver_interval_seconds"; }
        }
        out attribute maneuver_speed_mps : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maneuver_speed_mps"; }
        }
        out attribute maneuver_turn_rate_deg_s : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maneuver_turn_rate_deg_s"; }
        }
        out attribute maneuver_target_speed_mps : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "maneuver_target_speed_mps"; }
        }
        out attribute command_record_indices : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_record_indices"; }
        }
        out attribute command_status : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_status"; }
        }
        out attribute command_interrupted_indices : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_interrupted_indices"; }
        }
        out attribute command_interrupted_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_interrupted_seconds"; }
        }
        out attribute command_interrupted_reasons : String [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_interrupted_reasons"; }
        }
        out attribute command_completed_indices : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_completed_indices"; }
        }
        out attribute command_completed_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_completed_seconds"; }
        }
        out attribute energy_mainStoredWh : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "energy_mainStoredWh"; }
        }
        out attribute energy_recoveryStoredWh : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "energy_recoveryStoredWh"; }
        }
        out attribute energy_recoveryInitialWh : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "energy_recoveryInitialWh"; }
        }
        out attribute energy_recoveryStandbyW : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "energy_recoveryStandbyW"; }
        }
        out attribute navigation_filtered_candidates : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "navigation_filtered_candidates"; }
        }
        out attribute command_scheduled_indices : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_scheduled_indices"; }
        }
        out attribute command_scheduled_turn : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_scheduled_turn"; }
        }
        out attribute command_scheduled_applied_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_scheduled_applied_seconds"; }
        }
        out attribute command_scheduled_complete_seconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_scheduled_complete_seconds"; }
        }
        out attribute command_incomplete_schedule_indices : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_incomplete_schedule_indices"; }
        }
        out attribute command_incomplete_schedule_turn : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "command_incomplete_schedule_turn"; }
        }
        out attribute surface_maximumSignificantHeightM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "surface_maximumSignificantHeightM"; }
        }
        out attribute surface_maximumAddedResistanceN : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "surface_maximumAddedResistanceN"; }
        }
        out attribute surface_minimumSpeedRetention : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "surface_minimumSpeedRetention"; }
        }
        out attribute surface_sampleSeconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "surface_sampleSeconds"; }
        }
        out attribute surface_sampleSpeedRetention : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "surface_sampleSpeedRetention"; }
        }
        out attribute surface_clearanceSampleIndices : Integer [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "surface_clearanceSampleIndices"; }
        }
        out attribute surface_sampleWingClearanceM : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "surface_sampleWingClearanceM"; }
        }
    }
    analysis def Run {
        doc /* Execute the declared scenario against the same prepared source snapshot. Model hashes are transport identity, not engineering inputs; stale or unsaved source snapshots must fail before integration.*/
        subject vessel;
        in attribute executionModelHash : String;
        in attribute executionSnapshot : String;
        in attribute scenarioIdentity : String;
        action actual : Simulate {
            in attribute scenario :>> scenario = scenarioIdentity;
            in attribute expectedModelHash :>> expectedModelHash = executionModelHash;
            in attribute sourceSnapshot :>> sourceSnapshot = executionSnapshot;
        }
        out attribute executedModelHash : String = actual.executedModelHash;
        out attribute outcome : String = actual.outcome;
        out attribute cause : String = actual.cause;
        out attribute elapsed_seconds : Real = actual.elapsed_seconds;
        out attribute minimum_energy_wh : Real = actual.minimum_energy_wh;
        out attribute distance_m : Real = actual.distance_m;
        out attribute physically_validated : Boolean = actual.physically_validated;
        out attribute outside_performance_coverage_seconds : Real = actual.outside_performance_coverage_seconds;
        out attribute history_time_s : Real [*] ordered nonunique = actual.history_time_s;
        out attribute history_x_m : Real [*] ordered nonunique = actual.history_x_m;
        out attribute history_y_m : Real [*] ordered nonunique = actual.history_y_m;
        out attribute history_energy_wh : Real [*] ordered nonunique = actual.history_energy_wh;
        out attribute crossing_seconds : Real [*] ordered nonunique = actual.crossing_seconds;
        out attribute cycle_seconds : Real [*] ordered nonunique = actual.cycle_seconds;
        out attribute history_mode : String [*] ordered nonunique = actual.history_mode;
        out attribute crossing_names : String [*] ordered nonunique = actual.crossing_names;
        out attribute event_kinds : String [*] ordered nonunique = actual.event_kinds;
        out attribute history_communications_available : Boolean [*] ordered nonunique = actual.history_communications_available;
        out attribute cycle_abort_latched : Boolean [*] ordered nonunique = actual.cycle_abort_latched;
        out attribute cycle_sailing_permitted : Boolean [*] ordered nonunique = actual.cycle_sailing_permitted;
        out attribute cycle_qualification_lost : Boolean [*] ordered nonunique = actual.cycle_qualification_lost;
        out attribute crossing_directions : Integer [*] ordered nonunique = actual.crossing_directions;
        objective sameSources {
            require constraint { actual.executedModelHash == executionModelHash }
        }
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute recovery_outcome : String [*] ordered nonunique = actual.recovery_outcome;
        out attribute cycle_capsized : Boolean [*] ordered nonunique = actual.cycle_capsized;
        out attribute cycle_reserve_threatened : Boolean [*] ordered nonunique = actual.cycle_reserve_threatened;
        out attribute cycle_gate_scoring_permitted : Boolean [*] ordered nonunique = actual.cycle_gate_scoring_permitted;
        out attribute cycle_mode : String [*] ordered nonunique = actual.cycle_mode;
        out attribute exclusion_track_distances_m : Real [*] ordered nonunique = actual.exclusion_track_distances_m;
        out attribute recovery_position_m : Real [*] ordered nonunique = actual.recovery_position_m;
        out attribute observation_sample_seconds : Real [*] ordered nonunique = actual.observation_sample_seconds;
        out attribute consequence_termination : String [*] ordered nonunique = actual.consequence_termination;
        out attribute maneuver_model : String [*] ordered nonunique = actual.maneuver_model;
        out attribute maneuver_physical_validation : Boolean [*] ordered nonunique = actual.maneuver_physical_validation;
        out attribute maneuver_delta_deg : Real [*] ordered nonunique = actual.maneuver_delta_deg;
        out attribute maneuver_interval_seconds : Real [*] ordered nonunique = actual.maneuver_interval_seconds;
        out attribute maneuver_speed_mps : Real [*] ordered nonunique = actual.maneuver_speed_mps;
        out attribute maneuver_turn_rate_deg_s : Real [*] ordered nonunique = actual.maneuver_turn_rate_deg_s;
        out attribute maneuver_target_speed_mps : Real [*] ordered nonunique = actual.maneuver_target_speed_mps;
        out attribute command_record_indices : Integer [*] ordered nonunique = actual.command_record_indices;
        out attribute command_status : String [*] ordered nonunique = actual.command_status;
        out attribute command_interrupted_indices : Integer [*] ordered nonunique = actual.command_interrupted_indices;
        out attribute command_interrupted_seconds : Real [*] ordered nonunique = actual.command_interrupted_seconds;
        out attribute command_interrupted_reasons : String [*] ordered nonunique = actual.command_interrupted_reasons;
        out attribute command_completed_indices : Integer [*] ordered nonunique = actual.command_completed_indices;
        out attribute command_completed_seconds : Real [*] ordered nonunique = actual.command_completed_seconds;
        out attribute energy_mainStoredWh : Real [*] ordered nonunique = actual.energy_mainStoredWh;
        out attribute energy_recoveryStoredWh : Real [*] ordered nonunique = actual.energy_recoveryStoredWh;
        out attribute energy_recoveryInitialWh : Real [*] ordered nonunique = actual.energy_recoveryInitialWh;
        out attribute energy_recoveryStandbyW : Real [*] ordered nonunique = actual.energy_recoveryStandbyW;
        out attribute navigation_filtered_candidates : Integer [*] ordered nonunique = actual.navigation_filtered_candidates;
        out attribute command_scheduled_indices : Integer [*] ordered nonunique = actual.command_scheduled_indices;
        out attribute command_scheduled_turn : Boolean [*] ordered nonunique = actual.command_scheduled_turn;
        out attribute command_scheduled_applied_seconds : Real [*] ordered nonunique = actual.command_scheduled_applied_seconds;
        out attribute command_scheduled_complete_seconds : Real [*] ordered nonunique = actual.command_scheduled_complete_seconds;
        out attribute command_incomplete_schedule_indices : Integer [*] ordered nonunique = actual.command_incomplete_schedule_indices;
        out attribute command_incomplete_schedule_turn : Boolean [*] ordered nonunique = actual.command_incomplete_schedule_turn;
        out attribute surface_maximumSignificantHeightM : Real [*] ordered nonunique = actual.surface_maximumSignificantHeightM;
        out attribute surface_maximumAddedResistanceN : Real [*] ordered nonunique = actual.surface_maximumAddedResistanceN;
        out attribute surface_minimumSpeedRetention : Real [*] ordered nonunique = actual.surface_minimumSpeedRetention;
        out attribute surface_sampleSeconds : Real [*] ordered nonunique = actual.surface_sampleSeconds;
        out attribute surface_sampleSpeedRetention : Real [*] ordered nonunique = actual.surface_sampleSpeedRetention;
        out attribute surface_clearanceSampleIndices : Integer [*] ordered nonunique = actual.surface_clearanceSampleIndices;
        out attribute surface_sampleWingClearanceM : Real [*] ordered nonunique = actual.surface_sampleWingClearanceM;
    }
    analysis def Inputs {
        doc /* Synthetic short-course fixture: geometry in metres, time in seconds and energy in watt-hours. Base arrays use the documented mission simulator order. Empty event arrays declare no disturbances.*/
        subject vessel;
        out attribute continueAfterAbort : ScalarValues::Boolean default = BlueDogRegressionMissionObservations::Inputs.continueAfterAbort;
        out attribute controlPeriodSeconds : ScalarValues::Real default = BlueDogRegressionMissionObservations::Inputs.controlPeriodSeconds;
        out attribute gateNames : ScalarValues::String [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.gateNames;
        out attribute gateDirections : ScalarValues::Integer [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.gateDirections;
        out attribute gateApproachM : ScalarValues::Real default = BlueDogRegressionMissionObservations::Inputs.gateApproachM;
        out attribute time : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.time;
        out attribute energy : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.energy;
        out attribute dimensions : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.dimensions;
        out attribute angles : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.angles;
        out attribute speedRatios : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.speedRatios;
        out attribute weather : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionObservations::Inputs.weather;
        out attribute routeXY : Real [*] ordered nonunique default = (0,0,-1000,0);
        out attribute waterBoundsM : Real [*] ordered nonunique default = (-1500,-500,500,500);
        out attribute geometryGateNames : String [*] ordered nonunique default = ("eastGate","westGate");
        out attribute gateSegmentsXY : Real [*] ordered nonunique default = (0,100,0,-100,-1000,100,-1000,-100);
        out attribute eventSeconds : Real [*] ordered nonunique default = ();
        out attribute eventKinds : String [*] ordered nonunique default = ();
        out attribute eventDurationS : Real [*] ordered nonunique default = ();
        out attribute eventSafetyConfirmed : Boolean [*] ordered nonunique default = ();
        out attribute saveEvery : Integer default = 10;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute waterExclusionCircles : Real [*] ordered nonunique default = ();
        out attribute trafficTrackSizes : Integer [*] ordered nonunique default = ();
        out attribute trafficTrackXY : Real [*] ordered nonunique default = ();
        out attribute trafficNames : String [*] ordered nonunique default = ();
        out attribute trafficStartS : Real [*] ordered nonunique default = ();
        out attribute trafficSpeedMps : Real [*] ordered nonunique default = ();
        out attribute trafficLengthM : Real [*] ordered nonunique default = ();
        out attribute trafficBeamM : Real [*] ordered nonunique default = ();
        out attribute trafficClearanceM : Real [*] ordered nonunique default = ();
        out attribute trafficStationaryS : Real [*] ordered nonunique default = ();
        out attribute trafficKinds : String [*] ordered nonunique default = ();
        out attribute trafficAisEquipped : Boolean [*] ordered nonunique default = ();
        out attribute recoveryConfiguration : String default = "";
        out attribute observationConfiguration : String default = "";
        out attribute maneuverConfiguration : String default = "";
        out attribute commandLatencySeconds : Real default = 0;
        out attribute navigationConfiguration : String default = "";
        out attribute retainCurrentHeadingCandidate : Boolean default = false;
        out attribute recoveryObservationConfiguration : String default = "";
        out attribute storageConfiguration : String default = "";
        out attribute performanceConfiguration : String default = "";
        out attribute surfaceConfiguration : String default = "";
        out attribute wavePerformanceConfiguration : String default = "";
        out attribute surfaceObservationConfiguration : String default = "";
    }
    comment timingObservationContract about BlueDogRegressionMissionTool::Simulate, BlueDogRegressionMissionTool::Run /* Maneuver arrays contain executed component steps. Command status and actual interruption/completion columns carry one-based command record indices; absent actual events have no row. A legacy scheduled completion is not an achieved completion. Angles are degrees, speed metres/second and time seconds. These observations do not establish physical maneuver capability.*/
    comment navigationObservationContract about BlueDogRegressionMissionTool::Simulate /* Energy summary columns preserve Wh/W and optional absence as empty sequences; measured zero is a one-element sequence. Navigation filter observations are absent when no navigation adapter is configured. Enabling navigation requires a delivered-observation provider.*/
    comment backupAndScheduledTransport /* Recovery observations use a separate fresh provider, identified by recoveryObservationConfiguration; an empty identity declares no backup observations. Scheduled command columns share one-based source indices and contain planned applied/completion times for records with a turn flag. They do not report achieved completion; actual event columns remain separate.*/
    comment partialTimingTransport /* Scheduled columns contain only records with both fixed applied/completion timestamps. Cancelled and dynamic commands lacking those timestamps remain visible in incomplete-schedule index/turn columns. Missing planned completion is never replaced by an achieved completion or a zero.*/
    comment surfaceTransport /* Surface summaries remain absent when no provider ran. Clearance indices are one-based into sampleSeconds/sampleSpeedRetention; missing clearance is not zero. surfaceObservationConfiguration explicitly prescribes provider observations, not hydrodynamic physics. Native cases own acceptance.*/
}
