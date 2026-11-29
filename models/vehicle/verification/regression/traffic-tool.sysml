package BlueDogRegressionTrafficTool {
    private import ScalarValues::*;
    private import BlueDogRegressionReferenceBenchmarks::Near;
    doc /* Independent model-validation scenarios. Synthetic observations and reference expectations do not qualify a vessel or accept physical evidence.*/
    part specimen;
    action def Encounter {
        metadata execution : AnalysisTooling::ToolExecution { toolName = "BlueDogTrafficGeometry"; uri = "bluedog://traffic/encounter"; }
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
        out attribute collision : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "collision"; }
        }
        out attribute safe : Boolean [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "safe"; }
        }
        out attribute forecastPenalty : Real [*] ordered nonunique {
            metadata AnalysisTooling::ToolVariable { name = "forecastPenalty"; }
        }
    }
    analysis def Inputs {
        doc /* Synthetic continuous encounters. Coordinates, footprints and clearance are metres; speed is metres per second and times are seconds. Results are flattened by start time, then actor, then endpoint. Observations at different start times are independent scenarios of the same segment.*/
        subject vessel;
        metadata definitionUse : BlueDogRegression::IntendedUse;
        out attribute previousM : Real [*] ordered nonunique default = (-50,0);
        out attribute endpointsXY : Real [*] ordered nonunique default = (50,0);
        out attribute dimensionsM : Real [*] ordered nonunique default = (2,0.8,3);
        out attribute startSeconds : Real [*] ordered nonunique default = (0);
        out attribute intervalSeconds : Real default = 10;
        out attribute forecastSeconds : Real default = 30;
        out attribute trafficTrackSizes : Integer [*] ordered nonunique default = (2);
        out attribute trafficTrackXY : Real [*] ordered nonunique default = (0,-100,0,100);
        out attribute trafficNames : String [*] ordered nonunique default = ("ski boat");
        out attribute trafficStartS : Real [*] ordered nonunique default = (0);
        out attribute trafficSpeedMps : Real [*] ordered nonunique default = (20);
        out attribute trafficLengthM : Real [*] ordered nonunique default = (6);
        out attribute trafficBeamM : Real [*] ordered nonunique default = (2);
        out attribute trafficClearanceM : Real [*] ordered nonunique default = (10);
        out attribute trafficStationaryS : Real [*] ordered nonunique default = (0);
        out attribute trafficKinds : String [*] ordered nonunique default = ("craft");
        out attribute trafficAisEquipped : Boolean [*] ordered nonunique default = (false);
    }
}
