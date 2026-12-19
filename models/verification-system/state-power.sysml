package BlueDogStatePower {
    private import ScalarValues::*;
    private alias wired for BlueDogConfigurationWindEquipment::challenge;
    doc /* Conditional accounting for the state estimation, planning and
     * control path on the NR-01-W105 experiment. Leave the installed and
     * recovery allocations unchanged. No qualification of parts, clock,
     * supply, processing deadlines or dormant safety functions. */

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute clockMHz : Real = 4;
        out attribute runMA : Real = 0.49;
        out attribute sleepMA : Real = 0.25;
        out attribute vddV : Real = 3;
        out attribute cyclesBase : Integer = 8000;
        out attribute cyclesImu : Integer = 35000;
        out attribute cyclesReplay : Integer = 35000;
        out attribute cyclesMag : Integer = 24000;
        out attribute cyclesGnss : Integer = 32000;
        out attribute cyclesPlan : Integer = 7000;
        out attribute cyclesControl : Integer = 8000;
        out attribute cyclesQuiet : Integer = 1000;
        out attribute cyclesPacket : Integer = 1000;
        out attribute gnssAcqS : Real = 27;
        out attribute gnssAcqMA : Real = 13.8;
        out attribute gnssTrackMA : Real = 11.8;
        out attribute gnssV : Real = 3;
        out attribute accelMA : Real = 0.15;
        out attribute gyroMA : Real = 5;
        out attribute magMA : Real = 0.072;
        out attribute windW : Real = wired.sensorSupplyW*5;
        out attribute busW : Real = wired.interfaceAllowanceW;
        out attribute railEfficiency : Real = BlueDogUpwind::Power.railEfficiency;
        out attribute regulatorIdleW : Real = 0.01;
        out attribute gnssBoardW : Real = 0.12;
        out attribute residualSupportW : Real = 0.38;
        out attribute residualAttitudeW : Real = 0.29;
        doc /* MCU LDO active/sleep reference at 4 MHz from ST DS13737
         * Tables 37 and 44. MAX-M10S at 3 V including V_IO from UBX-20035208
         * Table 15. Use the acquisition draw for a provisional startup
         * interval independently of fix status. BMI088 full operation
         * 5.15 mA and IST8310 8 samples/s current as a proxy for 5 Hz.
         * Rail draws use vddV unless separately specified. Scale the 1 Hz
         * wind draw to 5 Hz as an assumption. busW is the UART rail load.
         * gnssBoardW covers antenna and carrier. residualAttitudeW is
         * additional interface rail power. residualSupportW is the separate
         * watchdog and distribution bus load. regulatorIdleW is bus power.
         * Controller work estimates count events, with uncertainty in
         * instruction cost, memory stalls, interrupts and peripherals. */
    }

    analysis Sensitivity {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute firstSeed : Integer = 2199023410107;
        out attribute ordinaryDraws : Integer = 12;
        out attribute faultDraws : Integer = 3;
        out attribute fastMHz : Real = 12;
        out attribute fastRunMA : Real = 1.05;
        out attribute fastSleepMA : Real = 0.43;
        out attribute warmRunMA : Real = 0.82;
        out attribute warmSleepMA : Real = 0.58;
        out attribute highCycleRatio : Real = 1.5;
        out attribute lowCycleRatio : Real = 0.75;
        out attribute lowIdleW : Real = 0.001;
        out attribute highIdleW : Real = 0.04;
        out attribute lowUartW : Real = 0.004;
        out attribute highUartW : Real = 0.1;
        out attribute lowBoardW : Real = 0.018;
        out attribute highBoardW : Real = 0.2;
        out attribute lowSupportW : Real = 0.08;
        out attribute highSupportW : Real = 0.55;
        out attribute lowAttitudeW : Real = 0.015;
        out attribute highAttitudeW : Real = 0.35;
        out attribute lowLoadEfficiency : Real = 0.78;
        out attribute highLoadEfficiency : Real = 0.93;
        out attribute highWindW : Real = 0.012;
        out attribute highAcqS : Real = 90;
        out attribute efficientWingGear : Real = 0.62;
        out attribute efficientRudderGear : Real = 0.78;
        out attribute lossyWingGear : Real = 0.3;
        out attribute lossyRudderGear : Real = 0.5;
        out attribute efficientFreeRatio : Real = 0.5;
        out attribute lossyFreeRatio : Real = 1.5;
        out attribute efficientCopperRatio : Real = 0.75;
        out attribute lossyCopperRatio : Real = 1.4;
        out attribute efficientDriveConversion : Real = 0.95;
        out attribute lossyDriveConversion : Real = 0.8;
        doc /* Independent provisional equipment and operating envelopes.
         * Test the 12 MHz LDO point separately from the 4 MHz bench
         * configuration. Warm bound uses 55 C typical currents. The low
         * loss driver and rail hypotheses require new hardware evidence.
         * No implied change in gear ratio, location or available torque.
         * Use the same saved routes for every profile and include failures. */
    }

    analysis Gearmotor {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute product : String = "Pololu 2829, 150:1 37D, 12 V";
        out attribute ratedV : Real = 12;
        out attribute freeRpm : Real = 67;
        out attribute freeA : Real = 0.2;
        out attribute extrapolatedStallA : Real = 5.5;
        out attribute loadedRpm : Real = 58;
        out attribute loadedKgCm : Real = 6.5;
        out attribute loadedA : Real = 0.72;
        out attribute finalEfficiency : Real = 0.85;
        out attribute wingLocked : Boolean = false;
        out attribute desiredRate : Real = BlueDogWingFeedback::Candidate.rate;
        out attribute ratio : Real = loadedRpm*(2*3.141592653589793/60)/desiredRate;
        out attribute windingOhm : Real = ratedV/extrapolatedStallA;
        out attribute torqueNm : Real = loadedKgCm*0.0980665*ratio*finalEfficiency;
        out attribute shaftNmPerA : Real = torqueNm/(loadedA-freeA);
        out attribute shaftEmfVPerRadS : Real = (ratedV-windingOhm*freeA)*ratio/(freeRpm*2*3.141592653589793/60);
        out attribute effectiveGear : Real = shaftNmPerA/shaftEmfVPerRadS;
        out attribute dataW : Real = ratedV*loadedA;
        out attribute fitW : Real = shaftEmfVPerRadS*desiredRate*loadedA+windingOhm*loadedA*loadedA;
        doc /* Catalog points from https://www.pololu.com/product/2829/specs .
         * Treat 6.5 kgf cm as torque at peak efficiency. Hypothetical
         * final reduction and efficiency, no mechanical holding credit.
         * The motor-only electrical fit does not select a gearbox, prove
         * starting or continuous duty, or establish thermal or water ingress
         * performance. Compare under identical motion only where electrical
         * support holds. No change to torque or current limits. */
    }

    part experiment {
        ref part installation = BlueDogWingFeedback::trial105;
        ref part control : BlueDogFirmwareArchitecture::VesselControlRust;
        ref part sourceEquipment = BlueDogConfigurationSharedInstallation::housekeeping;
        ref part positioning = BlueDogConfigurationSharedInstallation::navigation;
        ref part attitude = BlueDogConfigurationSharedInstallation::primary;
        ref part wind = BlueDogConfigurationWindEquipment::challenge;
        attribute implementation : String = "projects/sailing/analysis/state_power.py";
        attribute procedure : String = "projects/sailing/tests/test_state_power.py";
        attribute interpretation : String = "projects/sailing/analysis/state_power.md";
    }

    verification def EnergyCheck {
        subject simulator : BlueDogSimulationArchitecture::Simulator;
        metadata plannedTest : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Pair ordinary routes with adverse coefficients, rough water
         * and fault probes. Reconcile integrated rail, drive, shared board,
         * payload and storage consumption. Include failed voyages in Wh per
         * complete strip and eligible observation, preserve gaps and paired
         * losses. No direct inference of river endurance or sampling quality. */
        objective acceptance {
            verify BlueDogSimulationRequirements::firmwareComparison;
            verify BlueDogSimulationRequirements::statisticalClaims;
            verify BlueDogRequirementsEnergy::energyEvidenceReadiness;
            verify BlueDogActuatorEnergy::energyComparison;
        }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    dependency measuredPath from experiment to Inputs;
    dependency perturbations from experiment to Sensitivity;
    dependency fittedMotor from experiment to Gearmotor;
    dependency driveLoads from experiment to BlueDogDriveEnergy::Inputs;
    dependency planningControls from experiment to BlueDogLowPowerControl::Inputs;
    dependency priorBudget from experiment to BlueDogUpwind::Power;
    dependency receiver from experiment to BlueDogMemsNavigation::Inputs;
    dependency stateControl from experiment to BlueDogEstimatorEffects::Inputs;
    dependency pairedAssessment from EnergyCheck to experiment;
}
