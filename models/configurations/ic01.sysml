package BlueDogConfigurationIC01 {
    ref part recoveryAllocation = BlueDogConfigurationRecovery::ic01;
    private import BlueDogConfigurations::*;
    private import ScalarValues::*;
    doc /* IC-01 is the provisional finite-Gorge integration configuration.
     * The complete design is explicitly owned here. Hull, rig and appendage
     * dimensions retain the 15 October geometry; the main pack is revised to
     * the selected 4S32P pack for the 29 November installation estimate. IC-01 has
     * no PV hardware, mass or deck-area demand. IC-03 is the solar comparison.
     * The prior 0.05 m2 PV-equipped replay retains its original source snapshot. Decimal
     * values are numerical design inputs, not measured manufacturing precision.
     * The wing model is a sizing representation, not a rig selection. Soft sail,
     * tail-controlled wing and directly rotated fixed-camber wing remain contenders.
     * Physical qualification and accepted installed equipment remain open. */
    part design : MarineDesign::Design {
        attribute configurationId : String = "IC-01";
        attribute missionId : String = "Trans-Gorge";
        attribute designSource : String = "models/configurations/ic01.sysml";
        attribute configurationRevision : String = "2026-11-29-selected-installation-no-solar";
        attribute geometryOrigin : String = "evidence/runs/2026-10-15-integrated-candidate/integrated-sizing.json";
        attribute sourceRevision : String = "86049ae5ee0429fd2c7b350228d3a544428a4aaf";
        attribute physicallyQualified : Boolean = false;
        attribute :>> length_m = 1.1999999999991275;
        attribute :>> beam_m = 0.42;
        attribute :>> bottom_depth_m = 0.1;
        attribute :>> deck_height_m = 0.07;
        attribute :>> sail_m2 = 0.4;
        attribute :>> sail_AR = 2.341980758978876;
        attribute :>> camber_scale = 1.5;
        attribute :>> wing_thickness_scale = 2.0;
        attribute :>> mast_fraction = 0.5238422485213118;
        attribute :>> mast_x_fraction = -0.1481170636448525;
        attribute :>> keel_m2 = 0.02;
        attribute :>> keel_span_m = 0.19999999999977908;
        attribute :>> rudder_m2 = 0.017679746777796716;
        attribute :>> rudder_span_m = 0.188041210379152;
        attribute :>> rudder_arm_fraction = 0.420003780182039;
        attribute :>> ballast_kg = 0.5;
        attribute :>> battery_Wh = BlueDogConfigurationInstalledStorage::main.nameplateWh;
        attribute :>> panel_m2 = 0;
        attribute :>> wing_torque_Nm = 1.5;
        attribute :>> rudder_torque_Nm = 0.34378095116731916;
        attribute :>> hull_glass_kg_m2 = 0.452496128293465;
        attribute :>> wing_glass_kg_m2 = 0.4;
        attribute :>> keel_glass_kg_m2 = 2.5;
        attribute :>> rudder_glass_kg_m2 = 3;
        attribute :>> hull_rib_pitch_m = 0.022436816975681086;
        attribute :>> foil_rib_pitch_m = 0.2299999999996331;
        attribute :>> battery_x_fraction = -2.528793840994581e-11;
        attribute :>> battery_z_fraction = 0.05;
        attribute :>> hull_fullness_exponent = 2.0;
    }
    part integration {
        attribute identifier : String = design.configurationId;
        attribute budgetRevision : String = "2026-11-29-selected-equipment";
        attribute additionalBusW : Real = BlueDogConfigurationAvoidanceBudget::singleNode.busW;
        attribute additionalEquipmentKg : Real = BlueDogConfigurationEquipment::primary.sizingMassKg;
        attribute independentRecoveryAssumed : Boolean = true;
        attribute recoveryBatteryWh : Real = BlueDogConfigurationInstalledStorage::recovery.nameplateWh;
        attribute recoveryStandbyW : Real = BlueDogConfigurationRecoveryInstallation::standbyWithdrawalW;
        attribute recoveryMotorW : Real = BlueDogConfigurationRecoveryInstallation::motorWithdrawalW;
        attribute recoveryEssentialW : Real = BlueDogConfigurationRecoveryInstallation::essentialWithdrawalW;
        attribute recoverySpeedMps : Real = 1.5;
        attribute invertedSpeedMps : Real = 0.5;
        attribute invertedMotorW : Real = recoveryMotorW;
        attribute recoveryUncertainty : Real = 1.2;
        attribute arrivalAllowanceWh : Real = 2;
        attribute batteryWhKg : Real = BlueDogConfigurationInstalledStorage::main.specificEnergyWhKg;
        attribute electronicsW : Real = BlueDogConfigurationEquipment::electronicsW {
            doc /* Shared primary perception/avoidance computer is counted in
             * additionalBusW. Retained services own the base sailing-load allowance;
             * no separate primary-computer load or replacement credit is added.
             * Selected engineering estimates drive this budget; workload and physical qualification remain open. */
        }
        attribute fixedEquipmentKg : Real = BlueDogConfigurationEquipment::fixedEquipmentKg;
        attribute recoveryDepartureWh : Real = recoveryBatteryWh*0.8*0.9;
        ref part sensingScenario = BlueDogConfigurationSensingScenarios::historicalEnvelope;
        attribute sensorRangeM : Real = sensingScenario.trafficRangeM {
            doc /* Historical 15 October IC-01 sensing hypothesis retained for archived replay. The 750 m value is not a current class-specific allocation; BlueDogAnalysisClassDetection allocations remain unaccepted.*/
        }
        attribute weedRangeM : Real = sensingScenario.weedRangeM;
        attribute sensorLatencyS : Real = sensingScenario.latencyS;
        attribute assessmentS : Real = 1;
        attribute commandS : Real = 2;
        attribute maneuverS : Real = 15;
        attribute planningHorizonS : Real = 180;
        attribute minimumSailingSpeedMps : Real = 0.05;
        attribute depowerPenaltyM : Real = 180;
        attribute crossTrackWeight : Real = 0.5;
        attribute maneuverPenaltyM : Real = 10;
    }
}
