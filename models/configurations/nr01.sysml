package BlueDogConfigurationNR01 {
    private import ScalarValues::*;
    private alias baseline for BlueDogConfigurationIC01::design;
    private alias environment for BlueDogConfigurationOperatingEnvironment::Inputs;
    doc /* NR-01 is a team-kayak recovery candidate under the revised Gorge rules,
     * not a physically qualified entry. Keep primary avoidance,
     * navigation, signals, sailing actuators, passive righting and shared services.
     * No powered or independent backup recovery installation is inherited.
     * Geometry is an IC-01 seed, not the earlier unconverged 1.15 m trial. */
    ref part equipmentFit = BlueDogConfigurationEquipment::noRecoveryFit;
    part safetyHold {
        attribute identifier : String = "NR-PRIMARY-SAFETY-HOLD";
        attribute hours : Real = 2;
        attribute uncertainty : Real = 1.2;
        attribute loadBusW : Real = BlueDogConfigurationAvoidanceBudget::singleNode.busW+
            BlueDogConfigurationServicePower::restrictedVisibility.averagePower/(1 [SI::W])+
            BlueDogConfigurationWindEquipment::challenge.busPowerW+
            BlueDogAnalysisConfigurationEnergy::profile.actuatorBusW;
        attribute batteryWithdrawalW : Real = -BlueDogMissionEnergy::CandidateRateW(
            loadBusW,0,0,true,environment.charge_efficiency,environment.discharge_efficiency,
            0,environment.self_discharge_W);
        attribute reserveWh : Real = EnergyActuationCalculations::DailyEnergy(batteryWithdrawalW,hours)*uncertainty;
        doc /* Explicit planning reserve for continuing primary avoidance/navigation,
         * signaling and sailing control while waiting for team members to retrieve the boat with a kayak.
         * Two hours and 1.2 factor are unaccepted study choices, not a recovery
         * route guarantee. Use the complete primary restricted-visibility nighttime load and losses;
         * do not reuse the removed backup path's 8 W essential-load allocation. */
    }
    attribute recoveryBatteryWh : Real = 0;
    attribute recoveryStandbyW : Real = 0;
    attribute poweredRecoveryReserveWh : Real = 0;
    attribute fixedEquipmentKg : Real = equipmentFit.fixedKg;
    attribute electronicsW : Real = BlueDogConfigurationEquipment::electronicsW;
    attribute mainBatterySeedWh : Real = BlueDogConfigurationInstalledStorage::main.nameplateWh;
    attribute batteryWhKg : Real = BlueDogConfigurationInstalledStorage::main.specificEnergyWhKg;
    part design : MarineDesign::Design {
        attribute configurationId : String = "NR-01";
        attribute missionId : String = "Gorge challenge / team-kayak recovery";
        attribute designSource : String = "models/configurations/nr01.sysml";
        attribute physicallyQualified : Boolean = false;
        attribute :>> length_m = baseline.length_m;
        attribute :>> beam_m = baseline.beam_m;
        attribute :>> bottom_depth_m = baseline.bottom_depth_m;
        attribute :>> deck_height_m = baseline.deck_height_m;
        attribute :>> sail_m2 = baseline.sail_m2;
        attribute :>> sail_AR = baseline.sail_AR;
        attribute :>> camber_scale = baseline.camber_scale;
        attribute :>> wing_thickness_scale = baseline.wing_thickness_scale;
        attribute :>> mast_fraction = baseline.mast_fraction;
        attribute :>> mast_x_fraction = baseline.mast_x_fraction;
        attribute :>> keel_m2 = baseline.keel_m2;
        attribute :>> keel_span_m = baseline.keel_span_m;
        attribute :>> rudder_m2 = baseline.rudder_m2;
        attribute :>> rudder_span_m = baseline.rudder_span_m;
        attribute :>> rudder_arm_fraction = baseline.rudder_arm_fraction;
        attribute :>> ballast_kg = baseline.ballast_kg;
        attribute :>> battery_Wh = mainBatterySeedWh;
        attribute :>> panel_m2 = baseline.panel_m2;
        attribute :>> wing_torque_Nm = baseline.wing_torque_Nm;
        attribute :>> rudder_torque_Nm = baseline.rudder_torque_Nm;
        attribute :>> hull_glass_kg_m2 = baseline.hull_glass_kg_m2;
        attribute :>> wing_glass_kg_m2 = baseline.wing_glass_kg_m2;
        attribute :>> keel_glass_kg_m2 = baseline.keel_glass_kg_m2;
        attribute :>> rudder_glass_kg_m2 = baseline.rudder_glass_kg_m2;
        attribute :>> hull_rib_pitch_m = baseline.hull_rib_pitch_m;
        attribute :>> foil_rib_pitch_m = baseline.foil_rib_pitch_m;
        attribute :>> battery_x_fraction = baseline.battery_x_fraction;
        attribute :>> battery_z_fraction = baseline.battery_z_fraction;
        attribute :>> hull_fullness_exponent = baseline.hull_fullness_exponent;
    }
    ref part recoveryAllocation = BlueDogConfigurationRecovery::nr01;
    dependency teamRetrieval from design to BlueDogTeamRecovery::plan;
    dependency retainedPassiveRighting from design to BlueDogRequirementsEnvironment::selfRighting;
}
