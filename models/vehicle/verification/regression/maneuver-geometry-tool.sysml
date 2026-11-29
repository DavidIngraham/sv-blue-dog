package BlueDogRegressionManeuverGeometryTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part specimen;
    action def Integrate {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogManeuverGeometry"; uri = "bluedog://maneuver/trajectory"; }
        in attribute scenario : String {
            metadata AnalysisTooling::ToolVariable { name = "scenario"; }
        }
        in attribute expectedModelHash : String {
            metadata AnalysisTooling::ToolVariable { name = "expectedModelHash"; }
        }
        in attribute sourceSnapshot : String {
            metadata AnalysisTooling::ToolVariable { name = "snapshot"; }
        }
        out attribute executedModelHash : String {
            metadata AnalysisTooling::ToolVariable { name = "executedModelHash"; }
        }
        out attribute positionX : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "positionX"; }
        }
        out attribute positionY : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "positionY"; }
        }
        out attribute waterVelocityX : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "waterVelocityX"; }
        }
        out attribute waterVelocityY : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "waterVelocityY"; }
        }
        out attribute headingHistory : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "headingHistory"; }
        }
        out attribute turnRateHistory : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "turnRateHistory"; }
        }
        out attribute turningHistory : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "turningHistory"; }
        }
        out attribute completionSeconds : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "completionSeconds"; }
        }
        out attribute contactCollision : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "contactCollision"; }
        }
    }
    analysis def Inputs {
        doc /* Execute the production maneuver sequence before midpoint position quadrature. Position indices are one-based and include the initial sample; segment indices identify consecutive positions. Coordinates and dimensions are metres, angles degrees and times seconds. Contact track coordinates are relative to the selected native trajectory position. All defaults are synthetic fixtures, not an accepted vessel configuration.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute initialHeadingDeg : Real default = BlueDogRegressionManeuverFixtures::baseline.headingDeg;
        out attribute initialSpeedMps : Real default = BlueDogRegressionManeuverFixtures::baseline.speedMps;
        out attribute steps : Integer default = BlueDogRegressionManeuverFixtures::baseline.steps;
        out attribute targetPresent : Boolean default = BlueDogRegressionManeuverFixtures::baseline.targetPresent;
        out attribute targetDeg : Real default = BlueDogRegressionManeuverFixtures::baseline.targetDeg;
        out attribute targetSpeedMps : Real default = BlueDogRegressionManeuverFixtures::baseline.targetSpeedMps;
        out attribute intervalS : Real default = BlueDogRegressionManeuverFixtures::baseline.intervalS;
        out attribute rudderFraction : Real default = BlueDogRegressionManeuverFixtures::baseline.rudderFraction;
        out attribute kind : String default = BlueDogRegressionManeuverFixtures::baseline.kind;
        out attribute maxTurnRateDegS : Real default = BlueDogRegressionManeuverFixtures::baseline.maxTurnRateDegS;
        out attribute authoritySpeedMps : Real default = BlueDogRegressionManeuverFixtures::baseline.authoritySpeedMps;
        out attribute minimumSteerSpeedMps : Real default = BlueDogRegressionManeuverFixtures::baseline.minimumSteerSpeedMps;
        out attribute accelerationMps2 : Real default = BlueDogRegressionManeuverFixtures::baseline.accelerationMps2;
        out attribute decelerationMps2 : Real default = BlueDogRegressionManeuverFixtures::baseline.decelerationMps2;
        out attribute turnSpeedRetention : Real default = BlueDogRegressionManeuverFixtures::baseline.turnSpeedRetention;
        out attribute tackSpeedRetention : Real default = BlueDogRegressionManeuverFixtures::baseline.tackSpeedRetention;
        out attribute gybeSpeedRetention : Real default = BlueDogRegressionManeuverFixtures::baseline.gybeSpeedRetention;
        out attribute recoverySpeedRetention : Real default = BlueDogRegressionManeuverFixtures::baseline.recoverySpeedRetention;
        out attribute motionScenario : String default = "";
        out attribute initialPositionM : Real [*] ordered nonunique default = (0,0);
        out attribute currentMps : Real [*] ordered nonunique default = (0,0);
        out attribute contactRequested : Boolean default = false;
        out attribute contactAnchorIndex : Integer default = 1;
        out attribute contactSegmentIndex : Integer default = 1;
        out attribute contactStartSeconds : Real default = 0;
        out attribute actorRelativeTrackXY : Real [*] ordered nonunique default = (0,0,1,0);
        out attribute ownDimensionsM : Real [*] ordered nonunique default = (1.2,0.42,1);
        out attribute actorName : String default = "late target";
        out attribute actorStartSeconds : Real default = 0;
        out attribute actorSpeedMps : Real default = 0;
        out attribute actorLengthM : Real default = 2;
        out attribute actorBeamM : Real default = 2;
        out attribute actorClearanceM : Real default = 0;
        out attribute actorStationarySeconds : Real default = 30;
    }
}
