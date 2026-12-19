package BlueDogWaterSpeedTrade {
    private import ScalarValues::*;
    doc /* Host-only observability and service sensitivity. Bonneville Pool is
     * the intended research setting. No measured local histories, approved
     * revisit interval, onboard meter, motor installation or charging dock
     * are implied. Keep alternate motor and sailing modes of the undocked
     * screen. Use W105 motion only for sensor replay. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute seed : Integer = 1261729;
        out attribute captureMs : Integer = 200;
        out attribute delayMs : Integer = 200;
        out attribute staleMs : Integer = 500;
        out attribute offsetM : Real [3] ordered nonunique = (0.10,0,-0.06);
        out attribute horizontalSigmaMps : Real = 0.02;
        out attribute alignmentDeg : Real = 1;
        out attribute misalignmentDeg : Real = 5;
        out attribute biasedGain : Real = 1.08;
        out attribute fouledGain : Real = 0.70;
        out attribute lostPeriodMs : Integer = 30000;
        out attribute lostDurationMs : Integer = 10000;
        out attribute changesMps : Real [2] ordered nonunique = (-0.22,0.14);
        out attribute changePeriodS : Real = 60;
        out attribute minimumProgressMps : Real = BlueDogMonitoringConfiguration::numerical.hybridMinimumProgressMps;
        out attribute leewayMinimumMps : Real = BlueDogCurrentEstimation::Inputs.minimumSpeedMps;
        out attribute decisionIntervalS : Real = 5;
        out attribute sailingMps : Real [3] ordered nonunique = (0.35,0.50,0.65);
        out attribute surveyMps : Real = BlueDogMonitoringConfiguration::numerical.surveySpeedMps;
        out attribute motorCoefficient : Real = BlueDogMonitoringConfiguration::equipment.motorCoefficientW;
        out attribute motorMaximumMps : Real = BlueDogMonitoringConfiguration::equipment.motorMaxSpeedMps;
        out attribute dischargeEfficiency : Real = BlueDogMonitoringConfiguration::equipment.dischargeEfficiency;
        out attribute revisitS : Real = BlueDogMonitoringConfiguration::numerical.revisitSeconds;
        out attribute transectXY : Real [4] ordered nonunique = BlueDogMonitoringConfiguration::Inputs.transectXY;
        out attribute corridorM : Real = BlueDogMonitoringConfiguration::numerical.transectHalfWidthM;
        out attribute serviceDays : Integer [3] ordered nonunique = (1,3,7);
        out attribute cleanDays : Integer [3] ordered nonunique = (1,3,7);
        out attribute calendarDays : Integer = 28;
        out attribute hoursOn : Real [3] ordered nonunique = (2,6,24);
        out attribute voltage : Real = 12;
        out attribute paddleCurrentCeilingA : Real = 0.20;
        out attribute paddleLinearKn : Real = 0.6;
        out attribute paddleStartKn : Real = 0.3;
        out attribute vectorPowerW : Real = 2.5;
        out attribute vectorResolutionKn : Real = 0.01;
        out attribute vectorRatedErrorKn : Real = 0.1;
        out attribute paddlePowerW : Real = voltage*paddleCurrentCeilingA;
        out attribute nominalMotorW : Real = motorCoefficient*surveyMps*surveyMps*surveyMps;
        doc /* Service and cleaning intervals, on time, current perturbations,
         * gain, latency, noise, alignment, placement and sailing speeds are
         * stress assumptions. Both sensor classes use matched capture times.
         * Gen2 DST810 input limit at the assumed supply voltage bounds the
         * paddlewheel comparison. DX900+ ST brochure average is used for the
         * two-axis reference. Average and ceiling are different quantities.
         * See the study for primary sources and missing freshwater evidence. */
    }

    item def WaterVelocity {
        attribute capturedMs : Integer;
        attribute deliveredMs : Integer;
        attribute forwardMps : Real;
        attribute portMps : Real [0..1];
        doc /* Positive forward and port at the assumed sensor, same boot
         * epoch as navigation. Below-range, dropped or stale observations
         * cannot establish zero velocity. No vertical measurement. */
    }
    part experiment {
        ref part installation = BlueDogWingFeedback::trial105;
        ref part alternateDrive = BlueDogMonitoringConfiguration::hybrid;
        ref part stationReference = BlueDogMonitoringConfiguration::moored;
        attribute adapter : String = "projects/sailing/analysis/water_speed_trade.py";
        attribute procedure : String = "projects/sailing/tests/test_water_speed_trade.py";
        attribute interpretation : String = "projects/sailing/analysis/water_speed_trade.md";
        doc /* Use identical replay times and separate truth from observations.
         * Compare unaided inference, one-axis and paired-axis speed logs in
         * a host sensitivity. Decisions have no vessel authority. A fixed
         * reference remains a paired science opportunity, never a privileged
         * flow correction. Trips can combine maintenance and manual charging. */
    }
    verification def WaterSpeedCheck {
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        doc /* Check missing and stale observations, low-speed limits, offset,
         * calibration and fouling. Compare current error, valid time, energy
         * break-even and revisit sensitivity. Independent wet measurements
         * of mounting effects, battery drain, conductivity and cleaning
         * intervals remain necessary before any selection. */
        objective acceptance {
            verify BlueDogSimulationRequirements::interfaceIsolation;
            verify BlueDogSimulationRequirements::sensorAndServiceModels;
            verify BlueDogSimulationRequirements::statisticalClaims;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency waterTrialSettings from experiment to Inputs;
    dependency waterTrialInput from experiment to WaterVelocity;
    dependency waterTrialSensor from WaterVelocity to BlueDogMemsNavigation::NavigationState;
    dependency waterTrialReference from experiment to BlueDogCurrentEstimation::combinedTrial;
    dependency waterTrialResearch from experiment to BlueDogPersistentMonitoring::scheduleObservations;
    dependency waterTrialSupport from experiment to BlueDogPersistentMonitoring::serviceAndRecover;
    dependency waterTrialQuestion from WaterSpeedCheck to experiment;
    dependency waterTrialScoring from WaterSpeedCheck to BlueDogSimulationInterfaces::WorldTruth;
}
