package BlueDogWaveMonitoringConfiguration {
    private import ScalarValues::*;
    part study {
        attribute question : String = "Where does sail assistance improve direct river survey progress, station holding or motor energy relative to dock-supported electric after apparent-wind and wave-motion coupling?";
        attribute identity : String = "Conceptual 1.2 m monitoring craft, common battery/charger/payload and motor. Not installed Blue Dog or the archived 1.4 m BEM geometry. Rig resistance penalty retained; mass, cost and installed stability are not equalized.";
        attribute physics : String = "Phase-averaged quasi-steady sail forces use earth-relative wind minus vessel ground velocity and rigid-body point velocity. Speed-dependent linear heave/pitch/roll transfer functions and local wave/current dispersion feed point motion, sail incidence, deck clearance and geometric propeller immersion. Native force balance closes speed with simultaneous motor thrust. Controls are fixed over each wave cycle; no surfing credit.";
        attribute limits : String = "Uncalibrated aero, drag, natural periods, damping and propeller immersion loss. No radiation-memory or measured RAOs, nonlinear breaking/slamming, ventilation hysteresis, surge oscillation, yaw dynamics, sail-induced roll damping or full sway/roll equilibrium. Side force is limited by provisional keel/heel authority and its induced drag is charged. Linear-screen failure is inconclusive physical performance, not proven vessel failure.";
        attribute comparison : String = "Paired upriver/downriver/holding cases and dock cycles; no weighted winner. Record coverage before energy preference, both legs, charging and gaps. Hypothesis ranges are sensitivity brackets, not confidence intervals. Formal sailing qualification remains unchanged.";
    }
    analysis Inputs {
        metadata intendedUse : BlueDogAnalysisAnalysisCredibility::Inputs;
        out attribute airDensity : Real = 1.225;
        out attribute waterDensity : Real = 1000;
        out attribute gravity : Real = 9.80665;
        out attribute sailAreaM2 : Real = 1.0;
        out attribute sailCenterM : Real [3] ordered nonunique = (0,0,1.0);
        out attribute sailAspectRatio : Real = 4;
        out attribute sailEfficiency : Real = 0.8;
        out attribute sailLiftSlope : Real = 4;
        out attribute sailClMax : Real = 1.2;
        out attribute sailCd0 : Real = 0.04;
        out attribute broadsideCd : Real = 1.1;
        out attribute incidenceLimitRad : Real = 0.35;
        out attribute trimIncidenceRad : Real [7] ordered nonunique = (-0.24,-0.16,-0.08,0,0.08,0.16,0.24);
        out attribute keelAreaM2 : Real = 0.12;
        out attribute keelSpanM : Real = 0.45;
        out attribute keelEfficiency : Real = 0.8;
        out attribute keelClMax : Real = 0.8;
        out attribute rollStiffnessNmRad : Real = 80;
        out attribute meanHeelLimitRad : Real = 0.1;
        out attribute naturalPeriodsS : Real [3] ordered nonunique = (0.8,1.2,1.5);
        out attribute dampingRatios : Real [3] ordered nonunique = (0.35,0.25,0.2);
        out attribute propellerCenterM : Real [3] ordered nonunique = (-0.45,0,-0.3);
        out attribute propellerRadiusM : Real = 0.06;
        out attribute immersionExponent : Real = 2;
        out attribute maximumMotionRad : Real = 0.25;
        out attribute maximumSteepness : Real = 0.15;
        out attribute observationTiltRad : Real = 0.15;
        out attribute observationAccelerationMps2 : Real = 1;
        out attribute observationMaxWaveM : Real = 1.2;
        out attribute phaseCount : Integer = 24;
        out attribute refinedPhaseCount : Integer = 48;
        out attribute speedToleranceMps : Real = 0.0001;
        out attribute forceToleranceN : Real = 0.02;
        out attribute speedGridCount : Integer = 13;
        out attribute windSpeedsMps : Real [3] ordered nonunique = (0,4,8);
        out attribute windFromDegrees : Real [3] ordered nonunique = (270,225,180);
        out attribute waveHeightsM : Real [4] ordered nonunique = (0,0.4,0.8,1.2);
        out attribute wavePeriodsS : Real [3] ordered nonunique = (2,3,5);
        out attribute currentMps : Real = 0.4;
        out attribute currentSpeedsMps : Real [2] ordered nonunique = (0.4,0.8);
        out attribute cycleCurrentMps : Real = 0.8;
        out attribute rigDragFactors : Real [3] ordered nonunique = (1.05,1.15,1.35);
        out attribute waveToDegrees : Real = 90;
        out attribute cycleHours : Real = 336;
        out attribute cycleStepSeconds : Real = 30;
        out attribute cycleCases : Real [16] ordered nonunique = (4,270,0.8,5, 8,270,0.8,5, 8,225,0.8,5, 8,270,0.8,3);
        out attribute responseScales : Real [3] ordered nonunique = (0.75,1,1.25);
        out attribute dampingScales : Real [3] ordered nonunique = (0.5,1,2);
        out attribute aeroScales : Real [3] ordered nonunique = (0.7,1,1.3);
        doc /* All new numerical values are declared hypotheses for mechanism screening, not measured design values or accepted science tolerances. Regular wave height equals the supplied Hs for a deterministic representative-cycle experiment; it does not represent a spectrum, extreme crest or occurrence probability. Natural periods order heave, pitch, roll. Current is westward; waves propagate east. Period is local earth-frame period. */
    }
    dependency mission from study to BlueDogDockMission::operatingConcept;
    dependency baseline from study to BlueDogDockConfiguration::study;
    dependency responseMechanism from study to MarineWavePerformanceCalculations::ImpedanceTerm;
    dependency scientificUse from study to BlueDogMethaneScience::dissolvedMethane;
    dependency relativeFlow from study to BlueDogWaveMonitoringMission::resolveRelativeFlow;
}
