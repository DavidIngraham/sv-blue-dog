package BlueDogWaveMonitoringVerification {
    private alias waveCoverage for BlueDogWaveMonitoringMission::coverage;
    private alias dockCoverage for BlueDogDockMission::coverage;
    verification physicalComparison {
        subject system = BlueDogDockMission::system;
        metadata method : VerificationCases::VerificationMethod { kind = VerificationCases::VerificationMethodKind::test; }
        doc /* Planned paired tests: identify each installed configuration, weigh rig/ballast and measure CG/inertia; still-water thrust/power versus advance speed and towing drag; free-decay and wave-basin heave/pitch/roll amplitude/phase; synchronized IMU, mast apparent wind, speed-through-water, GNSS, sail force, shaft/current and propeller immersion in both directions. Measure ventilation recovery, sail actuator energy and yaw/leeway. Calibrate on one subset and independently validate on different wave/wind cases. Compare instrument lag, intake air entrainment and concentration bias against stationary/reference measurements. Then repeat sheltered docking/charging and progressively longer river sorties with recovery support. No existing coefficients or numerical verdicts close these objectives. */
        objective acceptance { verify waveCoverage; verify dockCoverage; }
        return verdict : VerificationCases::VerdictKind = VerificationCases::VerdictKind::inconclusive;
    }
    analysis boundaries {
        subject system = BlueDogDockMission::system;
        metadata regression : BlueDogRegression::Case { purpose = "Independent apparent-force and motor-retention limiting cases; numerical only."; }
        metadata intendedUse : BlueDogRegression::IntendedUse;
        attribute balance : ScalarValues::Real [6] ordered nonunique = BlueDogWaveMonitoringAnalysis::Balance((1,20,1,0,5,0.5,45,40));
        attribute wind : ScalarValues::Real [5] ordered nonunique = BlueDogWaveMonitoringAnalysis::Aero((1,1,0,0,0,4,1.2,0.04,4,0.8,0));
        objective expected {
            require constraint { balance#(1)==0 and balance#(3)==5 and balance#(4)==15 and balance#(5)==30 }
            require constraint { wind#(1)==0 and wind#(2)==0 and wind#(5)==0 }
        }
    }
}
