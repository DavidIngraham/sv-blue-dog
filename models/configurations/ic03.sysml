package BlueDogConfigurationIC03 {
    ref part recoveryAllocation = BlueDogConfigurationRecovery::ic03;
    private import ScalarValues::*;
    doc /* Solar-equipped comparison to IC-01, retaining its selected main bank.
     * No battery reduction or passage qualification is claimed. The 0.2 m2 panel
     * nearly fills the existing deck allowance. Its support hardware has explicit
     * provisional mass and power allocations, not zero-cost installation. */
    private alias baseline for BlueDogConfigurationIC01::design;
    part design : MarineDesign::Design {
        attribute configurationId : String = "IC-03";
        attribute missionId : String = baseline.missionId;
        attribute designSource : String = "models/configurations/ic03.sysml";
        attribute configurationRevision : String = "2026-11-29-solar-comparison";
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
        attribute :>> battery_Wh = baseline.battery_Wh;
        attribute :>> panel_m2 = 0.2;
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
    part solarSupport {
        attribute massKg : Real = 0.2;
        attribute busW : Real = 0.2;
        attribute measured : Boolean = false;
        doc /* New study allocations for charge control, wiring, fusing, mounting
         * and sealing, additional to the panel areal mass and common equipment.
         * 0.2 W is continuous bus overhead; harvest conversion loss is separate.
         * No product is selected; installation fit, peaks, CG and mass need evidence. */
    }
    attribute electronicsW : Real = BlueDogConfigurationEquipment::electronicsW+solarSupport.busW;
    attribute fixedEquipmentKg : Real = BlueDogConfigurationEquipment::fixedEquipmentKg+solarSupport.massKg;
}
