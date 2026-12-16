package BlueDogUpwind {
    private import ScalarValues::*;
    private alias env for BlueDogConfigurationOperatingEnvironment::Inputs;
    private alias bank for BlueDogAnalysisConfigurationEnergy::nonRecovery;
    private alias primary for BlueDogConfigurationSharedInstallation::primary;
    private alias drive for BlueDogConfigurations::assumptions;
    doc /* Incremental experiment on the NR-01 reversible installation.
     * The reference and archived jobs retain their allocations. The panel
     * sensitivity borrows area from IC-02 and support demand from IC-03,
     * without transferring hardware fit, mass, harvest or mission credit. */
    analysis Power {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute capacityWh : Real = bank.capacityWh;
        out attribute chargeW : Real = bank.design.battery_Wh * env.charge_C_rate;
        out attribute charge : Real = env.charge_efficiency;
        out attribute discharge : Real = env.discharge_efficiency;
        out attribute lossW : Real = env.self_discharge_W;
        out attribute railEfficiency : Real = BlueDogConfigurationPerceptionArchitecture::loadStudy.conversionEfficiency;
        out attribute computeW : Real = primary.computeRailW / railEfficiency;
        out attribute computePeakW : Real = primary.computePeakRailW / railEfficiency;
        out attribute perceptionW : Real = BlueDogConfigurationAvoidanceBudget::singleNode.busW - computeW;
        out attribute servicesW : Real = bank.electronicsW - perceptionW - computeW;
        out attribute payloadW : Real = BlueDogMonitoringConfiguration::equipment.payloadW;
        out attribute transmission : Real = drive.motorEfficiency * drive.gearboxEfficiency;
        out attribute noLoadW : Real = drive.wingNoLoadW;
        out attribute driverW : Real = drive.wingControllerW;
        out attribute holdW : Real = drive.wingMotorHoldingW;
        out attribute rudderHold : Real = drive.rudderHoldingWPerNm;
        out attribute hinge : Real = env.hinge_fraction;
        out attribute friction : Real = env.friction_Nm;
        out attribute shaftRadius : Real = BlueDogWingSearch::Inputs.shaftRadiusM;
        out attribute panelArea : Real = BlueDogConfigurationIC02::design.panel_m2;
        out attribute solarSupportW : Real = BlueDogConfigurationIC03::solarSupport.busW;
        out attribute efficiency : Real = env.panel_efficiency * env.harvest_efficiency;
        out attribute irradiance : Real = env.peak_irradiance_W_m2 * BlueDogConfigurationEnergyPolicy::illustrativeSun.resourceFactor;
        out attribute stripLength : Real = 0.5;
        out attribute inboard : Real = 0.08;
        out attribute sunAzimuth : Real = 180;
        out attribute sunElevation : Real = 45;
        out attribute movingRadS : Real = 0.01;
        doc /* Bus W. One companion, cameras and services including MCU.
         * Use peak compute in avoidance as a synthetic workload. Substitute
         * measured modeled motion for the average actuator allowance. Rudder
         * inherits wing motor overhead pending measurement. Jam draw bounded
         * by an assumed rated mechanical load at the trial speed. Keep safety
         * hold withdrawal as a floor when disabled. Two horizontal deck strips
         * centred longitudinally at midships, dimensions in m. Constant direct
         * sun per short reach, degrees clockwise from north and above horizon.
         * Account for attitude, wing and mast shadow before bus conversion. */
    }
    analysis Rates {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute target : Real = 0.9;
        out attribute grid : Real [10] ordered nonunique = (BlueDogWingSearch::Inputs.driveRate,0.4,0.55,0.7,0.85,1,1.15,1.3,1.45,BlueDogSailingLoop::Inputs.sailRate);
        doc /* Provisional screening goal for upwind completion at the shaft
         * under load. Compare identical mirrored current, weather, coefficient
         * and fault draws. Keep all six-cell coverage and avoidance visible.
         * Screen for no reduction in all-cell coverage and no new collisions,
         * near misses or exclusion entries against the earlier fast control.
         * Report retrieval requests, clearance, energy and sensitivity.
         * The lowest passing tested point cannot certify an installed motor. */
    }
    dependency geometry from Rates to BlueDogWingSearch::reversibleCrescent;
    dependency accounting from Rates to Power;
    dependency storage from Power to BlueDogMissionEnergy::CandidateRateW;
    dependency actuator from Power to EnergyActuationCalculations::DrivePower;
    dependency reserve from Power to BlueDogRequirements::lowEnergyRecovery;
    dependency measurements from Power to BlueDogRequirementsEnergy::energyEvidenceReadiness;
}
