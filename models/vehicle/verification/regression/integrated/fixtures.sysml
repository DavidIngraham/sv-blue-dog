package BlueDogRegressionIntegratedFixtures {
    private import ScalarValues::*;
    doc /* Synthetic integrated candidate regression inputs; no physical qualification or hardware selection.*/
    analysis def Candidate {
        doc /* Synthetic regression candidate: 20 Wh independent bank, not the IC-01 equipment budget. Times are seconds except passage horizon hours in time#(2); energy is Wh, demand W, lengths metres. Guidance weights retain the original integration hypotheses.*/
        metadata definitionUse : BlueDogRegression::IntendedUse;
        subject vessel;
        out attribute independentRecovery : Boolean default = true;
        out attribute recoveryBatteryWh : Real default = 20;
        out attribute recoveryStandbyW : Real default = 0.1;
        out attribute planningHorizonSeconds : Real default = 180;
        out attribute minimumSailingSpeedMps : Real default = 0.05;
        out attribute depowerPenaltyM : Real default = 180;
        out attribute captureGateCenters : Boolean default = true;
        out attribute progressGuidance : Boolean default = true;
        out attribute crossTrackWeight : Real default = 0.5;
        out attribute maneuverPenaltyM : Real default = 10;
        out attribute continueAfterAbort : ScalarValues::Boolean default = true;
        out attribute controlPeriodSeconds : ScalarValues::Real default = 1;
        out attribute gateNames : ScalarValues::String [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.gateNames;
        out attribute gateDirections : ScalarValues::Integer [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.gateDirections;
        out attribute gateApproachM : ScalarValues::Real default = BlueDogRegressionMissionExecution::completionInputs.gateApproachM;
        out attribute time : ScalarValues::Real [*] ordered nonunique default = (1,BlueDogRegressionMissionObservations::Inputs.time#(2),BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),15,BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute energy : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.energy;
        out attribute dimensions : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.dimensions;
        out attribute angles : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.angles;
        out attribute speedRatios : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.speedRatios;
        out attribute weather : ScalarValues::Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.weather;
        out attribute routeXY : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.routeXY;
        out attribute waterBoundsM : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.waterBoundsM;
        out attribute geometryGateNames : String [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.geometryGateNames;
        out attribute gateSegmentsXY : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.gateSegmentsXY;
        out attribute eventSeconds : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.eventSeconds;
        out attribute eventKinds : String [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.eventKinds;
        out attribute eventDurationS : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.eventDurationS;
        out attribute eventSafetyConfirmed : Boolean [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.eventSafetyConfirmed;
        out attribute saveEvery : Integer default = BlueDogRegressionMissionExecution::completionInputs.saveEvery;
        out attribute waterExclusionCircles : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.waterExclusionCircles;
        out attribute trafficTrackSizes : Integer [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficTrackSizes;
        out attribute trafficTrackXY : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficTrackXY;
        out attribute trafficNames : String [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficNames;
        out attribute trafficStartS : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficStartS;
        out attribute trafficSpeedMps : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficSpeedMps;
        out attribute trafficLengthM : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficLengthM;
        out attribute trafficBeamM : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficBeamM;
        out attribute trafficClearanceM : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficClearanceM;
        out attribute trafficStationaryS : Real [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficStationaryS;
        out attribute trafficKinds : String [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficKinds;
        out attribute trafficAisEquipped : Boolean [*] ordered nonunique default = BlueDogRegressionMissionExecution::completionInputs.trafficAisEquipped;
        out attribute recoveryConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.recoveryConfiguration;
        out attribute observationConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.observationConfiguration;
        out attribute maneuverConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.maneuverConfiguration;
        out attribute commandLatencySeconds : Real default = 2;
        out attribute navigationConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.navigationConfiguration;
        out attribute retainCurrentHeadingCandidate : Boolean default = BlueDogRegressionMissionExecution::completionInputs.retainCurrentHeadingCandidate;
        out attribute recoveryObservationConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.recoveryObservationConfiguration;
        out attribute storageConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.storageConfiguration;
        out attribute performanceConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.performanceConfiguration;
        out attribute surfaceConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.surfaceConfiguration;
        out attribute wavePerformanceConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.wavePerformanceConfiguration;
        out attribute surfaceObservationConfiguration : String default = BlueDogRegressionMissionExecution::completionInputs.surfaceObservationConfiguration;
    }
    analysis singleApproach {
        subject vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute waterBoundsM : Real [*] ordered nonunique = BlueDogRegressionMissionExecution::completionInputs.waterBoundsM;
        out attribute siteNames : String [*] ordered nonunique = ("test");
        out attribute sitePositionsM : Real [*] ordered nonunique = (80,30);
        out attribute capability : Real [*] ordered nonunique = (2,50,8,1.2,2,0.5,40);
        out attribute accessReferences : String [*] ordered nonunique = ("synthetic");
        out attribute approachReferences : String [*] ordered nonunique = ("synthetic");
    }
    analysis alternativeApproaches {
        subject vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute waterBoundsM : Real [*] ordered nonunique = BlueDogRegressionMissionExecution::completionInputs.waterBoundsM;
        out attribute siteNames : String [*] ordered nonunique = ("short blocked","alternative");
        out attribute sitePositionsM : Real [*] ordered nonunique = (80,0,0,120);
        out attribute capability : Real [*] ordered nonunique = (2,50,8,1.2,2);
        out attribute accessReferences : String [*] ordered nonunique = ("synthetic","synthetic");
        out attribute approachReferences : String [*] ordered nonunique = ("synthetic","synthetic");
    }
    analysis backupEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 100;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 100;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 100;
        out attribute latencySeconds :>> BlueDogRegressionPerceptionTool::Envelope::latencySeconds = 1;
        out attribute clearanceAllowanceM :>> BlueDogRegressionPerceptionTool::Envelope::clearanceAllowanceM = 0;
    }
    analysis handoffEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 100;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 100;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 100;
        out attribute latencySeconds :>> BlueDogRegressionPerceptionTool::Envelope::latencySeconds = 0;
        out attribute clearanceAllowanceM :>> BlueDogRegressionPerceptionTool::Envelope::clearanceAllowanceM = 10;
    }
    analysis invalidAllowanceEnvelope : BlueDogRegressionPerceptionTool::Envelope {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute craftRangeM :>> BlueDogRegressionPerceptionTool::Envelope::craftRangeM = 100;
        out attribute lowRangeM :>> BlueDogRegressionPerceptionTool::Envelope::lowRangeM = 100;
        out attribute weedRangeM :>> BlueDogRegressionPerceptionTool::Envelope::weedRangeM = 100;
        out attribute latencySeconds :>> BlueDogRegressionPerceptionTool::Envelope::latencySeconds = 0;
        out attribute clearanceAllowanceM :>> BlueDogRegressionPerceptionTool::Envelope::clearanceAllowanceM = -1;
    }
    analysis baseline : BlueDogRegressionIntegratedFixtures::Candidate {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
    }
}
