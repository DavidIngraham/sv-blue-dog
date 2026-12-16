package BlueDogWingSearch {
    private import ScalarValues::*;
    private alias boat for BlueDogConfigurationNR01::design;
    private alias cases for BlueDogConfigurationStudyPlan::operatingCoverage;
    requirement reversibleCrescent {
        doc /* On the directly driven reversible crescent, corresponding skin
         * ordinates at u and 1-u shall coincide on each face. The shaft shall
         * pierce the mean line at half chord. Preserve the concave face when
         * the two physical edges exchange roles. This applies to the installed
         * wing search, independently of the mast station along the hull. */
    }
    constraint def MirrorPair {
        in pivot : Real;
        in portY : Real;
        in oppositePort : Real;
        in starboard : Real;
        in oppositeStarboard : Real;
        pivot == 0.5 and portY == oppositePort and starboard == oppositeStarboard
    }
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Bounded NR-01 experiment. CAD normalized chord x increases toward
         * the bow at zero physical chord angle. Average reflected CAD
         * ordinates on each face and use one edge radius for both ends.
         * Thickness scales the original half-width. Preserve the area and span.
         * Fresh thick VSPAERO solutions, both incoming edges, no assumed
         * viscous benefit. Use SectionTrial incidence and discrepancy policy.
         * Maintain travel about a transverse mechanical neutral. The simulated
         * encoder reads physical chord angle minus neutral. Keep the same
         * forward hull station and rudder. Recompute mass, centroid and laminate.
         * Search grid and nominal shaft radius are provisional study choices.
         * Require geometrical fit inside the laminate for an internal shaft.
         * This does not establish bearing, bond, root or shaft strength. */
        out attribute cambers : Real [3] ordered nonunique = (0.5,1,boat.camber_scale);
        out attribute thicknesses : Real [2] ordered nonunique = (1.4,boat.wing_thickness_scale);
        out attribute pivot : Real = 0.5;
        out attribute neutralRad : Real = 1.5707963267948966;
        doc /* Nominal limiting edge radius divided by chord, both ends.
         * These are provisional design variables for the analytical outline.
         * The actual discretized radii require inspection on the printed part. */
        out attribute edgeRadii : Real [2] ordered nonunique = (0.007,0.012);
        out attribute glassKgM2 : Real [3] ordered nonunique = (0.2,boat.wing_glass_kg_m2,0.6);
        out attribute ratingsNm : Real [3] ordered nonunique = (0.75,boat.wing_torque_Nm,2.25);
        out attribute shaftRadiusM : Real = 0.011;
        out attribute meshes : Integer [2] ordered nonunique = (16,24);
        out attribute wakes : Integer [2] ordered nonunique = (5,10);
        out attribute trimsDeg : Real [4] ordered nonunique = cases.recoveryTrims;
        out attribute driveRate : Real = BlueDogConfigurations::assumptions.wingRateRadS;
        out attribute design : Real [29] ordered nonunique = BlueDogAnalysisConfigurationMass::NR01.design;
        out attribute parameters : Real [41] ordered nonunique = BlueDogAnalysisConfigurationMass::NR01.parameters;
        out attribute airspeed : Real = cases.windSpeeds#(1);
        doc /* Compare eligible sampling first among equally safe and complete
         * navigation runs. Replay the same installation under longitudinal
         * trim as a control. Reject negative wing
         * strength, deformation, packing or handling margins, overload, and
         * failed sealed recovery samples. A diagnostic ranking cannot waive
         * loss of drive, hazards, installation or physical verification. */
    }
    dependency symmetry from Inputs to reversibleCrescent;
    dependency geometry from reversibleCrescent to MirrorPair;
    dependency baseline from reversibleCrescent to BlueDogDecisions::Design::sizingBaseline;
    dependency scope from Inputs to BlueDogSailingLoop::SectionTrial;
    dependency forwardLayout from Inputs to BlueDogSailingLoop::RigTrial;
    dependency loads from Inputs to MechanicsStructuresCalculations::DesignMargins;
    dependency wetStrength from Inputs to BlueDogRequirementsStructure::bendingStrength;
    dependency deformation from Inputs to BlueDogRequirementsStructure::appendageDeflection;
    dependency righting from Inputs to BlueDogRequirementsEnvironment::selfRighting;
    dependency powerLoss from Inputs to BlueDogRequirementsEnvironment::capsizeControlRecovery;
    dependency recoveryDecision from Inputs to BlueDogDecisions::Design::recoveryScope;
}
