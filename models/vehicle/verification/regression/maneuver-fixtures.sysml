package BlueDogRegressionManeuverFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part baseline {
        attribute headingDeg : Real = 0;
        attribute targetPresent : Boolean = true;
        attribute targetDeg : Real = 90;
        attribute speedMps : Real = 1;
        attribute targetSpeedMps : Real = 1;
        attribute intervalS : Real = 1;
        attribute rudderFraction : Real = 1;
        attribute kind : String = "turn";
        attribute maxTurnRateDegS : Real = BlueDogAnalysisManeuverDynamics::hypothesis.maxTurnRateDegS;
        attribute authoritySpeedMps : Real = BlueDogAnalysisManeuverDynamics::hypothesis.authoritySpeedMps;
        attribute minimumSteerSpeedMps : Real = BlueDogAnalysisManeuverDynamics::hypothesis.minimumSteerSpeedMps;
        attribute accelerationMps2 : Real = BlueDogAnalysisManeuverDynamics::hypothesis.accelerationMps2;
        attribute decelerationMps2 : Real = BlueDogAnalysisManeuverDynamics::hypothesis.decelerationMps2;
        attribute turnSpeedRetention : Real = BlueDogAnalysisManeuverDynamics::hypothesis.turnSpeedRetention;
        attribute tackSpeedRetention : Real = BlueDogAnalysisManeuverDynamics::hypothesis.tackSpeedRetention;
        attribute gybeSpeedRetention : Real = BlueDogAnalysisManeuverDynamics::hypothesis.gybeSpeedRetention;
        attribute recoverySpeedRetention : Real = BlueDogAnalysisManeuverDynamics::hypothesis.recoverySpeedRetention;
        attribute steps : Integer = 21;
    }
}
