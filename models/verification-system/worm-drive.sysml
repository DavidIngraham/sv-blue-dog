package BlueDogWormDrive {
    private import ScalarValues::*;
    private alias wing for BlueDogWingFeedback::Candidate;
    private alias existing for BlueDogActuatorEnergy::Screen;

    doc /* Optional host-only actuator and dynamometer on NR-01-W105.
     * tools/boat_analysis/sailing_navigation.py assembles the ordered motor
     * data and common Inputs for the Rust simulator. The comparison holds
     * rig mass, CG and rudder fixed. Separate limits, equations, catalogue
     * conventions, test fixtures and unresolved fit/thermal issues in
     * projects/sailing/analysis/worm_design.md. No installation or policy change. */

    part experiment {
        ref part rig = BlueDogWingFeedback::trial105;
        attribute massKg : Real = 1.086674268115898;
        attribute aspectRatio : Real = 2.341980758978876;
        attribute areaM2 : Real = 0.4;
        doc /* W105 geometry and skin/rib mass hypothesis from row 105 of
         * crescent-study.json and its matched predictive-selection.json
         * design. Uniform chord strip rotating about midchord. Include
         * neither a measured inertia nor a credit for changing drive mass. */
        attribute driverSleepW : Real = 0.00012;
        attribute monitorSleepW : Real = 0.00120;
        attribute controllerSleepW : Real = 0.00048;
        attribute railSleepW : Real = 0.00180;
        attribute activeElectronicsW : Real = 0.16;
        doc /* Provisional bus-side suballocations. Driver deep sleep,
         * switched encoders with a sparse output watch, local MCU standby,
         * regulator/leakage/protection. Energized includes both angle
         * sensors, MCU and inverter overhead before conduction/switching
         * losses. Failure to gate rails invalidates the low bound. */
    }

    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute railV : Real = BlueDogDriveEnergy::Inputs.railV;
        out attribute ratio : Real = 40*5;
        out attribute leadRad : Real = 0.07130746478529032;
        out attribute frictionCoefficient : Real = 0.07;
        out attribute staticFrictionCoefficient : Real = 0.10;
        out attribute pregearEfficiency : Real = 0.9;
        out attribute frictionNm : Real = wing.friction;
        out attribute wingInertiaKgM2 : Real = experiment.massKg*experiment.areaM2/experiment.aspectRatio/12;
        out attribute backlashRad : Real = 0.003;
        out attribute sleepMs : Integer = 20;
        out attribute wakeMs : Integer = 5;
        out attribute wakeJ : Real = 0.0005;
        out attribute standbyW : Real = experiment.driverSleepW + experiment.monitorSleepW +
            experiment.controllerSleepW + experiment.railSleepW;
        out attribute activeW : Real = experiment.activeElectronicsW;
        out attribute inverterEfficiency : Real = 0.90;
        out attribute ambientC : Real = 25;
        out attribute maxC : Real = 125;
        out attribute loadedRateRadS : Real = wing.rate;
        out attribute ratingNm : Real = wing.rating;
        out attribute positionTauS : Real = 0.18;
        out attribute speedTauS : Real = 0.025;
        out attribute currentTauS : Real = 0.0005;
        out attribute holdBandRad : Real = 0.003;
        out attribute wakeBandRad : Real = 0.007;
        out attribute stallMs : Integer = 500;
        out attribute dynoMs : Integer = 2000;
        out attribute dynoRiseMs : Integer = 500;
        out attribute dynoMargin : Real = 0.9;
        out attribute innerMs : Real = 1;
        out attribute polePairs : Integer = 2;
        doc /* Initial 5:1 pregear and single-start, 40 teeth, diameter
         * quotient 14. Lead = atan(starts/quotient). Assumed effective
         * coefficients include geometry and lubrication. Screen self-lock
         * with static friction only. Running worm efficiency is tan(lead)
         * divided by tan(lead+atan(running coefficient)). Starting,
         * backdriving and running are distinct cases. SI except ms and °C.
         * Constants are trial settings, including control time constants,
         * mechanical play, speed-rise, sleep and trip timing. */
    }

    analysis Motors {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        doc /* FAULHABER 2250 BX4 and 2232 BX4 tables, 22°C. All vectors
         * indexed by motor. AN190 sinusoidal phase RMS = 0.78 × equivalent
         * catalogue current. Peak phase q-axis convention. Equivalent star
         * resistance and inductance from terminal pairs. Viscous drag per
         * rad/s. One thermal node uses the sum of thermal resistances and
         * winding-only heat capacity. Use catalogue rated current as a
         * provisional cap, subject to the thermal limit. */
        attribute peakRatio : Real = 0.78*1.4142135623730951;
        attribute rpmPerRadS : Real = 60/(2*3.141592653589793);
        out attribute motor : String [4] ordered nonunique =
            ("2250S012BX4","2250S018BX4","2232S012BX4","2232S015BX4");
        out attribute torqueNmPerA : Real [4] ordered nonunique =
            (0.019/peakRatio,0.027/peakRatio,0.017/peakRatio,0.0199/peakRatio);
        out attribute resistanceOhm : Real [4] ordered nonunique =
            (1.55/2,3.17/2,3.5/2,4.58/2);
        out attribute inductanceH : Real [4] ordered nonunique =
            (0.0000628/2,0.000126/2,0.000115/2,0.000156/2);
        out attribute currentLimitA : Real [4] ordered nonunique =
            (1.66*peakRatio,1.15*peakRatio,1*peakRatio,0.89*peakRatio);
        out attribute motorInertiaKgM2 : Real [4] ordered nonunique =
            (0.000001,0.000001,0.00000051,0.00000051);
        out attribute motorDragNm : Real [4] ordered nonunique =
            (0.0008,0.0008,0.00046,0.00046);
        out attribute motorViscousNmPerRadS : Real [4] ordered nonunique =
            (0.00000026*rpmPerRadS,0.00000026*rpmPerRadS,0.00000011*rpmPerRadS,0.00000011*rpmPerRadS);
        out attribute thermalKW : Real [4] ordered nonunique =
            (3.5+15,3.5+15,3.9+18.8,3.9+18.8);
        out attribute heatCapacityJK : Real [4] ordered nonunique =
            (12/3.5,12/3.5,7.9/3.9,7.9/3.9);
    }

    analysis Search {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute teeth : Integer [4] ordered nonunique = (30,40,50,60);
        out attribute starts : Integer = 1;
        out attribute quotients : Integer [3] ordered nonunique = (12,14,16);
        out attribute preRatios : Integer [6] ordered nonunique = (3,4,5,6,7,8);
        out attribute sleepMs : Integer [3] ordered nonunique = (10,20,50);
        out attribute wakeBandRad : Real [3] ordered nonunique = (0.004,0.007,0.012);
        out attribute targetW : Real = 0.15;
        out attribute standbyW : Real = 0.005;
        out attribute rating : Real = wing.rating;
        out attribute rate : Real = wing.rate;
        out attribute completion : Real = existing.finishFraction;
        out attribute driveW : Real = existing.combinedBusW;
        out attribute developmentFirst : Integer = 491720;
        out attribute developmentDraws : Integer = 2;
        out attribute reservedFirst : Integer = 712140;
        out attribute reservedDraws : Integer = 16;
        out attribute stressDraws : Integer = 2;
        out attribute lowMu : Real = 0.03;
        out attribute lowStaticMu : Real = 0.035;
        out attribute highMu : Real = 0.10;
        out attribute highStaticMu : Real = 0.14;
        out attribute lowRailV : Real = 10.8;
        out attribute highAmbientC : Real = 50;
        out attribute highStandbyW : Real = 0.03;
        out attribute inertiaFactor : Real = 2;
        out attribute minTravelFraction : Real = 0.90;
        out attribute maxRmsRad : Real = 0.25;
        doc /* Fixed development and unseen comparison cohorts. Use measured
         * or simulated common commanded histories for travel/error checks
         * before coupled validation. These two search guards and stress
         * values are experimental settings, never installed requirements. */
    }

    requirement virtualDuty {
        doc /* The identified W105 virtual wing shall average below 150 mW
         * at the equipment bus, including complete electronics standby
         * below 5 mW. Require the same energy screen upwind. Demonstrate
         * motor capability at the rated opposing load plus bearing drag
         * separately from the authority-limited controller. Check nominal
         * motor-off lock, combined demand, completion, coverage, hazards,
         * recovery and unintended trips. Report any governed speed shortfall
         * explicitly. No credit for increasing controller torque authority. */
    }

    verification def Screen {
        subject candidate = experiment;
        metadata virtualAnalysis : VerificationCases::VerificationMethod {
            kind = VerificationCases::VerificationMethodKind::analyze;
        }
        doc /* Full paired virtual observations. Supply elapsed-time means
         * over all attempted ordinary runs and, separately, upwind. Include
         * unsuccessful attempts. speedRadS is ungoverned dynamometer speed
         * at rated external torque. A pass cannot qualify the governed drive
         * or demonstrate weathered, dynamic or emergency lock. Missing data
         * or invalid provenance must be rejected before using the screen. */
        in attribute speedRadS : Real;
        in attribute standbyW : Real;
        in attribute lock : Boolean;
        in attribute meanW : Real;
        in attribute upwindW : Real;
        in attribute driveW : Real;
        in attribute upwindDriveW : Real;
        in attribute nUpwind : Integer;
        in attribute finishedUpwind : Integer;
        in attribute lostCells : Integer;
        in attribute lostFinishes : Integer;
        in attribute newHazards : Integer;
        in attribute lostRetrievals : Integer;
        in attribute trips : Integer;
        out attribute speedOK : Boolean = speedRadS >= Search.rate;
        out attribute standbyOK : Boolean = standbyW >= 0 and standbyW < Search.standbyW;
        out attribute lockOK : Boolean = lock;
        out attribute meanOK : Boolean = meanW >= 0 and meanW < Search.targetW;
        out attribute upwindOK : Boolean = upwindW >= 0 and upwindW < Search.targetW;
        out attribute drivesOK : Boolean = driveW >= meanW and upwindDriveW >= upwindW and
            driveW < Search.driveW and upwindDriveW < Search.driveW;
        out attribute completionOK : Boolean = nUpwind > 0 and finishedUpwind <= nUpwind and
            finishedUpwind >= Search.completion*nUpwind and lostFinishes == 0;
        out attribute coverageOK : Boolean = lostCells == 0;
        out attribute hazardsOK : Boolean = newHazards == 0;
        out attribute recoveryOK : Boolean = lostRetrievals == 0;
        out attribute tripsOK : Boolean = trips == 0;
        out attribute screenOK : Boolean = speedOK and standbyOK and lockOK and meanOK and
            upwindOK and drivesOK and completionOK and coverageOK and hazardsOK and recoveryOK and tripsOK;
        objective comparison { verify virtualDuty; }
        return virtualVerdict : VerificationCases::VerdictKind =
            if nUpwind <= 0 ? VerificationCases::VerdictKind::inconclusive
            else VerificationCases::PassIf(screenOK);
    }

    dependency rationale from experiment to BlueDogDecisions::Design::holdingDrive;
    dependency comparisonBasis from virtualDuty to BlueDogWingFeedback::virtualBlock;
    dependency powerBoundary from virtualDuty to BlueDogActuatorEnergy::energyComparison;
    dependency admission from virtualDuty to BlueDogRequirementsOperation::launchEnergyAdmission;
    dependency limitation from Screen to BlueDogRequirementsEnergy::energyEvidenceReadiness;
    dependency simulator from Inputs to BlueDogSimulationInterfaces::ModelSnapshot;
    dependency drivers from Inputs to BlueDogDriveEnergy::Inputs;
    dependency electrical from Search to Motors;
    dependency envelope from Search to Inputs;
    dependency identity from experiment to BlueDogSimulationInterfaces::RunManifest;
    dependency evidence from Screen to BlueDogSimulationInterfaces::EvidenceManifest;
}
