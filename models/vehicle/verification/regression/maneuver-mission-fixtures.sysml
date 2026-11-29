package BlueDogRegressionManeuverMissionFixtures {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    analysis def Configuration {
        doc /* Unvalidated synthetic maneuver allocation; heading degrees, speed metres/second, rudder fraction dimensionless. All coefficients reference the named component hypothesis.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute initialHeadingDeg : Real default = 90;
        out attribute initialSpeedMps : Real default = 1;
        out attribute rudderFraction : Real default = 1;
        out attribute maxTurnRateDegS : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.maxTurnRateDegS;
        out attribute authoritySpeedMps : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.authoritySpeedMps;
        out attribute minimumSteerSpeedMps : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.minimumSteerSpeedMps;
        out attribute accelerationMps2 : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.accelerationMps2;
        out attribute decelerationMps2 : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.decelerationMps2;
        out attribute turnSpeedRetention : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.turnSpeedRetention;
        out attribute tackSpeedRetention : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.tackSpeedRetention;
        out attribute gybeSpeedRetention : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.gybeSpeedRetention;
        out attribute recoverySpeedRetention : Real default = BlueDogAnalysisManeuverDynamics::hypothesis.recoverySpeedRetention;
    }
    analysis underway : BlueDogRegressionManeuverMissionFixtures::Configuration {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute initialSpeedMps :>> BlueDogRegressionManeuverMissionFixtures::Configuration::initialSpeedMps = 1;
    }
    analysis stopped : BlueDogRegressionManeuverMissionFixtures::Configuration {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute initialSpeedMps :>> BlueDogRegressionManeuverMissionFixtures::Configuration::initialSpeedMps = 0;
    }
    part provider {
        attribute speedMps : Real = .7;
        attribute firstActualAngleDeg : Real = -90;
        attribute scope : String = "identified synthetic performance provider";
        attribute covered : Boolean = true;
    }
    analysis providerInputs : BlueDogRegressionMissionTool::Inputs {
        subject vessel :>> vessel = BlueDogRegressionMissionTool::specimen;
        metadata intendedUse : BlueDogRegression::IntendedUse;
        out attribute time :>> BlueDogRegressionMissionTool::Inputs::time [*] = (.5,2/3600,BlueDogRegressionMissionObservations::Inputs.time#(3),BlueDogRegressionMissionObservations::Inputs.time#(4),BlueDogRegressionMissionObservations::Inputs.time#(5),BlueDogRegressionMissionObservations::Inputs.time#(6));
        out attribute maneuverConfiguration :>> BlueDogRegressionMissionTool::Inputs::maneuverConfiguration = "BlueDogRegressionManeuverMissionFixtures::underway";
    }
}
