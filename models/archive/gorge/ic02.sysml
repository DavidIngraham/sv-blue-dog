package BlueDogConfigurationIC02 {
    ref part recoveryAllocation = BlueDogConfigurationRecovery::ic02;
    doc /* IC-02 is a geometry-screen candidate derived from the retained IC-01
     * dimensions. A nominal 0.2 m keel span replaces the archived optimizer's
     * slightly smaller value. This is a nominal design choice, not measured
     * manufacturing precision or a numerical tolerance in the acceptance rule.
     * IC-02 retains the prior 1300 Wh main pack independently of IC-01's later
     * avoidance-budget revision. Historical evidence remains unchanged. IC-02 has no accepted
     * physical qualification or transferred sailing, energy or recovery evidence.
     * The integration assembly and existing campaigns still identify IC-01. */
    private import ScalarValues::*;
    private alias baseline for BlueDogConfigurationIC01::design;
    part design : MarineDesign::Design {
        attribute configurationId : String = "IC-02";
        attribute missionId : String = baseline.missionId;
        attribute designSource : String = "models/configurations/ic02.sysml";
        attribute sourceRevision : String = baseline.sourceRevision;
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
        attribute :>> keel_span_m = 0.2;
        attribute :>> rudder_m2 = baseline.rudder_m2;
        attribute :>> rudder_span_m = baseline.rudder_span_m;
        attribute :>> rudder_arm_fraction = baseline.rudder_arm_fraction;
        attribute :>> ballast_kg = baseline.ballast_kg;
        attribute :>> battery_Wh = 1300;
        attribute :>> panel_m2 = 0.05;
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
}
