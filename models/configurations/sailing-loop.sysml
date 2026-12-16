package BlueDogSailingLoop {
    private import ScalarValues::*;
    private alias boat for BlueDogConfigurationNR01::design;
    private alias bank for BlueDogAnalysisConfigurationEnergy::nonRecovery;
    private alias env for BlueDogConfigurationOperatingEnvironment::Inputs;
    private alias wave for BlueDogWaveMonitoringConfiguration::Inputs;
    doc /* Software experiment on NR-01 geometry with additional hypothetical payload
     * demand. No propulsion, harvest, charging or installed science equipment credit.
     * No change to the IC-01 Hatchery slice or to the reviewed safety allocations. */
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute identity : String = boat.configurationId;
        out attribute team : Boolean = BlueDogConfigurationRecovery::nr01.teamKayak;
        out attribute length : Real = boat.length_m;
        out attribute beam : Real = boat.beam_m;
        out attribute depth : Real = boat.bottom_depth_m;
        out attribute deck : Real = boat.deck_height_m;
        out attribute sail : Real = boat.sail_m2;
        out attribute aspect : Real = boat.sail_AR;
        out attribute mast : Real = boat.mast_x_fraction*length;
        out attribute keel : Real = boat.keel_m2;
        out attribute span : Real = boat.keel_span_m;
        out attribute rudder : Real = boat.rudder_m2;
        out attribute arm : Real = boat.rudder_arm_fraction*length;
        out attribute rudderSpan : Real = boat.rudder_span_m;
        out attribute initial : Real = bank.initialWh;
        out attribute reserve : Real = BlueDogConfigurationRecovery::nr01.protectedOnboardReserveWh;
        out attribute load : Real = -BlueDogMissionEnergy::CandidateRateW(
            bank.loadW+BlueDogMonitoringConfiguration::equipment.payloadW,
            0,0,false,env.charge_efficiency,env.discharge_efficiency,0,env.self_discharge_W);
        out attribute hold : Real = BlueDogConfigurationNR01::safetyHold.batteryWithdrawalW;
        out attribute rho : Real = wave.waterDensity;
        out attribute air : Real = wave.airDensity;
        out attribute gravity : Real = wave.gravity;
        out attribute slope : Real = wave.sailLiftSlope;
        out attribute peak : Real = wave.sailClMax;
        out attribute cd : Real = wave.sailCd0;
        out attribute efficiency : Real = wave.sailEfficiency;
        out attribute broadside : Real = wave.broadsideCd;
        out attribute foilLimit : Real = wave.keelClMax;
        out attribute tilt : Real = wave.observationTiltRad;
        out attribute vertical : Real = wave.observationAccelerationMps2;
        out attribute plantStep : Real = BlueDogConfigurationSimulationStudy::hatcherySlice.plantStepS;
        out attribute parity : Real = BlueDogConfigurationSimulationStudy::hatcherySlice.cpuGpuElevationToleranceM;
        // Untuned transient hypotheses, SI. Radii of gyration in metres,
        // torque damping in N m s/rad. Added fractions in body translation order.
        out attribute inertiaRadii : Real [3] ordered nonunique = (0.20,0.35,0.34);
        out attribute damping : Real [3] ordered nonunique = (1.4,3.8,0.38);
        out attribute added : Real [3] ordered nonunique = (0.06,0.55,0.65);
        out attribute drag : Real [3] ordered nonunique = (2.7,16,42);
        out attribute heaveDamping : Real = 95;
        out attribute waterplane : Real = 0.62;
        out attribute keelX : Real = 0;
        out attribute sailRate : Real = 1.6;
        out attribute rudderRate : Real = 2;
        out attribute rangeM : Real = 60;
        out attribute latencyMs : Integer = 300;
        out attribute falseAlarm : Real = 0.002;
        out attribute visibility : Real = 0.96;
        out attribute nearM : Real = 5;
        out attribute samplePeriodS : Integer = 2;
        out attribute sampleWidthM : Real = 12;
        out attribute cellM : Real = 10;
        out attribute controlMs : Integer = 100;
        doc /* Detection range scale, transport, false track chance per scan,
         * provisional clearance reporting threshold, transect half width,
         * sample spacing and revisit cells are experiment knobs. No scientific
         * acceptance or regulatory distance inferred. Use NR01 native mass rollup
         * including geometry applicability, independently of these hypotheses. */
    }
    analysis Spectrum {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute gamma : Real = 3.3;
        out attribute exponent : Real = 4;
        out attribute lowerRatio : Real = 0.55;
        out attribute upperRatio : Real = 2.5;
        out attribute directions : Integer = 4;
        out attribute frequencies : Integer = 16;
        out attribute swellHeight : Real = 0.12;
        out attribute swellPeriod : Real = 5;
        out attribute swellDirection : Real = -0.52;
        doc /* NR-01 JONSWAP sensitivity inputs. Deep water, uniform current.
         * Local wind sea uses scenario Hs, intrinsic Tp and ENU propagation.
         * Optional independent swell preset in metres, seconds and radians.
         * Cutoffs in multiples of peak frequency. No measured Gorge spectrum.
         * Sweep 64, 128 and 256 modes per system for numerical diagnostics. */
    }
    analysis RigTrial {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute fixedEquipmentKg : Real = BlueDogConfigurationNR01::fixedEquipmentKg;
        out attribute electronicsW : Real = BlueDogConfigurationNR01::electronicsW;
        out attribute mastFraction : Real = boat.mast_x_fraction;
        out attribute chordPivot : Real = boat.mast_fraction;
        out attribute armFraction : Real = boat.rudder_arm_fraction;
        out attribute ballastKg : Real = boat.ballast_kg;
        out attribute torqueNm : Real = boat.wing_torque_Nm;
        out attribute mastGrid : Real [11] ordered nonunique =
            (-0.20,-0.15,-0.10,-0.05,0,0.05,0.10,0.15,0.20,0.25,0.30);
        out attribute keelGrid : Real [3] ordered nonunique = (-0.06,0,0.06);
        out attribute pivotGrid : Real [3] ordered nonunique = (0.40,boat.mast_fraction,0.62);
        out attribute armGrid : Real [3] ordered nonunique = (0.34,boat.rudder_arm_fraction,0.45);
        out attribute pressureScales : Real [3] ordered nonunique = (0.65,1,1.35);
        out attribute highRudderRad : Real = 0.45;
        doc /* Conditional layout experiment, no replacement of NR-01 or design approval.
         * Stations are positive forward from midships divided by length. Arm is
         * positive aft. Pivot measures fraction along the existing wing mesh.
         * Translate wing and drive, keel with ballast, rudder with drive and
         * preserve installed mass. Body gyration radii remain provisional.
         * Pressure location scale brackets the plate surrogate relative to
         * midchord. The high-rudder threshold reports demand, not saturation
         * of a qualified actuator. Geometry-specific fit remains unresolved. */
    }
    dependency rigMass from RigTrial to BlueDogAnalysisConfigurationMass::NR01;
    dependency rigAdmission from RigTrial to BlueDogAnalysisSearchInstallation::NR01;
    dependency waveStudy from Spectrum to BlueDogConfigurationSimulationStudy::waveParity;
    dependency material from Inputs to BlueDogAnalysisConfigurationMass::NR01;
    dependency designBasis from Inputs to BlueDogPlanningConfiguration::nr01;
    dependency operatingMode from Inputs to BlueDogMonitoringConfiguration::sailOnly;
    dependency science from Inputs to BlueDogHABScience::profiles;
    dependency reserveBasis from Inputs to BlueDogTeamRecovery::plan;
    private alias aero for BlueDogAnalysisAerodynamicPolicy::sizing;
    private alias adverse for BlueDogAnalysisAerodynamicPolicy::stress;
    analysis SectionTrial {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* Fixed-camber CAD midsection sensitivity at NR-01 planform,
         * thickness and mass. No new thickness polar or reversible camber.
         * Ordered cases are sizing and adverse. Sample signed apparent-wind
         * bearings on both sides at prescribed apparent speeds in m/s.
         * Report best reachable drive, both-tack failures and a separate
         * ideal rotation bound. Current controller stops remain unchanged.
         * Off-domain dynamics are sensitivity only. No rig downselection. */
        out attribute referenceCamber : Real = boat.camber_scale;
        out attribute thickness : Real = boat.wing_thickness_scale;
        out attribute scales : Real [11] ordered nonunique =
            (0.5,0.6,0.7,0.8,0.9,1,1.1,1.2,1.3,1.4,1.5);
        out attribute alphaMin : Real = aero.incidenceLowDeg;
        out attribute alphaMax : Real = aero.incidenceHighDeg;
        out attribute heelLimit : Real = aero.heelLimitDeg;
        out attribute cd : Real [2] ordered nonunique = (aero.profileCd,adverse.profileCd);
        out attribute lift : Real [2] ordered nonunique = (aero.liftScale,adverse.liftScale);
        out attribute drag : Real [2] ordered nonunique = (aero.dragScale,adverse.dragScale);
        out attribute limit : Real [2] ordered nonunique = (aero.clLimit,adverse.clLimit);
        out attribute moment : Real = aero.momentScale;
        out attribute nu : Real = BlueDogConfigurations::assumptions.airNu;
        out attribute factor : Real = BlueDogConfigurations::assumptions.loadFactor;
        out attribute friction : Real = env.friction_Nm;
        out attribute reMin : Real = env.min_wing_Re;
        out attribute stopRad : Real = 1.57;
        out attribute bearings : Real [3] ordered nonunique = (45,70,115);
        out attribute speeds : Real [2] ordered nonunique = BlueDogConfigurationStudyPlan::operatingCoverage.windSpeeds;
    }
    dependency sectionRig from SectionTrial to RigTrial;
    dependency sectionScope from SectionTrial to BlueDogDecisions::Design::aerodynamicScope;
    dependency sectionBaseline from SectionTrial to BlueDogDecisions::Design::sizingBaseline;
}
